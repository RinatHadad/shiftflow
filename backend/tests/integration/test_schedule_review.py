"""Regression cases from the Beta review. Each test rolls its own transaction back."""

import os
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlparse
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.access import Context
from app.api.catalogue import deactivate
from app.api.schedules import staffing, submissions, weeks
from app.core.db import engine
from app.core.errors import Problem
from app.domain.enums import RuleCode
from app.models.tables import (
    AuditEntry,
    AvailabilitySubmission,
    HandoffOffer,
    JobRole,
    Qualification,
    ShiftSlot,
    User,
    WeeklySchedule,
)
from app.repositories import scheduling as reads
from app.schemas.contracts import Actor, Assignment, Override
from app.services import handoffs
from app.services import workflow as wf

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        urlparse(os.getenv("DATABASE_URL", "")).path != "/shiftflow_test",
        reason="Requires dedicated shiftflow_test database",
    ),
]


@pytest.fixture
def db() -> Iterator[Session]:
    with Session(engine()) as session:
        yield session
        session.rollback()


@pytest.fixture
def week(db: Session) -> WeeklySchedule:
    day = date(2040, 1, 1)
    while db.scalar(select(WeeklySchedule.id).where(WeeklySchedule.week_start_date == day)):
        day += timedelta(days=7)
    w = WeeklySchedule(week_start_date=day)
    db.add(w)
    db.flush()
    return w


def actor(db: Session, prefix: str) -> Actor:
    user = db.scalars(select(User).where(User.email == prefix + "@example.com")).one()
    return Actor.model_validate(user, from_attributes=True)


def context(db: Session, w: WeeklySchedule, login: str = "manager.a") -> Context:
    return Context(
        db,
        actor(db, login),
        datetime.combine(w.week_start_date, datetime.min.time(), UTC) - timedelta(hours=12),
    )


def slot(db: Session, w: WeeklySchedule, assignee: Actor | None = None) -> ShiftSlot:
    role = db.scalars(select(JobRole).where(JobRole.name == "Barista")).one()
    start = datetime.combine(w.week_start_date, datetime.min.time(), UTC) + timedelta(hours=6)
    s = ShiftSlot(
        weekly_schedule_id=w.id,
        required_job_role_id=role.id,
        start_time=start,
        end_time=start + timedelta(hours=8),
        assigned_employee_id=assignee.id if assignee else None,
    )
    db.add(s)
    db.flush()
    return s


def set_state(w: WeeklySchedule, state: str, now: datetime) -> None:
    w.status = state
    if state not in ("DRAFT", wf.OPEN):
        w.published_at = now - timedelta(days=3)
        w.weekly_hour_cap_at_publish = 42


@pytest.mark.parametrize("login", ["employee.01", "manager.a", "hr.admin"])
def test_req_sched_14_week_list_fields(db: Session, week: WeeklySchedule, login: str) -> None:
    c = context(db, week, login)
    set_state(week, "PUBLISHED", c.now)
    slot(db, week)
    data = weeks(c, page_size=1)
    # Find the synthetic week independently of the existing test data.
    for page in range(1, data["total"] + 1):
        row = weeks(c, page=page, page_size=1)["items"][0]
        if row["id"] == week.id:
            break
    else:
        pytest.fail("Missing published schedule")
    expected = wf.summary(week)
    if login != "employee.01":
        expected.update(
            shift_slot_count=1, published_at=week.published_at, weekly_hour_cap_at_publish=42
        )
    assert row == expected


def test_req_rule_11_2_guard_counts_future_shifts(db: Session, week: WeeklySchedule) -> None:
    c = context(db, week, "hr.admin")
    role = JobRole(name=str(uuid4()))
    db.add(role)
    db.flush()
    for _ in range(2):
        slot(db, week).required_job_role_id = role.id
    with pytest.raises(Problem) as blocked:
        deactivate(c, role.id)
    assert blocked.value.status == 409
    assert blocked.value.detail["message"] == "Job Role is required by 2 future Shift Slots."
    assert role.is_active


@pytest.mark.parametrize("state", ["DRAFT", wf.OPEN, "PUBLISHED", "LOCKED", "COMPLETED"])
def test_req_sched_13_3_gaps_only_for_active_weeks(
    db: Session, week: WeeklySchedule, state: str
) -> None:
    """REQ-SCHED-13.1, REQ-SCHED-13.2, REQ-SCHED-13.3, REQ-SCHED-13.4"""
    c = context(db, week)
    set_state(week, state, c.now)
    s = slot(db, week)
    slot(db, week, actor(db, "employee.01"))
    expected = [s.id] if state in ("PUBLISHED", "LOCKED") else []
    result = staffing(c, week.id)
    assert [item["id"] for item in result["items"]] == expected
    assert result["status"] == state
    assert [item["shift_slot_id"] for item in reads.gaps(db, week)] == [
        str(sid) for sid in expected
    ]
    if expected:
        assert result["items"][0]["required_job_role"]["name"] == "Barista"
        assert result["items"][0]["start_date"] == week.week_start_date
    s.assigned_employee_id = actor(db, "employee.02").id
    assert staffing(c, week.id)["items"] == []


@pytest.mark.parametrize("login", ["manager.a", "hr.admin"])
def test_req_sched_17_1_includes_all_current_qualifications(
    db: Session, week: WeeklySchedule, login: str
) -> None:
    """REQ-SCHED-17.1, REQ-SCHED-17.2, REQ-SCHED-17.4"""
    c = context(db, week, login)
    s = slot(db, week)
    with pytest.raises(Problem) as refused:
        submissions(c, week.id, s.id)
    assert refused.value.status == 409
    week.status = wf.OPEN
    # A synthetic role makes membership deterministic even after catalogue edits.
    role = JobRole(name="Review " + uuid4().hex)
    db.add(role)
    db.flush()
    s.required_job_role_id = role.id
    people = [db.get_one(User, actor(db, f"employee.{n:02}").id) for n in (1, 2, 3, 4)]
    people[2].is_active = False
    for u in people[:3]:
        db.add(Qualification(user_id=u.id, job_role_id=role.id))
    for u in (people[0], people[1], people[3]):
        db.add(
            AvailabilitySubmission(
                shift_slot_id=s.id,
                employee_id=u.id,
                is_available=u == people[0],
                submitted_at=c.now,
            )
        )
    result = submissions(c, week.id, s.id)
    assert result["weekly_schedule_id"] == week.id
    assert result["shift_slot_id"] == s.id
    expected = [
        {"employee_id": u.id, "full_name": u.full_name, "is_active": u.is_active, "mark": mark}
        for u, mark in zip(people[:3], ["AVAILABLE", "UNAVAILABLE", None], strict=True)
    ]
    assert result["items"] == sorted(
        expected, key=lambda item: (str(item["full_name"]).lower(), str(item["employee_id"]))
    )


def override(*rules: RuleCode) -> Override:
    return Override(confirmed=True, justification="  Urgent shift cover  ", rule_codes=list(rules))


def recorded(
    db: Session, w: WeeklySchedule, slot: ShiftSlot | None = None, offer: HandoffOffer | None = None
) -> AuditEntry:
    key = offer.id if offer else slot.id if slot else w.id
    return db.scalars(
        select(AuditEntry).where(
            AuditEntry.action == "EMERGENCY_OVERRIDE", AuditEntry.entity_id == key
        )
    ).one()


@pytest.mark.parametrize("before,after", [(1, 2), (1, None), (None, 1)])
def test_req_over_09_12_locked_assignment_audit(
    db: Session, week: WeeklySchedule, before: int | None, after: int | None
) -> None:
    """REQ-OVER-09.1, REQ-OVER-09.3, REQ-OVER-09.4, REQ-OVER-09.5, REQ-OVER-09.12"""
    c = context(db, week)
    set_state(week, "LOCKED", c.now)
    old = actor(db, f"employee.{before:02}") if before else None
    new = actor(db, f"employee.{after:02}") if after else None
    s = slot(db, week, old)
    result = wf.assign(
        db,
        c.actor,
        week,
        s,
        Assignment(employee_id=new.id if new else None, override=override()),
        c.now,
    )
    assert result["override_applied"]
    entry = recorded(db, week, s)
    assert entry.actor_user_id == c.actor.id
    assert entry.entity_type == "SHIFT_SLOT"
    assert entry.details == {
        "covered_action": "ASSIGN",
        "schedule_status": "LOCKED",
        "weekly_schedule_id": str(week.id),
        "shift_slot_id": str(s.id),
        "previous_employee_id": str(old.id) if old else None,
        "employee_id": str(new.id) if new else None,
        "handoff_offer_id": None,
        "rule_codes": [],
        "justification": "Urgent shift cover",
    }


def test_req_over_09_8_rejected_override_writes_nothing(db: Session, week: WeeklySchedule) -> None:
    """REQ-OVER-09.8"""
    c = context(db, week)
    set_state(week, "LOCKED", c.now)
    old = actor(db, "employee.01")
    s = slot(db, week, old)
    with pytest.raises(Problem) as rejected:
        wf.assign(
            db,
            c.actor,
            week,
            s,
            Assignment(employee_id=None, override=override(RuleCode.R1_ROLE_MATCH)),
            c.now,
        )
    assert rejected.value.status == 409
    assert s.assigned_employee_id == old.id
    assert db.scalar(select(AuditEntry).where(AuditEntry.entity_id == s.id)) is None


def test_req_over_09_10_publish_snapshot(db: Session, week: WeeklySchedule) -> None:
    """REQ-OVER-09.3, REQ-OVER-09.10, REQ-OVER-09.11"""
    c = context(db, week)
    week.status = wf.OPEN
    slot(db, week, actor(db, "employee.08"))
    wf.publish(db, c.actor, week, c.now, override(RuleCode.R1_ROLE_MATCH))
    details = recorded(db, week).details
    assert details["covered_action"] == "PUBLISH" and details["schedule_status"] == wf.OPEN
    assert details["rule_codes"] == ["R1_ROLE_MATCH"]
    assert all(
        details[k] is None
        for k in ("previous_employee_id", "employee_id", "handoff_offer_id", "shift_slot_id")
    )
    assert sorted(db.scalars(select(AuditEntry.action).where(AuditEntry.entity_id == week.id))) == [
        "EMERGENCY_OVERRIDE",
        "SCHEDULE_PUBLISHED",
    ]


def test_req_over_09_12_handoff_records_both_parties(db: Session, week: WeeklySchedule) -> None:
    """REQ-OVER-09.3, REQ-OVER-09.10, REQ-OVER-09.11, REQ-OVER-09.12"""
    c = context(db, week)
    set_state(week, "PUBLISHED", c.now)
    old, new = actor(db, "employee.01"), actor(db, "employee.02")
    s = slot(db, week, old)
    slot(db, week, new)
    o = HandoffOffer(
        shift_slot_id=s.id,
        offering_employee_id=old.id,
        claimant_id=new.id,
        status="CLAIMED",
        created_at=c.now,
    )
    db.add(o)
    db.flush()
    handoffs.act(db, c.actor, o.id, "approve", c.now, override(RuleCode.R2_NO_OVERLAP))
    details = recorded(db, week, s, o).details
    assert details["covered_action"] == "APPROVE_HANDOFF"
    assert details["previous_employee_id"] == str(old.id) and details["employee_id"] == str(new.id)
    assert details["shift_slot_id"] == str(s.id) and details["handoff_offer_id"] == str(o.id)
    assert details["rule_codes"] == ["R2_NO_OVERLAP"]
    assert sorted(db.scalars(select(AuditEntry.action).where(AuditEntry.entity_id == o.id))) == [
        "EMERGENCY_OVERRIDE",
        "HANDOFF_APPROVED",
    ]
