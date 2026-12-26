Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Link the verified Beta revision from both milestone branches. Update the Skill review. | Carry forward the local test results. No additional tasks were closed. |
| 2026-12-17 | Record local Beta checks in [the verification record](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md). | Checked items passed the named implementation tests locally. Team review and milestone acceptance remain open. |
| 2026-12-13 | Decision 4: route tests use the shared `client_as` fixture of T-PLAT-42 (platform tasks v1.1). | Review: one shared authenticated test client for all features. |
| 2026-12-13 | Initial implementation plan for the `rule-engine` specification: 42 sub-tasks, `T-RULE-01` to `T-RULE-42`. | Tasks phase of `rule-engine` (requirements v1.2, design v1.3, platform design v1.10). |

# Implementation Plan: Rule Engine, Scheduling Policy and Job Roles

## Overview

This plan builds rules `R1_ROLE_MATCH` to `R4_WEEKLY_CAP` as pure domain functions, the three validation scopes, the Scheduling Policy, the Job Role catalogue, Employee Qualifications, routes R1 to R11 and screens SCR-26, SCR-27, SCR-28 and the "My Job Roles" panel of SCR-10. It builds on the foundation tasks `T-PLAT-01` to `T-PLAT-54` (`.kiro/specs/platform/tasks.md`) and does not repeat them.

Reading guide:

- The task ID in square brackets (`T-RULE-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_rule_03_2_...`), as in platform design 13.5. `vitest` and Playwright titles start with the ID. The docstring first line of each Python test lists the IDs.
- "Design" names sections of `.kiro/specs/rule-engine/design.md`. Where a task cites a platform section it says "platform design".

Decisions that apply to the whole plan:

1. **No new migration.** The tables `job_roles`, `user_job_roles` and `scheduling_policy`, their constraints, indexes and grants come from `T-PLAT-25`, and the default policy row, three Job Roles and Qualifications come from `T-PLAT-31`. Group 1 writes the ORM classes (platform tasks, decision 2) and proves them against the migrated schema.
2. **Calls from other specs are built here.** `validation_service.validate_assignment`, `validate_schedule`, `validate_claimant`, `domain/rules.evaluate_scope`, `JobRoleService.lock_active_for_slot`, `PolicyService.current_values` and `qualification_service.employees_holding` (T-RULE-17, T-RULE-18, T-RULE-09, T-RULE-22, T-RULE-19, T-RULE-23). The MCP tool `check_rule_violations` (public-holidays) calls `evaluate_scope` and the same read methods. This plan does not build the tool.
3. **Prerequisites from specs whose `tasks.md` does not exist yet** are named, not numbered. They are:
   - `audit-log: AuditWriter` (T-RULE-19).
   - `auth-and-roles: User ORM model` (T-RULE-01, T-RULE-14) and `auth-and-roles: login (A2), GET /auth/me (A4) and SCR-01` (group 9).
   - `weekly-schedule: ShiftSlot and WeeklySchedule ORM models and shift_slot_repository read methods` (slot by id, slots of a schedule, assigned slots in a window), which design "Validation Scopes and Queries" assigns to that spec (T-RULE-13, T-RULE-17, T-RULE-18).
   - `weekly-schedule: S10 route` (T-RULE-41, T-RULE-42).
   - `public-holidays: check_rule_violations tool` (T-RULE-41).
4. **API tests use a test session.** Route tests use the shared fixture `client_as(user)` of `T-PLAT-42` (platform tasks v1.1), which builds the session cookie and CSRF token with `core/security.py` (`T-PLAT-17`) and registers the test actor loader of `T-PLAT-18`. They do not need the login route of `auth-and-roles`. Only the end-to-end journeys in group 9 use the real login.
5. **Boundary cases.** Compare the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) proposals with the approved tables and design §§3.2–3.5. The Beta tests in `backend/tests/unit/test_acceptance.py` cover nested overlap. The [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md) describes the R2 review and guided Kiro run for R3.
6. **Cross-cutting registries.** The Route Inventory (`T-PLAT-44`), error-leak harness (`T-PLAT-45`), privacy marker harness (`T-PLAT-46`) and audit action registry (`T-PLAT-48`) are driven by registries. T-RULE-33 adds the entries of routes R1 to R11.
7. No table, column, route, role, environment variable, dependency or error code is added. All of them are listed in platform design 5.3, 6.4, 3.6 and `tech.md`.

## Tasks

- [ ] 1. ORM models for the rule tables

  - [ ] 1.1 [T-RULE-01] ORM classes `JobRole` and `UserJobRole`
    - Build: `backend/app/models/job_role.py` (`JobRole`: `id`, `name`, `is_active`) and `backend/app/models/user_job_role.py` (`UserJobRole`: `user_id`, `job_role_id`, no cascade from `job_roles`), with the constraint and index names of platform design 5.3 (`uq_job_roles_name_lower`, `ix_user_job_roles_job_role_id`). No logic.
    - Design: Data Models, 6.1, 6.3.
    - Depends on: T-PLAT-25, T-PLAT-42, `auth-and-roles: User ORM model`.
    - Done when: integration tests pass through the application role: `test_req_rule_10_7_job_roles_table_holds_id_name_and_is_active_only`, `test_req_rule_10_7_orm_columns_equal_migrated_columns`, `test_req_rule_10_8_names_differing_only_in_case_violate_uq_job_roles_name_lower`, `test_req_rule_12_1_duplicate_user_and_job_role_pair_is_rejected_by_the_database`, `test_req_rule_12_8_qualification_row_survives_setting_job_role_inactive`.
    - _Requirements: REQ-RULE-10.7, REQ-RULE-10.8, REQ-RULE-12.1, REQ-RULE-12.8_

  - [ ] 1.2 [T-RULE-02] ORM class `SchedulingPolicy` and default row
    - Build: `backend/app/models/scheduling_policy.py` (`SchedulingPolicy`: `id`, `min_rest_hours`, `weekly_hour_cap`, `lock_offset_hours`, `updated_at`, `updated_by`) with the constraint names of platform design 5.3 (`uq_scheduling_policy_singleton` and the three `CHECK` ranges).
    - Design: Data Models, Scheduling Policy.
    - Depends on: T-PLAT-25, T-PLAT-31, T-PLAT-42.
    - Done when: integration tests pass: `test_req_rule_07_1_policy_row_has_the_three_values_and_updated_at`, `test_req_rule_07_2_seeded_policy_is_8_42_24`, `test_req_rule_07_4_out_of_range_values_violate_the_check_constraints_for_all_six_bounds`, `test_req_rule_07_4_second_policy_row_violates_uq_scheduling_policy_singleton`.
    - _Requirements: REQ-RULE-07.1, REQ-RULE-07.2, REQ-RULE-07.4_

- [ ] 2. Domain: violations, policy values and rules R1 to R4

  - [x] 2.1 [T-RULE-03] `Violation`, `round_hours` and `sort_violations`
    - Build: `backend/app/domain/violations.py` as in design 2.1: frozen `Violation` with `__post_init__` checks (hours fields set for R3 and R4 only, at least one slot id), `round_hours` (microseconds divided by 3 600 000 000, `ROUND_HALF_UP`, 2 decimals), `sort_violations` with the key `(rule order R1 to R4, employee_id, shift_slot_ids)`.
    - Design: 2.1, 3.1.
    - Depends on: T-PLAT-10.
    - Done when: unit tests pass: `test_req_rule_06_1_violation_has_rule_code_employee_id_and_slot_ids`, `test_req_rule_06_2_rule_code_must_be_a_rule_code_member`, `test_req_rule_06_3_hours_required_for_r3_and_r4_and_forbidden_for_r1_and_r2`, `test_req_rule_06_3_empty_slot_ids_raise_value_error`, `test_req_rule_06_5_round_hours_7h59m_is_7_98_7h59m59s_is_8_00_42h01m_is_42_02_and_450s_is_0_13`, `test_req_rule_05_11_round_hours_uses_elapsed_timedelta_only`, `test_req_rule_05_7_sort_violations_gives_one_order_for_every_permutation_of_six_items`.
    - _Requirements: REQ-RULE-05.7, REQ-RULE-05.11, REQ-RULE-06.1, REQ-RULE-06.2, REQ-RULE-06.3, REQ-RULE-06.5_

  - [x] 2.2 [T-RULE-04] `PolicyValues`, ranges and defaults
    - Build: `backend/app/domain/policy.py` as in design 2.3: the three range constants, `DEFAULT_POLICY = PolicyValues(8, 42, 24)`, frozen `PolicyValues` whose `__post_init__` accepts only `int` (not `bool`) inside each range.
    - Design: 2.3.
    - Depends on: none.
    - Done when: unit tests pass for the 13 rows of the REQ-RULE-07 boundary table: `test_req_rule_07_3_values_at_both_bounds_of_each_policy_value_are_accepted`, `test_req_rule_07_4_values_one_outside_each_bound_raise_value_error` (`-1`, `25`, `0`, `81`, `-1`, `169`), `test_req_rule_07_5_float_7_5_8_0_string_none_and_bool_raise_value_error`, `test_req_rule_07_2_default_policy_is_8_42_24`.
    - _Requirements: REQ-RULE-07.2, REQ-RULE-07.3, REQ-RULE-07.4, REQ-RULE-07.5_

  - [x] 2.3 [T-RULE-05] `ShiftSpan` and `check_role_match` (R1)
    - Build: in `backend/app/domain/rules.py`: frozen `ShiftSpan` (aware UTC `start` and `end`, `end > start` else `ValueError`) and `check_role_match(span, held)` returning one `Violation` without hours or `None`.
    - Design: 2.2, 3.2.
    - Depends on: T-RULE-03.
    - Done when: unit tests pass: `test_req_rule_01_1_employee_lacking_required_role_gets_one_r1_violation`, `test_req_rule_01_1_employee_holding_only_another_role_gets_violation`, `test_req_rule_01_1_empty_held_set_gives_violation`, `test_req_rule_01_2_employee_holding_required_role_gets_none`, `test_req_rule_01_3_violation_has_employee_id_slot_id_tuple_and_no_hours`, `test_req_rule_01_1_naive_datetime_or_end_not_after_start_raises_value_error`.
    - _Requirements: REQ-RULE-01.1, REQ-RULE-01.2, REQ-RULE-01.3_

  - [x] 2.4 [T-RULE-06] `find_overlaps` (R2)
    - Build: in `backend/app/domain/rules.py`: `find_overlaps(spans)` for one Employee by the algorithm of design 3.3 (sort by `(start, end, slot_id)`, scan forward while `s[j].start < s[i].end`), returning pairs ordered `(earlier, later)`.
    - Design: 3.3.
    - Depends on: T-RULE-05.
    - Done when: unit tests pass, one per row of the REQ-RULE-02 boundary table: `test_req_rule_02_2_back_to_back_08_16_and_16_22_is_no_overlap`, `test_req_rule_02_1_one_minute_overlap_is_reported`, `test_req_rule_02_3_midnight_crossing_22_06_and_05_59_10_is_reported`, `test_req_rule_02_3_week_boundary_saturday_sunday_overlap_is_reported`, `test_req_rule_02_2_week_boundary_back_to_back_is_no_overlap`, plus `test_req_rule_02_1_long_shift_overlaps_a_non_adjacent_shift_and_all_pairs_are_found` and `test_req_rule_02_1_identical_start_and_end_spans_overlap`.
    - _Requirements: REQ-RULE-02.1, REQ-RULE-02.2, REQ-RULE-02.3_

  - [x] 2.5 [T-RULE-07] `find_rest_pairs` and `check_min_rest` (R3)
    - Build: in `backend/app/domain/rules.py`: nearest-neighbour pairs `N(X)` and `P(X)` with `bisect` over starts and ends, overlapping pairs excluded, de-duplicated (design 3.4); `check_min_rest(spans, min_rest_hours)` with `gap < timedelta(hours=limit)` and hours from `round_hours`.
    - Design: 3.4.
    - Depends on: T-RULE-03, T-RULE-05.
    - Done when: unit tests pass, one per row of the REQ-RULE-03 boundary table with exact values: `test_req_rule_03_2_gap_7h59_is_violation_measured_7_98_limit_8`, `test_req_rule_03_3_gap_8h00_is_not_a_violation`, `test_req_rule_03_3_gap_8h01_is_not_a_violation`, `test_req_rule_03_5_midnight_crossing_gap_7h59_is_violation`, `test_req_rule_03_5_week_boundary_gap_7h59_is_violation`, `test_req_rule_03_3_week_boundary_gap_8h00_is_not_a_violation`, `test_req_rule_03_1_nearest_neighbours_only_a_b_and_b_c_never_a_c`; and `test_req_rule_03_7_overlapping_pair_is_not_evaluated_for_rest`, `test_req_rule_03_1_case_a_00_20_b_02_04_c_22_yields_pairs_a_c_and_b_c`, `test_req_rule_03_6_first_and_last_shift_have_no_missing_side_violation`, `test_req_rule_03_4_limit_0_never_violates_and_limit_24_uses_hours_fields`, `test_req_rule_03_2_gap_7h59m59s_is_violation_shown_as_8_0`.
    - _Requirements: REQ-RULE-03.1, REQ-RULE-03.2, REQ-RULE-03.3, REQ-RULE-03.4, REQ-RULE-03.5, REQ-RULE-03.6, REQ-RULE-03.7_

  - [x] 2.6 [T-RULE-08] `check_weekly_cap` (R4)
    - Build: in `backend/app/domain/rules.py`: week of a span from the local date of its start in `tz` (`work_week_start`, `T-PLAT-10`), one `Violation` per Employee and week when `total > timedelta(hours=cap)`, `shift_slot_ids` = all counted spans in sort-key order (design 3.5).
    - Design: 3.5.
    - Depends on: T-RULE-03, T-RULE-05.
    - Done when: unit tests pass, one per row of the REQ-RULE-04 boundary table: `test_req_rule_04_4_total_41h59_is_not_a_violation`, `test_req_rule_04_4_total_42h00_is_not_a_violation`, `test_req_rule_04_3_total_42h01_is_violation_measured_42_02_limit_42`, `test_req_rule_04_2_saturday_22_to_sunday_06_counts_8h_in_start_week_and_0h_next_week`, `test_req_rule_04_2_34h_plus_saturday_night_shift_is_42h_no_violation`; and `test_req_rule_04_1_start_saturday_23_59_30_and_sunday_00_00_00_fall_in_different_weeks`, `test_req_rule_04_6_one_violation_per_employee_and_week`, `test_req_rule_04_7_slot_ids_list_all_counted_spans`, `test_req_rule_04_5_hours_fields_are_total_and_cap`, `test_req_rule_05_11_dst_spring_shift_thursday_2026_03_26_is_7h_in_week_of_2026_03_22`, `test_req_rule_05_11_dst_autumn_shift_saturday_2026_10_24_is_9h_in_week_of_2026_10_18`.
    - _Requirements: REQ-RULE-04.1, REQ-RULE-04.2, REQ-RULE-04.3, REQ-RULE-04.4, REQ-RULE-04.5, REQ-RULE-04.6, REQ-RULE-04.7, REQ-RULE-05.11_

  - [ ] 2.7 [T-RULE-09] `evaluate_scope`
    - Build: in `backend/app/domain/rules.py`: `evaluate_scope(spans, qualifications, policy, tz, scope_slot_ids)` as in design 3.6: group by Employee, R1 for in-scope spans, R2 and R3 pairs with at least one in-scope slot, R4 for each `(employee, week)` with an in-scope span, no early exit, `sort_violations`; a duplicate `slot_id` raises `ValueError`.
    - Design: 2.2, 3.1, 3.6.
    - Depends on: T-RULE-04, T-RULE-06, T-RULE-07, T-RULE-08.
    - Done when: unit tests pass: `test_req_rule_05_6_one_assignment_breaking_all_four_codes_gives_four_violations`, `test_req_rule_05_4_all_violations_returned_none_dropped_after_the_first`, `test_req_rule_05_5_no_violation_gives_empty_tuple`, `test_req_rule_02_4_r2_violation_has_no_hours_fields`, `test_req_rule_02_5_shifts_of_different_employees_never_overlap`, `test_req_rule_03_7_overlapping_pair_gives_r2_only_not_r3`, `test_req_rule_05_4_pairs_outside_scope_are_not_reported`, `test_req_rule_05_6_duplicate_slot_id_raises_value_error`.
    - _Requirements: REQ-RULE-02.4, REQ-RULE-02.5, REQ-RULE-03.7, REQ-RULE-05.4, REQ-RULE-05.5, REQ-RULE-05.6_

  - [ ] 2.8 [T-RULE-10] Property tests 1 to 6
    - Build: `backend/tests/unit/domain/test_rule_properties.py` with parametrized exhaustive tests (all permutations of fixtures up to 5 spans through `itertools`; one second below, at and above each limit) for Properties 1 to 6 of the design. No property-testing library is added.
    - Design: Correctness Properties 1 to 6, Testing Strategy (Unit).
    - Depends on: T-RULE-09.
    - Done when: `test_req_rule_05_7_property_1_every_permutation_gives_the_same_tuple`, `test_req_rule_05_5_property_2_no_spans_and_conflict_free_slot_give_empty_tuple`, `test_req_rule_05_4_property_3_result_equals_union_of_separate_r1_to_r4_results`, `test_req_rule_03_7_property_4_no_pair_is_in_both_r2_and_r3`, `test_req_rule_02_2_property_5_exact_limits_one_second_below_at_and_above`, `test_req_rule_04_2_property_6_weekly_totals_sum_to_total_duration_including_dst_dates` pass.
    - _Requirements: REQ-RULE-05.4, REQ-RULE-05.5, REQ-RULE-05.6, REQ-RULE-05.7, REQ-RULE-05.8, REQ-RULE-05.11, REQ-RULE-02.1, REQ-RULE-02.2, REQ-RULE-03.2, REQ-RULE-03.3, REQ-RULE-03.6, REQ-RULE-03.7, REQ-RULE-04.1, REQ-RULE-04.2, REQ-RULE-04.3, REQ-RULE-04.4, REQ-RULE-06.1, REQ-RULE-06.2, NFR-PERF-01.3_

  - [ ] 2.9 [T-RULE-11] Property tests 7 to 11 and the domain import check
    - Build: extend `backend/tests/unit/domain/test_rule_properties.py` with Properties 7 to 11; add `backend/tests/unit/static/test_rule_domain_imports.py` (parses `domain/rules.py`, `violations.py` and `policy.py` with `ast`).
    - Design: Correctness Properties 7 to 11, Testing Strategy (Static).
    - Depends on: T-RULE-09.
    - Done when: `test_req_rule_02_5_property_7_other_employee_spans_never_change_violations`, `test_req_rule_05_1_property_8_assignment_scope_equals_filtered_employee_result`, `test_req_rule_05_3_property_8_claimant_scope_equals_assignment_scope`, `test_req_rule_05_9_property_9_raising_rest_never_removes_r3_and_raising_cap_never_adds_r4`, `test_req_rule_09_4_property_9_r1_and_r2_do_not_depend_on_the_policy`, `test_req_rule_06_3_property_10_hours_only_on_r3_and_r4_with_at_most_two_decimals`, `test_req_rule_04_5_property_10_limit_hours_equals_the_policy_value_used`, `test_req_rule_01_2_property_11_held_role_never_gives_r1`, `test_req_rule_12_8_property_11_deactivated_role_still_counts_as_held` and `test_req_rule_05_8_rules_violations_policy_import_only_standard_library_and_domain` pass.
    - _Requirements: REQ-RULE-02.5, REQ-RULE-05.1, REQ-RULE-05.3, REQ-RULE-05.9, REQ-RULE-09.4, REQ-RULE-06.3, REQ-RULE-06.5, REQ-RULE-03.4, REQ-RULE-04.5, REQ-RULE-01.2, REQ-RULE-12.8_

- [ ] 3. Repositories

  - [ ] 3.1 [T-RULE-12] `policy_repository`
    - Build: `backend/app/repositories/policy_repository.py`: `get(session)`, `get_for_update(session)` (`FOR UPDATE`, mode `LEAF` of `lock_guard`), `save(session, values, updated_at, updated_by)` (one `UPDATE` of the three columns, `updated_at` and `updated_by`). No commit.
    - Design: 2.4 (module table), Scheduling Policy.
    - Depends on: T-RULE-02, T-PLAT-15.
    - Done when: integration tests pass: `test_req_rule_07_1_get_returns_the_single_policy_row`, `test_req_rule_07_8_save_sets_all_three_values_in_one_update_statement` (statement counter), `test_req_rule_07_6_failed_save_rolls_back_and_leaves_all_three_values_unchanged`, `test_req_rule_07_8_get_for_update_calls_after_lock_once`.
    - _Requirements: REQ-RULE-07.1, REQ-RULE-07.6, REQ-RULE-07.8_

  - [ ] 3.2 [T-RULE-13] `job_role_repository`
    - Build: `backend/app/repositories/job_role_repository.py`: get, list ordered by `lower(name), id`, insert, rename, set `is_active`, `count_future_slots_requiring(session, job_role_id, now) -> int` (`shift_slots.start_time > now`, any schedule state).
    - Design: 2.4, 6.1.
    - Depends on: T-RULE-01, T-PLAT-42, `weekly-schedule: ShiftSlot and WeeklySchedule ORM models and shift_slot_repository read methods`.
    - Done when: integration tests pass: `test_req_rule_10_1_insert_creates_an_active_job_role`, `test_req_rule_10_8_duplicate_name_in_other_case_raises_the_unique_index_error`, `test_req_rule_10_9_rename_to_own_name_in_other_case_is_allowed`, `test_req_rule_10_10_set_active_true_reactivates`, `test_req_rule_11_1_count_is_0_when_only_started_slots_require_the_role`, `test_req_rule_11_3_slot_starting_1s_before_now_and_exactly_at_now_is_not_future`, `test_req_rule_11_2_slot_starting_1s_after_now_is_counted`, `test_req_rule_11_2_slots_of_draft_published_locked_and_completed_schedules_are_counted`.
    - _Requirements: REQ-RULE-10.1, REQ-RULE-10.8, REQ-RULE-10.9, REQ-RULE-10.10, REQ-RULE-11.1, REQ-RULE-11.2, REQ-RULE-11.3_

  - [ ] 3.3 [T-RULE-14] `qualification_repository`
    - Build: `backend/app/repositories/qualification_repository.py`: `for_employees(session, ids) -> dict[UUID, frozenset[UUID]]` (no join on `job_roles.is_active` and none on `users.is_active`), add, remove, `count_future_assigned_requiring(session, employee_id, job_role_id, now) -> int`, and the read method behind `employees_holding` (every Employee holding a Job Role, inactive ones included).
    - Design: 2.4, 6.3.
    - Depends on: T-RULE-01, T-PLAT-42, `weekly-schedule: ShiftSlot and WeeklySchedule ORM models and shift_slot_repository read methods`, `auth-and-roles: User ORM model`.
    - Done when: integration tests pass: `test_req_rule_12_1_added_pair_appears_in_for_employees`, `test_req_rule_12_2_removed_pair_no_longer_appears_in_for_employees`, `test_req_rule_12_8_for_employees_includes_roles_whose_job_role_is_inactive`, `test_req_rule_05_10_for_employees_includes_soft_deactivated_employees`, `test_req_rule_12_6_future_assignment_count_for_slot_1s_after_exactly_at_and_1s_before_now`, `test_req_rule_12_6_count_ignores_slots_requiring_other_roles_and_other_employees`, `test_req_rule_12_1_holders_read_includes_inactive_employees`.
    - _Requirements: REQ-RULE-05.10, REQ-RULE-12.1, REQ-RULE-12.2, REQ-RULE-12.6, REQ-RULE-12.8_

- [ ] 4. DTOs and the violation mapper

  - [ ] 4.1 [T-RULE-15] Violation and policy DTOs
    - Build: `backend/app/schemas/violation.py` (`ViolationRead`, explicit mapper from `Violation`, `model_serializer` that omits `measured_hours` and `limit_hours` for R1 and R2, floats rounded to 2 decimals) and `backend/app/schemas/policy.py` (`PolicyRead`, `PolicyUpdate` with `StrictInt` and bounds read from `domain/policy.py`, all three fields required, `extra="forbid"`).
    - Design: 7.1, 7.3, 2.3.
    - Depends on: T-RULE-03, T-RULE-04, T-PLAT-13.
    - Done when: unit tests pass: `test_req_rule_06_3_serialized_r1_and_r2_violation_has_no_hours_keys`, `test_req_rule_06_4_serialized_r3_violation_equals_the_structure_md_example_with_7_5_and_8`, `test_req_rule_06_5_hours_are_rounded_to_two_decimals_in_json`, `test_req_rule_07_5_8_0_7_5_8_0001_string_true_and_null_are_rejected_by_policy_update`, `test_req_rule_07_3_integers_at_each_bound_are_accepted`, `test_req_rule_07_4_integers_one_outside_each_bound_are_rejected`, `test_req_rule_07_9_missing_field_is_rejected_and_named`, `test_req_rule_07_6_two_invalid_fields_are_both_reported`, `test_req_rule_07_9_unknown_field_is_rejected`.
    - _Requirements: REQ-RULE-06.3, REQ-RULE-06.4, REQ-RULE-06.5, REQ-RULE-07.3, REQ-RULE-07.4, REQ-RULE-07.5, REQ-RULE-07.6, REQ-RULE-07.9_

  - [ ] 4.2 [T-RULE-16] Job Role and Qualification DTOs
    - Build: `backend/app/schemas/job_role.py` (`JobRoleRead`, `JobRoleCreate`, `JobRoleRename`: `name` trimmed, 1 to 80 characters) and `backend/app/schemas/qualification.py` (`EmployeeRead`, `QualificationAdd`, `QualificationsRead`), all `extra="forbid"`, none with an email or password hash field.
    - Design: 7.1.
    - Depends on: T-PLAT-13.
    - Done when: unit tests pass: `test_req_rule_10_2_blank_missing_81_character_and_unknown_field_names_are_rejected`, `test_req_rule_10_2_name_is_trimmed_and_80_characters_is_accepted`, `test_req_rule_10_7_job_role_dtos_have_no_field_besides_name_and_status`, `test_nfr_priv_05_2_employee_read_has_no_email_or_contact_field`, `test_nfr_priv_05_5_no_rule_engine_dto_has_a_password_hash_field`, `test_req_rule_12_1_qualification_add_rejects_a_non_uuid_job_role_id`.
    - _Requirements: REQ-RULE-10.2, REQ-RULE-10.7, NFR-PRIV-05.2, NFR-PRIV-05.5_

- [ ] 5. Services and integration tests

  - [ ] 5.1 [T-RULE-17] `validate_assignment` and `validate_claimant`
    - Build: `backend/app/services/validation_service.py` (part 1): the policy read first and once, then the slot, the Employee's assigned slots in the window (Work Week start minus 48 hours to next Work Week start plus 48 hours, inclusive), the Employee's Qualifications; build `ShiftSpan`s (candidate span replaces any span with its `slot_id`); call `evaluate_scope` with the candidate as scope. `validate_claimant` uses the Claimant as Employee and does not read the offer. Takes the caller's `Session` and no lock.
    - Design: 2.4, 3.6, Validation Scopes and Queries, 8(a).
    - Depends on: T-RULE-09, T-RULE-12, T-RULE-14, `weekly-schedule: ShiftSlot and WeeklySchedule ORM models and shift_slot_repository read methods`.
    - Done when: integration tests pass: `test_req_rule_05_1_assignment_reports_r1_r2_r3_r4_for_the_candidate_in_one_call`, `test_req_rule_05_1_pairs_not_involving_the_candidate_are_not_reported`, `test_req_rule_05_3_claimant_is_validated_as_if_assigned_to_the_offered_slot`, `test_req_rule_05_3_claimant_result_equals_assignment_result_for_same_slot_and_employee`, `test_req_rule_05_9_policy_is_the_first_statement_and_is_read_once`, `test_req_rule_05_10_soft_deactivated_employee_assignments_are_counted`, `test_req_rule_02_3_neighbour_in_the_adjacent_week_creates_r2`, `test_req_rule_03_1_neighbour_exactly_48h_outside_the_week_is_loaded`, `test_req_rule_05_4_unassigned_candidate_slot_never_appears_as_an_existing_span`.
    - _Requirements: REQ-RULE-02.3, REQ-RULE-03.1, REQ-RULE-05.1, REQ-RULE-05.3, REQ-RULE-05.4, REQ-RULE-05.9, REQ-RULE-05.10_

  - [ ] 5.2 [T-RULE-18] `validate_schedule` and the four-query pattern
    - Build: extend `backend/app/services/validation_service.py`: `validate_schedule(session, *, schedule_id)` with four read statements (policy, slots of the schedule, assigned slots of all Employees in the window, Qualifications of those Employees) and all assigned slots as scope; a query counter helper in `backend/tests/support/`.
    - Design: 2.4, 3.6, Validation Scopes and Queries.
    - Depends on: T-RULE-17.
    - Done when: integration tests pass: `test_req_rule_05_2_every_assignment_of_the_schedule_is_evaluated_for_all_four_codes`, `test_req_rule_05_2_pair_with_a_neighbour_in_an_adjacent_week_is_reported`, `test_req_rule_05_4_two_employees_with_different_codes_return_all_violations`, `test_req_rule_05_10_soft_deactivated_employee_in_schedule_is_validated`, `test_req_rule_06_2_every_returned_rule_code_is_one_of_the_four_codes`, `test_nfr_perf_01_3_validate_schedule_runs_exactly_four_read_statements_for_30_employees`, `test_req_rule_05_2_validation_uses_current_policy_not_the_stored_cap_at_publish`.
    - _Requirements: REQ-RULE-05.2, REQ-RULE-05.4, REQ-RULE-05.10, REQ-RULE-06.2, NFR-PERF-01.3_

  - [ ] 5.3 [T-RULE-19] `policy_service`: read, `current_values` and update with audit
    - Build: `backend/app/services/policy_service.py` as in design "Scheduling Policy": `read()`, `current_values(session)`, `update(*, actor, body)` with `body.parse()` into `PolicyUpdate`, one `clock.now()`, `get_for_update`, `save`, and `AuditWriter.record` in the same transaction (action `SCHEDULING_POLICY_UPDATED`, entity `SCHEDULING_POLICY`, `details = {"old": {...}, "new": {...}}`). A missing row raises `InternalError`.
    - Design: 2.4, Scheduling Policy, 8(b), Error Handling.
    - Depends on: T-RULE-02, T-RULE-12, T-RULE-15, T-PLAT-14, T-PLAT-40, T-PLAT-48, `audit-log: AuditWriter`.
    - Done when: integration tests pass: `test_req_rule_07_3_valid_update_saves_the_three_values`, `test_req_rule_07_8_all_three_values_are_set_together_in_one_update`, `test_req_rule_07_6_one_invalid_value_saves_none_and_writes_no_audit_entry`, `test_req_rule_07_9_omitted_value_is_rejected_and_policy_unchanged`, `test_req_rule_07_7_update_writes_one_scheduling_policy_updated_entry_for_the_policy_row`, `test_req_rule_07_10_audit_details_hold_old_and_new_values_of_all_three`, `test_req_rule_07_7_update_with_same_values_is_saved_and_audited`, `test_req_rule_07_1_updated_at_equals_fake_clock_now_and_updated_by_is_the_actor`, `test_nfr_aud_02_1_failing_audit_insert_leaves_policy_unchanged_and_gives_internal_error`, `test_nfr_aud_02_2_failing_policy_update_leaves_no_audit_entry`, `test_req_rule_07_1_missing_policy_row_raises_internal_error`.
    - _Requirements: REQ-RULE-07.1, REQ-RULE-07.3, REQ-RULE-07.6, REQ-RULE-07.7, REQ-RULE-07.8, REQ-RULE-07.9, REQ-RULE-07.10, NFR-AUD-02.1, NFR-AUD-02.2_

  - [ ] 5.4 [T-RULE-20] Policy change applicability
    - Build: `backend/tests/integration/test_policy_applicability.py` and any small fix it exposes in `validation_service` or `policy_service`: a validation that has read the policy finishes with the old values, later validations use the new ones, and an update changes nothing else.
    - Design: Scheduling Policy (Applicability), Validation Scopes and Queries, Testing Strategy (Policy).
    - Depends on: T-RULE-17, T-RULE-18, T-RULE-19.
    - Done when: integration tests pass: `test_req_rule_09_1_validation_after_the_update_uses_the_new_values`, `test_req_rule_09_2_update_does_not_change_weekly_schedules_shift_slots_or_weekly_hour_cap_at_publish` (row checksums before and after), `test_req_rule_09_3_validation_in_repeatable_read_finishes_with_old_values_while_update_commits`, `test_req_rule_09_4_assignment_validation_after_cap_change_from_42_to_40_reports_r4`, `test_req_rule_05_9_validation_before_the_update_reports_with_the_values_it_started_with`.
    - _Requirements: REQ-RULE-05.9, REQ-RULE-09.1, REQ-RULE-09.2, REQ-RULE-09.3, REQ-RULE-09.4_

  - [ ] 5.5 [T-RULE-21] `job_role_service`: list, create, rename, reactivate
    - Build: `backend/app/services/job_role_service.py` (part 1): `list_all`, `create` (trim, insert active, `map_db_error` gives `409` on the unique index), `rename` (`404` first, then update), `reactivate` (idempotent). No audit entry. Takes `now` from the clock once per call.
    - Design: 2.4, 6.1, Error Handling.
    - Depends on: T-RULE-13, T-RULE-16, T-PLAT-14.
    - Done when: integration tests pass: `test_req_rule_10_1_create_returns_an_active_job_role`, `test_req_rule_10_2_blank_name_gives_validation_error_with_field_name`, `test_req_rule_10_8_create_with_same_name_in_other_case_gives_conflict`, `test_req_rule_10_8_rename_to_another_roles_name_gives_conflict`, `test_req_rule_10_9_rename_to_a_unique_name_saves_it`, `test_req_rule_10_9_inactive_job_role_can_be_renamed`, `test_req_rule_10_6_rename_and_reactivate_of_unknown_id_give_not_found`, `test_req_rule_10_10_reactivate_makes_the_role_active_and_is_idempotent`, `test_req_rule_10_1_no_audit_entry_is_written`.
    - _Requirements: REQ-RULE-10.1, REQ-RULE-10.2, REQ-RULE-10.6, REQ-RULE-10.8, REQ-RULE-10.9, REQ-RULE-10.10_

  - [ ] 5.6 [T-RULE-22] `job_role_service`: deactivation guard and `lock_active_for_slot`
    - Build: extend `backend/app/services/job_role_service.py`: `deactivate` (`GUARD_EXCLUSIVE` on the Job Role, count of future slots with `now` from the clock, `409` with the message "Job Role is required by N future Shift Slots.", idempotent when already inactive) and `lock_active_for_slot(session, job_role_id)` (`GUARD_SHARE`; `NotFoundError` if missing, `ConflictError` if inactive).
    - Design: 6.1, 6.2, 8(c).
    - Depends on: T-RULE-21, T-PLAT-15, T-PLAT-40.
    - Done when: integration tests pass: `test_req_rule_11_1_role_required_by_no_future_slot_is_deactivated`, `test_req_rule_11_2_slot_starting_1s_after_now_gives_conflict_and_role_stays_active`, `test_req_rule_11_3_slot_starting_exactly_at_now_and_1s_before_allow_deactivation`, `test_req_rule_11_4_future_is_decided_by_the_fake_clock_not_the_system_clock`, `test_req_rule_11_2_conflict_message_states_the_number_of_future_slots`, `test_req_rule_10_6_deactivate_unknown_id_gives_not_found`, `test_req_rule_12_8_deactivation_keeps_every_qualification_row`, `test_req_rule_11_5_lock_active_for_slot_gives_conflict_for_an_inactive_role_and_not_found_for_a_missing_one`, `test_req_rule_11_5_lock_active_for_slot_takes_guard_share_through_after_lock`.
    - _Requirements: REQ-RULE-10.6, REQ-RULE-11.1, REQ-RULE-11.2, REQ-RULE-11.3, REQ-RULE-11.4, REQ-RULE-11.5, REQ-RULE-12.8_

  - [ ] 5.7 [T-RULE-23] `qualification_service`: reads and `employees_holding`
    - Build: `backend/app/services/qualification_service.py` (part 1): `list_employees()`, `list_for_user(*, actor, user_id)` (check order of design 6.3: unknown user `404`, then visibility `403` for an Employee asking for another user, then target not an Employee `422`) and `employees_holding(session, job_role_id) -> list[EmployeeBrief]` (`id`, `full_name`, `is_active`, inactive Employees included, read-only, in the caller's transaction).
    - Design: 2.4, 6.3, 7.1.
    - Depends on: T-RULE-14, T-RULE-16, T-PLAT-14.
    - Done when: integration tests pass: `test_req_rule_12_9_employee_reads_own_qualifications_including_inactive_roles`, `test_req_rule_12_11_employee_reading_another_employee_gives_forbidden`, `test_req_rule_12_10_shift_manager_and_hr_admin_read_any_employee`, `test_req_rule_12_4_unknown_user_gives_not_found_before_forbidden`, `test_req_rule_12_5_non_employee_target_gives_validation_error_for_staff_and_forbidden_for_an_employee_actor`, `test_req_rule_12_10_list_employees_returns_only_employees_with_their_job_roles_and_no_email`, `test_req_rule_12_8_employees_holding_returns_holders_of_an_inactive_role`, `test_req_sched_17_employees_holding_includes_inactive_employees_and_uses_the_callers_session`.
    - _Requirements: REQ-RULE-12.4, REQ-RULE-12.5, REQ-RULE-12.9, REQ-RULE-12.10, REQ-RULE-12.11, REQ-SCHED-17_

  - [ ] 5.8 [T-RULE-24] `qualification_service`: add and remove
    - Build: extend `backend/app/services/qualification_service.py`: `add(*, actor, user_id, body)` (Job Role `GUARD_SHARE`, then Employee `GUARD_EXCLUSIVE`; `404`, `409` inactive or already held, `422` target not an Employee) and `remove(*, actor, user_id, job_role_id)` (Employee `GUARD_EXCLUSIVE`; `404` user, role or Qualification; `409` when `count_future_assigned_requiring > 0`). No audit entry.
    - Design: 6.3, Error Handling.
    - Depends on: T-RULE-13, T-RULE-17, T-RULE-23, T-PLAT-15, T-PLAT-40.
    - Done when: integration tests pass: `test_req_rule_12_1_added_qualification_removes_the_r1_violation_in_validate_assignment`, `test_req_rule_12_2_removed_qualification_creates_r1_in_later_validate_assignment`, `test_req_rule_12_4_unknown_user_or_job_role_gives_not_found`, `test_req_rule_12_4_remove_of_a_qualification_that_does_not_exist_gives_not_found`, `test_req_rule_12_5_non_employee_target_gives_validation_error_after_the_409_checks`, `test_req_rule_12_6_remove_with_future_assigned_slot_1s_after_now_gives_conflict_and_keeps_the_row`, `test_req_rule_12_6_remove_with_slot_starting_exactly_at_now_is_allowed`, `test_req_rule_12_7_add_for_inactive_job_role_gives_conflict`, `test_req_rule_12_7_adding_an_already_held_role_gives_conflict`, `test_req_rule_12_1_no_audit_entry_is_written`.
    - _Requirements: REQ-RULE-12.1, REQ-RULE-12.2, REQ-RULE-12.4, REQ-RULE-12.5, REQ-RULE-12.6, REQ-RULE-12.7_

- [ ] 6. Lock tests L13 to L15

  - [ ] 6.1 [T-RULE-25] L13: concurrent policy updates
    - Build: `backend/tests/integration/test_policy_locks.py` with the `after_lock` probe (`T-PLAT-15`) and the helpers of `T-PLAT-47`. Fix `policy_service` if a test shows a missing lock.
    - Design: Scheduling Policy (Update, steps 3 and 4), Testing Strategy (Policy), platform design 4.2 (L13).
    - Depends on: T-RULE-19, T-PLAT-47.
    - Done when: integration tests pass: `test_req_rule_07_8_two_concurrent_updates_both_succeed_the_later_one_wins`, `test_req_rule_07_8_each_audit_entry_shows_the_values_it_replaced`, `test_req_rule_07_3_update_waiting_behind_a_guard_share_on_the_policy_row_times_out_as_conflict_409`, `test_req_rule_09_3_validation_that_read_the_policy_is_not_affected_by_the_update_waiting_on_the_row`.
    - _Requirements: REQ-RULE-07.8, REQ-RULE-09.3, REQ-RULE-07.3_

  - [ ] 6.2 [T-RULE-26] L14: deactivation against concurrent Shift Slot creation
    - Build: `backend/tests/integration/test_job_role_locks.py`: 10 requests from a barrier, 20 repetitions (`T-PLAT-47`): `deactivate` against `lock_active_for_slot` followed by a slot insert in a second session.
    - Design: 6.1 (Decisions), 6.2, 8(c), platform design 4.2 (L14).
    - Depends on: T-RULE-22, T-PLAT-47.
    - Done when: integration tests pass: `test_req_rule_11_5_one_of_slot_creation_and_deactivation_wins_and_the_other_gets_409`, `test_req_rule_11_2_no_inactive_job_role_is_required_by_a_future_slot_after_any_repetition`, `test_req_rule_11_2_deactivation_waiting_behind_a_share_lock_times_out_as_409`, `test_req_rule_11_5_slot_started_first_makes_deactivation_409_and_deactivation_first_makes_slot_409`.
    - _Requirements: REQ-RULE-11.2, REQ-RULE-11.5_

  - [ ] 6.3 [T-RULE-27] L15: Qualification changes against assignment changes and deactivation
    - Build: `backend/tests/integration/test_qualification_locks.py`: a second session holds the Employee row with `GUARD_EXCLUSIVE` (as an assignment change does, L05) while `add` and `remove` run; `add` against a concurrent `deactivate` of the same Job Role.
    - Design: 6.3, platform design 4.2 (L05, L15).
    - Depends on: T-RULE-22, T-RULE-24, T-PLAT-15, T-PLAT-47.
    - Done when: integration tests pass: `test_req_rule_12_6_remove_waits_for_the_employee_lock_and_then_sees_the_new_future_assignment`, `test_req_rule_12_6_lock_timeout_on_remove_gives_409`, `test_req_rule_12_7_add_against_concurrent_deactivation_gives_409_or_succeeds_before_it_never_both_wrong`, `test_req_rule_12_7_lock_timeout_on_add_gives_409`.
    - _Requirements: REQ-RULE-12.6, REQ-RULE-12.7_

- [ ] 7. API routes R1 to R11

  - [ ] 7.1 [T-RULE-28] Routes R1 and R2: Scheduling Policy
    - Build: `backend/app/api/scheduling_policy.py` (`GET /api/v1/scheduling-policy` roles Shift Manager and HR Admin; `PUT` role HR Admin; one service call each, deferred body) and registration in `backend/app/main.py`.
    - Design: 7.2 (R1, R2), Scheduling Policy, 8(b).
    - Depends on: T-RULE-15, T-RULE-19, T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: integration tests pass: `test_req_rule_08_3_shift_manager_get_policy_returns_200`, `test_req_rule_08_4_employee_get_policy_gives_403`, `test_req_rule_08_5_get_and_put_without_session_give_401`, `test_req_rule_08_1_employee_put_gives_403_and_policy_unchanged`, `test_req_rule_08_2_shift_manager_put_gives_403_and_policy_unchanged`, `test_req_rule_08_1_employee_with_malformed_body_gets_403_not_422`, `test_req_rule_07_3_hr_admin_put_gives_200_with_new_values`, `test_req_rule_07_4_cap_81_gives_422_validation_error_with_field_name`, `test_req_rule_07_5_min_rest_8_0_gives_422`, `test_req_rule_07_9_body_without_lock_offset_gives_422`, `test_req_rule_07_6_two_invalid_fields_give_one_422_listing_both_and_save_none`.
    - _Requirements: REQ-RULE-07.3, REQ-RULE-07.4, REQ-RULE-07.5, REQ-RULE-07.6, REQ-RULE-07.9, REQ-RULE-08.1, REQ-RULE-08.2, REQ-RULE-08.3, REQ-RULE-08.4, REQ-RULE-08.5_

  - [ ] 7.2 [T-RULE-29] Routes R3, R4 and R5: list, create, rename Job Roles
    - Build: `backend/app/api/job_roles.py` (part 1): `GET /api/v1/job-roles` (Shift Manager, HR Admin), `POST /api/v1/job-roles` (HR Admin, `201`), `PATCH /api/v1/job-roles/{job_role_id}` (HR Admin); a path id that is not a UUID gives `404`; registration in `main.py`.
    - Design: 7.2 (R3 to R5), 6.1.
    - Depends on: T-RULE-16, T-RULE-21, T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: integration tests pass: `test_req_rule_10_5_shift_manager_get_job_roles_returns_items_in_name_order_with_inactive_ones`, `test_req_rule_10_3_employee_get_post_patch_give_403`, `test_req_rule_10_4_shift_manager_post_and_patch_give_403`, `test_req_rule_10_11_employee_and_shift_manager_rename_give_403`, `test_req_rule_10_1_hr_admin_post_gives_201_with_active_role`, `test_req_rule_10_2_blank_name_and_unknown_field_give_422`, `test_req_rule_10_8_post_and_patch_with_same_name_in_other_case_give_409`, `test_req_rule_10_9_patch_to_unique_name_gives_200`, `test_req_rule_10_6_patch_unknown_and_non_uuid_id_give_404_before_422`.
    - _Requirements: REQ-RULE-10.1, REQ-RULE-10.2, REQ-RULE-10.3, REQ-RULE-10.4, REQ-RULE-10.5, REQ-RULE-10.6, REQ-RULE-10.8, REQ-RULE-10.9, REQ-RULE-10.11_

  - [ ] 7.3 [T-RULE-30] Routes R6 and R7: deactivate and reactivate
    - Build: extend `backend/app/api/job_roles.py`: `POST /api/v1/job-roles/{job_role_id}/deactivate` and `/reactivate` (HR Admin; body must be empty, any field gives `422`).
    - Design: 7.2 (R6, R7), 6.1, 8(c).
    - Depends on: T-RULE-22, T-RULE-29.
    - Done when: integration tests with `FakeClock` pass: `test_req_rule_11_1_deactivate_role_with_no_future_slot_gives_200_inactive`, `test_req_rule_11_2_deactivate_with_slot_1s_after_now_gives_409_with_count_message`, `test_req_rule_11_3_deactivate_with_slot_starting_exactly_at_now_gives_200`, `test_req_rule_11_4_moving_the_fake_clock_past_the_slot_start_allows_deactivation`, `test_req_rule_10_10_reactivate_gives_200_active_and_is_idempotent`, `test_req_rule_10_3_employee_deactivate_gives_403`, `test_req_rule_10_4_shift_manager_deactivate_gives_403`, `test_req_rule_10_11_employee_and_shift_manager_reactivate_give_403`, `test_req_rule_10_6_deactivate_and_reactivate_unknown_id_give_404`, `test_req_rule_11_2_body_with_a_field_gives_422`.
    - _Requirements: REQ-RULE-10.3, REQ-RULE-10.4, REQ-RULE-10.6, REQ-RULE-10.10, REQ-RULE-10.11, REQ-RULE-11.1, REQ-RULE-11.2, REQ-RULE-11.3, REQ-RULE-11.4_

  - [ ] 7.4 [T-RULE-31] Routes R8 and R9: employee list and read Qualifications
    - Build: `backend/app/api/employees.py` (part 1): `GET /api/v1/employees` (Shift Manager, HR Admin) and `GET /api/v1/users/{user_id}/qualifications` (Employee for own id only, Shift Manager, HR Admin; the id check is stage 4 of platform design 3.1); registration in `main.py`.
    - Design: 7.2 (R8, R9), 6.3.
    - Depends on: T-RULE-23, T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: integration tests pass: `test_req_rule_12_10_shift_manager_and_hr_admin_get_employees_with_job_roles`, `test_nfr_priv_05_2_employees_response_has_no_email`, `test_req_rule_12_11_employee_get_employees_gives_403`, `test_req_rule_12_9_employee_get_own_qualifications_gives_200`, `test_req_rule_12_11_employee_get_other_employee_qualifications_gives_403`, `test_req_rule_12_10_staff_get_any_employee_qualifications_gives_200`, `test_req_rule_12_4_unknown_user_id_gives_404_before_403`, `test_req_rule_12_5_target_that_is_not_an_employee_gives_422`.
    - _Requirements: REQ-RULE-12.4, REQ-RULE-12.5, REQ-RULE-12.9, REQ-RULE-12.10, REQ-RULE-12.11, NFR-PRIV-05.2_

  - [ ] 7.5 [T-RULE-32] Routes R10 and R11: add and remove Qualifications
    - Build: extend `backend/app/api/employees.py`: `POST /api/v1/users/{user_id}/qualifications` (HR Admin, `201`, `job_role_id` read with `Deferred.peek` at stage 3) and `DELETE /api/v1/users/{user_id}/qualifications/{job_role_id}` (HR Admin, `204`).
    - Design: 7.2 (R10, R11), 6.3.
    - Depends on: T-RULE-24, T-RULE-31.
    - Done when: integration tests pass: `test_req_rule_12_1_hr_admin_post_gives_201_and_role_is_listed`, `test_req_rule_12_2_hr_admin_delete_gives_204_and_role_is_gone`, `test_req_rule_12_3_employee_and_shift_manager_post_and_delete_give_403`, `test_req_rule_12_4_unknown_user_job_role_and_qualification_give_404`, `test_req_rule_12_5_target_that_is_not_an_employee_gives_422_on_post_and_delete`, `test_req_rule_12_6_delete_with_future_assigned_slot_gives_409_and_keeps_qualification`, `test_req_rule_12_7_post_for_inactive_job_role_and_for_already_held_role_give_409`, `test_req_rule_12_1_post_with_missing_job_role_id_gives_422`.
    - _Requirements: REQ-RULE-12.1, REQ-RULE-12.2, REQ-RULE-12.3, REQ-RULE-12.4, REQ-RULE-12.5, REQ-RULE-12.6, REQ-RULE-12.7_

  - [ ] 7.6 [T-RULE-33] Register R1 to R11 in the cross-cutting harnesses
    - Build: add request samples for R1 to R11 to the Route Inventory test (`T-PLAT-44`), the Employee pair fixture and flows of the privacy marker harness (`T-PLAT-46`), the `SCHEDULING_POLICY_UPDATED` case to the audit action registry (`T-PLAT-48`), and a test that R4 to R11 write no audit entry. The error-leak harness (`T-PLAT-45`) picks the routes up from the Route Inventory.
    - Design: 7.2, Testing Strategy (Integration: RBAC matrix, Privacy), platform design 6.5.
    - Depends on: T-RULE-28, T-RULE-29, T-RULE-30, T-RULE-31, T-RULE-32, T-PLAT-44, T-PLAT-45, T-PLAT-46, T-PLAT-48.
    - Done when: the harness tests pass with the 11 routes: `test_req_rule_08_5_every_rule_engine_route_gives_401_without_session`, `test_req_rule_08_1_every_rule_engine_route_gives_403_forbidden_for_each_forbidden_role`, `test_req_rule_10_3_state_changing_rule_engine_routes_give_403_csrf_failed_without_token`, `test_req_rule_12_11_employee_r9_own_id_only_other_id_gives_403`, `test_nfr_priv_05_1_employee_responses_of_r1_to_r11_hold_nothing_of_the_other_employee`, `test_nfr_priv_05_5_no_rule_engine_response_holds_an_email_or_password_hash`, `test_nfr_aud_01_2_scheduling_policy_updated_has_a_registry_case`, `test_req_rule_10_4_routes_r4_to_r11_leave_the_audit_entry_count_unchanged`; the Route Inventory comparison with the route table of platform design 6.5 passes for R1 to R11.
    - _Requirements: REQ-RULE-08.1, REQ-RULE-08.2, REQ-RULE-08.3, REQ-RULE-08.4, REQ-RULE-08.5, REQ-RULE-10.3, REQ-RULE-10.4, REQ-RULE-10.11, REQ-RULE-12.3, REQ-RULE-12.11, NFR-PRIV-05.1, NFR-PRIV-05.5, NFR-AUD-01.2_

- [ ] 8. Frontend screens

  - [ ] 8.1 [T-RULE-34] SCR-26 `/staff/policy`
    - Build: `frontend/src/pages/policy/PolicyPage.tsx`, `frontend/src/api/policy.ts`, hooks `useSchedulingPolicy()` and `useUpdateSchedulingPolicy()` (query key `['scheduling-policy']`), type `SchedulingPolicy` in `frontend/src/types/`; replaces the SCR-26 placeholder of `routes.tsx`. HR Admin sees three `Field` number inputs and "Save policy", Shift Manager a read-only `<dl>` with "Last updated" in the business time zone.
    - Design: 9.1, 7.1.
    - Depends on: T-RULE-28, T-PLAT-36, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-RULE-07.8 Save policy sends all three values in one PUT`, `REQ-RULE-08.3 a Shift Manager sees the values as read-only text with no form and no disabled inputs`, `REQ-RULE-07.4 a 422 with fields shows a message under each field linked by aria-describedby and focuses the first invalid field`, `REQ-RULE-07.5 a typed 8.5 is not sent as a number and the server error is shown`, `REQ-RULE-07.9 the form keeps the typed values after an error`, `REQ-RULE-07.3 success shows the status message Policy saved and invalidates the scheduling-policy query`, `REQ-RULE-09.2 the notice that existing schedules are not changed is shown to both roles`, `NFR-ACC-01.4 the Save button is disabled while pending and has an accessible name`, a `409` shows the server message and a retry button.
    - _Requirements: REQ-RULE-07.3, REQ-RULE-07.4, REQ-RULE-07.5, REQ-RULE-07.8, REQ-RULE-07.9, REQ-RULE-08.3, REQ-RULE-09.2_

  - [ ] 8.2 [T-RULE-35] SCR-27 `/staff/job-roles`
    - Build: `frontend/src/pages/job-roles/JobRolesPage.tsx`, `frontend/src/api/jobRoles.ts`, hooks `useJobRoles()`, `useCreateJobRole()`, `useRenameJobRole()`, `useDeactivateJobRole()`, `useReactivateJobRole()` (keys `['job-roles']` and `['employees']`); replaces the SCR-27 placeholder. HR Admin sees the create form and per-row Rename, Deactivate and Reactivate; Shift Manager sees the table only.
    - Design: 9.3, 7.1.
    - Depends on: T-RULE-29, T-RULE-30, T-PLAT-36, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-RULE-10.5 a Shift Manager sees the table with no Actions column and no create form`, `REQ-RULE-10.1 HR Admin creates a Job Role and sees the status message Job Role created`, `REQ-RULE-10.2 a 422 shows the field message under Job Role name`, `REQ-RULE-10.8 a 409 shows A Job Role with this name already exists under the name field`, `REQ-RULE-10.9 rename shows inline Save and Cancel and the status message Job Role renamed`, `REQ-RULE-11.2 a 409 on Deactivate shows the server message next to the row and the role stays active`, `REQ-RULE-10.10 Reactivate appears only on inactive rows`, `NFR-ACC-02.1 every input has a visible label`, buttons are disabled while their request is pending.
    - _Requirements: REQ-RULE-10.1, REQ-RULE-10.2, REQ-RULE-10.5, REQ-RULE-10.8, REQ-RULE-10.9, REQ-RULE-10.10, REQ-RULE-11.2_

  - [ ] 8.3 [T-RULE-36] SCR-28 `/staff/employees` and `QualificationDialog`
    - Build: `frontend/src/pages/employees/EmployeesPage.tsx`, `frontend/src/components/QualificationDialog.tsx` (native `<dialog>`), `frontend/src/api/employees.ts`, hooks `useEmployees()`, `useAddQualification()`, `useRemoveQualification()` (`useJobRoles()` comes from T-RULE-35); replaces the SCR-28 placeholder.
    - Design: 9.2, 7.1.
    - Depends on: T-RULE-31, T-RULE-32, T-RULE-35, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-RULE-12.10 a Shift Manager sees the Employees table with Job Roles and no Actions column`, `REQ-RULE-12.1 HR Admin adds a Job Role in the dialog and the new list is announced in the status region`, `REQ-RULE-12.2 Remove has an aria-label naming the role and the Employee`, `REQ-RULE-12.7 a 409 for an inactive or already held role shows the server message in the ErrorSummary`, `REQ-RULE-12.6 a 409 for a future shift shows the server message and keeps the role in the list`, `a 404 refetches the employee list`, `NFR-ACC-01.3 Escape closes the dialog and returns focus to the opener`, `NFR-PRIV-05.2 no email is rendered anywhere on the page`.
    - _Requirements: REQ-RULE-12.1, REQ-RULE-12.2, REQ-RULE-12.6, REQ-RULE-12.7, REQ-RULE-12.10_

  - [ ] 8.4 [T-RULE-37] "My Job Roles" panel on SCR-10
    - Build: `frontend/src/components/MyJobRolesPanel.tsx`, `getQualifications(userId)` in `frontend/src/api/employees.ts`, hook `useMyQualifications()` (key `['qualifications', userId]`, id from `['auth', 'me']`). The panel is mounted in the SCR-10 page of `routes.tsx` (the placeholder of T-PLAT-38 until `weekly-schedule` fills the page). Loading, empty and error states are local to the panel.
    - Design: 9.4.
    - Depends on: T-RULE-31, T-PLAT-36, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-RULE-12.9 the panel lists the Employee's own Job Roles with no button and no input`, `REQ-RULE-12.8 an inactive role is shown as Name (inactive)`, `REQ-RULE-12.11 the request path uses the id from auth me and the UI offers no way to type another id`, `the empty state shows You hold no Job Roles yet. Ask your HR Admin.`, `the loading state is a status region`, `an error shows an ErrorSummary and Try again for the panel only`.
    - _Requirements: REQ-RULE-12.8, REQ-RULE-12.9, REQ-RULE-12.11_

- [ ] 9. End-to-end journeys and cross-spec parity

  - [ ] 9.1 [T-RULE-38] Playwright: edit the Scheduling Policy
    - Build: `frontend/e2e/rule-engine/policy.spec.ts` on the Compose stack with the e2e override (`T-PLAT-50`), seeded accounts, Chromium.
    - Design: 9.1, Testing Strategy (Playwright).
    - Depends on: T-RULE-34, T-PLAT-50, `auth-and-roles: login (A2), GET /auth/me (A4) and SCR-01`.
    - Done when: Playwright tests pass: `REQ-RULE-07.8, NFR-ACC-01.2 HR Admin logs in, edits the Scheduling Policy and saves using the keyboard only`, `REQ-RULE-07.4 HR Admin enters 25 minimum rest hours and sees the field error with no change saved after reload`, `REQ-RULE-08.3 a Shift Manager opens SCR-26 and sees the saved values as read-only text`.
    - _Requirements: REQ-RULE-07.3, REQ-RULE-07.4, REQ-RULE-07.8, REQ-RULE-08.3, NFR-ACC-01.2_

  - [ ] 9.2 [T-RULE-39] Playwright: Job Role catalogue
    - Build: `frontend/e2e/rule-engine/job-roles.spec.ts`.
    - Design: 9.3, Testing Strategy (Playwright).
    - Depends on: T-RULE-35, T-PLAT-50, `auth-and-roles: login (A2), GET /auth/me (A4) and SCR-01`.
    - Done when: Playwright tests pass: `REQ-RULE-10.5, 10.1 HR Admin creates a Job Role on SCR-27 and a Shift Manager sees the table without actions` and `REQ-RULE-10.8 HR Admin creating the same name in another letter case sees the duplicate message`.
    - _Requirements: REQ-RULE-10.1, REQ-RULE-10.5, REQ-RULE-10.8_

  - [ ] 9.3 [T-RULE-40] Playwright: Employee sees own Job Roles
    - Build: `frontend/e2e/rule-engine/my-job-roles.spec.ts` with two seeded Employees holding different Job Roles.
    - Design: 9.2, 9.4, Testing Strategy (Playwright).
    - Depends on: T-RULE-36, T-RULE-37, T-PLAT-50, `auth-and-roles: login (A2), GET /auth/me (A4) and SCR-01`.
    - Done when: Playwright tests pass: `REQ-RULE-12.9, 12.11 an Employee sees own Job Roles on SCR-10 and no other Employee's` (panel text of the two Employees compared, panel reachable with the keyboard) and `REQ-RULE-12.1 HR Admin adds a Job Role to an Employee on SCR-28 and the Employee sees it in the panel after reload`.
    - _Requirements: REQ-RULE-12.1, REQ-RULE-12.9, REQ-RULE-12.11_

  - [ ] 9.4 [T-RULE-41] Parity of the API and the MCP tool
    - Build: `backend/tests/integration/test_validation_parity.py`: the same database state is validated through S10 and through the `check_rule_violations` ASGI app (`T-PLAT-34` skeleton), and the two JSON results are compared.
    - Design: 2.4 (last paragraph), 7.3, Testing Strategy (Parity).
    - Depends on: T-RULE-18, `weekly-schedule: S10 route`, `public-holidays: check_rule_violations tool`.
    - Done when: the parity table passes with equal results: `test_req_rule_05_8_api_and_mcp_return_equal_violations_for_no_violation`, `..._for_each_of_r1_r2_r3_r4`, `..._for_several_codes_at_once`, `..._for_a_neighbour_in_an_adjacent_week`, and `test_req_rule_06_4_violations_use_the_structure_md_format_in_both_outputs`.
    - _Requirements: REQ-RULE-05.2, REQ-RULE-05.8, REQ-RULE-06.4_

- [ ] 10. Performance

  - [ ] 10.1 [T-RULE-42] NFR-PERF-01 timing test for validation
    - Build: register the S10 request path in the performance harness (`T-PLAT-52`) and add `backend/tests/perf/test_validation_perf.py` (marker `perf`): both Reference Dataset variants, 30 requests each, first 5 discarded, 25 measured at 2.0 seconds or less, machine data printed for the Verification Record.
    - Design: Testing Strategy (Performance), 3.6, Validation Scopes and Queries.
    - Depends on: T-RULE-18, T-PLAT-33, T-PLAT-52, `weekly-schedule: S10 route`.
    - Done when: `test_nfr_perf_01_1_clean_variant_each_of_25_requests_is_2_0_seconds_or_less`, `test_nfr_perf_01_1_violations_variant_each_of_25_requests_is_2_0_seconds_or_less`, `test_nfr_perf_01_3_violations_variant_returns_every_violation_the_brute_force_check_finds` and `test_req_rule_05_4_violations_variant_result_has_all_four_rule_codes` pass under `pytest -m perf`.
    - _Requirements: REQ-RULE-05.4, NFR-PERF-01.1, NFR-PERF-01.3_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "1.2", "2.1", "2.2", "4.2"] },
  { "id": 1, "tasks": ["2.3", "3.1", "3.2", "3.3", "4.1"] },
  { "id": 2, "tasks": ["2.4", "2.5", "2.6", "5.3", "5.5", "5.7"] },
  { "id": 3, "tasks": ["2.7", "5.6", "6.1", "7.1", "7.2", "7.4"] },
  { "id": 4, "tasks": ["2.8", "2.9", "5.1", "6.2", "7.3", "8.1", "8.4"] },
  { "id": 5, "tasks": ["5.2", "5.8", "8.2", "9.1"] },
  { "id": 6, "tasks": ["5.4", "6.3", "7.5", "9.2", "9.4", "10.1"] },
  { "id": 7, "tasks": ["7.6", "8.3"] },
  { "id": 8, "tasks": ["9.3"] }
]
}
```

## Requirement Coverage

| Requirement | Task IDs |
| --- | --- |
| REQ-RULE-01.1 | T-RULE-05 |
| REQ-RULE-01.2 | T-RULE-05, T-RULE-11 |
| REQ-RULE-01.3 | T-RULE-05 |
| REQ-RULE-02.1 | T-RULE-06, T-RULE-10 |
| REQ-RULE-02.2 | T-RULE-06, T-RULE-10 |
| REQ-RULE-02.3 | T-RULE-06, T-RULE-17 |
| REQ-RULE-02.4 | T-RULE-09 |
| REQ-RULE-02.5 | T-RULE-09, T-RULE-11 |
| REQ-RULE-03.1 | T-RULE-07, T-RULE-17 |
| REQ-RULE-03.2 | T-RULE-07, T-RULE-10 |
| REQ-RULE-03.3 | T-RULE-07, T-RULE-10 |
| REQ-RULE-03.4 | T-RULE-07, T-RULE-11 |
| REQ-RULE-03.5 | T-RULE-07 |
| REQ-RULE-03.6 | T-RULE-07, T-RULE-10 |
| REQ-RULE-03.7 | T-RULE-07, T-RULE-09, T-RULE-10 |
| REQ-RULE-04.1 | T-RULE-08, T-RULE-10 |
| REQ-RULE-04.2 | T-RULE-08, T-RULE-10 |
| REQ-RULE-04.3 | T-RULE-08, T-RULE-10 |
| REQ-RULE-04.4 | T-RULE-08, T-RULE-10 |
| REQ-RULE-04.5 | T-RULE-08, T-RULE-11 |
| REQ-RULE-04.6 | T-RULE-08 |
| REQ-RULE-04.7 | T-RULE-08 |
| REQ-RULE-05.1 | T-RULE-11, T-RULE-17 |
| REQ-RULE-05.2 | T-RULE-18, T-RULE-41 |
| REQ-RULE-05.3 | T-RULE-11, T-RULE-17 |
| REQ-RULE-05.4 | T-RULE-09, T-RULE-10, T-RULE-17, T-RULE-18, T-RULE-42 |
| REQ-RULE-05.5 | T-RULE-09, T-RULE-10 |
| REQ-RULE-05.6 | T-RULE-09, T-RULE-10 |
| REQ-RULE-05.7 | T-RULE-03, T-RULE-10 |
| REQ-RULE-05.8 | T-RULE-10, T-RULE-41 |
| REQ-RULE-05.9 | T-RULE-11, T-RULE-17, T-RULE-20 |
| REQ-RULE-05.10 | T-RULE-14, T-RULE-17, T-RULE-18 |
| REQ-RULE-05.11 | T-RULE-03, T-RULE-08, T-RULE-10 |
| REQ-RULE-06.1 | T-RULE-03, T-RULE-10 |
| REQ-RULE-06.2 | T-RULE-03, T-RULE-10, T-RULE-18 |
| REQ-RULE-06.3 | T-RULE-03, T-RULE-11, T-RULE-15 |
| REQ-RULE-06.4 | T-RULE-15, T-RULE-41 |
| REQ-RULE-06.5 | T-RULE-03, T-RULE-11, T-RULE-15 |
| REQ-RULE-07.1 | T-RULE-02, T-RULE-12, T-RULE-19 |
| REQ-RULE-07.2 | T-RULE-02, T-RULE-04 |
| REQ-RULE-07.3 | T-RULE-04, T-RULE-15, T-RULE-19, T-RULE-25, T-RULE-28, T-RULE-34, T-RULE-38 |
| REQ-RULE-07.4 | T-RULE-02, T-RULE-04, T-RULE-15, T-RULE-28, T-RULE-34, T-RULE-38 |
| REQ-RULE-07.5 | T-RULE-04, T-RULE-15, T-RULE-28, T-RULE-34 |
| REQ-RULE-07.6 | T-RULE-12, T-RULE-15, T-RULE-19, T-RULE-28 |
| REQ-RULE-07.7 | T-RULE-19 |
| REQ-RULE-07.8 | T-RULE-12, T-RULE-19, T-RULE-25, T-RULE-34, T-RULE-38 |
| REQ-RULE-07.9 | T-RULE-15, T-RULE-19, T-RULE-28, T-RULE-34 |
| REQ-RULE-07.10 | T-RULE-19 |
| REQ-RULE-08.1 | T-RULE-28, T-RULE-33 |
| REQ-RULE-08.2 | T-RULE-28, T-RULE-33 |
| REQ-RULE-08.3 | T-RULE-28, T-RULE-33, T-RULE-34, T-RULE-38 |
| REQ-RULE-08.4 | T-RULE-28, T-RULE-33 |
| REQ-RULE-08.5 | T-RULE-28, T-RULE-33 |
| REQ-RULE-09.1 | T-RULE-20 |
| REQ-RULE-09.2 | T-RULE-20, T-RULE-34 |
| REQ-RULE-09.3 | T-RULE-20, T-RULE-25 |
| REQ-RULE-09.4 | T-RULE-11, T-RULE-20 |
| REQ-RULE-10.1 | T-RULE-13, T-RULE-21, T-RULE-29, T-RULE-35, T-RULE-39 |
| REQ-RULE-10.2 | T-RULE-16, T-RULE-21, T-RULE-29, T-RULE-35 |
| REQ-RULE-10.3 | T-RULE-29, T-RULE-30, T-RULE-33 |
| REQ-RULE-10.4 | T-RULE-29, T-RULE-30, T-RULE-33 |
| REQ-RULE-10.5 | T-RULE-29, T-RULE-35, T-RULE-39 |
| REQ-RULE-10.6 | T-RULE-21, T-RULE-22, T-RULE-29, T-RULE-30 |
| REQ-RULE-10.7 | T-RULE-01, T-RULE-16 |
| REQ-RULE-10.8 | T-RULE-01, T-RULE-13, T-RULE-21, T-RULE-29, T-RULE-35, T-RULE-39 |
| REQ-RULE-10.9 | T-RULE-13, T-RULE-21, T-RULE-29, T-RULE-35 |
| REQ-RULE-10.10 | T-RULE-13, T-RULE-21, T-RULE-30, T-RULE-35 |
| REQ-RULE-10.11 | T-RULE-29, T-RULE-30, T-RULE-33 |
| REQ-RULE-11.1 | T-RULE-13, T-RULE-22, T-RULE-30 |
| REQ-RULE-11.2 | T-RULE-13, T-RULE-22, T-RULE-26, T-RULE-30, T-RULE-35 |
| REQ-RULE-11.3 | T-RULE-13, T-RULE-22, T-RULE-30 |
| REQ-RULE-11.4 | T-RULE-22, T-RULE-30 |
| REQ-RULE-11.5 | T-RULE-22, T-RULE-26 |
| REQ-RULE-12.1 | T-RULE-01, T-RULE-14, T-RULE-24, T-RULE-32, T-RULE-36, T-RULE-40 |
| REQ-RULE-12.2 | T-RULE-14, T-RULE-24, T-RULE-32, T-RULE-36 |
| REQ-RULE-12.3 | T-RULE-32, T-RULE-33 |
| REQ-RULE-12.4 | T-RULE-23, T-RULE-24, T-RULE-31, T-RULE-32 |
| REQ-RULE-12.5 | T-RULE-23, T-RULE-24, T-RULE-31, T-RULE-32 |
| REQ-RULE-12.6 | T-RULE-14, T-RULE-24, T-RULE-27, T-RULE-32, T-RULE-36 |
| REQ-RULE-12.7 | T-RULE-24, T-RULE-27, T-RULE-32, T-RULE-36 |
| REQ-RULE-12.8 | T-RULE-01, T-RULE-11, T-RULE-14, T-RULE-22, T-RULE-37 |
| REQ-RULE-12.9 | T-RULE-23, T-RULE-31, T-RULE-37, T-RULE-40 |
| REQ-RULE-12.10 | T-RULE-23, T-RULE-31, T-RULE-36 |
| REQ-RULE-12.11 | T-RULE-23, T-RULE-31, T-RULE-33, T-RULE-37, T-RULE-40 |
| NFR-PERF-01.1 | T-RULE-42 |
| NFR-PERF-01.3 | T-RULE-10, T-RULE-18, T-RULE-42 |
| NFR-PRIV-05.1 | T-RULE-33 |
| NFR-PRIV-05.2 | T-RULE-16, T-RULE-31 |
| NFR-PRIV-05.5 | T-RULE-16, T-RULE-33 |
| NFR-AUD-01.2 | T-RULE-33 |
| NFR-AUD-02.1 | T-RULE-19 |
| NFR-AUD-02.2 | T-RULE-19 |
| NFR-ACC-01.2 | T-RULE-38 |
