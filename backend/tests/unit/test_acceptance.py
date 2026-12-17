"""Acceptance cases for T-RULE-04 through T-RULE-08, derived from the submitted tables."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import cast
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.domain.policy import DEFAULT_POLICY, PolicyValues
from app.domain.rules import (
    ShiftSpan,
    check_min_rest,
    check_role_match,
    check_weekly_cap,
    find_overlaps,
    find_rest_pairs,
)
from app.domain.time_rules import work_week_start

zone = ZoneInfo("Asia/Jerusalem")
sunday = datetime(2027, 1, 3, tzinfo=zone).astimezone(UTC)
role, person = UUID(int=10), UUID(int=11)


def span(i: int, hour: int = 8, duration: int = 8, offset: int = 0) -> ShiftSpan:
    start = sunday + timedelta(hours=hour, seconds=offset)
    return ShiftSpan(UUID(int=i), person, start, start + timedelta(hours=duration), role)


def week(extra: int) -> list[ShiftSpan]:
    last = span(3, 100, 8)
    return [span(1, 0, 17), span(2, 48, 17), replace(last, end=last.end + timedelta(seconds=extra))]


def overnight(day: str) -> ShiftSpan:
    at = datetime.fromisoformat(day + "T22:00").replace(tzinfo=zone)
    return replace(span(1), start=at.astimezone(UTC), end=(at + timedelta(hours=8)).astimezone(UTC))


def test_req_rule_07_3_values_at_both_bounds_of_each_policy_value_are_accepted() -> None:
    """REQ-RULE-07.3"""
    assert PolicyValues(0, 1, 0).weekly_hour_cap == 1
    assert PolicyValues(24, 80, 168).lock_offset_hours == 168


def test_req_rule_07_4_values_one_outside_each_bound_raise_value_error() -> None:
    """REQ-RULE-07.4"""
    for values in [(-1, 42, 24), (25, 42, 24), (8, 0, 24), (8, 81, 24), (8, 42, -1), (8, 42, 169)]:
        with pytest.raises(ValueError):
            PolicyValues(*values)


def test_req_rule_07_5_float_7_5_8_0_string_none_and_bool_raise_value_error() -> None:
    """REQ-RULE-07.5"""
    for value in (7.5, 8.0, "8", None, True, False):
        with pytest.raises(ValueError):
            PolicyValues(cast(int, value), 42, 24)


def test_req_rule_07_2_default_policy_is_8_42_24() -> None:
    """REQ-RULE-07.2"""
    assert DEFAULT_POLICY == PolicyValues(8, 42, 24)


def test_req_rule_01_1_employee_lacking_required_role_gets_one_r1_violation() -> None:
    """REQ-RULE-01.1"""
    v = check_role_match(span(1), frozenset({UUID(int=3), UUID(int=4)}))
    assert v and v.rule_code == "R1_ROLE_MATCH"


def test_req_rule_01_1_employee_holding_only_another_role_gets_violation() -> None:
    """REQ-RULE-01.1"""
    assert check_role_match(span(1), frozenset({UUID(int=4)}))


def test_req_rule_01_1_empty_held_set_gives_violation() -> None:
    """REQ-RULE-01.1"""
    assert check_role_match(span(1), frozenset())


def test_req_rule_01_2_employee_holding_required_role_gets_none() -> None:
    """REQ-RULE-01.2"""
    assert check_role_match(span(1), frozenset({role})) is None


def test_req_rule_01_3_violation_has_employee_id_slot_id_tuple_and_no_hours() -> None:
    """REQ-RULE-01.3"""
    a = span(1)
    v = check_role_match(a, frozenset())
    assert v and v.employee_id == person and v.shift_slot_ids == (a.slot_id,)
    assert v.measured_hours is None and v.limit_hours is None


def test_req_rule_01_1_naive_datetime_or_end_not_after_start_raises_value_error() -> None:
    """REQ-RULE-01.1"""
    a = span(1)
    for end in (a.start, a.start - timedelta(hours=1), a.end.replace(tzinfo=None)):
        with pytest.raises(ValueError):
            replace(a, end=end)
    with pytest.raises(ValueError):
        replace(a, start=a.start.replace(tzinfo=None))


def test_req_rule_02_2_back_to_back_08_16_and_16_22_is_no_overlap() -> None:
    """REQ-RULE-02.2"""
    assert not find_overlaps([span(1), span(2, 16, 6)])


def test_req_rule_02_1_one_minute_overlap_is_reported() -> None:
    """REQ-RULE-02.1"""
    a, b = span(1), span(2, 16, 6, -60)
    assert find_overlaps([b, a]) == ((a, b),)


def test_req_rule_02_3_midnight_crossing_22_06_and_05_59_10_is_reported() -> None:
    """REQ-RULE-02.3"""
    a, b = span(1, 22), span(2, 30, 4, -60)
    assert find_overlaps([b, a]) == ((a, b),)


def test_req_rule_02_3_week_boundary_saturday_sunday_overlap_is_reported() -> None:
    """REQ-RULE-02.3"""
    a, b = span(1, 166), span(2, 168)
    assert find_overlaps([a, b]) == ((a, b),)


def test_req_rule_02_2_week_boundary_back_to_back_is_no_overlap() -> None:
    """REQ-RULE-02.2"""
    assert not find_overlaps([span(1, 160), span(2, 168)])


def test_req_rule_02_1_long_shift_overlaps_a_non_adjacent_shift_and_all_pairs_are_found() -> None:
    """REQ-RULE-02.1"""
    a, b, c = span(1), span(2, 9, 1), span(3, 11, 1)
    assert find_overlaps([b, c, a]) == ((a, b), (a, c))
    assert find_overlaps([a, b, span(3, 16, 1)]) == ((a, b),)


@pytest.mark.parametrize(("offset", "overlaps"), [(-1, True), (0, False), (1, False)])
def test_req_rule_02_1_nested_then_touching_utc(offset: int, overlaps: bool) -> None:
    """REQ-RULE-02.1, REQ-RULE-02.2, REQ-RULE-02.3"""
    # The Skill review uses UTC directly, independent of the local Sunday fixture above.
    origin = datetime(2027, 1, 3, tzinfo=UTC)

    def entry(i: int, hour: int, duration: int, seconds: int = 0) -> ShiftSpan:
        start = origin + timedelta(hours=hour, seconds=seconds)
        return ShiftSpan(UUID(int=i), person, start, start + timedelta(hours=duration), role)

    a, b = entry(1, 8, 8), entry(2, 9, 1)
    assert find_overlaps([entry(3, 11, 1), b, a]) == ((a, b), (a, entry(3, 11, 1)))
    c = entry(3, 16, 1, offset)
    assert find_overlaps([c, b, a]) == (((a, b), (a, c)) if overlaps else ((a, b),))


def test_req_rule_02_1_identical_start_and_end_spans_overlap() -> None:
    """REQ-RULE-02.1"""
    a, b = span(1), span(2)
    assert find_overlaps([b, a]) == ((a, b),)


def test_req_rule_03_2_gap_7h59_is_violation_measured_7_98_limit_8() -> None:
    """REQ-RULE-03.2"""
    (v,) = check_min_rest([span(1, 6), span(2, 22, 8, -60)], 8)
    assert v.measured_hours == Decimal("7.98") and v.limit_hours == 8


def test_req_rule_03_3_gap_8h00_is_not_a_violation() -> None:
    """REQ-RULE-03.3"""
    assert not check_min_rest([span(1, 6), span(2, 22)], 8)


def test_req_rule_03_3_gap_8h01_is_not_a_violation() -> None:
    """REQ-RULE-03.3"""
    assert not check_min_rest([span(1, 6), span(2, 22, 8, 60)], 8)


def test_req_rule_03_5_midnight_crossing_gap_7h59_is_violation() -> None:
    """REQ-RULE-03.5"""
    assert check_min_rest([span(1, 14), span(2, 30, 8, -60)], 8)


def test_req_rule_03_5_week_boundary_gap_7h59_is_violation() -> None:
    """REQ-RULE-03.5"""
    assert check_min_rest([span(1, 158), span(2, 174, 8, -60)], 8)


def test_req_rule_03_3_week_boundary_gap_8h00_is_not_a_violation() -> None:
    """REQ-RULE-03.3"""
    assert not check_min_rest([span(1, 158), span(2, 174)], 8)


def test_req_rule_03_1_nearest_neighbours_only_a_b_and_b_c_never_a_c() -> None:
    """REQ-RULE-03.1"""
    a, b, c = span(1, 1, 1), span(2, 3, 1), span(3, 5, 1)
    assert find_rest_pairs([b, c, a]) == ((a, b), (b, c))


def test_req_rule_03_7_overlapping_pair_is_not_evaluated_for_rest() -> None:
    """REQ-RULE-03.7"""
    assert not check_min_rest([span(1), span(2, 10)], 8)


def test_req_rule_03_1_case_a_00_20_b_02_04_c_22_yields_pairs_a_c_and_b_c() -> None:
    """REQ-RULE-03.1"""
    a, b, c = span(1, 0, 20), span(2, 2, 2), span(3, 22, 1)
    assert find_rest_pairs([b, c, a]) == ((a, c), (b, c))


def test_req_rule_03_6_first_and_last_shift_have_no_missing_side_violation() -> None:
    """REQ-RULE-03.6"""
    assert not check_min_rest([span(1)], 8)
    assert not check_min_rest([span(1), span(2, 42)], 8)


def test_req_rule_03_4_limit_0_never_violates_and_limit_24_uses_hours_fields() -> None:
    """REQ-RULE-03.4"""
    pair = [span(1), span(2, 16)]
    assert not check_min_rest(pair, 0)
    (v,) = check_min_rest(pair, 24)
    assert v.measured_hours == 0 and v.limit_hours == 24


def test_req_rule_03_2_gap_7h59m59s_is_violation_shown_as_8_0() -> None:
    """REQ-RULE-03.2"""
    (v,) = check_min_rest([span(1, 6), span(2, 22, 8, -1)], 8)
    assert v.measured_hours == Decimal("8.00")


def test_req_rule_04_4_total_41h59_is_not_a_violation() -> None:
    """REQ-RULE-04.4"""
    assert not check_weekly_cap(week(-60), 42, zone)


def test_req_rule_04_4_total_42h00_is_not_a_violation() -> None:
    """REQ-RULE-04.4"""
    assert not check_weekly_cap(week(0), 42, zone)


def test_req_rule_04_3_total_42h01_is_violation_measured_42_02_limit_42() -> None:
    """REQ-RULE-04.3"""
    (v,) = check_weekly_cap(week(60), 42, zone)
    assert v.measured_hours == Decimal("42.02") and v.limit_hours == 42


def test_req_rule_04_2_saturday_22_to_sunday_06_counts_8h_in_start_week_and_0h_next_week() -> None:
    """REQ-RULE-04.2"""
    night = span(1, 166)
    assert not check_weekly_cap([night, span(2, 178)], 8, zone)
    (v,) = check_weekly_cap([night], 7, zone)
    assert v.measured_hours == 8


def test_req_rule_04_2_34h_plus_saturday_night_shift_is_42h_no_violation() -> None:
    """REQ-RULE-04.2"""
    assert not check_weekly_cap([span(1, 0, 17), span(2, 48, 17), span(3, 166)], 42, zone)


def test_req_rule_04_1_start_saturday_23_59_30_and_sunday_00_00_00_fall_in_different_weeks() -> (
    None
):
    """REQ-RULE-04.1"""
    assert not check_weekly_cap([span(1, 168, 1, -30), span(2, 168, 1)], 1, zone)


def test_req_rule_04_6_one_violation_per_employee_and_week() -> None:
    """REQ-RULE-04.6"""
    a, b = span(1), span(2, 180)
    c = replace(span(3), employee_id=UUID(int=7))
    out = check_weekly_cap([a, b, c], 7, zone)
    assert len(out) == 3 and {v.shift_slot_ids for v in out} == {
        (a.slot_id,),
        (b.slot_id,),
        (c.slot_id,),
    }


def test_req_rule_04_7_slot_ids_list_all_counted_spans() -> None:
    """REQ-RULE-04.7"""
    spans = week(1)
    (v,) = check_weekly_cap(spans[::-1], 42, zone)
    assert v.shift_slot_ids == tuple(s.slot_id for s in spans)


def test_req_rule_04_5_hours_fields_are_total_and_cap() -> None:
    """REQ-RULE-04.5"""
    (v,) = check_weekly_cap(week(3600), 42, zone)
    assert v.measured_hours == 43 and v.limit_hours == 42


def test_req_rule_05_11_dst_spring_shift_thursday_2026_03_26_is_7h_in_week_of_2026_03_22() -> None:
    """REQ-RULE-05.11"""
    a = overnight("2026-03-26")
    assert work_week_start(a.start.astimezone(zone).date()) == date(2026, 3, 22)
    (v,) = check_weekly_cap([a], 6, zone)
    assert v.measured_hours == 7


def test_req_rule_05_11_dst_autumn_shift_saturday_2026_10_24_is_9h_in_week_of_2026_10_18() -> None:
    """REQ-RULE-05.11"""
    a = overnight("2026-10-24")
    assert work_week_start(a.start.astimezone(zone).date()) == date(2026, 10, 18)
    (v,) = check_weekly_cap([a], 8, zone)
    assert v.measured_hours == 9
