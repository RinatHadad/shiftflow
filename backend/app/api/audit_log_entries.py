"""U1 is a staff collection. U2–U5 reject all single-entry operations."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.db import engine
from app.core.errors import Problem
from app.services import reports
from app.services.workflow import Row

from .access import Staff, TimeSource, identify

router = APIRouter(prefix="/audit-log-entries")


@router.get("")
def log(c: Staff) -> Row:
    return reports.log(c.db, c.actor)


def check_session(request: Request, clock: TimeSource) -> None:
    # Unlike normal business routes, a rejected attempt must never settle a schedule.
    with Session(engine()) as db:
        identify(request, db, clock.now())


@router.get("/{entry_id}", status_code=405, dependencies=[Depends(check_session)])
@router.put("/{entry_id}", status_code=405, dependencies=[Depends(check_session)])
@router.patch("/{entry_id}", status_code=405, dependencies=[Depends(check_session)])
@router.delete("/{entry_id}", status_code=405, dependencies=[Depends(check_session)])
def entry_not_offered(entry_id: str) -> None:
    # Deliberately accept arbitrary IDs and declare no body. Never look up the entry.
    raise Problem(405)
