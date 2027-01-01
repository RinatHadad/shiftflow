from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import Problem
from app.core.security import csrf_valid, decode_session, dummy, verify_password
from app.models.tables import FailedLogin, User
from app.schemas.contracts import Actor, Login


def identify(
    db: Session, session: str, now: datetime, write: bool, header: str, cookie: str
) -> Actor:
    token = decode_session(session, now)
    user = db.get(User, token[0]) if token else None
    if not user or not user.is_active or not token:
        raise Problem(401)
    if write and not csrf_valid(header, cookie, token[1]):
        raise Problem(403, "Reload and try again", "CSRF_FAILED")
    return Actor.model_validate(user, from_attributes=True)


def login(db: Session, body: Login, now: datetime) -> Actor | None:
    user = db.scalar(
        select(User).where(User.email == body.email.strip().lower()).with_for_update(key_share=True)
    )
    if not user or not user.is_active or (user.locked_until and now < user.locked_until):
        verify_password(body.password, dummy)
        return None
    match = FailedLogin.user_id == user.id
    if not verify_password(body.password, user.password_hash):
        db.execute(
            delete(FailedLogin).where(
                match, FailedLogin.attempted_at <= now - timedelta(minutes=15)
            )
        )
        db.add(FailedLogin(user_id=user.id, attempted_at=now))
        if (
            db.scalar(
                select(func.count())
                .select_from(FailedLogin)
                .where(match, FailedLogin.attempted_at <= now)
            )
            or 0
        ) >= 5:
            user.locked_until = now + timedelta(minutes=15)
        return None
    db.execute(delete(FailedLogin).where(match))
    user.locked_until = None
    return Actor.model_validate(user, from_attributes=True)
