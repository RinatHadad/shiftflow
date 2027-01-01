"""Pure rule engine shared by HTTP services and read-only MCP diagnostics."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from operator import attrgetter
from uuid import UUID
from zoneinfo import ZoneInfo

from .enums import RuleCode
from .policy import PolicyValues
from .time_rules import local_date_of, work_week_start
from .violations import Violation, round_hours, sort_violations


@dataclass(frozen=True, slots=True)
class ShiftSpan:
    slot_id: UUID
    employee_id: UUID
    start: datetime
    end: datetime
    required_job_role_id: UUID

    def __post_init__(self) -> None:
        if (
            any(t.utcoffset() != timedelta() for t in (self.start, self.end))
            or self.end <= self.start
        ):
            raise ValueError("Expected a positive UTC interval")


type Pair = tuple[ShiftSpan, ShiftSpan]
_order = attrgetter("start", "end", "slot_id")


def check_role_match(span: ShiftSpan, held: frozenset[UUID]) -> Violation | None:
    if span.required_job_role_id in held:
        return None
    return Violation(RuleCode.R1_ROLE_MATCH, span.employee_id, (span.slot_id,))


def find_overlaps(spans: Sequence[ShiftSpan]) -> tuple[Pair, ...]:
    """One employee. A long interval may overlap several later intervals."""
    ordered = sorted(spans, key=_order)
    pairs = []
    for i, left in enumerate(ordered):
        for j in range(i + 1, len(ordered)):
            if ordered[j].start >= left.end:
                break
            pairs.append((left, ordered[j]))
    return tuple(pairs)


def find_rest_pairs(spans: Sequence[ShiftSpan]) -> tuple[Pair, ...]:
    """Use both neighbours. Nested intervals can have the same next shift."""
    by_start = sorted(spans, key=_order)
    by_end = sorted(spans, key=attrgetter("end", "start", "slot_id"))
    starts = [s.start for s in by_start]
    ends = [s.end for s in by_end]
    pairs: set[Pair] = set()
    for s in by_start:
        nxt = bisect_left(starts, s.end)
        prev = bisect_right(ends, s.start) - 1
        if nxt < len(starts):
            pairs.add((s, by_start[nxt]))
        if prev >= 0:
            pairs.add((by_end[prev], s))
    return tuple(sorted(pairs, key=lambda pair: (_order(pair[0]), _order(pair[1]))))


def check_min_rest(spans: Sequence[ShiftSpan], min_rest_hours: int) -> tuple[Violation, ...]:
    return tuple(
        Violation(
            RuleCode.R3_MIN_REST,
            a.employee_id,
            (a.slot_id, b.slot_id),
            round_hours(b.start - a.end),
            Decimal(min_rest_hours),
        )
        for a, b in find_rest_pairs(spans)
        if b.start - a.end < timedelta(hours=min_rest_hours)
    )


def check_weekly_cap(
    spans: Sequence[ShiftSpan], cap_hours: int, tz: ZoneInfo
) -> tuple[Violation, ...]:
    groups: dict[tuple[UUID, date], list[ShiftSpan]] = defaultdict(list)
    for s in sorted(spans, key=_order):
        groups[s.employee_id, work_week_start(local_date_of(s.start, tz))].append(s)
    findings = []
    for (employee, _), group in groups.items():
        total = sum((s.end - s.start for s in group), timedelta())
        if total > timedelta(hours=cap_hours):
            findings.append(
                Violation(
                    RuleCode.R4_WEEKLY_CAP,
                    employee,
                    tuple(s.slot_id for s in group),
                    round_hours(total),
                    Decimal(cap_hours),
                )
            )
    return sort_violations(findings)


def evaluate_scope(
    spans: Sequence[ShiftSpan],
    qualifications: Mapping[UUID, frozenset[UUID]],
    policy: PolicyValues,
    tz: ZoneInfo,
    scope_slot_ids: AbstractSet[UUID],
) -> tuple[Violation, ...]:
    if len({s.slot_id for s in spans}) != len(spans):
        raise ValueError("Duplicate slot ID")
    groups: dict[UUID, list[ShiftSpan]] = defaultdict(list)
    items = []
    for s in spans:
        groups[s.employee_id].append(s)
        if s.slot_id in scope_slot_ids:
            missing = check_role_match(s, qualifications.get(s.employee_id, frozenset()))
            if missing:
                items.append(missing)
    for employee, group in groups.items():
        if not any(s.slot_id in scope_slot_ids for s in group):
            continue
        for a, b in find_overlaps(group):
            if a.slot_id in scope_slot_ids or b.slot_id in scope_slot_ids:
                items.append(Violation(RuleCode.R2_NO_OVERLAP, employee, (a.slot_id, b.slot_id)))
        items.extend(
            v
            for v in check_min_rest(group, policy.min_rest_hours)
            if not scope_slot_ids.isdisjoint(v.shift_slot_ids)
        )
        items.extend(
            v
            for v in check_weekly_cap(group, policy.weekly_hour_cap, tz)
            if not scope_slot_ids.isdisjoint(v.shift_slot_ids)
        )
    return sort_violations(items)
