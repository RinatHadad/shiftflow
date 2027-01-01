from uuid import UUID

from fastapi import APIRouter
from pydantic import Field, field_validator
from sqlalchemy import func, select

from app.core.errors import Problem
from app.models.tables import JobRole, Qualification, ShiftSlot, User
from app.schemas.contracts import Input
from app.services.workflow import Row, role_view

from .access import Admin, Context, SignedIn

router = APIRouter()


class Name(Input):
    name: str = Field(max_length=80)

    @field_validator("name")
    @classmethod
    def validate_name(cls, s: str) -> str:
        if not s.strip() or not s.isprintable():
            raise ValueError("Provide a name")
        return s.strip()


class Grant(Input):
    job_role_id: UUID


def lock_role(c: Context, rid: UUID) -> JobRole:
    role = c.db.get(JobRole, rid, with_for_update={"nowait": True})
    if not role:
        raise Problem(404)
    return role


def check_user(c: Context, uid: UUID, edit: bool) -> None:
    if c.actor.system_role == "EMPLOYEE" and c.actor.id != uid:
        raise Problem(403)
    person = c.db.get(User, uid, with_for_update={"nowait": True} if edit else None)
    if not person:
        raise Problem(404)
    if person.system_role != "EMPLOYEE":
        raise Problem(422, "Choose an employee.")


@router.post("/job-roles", status_code=201)
def create(c: Admin, body: Name) -> Row:
    role = JobRole(name=body.name)
    c.db.add(role)
    c.db.flush()
    return role_view(role)


@router.patch("/job-roles/{job_role_id}")
def rename(c: Admin, job_role_id: UUID, body: Name) -> Row:
    role = lock_role(c, job_role_id)
    role.name = body.name
    c.db.flush()
    return role_view(role)


@router.post("/job-roles/{job_role_id}/deactivate")
def deactivate(c: Admin, job_role_id: UUID, body: Input | None = None) -> Row:
    role = lock_role(c, job_role_id)
    count = c.db.scalar(
        select(func.count())
        .select_from(ShiftSlot)
        .where(ShiftSlot.required_job_role_id == job_role_id, ShiftSlot.start_time > c.now)
    )
    if count:
        raise Problem(409, f"Job Role is required by {count} future Shift Slots.")
    role.is_active = False
    return role_view(role)


@router.post("/job-roles/{job_role_id}/reactivate")
def reactivate(c: Admin, job_role_id: UUID, body: Input | None = None) -> Row:
    role = lock_role(c, job_role_id)
    role.is_active = True
    return role_view(role)


@router.get("/users/{user_id}/qualifications")
def held(c: SignedIn, user_id: UUID) -> Row:
    check_user(c, user_id, False)
    roles = c.db.scalars(
        select(JobRole)
        .join(Qualification, Qualification.job_role_id == JobRole.id)
        .where(Qualification.user_id == user_id)
        .order_by(JobRole.name)
    )
    return {"user_id": user_id, "items": [role_view(role) for role in roles]}


@router.post("/users/{user_id}/qualifications", status_code=201)
def add(c: Admin, user_id: UUID, body: Grant) -> Row:
    check_user(c, user_id, True)
    if not lock_role(c, body.job_role_id).is_active:
        raise Problem(409, "Choose an active role.")
    c.db.add(Qualification(user_id=user_id, job_role_id=body.job_role_id))
    c.db.flush()
    return held(c, user_id)


@router.delete("/users/{user_id}/qualifications/{job_role_id}", status_code=204)
def drop(c: Admin, user_id: UUID, job_role_id: UUID) -> None:
    check_user(c, user_id, True)
    item = c.db.get(Qualification, (user_id, job_role_id))
    if not item:
        raise Problem(404)
    if c.db.scalar(
        select(ShiftSlot.id)
        .where(
            ShiftSlot.required_job_role_id == job_role_id,
            ShiftSlot.assigned_employee_id == user_id,
            ShiftSlot.start_time > c.now,
        )
        .limit(1)
    ):
        raise Problem(409, "A future assignment requires this qualification.")
    c.db.delete(item)
