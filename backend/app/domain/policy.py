from dataclasses import dataclass
from typing import Final

MIN_REST_HOURS_RANGE: Final = (0, 24)
WEEKLY_HOUR_CAP_RANGE: Final = (1, 80)
LOCK_OFFSET_HOURS_RANGE: Final = (0, 168)


@dataclass(frozen=True, slots=True)
class PolicyValues:
    min_rest_hours: int
    weekly_hour_cap: int
    lock_offset_hours: int

    def __post_init__(self) -> None:
        for value, (lo, hi) in (
            (self.min_rest_hours, MIN_REST_HOURS_RANGE),
            (self.weekly_hour_cap, WEEKLY_HOUR_CAP_RANGE),
            (self.lock_offset_hours, LOCK_OFFSET_HOURS_RANGE),
        ):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"Expected integer hours in [{lo}, {hi}]")


DEFAULT_POLICY: Final = PolicyValues(8, 42, 24)
