"""Schedule reads shared with the read-only MCP role."""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.lifecycle import transitions
from app.domain.policy import PolicyValues
from app.domain.rules import ShiftSpan, evaluate_scope
from app.domain.time_rules import work_week_bounds
from app.domain.violations import Violation
from app.models.tables import JobRole, Qualification, SchedulingPolicy, ShiftSlot, WeeklySchedule


def policy_row(db: Session, lock: bool = False) -> SchedulingPolicy:
    query = select(SchedulingPolicy)
    return db.scalars(query.with_for_update(read=True) if lock else query).one()


def slots(db: Session, week: WeeklySchedule) -> list[ShiftSlot]:
    return list(
        db.scalars(
            select(ShiftSlot)
            .where(ShiftSlot.weekly_schedule_id == week.id)
            .order_by(ShiftSlot.start_time, ShiftSlot.id)
        )
    )


def qualifications(db: Session, ids: set[UUID]) -> dict[UUID, frozenset[UUID]]:
    grouped: dict[UUID, set[UUID]] = defaultdict(set)
    for user, role in db.execute(
        select(Qualification.user_id, Qualification.job_role_id).where(
            Qualification.user_id.in_(ids)
        )
    ):
        grouped[user].add(role)
    return {user: frozenset(roles) for user, roles in grouped.items()}


def findings(
    db: Session,
    week: WeeklySchedule,
    tz: ZoneInfo,
    policy: SchedulingPolicy,
    candidate: ShiftSlot | None = None,
    employee: UUID | None = None,
) -> tuple[Violation, ...]:
    current = slots(db, week)
    owners = (
        {s.assigned_employee_id for s in current if s.assigned_employee_id}
        if candidate is None
        else ({employee} if employee else set())
    )
    if not owners:
        return ()
    lower, upper = work_week_bounds(week.week_start_date, tz)
    context = db.scalars(
        select(ShiftSlot).where(
            ShiftSlot.assigned_employee_id.in_(owners),
            ShiftSlot.start_time >= lower - timedelta(days=2),
            ShiftSlot.start_time < upper + timedelta(days=2),
        )
    )
    spans = [
        ShiftSpan(s.id, s.assigned_employee_id, s.start_time, s.end_time, s.required_job_role_id)
        for s in context
        if s.assigned_employee_id and s != candidate
    ]
    scope = {s.id for s in current}
    if candidate and employee:
        scope = {candidate.id}
        spans.append(
            ShiftSpan(
                candidate.id,
                employee,
                candidate.start_time,
                candidate.end_time,
                candidate.required_job_role_id,
            )
        )
    values = PolicyValues(policy.min_rest_hours, policy.weekly_hour_cap, policy.lock_offset_hours)
    return evaluate_scope(spans, qualifications(db, owners), values, tz, scope)


def serialize(v: Violation) -> dict[str, Any]:
    result: dict[str, Any] = {
        "employee_id": str(v.employee_id),
        "rule_code": v.rule_code.value,
        "shift_slot_ids": [str(x) for x in v.shift_slot_ids],
    }
    if v.measured_hours is not None and v.limit_hours is not None:
        result.update(measured_hours=float(v.measured_hours), limit_hours=float(v.limit_hours))
    return result


def due(db: Session, week: WeeklySchedule, offset: int, now: datetime, tz: ZoneInfo) -> list[str]:
    last = db.scalar(
        select(func.max(ShiftSlot.end_time)).where(ShiftSlot.weekly_schedule_id == week.id)
    )
    return transitions(week.status, week.week_start_date, last, offset, now, tz)


def gap_slots(
    db: Session, week: WeeklySchedule, effective_status: str | None = None
) -> list[tuple[ShiftSlot, JobRole]]:
    """Filter both interfaces here. MCP computes lifecycle changes without writing them."""
    if (effective_status or week.status) not in ("PUBLISHED", "LOCKED"):
        return []
    q = (
        select(ShiftSlot, JobRole)
        .join(JobRole, JobRole.id == ShiftSlot.required_job_role_id)
        .where(ShiftSlot.weekly_schedule_id == week.id, ShiftSlot.assigned_employee_id.is_(None))
        .order_by(ShiftSlot.start_time, ShiftSlot.id)
    )
    return [(slot, role) for slot, role in db.execute(q)]


def gaps(
    db: Session, week: WeeklySchedule, effective_status: str | None = None
) -> list[dict[str, Any]]:
    return [
        {
            "shift_slot_id": str(s.id),
            "start_time": s.start_time.isoformat(),
            "end_time": s.end_time.isoformat(),
            "required_job_role_id": str(s.required_job_role_id),
            "required_job_role_name": role.name,
        }
        for s, role in gap_slots(db, week, effective_status)
    ]
