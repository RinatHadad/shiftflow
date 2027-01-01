from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.domain.lifecycle import transitions, valid_slot
from app.domain.policy import DEFAULT_POLICY
from app.domain.rules import (
    ShiftSpan,
    check_min_rest,
    check_weekly_cap,
    evaluate_scope,
    find_overlaps,
)
from app.domain.time_rules import work_week_bounds
from app.mcp_server.provider import parse_hebcal

zone = ZoneInfo("Asia/Jerusalem")
employee, role = UUID(int=77), UUID(int=88)
start = datetime(2027, 1, 3, 6, tzinfo=UTC)


def shift(index: int, offset: int, length: int = 8) -> ShiftSpan:
    at = start + timedelta(hours=offset)
    return ShiftSpan(UUID(int=index), employee, at, at + timedelta(hours=length), role)


@pytest.mark.parametrize(
    ("gap", "bad"), [(28799, True), (28800, False), (28801, False), (0, True), (-1, False)]
)
def test_req_rule_03_exact_rest(gap: int, bad: bool) -> None:
    """REQ-RULE-03, REQ-RULE-06. Subtract first, round for display."""
    a, b = shift(1, 0), shift(2, 16)
    b = replace(b, start=a.end + timedelta(seconds=gap))
    results = check_min_rest([b, a], 8)
    assert bool(results) == bad
    if gap == 28799:
        assert results[0].measured_hours == Decimal("8.00")
        assert results[0].shift_slot_ids == (a.slot_id, b.slot_id)


def test_req_rule_02_non_adjacent() -> None:
    """REQ-RULE-02. A overlaps B and C, B only touches C."""
    a, b, c = shift(1, 0, 10), shift(2, 2, 1), shift(3, 3, 2)
    assert find_overlaps([c, b, a]) == ((a, b), (a, c))


def test_req_rule_01_role_scope() -> None:
    """REQ-RULE-01, REQ-RULE-05. Scope and employee boundaries."""
    a, b = shift(1, 0), replace(shift(2, 1), employee_id=UUID(int=78))
    assert (
        evaluate_scope([a, b], {employee: frozenset({role})}, DEFAULT_POLICY, zone, {a.slot_id})
        == ()
    )
    got = evaluate_scope([a, b], {}, DEFAULT_POLICY, zone, {a.slot_id})
    assert [v.rule_code for v in got] == ["R1_ROLE_MATCH"]
    assert got[0].employee_id == employee


def test_req_rule_04_week_and_cap() -> None:
    """REQ-RULE-04. Saturday overnight belongs to its local start week."""
    shifts = [shift(1, 0, 18), shift(2, 48, 16), shift(3, 158), shift(4, 170)]
    assert not check_weekly_cap(shifts, 42, zone)
    shifts[2] = replace(shifts[2], end=shifts[2].end + timedelta(seconds=1))
    (violation,) = check_weekly_cap(shifts, 42, zone)
    assert violation.measured_hours == Decimal("42.00")
    assert violation.shift_slot_ids == tuple(s.slot_id for s in shifts[:3])


@pytest.mark.parametrize(("day", "hours"), [(date(2026, 3, 22), 167), (date(2026, 10, 25), 169)])
def test_req_rule_04_clock_change(day: date, hours: int) -> None:
    """REQ-RULE-04. Jerusalem clock changes preserve elapsed time."""
    low, high = work_week_bounds(day, zone)
    assert high - low == timedelta(hours=hours)


def test_req_sched_05_deadlines() -> None:
    """REQ-SCHED-03, REQ-SCHED-05. Lock inclusive, completion strictly after both ends."""
    sunday = start.date()
    low, high = work_week_bounds(sunday, zone)
    deadline = low - timedelta(days=1)
    last = high + timedelta(hours=3)
    assert valid_slot(low, low + timedelta(days=1), sunday, zone)
    assert not valid_slot(high, last, sunday, zone)
    assert transitions("PUBLISHED", sunday, last, 24, deadline, zone) == ["LOCKED"]
    assert not transitions("LOCKED", sunday, last, 24, last, zone)
    assert transitions("PUBLISHED", sunday, last, 24, last + timedelta(seconds=1), zone) == [
        "LOCKED",
        "COMPLETED",
    ]


def test_req_hol_01_filter() -> None:
    """REQ-HOL-01. Only qualifying holidays are included."""
    data = b'{"items":[{"category":"holiday","title":"Test","date":"2027-01-03","yomtov":true},{"category":"holiday","title":"Minor"}]}'
    assert parse_hebcal(data, start.date(), start.date()).holidays[0].name == "Test"
