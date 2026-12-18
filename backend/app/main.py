import os
from datetime import date
from uuid import UUID

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.api import audit_log_entries, catalogue, offers, schedules
from app.api.access import CSRF, SESSION, Admin, Employee, Manager, SignedIn, Staff, TimeSource
from app.core.db import engine
from app.core.errors import Problem
from app.core.security import session_tokens
from app.core.settings import allowed_origins, business_zone, session_key
from app.models.tables import JobRole, SchedulingPolicy, User
from app.repositories import scheduling as reads
from app.schemas import contracts as dto
from app.services import auth, holidays, reports
from app.services import workflow as wf
from app.services.workflow import Row

app = FastAPI(title="ShiftFlow", openapi_url=None)
session_key()
business_zone()
origins = allowed_origins()
secure = os.environ["COOKIE_SECURE"].lower() == "true"
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=origins,
    allow_methods=["GET", "PUT", "POST", "DELETE", "PATCH"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)
api = APIRouter(prefix="/api/v1")


@app.exception_handler(Problem)
def failure(request: Request, exc: Problem) -> JSONResponse:
    return JSONResponse({"detail": exc.detail}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = [str(e["loc"][-1]) for e in exc.errors() if e["loc"]]
    return failure(request, Problem(422, "Check the supplied values.", fields=fields))


@app.exception_handler(DBAPIError)
def database_error(request: Request, exc: DBAPIError) -> JSONResponse:
    code = getattr(exc.orig, "sqlstate", None)
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint == "uq_job_roles_name_lower":
        return failure(request, Problem(409, "A Job Role with this name already exists."))
    if isinstance(exc, IntegrityError) or code in ("55P03", "40001", "40P01"):
        return failure(
            request, Problem(409, "Record already exists or has changed. Refresh and try again.")
        )
    return failure(request, Problem(500))


@api.get("/health")
def health() -> Row:
    with Session(engine()) as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


@api.post("/auth/login")
def login(request: Request, response: Response, body: dto.Login, clock: TimeSource) -> dto.Actor:
    if "origin" in request.headers and request.headers["origin"] not in origins:
        raise Problem(403)
    now = clock.now()
    with Session(engine()) as db, db.begin():
        user = auth.login(db, body, now)
    if not user:
        raise Problem(401, "Invalid email or password.", "INVALID_CREDENTIALS")
    token, csrf, ttl = session_tokens(user.id, now)
    response.set_cookie(SESSION, token, max_age=ttl, httponly=True, secure=secure, samesite="lax")
    response.set_cookie(CSRF, csrf, max_age=ttl, secure=secure, samesite="lax")
    return user


@api.post("/auth/logout", status_code=204)
def logout(c: SignedIn, response: Response) -> None:
    for key in (SESSION, CSRF):
        response.delete_cookie(key, httponly=key == SESSION, secure=secure, samesite="lax")


@api.get("/auth/me")
def me(c: SignedIn) -> dto.Actor:
    return c.actor


@api.get("/job-roles")
def roles(c: Staff) -> Row:
    return {
        "items": [wf.role_view(r) for r in c.db.scalars(select(JobRole).order_by(JobRole.name))]
    }


@api.get("/employees")
def employees(c: Staff) -> Row:
    people = list(
        c.db.scalars(
            select(User)
            .where(User.system_role == "EMPLOYEE", User.is_active.is_(True))
            .order_by(User.full_name)
        )
    )
    qualified = reads.qualifications(c.db, {u.id for u in people})
    return {
        "items": [
            {**wf.mini(u), "job_role_ids": sorted(qualified.get(u.id, frozenset()))} for u in people
        ]
    }


@api.get("/scheduling-policy")
def policy(c: Staff) -> dto.Policy:
    return dto.Policy.model_validate(reads.policy_row(c.db), from_attributes=True)


@api.put("/scheduling-policy")
def change_policy(c: Admin, body: dto.Policy) -> dto.Policy:
    row = c.db.scalars(select(SchedulingPolicy).with_for_update(nowait=True)).one()
    old = dto.Policy.model_validate(row, from_attributes=True)
    if old != body:
        for key, value in body.model_dump().items():
            setattr(row, key, value)
        row.updated_by = c.actor.id
        row.updated_at = c.now
        wf.audit(
            c.db,
            c.actor,
            c.now,
            "SCHEDULING_POLICY_UPDATED",
            "SCHEDULING_POLICY",
            row.id,
            previous=old.model_dump(),
            current=body.model_dump(),
        )
    return body


@api.get("/hours-summaries/me")
def mine(c: Employee, week_start: date) -> Row:
    return reports.hours(c.db, c.actor, week_start)


@api.get("/hours-summaries")
def team(c: Staff, week_start: date) -> Row:
    return reports.hours(c.db, c.actor, week_start)


@api.get("/hours-summaries/employees/{user_id}")
def individual(c: Staff, week_start: date, user_id: UUID) -> Row:
    return reports.hours(c.db, c.actor, week_start, user_id)


@api.post("/public-holidays/refresh")
def refresh(c: Manager, body: dto.Refresh) -> Row:
    return {
        "calendar_year": body.calendar_year,
        "status": holidays.refresh(c.db, body.calendar_year, c.now, True),
    }


api.include_router(audit_log_entries.router)
api.include_router(catalogue.router)
api.include_router(schedules.router)
api.include_router(offers.router)
app.include_router(api)
