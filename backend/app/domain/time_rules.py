from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def is_sunday(day: date) -> bool:
    return day.weekday() == 6


def work_week_start(day: date) -> date:
    return day - timedelta(days=(day.weekday() + 1) % 7)


def local_date_of(instant: datetime, tz: ZoneInfo) -> date:
    if instant.utcoffset() is None:
        raise ValueError("Expected an aware timestamp")
    return instant.astimezone(tz).date()


def work_week_bounds(day: date, tz: ZoneInfo) -> tuple[datetime, datetime]:
    sunday = work_week_start(day)
    return (
        datetime.combine(sunday, time.min, tz).astimezone(UTC),
        datetime.combine(sunday + timedelta(days=7), time.min, tz).astimezone(UTC),
    )


def lock_deadline(day: date, tz: ZoneInfo, lock_offset_hours: int) -> datetime:
    return work_week_bounds(day, tz)[0] - timedelta(hours=lock_offset_hours)
