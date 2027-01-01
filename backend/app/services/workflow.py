"""Transaction-scoped schedule and offer operations. No commits here."""

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.errors import Problem
from app.core.settings import business_zone
from app.domain.lifecycle import valid_slot
from app.domain.time_rules import is_sunday, local_date_of, work_week_bounds
from app.domain.violations import Violation
from app.models.tables import (
    AuditEntry,
    AvailabilitySubmission,
    HandoffOffer,
    JobRole,
    OverrideEmployee,
    Qualification,
    Retrieval,
    ShiftSlot,
    User,
    WeeklySchedule,
)
from app.repositories import scheduling as reads
from app.schemas.contracts import Actor, Assignment, EmergencyOverrideDetails, Override, SlotCreate
from app.services import holidays

type Row = dict[str, Any]
OPEN = "OPEN_FOR_AVAILABILITY"
ACTIVE = ("PUBLISHED", "LOCKED")


def audit(
    db: Session,
    actor: Actor | None,
    now: datetime,
    action: str,
    entity: str,
    identifier: UUID,
    **details: Any,
) -> None:
    db.add(
        AuditEntry(
            timestamp_utc=now,
            actor_type="USER" if actor else "SYSTEM",
            actor_user_id=actor.id if actor else None,
            action=action,
            entity_type=entity,
            entity_id=identifier,
            details=details,
        )
    )


def settle(db: Session, now: datetime) -> None:
    """Persist due changes in a short transaction before the main request."""
    policy = reads.policy_row(db)
    for week in db.scalars(
        select(WeeklySchedule).where(WeeklySchedule.status.in_(ACTIVE)).order_by(WeeklySchedule.id)
    ):

        def pending(w: WeeklySchedule) -> list[str]:
            return reads.due(db, w, policy.lock_offset_hours, now, business_zone())

        if pending(week):
            db.refresh(week, with_for_update=True)
            for state in pending(week):
                audit(
                    db,
                    None,
                    now,
                    "SCHEDULE_" + state,
                    "WEEKLY_SCHEDULE",
                    week.id,
                    previous_status=week.status,
                    new_status=state,
                )
                week.status = state
    expired = (
        select(HandoffOffer)
        .join(ShiftSlot, ShiftSlot.id == HandoffOffer.shift_slot_id)
        .where(HandoffOffer.status.in_(("OPEN", "CLAIMED")), ShiftSlot.start_time <= now)
        .with_for_update(of=HandoffOffer)
    )
    for offer in db.scalars(expired):
        offer.status = "EXPIRED"
        offer.resolved_at = now
        audit(
            db,
            None,
            now,
            "HANDOFF_EXPIRED",
            "HANDOFF_OFFER",
            offer.id,
            shift_slot_id=str(offer.shift_slot_id),
        )


def schedule(db: Session, identifier: UUID, *, lock: bool = False) -> WeeklySchedule:
    q = select(WeeklySchedule).where(WeeklySchedule.id == identifier)
    week = db.scalar(q.with_for_update(nowait=True) if lock else q)
    if not week:
        raise Problem(404)
    return week


def require_state(week: WeeklySchedule, *states: str) -> None:
    if week.status not in states:
        raise Problem(409, "This action is unavailable in the current schedule state.")


def get_slot(db: Session, week: WeeklySchedule, sid: UUID) -> ShiftSlot:
    slot = db.get(ShiftSlot, sid)
    if not slot or slot.weekly_schedule_id != week.id:
        raise Problem(404)
    return slot


def role_view(role: JobRole) -> Row:
    return {"id": role.id, "name": role.name, "is_active": role.is_active}


def mini(user: User) -> Row:
    return {"id": user.id, "full_name": user.full_name}


def slot_view(db: Session, s: ShiftSlot, flags: set[date], staff: bool = False) -> Row:
    day = local_date_of(s.start_time, business_zone())
    role = db.get(JobRole, s.required_job_role_id)
    assert role
    out: Row = {
        "id": s.id,
        "start_time": s.start_time,
        "end_time": s.end_time,
        "start_date": day,
        "required_job_role": role_view(role),
        "is_holiday_shift": day in flags,
    }
    if staff:
        employee = db.get(User, s.assigned_employee_id) if s.assigned_employee_id else None
        out.update(
            assigned_employee=mini(employee) if employee else None,
            assigned_via_override=s.assigned_via_override,
        )
    return out


def summary(week: WeeklySchedule) -> Row:
    return {"id": week.id, "week_start_date": week.week_start_date, "status": week.status}


def detail(db: Session, actor: Actor, week: WeeklySchedule, now: datetime) -> Row:
    employee = actor.system_role == "EMPLOYEE"
    if employee and week.status == "DRAFT":
        raise Problem(403)
    data = summary(week)
    data.update(
        is_read_only=actor.system_role != "SHIFT_MANAGER" or week.status == "COMPLETED",
        business_timezone=business_zone().key,
    )
    if not employee:
        data.update(
            published_at=week.published_at,
            weekly_hour_cap_at_publish=week.weekly_hour_cap_at_publish,
            holiday_status=[
                {"calendar_year": y, "status": holidays.status(db.get(Retrieval, y), now)}
                for y in holidays.covered(week.week_start_date)
            ],
        )
    flags = holidays.dates(db, week.week_start_date)
    if not employee:
        data["holiday_dates"] = sorted(flags)
    data["shift_slots"] = [
        slot_view(db, s, flags, not employee)
        for s in reads.slots(db, week)
        if not employee or (week.status != OPEN and s.assigned_employee_id == actor.id)
    ]
    return data


def create_week(db: Session, actor: Actor, day: date, now: datetime) -> Row:
    if (
        not is_sunday(day)
        or not 2000 <= day.year < 2100
        or work_week_bounds(day, business_zone())[0] <= now
    ):
        raise Problem(422, "Choose a future Sunday.")
    week = WeeklySchedule(week_start_date=day)
    db.add(week)
    db.flush()
    for year in holidays.covered(day):
        holidays.refresh(db, year, now)
    return detail(db, actor, week, now)


def save_slot(
    db: Session, week: WeeklySchedule, body: SlotCreate, slot: ShiftSlot | None = None
) -> Row:
    require_state(week, "DRAFT")
    start, end = body.start_time.astimezone(UTC), body.end_time.astimezone(UTC)
    if not valid_slot(start, end, week.week_start_date, business_zone()):
        raise Problem(
            422, "Start inside this week and use a duration over zero and at most 24 hours."
        )
    role = db.get(
        JobRole, body.required_job_role_id, with_for_update={"read": True, "nowait": True}
    )
    if not role:
        raise Problem(404)
    if not role.is_active:
        raise Problem(409)
    slot = slot or ShiftSlot(weekly_schedule_id=week.id)
    slot.start_time, slot.end_time, slot.required_job_role_id = start, end, role.id
    db.add(slot)
    db.flush()
    return slot_view(db, slot, holidays.dates(db, week.week_start_date), True)


def lock_people(db: Session, ids: set[UUID]) -> None:
    if ids:
        list(
            db.scalars(
                select(User.id)
                .where(User.id.in_(ids))
                .order_by(User.id)
                .with_for_update(key_share=True)
            )
        )


def authorize(
    db: Session,
    actor: Actor,
    now: datetime,
    week: WeeklySchedule,
    violations: tuple[Violation, ...],
    override: Override | None,
    *,
    slot: ShiftSlot | None = None,
    employee_id: UUID | None = None,
    handoff: HandoffOffer | None = None,
) -> bool:
    """Capture immutable identifiers before mutating the locked rows."""
    # Approved handoffs remain allowed while locked. Direct edits need an override.
    locked = week.status == "LOCKED" and handoff is None
    codes = sorted({v.rule_code for v in violations})
    reported = [reads.serialize(v) for v in violations]
    if not override:
        if locked:
            raise Problem(409, "Locked schedule. An emergency override is required.")
        if violations:
            raise Problem(
                422,
                "Resolve the scheduling violations before proceeding.",
                "RULE_VIOLATION",
                violations=reported,
            )
        return False
    if sorted({v.value for v in override.rule_codes}) != codes:
        raise Problem(
            409, "Findings changed. Review them again.", "OVERRIDE_MISMATCH", violations=reported
        )
    if not override.confirmed:
        raise Problem(422, "Confirm the emergency override.")
    if not locked and not violations:
        return False
    if handoff:
        assert slot and slot.id == handoff.shift_slot_id
        entity, identifier = "HANDOFF_OFFER", handoff.id
    elif slot:
        entity, identifier = "SHIFT_SLOT", slot.id
    else:
        entity, identifier = "WEEKLY_SCHEDULE", week.id
    details = EmergencyOverrideDetails(
        covered_action="APPROVE_HANDOFF" if handoff else "ASSIGN" if slot else "PUBLISH",
        schedule_status=week.status,
        weekly_schedule_id=week.id,
        shift_slot_id=slot.id if slot else None,
        previous_employee_id=slot.assigned_employee_id if slot else None,
        employee_id=employee_id,
        handoff_offer_id=handoff.id if handoff else None,
        rule_codes=codes,
        justification=override.justification,
    )
    audit(
        db, actor, now, "EMERGENCY_OVERRIDE", entity, identifier, **details.model_dump(mode="json")
    )
    return True


def assign(
    db: Session,
    actor: Actor,
    week: WeeklySchedule,
    slot: ShiftSlot,
    body: Assignment,
    now: datetime,
) -> Row:
    if week.status == "COMPLETED" or slot.start_time <= now:
        raise Problem(409, "This shift can no longer be changed.")
    db.refresh(slot, with_for_update={"nowait": True})
    uid = body.employee_id
    lock_people(db, {i for i in (uid, slot.assigned_employee_id) if i})
    if uid:
        user = db.get(User, uid)
        if not user or user.system_role != "EMPLOYEE":
            raise Problem(404)
        if not user.is_active:
            raise Problem(409)
    problems = reads.findings(db, week, business_zone(), reads.policy_row(db, True), slot, uid)
    applied = False
    if week.status in ACTIVE:
        applied = authorize(
            db,
            actor,
            now,
            week,
            problems,
            body.override,
            slot=slot,
            employee_id=uid,
        )
    elif body.override:
        raise Problem(409, "Overrides apply only after publication.")
    if slot.assigned_employee_id != uid:
        existing = db.scalar(
            select(HandoffOffer)
            .where(
                HandoffOffer.shift_slot_id == slot.id, HandoffOffer.status.in_(("OPEN", "CLAIMED"))
            )
            .with_for_update(nowait=True)
        )
        if existing:
            existing.status = "CANCELLED"
            existing.cancellation_source = "SYSTEM"
            existing.resolved_at = now
            audit(
                db,
                None,
                now,
                "HANDOFF_CANCELLED",
                "HANDOFF_OFFER",
                existing.id,
                shift_slot_id=str(slot.id),
            )
    slot.assigned_employee_id = uid
    slot.assigned_via_override = applied and uid is not None
    warning = uid and db.scalar(
        select(AvailabilitySubmission).where(
            AvailabilitySubmission.shift_slot_id == slot.id,
            AvailabilitySubmission.employee_id == uid,
            AvailabilitySubmission.is_available.is_(False),
        )
    )
    return {
        "shift_slot": slot_view(db, slot, holidays.dates(db, week.week_start_date), True),
        "validation_findings": [reads.serialize(v) for v in problems],
        "availability_warnings": [
            {"code": "EMPLOYEE_MARKED_UNAVAILABLE", "employee_id": uid, "shift_slot_id": slot.id}
        ]
        if warning
        else [],
        "override_applied": applied,
        "overridden_rule_codes": sorted({v.rule_code for v in problems}) if applied else [],
    }


def publish(
    db: Session, actor: Actor, week: WeeklySchedule, now: datetime, override: Override | None
) -> Row:
    require_state(week, OPEN)
    rows = reads.slots(db, week)
    if not rows:
        raise Problem(422, "Add at least one shift.")
    if override and any(s.start_time <= now for s in rows):
        raise Problem(409)
    lock_people(db, {s.assigned_employee_id for s in rows if s.assigned_employee_id})
    policy = reads.policy_row(db, True)
    problems = reads.findings(db, week, business_zone(), policy)
    applied = authorize(db, actor, now, week, problems, override)
    if applied:
        db.add_all(
            OverrideEmployee(weekly_schedule_id=week.id, employee_id=i)
            for i in {v.employee_id for v in problems}
        )
    week.status = "PUBLISHED"
    week.published_at = now
    week.weekly_hour_cap_at_publish = policy.weekly_hour_cap
    audit(
        db,
        actor,
        now,
        "SCHEDULE_PUBLISHED",
        "WEEKLY_SCHEDULE",
        week.id,
        weekly_hour_cap_at_publish=policy.weekly_hour_cap,
    )
    return {
        "weekly_schedule": detail(db, actor, week, now),
        "override_applied": applied,
        "overridden_rule_codes": sorted({v.rule_code for v in problems}),
    }


def staffing_gaps(db: Session, week: WeeklySchedule) -> Row:
    gaps = reads.gap_slots(db, week)
    flags = holidays.dates(db, week.week_start_date) if gaps else set()
    return {
        "weekly_schedule_id": week.id,
        "status": week.status,
        "items": [slot_view(db, s, flags) for s, _ in gaps],
    }


def submissions(db: Session, slot: ShiftSlot) -> Row:
    # Join the current qualification roster first. Missing responses stay null,
    # while former role holders' historical marks stay private.
    q = (
        select(User, AvailabilitySubmission.is_available)
        .join(Qualification, Qualification.user_id == User.id)
        .outerjoin(
            AvailabilitySubmission,
            and_(
                AvailabilitySubmission.employee_id == User.id,
                AvailabilitySubmission.shift_slot_id == slot.id,
            ),
        )
        .where(
            User.system_role == "EMPLOYEE", Qualification.job_role_id == slot.required_job_role_id
        )
        .order_by(func.lower(User.full_name), User.id)
    )
    return {
        "weekly_schedule_id": slot.weekly_schedule_id,
        "shift_slot_id": slot.id,
        "items": [
            {
                "employee_id": u.id,
                "full_name": u.full_name,
                "is_active": u.is_active,
                "mark": None if available is None else "AVAILABLE" if available else "UNAVAILABLE",
            }
            for u, available in db.execute(q)
        ],
    }


def eligible(db: Session, uid: UUID, slot: ShiftSlot) -> bool:
    return db.get(Qualification, (uid, slot.required_job_role_id)) is not None


def marks(db: Session, slot: ShiftSlot) -> dict[UUID, str]:
    return {
        a.employee_id: "AVAILABLE" if a.is_available else "UNAVAILABLE"
        for a in db.scalars(
            select(AvailabilitySubmission).where(AvailabilitySubmission.shift_slot_id == slot.id)
        )
    }


def availability(db: Session, actor: Actor, week: WeeklySchedule) -> Row:
    require_state(week, OPEN)
    flags = holidays.dates(db, week.week_start_date)
    rows = [
        {**slot_view(db, s, flags), "my_mark": marks(db, s).get(actor.id)}
        for s in reads.slots(db, week)
        if eligible(db, actor.id, s)
    ]
    return {"weekly_schedule_id": week.id, "business_timezone": business_zone().key, "items": rows}


def submit(
    db: Session, actor: Actor, week: WeeklySchedule, slot: ShiftSlot, mark: str, now: datetime
) -> Row:
    if not eligible(db, actor.id, slot):
        raise Problem(403)
    require_state(week, OPEN)
    row = db.scalar(
        select(AvailabilitySubmission).where(
            AvailabilitySubmission.employee_id == actor.id,
            AvailabilitySubmission.shift_slot_id == slot.id,
        )
    )
    row = row or AvailabilitySubmission(employee_id=actor.id, shift_slot_id=slot.id)
    row.is_available = mark == "AVAILABLE"
    row.submitted_at = now
    db.add(row)
    return {"shift_slot_id": slot.id, "mark": mark, "submitted_at": now}
