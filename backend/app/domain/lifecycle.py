from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .time_rules import lock_deadline, work_week_bounds


def transitions(
    state: str, day: date, last_end: datetime | None, offset: int, now: datetime, tz: ZoneInfo
) -> list[str]:
    due = []
    if state == "PUBLISHED" and now >= lock_deadline(day, tz, offset):
        state = "LOCKED"
        due.append(state)
    if (
        state == "LOCKED"
        and now > work_week_bounds(day, tz)[1]
        and (last_end is None or now > last_end)
    ):
        due.append("COMPLETED")
    return due


def valid_slot(start: datetime, end: datetime, day: date, tz: ZoneInfo) -> bool:
    lower, upper = work_week_bounds(day, tz)
    return lower <= start < upper and timedelta() < end - start <= timedelta(hours=24)
