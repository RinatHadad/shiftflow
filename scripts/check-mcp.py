"""Run inside the backend container after publishing a demo week."""

import asyncio
import os
from datetime import date

import httpx
from app.core.db import engine
from app.core.settings import business_zone
from app.models.tables import WeeklySchedule
from app.repositories import scheduling
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import select
from sqlalchemy.orm import Session


async def verify() -> None:
    url = os.environ["MCP_SERVER_URL"]
    with Session(engine()) as db:
        week = db.scalar(
            select(WeeklySchedule)
            .where(WeeklySchedule.status.in_(["PUBLISHED", "LOCKED"]))
            .order_by(WeeklySchedule.week_start_date.desc())
        )
        if not week:
            raise RuntimeError("Publish a demo schedule first.")
        fields = {"weekly_schedule_id": str(week.id)}
        policy = scheduling.policy_row(db)
        expected = [
            scheduling.serialize(v)
            for v in scheduling.findings(db, week, business_zone(), policy)
        ]
        gaps = scheduling.gaps(db, week)
        year = week.week_start_date.year
    async with httpx.AsyncClient(timeout=10) as http:
        assert (await http.post(url, json={})).status_code == 401
        print("No bearer token → 401")
        http.headers["Authorization"] = "Bearer " + os.environ["MCP_AUTH_TOKEN"]
        async with (
            streamable_http_client(url, http_client=http) as (read, write, _),
            ClientSession(read, write) as session,
        ):
            await session.initialize()
            names = {t.name for t in (await session.list_tools()).tools}
            assert names == {
                "check_rule_violations",
                "check_staffing_gaps",
                "get_public_holidays",
            }
            for name, key, reference in (
                ("check_rule_violations", "violations", expected),
                ("check_staffing_gaps", "staffing_gaps", gaps),
            ):
                result = await session.call_tool(name, fields)
                assert not result.isError and result.structuredContent is not None
                assert result.structuredContent[key] == reference
                print(name, "matches the application read")
            events = await session.call_tool(
                "get_public_holidays",
                {
                    "start_date": str(date(year, 1, 1)),
                    "end_date": str(date(year, 12, 31)),
                },
            )
            if events.isError or not events.structuredContent:
                raise RuntimeError(
                    "Holiday provider unavailable. Verify again when online."
                )
            print(
                "get_public_holidays",
                year,
                len(events.structuredContent["holidays"]),
                "entries",
            )


asyncio.run(verify())
