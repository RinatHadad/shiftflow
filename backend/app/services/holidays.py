from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.integrations.holiday_client import fetch_year
from app.models.tables import Holiday, Retrieval


def status(row: Retrieval | None, now: datetime) -> str:
    if row is None or row.last_success_at is None:
        return "NO_DATA"
    if not row.last_attempt_succeeded or now - row.last_success_at > timedelta(days=30):
        return "STALE"
    return "FRESH"


def refresh(db: Session, year: int, now: datetime, force: bool = False) -> str:
    db.execute(text("SELECT pg_advisory_xact_lock(8103, :year)"), {"year": year})
    row = db.get(Retrieval, year)
    if not force and status(row, now) == "FRESH":
        return "FRESH"
    data = fetch_year(year)
    if row is None:
        row = Retrieval(calendar_year=year)
        db.add(row)
    row.last_attempt_at = now
    row.last_attempt_succeeded = data is not None
    if data is not None:
        row.last_success_at = now
        by_day: dict[date, set[str]] = defaultdict(set)
        for event in data.holidays:
            by_day[event.date].add(event.name)
        db.execute(
            delete(Holiday).where(
                Holiday.holiday_date.between(date(year, 1, 1), date(year, 12, 31))
            )
        )
        for d, names in by_day.items():
            label = ""
            for name in sorted(names, key=lambda n: (n.casefold(), n)):
                merged = f"{label}; {name}" if label else name
                if len(merged) <= 200:
                    label = merged
            db.add(Holiday(holiday_date=d, name=label, fetched_at=now))
    db.flush()
    return status(row, now)


def covered(day: date) -> list[int]:
    return sorted({day.year, (day + timedelta(days=6)).year})


def dates(db: Session, day: date) -> set[date]:
    return set(
        db.scalars(
            select(Holiday.holiday_date).where(
                Holiday.holiday_date.between(day, day + timedelta(days=6))
            )
        )
    )
