from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Problem
from app.core.settings import business_zone
from app.models.tables import HandoffOffer, ShiftSlot, User
from app.repositories import scheduling as reads
from app.schemas.contracts import Actor, Override
from app.services import holidays
from app.services.workflow import (
    ACTIVE,
    Row,
    audit,
    authorize,
    eligible,
    lock_people,
    mini,
    require_state,
    schedule,
    slot_view,
)


def as_view(db: Session, user: Actor, offer: HandoffOffer) -> Row:
    s = db.get(ShiftSlot, offer.shift_slot_id)
    assert s
    week = schedule(db, s.weekly_schedule_id)
    slot = slot_view(db, s, holidays.dates(db, week.week_start_date))
    slot.pop("id")
    common: Row = {"id": offer.id, "status": offer.status, "shift_slot": slot}
    staff = user.system_role != "EMPLOYEE"
    if not staff and user.id not in (offer.offering_employee_id, offer.claimant_id):
        if offer.status != "OPEN" or not eligible(db, user.id, s):
            raise Problem(403)
        return common
    owner = db.get(User, offer.offering_employee_id)
    assert owner
    claimant = db.get(User, offer.claimant_id) if offer.claimant_id else None
    common.update(
        rejection_reason=offer.rejection_reason, cancellation_source=offer.cancellation_source
    )
    if staff:
        common.update(
            shift_slot_id=s.id,
            weekly_schedule_id=week.id,
            offering_employee=mini(owner),
            claimant=mini(claimant) if claimant else None,
            created_at=offer.created_at,
            resolved_at=offer.resolved_at,
            reviewed_by_id=offer.reviewed_by_id,
        )
    else:
        mine = user.id == owner.id
        other = claimant if mine else owner
        common.update(
            my_role="OFFERING" if mine else "CLAIMANT",
            other_party_display_name=other.full_name if other else None,
        )
    return common


def offers(db: Session, user: Actor, kind: str) -> Row:
    query = select(HandoffOffer).order_by(HandoffOffer.created_at.desc())
    if kind == "open":
        query = query.where(
            HandoffOffer.status == "OPEN", HandoffOffer.offering_employee_id != user.id
        )
    if kind == "mine":
        query = query.where(HandoffOffer.offering_employee_id == user.id)
    if kind == "claims":
        query = query.where(HandoffOffer.claimant_id == user.id)
    items = []
    for offer in db.scalars(query):
        slot = db.get(ShiftSlot, offer.shift_slot_id)
        if kind != "open" or (slot and eligible(db, user.id, slot)):
            items.append(as_view(db, user, offer))
    return {"items": items}


def offer_shift(db: Session, user: Actor, slot_id: UUID, now: datetime) -> Row:
    slot = db.get(ShiftSlot, slot_id, with_for_update={"nowait": True})
    if not slot:
        raise Problem(404)
    if slot.assigned_employee_id != user.id:
        raise Problem(403)
    require_state(schedule(db, slot.weekly_schedule_id), *ACTIVE)
    if slot.start_time <= now:
        raise Problem(409)
    offer = HandoffOffer(shift_slot_id=slot_id, offering_employee_id=user.id, created_at=now)
    db.add(offer)
    db.flush()
    return as_view(db, user, offer)


def act(
    db: Session,
    user: Actor,
    oid: UUID,
    action: str,
    now: datetime,
    override: Override | None = None,
    reason: str | None = None,
) -> Row:
    # All contenders lock the same offer. Re-read state after acquiring the row.
    o = db.get(HandoffOffer, oid, with_for_update={"nowait": True})
    if not o:
        raise Problem(404)
    slot = db.get(ShiftSlot, o.shift_slot_id, with_for_update={"nowait": True})
    assert slot
    week = schedule(db, slot.weekly_schedule_id, lock=True)
    if action == "cancel" and o.offering_employee_id != user.id:
        raise Problem(403)
    if action == "claim" and (o.offering_employee_id == user.id or not eligible(db, user.id, slot)):
        raise Problem(403)
    require_state(week, *ACTIVE)
    if (
        o.status not in ("OPEN", "CLAIMED")
        or slot.start_time <= now
        or slot.assigned_employee_id != o.offering_employee_id
    ):
        raise Problem(409)
    if action == "claim":
        if o.status != "OPEN":
            raise Problem(409)
        o.status = "CLAIMED"
        o.claimant_id = user.id
        return as_view(db, user, o)
    if action == "cancel":
        o.status = "CANCELLED"
        o.cancellation_source = "EMPLOYEE"
    else:
        if o.status != "CLAIMED" or not o.claimant_id:
            raise Problem(409)
        o.reviewed_by_id = user.id
        if action == "approve":
            lock_people(db, {o.claimant_id, o.offering_employee_id})
            requester = db.get(User, o.claimant_id)
            if not requester or not requester.is_active:
                raise Problem(409)
            findings = reads.findings(
                db, week, business_zone(), reads.policy_row(db, True), slot, o.claimant_id
            )
            slot.assigned_via_override = authorize(
                db,
                user,
                now,
                week,
                findings,
                override,
                slot=slot,
                employee_id=o.claimant_id,
                handoff=o,
            )
            slot.assigned_employee_id = o.claimant_id
            o.status = "APPROVED"
        elif action == "reject":
            o.rejection_reason = (reason or "").strip() or None
            o.status = "REJECTED"
        else:
            raise Problem(404)
    o.resolved_at = now
    audit(
        db,
        user,
        now,
        "HANDOFF_" + o.status,
        "HANDOFF_OFFER",
        o.id,
        shift_slot_id=str(slot.id),
        offering_employee_id=str(o.offering_employee_id),
        claimant_id=str(o.claimant_id) if o.claimant_id else None,
    )
    return as_view(db, user, o)
