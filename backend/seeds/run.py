from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.clock import SystemClock
from app.core.db import engine
from app.core.security import hasher
from app.core.settings import secret
from app.domain.policy import DEFAULT_POLICY
from app.models.tables import JobRole, Qualification, SchedulingPolicy, User

EMPLOYEES = [
    "Brannok Ilves",
    "Quillon Dray",
    "Sorrel Vandemere",
    "Tamsin Oarwick",
    "Jorvik Penhallow",
    "Ismera Blenkarn",
    "Halvard Mintoft",
    "Perrin Ashgrove",
]


def load(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(813501)"))
    if db.scalar(select(User.id).limit(1)):
        return
    pwd = secret("SEED_ACCOUNT_PASSWORD")
    roles = [JobRole(name=name) for name in ("Barista", "Cashier", "Shift Lead")]
    db.add_all(roles)
    policy = DEFAULT_POLICY
    db.add(
        SchedulingPolicy(
            min_rest_hours=policy.min_rest_hours,
            weekly_hour_cap=policy.weekly_hour_cap,
            lock_offset_hours=policy.lock_offset_hours,
            updated_at=SystemClock().now(),
        )
    )
    people = [
        ("hr.admin", "Zelka Verrin", "HR_ADMIN"),
        ("manager.a", "Torvan Elmsley", "SHIFT_MANAGER"),
        ("manager.b", "Pelida Marrowby", "SHIFT_MANAGER"),
    ] + [(f"employee.{i:02}", name, "EMPLOYEE") for i, name in enumerate(EMPLOYEES, 1)]
    for prefix, name, role in people:
        user = User(
            email=f"{prefix}@example.com",
            full_name=name,
            system_role=role,
            password_hash=hasher.hash(pwd),
        )
        db.add(user)
        db.flush()
        if role == "EMPLOYEE":
            index = int(prefix.split(".")[1]) - 1
            for pos in [(0,), (0, 1), (0, 2), (1,), (2,), (1, 2), (0, 1, 2), ()][index]:
                db.add(Qualification(user_id=user.id, job_role_id=roles[pos].id))


if __name__ == "__main__":
    with Session(engine()) as db, db.begin():
        load(db)
