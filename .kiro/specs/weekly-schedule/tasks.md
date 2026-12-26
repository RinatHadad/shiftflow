Version: 1.7

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-15 | New `T-SCHED-57`: SCR-21 week calendar view (design v1.8, 13.2). | Team decision in the mockup review. |
| 2026-12-14 | New `T-SCHED-56` builds the shared component `ViolationList` (with an `onApplyOverride` callback, so it imports no dialog). `T-SCHED-48` uses it and no longer builds it. The `REQ-SCHED-16.1` component test moves to `T-SCHED-56`. | Cross-spec dependency check for docs/task-plan.md found a cycle: `T-SCHED-48` (which built `ViolationList`) depended on `OverrideDialog` (`T-OVER-31`), and `T-OVER-31` depended on `T-SCHED-48` for `ViolationList`. |
| 2026-12-14 | `T-SCHED-43` also tags NFR-CONC-01.2 (its scenario registry entries are scenarios of that criterion). | Cross-spec check after the last tasks file: platform requirement NFR-CONC-01.2 was tested but appeared in no `_Requirements` tag of any tasks file. |
| 2026-12-14 | `T-SCHED-47`, `T-SCHED-51` and `T-SCHED-52` render the holiday flag with the shared `HolidayFlag` component of `T-HOL-36` and depend on it. | public-holidays tasks review: the screens use the shared component from the start instead of local markup that `T-HOL-38` would replace later. |
| 2026-12-14 | `T-SCHED-30`: also called by shift-handoffs H1 (L07). | weekly-schedule design v1.7. |
| 2026-12-14 | Decision 3: `EmptyBody` and `PageQuery` come from `T-PLAT-13` (platform tasks v1.3). Decision 9: design v1.6 now matches (no `settle_offers` in S9). `T-SCHED-48` builds the shared `ViolationList`, which shift-handoffs and emergency-override use. | Review of v1.0. |
| 2026-12-14 | Initial implementation plan for the `weekly-schedule` specification: 55 sub-tasks, `T-SCHED-01` to `T-SCHED-55`. | Tasks phase of `weekly-schedule` (requirements v1.2, design v1.5, platform design v1.10, platform tasks v1.2, rule-engine tasks v1.1, auth-and-roles tasks v1.1). |

# Implementation Plan: Weekly Schedule, Shift Slots and Availability

## Overview

This plan builds the `SCHED` domain: the tables' ORM classes, the lifecycle and Shift Slot rules, the repositories, the services (schedules, Shift Slots, assignments, availability, open window, publication, settle), the two functions provided to `shift-handoffs`, the routes S1 to S14 and the screens SCR-10 (schedule part), SCR-11, SCR-20, SCR-21 and SCR-22. It builds on the foundation tasks `T-PLAT-01` to `T-PLAT-54` (`.kiro/specs/platform/tasks.md`), on `T-RULE-01` to `T-RULE-42` (`.kiro/specs/rule-engine/tasks.md`) and on `T-AUTH-01` to `T-AUTH-33` (`.kiro/specs/auth-and-roles/tasks.md`), and does not repeat them.

Reading guide:

- The task ID in square brackets (`T-SCHED-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_sched_05_1_...`, `test_nfr_conc_01_1_...`), as in platform design 13.5. `vitest` and Playwright titles start with the ID. The docstring first line of each Python test lists the IDs.
- "Design" names sections of `.kiro/specs/weekly-schedule/design.md`. Where a task cites a platform section it says "platform design". The sections of the Testing Strategy are named by their level, for example "Integration, settle".
- Every service method takes `actor: Actor` (`T-AUTH-06`), reads `clock.now()` once and passes `now`, `tz` and policy values to `domain/` (design 2.1).

Decisions that apply to the whole plan:

1. **Links for other specs.** `rule-engine/tasks.md` names three items of this spec. They are:
   - `weekly-schedule: ShiftSlot and WeeklySchedule ORM models` = `T-SCHED-01`.
   - `weekly-schedule: shift_slot_repository read methods` = `T-SCHED-07`.
   - `weekly-schedule: S10 route` = `T-SCHED-40`.

   Functions provided to `shift-handoffs` (design 2.5a): `assignment_service.lock_slot_for_handoff` = `T-SCHED-30`, `assignment_service.transfer_by_handoff` = `T-SCHED-31`. Settle functions used by other specs (design 3.4): `lifecycle_service.settle_schedule` = `T-SCHED-12`, `lifecycle_service.settle_due_schedules` = `T-SCHED-13`. The component `ViolationList` of platform design 8.1 has no earlier owner, so it is built in `T-SCHED-56`; `shift-handoffs` and `emergency-override` screens depend on it by that name.
2. **Hooks in specs whose `tasks.md` does not exist yet** are named, not numbered (design 2.5): `audit-log: AuditWriter`; `emergency-override: override_service.decide`, `emergency-override: override_service.apply`, `emergency-override: OverrideRequest` and `emergency-override: OverrideDialog`; `shift-handoffs: handoff_service.settle_offers`, `shift-handoffs: handoff_service.lock_active_offer_for_slot`, `shift-handoffs: handoff_service.cancel_for_assignment_change` and `shift-handoffs: handoff_service.create_offer (H1)`; `public-holidays: holiday_service.ensure_years`, `public-holidays: holiday_service.holiday_dates and status_for_years`, `public-holidays: HolidayStatusRead` and `public-holidays: manual holiday refresh (P1) component`. Tests of this spec use stubs of these hooks until the owning spec has built them (design, "Integration, hooks"); the stubs follow the signatures of design 2.5 exactly.
3. **No migration, table, column, route, role, environment variable, dependency or error code is added.** The tables come from `T-PLAT-26` and the constraint and index names from platform design 4.3 and 5.3. The routes S1 to S14 are those of platform design 6.4; the error classes are those of platform design 3.6. `EmptyBody` and `PageQuery` (platform design 6.1) come from `schemas/common.py` of `T-PLAT-13` (platform tasks v1.3).
4. **Time rules.** `domain/time_rules.py` comes from `T-PLAT-10`. Design 2.2 needs `work_week_bounds`, `local_date_of` and `is_sunday` from it; if the names of `T-PLAT-10` differ, only the call sites in `domain/lifecycle.py` and `domain/shift_slot.py` change.
5. **Lock tests run at service level** with separate sessions and the `after_lock` probe (`T-PLAT-15`, `T-PLAT-47`). The runs with four worker processes and the scenario registry entries are in `T-SCHED-43`, after the routes exist.
6. **Check order.** Every route test checks `401`, `403`, `404`, `403` (visibility), `409`, `422` in the order of `structure.md`; the matrix over all routes is `T-SCHED-44`.
7. **Boundary cases.** Use the approved tables in `requirements.md` and design 3.3 and 4.2 as the test baseline. Apply the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) to the availability deadline, last shift end and 24-hour slot limit. Compare each proposal with its requirement before adding tests. See the [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md).
8. **Seed.** Platform tasks (decision 4) leave the demonstration schedules to this spec; `T-SCHED-32` creates them through the services.
9. **`settle_offers` only in S7.** Design v1.5 2.5 also named S9; design v1.6 corrects 2.5 to match 6.1 (a schedule in `OPEN_FOR_AVAILABILITY` has no Handoff Offer). This plan calls `settle_offers` only in S7 (`T-SCHED-23`).

## Tasks

- [ ] 1. ORM models

  - [ ] 1.1 [T-SCHED-01] ORM models `WeeklySchedule`, `ShiftSlot` and `AvailabilitySubmission`
    - Build: `backend/app/models/weekly_schedule.py` (`WeeklySchedule`: `id`, `week_start_date`, `status`, `published_at`, `weekly_hour_cap_at_publish`), `backend/app/models/shift_slot.py` (`ShiftSlot`: `id`, `weekly_schedule_id`, `start_time`, `end_time`, `required_job_role_id`, `assigned_employee_id`, `assigned_via_override`) and `backend/app/models/availability_submission.py` (`AvailabilitySubmission`: `id`, `shift_slot_id`, `employee_id`, `is_available`, `submitted_at`), with the constraint and index names of platform design 4.3 and 5.3. No logic and no new migration.
    - Design: 2.6, Data Models.
    - Depends on: T-PLAT-26, T-PLAT-42, T-AUTH-01.
    - Done when: integration tests pass through the application role: `test_req_sched_01_6_week_start_date_that_is_not_a_sunday_violates_the_sunday_check`, `test_req_sched_01_3_second_schedule_for_one_week_violates_uq_weekly_schedules_week_start_date`, `test_req_sched_03_7_shift_slot_times_are_timestamptz_and_read_back_as_utc`, `test_req_sched_03_1_end_equal_to_start_violates_the_end_after_start_check`, `test_req_sched_03_2_duration_of_24_hours_and_1_second_violates_the_duration_check`, `test_req_sched_03_3_duration_of_exactly_24_hours_is_stored`, `test_req_sched_03_4_shift_slots_has_one_assigned_employee_column_and_no_assignment_table`, `test_req_sched_11_3_published_at_and_cap_snapshot_are_both_null_in_draft_and_open_and_both_set_after_publication`, `test_req_sched_02_9_deleting_a_shift_slot_cascades_to_its_availability_rows`, `test_req_sched_08_10_second_row_for_one_employee_and_slot_violates_uq_availability_submissions_employee_slot`, `test_req_sched_03_4_orm_columns_equal_migrated_columns_of_the_three_tables`.
    - _Requirements: REQ-SCHED-01.3, REQ-SCHED-01.6, REQ-SCHED-02.9, REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-03.3, REQ-SCHED-03.4, REQ-SCHED-03.7, REQ-SCHED-08.10, REQ-SCHED-11.3_

- [ ] 2. Domain: lifecycle and Shift Slot rules

  - [ ] 2.1 [T-SCHED-02] `domain/lifecycle.py`: transitions, actions and assignment modes
    - Build: `backend/app/domain/lifecycle.py` (part 1): `ALLOWED_TRANSITIONS` (the four edges of `business-rules.md`), `ScheduleAction`, `AssignmentMode`, `is_allowed(action, status)` (the table of design 3.5), `manual_target(action)` and `assignment_mode(status)` (the table of design 5.1). Standard library and `domain/enums.py` only; no clock call.
    - Design: 2.2, 3.1, 3.5, 5.1.
    - Depends on: T-PLAT-10.
    - Done when: unit tests in `backend/tests/unit/domain/test_lifecycle.py` pass: `test_req_sched_04_8_allowed_transitions_hold_exactly_the_four_edges_of_business_rules`, `test_req_sched_04_8_property_1_no_reverse_or_skipping_edge_is_allowed`, `test_req_sched_02_4_edit_slots_is_allowed_only_in_draft`, `test_req_sched_04_5_open_window_is_allowed_only_in_draft`, `test_req_sched_04_6_publish_is_allowed_only_in_open_for_availability`, `test_req_sched_06_3_locked_refuses_edit_slots_open_window_and_publish`, `test_req_sched_06_5_completed_refuses_every_action`, `test_req_sched_08_4_submit_availability_is_allowed_only_in_open_for_availability`, `test_req_sched_09_1_assignment_mode_per_state_matches_the_table_of_design_5_1`, `test_req_sched_04_8_manual_target_of_open_window_and_publish`, `test_nfr_rel_03_2_lifecycle_module_imports_no_core_module_and_no_clock_call`.
    - _Requirements: REQ-SCHED-02.4, REQ-SCHED-04.5, REQ-SCHED-04.6, REQ-SCHED-04.8, REQ-SCHED-06.3, REQ-SCHED-06.5, REQ-SCHED-08.4, REQ-SCHED-09.1, NFR-REL-03.2_

  - [ ] 2.2 [T-SCHED-03] `domain/lifecycle.py`: lock deadline and the due transition to `LOCKED`
    - Build: extend `backend/app/domain/lifecycle.py`: `lock_deadline(week_start, lock_offset_hours, tz)` (week start in UTC minus the offset as elapsed hours, over `time_rules` of `T-PLAT-10`) and `due_transitions(...)` for a `PUBLISHED` schedule: `now >= lock_deadline` returns `(LOCKED,)`. It takes `now` as an argument and never reads a clock.
    - Design: 2.2, 3.2, 3.3 (Lock deadline).
    - Depends on: T-SCHED-02, T-PLAT-10, T-PLAT-40.
    - Done when: unit tests with `instants_around` of the fake clock pass for the week of Sunday 2026-12-20 and offset 24: `test_req_sched_05_1_published_stays_published_one_second_before_the_deadline`, `test_req_sched_05_1_published_becomes_locked_exactly_at_the_deadline`, `test_req_sched_05_1_published_becomes_locked_one_second_after_the_deadline`, `test_req_sched_05_9_offsets_0_24_and_168_give_deadlines_0_24_and_168_elapsed_hours_before_week_start`, `test_req_sched_05_9_deadline_uses_the_offset_argument_and_nothing_stored`, `test_req_sched_05_1_deadline_of_the_week_of_2026_10_25_is_saturday_00_00_local`, `test_req_sched_05_1_draft_open_and_completed_have_no_lock_transition`, `test_req_sched_05_6_due_transitions_takes_now_as_an_argument`, `test_nfr_rel_03_3_lock_deadline_one_second_before_at_and_after_for_offsets_0_24_168`.
    - _Requirements: REQ-SCHED-05.1, REQ-SCHED-05.6, REQ-SCHED-05.9, NFR-REL-03.3_

  - [ ] 2.3 [T-SCHED-04] `domain/lifecycle.py`: Work Week end, `COMPLETED` and both transitions at once
    - Build: extend `backend/app/domain/lifecycle.py`: `work_week_end(week_start, tz)` (start of the next Work Week, exclusive end) and the `LOCKED` branch of `due_transitions`: `now > work_week_end` and `now > last_slot_end` (a missing `last_slot_end` needs only the first condition); a `PUBLISHED` schedule that satisfies both guards returns `(LOCKED, COMPLETED)`.
    - Design: 2.2, 3.2, 3.3 (End of a Work Week, Last slot, the table).
    - Depends on: T-SCHED-03.
    - Done when: unit tests with `instants_around` pass: `test_req_sched_05_3_locked_stays_locked_when_the_last_slot_ends_sunday_06_00_and_now_is_06_00_00`, `test_req_sched_05_3_locked_becomes_completed_at_06_00_01`, `test_req_sched_05_3_last_slot_ends_saturday_22_00_now_sunday_00_00_00_stays_locked`, `test_req_sched_05_3_same_schedule_at_sunday_00_00_01_becomes_completed`, `test_req_sched_05_5_midnight_crossing_slot_at_the_week_end_keeps_the_schedule_locked_until_it_ends`, `test_req_sched_05_4_published_with_both_guards_true_returns_locked_then_completed`, `test_req_sched_05_3_week_of_2026_03_22_has_167_hours_and_week_of_2026_10_25_has_169_hours_and_both_end_at_next_local_sunday_midnight`, `test_req_sched_05_3_property_3_equality_cases_for_deadline_week_end_and_last_slot_end`, `test_req_sched_04_8_property_1_every_due_sequence_is_made_of_allowed_transitions`, `test_nfr_rel_03_3_completed_one_second_before_at_and_after_each_boundary`.
    - _Requirements: REQ-SCHED-04.8, REQ-SCHED-05.3, REQ-SCHED-05.4, REQ-SCHED-05.5, NFR-REL-03.3_

  - [ ] 2.4 [T-SCHED-05] `domain/shift_slot.py`: slot invariants and week membership
    - Build: `backend/app/domain/shift_slot.py`: `MAX_SLOT_DURATION`, `SlotFault` (`NOT_AWARE`, `END_NOT_AFTER_START`, `TOO_LONG`, `START_OUTSIDE_WEEK`), `check_slot_times(start, end, week_start, tz)` returning every fault found (duration as exact UTC difference, week bounds half-open) and `start_date(start, tz)`. Standard library and `domain/time_rules.py` only.
    - Design: 2.2, 4.2.
    - Depends on: T-PLAT-10.
    - Done when: unit tests pass, one per row of the table of design 4.2: `test_req_sched_03_1_end_equal_to_start_and_end_before_start_give_end_not_after_start`, `test_req_sched_03_1_slot_of_one_minute_is_accepted`, `test_req_sched_03_3_slot_of_exactly_24_hours_is_accepted`, `test_req_sched_03_2_slot_of_24_hours_and_1_second_gives_too_long`, `test_req_sched_03_2_spring_change_slot_of_23_hours_is_accepted_and_autumn_change_slot_of_25_hours_is_too_long`, `test_req_sched_03_5_tuesday_22_00_to_wednesday_06_00_starts_on_tuesday`, `test_req_sched_03_6_saturday_22_00_to_sunday_06_00_stays_in_the_week_of_saturday_and_is_shown_on_saturday`, `test_req_sched_03_8_start_at_week_start_is_accepted_and_start_at_week_end_and_one_second_before_week_start_are_outside`, `test_req_sched_02_5_naive_datetime_gives_not_aware`, `test_req_sched_03_1_every_fault_is_reported_together`, `test_req_sched_03_5_property_5_slot_is_valid_if_and_only_if_the_three_conditions_hold`.
    - _Requirements: REQ-SCHED-02.5, REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-03.3, REQ-SCHED-03.5, REQ-SCHED-03.6, REQ-SCHED-03.8_

- [ ] 3. Repositories

  - [ ] 3.1 [T-SCHED-06] `schedule_repository`
    - Build: `backend/app/repositories/schedule_repository.py`: `get`, `exists_for_week`, `insert`, `list_page(exclude_draft)`, `list_settle_candidates` (one query: id, status, week start and `max(end_time)` of `PUBLISHED` and `LOCKED` schedules), `set_status`, `mark_published(session, id, now) -> int` (one `UPDATE` that sets `status`, `published_at` and `weekly_hour_cap_at_publish = (SELECT weekly_hour_cap FROM scheduling_policy)` and returns the cap with `RETURNING`). Lock helpers come from `repositories/base.py`. No commit.
    - Design: 2.4, 6.2 (Snapshot).
    - Depends on: T-SCHED-01, T-PLAT-15, T-PLAT-42.
    - Done when: integration tests pass: `test_req_sched_01_2_exists_for_week_is_true_for_each_of_the_five_states`, `test_req_sched_01_3_insert_of_a_second_schedule_for_one_week_raises_the_unique_index_error`, `test_req_sched_14_1_list_page_excludes_draft_when_asked_and_orders_newest_week_first`, `test_req_sched_05_6_list_settle_candidates_returns_only_published_and_locked_rows_with_max_end_time_in_one_statement`, `test_req_sched_11_1_mark_published_sets_status_published_at_and_the_policy_cap_in_one_update`, `test_req_sched_11_1_mark_published_returns_the_stored_cap`, `test_req_sched_11_3_rows_that_are_not_published_hold_no_cap_and_no_published_at`.
    - _Requirements: REQ-SCHED-01.2, REQ-SCHED-01.3, REQ-SCHED-05.6, REQ-SCHED-11.1, REQ-SCHED-11.3, REQ-SCHED-14.1_

  - [ ] 3.2 [T-SCHED-07] `shift_slot_repository` read methods
    - Build: `backend/app/repositories/shift_slot_repository.py` (part 1, read only): `get`, `list_for_schedule` (joined with the Job Role, ordered by `start_time, id`), `count_for_schedule`, `max_end_time`, `list_unassigned`, `list_assigned_to`, and the read methods that `validation_service` and the MCP tools use (slot by id, slots of a schedule, assigned slots of given Employees in a window, inclusive; rule-engine design 2.4). This is the repository that `T-RULE-13`, `T-RULE-14`, `T-RULE-17` and `T-RULE-18` wait for.
    - Design: 2.4.
    - Depends on: T-SCHED-01, T-PLAT-42.
    - Done when: integration tests pass: `test_req_sched_03_5_list_for_schedule_orders_by_start_time_then_id_and_includes_the_job_role`, `test_req_sched_04_3_count_for_schedule_is_zero_for_an_empty_schedule`, `test_req_sched_05_5_max_end_time_includes_a_slot_that_ends_in_the_next_week`, `test_req_sched_13_1_list_unassigned_returns_slots_without_employee_ordered_by_start_time_and_id`, `test_req_sched_14_4_list_assigned_to_returns_only_slots_of_that_employee`, `test_req_sched_09_4_window_read_returns_assigned_slots_of_the_given_employees_including_both_edges`, `test_req_sched_09_4_window_read_leaves_out_unassigned_slots`.
    - _Requirements: REQ-SCHED-03.5, REQ-SCHED-04.3, REQ-SCHED-05.5, REQ-SCHED-09.4, REQ-SCHED-13.1, REQ-SCHED-14.4_

  - [ ] 3.3 [T-SCHED-08] `shift_slot_repository` write methods
    - Build: extend `backend/app/repositories/shift_slot_repository.py`: `insert`, `update`, `delete`, `set_assignment(session, slot_id, employee_id | None, via_override)`. No commit, no decision.
    - Design: 2.4, 4.1, 5.1.
    - Depends on: T-SCHED-07, T-PLAT-15.
    - Done when: integration tests pass: `test_req_sched_02_1_insert_saves_an_unassigned_slot_with_the_flag_false`, `test_req_sched_02_2_update_changes_only_the_given_fields`, `test_req_sched_02_3_delete_removes_the_row`, `test_req_sched_02_9_delete_removes_the_availability_rows_of_the_slot`, `test_req_sched_09_12_set_assignment_replaces_the_previous_employee`, `test_req_sched_09_8_set_assignment_with_none_unassigns_and_sets_the_flag_false`, `test_req_sched_09_6_set_assignment_with_via_override_true_stores_the_flag`, `test_req_sched_03_4_flag_true_with_no_employee_violates_the_check_constraint`.
    - _Requirements: REQ-SCHED-02.1, REQ-SCHED-02.2, REQ-SCHED-02.3, REQ-SCHED-02.9, REQ-SCHED-03.4, REQ-SCHED-09.6, REQ-SCHED-09.8, REQ-SCHED-09.12_

  - [ ] 3.4 [T-SCHED-09] `availability_repository`
    - Build: `backend/app/repositories/availability_repository.py`: `upsert` (`INSERT ... ON CONFLICT (employee_id, shift_slot_id) DO UPDATE` of `is_available` and `submitted_at`), `mark_for(slot_id, employee_id)`, `marks_of_employee(schedule_id, employee_id)`, `marks_for_slot(slot_id)`.
    - Design: 2.4, 7.2.
    - Depends on: T-SCHED-01, T-PLAT-42.
    - Done when: integration tests pass: `test_req_sched_08_1_upsert_inserts_a_mark_with_submitted_at_from_the_given_time`, `test_req_sched_08_10_second_upsert_replaces_the_mark_and_submitted_at_and_leaves_one_row`, `test_req_sched_07_9_marks_of_employee_returns_only_the_marks_of_that_employee_in_that_schedule`, `test_req_sched_12_1_mark_for_returns_unavailable_available_or_none`, `test_req_sched_12_3_mark_for_returns_none_for_an_employee_without_a_mark`, `test_req_sched_17_1_marks_for_slot_returns_every_mark_of_the_slot`.
    - _Requirements: REQ-SCHED-07.9, REQ-SCHED-08.1, REQ-SCHED-08.10, REQ-SCHED-12.1, REQ-SCHED-12.3, REQ-SCHED-17.1_

- [ ] 4. DTOs

  - [ ] 4.1 [T-SCHED-10] Schedule and Shift Slot DTOs with audience mappers
    - Build: `backend/app/schemas/schedule.py` and `backend/app/schemas/shift_slot.py` (`extra="forbid"`, strict): `ScheduleCreate`, `ScheduleSummaryEmployeeRead`, `ScheduleSummaryStaffRead`, `ScheduleStaffRead`, `ScheduleEmployeeRead`, `ShiftSlotStaffRead`, `ShiftSlotEmployeeRead`, `SlotCreate`, `SlotUpdate` (three optional fields, at least one present), `PageQuery` (if not in `schemas/common.py`), and explicit mappers per audience from ORM rows (no automatic copy; `start_date` from `domain.shift_slot.start_date`; `is_read_only` true for `COMPLETED`, for every Employee and for every HR Admin; `business_timezone`). Types of `frontend/src/types/` are written in `T-SCHED-45`.
    - Design: 9, 11.1.
    - Depends on: T-SCHED-05, T-PLAT-13, T-RULE-16, `public-holidays: HolidayStatusRead`.
    - Done when: unit tests pass: `test_req_sched_14_6_employee_slot_dto_has_no_assigned_employee_mark_or_hours_field`, `test_req_sched_14_4_employee_schedule_dto_has_no_cap_snapshot_and_no_holiday_status`, `test_req_sched_11_4_staff_schedule_dto_has_weekly_hour_cap_at_publish`, `test_req_sched_03_6_slot_dto_start_date_is_the_local_start_day_of_a_saturday_night_slot`, `test_req_sched_03_7_slot_dto_times_serialize_as_utc_with_z`, `test_req_sched_02_5_slot_create_rejects_a_missing_field_an_unknown_field_and_a_naive_datetime`, `test_req_sched_02_2_slot_update_needs_at_least_one_field`, `test_req_sched_01_4_schedule_create_rejects_a_missing_and_a_non_date_value`, `test_req_sched_06_6_is_read_only_is_true_for_completed_and_for_every_hr_admin`, `test_nfr_priv_05_2_no_schedule_dto_has_an_email_or_contact_field`, `test_nfr_priv_05_5_no_schedule_dto_has_a_password_hash_field`.
    - _Requirements: REQ-SCHED-01.4, REQ-SCHED-02.2, REQ-SCHED-02.5, REQ-SCHED-03.6, REQ-SCHED-03.7, REQ-SCHED-06.6, REQ-SCHED-11.4, REQ-SCHED-14.4, REQ-SCHED-14.6, NFR-PRIV-05.2, NFR-PRIV-05.5_

  - [ ] 4.2 [T-SCHED-11] Assignment, publication, availability and Staffing Gap DTOs
    - Build: `backend/app/schemas/schedule.py`, `shift_slot.py` and `availability.py`: `AssignmentRequest` (`employee_id: UUID | null` with the key required, `override: OverrideRequest | null`), `AssignmentResult` (`shift_slot`, `validation_findings: list[ViolationRead]`, `availability_warnings` with the item `{code, employee_id, shift_slot_id}`, `override_applied`, `overridden_rule_codes`), `PublishRequest`, `PublishResult`, `EmptyBody` (strict, no field; added to `schemas/common.py` if absent), `ValidationRead`, `StaffingGapsRead`, `AvailabilityViewRead`, `AvailabilityMarkRequest`, `AvailabilityMarkRead`, `AvailabilitySubmissionsRead`.
    - Design: 10, 11.1.
    - Depends on: T-SCHED-10, T-RULE-15, T-PLAT-13, `emergency-override: OverrideRequest`.
    - Done when: unit tests pass: `test_req_sched_09_11_assignment_result_has_separate_fields_for_findings_and_warnings`, `test_req_sched_09_3_validation_findings_is_an_empty_list_and_never_null`, `test_req_sched_12_4_warning_item_is_not_a_violation_read_and_has_exactly_three_fields`, `test_req_sched_09_2_assignment_request_needs_the_employee_id_key_and_accepts_null`, `test_req_sched_08_8_mark_request_has_only_the_mark_field_and_rejects_employee_id`, `test_req_sched_08_3_a_mark_other_than_available_or_unavailable_is_rejected`, `test_req_sched_07_2_availability_view_item_has_exactly_the_fields_of_design_11_1`, `test_req_sched_07_4_availability_view_item_has_no_assignment_or_other_employee_field`, `test_req_sched_17_1_submissions_item_has_employee_id_full_name_is_active_and_mark_or_null`, `test_req_sched_10_3_publish_result_has_override_applied_and_overridden_rule_codes`, `test_req_sched_04_1_empty_body_rejects_any_field`.
    - _Requirements: REQ-SCHED-04.1, REQ-SCHED-07.2, REQ-SCHED-07.4, REQ-SCHED-08.3, REQ-SCHED-08.8, REQ-SCHED-09.2, REQ-SCHED-09.3, REQ-SCHED-09.11, REQ-SCHED-10.3, REQ-SCHED-12.4, REQ-SCHED-17.1_

- [ ] 5. Settle (`lifecycle_service`)

  - [ ] 5.1 [T-SCHED-12] `lifecycle_service.settle_schedule` (lock L11)
    - Build: `backend/app/services/lifecycle_service.py` (part 1): `settle_schedule(schedule_id) -> ScheduleStatus` by the four steps of design 3.4: read the schedule, `max(end_time)` and the policy (`PolicyService.current_values`) without a lock and return when nothing is due, open a transaction with the schedule row `SETTLE`, re-read with a new `now`, evaluate again, and for each due state call `set_status` and `AuditWriter.record(actor=SYSTEM, action=SCHEDULE_LOCKED | SCHEDULE_COMPLETED, entity=WEEKLY_SCHEDULE, details={"previous_state", "new_state"})`; a violation of `uq_audit_once_per_entity` counts as "already settled". The service asserts each change against `ALLOWED_TRANSITIONS`.
    - Design: 2.3, 3.2, 3.4, 12 (c).
    - Depends on: T-SCHED-04, T-SCHED-06, T-SCHED-07, T-RULE-19, `audit-log: AuditWriter`, T-PLAT-14, T-PLAT-15, T-PLAT-40, T-PLAT-48.
    - Done when: integration tests (Integration, settle) pass: `test_req_sched_05_1_read_one_second_before_the_deadline_keeps_published_and_opens_no_transaction`, `test_req_sched_05_1_read_at_the_deadline_makes_the_schedule_locked`, `test_req_sched_05_1_read_one_second_after_the_deadline_makes_the_schedule_locked`, `test_req_sched_05_3_locked_stays_locked_at_the_last_slot_end_and_completes_one_second_later`, `test_req_sched_05_4_published_schedule_past_both_boundaries_gets_locked_then_completed_with_seq_in_order`, `test_req_sched_05_6_settle_runs_when_a_service_reads_or_mutates_the_schedule`, `test_req_sched_05_7_settle_commits_before_the_main_transaction_and_survives_its_rollback`, `test_req_sched_05_9_the_lock_offset_in_force_at_the_read_decides_the_deadline`, `test_req_sched_05_8_a_unique_audit_violation_is_treated_as_already_settled`, `test_req_sched_15_2_system_entries_have_actor_system_utc_timestamp_schedule_entity_and_previous_and_new_state`, `test_req_sched_15_7_actions_are_schedule_locked_and_schedule_completed`, `test_req_sched_15_5_failing_audit_insert_rolls_back_the_status_change_and_gives_internal_error`, `test_nfr_aud_02_2_failing_status_update_leaves_no_system_audit_entry`.
    - _Requirements: REQ-SCHED-05.1, REQ-SCHED-05.3, REQ-SCHED-05.4, REQ-SCHED-05.6, REQ-SCHED-05.7, REQ-SCHED-05.8, REQ-SCHED-05.9, REQ-SCHED-15.2, REQ-SCHED-15.5, REQ-SCHED-15.7, NFR-AUD-02.2_

  - [ ] 5.2 [T-SCHED-13] `lifecycle_service.settle_due_schedules`
    - Build: extend `backend/app/services/lifecycle_service.py`: `settle_due_schedules() -> None` reads `list_settle_candidates` once, evaluates `due_transitions` for each row and calls `settle_schedule` for every due row; no transaction is opened when nothing is due. Used by S1 and by `audit-log` (U1).
    - Design: 2.3, 3.4.
    - Depends on: T-SCHED-12.
    - Done when: integration tests pass: `test_req_sched_05_6_settle_due_schedules_locks_every_due_published_schedule_in_one_call`, `test_req_sched_05_6_schedules_that_are_not_due_stay_unchanged`, `test_req_sched_05_6_one_candidates_statement_and_no_transaction_when_nothing_is_due`, `test_req_sched_05_3_a_locked_schedule_is_completed_after_its_last_slot_ended`, `test_req_sched_05_1_a_published_schedule_one_second_before_its_deadline_is_not_locked`, `test_req_sched_05_8_a_second_call_writes_no_new_entry`.
    - _Requirements: REQ-SCHED-05.1, REQ-SCHED-05.3, REQ-SCHED-05.6, REQ-SCHED-05.8_

  - [ ] 5.3 [T-SCHED-14] Lock L11 under concurrent reads (Property 2)
    - Build: `backend/tests/integration/test_settle_locks.py` on the harness of `T-PLAT-47`: 10 concurrent `settle_schedule` calls for one due schedule, 20 repetitions, with `after_lock` holding the first `SETTLE` lock; a due `(LOCKED, COMPLETED)` pair; repeated settling. Fix `lifecycle_service` if a test shows a defect.
    - Design: 3.4, 12 (c), Correctness Properties (Property 2), Testing Strategy (Integration, locks and settle).
    - Depends on: T-SCHED-12, T-SCHED-13, T-PLAT-47.
    - Done when: integration tests pass: `test_req_sched_05_8_ten_concurrent_reads_at_the_deadline_write_one_schedule_locked_entry`, `test_req_sched_05_8_the_second_reader_waits_on_the_row_lock_re_reads_locked_and_writes_nothing`, `test_req_sched_05_8_property_2_two_due_transitions_and_concurrent_reads_leave_one_locked_and_one_completed_entry`, `test_req_sched_05_6_property_2_settling_twice_equals_settling_once`, `test_req_sched_15_2_every_entry_has_actor_system_and_previous_and_new_state`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-SCHED-05.6, REQ-SCHED-05.8, REQ-SCHED-15.2, NFR-CONC-01.5_

- [ ] 6. Services: schedules and Shift Slots

  - [ ] 6.1 [T-SCHED-15] `schedule_service.create`
    - Build: `backend/app/services/schedule_service.py` (part 1): `create(*, actor, body)` as route S2: `peek("week_start_date")` and the existence check (`409`), then `body.parse()` into `ScheduleCreate` (`422` with field `week_start_date` for a missing or non-date value, a start that is not a Sunday in the business timezone, and a Work Week whose start is not later than `now`), insert in `DRAFT` with zero slots (lock L01: the unique index decides a lost race, `map_db_error` gives `409`), commit, then call `holiday_service.ensure_years(covered_years(week_start))` outside any transaction; the response carries `holiday_status`.
    - Design: 2.3, 2.5 (`holiday_service` row), 4.3 (L01), 11.2 (S2).
    - Depends on: T-SCHED-05, T-SCHED-06, T-SCHED-10, T-AUTH-06, T-PLAT-14, T-PLAT-16, T-PLAT-40, `public-holidays: holiday_service.ensure_years`.
    - Done when: integration tests pass with the fake clock: `test_req_sched_01_1_valid_future_sunday_creates_a_draft_schedule_with_zero_slots`, `test_req_sched_01_2_existing_schedule_in_each_of_five_states_gives_409_and_stays_unchanged`, `test_req_sched_01_3_lost_unique_index_race_maps_to_409_conflict`, `test_req_sched_01_4_missing_and_non_date_week_start_date_give_422_with_the_field_name`, `test_req_sched_01_6_week_is_identified_by_its_start_date_in_the_business_timezone`, `test_req_sched_01_7_monday_and_saturday_give_422_and_create_nothing`, `test_req_sched_01_8_start_one_second_after_now_is_created_and_start_at_now_and_one_second_before_give_422`, `test_req_sched_01_9_holiday_failure_still_creates_the_schedule_and_returns_the_stale_status`, `test_req_sched_01_9_holiday_service_is_called_after_the_commit_with_the_covered_years_and_outside_a_transaction`.
    - _Requirements: REQ-SCHED-01.1, REQ-SCHED-01.2, REQ-SCHED-01.3, REQ-SCHED-01.4, REQ-SCHED-01.6, REQ-SCHED-01.7, REQ-SCHED-01.8, REQ-SCHED-01.9_

  - [ ] 6.2 [T-SCHED-16] `schedule_service.list` and `detail`
    - Build: extend `backend/app/services/schedule_service.py`: `list(*, actor, query)` (calls `settle_due_schedules`, then a read-only snapshot; Employees get no `DRAFT` rows and the three-field DTO, staff the full DTO) and `detail(*, actor, schedule_id)` (`settle_schedule`, `404`, then `403` for an Employee and `DRAFT`; audience DTO per design 9: staff full with `weekly_hour_cap_at_publish`, `holiday_status` and `is_holiday_shift` from `holiday_service.holiday_dates` and `status_for_years`; Employee: `shift_slots: []` in `OPEN_FOR_AVAILABILITY`, only own slots in `PUBLISHED`, `LOCKED` and `COMPLETED`). A malformed id is `404`.
    - Design: 2.3, 2.5 (`holiday_service` rows), 9, 11.2 (S1, S3).
    - Depends on: T-SCHED-07, T-SCHED-10, T-SCHED-12, T-SCHED-13, T-SCHED-15, `public-holidays: holiday_service.holiday_dates and status_for_years`.
    - Done when: integration tests pass: `test_req_sched_14_1_employee_detail_of_a_draft_schedule_gives_forbidden`, `test_req_sched_14_1_employee_list_omits_draft_rows_and_the_staff_list_shows_every_state`, `test_req_sched_14_2_shift_manager_gets_slots_and_assignments_in_every_state`, `test_req_sched_14_3_hr_admin_gets_every_state_including_draft_as_read_only`, `test_req_sched_14_4_employee_gets_only_own_assigned_slots_in_published_locked_and_completed`, `test_req_sched_14_4_open_schedule_gives_the_employee_a_header_and_no_slots`, `test_req_sched_14_5_employee_without_an_assignment_gets_an_empty_slot_list`, `test_req_sched_14_6_employee_response_holds_no_other_employee_name_id_mark_or_hours`, `test_req_sched_14_7_actor_comes_from_the_service_argument_and_not_from_the_request_content`, `test_req_sched_11_4_staff_detail_returns_the_cap_snapshot_in_published_locked_and_completed`, `test_req_sched_06_6_completed_schedule_is_returned_with_is_read_only_true`, `test_req_sched_14_10_unknown_and_malformed_ids_give_not_found`, `test_req_sched_05_1_detail_read_at_the_lock_deadline_returns_locked`, `test_nfr_priv_05_1_two_employees_see_nothing_of_each_other_in_list_and_detail`.
    - _Requirements: REQ-SCHED-05.1, REQ-SCHED-06.6, REQ-SCHED-11.4, REQ-SCHED-14.1, REQ-SCHED-14.2, REQ-SCHED-14.3, REQ-SCHED-14.4, REQ-SCHED-14.5, REQ-SCHED-14.6, REQ-SCHED-14.7, REQ-SCHED-14.10, NFR-PRIV-05.1_

  - [ ] 6.3 [T-SCHED-17] `schedule_service.staffing_gaps` and `validation`
    - Build: extend `backend/app/services/schedule_service.py`: `staffing_gaps(*, actor, schedule_id)` (settle, `404`, `list_unassigned` when the status is `PUBLISHED` or `LOCKED`, otherwise `items: []`; same content for HR Admin) and `validation(*, actor, schedule_id)` (settle, `404`, `REPEATABLE READ` read-only transaction, `validation_service.validate_schedule` once, mapped with `ViolationRead`; answers in every state).
    - Design: 2.3, 8, 10 (whole schedule), 11.2 (S10, S11).
    - Depends on: T-SCHED-07, T-SCHED-11, T-SCHED-12, T-RULE-15, T-RULE-18.
    - Done when: integration tests pass: `test_req_sched_13_1_published_schedule_returns_every_unassigned_slot_with_times_and_job_role`, `test_req_sched_13_2_fully_assigned_schedule_returns_an_empty_list`, `test_req_sched_13_3_draft_open_and_completed_schedules_return_no_gaps_even_with_unassigned_slots`, `test_req_sched_13_4_an_unassigned_slot_appears_in_the_next_response`, `test_req_sched_13_6_unknown_schedule_gives_not_found`, `test_req_sched_13_7_hr_admin_gets_the_same_items_as_the_shift_manager`, `test_req_sched_13_1_a_schedule_that_just_became_locked_is_classified_after_the_settle_step`, `test_req_sched_09_4_validation_returns_the_violations_of_the_whole_schedule_in_draft_and_open`, `test_req_sched_09_17_hr_admin_gets_the_same_findings_as_read_only`, `test_req_sched_10_1_validation_calls_validate_schedule_once_with_the_schedule_id`, `test_req_sched_16_2_every_violation_found_is_listed_with_the_rule_engine_fields`.
    - _Requirements: REQ-SCHED-09.4, REQ-SCHED-09.17, REQ-SCHED-10.1, REQ-SCHED-13.1, REQ-SCHED-13.2, REQ-SCHED-13.3, REQ-SCHED-13.4, REQ-SCHED-13.6, REQ-SCHED-13.7, REQ-SCHED-16.2_

  - [ ] 6.4 [T-SCHED-18] `shift_slot_service.add`
    - Build: `backend/app/services/shift_slot_service.py` (part 1): `add(*, actor, schedule_id, body)` as route S4 and lock L02: settle, `404` schedule, `peek("required_job_role_id")`, schedule `GUARD_SHARE`, `JobRoleService.lock_active_for_slot` (`404` unknown, `409` deactivated), re-read the status (`409` when not `DRAFT`, using `is_allowed`), then `body.parse()` and `check_slot_times` (`422 VALIDATION_ERROR` with `fields`), insert unassigned.
    - Design: 2.3, 4.1, 4.2, 4.3.
    - Depends on: T-SCHED-02, T-SCHED-05, T-SCHED-08, T-SCHED-10, T-SCHED-12, T-RULE-22, T-PLAT-16.
    - Done when: integration tests pass: `test_req_sched_02_1_valid_slot_in_draft_is_saved_unassigned`, `test_req_sched_02_4_add_in_open_published_and_completed_gives_409_and_changes_nothing`, `test_req_sched_06_3_add_in_locked_gives_409`, `test_req_sched_02_5_missing_start_end_or_job_role_and_invalid_values_give_422`, `test_req_sched_02_6_deactivated_job_role_gives_409`, `test_req_sched_02_7_unknown_schedule_and_unknown_job_role_give_404`, `test_req_sched_03_1_end_before_start_gives_422_with_field_names`, `test_req_sched_03_2_slot_over_24_hours_gives_422`, `test_req_sched_03_3_slot_of_exactly_24_hours_is_saved`, `test_req_sched_03_5_saturday_night_slot_is_saved_in_the_schedule_of_its_start_day`, `test_req_sched_03_8_start_outside_the_work_week_gives_422`.
    - _Requirements: REQ-SCHED-02.1, REQ-SCHED-02.4, REQ-SCHED-02.5, REQ-SCHED-02.6, REQ-SCHED-02.7, REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-03.3, REQ-SCHED-03.5, REQ-SCHED-03.8, REQ-SCHED-06.3_

  - [ ] 6.5 [T-SCHED-19] `shift_slot_service.edit` and `delete`
    - Build: extend `backend/app/services/shift_slot_service.py`: `edit(*, actor, schedule_id, slot_id, body)` (S5: slot `CONTESTED`, schedule and Job Role `GUARD_SHARE`; `SlotUpdate` merged with the stored values and checked as a whole; a changed time or Job Role never changes the assignment) and `delete(*, actor, schedule_id, slot_id)` (S6: slot `CONTESTED`; the row, its assignment and its availability rows disappear). A slot of another schedule is `404`.
    - Design: 2.3, 4.1, 4.3.
    - Depends on: T-SCHED-18.
    - Done when: integration tests pass: `test_req_sched_02_2_edit_saves_valid_changes_and_keeps_the_assignment`, `test_req_sched_02_2_edit_merges_partial_fields_with_the_stored_values_before_checking`, `test_req_sched_03_1_edit_that_makes_end_before_start_gives_422_and_keeps_the_slot`, `test_req_sched_03_2_edit_that_makes_the_slot_longer_than_24_hours_gives_422`, `test_req_sched_02_3_delete_removes_the_slot_in_draft`, `test_req_sched_02_9_delete_removes_the_assignment_and_the_availability_submissions_of_the_slot`, `test_req_sched_02_4_edit_and_delete_in_open_and_published_give_409`, `test_req_sched_06_3_edit_and_delete_in_locked_give_409`, `test_req_sched_06_5_edit_and_delete_in_completed_give_409`, `test_req_sched_02_5_empty_edit_body_gives_422`, `test_req_sched_02_6_edit_to_a_deactivated_job_role_gives_409`, `test_req_sched_02_7_unknown_slot_and_slot_of_another_schedule_give_404`.
    - _Requirements: REQ-SCHED-02.2, REQ-SCHED-02.3, REQ-SCHED-02.4, REQ-SCHED-02.5, REQ-SCHED-02.6, REQ-SCHED-02.7, REQ-SCHED-02.9, REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-06.3, REQ-SCHED-06.5_

- [ ] 7. Services: assignments

  - [ ] 7.1 [T-SCHED-20] `assignment_service.change` in `DRAFT` and `OPEN_FOR_AVAILABILITY`
    - Build: `backend/app/services/assignment_service.py` (part 1): `change(*, actor, schedule_id, slot_id, body)` as route S7, steps 1 to 6, 8, 10 and 11 of design 5.2 without the override hook and the offer hooks: settle the schedule, `404` for schedule, slot of that schedule and the user named by `peek("employee_id")`, lock L05 (schedule `GUARD_SHARE`, previous and new Employee `GUARD_EXCLUSIVE` in ascending id, slot `CONTESTED`), re-read, `409` for `COMPLETED`, for a slot with `start_time <= now` and for an inactive Employee, `validate_assignment` unless unassigning or the id is malformed, then `body.parse()` and `422` when the target is not an Employee; in `FINDINGS` mode save and return the Violations as `validation_findings`; `employee_id: null` unassigns; `assigned_via_override` is `false`.
    - Design: 2.3, 5.1, 5.2, 5.4.
    - Depends on: T-SCHED-02, T-SCHED-08, T-SCHED-11, T-SCHED-12, T-RULE-17.
    - Done when: integration tests pass: `test_req_sched_09_1_assignment_in_draft_and_open_calls_validate_assignment_with_slot_and_employee`, `test_req_sched_09_2_violations_in_draft_are_saved_and_returned_as_validation_findings`, `test_req_sched_09_2_violations_in_open_are_saved_and_returned_as_validation_findings`, `test_req_sched_09_3_no_violation_saves_and_returns_an_empty_findings_list`, `test_req_sched_09_8_employee_id_null_leaves_the_slot_without_an_employee`, `test_req_sched_09_12_assigning_a_slot_that_has_an_employee_replaces_it_with_the_same_validation`, `test_req_sched_03_4_after_two_assignments_the_slot_has_exactly_one_employee`, `test_req_sched_09_10_unknown_schedule_slot_and_employee_give_404`, `test_req_sched_09_14_inactive_employee_gives_409_and_keeps_the_assignment`, `test_req_sched_09_15_slot_starting_one_second_after_now_is_saved_and_at_now_and_one_second_before_give_409`, `test_req_sched_06_5_completed_schedule_gives_409`, `test_req_sched_09_1_target_with_another_system_role_gives_422_on_employee_id`, `test_req_sched_09_1_malformed_employee_id_skips_validation_and_gives_422`, `test_req_sched_09_13_lock_order_is_schedule_then_employees_by_ascending_id_then_slot`.
    - _Requirements: REQ-SCHED-03.4, REQ-SCHED-06.5, REQ-SCHED-09.1, REQ-SCHED-09.2, REQ-SCHED-09.3, REQ-SCHED-09.8, REQ-SCHED-09.10, REQ-SCHED-09.12, REQ-SCHED-09.13, REQ-SCHED-09.14, REQ-SCHED-09.15_

  - [ ] 7.2 [T-SCHED-21] `assignment_service.change` in `PUBLISHED`, `LOCKED` and with an Emergency Override
    - Build: extend `backend/app/services/assignment_service.py`: step 5 `409` for `LOCKED` without `override` in the body (before validation); step 7 `override_service.decide(action=ASSIGN, schedule_status, body, violations, target=OverrideTarget(...), now)` whenever the body has an `override` (in `DRAFT` and `OPEN_FOR_AVAILABILITY` the hook raises `409`); step 9 `RuleViolationError` with all Violations when the mode is `BLOCKING` and the outcome is `NOT_REQUESTED`; `OverrideMismatchError` and the hook's other errors pass through; `set_assignment` with `via_override = true` only for an `ACCEPTED` outcome and a new Employee; `override_service.apply` after the write.
    - Design: 2.5 (`override_service` rows), 5.1, 5.2 (steps 5, 7, 9, 10), 10.
    - Depends on: T-SCHED-20, T-RULE-15, `emergency-override: override_service.decide`, `emergency-override: override_service.apply`.
    - Done when: integration tests with a stub `override_service` pass: `test_req_sched_09_5_published_assignment_with_violations_and_no_override_gives_422_and_changes_nothing`, `test_req_sched_09_7_published_assignment_without_violations_is_saved`, `test_req_sched_09_6_published_assignment_with_override_calls_decide_and_apply_with_the_assign_action`, `test_req_sched_09_6_accepted_outcome_saves_and_sets_assigned_via_override_true`, `test_req_sched_09_6_normal_action_outcome_saves_with_the_flag_false`, `test_req_sched_09_6_unassign_with_an_accepted_outcome_sets_the_flag_false`, `test_req_sched_09_6_decide_receives_violations_target_status_and_now_of_the_request`, `test_req_sched_06_1_locked_assignment_without_override_gives_409_before_validation_and_keeps_the_assignment`, `test_req_sched_06_2_locked_assignment_with_override_is_decided_by_the_hook_with_status_locked`, `test_req_sched_06_5_completed_assignment_with_override_gives_409_and_decide_is_not_called`, `test_req_sched_16_1_blocked_response_has_code_rule_violation_and_the_violations_list_of_structure_md`, `test_req_sched_16_2_every_violation_found_is_listed_in_the_blocked_response`, `test_req_sched_16_3_blocked_request_leaves_state_assignments_and_audit_entries_unchanged`, `test_req_sched_16_4_blocked_response_has_no_stack_trace_sql_or_path`, `test_req_sched_16_5_override_mismatch_from_the_hook_gives_409_and_changes_nothing`, `test_req_sched_09_5_property_6_outcome_table_for_every_state_violation_override_and_employee_change`.
    - _Requirements: REQ-SCHED-06.1, REQ-SCHED-06.2, REQ-SCHED-06.5, REQ-SCHED-09.5, REQ-SCHED-09.6, REQ-SCHED-09.7, REQ-SCHED-16.1, REQ-SCHED-16.2, REQ-SCHED-16.3, REQ-SCHED-16.4, REQ-SCHED-16.5_

  - [ ] 7.3 [T-SCHED-22] Availability Warning on assignment
    - Build: extend `backend/app/services/assignment_service.py`: after a saved change to a non-null Employee read `availability_repository.mark_for(slot_id, employee_id)` and, for `UNAVAILABLE`, add one `{"code": "EMPLOYEE_MARKED_UNAVAILABLE", "employee_id", "shift_slot_id"}` to `availability_warnings`; no warning for `AVAILABLE`, no mark, unassign or any rejected request. A warning never changes the result code.
    - Design: 5.3, 10.
    - Depends on: T-SCHED-09, T-SCHED-21.
    - Done when: integration tests pass: `test_req_sched_12_1_employee_who_marked_unavailable_is_saved_and_one_warning_is_returned`, `test_req_sched_12_2_a_warning_does_not_reject_block_or_delay_the_assignment_in_draft_open_and_published`, `test_req_sched_12_3_available_mark_and_no_mark_give_no_warning`, `test_req_sched_12_3_unassign_and_rejected_requests_give_no_warning`, `test_req_sched_12_4_a_warning_is_not_in_validation_findings_and_a_finding_is_not_in_warnings`, `test_req_sched_09_11_violation_and_warning_in_one_request_use_separate_fields_and_item_types`, `test_req_sched_09_11_property_7_every_response_keeps_violations_and_warnings_in_their_own_fields`.
    - _Requirements: REQ-SCHED-09.11, REQ-SCHED-12.1, REQ-SCHED-12.2, REQ-SCHED-12.3, REQ-SCHED-12.4_

  - [ ] 7.4 [T-SCHED-23] Handoff Offer hooks in the assignment change
    - Build: extend `backend/app/services/assignment_service.py`: `handoff_service.settle_offers(slot_id=...)` in step 1 (own transaction), `handoff_service.lock_active_offer_for_slot(session, slot_id)` in step 4 after the slot lock, and in step 10 `handoff_service.cancel_for_assignment_change(session, offer_id=..., now=...)` only when the schedule is `PUBLISHED` or `LOCKED`, an offer is locked and the previous Employee is not null and differs from the new one. The offer, the assignment, the override entry and the flag commit together.
    - Design: 2.5 (`handoff_service` rows), 5.2 (steps 1, 4, 10), 5.4.
    - Depends on: T-SCHED-21, `shift-handoffs: handoff_service.settle_offers`, `shift-handoffs: handoff_service.lock_active_offer_for_slot`, `shift-handoffs: handoff_service.cancel_for_assignment_change`.
    - Done when: integration tests with a stub `handoff_service` (Integration, hooks) pass: `test_req_sched_09_16_changing_the_employee_in_published_cancels_the_open_offer_in_the_same_transaction`, `test_req_sched_09_16_removing_the_employee_in_published_cancels_the_claimed_offer`, `test_req_sched_09_16_override_assignment_in_locked_cancels_the_active_offer`, `test_req_sched_09_16_the_same_employee_keeps_the_offer_and_calls_no_cancel`, `test_req_sched_09_16_a_rejected_request_calls_no_cancel_and_leaves_the_offer`, `test_req_sched_09_16_draft_and_open_schedules_call_no_cancel`, `test_req_sched_09_16_lock_active_offer_is_called_after_the_slot_lock`, `test_req_sched_09_16_settle_offers_runs_first_in_its_own_transaction`, `test_req_sched_09_13_offer_lock_held_by_another_transaction_gives_409_and_the_assignment_is_unchanged`.
    - _Requirements: REQ-SCHED-09.13, REQ-SCHED-09.16_

- [ ] 8. Services: availability

  - [ ] 8.1 [T-SCHED-24] `availability_service.employee_view`
    - Build: `backend/app/services/availability_service.py` (part 1): `employee_view(*, actor, schedule_id)` as route S12: settle, `404`, `403` visibility for `DRAFT`, `409` for `PUBLISHED`, `LOCKED`, `COMPLETED`, then the slots whose required Job Role is one of the Employee's held Job Roles (`qualification_service.list_for_user`; deactivated Job Roles still count), ordered by `start_time, id`, each with the Employee's own mark or `null`; no assignment, no other Employee, no hours.
    - Design: 2.3, 7.1.
    - Depends on: T-SCHED-07, T-SCHED-09, T-SCHED-11, T-SCHED-12, T-RULE-23.
    - Done when: integration tests pass: `test_req_sched_07_1_open_schedule_returns_every_slot_whose_job_role_the_employee_holds`, `test_req_sched_07_2_each_item_has_only_the_times_job_role_id_and_own_mark`, `test_req_sched_07_3_slots_for_job_roles_not_held_are_not_returned`, `test_req_sched_07_4_no_assignment_other_employee_or_other_mark_is_returned`, `test_req_sched_07_5_draft_gives_forbidden`, `test_req_sched_07_6_published_locked_and_completed_give_409`, `test_req_sched_07_8_unknown_schedule_gives_not_found`, `test_req_sched_07_9_own_mark_or_null_is_shown_for_each_slot`, `test_req_sched_07_1_a_deactivated_job_role_still_counts_as_held`, `test_req_sched_14_6_property_8_two_employees_see_nothing_of_each_other`.
    - _Requirements: REQ-SCHED-07.1, REQ-SCHED-07.2, REQ-SCHED-07.3, REQ-SCHED-07.4, REQ-SCHED-07.5, REQ-SCHED-07.6, REQ-SCHED-07.8, REQ-SCHED-07.9, REQ-SCHED-14.6_

  - [ ] 8.2 [T-SCHED-25] `availability_service.submit` (lock L04)
    - Build: extend `backend/app/services/availability_service.py`: `submit(*, actor, schedule_id, slot_id, body)` as route S13: settle, `404` for the schedule and for a slot that is not in it, `403` for `DRAFT` and then for a Job Role the Employee does not hold, schedule `GUARD_SHARE`, re-read the status (`409` when not `OPEN_FOR_AVAILABILITY`), `body.parse()` (`422` for a `mark` other than `AVAILABLE` or `UNAVAILABLE`), `upsert` for `employee_id = actor.id` with `submitted_at = now`. The body has no Employee field. No audit entry.
    - Design: 2.3, 7.2.
    - Depends on: T-SCHED-24.
    - Done when: integration tests pass: `test_req_sched_08_1_open_schedule_and_held_job_role_records_available_and_unavailable`, `test_req_sched_08_2_job_role_not_held_gives_403_and_records_nothing`, `test_req_sched_08_3_other_mark_values_give_422_and_record_nothing`, `test_req_sched_08_4_published_locked_and_completed_give_409_and_record_nothing`, `test_req_sched_08_5_draft_gives_403_and_records_nothing`, `test_req_sched_08_6_a_submission_after_publication_is_not_recorded`, `test_req_sched_08_8_the_mark_is_recorded_for_the_actor_and_an_employee_id_field_gives_422`, `test_req_sched_08_9_unknown_schedule_unknown_slot_and_slot_of_another_schedule_give_404`, `test_req_sched_08_10_a_second_mark_replaces_the_first_and_the_last_mark_counts`, `test_req_sched_08_5_draft_403_comes_before_the_job_role_403_and_the_409`.
    - _Requirements: REQ-SCHED-08.1, REQ-SCHED-08.2, REQ-SCHED-08.3, REQ-SCHED-08.4, REQ-SCHED-08.5, REQ-SCHED-08.6, REQ-SCHED-08.8, REQ-SCHED-08.9, REQ-SCHED-08.10_

  - [ ] 8.3 [T-SCHED-26] `availability_service.submissions`
    - Build: extend `backend/app/services/availability_service.py`: `submissions(*, actor, schedule_id, slot_id)` as route S14: settle, `404` for an unknown schedule or a slot not in it, `409` for `DRAFT`, then one item per Employee in `qualification_service.employees_holding(session, required_job_role_id)` with `full_name`, `is_active` and the mark or `null`, ordered by `lower(full_name), id`. Same body for Shift Manager and HR Admin.
    - Design: 2.3, 2.5 (`qualification_service` row), 7.3.
    - Depends on: T-SCHED-09, T-SCHED-11, T-SCHED-12, T-RULE-23.
    - Done when: integration tests pass: `test_req_sched_17_1_one_item_per_employee_holding_the_job_role_with_the_mark_or_null`, `test_req_sched_17_1_available_unavailable_and_no_answer_in_open_published_locked_and_completed`, `test_req_sched_17_1_inactive_holders_are_listed_with_is_active_false`, `test_req_sched_17_1_items_are_ordered_by_lower_full_name_then_id`, `test_req_sched_17_1_employees_without_the_job_role_are_not_listed`, `test_req_sched_17_2_hr_admin_gets_the_same_items`, `test_req_sched_17_4_draft_gives_409`, `test_req_sched_17_5_unknown_schedule_unknown_slot_and_slot_of_another_schedule_give_404`.
    - _Requirements: REQ-SCHED-17.1, REQ-SCHED-17.2, REQ-SCHED-17.4, REQ-SCHED-17.5_

- [ ] 9. Services: open window and publication

  - [ ] 9.1 [T-SCHED-27] `lifecycle_service.open_availability` (lock L03)
    - Build: extend `backend/app/services/lifecycle_service.py`: `open_availability(*, actor, schedule_id, body)` as route S8: settle, `404`, schedule `GUARD_EXCLUSIVE`, `409` unless `DRAFT`, `body.parse()` into `EmptyBody` (`422` for any field), `422` field `shift_slots` for zero slots, `set_status(OPEN_FOR_AVAILABILITY)` through `manual_target`. No audit entry. Returns `ScheduleStaffRead`.
    - Design: 3.2, 4.3 (L03), 11.2 (S8).
    - Depends on: T-SCHED-02, T-SCHED-07, T-SCHED-11, T-SCHED-12.
    - Done when: integration tests pass: `test_req_sched_04_1_draft_with_one_slot_becomes_open_for_availability`, `test_req_sched_04_3_draft_with_zero_slots_gives_422_and_stays_draft`, `test_req_sched_04_5_open_published_locked_and_completed_give_409`, `test_req_sched_06_3_open_window_in_locked_gives_409`, `test_req_sched_06_5_open_window_in_completed_gives_409`, `test_req_sched_04_1_a_body_with_any_field_gives_422`, `test_req_sched_04_8_open_window_changes_the_state_only_along_the_draft_to_open_edge`, `test_req_sched_04_1_no_audit_entry_is_written`.
    - _Requirements: REQ-SCHED-04.1, REQ-SCHED-04.3, REQ-SCHED-04.5, REQ-SCHED-04.8, REQ-SCHED-06.3, REQ-SCHED-06.5_

  - [ ] 9.2 [T-SCHED-28] `lifecycle_service.publish`: validation, cap snapshot and audit entry (lock L06)
    - Build: extend `backend/app/services/lifecycle_service.py`: `publish(*, actor, schedule_id, body)` as route S9 without the override hook: settle, `404`, L06 locks (schedule `GUARD_EXCLUSIVE`, every assigned Employee `GUARD_EXCLUSIVE` in ascending id, then the `scheduling_policy` row `GUARD_SHARE` last), `409` unless `OPEN_FOR_AVAILABILITY`, one `validate_schedule`, `body.parse()` into `PublishRequest` and `422` field `shift_slots` for zero slots, `RuleViolationError` with all Violations when any exist, then `mark_published` (state, `published_at` and cap snapshot in one `UPDATE ... RETURNING`) and `AuditWriter.record(action=SCHEDULE_PUBLISHED, actor=USER, details={"weekly_hour_cap_at_publish": cap})` in the same transaction. Unassigned slots and Availability Warnings do not block.
    - Design: 3.2, 6.1 (steps 1 to 4, 6 to 9), 6.2, 6.3.
    - Depends on: T-SCHED-02, T-SCHED-06, T-SCHED-11, T-SCHED-12, T-RULE-18, `audit-log: AuditWriter`, T-PLAT-15, T-PLAT-48.
    - Done when: integration tests pass: `test_req_sched_04_2_open_schedule_with_slots_and_no_violation_becomes_published`, `test_req_sched_04_4_open_schedule_with_zero_slots_gives_422_and_stays_open`, `test_req_sched_04_6_draft_published_locked_and_completed_give_409`, `test_req_sched_10_1_publish_calls_validate_schedule_once_after_the_locks`, `test_req_sched_10_2_violations_without_override_give_422_keep_the_state_open_and_store_no_snapshot`, `test_req_sched_10_4_unassigned_slots_do_not_block_and_appear_as_staffing_gaps`, `test_req_sched_10_5_assignments_with_an_availability_warning_do_not_block_publication`, `test_req_sched_10_6_state_snapshot_and_audit_entry_commit_together_or_none`, `test_req_sched_10_6_a_refused_publication_writes_no_audit_entry`, `test_req_sched_11_1_the_snapshot_equals_the_policy_cap_at_publication`, `test_req_sched_11_2_a_policy_update_after_publication_keeps_the_snapshot`, `test_req_sched_11_3_snapshot_and_published_at_are_null_before_publication`, `test_req_sched_11_5_validation_after_publication_uses_the_current_policy_and_not_the_snapshot`, `test_req_sched_15_1_entry_has_the_publishing_manager_as_actor_utc_timestamp_and_the_schedule_as_entity`, `test_req_sched_15_4_audit_details_hold_ids_only_and_no_name_or_email`, `test_req_sched_15_6_action_is_schedule_published_with_the_cap_in_details`, `test_req_sched_15_5_failing_audit_insert_rolls_back_state_and_snapshot_and_gives_internal_error`, `test_nfr_aud_02_2_failing_status_update_leaves_no_schedule_published_entry`, `test_nfr_aud_01_1_publication_creates_exactly_one_entry_with_the_five_required_fields`, `test_req_sched_16_1_blocked_publication_lists_every_violation_with_code_rule_violation`, `test_req_sched_16_3_blocked_publication_keeps_state_and_assignments`, `test_req_sched_10_6_lock_order_is_schedule_then_assigned_employees_ascending_then_policy_row`.
    - _Requirements: REQ-SCHED-04.2, REQ-SCHED-04.4, REQ-SCHED-04.6, REQ-SCHED-10.1, REQ-SCHED-10.2, REQ-SCHED-10.4, REQ-SCHED-10.5, REQ-SCHED-10.6, REQ-SCHED-11.1, REQ-SCHED-11.2, REQ-SCHED-11.3, REQ-SCHED-11.5, REQ-SCHED-15.1, REQ-SCHED-15.4, REQ-SCHED-15.5, REQ-SCHED-15.6, REQ-SCHED-16.1, REQ-SCHED-16.3, NFR-AUD-01.1, NFR-AUD-02.2_

  - [ ] 9.3 [T-SCHED-29] `lifecycle_service.publish` with an Emergency Override and late publication
    - Build: extend `backend/app/services/lifecycle_service.py`: step 5 of design 6.1: `override_service.decide(action=PUBLISH, schedule_status, body, violations, target=OverrideTarget(slot_starts=...), now)` with `slot_starts` taken from the slots it has loaded, `override_service.apply` after the write, `PublishResult` with `override_applied` and `overridden_rule_codes`; an `override` with no Violation and empty rule codes publishes as a normal action. No lock-deadline check and no settle after the commit, so a schedule published after its deadline answers `PUBLISHED`.
    - Design: 2.5 (`override_service` rows, `OverrideTarget`), 3.2, 3.4 (last paragraph), 6.1 (steps 5, 8).
    - Depends on: T-SCHED-28, `emergency-override: override_service.decide`, `emergency-override: override_service.apply`.
    - Done when: integration tests with a stub `override_service` pass: `test_req_sched_10_3_publication_with_an_override_calls_decide_with_the_publish_action_and_slot_starts`, `test_req_sched_10_3_accepted_outcome_publishes_with_violations_and_apply_is_called_after_the_write`, `test_req_sched_10_3_override_with_no_violation_publishes_as_a_normal_action_with_override_applied_false`, `test_req_sched_10_3_hook_errors_leave_the_schedule_open_and_write_nothing`, `test_req_sched_16_5_override_mismatch_from_the_hook_gives_409_and_keeps_the_schedule_open`, `test_req_sched_05_2_publication_after_the_lock_deadline_answers_published_and_the_next_read_returns_locked`, `test_req_sched_10_6_override_entry_state_snapshot_and_published_entry_commit_together`, `test_req_sched_04_2_publication_at_the_lock_deadline_minus_1s_and_plus_1s_both_succeed`.
    - _Requirements: REQ-SCHED-04.2, REQ-SCHED-05.2, REQ-SCHED-10.3, REQ-SCHED-10.6, REQ-SCHED-16.5_

- [ ] 10. Functions provided to `shift-handoffs`

  - [ ] 10.1 [T-SCHED-30] `assignment_service.lock_slot_for_handoff`
    - Build: extend `backend/app/services/assignment_service.py`: `lock_slot_for_handoff(session, slot_id) -> SlotRef` locks the slot `CONTESTED` (`FOR UPDATE NOWAIT`, `409` when taken, `404` when unknown) and returns `SlotRef` (`id`, `weekly_schedule_id`, `start_time`, `end_time`, `required_job_role_id`, `assigned_employee_id`) read after the lock. It runs in the caller's transaction, takes no other lock and checks no state. Called by `shift-handoffs` H1 at the slot step of L07 and H8 at the slot step of L09.
    - Design: 2.3, 2.5a.
    - Depends on: T-SCHED-07, T-PLAT-15.
    - Done when: integration tests pass: `test_req_sched_06_4_lock_slot_for_handoff_returns_a_slot_ref_with_the_six_fields_read_after_the_lock`, `test_req_sched_06_4_a_second_caller_holding_the_slot_gets_409_at_once`, `test_req_sched_06_4_it_takes_no_other_lock_than_the_slot_lock`, `test_req_sched_06_4_it_works_in_published_and_locked_schedules`, `test_req_sched_06_4_unknown_slot_gives_not_found`, `test_req_sched_09_13_an_assignment_change_holding_the_slot_makes_the_call_fail_with_409`.
    - _Requirements: REQ-SCHED-06.4, REQ-SCHED-09.13_

  - [ ] 10.2 [T-SCHED-31] `assignment_service.transfer_by_handoff`
    - Build: extend `backend/app/services/assignment_service.py`: `transfer_by_handoff(session, *, slot_id, claimant_id, via_override) -> None` sets `assigned_employee_id = claimant_id` and `assigned_via_override = via_override` on the locked slot through `set_assignment`. It does not call `cancel_for_assignment_change`, checks no state, start time or rule (the caller has), and is allowed in `PUBLISHED` and `LOCKED`. Called by `shift-handoffs` H8 after validation and the override decision.
    - Design: 2.3, 2.5a.
    - Depends on: T-SCHED-08, T-SCHED-30.
    - Done when: integration tests pass: `test_req_sched_06_4_transfer_sets_the_claimant_and_the_via_override_flag`, `test_req_sched_06_4_transfer_in_locked_is_not_rejected_under_the_direct_change_rule`, `test_req_sched_06_4_transfer_in_published_changes_the_assignment`, `test_req_sched_06_4_transfer_never_calls_cancel_for_assignment_change`, `test_req_sched_06_4_via_override_false_clears_and_true_sets_the_flag`, `test_req_sched_06_4_transfer_runs_in_the_callers_transaction_and_rolls_back_with_it`, `test_req_sched_03_4_after_the_transfer_the_slot_has_exactly_one_employee_the_claimant`.
    - _Requirements: REQ-SCHED-03.4, REQ-SCHED-06.4_

- [ ] 11. Seed data

  - [ ] 11.1 [T-SCHED-32] Demonstration schedules in the seed
    - Build: `backend/seeds/demo_schedules.py` and a call from `backend/seeds/run.py` after the base data: through `schedule_service`, `shift_slot_service`, `assignment_service`, `lifecycle_service` with a seeded Shift Manager as actor and the injectable clock, create for the next future weeks one `DRAFT` week with slots, one `OPEN_FOR_AVAILABILITY` week with slots and some availability marks submitted through `availability_service`, and one `PUBLISHED` week with valid assignments and one open Staffing Gap. Synthetic data only; the services' invariants hold; the seed never runs on a non-empty database (`T-PLAT-32`).
    - Design: 2.3 (services), 11.2; platform design 5.7.
    - Depends on: T-SCHED-15, T-SCHED-18, T-SCHED-20, T-SCHED-25, T-SCHED-28, T-PLAT-31, T-PLAT-32.
    - Done when: integration tests pass: `test_nfr_priv_04_2_demo_schedules_are_created_only_by_the_seed_loader_through_the_services`, `test_req_sched_01_1_demo_weeks_are_future_sundays_in_draft_open_and_published`, `test_req_sched_10_2_the_published_demo_week_has_no_violation_by_validate_schedule`, `test_req_sched_13_1_the_published_demo_week_has_one_staffing_gap`, `test_req_sched_08_1_the_open_demo_week_holds_availability_marks_of_seeded_employees`, `test_nfr_priv_04_1_demo_data_uses_only_example_com_addresses`, `test_req_sched_01_2_a_second_seed_run_changes_nothing`.
    - _Requirements: REQ-SCHED-01.1, REQ-SCHED-01.2, REQ-SCHED-08.1, REQ-SCHED-10.2, REQ-SCHED-13.1, NFR-PRIV-04.1, NFR-PRIV-04.2_

- [ ] 12. Lock tests L01 to L07

  - [ ] 12.1 [T-SCHED-33] L01, L02 and L03: creation, Shift Slot changes and open window
    - Build: `backend/tests/integration/test_schedule_locks.py` with the `after_lock` probe and the helpers of `T-PLAT-47` (10 concurrent calls, 20 repetitions, separate sessions). Fix the services if a test shows a missing lock.
    - Design: 4.3, 6.3, Testing Strategy (Integration, locks).
    - Depends on: T-SCHED-15, T-SCHED-19, T-SCHED-27, T-PLAT-15, T-PLAT-47.
    - Done when: integration tests pass: `test_req_sched_01_3_ten_concurrent_creations_for_one_week_give_one_created_and_nine_409`, `test_nfr_conc_01_1_creation_race_leaves_exactly_one_row_for_the_week`, `test_req_sched_02_4_a_slot_add_that_waits_for_the_open_window_re_reads_the_state_and_gives_409`, `test_req_sched_02_2_two_edits_of_one_slot_give_one_success_and_one_409`, `test_req_sched_04_5_ten_concurrent_open_window_requests_give_one_success_and_nine_409`, `test_nfr_conc_01_4_losers_write_no_audit_entry_and_no_other_change`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-SCHED-01.3, REQ-SCHED-02.2, REQ-SCHED-02.4, REQ-SCHED-04.5, NFR-CONC-01.1, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 12.2 [T-SCHED-34] L04 and L05: availability submission and assignment changes
    - Build: `backend/tests/integration/test_assignment_locks.py` with the probe and `T-PLAT-47`: submissions against publication, concurrent marks, concurrent assignments to one slot, assignments of one Employee to two slots, an assignment against an override assignment (stub hook).
    - Design: 5.4, 7.2, Testing Strategy (Integration, locks).
    - Depends on: T-SCHED-21, T-SCHED-25, T-SCHED-28, T-PLAT-47.
    - Done when: integration tests pass: `test_req_sched_08_6_a_submission_that_waits_for_the_publication_gets_409_and_records_nothing`, `test_req_sched_08_10_ten_concurrent_submissions_for_one_slot_leave_one_row_with_one_of_the_submitted_marks`, `test_req_sched_09_13_ten_concurrent_assignments_to_one_slot_give_one_success_and_nine_409`, `test_req_sched_09_13_the_second_assignment_of_one_employee_validates_against_the_first_after_waiting`, `test_req_sched_09_6_an_override_assignment_and_another_change_to_one_slot_give_one_success_and_one_409`, `test_nfr_conc_01_3_final_state_equals_the_state_the_winner_alone_produces`, `test_nfr_conc_01_4_losers_write_no_audit_entry_cancellation_or_flag_change`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-SCHED-08.6, REQ-SCHED-08.10, REQ-SCHED-09.6, REQ-SCHED-09.13, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 12.3 [T-SCHED-35] L06 and L07 and the snapshot race
    - Build: `backend/tests/integration/test_publication_locks.py` with the probe and `T-PLAT-47`: publication against assignment changes (also for an Employee with a neighbour shift in another schedule), ten concurrent publications, offer creation against an assignment change (L07, with the `shift-handoffs` H1 service), and the snapshot race of design 15 (a policy update L13 starts after validation).
    - Design: 6.2, 6.3, Testing Strategy (Integration, locks and snapshot race).
    - Depends on: T-SCHED-23, T-SCHED-29, T-RULE-19, T-PLAT-47, `shift-handoffs: handoff_service.create_offer (H1)`.
    - Done when: integration tests pass: `test_req_sched_10_6_ten_concurrent_publications_give_one_success_and_nine_409`, `test_req_sched_10_2_a_publication_that_waits_for_an_assignment_change_validates_the_final_assignments`, `test_req_sched_10_2_a_publication_sees_the_neighbour_shift_of_an_assigned_employee_in_another_schedule`, `test_req_sched_09_5_an_assignment_that_waits_for_the_publication_is_judged_in_the_published_state`, `test_req_sched_09_16_offer_creation_against_an_assignment_change_gives_one_success_and_one_409`, `test_req_sched_11_1_a_policy_update_started_after_validation_waits_until_the_publication_commits`, `test_req_sched_11_1_the_stored_cap_equals_the_cap_that_validation_used_and_the_update_applies_afterwards`, `test_req_sched_11_2_the_snapshot_is_unchanged_by_the_update_that_applies_after_publication`, `test_req_sched_11_1_a_policy_update_waiting_longer_than_the_lock_timeout_gives_409`, `test_nfr_conc_01_1_exactly_one_winner_in_every_repetition`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-SCHED-09.5, REQ-SCHED-09.16, REQ-SCHED-10.2, REQ-SCHED-10.6, REQ-SCHED-11.1, REQ-SCHED-11.2, NFR-CONC-01.1, NFR-CONC-01.5_

- [ ] 13. API routes S1 to S14

  - [ ] 13.1 [T-SCHED-36] Routes S1, S2 and S3: list, create, detail
    - Build: `backend/app/api/weekly_schedules.py` (part 1): `GET /api/v1/weekly-schedules` (roles Employee, Shift Manager, HR Admin), `POST /api/v1/weekly-schedules` (Shift Manager, `201`) and `GET /api/v1/weekly-schedules/{schedule_id}` (all three roles). S1 and S3 declare no `response_model`, return the audience DTO as `JSONResponse` and list both schemas in `responses=`; path ids are `str`; one service call per route; registration in `backend/app/main.py`.
    - Design: 2.4, 9, 11.2 (S1 to S3).
    - Depends on: T-SCHED-15, T-SCHED-16, T-AUTH-15, T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: integration tests with `client_as` pass: `test_req_sched_14_8_s1_to_s3_without_a_session_give_401`, `test_nfr_sec_01_3_s2_without_csrf_gives_403_csrf_failed`, `test_req_sched_14_1_s1_employee_list_has_no_draft_and_staff_list_has_every_state`, `test_req_sched_05_1_s1_settles_every_due_schedule_before_listing`, `test_req_sched_01_1_s2_creates_201_with_holiday_status`, `test_req_sched_01_5_s2_employee_and_hr_admin_get_403`, `test_req_sched_14_9_s2_hr_admin_gets_403`, `test_req_sched_01_2_s2_existing_week_gives_409`, `test_req_sched_01_4_s2_missing_week_start_date_gives_422`, `test_req_sched_01_7_s2_non_sunday_gives_422`, `test_req_sched_01_8_s2_started_week_gives_422`, `test_req_sched_01_9_s2_holiday_failure_still_gives_201`, `test_req_sched_14_1_s3_employee_draft_gives_403`, `test_req_sched_14_3_s3_hr_admin_reads_draft_as_read_only`, `test_req_sched_06_6_s3_completed_is_read_only`, `test_req_sched_11_4_s3_staff_has_the_cap_snapshot_and_the_employee_has_not`, `test_req_sched_14_10_s3_unknown_and_malformed_ids_give_404`, `test_nfr_priv_05_5_s1_and_s3_responses_carry_cache_control_no_store`.
    - _Requirements: REQ-SCHED-01.1, REQ-SCHED-01.2, REQ-SCHED-01.4, REQ-SCHED-01.5, REQ-SCHED-01.7, REQ-SCHED-01.8, REQ-SCHED-01.9, REQ-SCHED-05.1, REQ-SCHED-06.6, REQ-SCHED-11.4, REQ-SCHED-14.1, REQ-SCHED-14.3, REQ-SCHED-14.8, REQ-SCHED-14.9, REQ-SCHED-14.10, NFR-SEC-01.3, NFR-PRIV-05.5_

  - [ ] 13.2 [T-SCHED-37] Routes S4, S5 and S6: add, edit and delete a Shift Slot
    - Build: `backend/app/api/shift_slots.py` (part 1): `POST /api/v1/weekly-schedules/{schedule_id}/shift-slots` (`201`), `PATCH .../shift-slots/{slot_id}` and `DELETE .../shift-slots/{slot_id}` (`204`), role Shift Manager, one service call each, deferred bodies; registration in `main.py`.
    - Design: 2.4, 4.1, 11.2 (S4 to S6).
    - Depends on: T-SCHED-19, T-SCHED-36.
    - Done when: integration tests pass: `test_req_sched_02_1_s4_adds_a_slot_and_returns_201`, `test_req_sched_02_2_s5_edits_a_slot`, `test_req_sched_02_3_s6_deletes_a_slot_with_204`, `test_req_sched_02_8_s4_s5_s6_give_403_for_employee_and_hr_admin`, `test_req_sched_14_9_s4_s5_s6_give_403_for_hr_admin_and_change_nothing`, `test_req_sched_02_4_s4_s5_s6_outside_draft_give_409`, `test_req_sched_06_3_s4_s5_s6_in_locked_give_409`, `test_req_sched_05_7_s4_on_a_due_published_schedule_applies_locked_first_and_gives_409`, `test_req_sched_02_5_s4_missing_field_gives_422_with_fields`, `test_req_sched_02_6_s4_deactivated_job_role_gives_409`, `test_req_sched_02_7_s4_s5_s6_unknown_ids_give_404`, `test_req_sched_02_9_s6_removes_the_assignment_and_availability_rows`, `test_req_sched_03_1_s4_end_before_start_gives_422`, `test_req_sched_03_2_s4_over_24_hours_gives_422`, `test_req_sched_03_3_s4_exactly_24_hours_gives_201`, `test_req_sched_03_8_s4_start_outside_the_week_gives_422`.
    - _Requirements: REQ-SCHED-02.1, REQ-SCHED-02.2, REQ-SCHED-02.3, REQ-SCHED-02.4, REQ-SCHED-02.5, REQ-SCHED-02.6, REQ-SCHED-02.7, REQ-SCHED-02.8, REQ-SCHED-02.9, REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-03.3, REQ-SCHED-03.8, REQ-SCHED-05.7, REQ-SCHED-06.3, REQ-SCHED-14.9_

  - [ ] 13.3 [T-SCHED-38] Route S7: assignment
    - Build: extend `backend/app/api/shift_slots.py`: `PUT /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}/assignment`, role Shift Manager, one call to `assignment_service.change`, response `AssignmentResult` with `200`.
    - Design: 2.4, 5, 10, 11.2 (S7).
    - Depends on: T-SCHED-22, T-SCHED-23, T-SCHED-37.
    - Done when: integration tests pass: `test_req_sched_09_9_s7_employee_and_hr_admin_get_403`, `test_req_sched_14_9_s7_hr_admin_gets_403_and_nothing_changes`, `test_req_sched_09_2_s7_in_draft_returns_200_with_validation_findings`, `test_req_sched_09_3_s7_without_violation_returns_an_empty_findings_list`, `test_req_sched_09_8_s7_with_null_employee_id_unassigns`, `test_req_sched_12_1_s7_returns_the_availability_warning_for_an_unavailable_employee`, `test_req_sched_12_5_s7_is_refused_for_employee_and_hr_admin_so_neither_gets_a_warning`, `test_req_sched_09_5_s7_published_violation_gives_422_rule_violation_with_the_violations_list`, `test_req_sched_16_1_s7_blocked_body_equals_the_structure_md_example`, `test_req_sched_06_1_s7_locked_without_override_gives_409`, `test_req_sched_05_7_s7_on_a_due_published_schedule_applies_locked_first_and_gives_409_without_override`, `test_req_sched_06_5_s7_completed_with_override_gives_409`, `test_req_sched_09_10_s7_unknown_schedule_slot_and_employee_give_404`, `test_req_sched_09_14_s7_inactive_employee_gives_409`, `test_req_sched_09_15_s7_started_slot_gives_409`, `test_req_sched_16_5_s7_override_mismatch_gives_409_with_the_current_violations`, `test_req_sched_14_7_s7_user_id_role_and_job_role_fields_in_the_body_give_422`.
    - _Requirements: REQ-SCHED-05.7, REQ-SCHED-06.1, REQ-SCHED-06.5, REQ-SCHED-09.2, REQ-SCHED-09.3, REQ-SCHED-09.5, REQ-SCHED-09.8, REQ-SCHED-09.9, REQ-SCHED-09.10, REQ-SCHED-09.14, REQ-SCHED-09.15, REQ-SCHED-12.1, REQ-SCHED-12.5, REQ-SCHED-14.7, REQ-SCHED-14.9, REQ-SCHED-16.1, REQ-SCHED-16.5_

  - [ ] 13.4 [T-SCHED-39] Routes S8 and S9: open availability and publish
    - Build: extend `backend/app/api/weekly_schedules.py`: `POST /api/v1/weekly-schedules/{schedule_id}/open-availability` and `POST /api/v1/weekly-schedules/{schedule_id}/publish`, role Shift Manager; a missing body is read as `{}`; S9 answers `PublishResult`.
    - Design: 3.2, 6.1, 11.2 (S8, S9).
    - Depends on: T-SCHED-27, T-SCHED-29, T-SCHED-36.
    - Done when: integration tests pass: `test_req_sched_04_1_s8_opens_the_window_and_returns_the_schedule`, `test_req_sched_04_3_s8_zero_slots_gives_422_with_field_shift_slots`, `test_req_sched_04_5_s8_outside_draft_gives_409`, `test_req_sched_04_7_s8_and_s9_give_403_for_employee_and_hr_admin`, `test_req_sched_06_3_s8_and_s9_in_locked_give_409`, `test_req_sched_04_2_s9_publishes_and_returns_a_publish_result`, `test_req_sched_04_4_s9_zero_slots_gives_422`, `test_req_sched_04_6_s9_outside_open_gives_409`, `test_req_sched_10_2_s9_with_violations_gives_422_and_a_missing_body_is_read_as_empty`, `test_req_sched_10_3_s9_with_an_override_follows_the_hook_decision`, `test_req_sched_10_4_s9_publishes_with_staffing_gaps`, `test_req_sched_11_1_s9_response_carries_the_cap_snapshot`, `test_req_sched_15_6_s9_writes_one_schedule_published_entry`, `test_req_sched_05_2_s9_after_the_deadline_answers_published_and_the_next_read_locked`, `test_req_sched_16_5_s9_override_mismatch_gives_409`.
    - _Requirements: REQ-SCHED-04.1, REQ-SCHED-04.2, REQ-SCHED-04.3, REQ-SCHED-04.4, REQ-SCHED-04.5, REQ-SCHED-04.6, REQ-SCHED-04.7, REQ-SCHED-05.2, REQ-SCHED-06.3, REQ-SCHED-10.2, REQ-SCHED-10.3, REQ-SCHED-10.4, REQ-SCHED-11.1, REQ-SCHED-15.6, REQ-SCHED-16.5_

  - [ ] 13.5 [T-SCHED-40] Route S10: whole-schedule validation
    - Build: extend `backend/app/api/weekly_schedules.py`: `GET /api/v1/weekly-schedules/{schedule_id}/validation`, roles Shift Manager and HR Admin, one call to `schedule_service.validation`, answers in every state with `ValidationRead`. This is the route that `T-RULE-41` and `T-RULE-42` wait for.
    - Design: 10, 11.2 (S10).
    - Depends on: T-SCHED-17, T-SCHED-36.
    - Done when: integration tests pass: `test_req_sched_09_4_s10_returns_the_findings_of_the_whole_schedule_in_draft_and_open`, `test_req_sched_09_17_s10_hr_admin_gets_the_same_findings_read_only`, `test_req_sched_10_1_s10_answers_in_every_state`, `test_req_sched_16_2_s10_lists_every_violation_in_the_violation_read_format`, `test_nfr_perf_01_3_s10_returns_all_violations_and_not_a_subset`, `test_req_sched_14_10_s10_unknown_and_malformed_ids_give_404`, `test_nfr_sec_01_2_s10_employee_gets_403`, `test_req_sched_09_4_s10_runs_in_a_repeatable_read_read_only_transaction`.
    - _Requirements: REQ-SCHED-09.4, REQ-SCHED-09.17, REQ-SCHED-10.1, REQ-SCHED-14.10, REQ-SCHED-16.2, NFR-PERF-01.3, NFR-SEC-01.2_

  - [ ] 13.6 [T-SCHED-41] Routes S11 and S12: Staffing Gaps and availability view
    - Build: extend `backend/app/api/weekly_schedules.py`: `GET .../{schedule_id}/staffing-gaps` (Shift Manager, HR Admin); new `backend/app/api/availability.py` with `GET /api/v1/weekly-schedules/{schedule_id}/availability` (Employee); registration of the new router in `main.py`.
    - Design: 2.4, 7.1, 8, 11.2 (S11, S12).
    - Depends on: T-SCHED-17, T-SCHED-24, T-SCHED-36.
    - Done when: integration tests pass: `test_req_sched_13_1_s11_returns_the_unassigned_slots_of_a_published_schedule`, `test_req_sched_13_2_s11_returns_an_empty_list_when_everything_is_assigned`, `test_req_sched_13_3_s11_returns_an_empty_list_in_draft_open_and_completed`, `test_req_sched_13_5_s11_employee_gets_403`, `test_req_sched_13_6_s11_unknown_schedule_gives_404`, `test_req_sched_13_7_s11_hr_admin_gets_the_same_content`, `test_req_sched_07_1_s12_returns_the_slots_of_the_held_job_roles`, `test_req_sched_07_5_s12_draft_gives_403`, `test_req_sched_07_6_s12_published_locked_and_completed_give_409`, `test_req_sched_07_7_s12_shift_manager_and_hr_admin_get_403`, `test_req_sched_07_8_s12_unknown_schedule_gives_404`, `test_req_sched_07_9_s12_shows_the_own_mark_or_null`, `test_req_sched_07_3_s12_leaves_out_slots_of_job_roles_not_held`.
    - _Requirements: REQ-SCHED-07.1, REQ-SCHED-07.3, REQ-SCHED-07.5, REQ-SCHED-07.6, REQ-SCHED-07.7, REQ-SCHED-07.8, REQ-SCHED-07.9, REQ-SCHED-13.1, REQ-SCHED-13.2, REQ-SCHED-13.3, REQ-SCHED-13.5, REQ-SCHED-13.6, REQ-SCHED-13.7_

  - [ ] 13.7 [T-SCHED-42] Routes S13 and S14: submit a mark and view submissions
    - Build: extend `backend/app/api/availability.py`: `PUT /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}/availability` (Employee, `200`) and `GET .../shift-slots/{slot_id}/availability-submissions` (Shift Manager, HR Admin).
    - Design: 7.2, 7.3, 11.2 (S13, S14).
    - Depends on: T-SCHED-25, T-SCHED-26, T-SCHED-41.
    - Done when: integration tests pass: `test_req_sched_08_1_s13_records_the_mark_and_returns_it`, `test_req_sched_08_2_s13_job_role_not_held_gives_403`, `test_req_sched_08_3_s13_other_mark_gives_422`, `test_req_sched_08_4_s13_published_locked_completed_give_409`, `test_req_sched_08_5_s13_draft_gives_403`, `test_req_sched_08_6_s13_after_publication_records_nothing`, `test_req_sched_08_7_s13_shift_manager_and_hr_admin_get_403`, `test_req_sched_08_8_s13_employee_id_in_the_body_gives_422`, `test_req_sched_08_9_s13_unknown_ids_and_slot_of_another_schedule_give_404`, `test_req_sched_08_10_s13_second_mark_replaces_the_first`, `test_req_sched_17_6_s13_hr_admin_cannot_record_or_change_a_mark`, `test_req_sched_17_1_s14_returns_one_item_per_holder_with_mark_or_null`, `test_req_sched_17_2_s14_hr_admin_gets_the_same_content`, `test_req_sched_17_3_s14_employee_gets_403`, `test_req_sched_17_4_s14_draft_gives_409`, `test_req_sched_17_5_s14_unknown_ids_and_slot_of_another_schedule_give_404`.
    - _Requirements: REQ-SCHED-08.1, REQ-SCHED-08.2, REQ-SCHED-08.3, REQ-SCHED-08.4, REQ-SCHED-08.5, REQ-SCHED-08.6, REQ-SCHED-08.7, REQ-SCHED-08.8, REQ-SCHED-08.9, REQ-SCHED-08.10, REQ-SCHED-17.1, REQ-SCHED-17.2, REQ-SCHED-17.3, REQ-SCHED-17.4, REQ-SCHED-17.5, REQ-SCHED-17.6_

  - [ ] 13.8 [T-SCHED-43] Register S1 to S14 in the cross-cutting harnesses
    - Build: add the request samples of S1 to S14 to the Route Inventory test (`T-PLAT-44`, with the `audit` classification of platform design 6.5: S7 `conditional`, S9 `audited`, S2, S4 to S6, S8, S13 `not_audited`, reads `-`); the two-Employee fixture and flows of S1, S3 and S11 to S14 to the privacy marker harness (`T-PLAT-46`); the cases `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED` and `SCHEDULE_COMPLETED` (with the `SYSTEM` actor) to the audit action registry (`T-PLAT-48`); scenarios 3 and 4 of NFR-CONC-01.2 (two assignment changes to one slot, an override and another change) to the concurrency scenario registry, run with `WORKER_PROCESSES=4` (`T-PLAT-47`); S2 as a Scheduling Flow of the Failure Mode harness (`T-PLAT-49`). The error-leak harness (`T-PLAT-45`) picks the routes up from the Route Inventory.
    - Design: 11.2, Testing Strategy (Integration, audit atomicity and locks), platform design 6.5.
    - Depends on: T-SCHED-36, T-SCHED-37, T-SCHED-38, T-SCHED-39, T-SCHED-40, T-SCHED-41, T-SCHED-42, T-PLAT-44, T-PLAT-45, T-PLAT-46, T-PLAT-47, T-PLAT-48, T-PLAT-49.
    - Done when: the harness tests run green with the S1 to S14 entries: `test_nfr_sec_01_1_route_table_and_openapi_agree_for_s1_to_s14`, `test_nfr_sec_01_2_every_s_route_gives_403_for_each_forbidden_role`, `test_nfr_aud_01_3_s2_s4_to_s9_and_s13_are_classified_in_the_route_table`, `test_nfr_aud_01_2_the_three_schedule_actions_have_cases_including_the_system_actor`, `test_nfr_sec_03_2_s_routes_leak_no_internal_detail_for_service_and_database_failures`, `test_nfr_priv_05_1_employee_responses_of_s1_s3_s11_to_s14_hold_nothing_of_the_other_employee`, `test_req_sched_14_6_marker_scan_finds_no_other_employee_marker_in_any_employee_response`, `test_nfr_conc_02_1_assignment_scenarios_give_one_winner_with_four_worker_processes`, `test_req_sched_01_9_s2_gives_201_in_every_holiday_failure_mode`.
    - _Requirements: REQ-SCHED-01.9, REQ-SCHED-14.6, NFR-SEC-01.1, NFR-SEC-01.2, NFR-SEC-03.2, NFR-PRIV-05.1, NFR-AUD-01.2, NFR-AUD-01.3, NFR-CONC-02.1, NFR-CONC-01.2_

  - [ ] 13.9 [T-SCHED-44] Check order, identity from the session and Property 4 over S1 to S14
    - Build: `backend/tests/integration/test_schedule_check_order.py`: a table with two simultaneous failures for every route (order `401`, `403` role or CSRF, `404`, `403` visibility, `409`, `422`), a test that no route trusts a user id, System Role or Job Role of the request, and the exhaustive test of Property 4 over the error rows of design 3.5 and 11.2 comparing the rows of `weekly_schedules`, `shift_slots`, `availability_submissions` and `audit_log_entries` before and after each refused request. Fix the routes or services if a test shows a defect.
    - Design: 11.2, 3.5, Correctness Properties (Property 4), Testing Strategy (Integration, every route).
    - Depends on: T-SCHED-43.
    - Done when: integration tests pass: `test_req_sched_14_11_two_simultaneous_failures_return_the_first_failing_check_for_every_route`, `test_req_sched_14_11_s13_draft_visibility_403_comes_before_the_409_and_the_422`, `test_req_sched_14_11_s7_locked_409_comes_before_a_422_body_error`, `test_req_sched_14_8_every_s_route_without_a_session_gives_401`, `test_req_sched_14_9_hr_admin_on_every_write_route_gives_403`, `test_req_sched_14_7_a_user_id_system_role_or_job_role_in_the_request_is_ignored_or_rejected_on_every_route`, `test_req_sched_09_9_employee_on_s7_gives_403_before_404`, `test_req_sched_16_3_property_4_every_refused_request_leaves_schedules_slots_availability_and_audit_rows_equal`, `test_nfr_sec_01_5_the_check_order_of_structure_md_holds_on_every_s_route`.
    - _Requirements: REQ-SCHED-09.9, REQ-SCHED-14.7, REQ-SCHED-14.8, REQ-SCHED-14.9, REQ-SCHED-14.11, REQ-SCHED-16.3, NFR-SEC-01.5_

- [ ] 14. Frontend screens

  - [ ] 14.1 [T-SCHED-45] Typed API functions, types and hooks for schedules
    - Build: `frontend/src/types/schedule.ts` (the DTOs of design 11.1, written by hand), `frontend/src/api/schedules.ts` (one typed function for each of S1 to S14 through `apiRequest`; no page calls `fetch`), hooks in `frontend/src/hooks/`: `useWeeklySchedules()`, `useWeeklySchedule(id)`, `useScheduleValidation(id)`, `useStaffingGaps(id)`, `useAvailabilityView(id)`, `useAvailabilitySubmissions(id, slotId)` and one mutation hook per write route with the invalidation table of design 13 (query keys `['weekly-schedules', ...]` as listed there).
    - Design: 13 (query keys and invalidation table), 11.1; platform design 8.3, 8.4.
    - Depends on: T-PLAT-36, T-SCHED-11.
    - Done when: `vitest` tests pass: `REQ-SCHED-14.1 the list function sends page and page_size and parses both audience shapes`, `REQ-SCHED-14.4 the Employee detail type has no assigned_employee field`, `REQ-SCHED-09.11 the assignment result type keeps validation_findings and availability_warnings apart`, `REQ-SCHED-08.8 the mark function sends only the mark`, `NFR-SEC-01.3 every write function sends the X-CSRF-Token header`, `REQ-SCHED-09.5 an assignment invalidates detail validation staffing-gaps and handoff-offers`, `REQ-SCHED-10.2 a publication invalidates list detail validation staffing-gaps and hours-summaries`, `NFR-REL-03.4 no schedule query has a refetch interval`.
    - _Requirements: REQ-SCHED-08.8, REQ-SCHED-09.5, REQ-SCHED-09.11, REQ-SCHED-10.2, REQ-SCHED-14.1, REQ-SCHED-14.4, NFR-SEC-01.3, NFR-REL-03.4_

  - [ ] 14.2 [T-SCHED-46] SCR-20 `/staff/schedules`
    - Build: `frontend/src/pages/schedules/SchedulesPage.tsx` (replaces the SCR-20 placeholder of `routes.tsx`): table with caption "Weekly Schedules" (week start, status, slot count, published, cap snapshot) with paging controls; the Shift Manager sees a form with a labelled date `Field` "Week start (Sunday)" and the button "Create schedule"; the HR Admin sees no form; a `422` shows the `fields` message under the field, a `409` the server message, success opens SCR-21 of the new week.
    - Design: 13.1.
    - Depends on: T-SCHED-45, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-SCHED-14.3 the HR Admin sees the table and no create form`, `REQ-SCHED-01.1 the Shift Manager creates a week with the labelled field and lands on SCR-21`, `REQ-SCHED-01.7 a 422 shows the field message under Week start (Sunday)`, `REQ-SCHED-01.2 a 409 shows the server message and the form stays usable`, `REQ-SCHED-14.1 the table has the caption Weekly Schedules and the paging controls work`, `NFR-ACC-02.1 the week start field has a visible label`, `NFR-ACC-01.1 the form and the paging controls are reachable and operable with the keyboard`.
    - _Requirements: REQ-SCHED-01.1, REQ-SCHED-01.2, REQ-SCHED-01.7, REQ-SCHED-14.1, REQ-SCHED-14.3, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 14.3 [T-SCHED-47] SCR-21 `/staff/schedules/:scheduleId`: schedule view and Shift Slot editing
    - Build: `frontend/src/pages/schedules/ScheduleDetailPage.tsx` (replaces the SCR-21 placeholder), `frontend/src/components/SlotList.tsx` (slots grouped by `start_date` with `HolidayFlag` (`T-HOL-36`), required Job Role and assigned Employee name), `frontend/src/components/SlotForm.tsx` (add and edit with `Field`, Job Role from `useJobRoles()`, delete button), the state banners of design 13.2, the cap snapshot (`PUBLISHED`, `LOCKED`, `COMPLETED` only), the holiday `STALE` and `NO_DATA` notices from `holiday_status` with the manual refresh button of `public-holidays`; slot controls only for the Shift Manager in `DRAFT`; `is_read_only` hides every control.
    - Design: 13.2 (view, slot editing, banners, cap snapshot, holiday notices).
    - Depends on: T-SCHED-46, T-RULE-35, T-PLAT-39, `public-holidays: manual holiday refresh (P1) component`, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-SCHED-03.6 a Saturday night slot is listed under Saturday`, `REQ-SCHED-02.1 the Shift Manager adds a slot in DRAFT and sees it listed`, `REQ-SCHED-02.2 editing a slot saves the new values`, `REQ-SCHED-02.3 deleting a slot removes it from the list after the refetch`, `REQ-SCHED-02.4 the slot controls are hidden in OPEN PUBLISHED LOCKED and COMPLETED`, `REQ-SCHED-02.8 the HR Admin sees no slot control`, `REQ-SCHED-02.5 a 422 shows the field messages under the labelled fields and focuses the first invalid field`, `REQ-SCHED-02.6 a 409 for a deactivated Job Role shows the server message`, `REQ-SCHED-06.6 COMPLETED shows the banner Completed (read-only) and no control`, `REQ-SCHED-11.4 the cap snapshot shows in PUBLISHED LOCKED and COMPLETED and not before`, `REQ-SCHED-01.9 a STALE holiday status shows a non-blocking notice and the page stays usable`, `NFR-ACC-02.1 every slot form control has a visible label`.
    - _Requirements: REQ-SCHED-01.9, REQ-SCHED-02.1, REQ-SCHED-02.2, REQ-SCHED-02.3, REQ-SCHED-02.4, REQ-SCHED-02.5, REQ-SCHED-02.6, REQ-SCHED-02.8, REQ-SCHED-03.6, REQ-SCHED-06.6, REQ-SCHED-11.4, NFR-ACC-02.1_

  - [ ] 14.4 [T-SCHED-48] SCR-21: Employee picker, findings panel and Availability Warnings
    - Build: `ViolationList` of `T-SCHED-56` (passing `onApplyOverride` that opens `OverrideDialog`), `frontend/src/components/EmployeePicker.tsx`, `frontend/src/components/FindingsPanel.tsx` (S10 result in `ViolationList`), the Availability Warning message in a separate `role="status"` region ("<name> marked this shift as unavailable."), a link to SCR-22 per slot, the S7 mutation; in `LOCKED` the picker shows "Emergency Override required" and opens `OverrideDialog` first; `RULE_VIOLATION` and `OVERRIDE_MISMATCH` from S7 open `ViolationList`, and the dialog repeats S7 with the `override` object; the picker is hidden in `COMPLETED`.
    - Design: 13.2 (picker, findings panel, errors), 10; platform design 8.5.
    - Depends on: T-SCHED-47, T-RULE-36, T-SCHED-56, `emergency-override: OverrideDialog`.
    - Done when: `vitest` tests pass: `REQ-SCHED-09.2 findings of a DRAFT assignment show in the violation list with the Employee name`, `REQ-SCHED-09.11 an availability warning shows in its own status region and never in the violation list`, `REQ-SCHED-12.1 the warning text reads the name followed by marked this shift as unavailable`, `REQ-SCHED-09.5 a RULE_VIOLATION from S7 lists every violation and offers Apply Emergency Override to the Shift Manager only`, `REQ-SCHED-06.1 in LOCKED the picker shows Emergency Override required and opens the dialog first`, `REQ-SCHED-06.5 the picker is hidden in COMPLETED`, `REQ-SCHED-09.8 choosing no Employee unassigns`, `REQ-SCHED-09.14 a 409 for an inactive Employee shows the server message`, `REQ-SCHED-09.15 a 409 for a started shift shows the server message`, `REQ-SCHED-16.5 an OVERRIDE_MISMATCH shows the new violation list`, `REQ-SCHED-09.17 the HR Admin sees the findings and no picker`, `NFR-ACC-01.4 every picker and button has a non-empty accessible name`.
    - _Requirements: REQ-SCHED-06.1, REQ-SCHED-06.5, REQ-SCHED-09.2, REQ-SCHED-09.5, REQ-SCHED-09.8, REQ-SCHED-09.11, REQ-SCHED-09.14, REQ-SCHED-09.15, REQ-SCHED-09.17, REQ-SCHED-12.1, REQ-SCHED-16.5, NFR-ACC-01.4_

  - [ ] 14.5 [T-SCHED-49] SCR-21: lifecycle buttons, publication and Staffing Gaps panel
    - Build: extend `ScheduleDetailPage.tsx`: the button "Open availability window" (disabled with zero slots) in `DRAFT`, "Publish schedule" in `OPEN_FOR_AVAILABILITY`, none in other states and none for the HR Admin; `RULE_VIOLATION` from S9 opens `ViolationList` with "Apply Emergency Override" and `OverrideDialog` repeats S9 with `override`; `frontend/src/components/StaffingGapsPanel.tsx` (S11, shown in `PUBLISHED` and `LOCKED`, read-only for the HR Admin); a `409` shows the server message and refetches `detail`; a refetch on focus shows the `LOCKED` or `COMPLETED` banner when the server settles.
    - Design: 13.2 (lifecycle button, Staffing Gaps panel, errors, banner).
    - Depends on: T-SCHED-48, `emergency-override: OverrideDialog`.
    - Done when: `vitest` tests pass: `REQ-SCHED-04.1 the open button is disabled with zero slots and enabled with one`, `REQ-SCHED-04.3 a 422 for zero slots shows the field message`, `REQ-SCHED-04.2 a successful publication shows the Published banner and the cap snapshot`, `REQ-SCHED-10.2 a blocked publication opens the violation list and keeps the open banner`, `REQ-SCHED-10.3 Apply Emergency Override repeats S9 with the override object`, `REQ-SCHED-10.4 a published schedule with gaps lists them in the Staffing Gaps panel`, `REQ-SCHED-13.1 the Staffing Gaps panel shows in PUBLISHED and LOCKED only`, `REQ-SCHED-13.7 the HR Admin sees the gaps read-only`, `REQ-SCHED-04.7 the HR Admin sees no lifecycle button`, `REQ-SCHED-06.3 no lifecycle button shows in LOCKED and COMPLETED`, `REQ-SCHED-05.1 a refetch that returns LOCKED shows the Locked banner`.
    - _Requirements: REQ-SCHED-04.1, REQ-SCHED-04.2, REQ-SCHED-04.3, REQ-SCHED-04.7, REQ-SCHED-05.1, REQ-SCHED-06.3, REQ-SCHED-10.2, REQ-SCHED-10.3, REQ-SCHED-10.4, REQ-SCHED-13.1, REQ-SCHED-13.7_

  - [ ] 14.6 [T-SCHED-50] SCR-22 `/staff/schedules/:scheduleId/slots/:slotId/availability`
    - Build: `frontend/src/pages/schedules/SlotAvailabilityPage.tsx` (replaces the SCR-22 placeholder): table with caption "Availability for <slot>" and the columns Employee and answer (`Available`, `Unavailable`, "No answer"), "Deactivated" for inactive accounts, read-only for both staff roles, and "Availability is not open yet" for a `409` of a `DRAFT` week.
    - Design: 13.3, 7.3.
    - Depends on: T-SCHED-45, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-SCHED-17.1 the table lists each holder with Available Unavailable or No answer`, `REQ-SCHED-17.2 the HR Admin sees the same table`, `REQ-SCHED-17.4 a 409 for a draft week shows Availability is not open yet`, `REQ-SCHED-17.6 the page has no control that records or changes a mark`, `REQ-SCHED-17.1 inactive Employees are marked Deactivated`, `NFR-ACC-01.1 the table and the back link are reachable with the keyboard`.
    - _Requirements: REQ-SCHED-17.1, REQ-SCHED-17.2, REQ-SCHED-17.4, REQ-SCHED-17.6, NFR-ACC-01.1_

  - [ ] 14.7 [T-SCHED-51] SCR-11 `/employee/availability/:scheduleId`
    - Build: `frontend/src/pages/availability/AvailabilityPage.tsx` (replaces the SCR-11 placeholder): one `fieldset` per slot with a legend (day, time, Job Role, and `HolidayFlag` (`T-HOL-36`) for a holiday shift) and two native radio buttons `Available` and `Unavailable`; a change sends S13 at once and shows "Saved" in a `role="status"` region of that row; a `409` replaces the list with "The availability window is closed." and refetches; only the Employee's own marks are shown.
    - Design: 13.4, 7.1, 7.2.
    - Depends on: T-SCHED-45, T-PLAT-38, T-PLAT-39, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-SCHED-07.1 the page lists the slots returned by S12 grouped by their start day`, `REQ-SCHED-07.9 the own current mark is preselected`, `REQ-SCHED-08.1 choosing a radio sends S13 and shows Saved`, `REQ-SCHED-08.10 changing the choice sends the new mark and the last one shows`, `REQ-SCHED-08.4 a 409 shows The availability window is closed and refetches`, `REQ-SCHED-07.4 the page shows no coworker data`, `NFR-ACC-01.1 every radio is reachable and operable with Tab and arrow keys`, `NFR-ACC-02.1 every fieldset has a legend and every radio a visible label`.
    - _Requirements: REQ-SCHED-07.1, REQ-SCHED-07.4, REQ-SCHED-07.9, REQ-SCHED-08.1, REQ-SCHED-08.4, REQ-SCHED-08.10, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 14.8 [T-SCHED-52] SCR-10 `/employee/schedule`: schedule part
    - Build: `frontend/src/pages/schedule/EmployeeSchedulePage.tsx` (fills the schedule part of the SCR-10 placeholder; the `MyJobRolesPanel` of `T-RULE-37` stays mounted and the offer button of `shift-handoffs` is added by that spec): a week list without `DRAFT`; for an `OPEN_FOR_AVAILABILITY` week the link "Submit availability" to SCR-11; for `PUBLISHED`, `LOCKED` and `COMPLETED` weeks the own shifts grouped by `start_date` with `HolidayFlag` (`T-HOL-36`), or "You have no shifts in this week."
    - Design: 13.5.
    - Depends on: T-SCHED-45, T-RULE-37, T-PLAT-38, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-SCHED-14.1 a DRAFT week is not listed`, `REQ-SCHED-07.1 an open week shows the Submit availability link to SCR-11`, `REQ-SCHED-14.4 a published week lists only the own shifts grouped by start day with the holiday flag`, `REQ-SCHED-14.5 a week without own shifts shows You have no shifts in this week`, `REQ-SCHED-03.6 a Saturday night shift is listed under Saturday`, `REQ-SCHED-06.6 a completed week is listed read-only`, `REQ-SCHED-14.6 no coworker name or hours are rendered`, `REQ-SCHED-14.4 the Job Roles panel of T-RULE-37 is still rendered`.
    - _Requirements: REQ-SCHED-03.6, REQ-SCHED-06.6, REQ-SCHED-07.1, REQ-SCHED-14.1, REQ-SCHED-14.4, REQ-SCHED-14.5, REQ-SCHED-14.6_

  - [ ] 14.9 [T-SCHED-56] Shared component `ViolationList`
    - Build: `frontend/src/components/ViolationList.tsx` (platform design 8.5): one row per Violation with rule code, Employee name resolved from `useEmployees()` of `T-RULE-36`, affected shifts, and hours for `R3_MIN_REST` and `R4_WEEKLY_CAP` only; an optional `onApplyOverride` callback prop. The button "Apply Emergency Override" is rendered only when the prop is given and the actor is a Shift Manager. The component imports no dialog, so `OverrideDialog` (`T-OVER-31`) can use it and SCR-21 (`T-SCHED-48`), SCR-23 (`T-HANDOFF-40`) pass the callback.
    - Design: 13.2 (violation list); platform design 8.5.
    - Depends on: T-RULE-36, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-SCHED-16.1 the violation list shows hours for R3 and R4 and none for R1 and R2`, `REQ-SCHED-09.5 the Apply Emergency Override button shows only for the Shift Manager and only with onApplyOverride, and calls it`, `NFR-ACC-02.1 the list has an accessible name and each row names the rule and the Employee`.
    - _Requirements: REQ-SCHED-09.5, REQ-SCHED-16.1, NFR-ACC-02.1_

  - [ ] 14.10 [T-SCHED-57] SCR-21: week calendar view
    - Build: `frontend/src/components/WeekCalendar.tsx` and the view switch in `ScheduleDetailPage.tsx`: two buttons "Table" and "Week calendar" with `aria-pressed`, the choice in `?view=calendar`; a `<table>` with caption "Week of <date>" and seven column headers Sunday to Saturday with `HolidayFlag` on Public Holidays; per day the slots starting that day as cards ordered by start time (time range, Job Role, Employee or "Unassigned", "ends <weekday> <time>" for a slot that ends on the next day); each card reuses the Employee picker, findings and override flow of `T-SCHED-48`; `is_read_only` hides every control. Uses the S3 data already loaded; no new API call.
    - Design: 13.2 (week calendar view).
    - Depends on: T-SCHED-47, T-SCHED-48, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-SCHED-03.6 a Saturday night slot is shown in the Saturday column with ends Sunday 05:00`, `REQ-SCHED-09.8 choosing no Employee on a calendar card unassigns`, `REQ-SCHED-06.1 in LOCKED the calendar card picker shows Emergency Override required and opens the dialog first`, `REQ-SCHED-06.5 the calendar shows no picker in COMPLETED`, `the view switch keeps the view in the URL and Table is the default`, `the HR Admin sees the calendar without controls`, `NFR-ACC-01.1 the view switch and every card control are reachable and operable with the keyboard`, `NFR-ACC-02.1 every picker on a card has a visible label naming the day, time and Job Role`.
    - _Requirements: REQ-SCHED-03.6, REQ-SCHED-06.1, REQ-SCHED-06.5, REQ-SCHED-09.8, NFR-ACC-01.1, NFR-ACC-02.1_

- [ ] 15. End-to-end journeys

  - [ ] 15.1 [T-SCHED-53] Playwright: Shift Manager journey
    - Build: `frontend/e2e/weekly-schedule/manager-schedule.spec.ts` on the Compose stack with the e2e override (`T-PLAT-50`), Chromium, the seeded accounts and the real login (`T-AUTH-17`, `T-AUTH-27`). Dates are in the future relative to the real clock.
    - Design: Testing Strategy (Playwright journeys), 13.1, 13.2, 13.3.
    - Depends on: T-SCHED-46, T-SCHED-47, T-SCHED-48, T-SCHED-49, T-SCHED-50, T-AUTH-17, T-AUTH-27, T-PLAT-31, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-SCHED-01.1 Shift Manager creates a week and adds slots`, `REQ-SCHED-04.1 Shift Manager opens the availability window`, `REQ-SCHED-09.2 assigning an Employee shows a finding and REQ-SCHED-12.1 a separate warning`, `REQ-SCHED-10.2 a blocked publication shows the violation list`, `REQ-SCHED-04.2 publication succeeds after the fix and shows the cap snapshot`, `REQ-SCHED-13.1 an unassigned slot is listed as a Staffing Gap`, `REQ-SCHED-14.3 an HR Admin opens the same week read-only`, `REQ-SCHED-17.1 the Shift Manager opens SCR-22 and sees the marks`.
    - _Requirements: REQ-SCHED-01.1, REQ-SCHED-04.1, REQ-SCHED-04.2, REQ-SCHED-09.2, REQ-SCHED-10.2, REQ-SCHED-12.1, REQ-SCHED-13.1, REQ-SCHED-14.3, REQ-SCHED-17.1_

  - [ ] 15.2 [T-SCHED-54] Playwright: Employee availability and own schedule journey
    - Build: `frontend/e2e/weekly-schedule/employee-availability.spec.ts` with two seeded Employees holding different Job Roles (design, Playwright journeys); each title starts with the REQ ID (NFR-ACC-01.2).
    - Design: Testing Strategy (Playwright journeys), 13.4, 13.5.
    - Depends on: T-SCHED-50, T-SCHED-51, T-SCHED-52, T-AUTH-17, T-AUTH-27, T-PLAT-31, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-SCHED-08.1 an Employee submits availability with the keyboard only (NFR-ACC-01.2)`, `REQ-SCHED-07.3 the Employee sees only the slots of the held Job Roles`, `REQ-SCHED-08.10 the Employee changes a mark and the last mark shows after reload`, `REQ-SCHED-08.6 after publication the window is closed and the page says so`, `REQ-SCHED-14.1 a DRAFT week is not listed on SCR-10`, `REQ-SCHED-14.4 after publication the Employee sees only the own shifts on SCR-10`, `REQ-SCHED-14.6 the page text of the two Employees holds nothing of each other`.
    - _Requirements: REQ-SCHED-07.3, REQ-SCHED-08.1, REQ-SCHED-08.6, REQ-SCHED-08.10, REQ-SCHED-14.1, REQ-SCHED-14.4, REQ-SCHED-14.6, NFR-ACC-01.2_

- [ ] 16. Performance

  - [ ] 16.1 [T-SCHED-55] NFR-PERF-01 timing test for publication
    - Build: register the S9 request path in the performance harness (`T-PLAT-52`) and add `backend/tests/perf/test_publish_perf.py` (marker `perf`): the Reference Dataset variant with Violations, the schedule put in `OPEN_FOR_AVAILABILITY` in the test setup (a blocked publication leaves it unchanged, so all 30 requests see the same state), 30 requests, the first 5 discarded, 25 measured at 2.0 seconds or less for the `422 RULE_VIOLATION` response, machine data printed for the Verification Record. The S10 timing is `T-RULE-42`.
    - Design: 6.3, Testing Strategy (Performance).
    - Depends on: T-SCHED-39, T-PLAT-33, T-PLAT-52.
    - Done when: under `pytest -m perf`: `test_nfr_perf_01_2_violations_variant_each_of_25_publish_requests_returns_422_in_2_0_seconds_or_less`, `test_nfr_perf_01_3_the_422_response_lists_every_violation_the_brute_force_check_finds`, `test_req_sched_10_2_the_dataset_schedule_stays_open_for_availability_after_30_blocked_publications`, `test_req_sched_16_2_the_422_response_has_all_four_rule_codes_in_the_violations_list`.
    - _Requirements: REQ-SCHED-10.2, REQ-SCHED-16.2, NFR-PERF-01.2, NFR-PERF-01.3_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1", "2.4", "14.9"] },
  { "id": 1, "tasks": ["2.2", "3.1", "3.2", "3.4", "4.1"] },
  { "id": 2, "tasks": ["2.3", "3.3", "4.2", "6.1", "10.1"] },
  { "id": 3, "tasks": ["5.1", "10.2", "14.1"] },
  { "id": 4, "tasks": ["5.2", "6.3", "6.4", "7.1", "8.1", "8.3", "9.1", "9.2", "14.2", "14.6", "14.7", "14.8"] },
  { "id": 5, "tasks": ["5.3", "6.2", "6.5", "7.2", "8.2", "9.3", "14.3", "15.2"] },
  { "id": 6, "tasks": ["7.3", "7.4", "11.1", "12.1", "12.2", "13.1", "14.4"] },
  { "id": 7, "tasks": ["12.3", "13.2", "13.4", "13.5", "13.6", "14.5", "14.10"] },
  { "id": 8, "tasks": ["13.3", "13.7", "15.1", "16.1"] },
  { "id": 9, "tasks": ["13.8"] },
  { "id": 10, "tasks": ["13.9"] }
]
}
```

## Requirements Coverage

Every acceptance criterion of `requirements.md` v1.2 appears in at least one `_Requirements:` tag. REQ-SCHED-15.3 is marked superseded in the requirements (by REQ-SCHED-10.6 and REQ-SCHED-15.5) and carries no test of its own.

| Requirement | Task IDs |
| --- | --- |
| REQ-SCHED-01.1 | T-SCHED-15, T-SCHED-32, T-SCHED-36, T-SCHED-46, T-SCHED-53 |
| REQ-SCHED-01.2 | T-SCHED-06, T-SCHED-15, T-SCHED-32, T-SCHED-36, T-SCHED-46 |
| REQ-SCHED-01.3 | T-SCHED-01, T-SCHED-06, T-SCHED-15, T-SCHED-33 |
| REQ-SCHED-01.4 | T-SCHED-10, T-SCHED-15, T-SCHED-36 |
| REQ-SCHED-01.5 | T-SCHED-36 |
| REQ-SCHED-01.6 | T-SCHED-01, T-SCHED-15 |
| REQ-SCHED-01.7 | T-SCHED-15, T-SCHED-36, T-SCHED-46 |
| REQ-SCHED-01.8 | T-SCHED-15, T-SCHED-36 |
| REQ-SCHED-01.9 | T-SCHED-15, T-SCHED-36, T-SCHED-43, T-SCHED-47 |
| REQ-SCHED-02.1 | T-SCHED-08, T-SCHED-18, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.2 | T-SCHED-08, T-SCHED-10, T-SCHED-19, T-SCHED-33, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.3 | T-SCHED-08, T-SCHED-19, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.4 | T-SCHED-02, T-SCHED-18, T-SCHED-19, T-SCHED-33, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.5 | T-SCHED-05, T-SCHED-10, T-SCHED-18, T-SCHED-19, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.6 | T-SCHED-18, T-SCHED-19, T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.7 | T-SCHED-18, T-SCHED-19, T-SCHED-37 |
| REQ-SCHED-02.8 | T-SCHED-37, T-SCHED-47 |
| REQ-SCHED-02.9 | T-SCHED-01, T-SCHED-08, T-SCHED-19, T-SCHED-37 |
| REQ-SCHED-03.1 | T-SCHED-01, T-SCHED-05, T-SCHED-18, T-SCHED-19, T-SCHED-37 |
| REQ-SCHED-03.2 | T-SCHED-01, T-SCHED-05, T-SCHED-18, T-SCHED-19, T-SCHED-37 |
| REQ-SCHED-03.3 | T-SCHED-01, T-SCHED-05, T-SCHED-18, T-SCHED-37 |
| REQ-SCHED-03.4 | T-SCHED-01, T-SCHED-08, T-SCHED-20, T-SCHED-31 |
| REQ-SCHED-03.5 | T-SCHED-05, T-SCHED-07, T-SCHED-18 |
| REQ-SCHED-03.6 | T-SCHED-05, T-SCHED-10, T-SCHED-47, T-SCHED-52, T-SCHED-57 |
| REQ-SCHED-03.7 | T-SCHED-01, T-SCHED-10 |
| REQ-SCHED-03.8 | T-SCHED-05, T-SCHED-18, T-SCHED-37 |
| REQ-SCHED-04.1 | T-SCHED-11, T-SCHED-27, T-SCHED-39, T-SCHED-49, T-SCHED-53 |
| REQ-SCHED-04.2 | T-SCHED-28, T-SCHED-29, T-SCHED-39, T-SCHED-49, T-SCHED-53 |
| REQ-SCHED-04.3 | T-SCHED-07, T-SCHED-27, T-SCHED-39, T-SCHED-49 |
| REQ-SCHED-04.4 | T-SCHED-28, T-SCHED-39 |
| REQ-SCHED-04.5 | T-SCHED-02, T-SCHED-27, T-SCHED-33, T-SCHED-39 |
| REQ-SCHED-04.6 | T-SCHED-02, T-SCHED-28, T-SCHED-39 |
| REQ-SCHED-04.7 | T-SCHED-39, T-SCHED-49 |
| REQ-SCHED-04.8 | T-SCHED-02, T-SCHED-04, T-SCHED-27 |
| REQ-SCHED-05.1 | T-SCHED-03, T-SCHED-12, T-SCHED-13, T-SCHED-16, T-SCHED-36, T-SCHED-49 |
| REQ-SCHED-05.2 | T-SCHED-29, T-SCHED-39 |
| REQ-SCHED-05.3 | T-SCHED-04, T-SCHED-12, T-SCHED-13 |
| REQ-SCHED-05.4 | T-SCHED-04, T-SCHED-12 |
| REQ-SCHED-05.5 | T-SCHED-04, T-SCHED-07 |
| REQ-SCHED-05.6 | T-SCHED-03, T-SCHED-06, T-SCHED-12, T-SCHED-13, T-SCHED-14 |
| REQ-SCHED-05.7 | T-SCHED-12, T-SCHED-37, T-SCHED-38 |
| REQ-SCHED-05.8 | T-SCHED-12, T-SCHED-13, T-SCHED-14 |
| REQ-SCHED-05.9 | T-SCHED-03, T-SCHED-12 |
| REQ-SCHED-06.1 | T-SCHED-21, T-SCHED-38, T-SCHED-48, T-SCHED-57 |
| REQ-SCHED-06.2 | T-SCHED-21 |
| REQ-SCHED-06.3 | T-SCHED-02, T-SCHED-18, T-SCHED-19, T-SCHED-27, T-SCHED-37, T-SCHED-39, T-SCHED-49 |
| REQ-SCHED-06.4 | T-SCHED-30, T-SCHED-31 |
| REQ-SCHED-06.5 | T-SCHED-02, T-SCHED-19, T-SCHED-20, T-SCHED-21, T-SCHED-27, T-SCHED-38, T-SCHED-48, T-SCHED-57 |
| REQ-SCHED-06.6 | T-SCHED-10, T-SCHED-16, T-SCHED-36, T-SCHED-47, T-SCHED-52 |
| REQ-SCHED-07.1 | T-SCHED-24, T-SCHED-41, T-SCHED-51, T-SCHED-52 |
| REQ-SCHED-07.2 | T-SCHED-11, T-SCHED-24 |
| REQ-SCHED-07.3 | T-SCHED-24, T-SCHED-41, T-SCHED-54 |
| REQ-SCHED-07.4 | T-SCHED-11, T-SCHED-24, T-SCHED-51 |
| REQ-SCHED-07.5 | T-SCHED-24, T-SCHED-41 |
| REQ-SCHED-07.6 | T-SCHED-24, T-SCHED-41 |
| REQ-SCHED-07.7 | T-SCHED-41 |
| REQ-SCHED-07.8 | T-SCHED-24, T-SCHED-41 |
| REQ-SCHED-07.9 | T-SCHED-09, T-SCHED-24, T-SCHED-41, T-SCHED-51 |
| REQ-SCHED-08.1 | T-SCHED-09, T-SCHED-25, T-SCHED-32, T-SCHED-42, T-SCHED-51, T-SCHED-54 |
| REQ-SCHED-08.10 | T-SCHED-01, T-SCHED-09, T-SCHED-25, T-SCHED-34, T-SCHED-42, T-SCHED-51, T-SCHED-54 |
| REQ-SCHED-08.2 | T-SCHED-25, T-SCHED-42 |
| REQ-SCHED-08.3 | T-SCHED-11, T-SCHED-25, T-SCHED-42 |
| REQ-SCHED-08.4 | T-SCHED-02, T-SCHED-25, T-SCHED-42, T-SCHED-51 |
| REQ-SCHED-08.5 | T-SCHED-25, T-SCHED-42 |
| REQ-SCHED-08.6 | T-SCHED-25, T-SCHED-34, T-SCHED-42, T-SCHED-54 |
| REQ-SCHED-08.7 | T-SCHED-42 |
| REQ-SCHED-08.8 | T-SCHED-11, T-SCHED-25, T-SCHED-42, T-SCHED-45 |
| REQ-SCHED-08.9 | T-SCHED-25, T-SCHED-42 |
| REQ-SCHED-09.1 | T-SCHED-02, T-SCHED-20 |
| REQ-SCHED-09.10 | T-SCHED-20, T-SCHED-38 |
| REQ-SCHED-09.11 | T-SCHED-11, T-SCHED-22, T-SCHED-45, T-SCHED-48 |
| REQ-SCHED-09.12 | T-SCHED-08, T-SCHED-20 |
| REQ-SCHED-09.13 | T-SCHED-20, T-SCHED-23, T-SCHED-30, T-SCHED-34 |
| REQ-SCHED-09.14 | T-SCHED-20, T-SCHED-38, T-SCHED-48 |
| REQ-SCHED-09.15 | T-SCHED-20, T-SCHED-38, T-SCHED-48 |
| REQ-SCHED-09.16 | T-SCHED-23, T-SCHED-35 |
| REQ-SCHED-09.17 | T-SCHED-17, T-SCHED-40, T-SCHED-48 |
| REQ-SCHED-09.2 | T-SCHED-11, T-SCHED-20, T-SCHED-38, T-SCHED-48, T-SCHED-53 |
| REQ-SCHED-09.3 | T-SCHED-11, T-SCHED-20, T-SCHED-38 |
| REQ-SCHED-09.4 | T-SCHED-07, T-SCHED-17, T-SCHED-40 |
| REQ-SCHED-09.5 | T-SCHED-21, T-SCHED-35, T-SCHED-38, T-SCHED-45, T-SCHED-48, T-SCHED-56 |
| REQ-SCHED-09.6 | T-SCHED-08, T-SCHED-21, T-SCHED-34 |
| REQ-SCHED-09.7 | T-SCHED-21 |
| REQ-SCHED-09.8 | T-SCHED-08, T-SCHED-20, T-SCHED-38, T-SCHED-48, T-SCHED-57 |
| REQ-SCHED-09.9 | T-SCHED-38, T-SCHED-44 |
| REQ-SCHED-10.1 | T-SCHED-17, T-SCHED-28, T-SCHED-40 |
| REQ-SCHED-10.2 | T-SCHED-28, T-SCHED-32, T-SCHED-35, T-SCHED-39, T-SCHED-45, T-SCHED-49, T-SCHED-53, T-SCHED-55 |
| REQ-SCHED-10.3 | T-SCHED-11, T-SCHED-29, T-SCHED-39, T-SCHED-49 |
| REQ-SCHED-10.4 | T-SCHED-28, T-SCHED-39, T-SCHED-49 |
| REQ-SCHED-10.5 | T-SCHED-28 |
| REQ-SCHED-10.6 | T-SCHED-28, T-SCHED-29, T-SCHED-35 |
| REQ-SCHED-11.1 | T-SCHED-06, T-SCHED-28, T-SCHED-35, T-SCHED-39 |
| REQ-SCHED-11.2 | T-SCHED-28, T-SCHED-35 |
| REQ-SCHED-11.3 | T-SCHED-01, T-SCHED-06, T-SCHED-28 |
| REQ-SCHED-11.4 | T-SCHED-10, T-SCHED-16, T-SCHED-36, T-SCHED-47 |
| REQ-SCHED-11.5 | T-SCHED-28 |
| REQ-SCHED-12.1 | T-SCHED-09, T-SCHED-22, T-SCHED-38, T-SCHED-48, T-SCHED-53 |
| REQ-SCHED-12.2 | T-SCHED-22 |
| REQ-SCHED-12.3 | T-SCHED-09, T-SCHED-22 |
| REQ-SCHED-12.4 | T-SCHED-11, T-SCHED-22 |
| REQ-SCHED-12.5 | T-SCHED-38 |
| REQ-SCHED-13.1 | T-SCHED-07, T-SCHED-17, T-SCHED-32, T-SCHED-41, T-SCHED-49, T-SCHED-53 |
| REQ-SCHED-13.2 | T-SCHED-17, T-SCHED-41 |
| REQ-SCHED-13.3 | T-SCHED-17, T-SCHED-41 |
| REQ-SCHED-13.4 | T-SCHED-17 |
| REQ-SCHED-13.5 | T-SCHED-41 |
| REQ-SCHED-13.6 | T-SCHED-17, T-SCHED-41 |
| REQ-SCHED-13.7 | T-SCHED-17, T-SCHED-41, T-SCHED-49 |
| REQ-SCHED-14.1 | T-SCHED-06, T-SCHED-16, T-SCHED-36, T-SCHED-45, T-SCHED-46, T-SCHED-52, T-SCHED-54 |
| REQ-SCHED-14.10 | T-SCHED-16, T-SCHED-36, T-SCHED-40 |
| REQ-SCHED-14.11 | T-SCHED-44 |
| REQ-SCHED-14.2 | T-SCHED-16 |
| REQ-SCHED-14.3 | T-SCHED-16, T-SCHED-36, T-SCHED-46, T-SCHED-53 |
| REQ-SCHED-14.4 | T-SCHED-07, T-SCHED-10, T-SCHED-16, T-SCHED-45, T-SCHED-52, T-SCHED-54 |
| REQ-SCHED-14.5 | T-SCHED-16, T-SCHED-52 |
| REQ-SCHED-14.6 | T-SCHED-10, T-SCHED-16, T-SCHED-24, T-SCHED-43, T-SCHED-52, T-SCHED-54 |
| REQ-SCHED-14.7 | T-SCHED-16, T-SCHED-38, T-SCHED-44 |
| REQ-SCHED-14.8 | T-SCHED-36, T-SCHED-44 |
| REQ-SCHED-14.9 | T-SCHED-36, T-SCHED-37, T-SCHED-38, T-SCHED-44 |
| REQ-SCHED-15.1 | T-SCHED-28 |
| REQ-SCHED-15.2 | T-SCHED-12, T-SCHED-14 |
| REQ-SCHED-15.3 | superseded by REQ-SCHED-10.6 and REQ-SCHED-15.5 (T-SCHED-28, T-SCHED-29, T-SCHED-35; T-SCHED-12, T-SCHED-28) |
| REQ-SCHED-15.4 | T-SCHED-28 |
| REQ-SCHED-15.5 | T-SCHED-12, T-SCHED-28 |
| REQ-SCHED-15.6 | T-SCHED-28, T-SCHED-39 |
| REQ-SCHED-15.7 | T-SCHED-12 |
| REQ-SCHED-16.1 | T-SCHED-21, T-SCHED-28, T-SCHED-38, T-SCHED-56 |
| REQ-SCHED-16.2 | T-SCHED-17, T-SCHED-21, T-SCHED-40, T-SCHED-55 |
| REQ-SCHED-16.3 | T-SCHED-21, T-SCHED-28, T-SCHED-44 |
| REQ-SCHED-16.4 | T-SCHED-21 |
| REQ-SCHED-16.5 | T-SCHED-21, T-SCHED-29, T-SCHED-38, T-SCHED-39, T-SCHED-48 |
| REQ-SCHED-17.1 | T-SCHED-09, T-SCHED-11, T-SCHED-26, T-SCHED-42, T-SCHED-50, T-SCHED-53 |
| REQ-SCHED-17.2 | T-SCHED-26, T-SCHED-42, T-SCHED-50 |
| REQ-SCHED-17.3 | T-SCHED-42 |
| REQ-SCHED-17.4 | T-SCHED-26, T-SCHED-42, T-SCHED-50 |
| REQ-SCHED-17.5 | T-SCHED-26, T-SCHED-42 |
| REQ-SCHED-17.6 | T-SCHED-42, T-SCHED-50 |
| NFR-ACC-01.1 | T-SCHED-46, T-SCHED-50, T-SCHED-51, T-SCHED-57 |
| NFR-ACC-01.2 | T-SCHED-54 |
| NFR-ACC-01.4 | T-SCHED-48 |
| NFR-ACC-02.1 | T-SCHED-46, T-SCHED-47, T-SCHED-51, T-SCHED-56, T-SCHED-57 |
| NFR-AUD-01.1 | T-SCHED-28 |
| NFR-AUD-01.2 | T-SCHED-43 |
| NFR-AUD-01.3 | T-SCHED-43 |
| NFR-AUD-02.2 | T-SCHED-12, T-SCHED-28 |
| NFR-CONC-01.1 | T-SCHED-33, T-SCHED-35 |
| NFR-CONC-01.3 | T-SCHED-34 |
| NFR-CONC-01.4 | T-SCHED-33, T-SCHED-34 |
| NFR-CONC-01.5 | T-SCHED-14, T-SCHED-33, T-SCHED-34, T-SCHED-35 |
| NFR-CONC-02.1 | T-SCHED-43 |
| NFR-PERF-01.2 | T-SCHED-55 |
| NFR-PERF-01.3 | T-SCHED-40, T-SCHED-55 |
| NFR-PRIV-04.1 | T-SCHED-32 |
| NFR-PRIV-04.2 | T-SCHED-32 |
| NFR-PRIV-05.1 | T-SCHED-16, T-SCHED-43 |
| NFR-PRIV-05.2 | T-SCHED-10 |
| NFR-PRIV-05.5 | T-SCHED-10, T-SCHED-36 |
| NFR-REL-03.2 | T-SCHED-02 |
| NFR-REL-03.3 | T-SCHED-03, T-SCHED-04 |
| NFR-REL-03.4 | T-SCHED-45 |
| NFR-SEC-01.1 | T-SCHED-43 |
| NFR-SEC-01.2 | T-SCHED-40, T-SCHED-43 |
| NFR-SEC-01.3 | T-SCHED-36, T-SCHED-45 |
| NFR-SEC-01.5 | T-SCHED-44 |
| NFR-SEC-03.2 | T-SCHED-43 |
