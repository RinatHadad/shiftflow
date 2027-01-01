from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.db import engine
from app.core.errors import Problem
from app.schemas.contracts import Actor
from app.services import auth, workflow

SESSION = "shiftflow_session"
CSRF = "shiftflow_csrf"
TimeSource = Annotated[Clock, Depends(get_clock)]


@dataclass
class Context:
    db: Session
    actor: Actor
    now: datetime


def identify(request: Request, db: Session, now: datetime) -> Actor:
    """Authenticate the session and check the write token before any business logic."""
    return auth.identify(
        db,
        request.cookies.get(SESSION, ""),
        now,
        request.method != "GET",
        request.headers.get("X-CSRF-Token", ""),
        request.cookies.get(CSRF, ""),
    )


def access(*roles: str) -> Callable[[Request, Clock], Iterator[Context]]:
    def authenticated(request: Request, clock: TimeSource) -> Iterator[Context]:
        with Session(engine(), expire_on_commit=False) as db:
            now = clock.now()
            actor = identify(request, db, now)
            if roles and actor.system_role not in roles:
                raise Problem(403)
            workflow.settle(db, now)
            db.commit()
            with db.begin():
                yield Context(db, actor, now)

    return authenticated


SignedIn = Annotated[Context, Depends(access(), scope="function")]
Manager = Annotated[Context, Depends(access("SHIFT_MANAGER"), scope="function")]
Staff = Annotated[Context, Depends(access("SHIFT_MANAGER", "HR_ADMIN"), scope="function")]
Employee = Annotated[Context, Depends(access("EMPLOYEE"), scope="function")]
Admin = Annotated[Context, Depends(access("HR_ADMIN"), scope="function")]
