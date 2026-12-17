import asyncio
import os
from datetime import date

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import McpError

from app.core.settings import secret
from app.schemas.contracts import Holidays


async def lookup(year: int) -> Holidays:
    async with (
        asyncio.timeout(8),
        httpx.AsyncClient(
            headers={"Authorization": "Bearer " + secret("MCP_AUTH_TOKEN")}, timeout=8
        ) as http,
        streamable_http_client(os.environ["MCP_SERVER_URL"], http_client=http) as (
            read,
            write,
            _,
        ),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        result = await client.call_tool(
            "get_public_holidays",
            {
                "start_date": date(year, 1, 1).isoformat(),
                "end_date": date(year, 12, 31).isoformat(),
            },
        )
        if result.isError:
            raise ValueError("Holiday lookup failed")
        data = Holidays.model_validate(result.structuredContent)
        if any(
            h.date.year != year or not h.name.strip() or not h.name.isprintable()
            for h in data.holidays
        ):
            raise ValueError("Invalid response")
        return data


def fetch_year(year: int) -> Holidays | None:
    try:
        return asyncio.run(lookup(year))
    except (ValueError, TimeoutError, httpx.HTTPError, OSError, ExceptionGroup, McpError):
        # Transport errors, invalid data and provider failure all use the existing cache.
        return None
