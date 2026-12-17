from collections.abc import Iterable
from dataclasses import dataclass
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from .enums import RuleCode


@dataclass(frozen=True, slots=True)
class Violation:
    rule_code: RuleCode
    employee_id: UUID
    shift_slot_ids: tuple[UUID, ...]
    measured_hours: Decimal | None = None
    limit_hours: Decimal | None = None

    def __post_init__(self) -> None:
        if not self.shift_slot_ids or not isinstance(self.rule_code, RuleCode):
            raise ValueError("A violation requires a rule and at least one shift")
        timed = self.rule_code in (RuleCode.R3_MIN_REST, RuleCode.R4_WEEKLY_CAP)
        if any((hours is not None) != timed for hours in (self.measured_hours, self.limit_hours)):
            raise ValueError("Hours are required only for rest and weekly totals")


def round_hours(duration: timedelta) -> Decimal:
    micros = duration // timedelta(microseconds=1)
    return (Decimal(micros) / 3_600_000_000).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def sort_violations(items: Iterable[Violation]) -> tuple[Violation, ...]:
    return tuple(sorted(items, key=lambda v: (v.rule_code, v.employee_id, v.shift_slot_ids)))
