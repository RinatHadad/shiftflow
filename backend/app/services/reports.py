from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Problem
from app.core.settings import business_zone
from app.domain.time_rules import is_sunday, local_date_of
from app.domain.violations import round_hours
from app.models.tables import AuditEntry, OverrideEmployee, User, WeeklySchedule
from app.repositories.scheduling import slots
from app.schemas.contracts import Actor

from .holidays import dates
from .workflow import Row


def hours(db: Session, actor: Actor, day: date, uid: UUID | None = None) -> Row:
    if not is_sunday(day):
        raise Problem(422, "Choose a Sunday.")
    if actor.system_role == "EMPLOYEE":
        uid = actor.id
    week = db.scalar(
        select(WeeklySchedule).where(
            WeeklySchedule.week_start_date == day,
            WeeklySchedule.status.in_(("PUBLISHED", "LOCKED", "COMPLETED")),
        )
    )
    people = select(User).where(User.system_role == "EMPLOYEE").order_by(User.full_name, User.id)
    if uid:
        people = people.where(User.id == uid)
    shifts = slots(db, week) if week else []
    flags = dates(db, day)
    data = []
    for person in db.scalars(people):
        own = [s for s in shifts if s.assigned_employee_id == person.id]
        total = sum((s.end_time - s.start_time for s in own), timedelta())
        cap = week.weekly_hour_cap_at_publish if week else None
        left = timedelta(hours=cap or 0) - total
        changed = week and own and db.get(OverrideEmployee, (week.id, person.id))
        data.append(
            {
                "user_id": person.id,
                "display_name": person.full_name,
                "is_deactivated": not person.is_active,
                "total_assigned_hours": round_hours(total),
                "stored_weekly_cap": cap,
                "hours_remaining": round_hours(max(timedelta(), left)) if cap else None,
                "hours_exceeded": round_hours(max(timedelta(), -left)) if cap else None,
                "exceeds_cap": bool(cap and left < timedelta()),
                "holiday_shift_count": sum(
                    local_date_of(s.start_time, business_zone()) in flags for s in own
                ),
                "override_indicator": bool(changed or any(s.assigned_via_override for s in own)),
            }
        )
    result: Row = {"week_start": day}
    if actor.system_role != "EMPLOYEE":
        result["schedule_status"] = week.status if week else None
    if uid:
        if not data:
            raise Problem(404)
        result["row"] = data[0]
    else:
        result["items"] = data
    return result


def log(db: Session, user: Actor) -> Row:
    q = select(AuditEntry).order_by(AuditEntry.timestamp_utc.desc(), AuditEntry.seq.desc())
    if user.system_role == "SHIFT_MANAGER":
        q = q.where(AuditEntry.action != "SCHEDULING_POLICY_UPDATED")
    return {
        "items": [
            {
                "id": e.id,
                "timestamp_utc": e.timestamp_utc,
                "action": e.action,
                "actor_type": e.actor_type,
                "actor_user_id": e.actor_user_id,
                "entity_type": e.entity_type,
                "entity_id": e.entity_id,
                "details": e.details,
            }
            for e in db.scalars(q.limit(100))
        ]
    }
