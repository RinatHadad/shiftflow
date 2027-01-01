import os
import unicodedata
from datetime import date
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.schemas.contracts import HolidayItem, Holidays


class Feed(BaseModel):
    items: list[dict[str, Any]] = Field(max_length=5000)


def parse_hebcal(payload: bytes, start: date, end: date) -> Holidays:
    rows = []
    for item in Feed.model_validate_json(payload).items:
        if item.get("category") != "holiday":
            continue
        name = item["title"]
        title = item.get("title_orig", name).replace("’", "'").casefold()
        if item.get("yomtov") is not True and not (
            item.get("subcat") == "modern" and title == "yom haatzma'ut"
        ):
            continue
        day = date.fromisoformat(item["date"])
        if not start <= day <= end:
            raise ValueError("Unexpected date")
        clean = " ".join(
            "".join(
                c for c in name if unicodedata.category(c) not in {"Cc", "Cf", "Zl", "Zp"}
            ).split()
        )
        rows.append(HolidayItem(date=day, name=clean))
    return Holidays(holidays=sorted(rows, key=lambda item: (item.date, item.name)))


async def fetch(start: date, end: date) -> Holidays:
    params = {
        "v": "1",
        "cfg": "json",
        "i": "on",
        "maj": "on",
        "mod": "on",
        "leyning": "off",
        "start": start.isoformat(),
        "end": end.isoformat(),
    }
    async with httpx.AsyncClient(timeout=5) as client:
        response = await client.get(os.environ["HEBCAL_API_BASE_URL"], params=params)
        response.raise_for_status()
        return parse_hebcal(response.content, start, end)
