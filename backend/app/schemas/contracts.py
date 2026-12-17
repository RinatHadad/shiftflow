from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    field_validator,
)

from app.domain.enums import RuleCode


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class Actor(Input):
    id: UUID
    full_name: str
    system_role: str


class ScheduleCreate(Input):
    week_start_date: date


class SlotCreate(Input):
    start_time: AwareDatetime
    end_time: AwareDatetime
    required_job_role_id: UUID


class SlotUpdate(Input):
    start_time: AwareDatetime | None = None
    end_time: AwareDatetime | None = None
    required_job_role_id: UUID | None = None


class Override(Input):
    confirmed: StrictBool
    justification: str
    rule_codes: list[RuleCode]

    @field_validator("justification")
    @classmethod
    def reason(cls, v: str) -> str:
        if not 1 <= len(v.strip()) <= 500:
            raise ValueError("An operational justification is required")
        return v.strip()


class EmergencyOverrideDetails(Input):
    covered_action: Literal["PUBLISH", "ASSIGN", "APPROVE_HANDOFF"]
    schedule_status: str = Field(pattern=r"^(OPEN_FOR_AVAILABILITY|PUBLISHED|LOCKED)$")
    weekly_schedule_id: UUID
    shift_slot_id: UUID | None
    previous_employee_id: UUID | None
    employee_id: UUID | None
    handoff_offer_id: UUID | None
    rule_codes: list[RuleCode]
    justification: str = Field(min_length=1, max_length=500)


class Publish(Input):
    override: Override | None = None


class Assignment(Publish):
    employee_id: UUID | None


class Mark(Input):
    mark: Literal["AVAILABLE", "UNAVAILABLE"]


class Offer(Input):
    shift_slot_id: UUID


class Reject(Input):
    reason: str | None = Field(None, max_length=500)


class Policy(Input):
    min_rest_hours: StrictInt = Field(ge=0, le=24)
    weekly_hour_cap: StrictInt = Field(ge=1, le=80)
    lock_offset_hours: StrictInt = Field(ge=0, le=168)


class Refresh(Input):
    calendar_year: StrictInt = Field(ge=2000, le=2100)


class HolidayItem(Input):
    date: date
    name: str = Field(min_length=1, max_length=200)


class Holidays(Input):
    holidays: list[HolidayItem] = Field(max_length=100)
