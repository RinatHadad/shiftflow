"""Deterministic reference weeks for the isolated performance environment."""

import argparse
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import engine
from app.core.security import dummy
from app.models.tables import JobRole, Qualification, ShiftSlot, User, WeeklySchedule


def ref_id(name: str) -> UUID:
    return uuid5(NAMESPACE_URL, "https://example.com/shiftflow/perf/" + name)


def email(index: int) -> str:
    return f"load.{index:02}@example.com"


@dataclass(frozen=True)
class Sample:
    id: UUID
    user: UUID
    start: datetime
    end: datetime
    role: str


def reference_week(variant: str) -> date:
    if variant not in ("clean", "violations"):
        raise ValueError("Expected clean or violations")
    return date(2040, 1, 1) if variant == "clean" else date(2040, 1, 15)


def build(variant: str) -> list[Sample]:
    sunday = datetime.combine(reference_week(variant), datetime.min.time(), UTC)
    rows = []
    for i in range(200):
        day, person = divmod(i, 30)
        start = sunday + timedelta(days=day, hours=6)
        duration = 6
        role = "Barista"
        if variant == "violations":
            # Each fault belongs to a different employee.
            if i == 0:
                role = "Cashier"
            if i == 31:
                start = sunday + timedelta(hours=9)
            if i == 32:
                start = sunday + timedelta(hours=14)
            if i == 3:
                duration = 7
        rows.append(
            Sample(
                ref_id(f"{variant}/slot/{i}"),
                ref_id(email(person)),
                start,
                start + timedelta(hours=duration),
                role,
            )
        )
    return rows


def load(variant: str) -> UUID:
    db_engine = engine()
    if (
        db_engine.url.database != "shiftflow_test"
        or db_engine.url.host != "127.0.0.1"
        or db_engine.url.port != 15433
    ):
        raise RuntimeError("Use scripts/verify-perf.sh and its isolated database")
    with Session(db_engine) as db, db.begin():
        roles = {r.name: r.id for r in db.scalars(select(JobRole))}
        for i in range(30):
            uid = ref_id(email(i))
            if db.get(User, uid) is None:
                db.add(
                    User(
                        id=uid,
                        full_name=f"Sample {i:02}",
                        email=email(i),
                        password_hash=dummy,
                        system_role="EMPLOYEE",
                    )
                )
        db.flush()
        for i in range(30):
            uid = ref_id(email(i))
            if not db.get(Qualification, (uid, roles["Barista"])):
                db.add(Qualification(user_id=uid, job_role_id=roles["Barista"]))
        wid = ref_id(variant)
        if not db.get(WeeklySchedule, wid):
            db.add(
                WeeklySchedule(
                    id=wid, week_start_date=reference_week(variant), status="OPEN_FOR_AVAILABILITY"
                )
            )
            db.flush()
            db.add_all(
                ShiftSlot(
                    id=r.id,
                    weekly_schedule_id=wid,
                    assigned_employee_id=r.user,
                    required_job_role_id=roles[r.role],
                    start_time=r.start,
                    end_time=r.end,
                )
                for r in build(variant)
            )
    return wid


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", required=True, choices=["clean", "violations"])
    print(load(parser.parse_args().variant))
