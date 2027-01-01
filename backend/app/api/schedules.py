from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.errors import Problem
from app.core.settings import business_zone
from app.models.tables import ShiftSlot, WeeklySchedule
from app.repositories import scheduling as reads
from app.schemas import contracts as dto
from app.services import workflow as wf
from app.services.workflow import Row

from .access import Employee, Manager, SignedIn, Staff

router = APIRouter(prefix="/weekly-schedules")
WEEK = "/{schedule_id}"
SLOTS = WEEK + "/shift-slots"
SLOT = SLOTS + "/{slot_id}"


@router.get("")
def weeks(
    c: SignedIn,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> Row:
    q = select(WeeklySchedule)
    if c.actor.system_role == "EMPLOYEE":
        q = q.where(WeeklySchedule.status != "DRAFT")
    total = c.db.scalar(select(func.count()).select_from(q.subquery()))
    data = c.db.scalars(
        q.order_by(WeeklySchedule.week_start_date.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    weeks_on_page = data.all()
    items = [wf.summary(w) for w in weeks_on_page]
    if weeks_on_page and c.actor.system_role != "EMPLOYEE":
        grouped = (
            select(ShiftSlot.weekly_schedule_id, func.count())
            .where(ShiftSlot.weekly_schedule_id.in_([w.id for w in weeks_on_page]))
            .group_by(ShiftSlot.weekly_schedule_id)
        )
        counts = {week_id: count for week_id, count in c.db.execute(grouped)}
        for item, week in zip(items, weeks_on_page, strict=True):
            item.update(
                shift_slot_count=counts.get(week.id, 0),
                published_at=week.published_at,
                weekly_hour_cap_at_publish=week.weekly_hour_cap_at_publish,
            )
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "business_timezone": business_zone().key,
    }


@router.post("", status_code=201)
def create(c: Manager, body: dto.ScheduleCreate) -> Row:
    return wf.create_week(c.db, c.actor, body.week_start_date, c.now)


@router.get(WEEK)
def detail(c: SignedIn, schedule_id: UUID) -> Row:
    return wf.detail(c.db, c.actor, wf.schedule(c.db, schedule_id), c.now)


@router.post(SLOTS, status_code=201)
def add(c: Manager, schedule_id: UUID, body: dto.SlotCreate) -> Row:
    return wf.save_slot(c.db, wf.schedule(c.db, schedule_id, lock=True), body)


@router.patch(SLOT)
def edit(c: Manager, schedule_id: UUID, slot_id: UUID, body: dto.SlotUpdate) -> Row:
    w = wf.schedule(c.db, schedule_id, lock=True)
    s = wf.get_slot(c.db, w, slot_id)
    changes = body.model_dump(exclude_unset=True)
    if not changes or None in changes.values():
        raise Problem(422)
    data = dto.SlotCreate.model_validate(s, from_attributes=True).model_copy(update=changes)
    return wf.save_slot(c.db, w, data, s)


@router.delete(SLOT, status_code=204)
def remove(c: Manager, schedule_id: UUID, slot_id: UUID) -> None:
    w = wf.schedule(c.db, schedule_id, lock=True)
    wf.require_state(w, "DRAFT")
    c.db.delete(wf.get_slot(c.db, w, slot_id))


@router.put(SLOT + "/assignment")
def assign(c: Manager, schedule_id: UUID, slot_id: UUID, body: dto.Assignment) -> Row:
    w = wf.schedule(c.db, schedule_id, lock=True)
    return wf.assign(c.db, c.actor, w, wf.get_slot(c.db, w, slot_id), body, c.now)


@router.post(WEEK + "/open-availability")
def open_availability(c: Manager, schedule_id: UUID, body: dto.Input | None = None) -> Row:
    w = wf.schedule(c.db, schedule_id, lock=True)
    wf.require_state(w, "DRAFT")
    if not reads.slots(c.db, w):
        raise Problem(422, "Add a shift before opening availability.")
    w.status = wf.OPEN
    return wf.detail(c.db, c.actor, w, c.now)


@router.post(WEEK + "/publish")
def publish(c: Manager, schedule_id: UUID, body: dto.Publish | None = None) -> Row:
    w = wf.schedule(c.db, schedule_id, lock=True)
    return wf.publish(c.db, c.actor, w, c.now, body.override if body else None)


@router.get(WEEK + "/validation")
def validate(c: Staff, schedule_id: UUID) -> Row:
    w = wf.schedule(c.db, schedule_id)
    v = reads.findings(c.db, w, business_zone(), reads.policy_row(c.db))
    return {
        "weekly_schedule_id": w.id,
        "validation_findings": [reads.serialize(item) for item in v],
    }


@router.get(WEEK + "/staffing-gaps")
def staffing(c: Staff, schedule_id: UUID) -> Row:
    w = wf.schedule(c.db, schedule_id)
    return wf.staffing_gaps(c.db, w)


@router.get(WEEK + "/availability")
def available(c: Employee, schedule_id: UUID) -> Row:
    w = wf.schedule(c.db, schedule_id)
    if w.status == "DRAFT":
        raise Problem(403)
    return wf.availability(c.db, c.actor, w)


@router.put(SLOT + "/availability")
def mark(c: Employee, schedule_id: UUID, slot_id: UUID, body: dto.Mark) -> Row:
    w = wf.schedule(c.db, schedule_id, lock=True)
    if w.status == "DRAFT":
        raise Problem(403)
    return wf.submit(c.db, c.actor, w, wf.get_slot(c.db, w, slot_id), body.mark, c.now)


@router.get(SLOT + "/availability-submissions")
def submissions(c: Staff, schedule_id: UUID, slot_id: UUID) -> Row:
    w = wf.schedule(c.db, schedule_id)
    if w.status == "DRAFT":
        raise Problem(409)
    s = wf.get_slot(c.db, w, slot_id)
    return wf.submissions(c.db, s)
