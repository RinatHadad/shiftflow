import asyncio
import hmac
from datetime import date
from typing import Any
from uuid import UUID

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.clock import SystemClock
from app.core.db import engine
from app.core.settings import business_zone, secret
from app.models.tables import WeeklySchedule
from app.repositories import scheduling as reads
from app.schemas.contracts import Holidays

from .provider import fetch

token = secret("MCP_AUTH_TOKEN")
mcp = FastMCP(
    "shift-holiday-ops-mcp",
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["mcp:8001", "127.0.0.1:*", "localhost:*"],
        allowed_origins=["http://localhost:*", "http://127.0.0.1:*"],
    ),
)
local = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True))
async def get_public_holidays(start_date: date, end_date: date) -> Holidays:
    """Return Israeli holiday names and dates within a single 366-day interval."""
    if not (
        2000 <= start_date.year <= end_date.year <= 2100 and 0 <= (end_date - start_date).days < 366
    ):
        raise ValueError("VALIDATION_ERROR")
    try:
        return await asyncio.wait_for(fetch(start_date, end_date), timeout=5)
    except (ValueError, AttributeError, TypeError, KeyError, TimeoutError, httpx.HTTPError):
        raise ValueError("PROVIDER_ERROR") from None


def snapshot(weekly_schedule_id: UUID, *, rules: bool) -> dict[str, Any]:
    try:
        with Session(engine(True)) as db:
            db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            week = db.get(WeeklySchedule, weekly_schedule_id)
            if not week:
                raise LookupError
            tz = business_zone()
            policy = reads.policy_row(db)
            states = reads.due(db, week, policy.lock_offset_hours, SystemClock().now(), tz)
            state = states[-1] if states else week.status
            result: dict[str, Any] = {"weekly_schedule_id": str(week.id), "lifecycle_state": state}
            if rules:
                result["violations"] = [
                    reads.serialize(v) for v in reads.findings(db, week, tz, policy)
                ]
            else:
                result["staffing_gaps"] = (
                    reads.gaps(db, week) if state in ("PUBLISHED", "LOCKED") else []
                )
            return result
    except LookupError:
        raise ValueError("NOT_FOUND") from None
    except (SQLAlchemyError, ValueError):
        raise ValueError("PROVIDER_ERROR") from None


@mcp.tool(annotations=local)
def check_staffing_gaps(weekly_schedule_id: UUID) -> dict[str, Any]:
    """List unfilled slots on a published or locked schedule."""
    return snapshot(weekly_schedule_id, rules=False)


@mcp.tool(annotations=local)
def check_rule_violations(weekly_schedule_id: UUID) -> dict[str, Any]:
    """Evaluate ShiftFlow scheduling rules without changing state."""
    return snapshot(weekly_schedule_id, rules=True)


class Gate(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not hmac.compare_digest(
            request.headers.get("authorization", "").encode(), f"Bearer {token}".encode()
        ):
            return JSONResponse({"code": "UNAUTHENTICATED"}, 401)
        return await call_next(request)


app = mcp.streamable_http_app()
app.add_middleware(Gate)
