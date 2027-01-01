from uuid import UUID

from fastapi import APIRouter

from app.core.errors import Problem
from app.models.tables import HandoffOffer
from app.schemas import contracts as dto
from app.services import handoffs as h
from app.services.workflow import Row

from .access import Employee, Manager, SignedIn, Staff

router = APIRouter(prefix="/handoff-offers")


@router.post("", status_code=201)
def offer(c: Employee, body: dto.Offer) -> Row:
    return h.offer_shift(c.db, c.actor, body.shift_slot_id, c.now)


@router.get("")
def all_offers(c: Staff) -> Row:
    return h.offers(c.db, c.actor, "all")


@router.get("/open")
def available(c: Employee) -> Row:
    return h.offers(c.db, c.actor, "open")


@router.get("/mine")
def mine(c: Employee) -> Row:
    return h.offers(c.db, c.actor, "mine")


@router.get("/claims")
def claims(c: Employee) -> Row:
    return h.offers(c.db, c.actor, "claims")


@router.get("/{offer_id}")
def detail(c: SignedIn, offer_id: UUID) -> Row:
    o = c.db.get(HandoffOffer, offer_id)
    if not o:
        raise Problem(404)
    return h.as_view(c.db, c.actor, o)


@router.post("/{offer_id}/claim")
def claim(c: Employee, offer_id: UUID) -> Row:
    return h.act(c.db, c.actor, offer_id, "claim", c.now)


@router.post("/{offer_id}/cancel")
def cancel(c: Employee, offer_id: UUID) -> Row:
    return h.act(c.db, c.actor, offer_id, "cancel", c.now)


@router.post("/{offer_id}/approve")
def approve(c: Manager, offer_id: UUID, body: dto.Publish | None = None) -> Row:
    return h.act(c.db, c.actor, offer_id, "approve", c.now, body.override if body else None)


@router.post("/{offer_id}/reject")
def reject(c: Manager, offer_id: UUID, body: dto.Reject | None = None) -> Row:
    return h.act(c.db, c.actor, offer_id, "reject", c.now, reason=body.reason if body else None)
