import hashlib
import hmac
import os
import secrets
from datetime import datetime
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.settings import session_key

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe(32))


def verify_password(password: str, encoded: str) -> bool:
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def session_tokens(user_id: UUID, now: datetime) -> tuple[str, str, int]:
    csrf = secrets.token_urlsafe(32)
    ttl = int(os.environ["JWT_EXPIRE_MINUTES"]) * 60
    start = int(now.timestamp())
    encoded = jwt.encode(
        {"sub": str(user_id), "iat": start, "exp": start + ttl, "csrf": digest(csrf)},
        session_key(),
        algorithm="HS256",
    )
    return encoded, csrf, ttl


def decode_session(value: str, now: datetime) -> tuple[UUID, str] | None:
    try:
        payload = jwt.decode(
            value,
            session_key(),
            algorithms=["HS256"],
            options={
                "require": ["sub", "exp", "iat", "csrf"],
                "verify_exp": False,
                "verify_iat": False,
            },
        )
        if (
            type(payload["exp"]) is not int
            or type(payload["iat"]) is not int
            or not isinstance(payload["csrf"], str)
            or not payload["iat"] <= now.timestamp() < payload["exp"]
        ):
            return None
        return UUID(payload["sub"]), payload["csrf"]
    except (jwt.PyJWTError, ValueError, TypeError):
        return None


def csrf_valid(header: str, cookie: str, expected: str) -> bool:
    return (
        bool(header)
        and hmac.compare_digest(header.encode(), cookie.encode())
        and hmac.compare_digest(digest(header), expected)
    )
