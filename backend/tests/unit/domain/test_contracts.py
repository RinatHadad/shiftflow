import ast
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from itertools import permutations
from pathlib import Path
from typing import cast
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.domain.enums import (
    AuditAction,
    AuditEntityType,
    AvailabilityMark,
    HandoffStatus,
    RuleCode,
    ScheduleStatus,
    SystemRole,
)
from app.domain.lifecycle import transitions
from app.domain.time_rules import local_date_of, lock_deadline, work_week_bounds
from app.domain.violations import Violation, round_hours, sort_violations

person = UUID(int=7)
slots = (UUID(int=1),)
zone = ZoneInfo("Asia/Jerusalem")


def test_req_rule_06_1_violation_has_rule_code_employee_id_and_slot_ids() -> None:
    """REQ-RULE-06.1"""
    v = Violation(RuleCode.R1_ROLE_MATCH, person, slots)
    assert (v.rule_code, v.employee_id, v.shift_slot_ids) == ("R1_ROLE_MATCH", person, slots)


def test_req_rule_06_2_rule_code_must_be_a_rule_code_member() -> None:
    """REQ-RULE-06.2"""
    with pytest.raises(ValueError):
        Violation(cast(RuleCode, "R1_ROLE_MATCH"), person, slots)


def test_req_rule_06_3_hours_required_for_r3_and_r4_and_forbidden_for_r1_and_r2() -> None:
    """REQ-RULE-06.3"""
    for code in RuleCode:
        with pytest.raises(ValueError):
            if code in (RuleCode.R1_ROLE_MATCH, RuleCode.R2_NO_OVERLAP):
                Violation(code, person, slots, Decimal(1), Decimal(2))
            else:
                Violation(code, person, slots)


def test_req_rule_06_3_empty_slot_ids_raise_value_error() -> None:
    """REQ-RULE-06.3"""
    with pytest.raises(ValueError):
        Violation(RuleCode.R1_ROLE_MATCH, person, ())


def test_req_rule_06_5_round_hours_7h59m_is_7_98_7h59m59s_is_8_00_42h01m_is_42_02_and_450s_is_0_13() -> (
    None
):
    """REQ-RULE-06.5"""
    for seconds, expected in [(28740, "7.98"), (28799, "8.00"), (151260, "42.02"), (450, "0.13")]:
        assert round_hours(timedelta(seconds=seconds)) == Decimal(expected)


def test_req_rule_05_11_round_hours_uses_elapsed_timedelta_only() -> None:
    """REQ-RULE-05.11"""
    assert round_hours(timedelta(days=1, seconds=450, microseconds=-1)) == Decimal("24.12")


def test_req_rule_05_7_sort_violations_gives_one_order_for_every_permutation_of_six_items() -> None:
    """REQ-RULE-05.7"""
    expected = (
        Violation(RuleCode.R1_ROLE_MATCH, person, slots),
        Violation(RuleCode.R1_ROLE_MATCH, person, (UUID(int=4),)),
        Violation(RuleCode.R1_ROLE_MATCH, UUID(int=8), slots),
        Violation(RuleCode.R2_NO_OVERLAP, person, slots),
        Violation(RuleCode.R3_MIN_REST, person, slots, Decimal(3), Decimal(8)),
        Violation(RuleCode.R4_WEEKLY_CAP, person, slots, Decimal(43), Decimal(42)),
    )
    for p in permutations(expected):
        assert sort_violations(p) == expected


@pytest.mark.parametrize("offset", [0, 24, 168])
def test_nfr_rel_03_3_lock_deadline_one_second_before_at_and_after(offset: int) -> None:
    """NFR-REL-03.3"""
    week = date(2026, 3, 29)
    deadline = datetime(2026, 3, 28, 21, tzinfo=UTC) - timedelta(hours=offset)
    assert lock_deadline(week, zone, offset) == deadline
    for sec in [-1, 0, 1]:
        assert transitions(
            "PUBLISHED", week, None, offset, deadline + timedelta(seconds=sec), zone
        ) == ([] if sec < 0 else ["LOCKED"])


def test_nfr_rel_03_2_domain_modules_import_no_core_module() -> None:
    """NFR-REL-03.2"""
    for source in (Path(__file__).parents[3] / "app/domain").glob("*.py"):
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node, ast.ImportFrom):
                assert "core" not in (node.module or "").split(".")
            if isinstance(node, ast.Import):
                assert all("core" not in alias.name.split(".") for alias in node.names)


def test_nfr_rel_03_1_business_dates() -> None:
    """NFR-REL-03.1"""
    for day, hours in [(date(2026, 3, 22), 167), (date(2026, 10, 25), 169)]:
        start, end = work_week_bounds(day, zone)
        assert end - start == timedelta(hours=hours)
        assert local_date_of(start - timedelta(seconds=1), zone) == day - timedelta(days=1)
        assert local_date_of(start, zone) == day


def test_nfr_rel_03_1_enums() -> None:
    """NFR-REL-03.1"""
    for cls in [
        RuleCode,
        ScheduleStatus,
        AvailabilityMark,
        AuditAction,
        AuditEntityType,
        SystemRole,
        HandoffStatus,
    ]:
        for value in cls:
            assert value.name == value.value == value.name.upper()
