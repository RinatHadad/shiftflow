import os
from zoneinfo import ZoneInfo


def secret(name: str) -> str:
    value = os.environ[name]
    if not value or (os.environ.get("APP_ENV") != "development" and "replace_with_" in value):
        raise ValueError(f"Configure {name} with a private value")
    return value


def business_zone() -> ZoneInfo:
    return ZoneInfo(os.environ.get("BUSINESS_TIMEZONE", "Asia/Jerusalem"))


def allowed_origins() -> list[str]:
    origins = [v.strip() for v in os.environ["CORS_ORIGINS"].split(",")]
    if any("*" in o or not o.startswith(("https://", "http://")) for o in origins):
        raise ValueError("Explicit CORS origins required")
    return origins


def session_key() -> str:
    key = secret("JWT_SECRET_KEY")
    if len(key) < 32 or os.environ.get("JWT_ALGORITHM") != "HS256":
        raise ValueError("Invalid JWT settings")
    return key
