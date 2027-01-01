from datetime import date, datetime
from typing import Any, ClassVar
from uuid import UUID, uuid4

from sqlalchemy import TIMESTAMP, Identity
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map: ClassVar[dict[Any, Any]] = {datetime: TIMESTAMP(timezone=True)}


class Identified:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)


class User(Identified, Base):
    __tablename__ = "users"
    full_name: Mapped[str]
    email: Mapped[str]
    password_hash: Mapped[str]
    system_role: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)
    locked_until: Mapped[datetime | None]


class FailedLogin(Identified, Base):
    __tablename__ = "failed_logins"
    user_id: Mapped[UUID]
    attempted_at: Mapped[datetime]


class JobRole(Identified, Base):
    __tablename__ = "job_roles"
    name: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)


class Qualification(Base):
    __tablename__ = "user_job_roles"
    user_id: Mapped[UUID] = mapped_column(primary_key=True)
    job_role_id: Mapped[UUID] = mapped_column(primary_key=True)


class SchedulingPolicy(Identified, Base):
    __tablename__ = "scheduling_policy"
    min_rest_hours: Mapped[int]
    weekly_hour_cap: Mapped[int]
    lock_offset_hours: Mapped[int]
    updated_at: Mapped[datetime]
    updated_by: Mapped[UUID | None]


class WeeklySchedule(Identified, Base):
    __tablename__ = "weekly_schedules"
    week_start_date: Mapped[date]
    status: Mapped[str] = mapped_column(default="DRAFT")
    published_at: Mapped[datetime | None]
    weekly_hour_cap_at_publish: Mapped[int | None]


class ShiftSlot(Identified, Base):
    __tablename__ = "shift_slots"
    weekly_schedule_id: Mapped[UUID]
    start_time: Mapped[datetime]
    end_time: Mapped[datetime]
    required_job_role_id: Mapped[UUID]
    assigned_employee_id: Mapped[UUID | None]
    assigned_via_override: Mapped[bool] = mapped_column(default=False)


class AvailabilitySubmission(Identified, Base):
    __tablename__ = "availability_submissions"
    shift_slot_id: Mapped[UUID]
    employee_id: Mapped[UUID]
    is_available: Mapped[bool]
    submitted_at: Mapped[datetime]


class HandoffOffer(Identified, Base):
    __tablename__ = "handoff_offers"
    shift_slot_id: Mapped[UUID]
    offering_employee_id: Mapped[UUID]
    claimant_id: Mapped[UUID | None]
    reviewed_by_id: Mapped[UUID | None]
    status: Mapped[str] = mapped_column(default="OPEN")
    created_at: Mapped[datetime]
    resolved_at: Mapped[datetime | None]
    rejection_reason: Mapped[str | None]
    cancellation_source: Mapped[str | None]


class Holiday(Identified, Base):
    __tablename__ = "public_holidays"
    holiday_date: Mapped[date]
    name: Mapped[str]
    fetched_at: Mapped[datetime]


class Retrieval(Base):
    __tablename__ = "holiday_retrievals"
    calendar_year: Mapped[int] = mapped_column(primary_key=True)
    last_attempt_at: Mapped[datetime]
    last_attempt_succeeded: Mapped[bool]
    last_success_at: Mapped[datetime | None]


class OverrideEmployee(Base):
    __tablename__ = "publication_override_employees"
    weekly_schedule_id: Mapped[UUID] = mapped_column(primary_key=True)
    employee_id: Mapped[UUID] = mapped_column(primary_key=True)


class AuditEntry(Identified, Base):
    __tablename__ = "audit_log_entries"
    seq: Mapped[int] = mapped_column(Identity(always=True))
    timestamp_utc: Mapped[datetime]
    actor_type: Mapped[str]
    actor_user_id: Mapped[UUID | None]
    action: Mapped[str]
    entity_type: Mapped[str]
    entity_id: Mapped[UUID]
    details: Mapped[dict[str, Any]] = mapped_column(JSONB)
