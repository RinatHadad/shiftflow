Version: 1.0

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-14 | Initial implementation plan for the `audit-log` specification: 39 sub-tasks, `T-AUDIT-01` to `T-AUDIT-39`. | Tasks phase of `audit-log` (requirements v1.2, design v1.2, platform design v1.10, platform tasks v1.3, rule-engine tasks v1.1, auth-and-roles tasks v1.1, weekly-schedule tasks v1.2, shift-handoffs tasks v1.1, emergency-override tasks v1.0). |

# Implementation Plan: Audit Log

## Overview

This plan builds the `AUDIT` domain: the ORM class of `audit_log_entries` with its update and delete listeners, the pure action catalogue and visibility rules (`domain/audit.py`), the details models and their registry (`schemas/audit_details.py`), `audit_repository`, `AuditWriter`, the Audit View service and route U1, the four `405` routes U2 to U5, the append-only protection, the screen SCR-25 and the end-to-end journey. It builds on `T-PLAT-01` to `T-PLAT-54` (`.kiro/specs/platform/tasks.md`), `T-RULE-01` to `T-RULE-42`, `T-AUTH-01` to `T-AUTH-33`, `T-SCHED-01` to `T-SCHED-55`, `T-HANDOFF-01` to `T-HANDOFF-45` and `T-OVER-01` to `T-OVER-37`, and does not repeat them.

Reading guide:

- The task ID in square brackets (`T-AUDIT-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_audit_08_2_...`, `test_nfr_aud_03_4_...`), as in platform design 13.5. `vitest` and Playwright titles start with the ID. The docstring first line of each Python test lists the IDs.
- "Design" names sections of `.kiro/specs/audit-log/design.md`. Where a task cites a platform section it says "platform design". "Properties" P1 to P10 are the Correctness Properties of that design. The test levels (Audit matrix, Refusals, Fault injection, Details models, Registry and writer, Visibility, Filters, Paging and order, Check order, Display Names, Settle-first, Append-only, Components, Journey) are the rows of its Testing Strategy.
- `FakeClock` and `instants_around(boundary)` are those of `T-PLAT-40`; `client_as(user)`, the factories and the integration database are those of `T-PLAT-42`. The properties are parametrized `pytest` grids; no property-testing library is added (design, Correctness Properties).

Names that other specs use for items of this spec, and the task that builds each:

| Name used by other tasks files | Used by | Built in |
| --- | --- | --- |
| `audit-log: AuditWriter` | `T-RULE-19`, `T-SCHED-12`, `T-SCHED-28`, `T-HANDOFF-08`, `T-HANDOFF-13`, `T-HANDOFF-15`, `T-HANDOFF-16`, `T-HANDOFF-18`, `T-OVER-14` | `T-AUDIT-15` (the checks of design 3.4 are `T-AUDIT-14`; `T-AUDIT-15` completes `record`) |
| `audit-log: HandoffApprovedDetails, HandoffRejectedDetails, HandoffCancelledDetails and HandoffExpiredDetails` | `T-HANDOFF-08`, `T-HANDOFF-13`, `T-HANDOFF-15`, `T-HANDOFF-16`, `T-HANDOFF-18` | `T-AUDIT-09` |
| `audit-log: details registry for EMERGENCY_OVERRIDE` | `T-OVER-14` | `T-AUDIT-10` (registers `EmergencyOverrideDetails` of `T-OVER-10`) |

Functions of other specs that this plan calls: `lifecycle_service.settle_due_schedules` = `T-SCHED-13`; `handoff_service.settle_all_due_offers` = `T-HANDOFF-10`; `UserDirectory.display_names` = `T-AUTH-08`; `Actor` = `T-AUTH-06`; the migration, the grants and the fault-injection and immutability harness = `T-PLAT-28`, `T-PLAT-30`, `T-PLAT-48`.

The signature of `AuditWriter.record` is kept exactly as in design 2.2, because the writers already test against stubs with that signature. `T-AUDIT-18` and `T-AUDIT-19` replace those stubs with the real writer.

Decisions that apply to the whole plan:

1. **The writers own their changes** (design 1.1). When an entry is written and what `details` holds is built by the writer tasks (`T-RULE-19`, `T-SCHED-12`, `T-SCHED-28`, `T-HANDOFF-08`, `T-HANDOFF-13`, `T-HANDOFF-15`, `T-HANDOFF-16`, `T-HANDOFF-18`, `T-OVER-14`). This plan does not edit them. The joint behaviour (entry in the same transaction, failure rolls back the change) is tested here through those tasks and their routes, by ID (`T-AUDIT-18` to `T-AUDIT-22`).
2. **No table, column, route, role, environment variable, dependency or error code is added.** The table, its `CHECK` constraints, the three indexes, `uq_audit_once_per_entity` and the grants come from `T-PLAT-28` and `T-PLAT-30`. The routes U1 to U5 are those of platform design 6.4. The error classes (`InternalError`, `MethodNotAllowedError`, `ValidationFailedError`, `ForbiddenError`, `AuthenticationError`) come from `T-PLAT-12`. `AuditImmutableError` and `AuditContractError` are exception classes inside this spec's modules; they are not HTTP error codes, and `AuditContractError` becomes `500 INTERNAL_ERROR` through platform 3.6.
3. **ORM class ownership.** The ORM class of a feature table is written by its owner (platform tasks, decision 2), so the class `AuditLogEntry` is `T-AUDIT-01`.
4. **Test data is synthetic.** All users come from the factories (`T-PLAT-42`): invented names and `@example.com` addresses only. Marker names such as "Marker Alpha" and `marker-alpha@example.com` are invented too. No test reaches the network (offline guard `T-PLAT-41`).
5. **Check order.** Every route test checks `401`, `403` (System Role or CSRF), `404`, `403` (visibility), `409`, `422` in the order of `structure.md`. U1 has no check at stages 3 to 5 (design 5.5).
6. **The Audit View never writes an entry** (REQ-AUDIT-02.11). Only the settle steps that it starts write SYSTEM entries, and those belong to the writers.

## Tasks

- [ ] 1. ORM model and its update and delete listeners

  - [ ] 1.1 [T-AUDIT-01] ORM class `AuditLogEntry`
    - Build: `backend/app/models/audit_log_entry.py` (`AuditLogEntry`): the columns of platform design 5.3 (`id`, `seq` as `Identity(always=True)`, `timestamp_utc`, `actor_type`, `actor_user_id`, `action`, `entity_type`, `entity_id`, `details` as `JSONB`) with the constraint and index names of platform design 4.3 and 5.3 (`ix_audit_log_entries_timestamp_utc_seq`, `ix_audit_log_entries_action_timestamp_utc`, `ix_audit_log_entries_entity_type_timestamp_utc`, `uq_audit_once_per_entity`). The model has no column that the migration does not have, and no logic.
    - Design: 2.3, Data Models (intro).
    - Depends on: T-PLAT-10, T-PLAT-28.
    - Done when: integration test `test_req_audit_01_9_orm_class_columns_equal_the_migrated_table_in_both_directions` (compares `AuditLogEntry.__table__` with `information_schema.columns`) passes; `test_req_audit_01_9_entry_id_is_a_uuid_primary_key_and_seq_is_generated_by_the_database` passes; `test_nfr_aud_03_3_model_declares_no_columns_outside_the_platform_allowlist` passes against the JSON `allowlist` block of platform design 5.5.
    - _Requirements: REQ-AUDIT-01.9, NFR-AUD-03.3_

  - [ ] 1.2 [T-AUDIT-02] `before_update` and `before_delete` listeners
    - Build: in `backend/app/models/audit_log_entry.py` define `AuditImmutableError` and register SQLAlchemy `before_update` and `before_delete` listeners on `AuditLogEntry` that raise it, so an ORM mistake stops before the SQL is sent.
    - Design: 2.3 (last paragraph), 6.2 (Code row).
    - Depends on: T-AUDIT-01.
    - Done when: unit and integration tests pass: `test_req_audit_05_7_changing_an_attribute_of_a_loaded_entry_and_flushing_raises_audit_immutable_error`, `test_req_audit_05_7_session_delete_of_a_loaded_entry_raises_audit_immutable_error`, `test_req_audit_05_7_new_entries_can_still_be_added_and_flushed`, `test_nfr_aud_03_3_the_database_row_is_unchanged_after_a_blocked_update_or_delete`.
    - _Requirements: REQ-AUDIT-05.7, NFR-AUD-03.3_

- [ ] 2. Domain: actions, entity types, write-time check, visibility and filters

  - [ ] 2.1 [T-AUDIT-03] Actors and `ACTION_CATALOGUE`
    - Build: `backend/app/domain/audit.py` (part 1): `ActorType`, `SystemActor` and the single value `SYSTEM`, `ActionSpec`, `AuditContractError`, and `ACTION_CATALOGUE` with exactly the nine rows of design 3.1 (`actor_types`, `user_roles`, `entity_types`, `visible_to`, `once_per_entity`). Standard library and `domain/enums.py` only; no clock call.
    - Design: 2.1, 3.1.
    - Depends on: T-PLAT-10.
    - Done when: unit tests in `backend/tests/unit/domain/test_audit_catalogue.py` pass: `test_req_audit_01_5_catalogue_keys_equal_the_nine_audit_actions`, `test_req_audit_02_12_a_tenth_action_name_is_not_in_the_catalogue`, `test_req_audit_01_7_every_row_lists_only_the_four_entity_types`, `test_req_audit_01_8_scheduling_policy_updated_has_only_the_scheduling_policy_entity`, `test_req_audit_01_5_once_per_entity_is_true_for_published_locked_completed_and_expired_only`, `test_req_audit_01_5_system_is_the_only_instance_of_system_actor`, `test_nfr_rel_03_2_audit_domain_module_imports_no_core_module`.
    - _Requirements: REQ-AUDIT-01.5, REQ-AUDIT-01.7, REQ-AUDIT-01.8, REQ-AUDIT-02.12_

  - [ ] 2.2 [T-AUDIT-04] `check_contract`: actor and entity checks of the writer
    - Build: extend `backend/app/domain/audit.py`: `check_contract(spec, *, actor_type, user_role, entity_type) -> str | None` (`None` when allowed, otherwise the reason), the pure part of steps 2 of design 3.4.
    - Design: 2.1, 3.4 (item 2).
    - Depends on: T-AUDIT-03.
    - Done when: unit tests (Registry and writer) pass, parametrized over the nine rows: `test_req_audit_01_3_user_actor_with_an_allowed_role_is_accepted_for_each_action`, `test_req_audit_01_3_system_actor_is_refused_for_publication_approval_rejection_override_and_policy_update`, `test_req_audit_01_3_employee_actor_is_refused_except_for_handoff_cancelled`, `test_req_audit_01_4_wrong_entity_type_is_refused_for_each_action`, `test_req_audit_02_10_an_action_name_that_is_not_one_of_the_nine_has_no_spec`, `test_req_audit_02_12_emergency_override_is_accepted_for_the_three_entity_types_and_no_other`.
    - _Requirements: REQ-AUDIT-01.3, REQ-AUDIT-01.4, REQ-AUDIT-02.10, REQ-AUDIT-02.12_

  - [ ] 2.3 [T-AUDIT-05] `visible_actions` and `effective_actions`
    - Build: extend `backend/app/domain/audit.py`: `visible_actions(role)` (HR Admin all nine, Shift Manager all but `SCHEDULING_POLICY_UPDATED`, Employee empty) and `effective_actions(role, action_filter)` (visible set intersected with the filter).
    - Design: 2.1, 5.2.
    - Depends on: T-AUDIT-03.
    - Done when: unit tests (Visibility) pass: `test_req_audit_08_1_hr_admin_sees_all_nine_actions`, `test_req_audit_08_2_shift_manager_never_sees_policy_entries`, `test_req_audit_08_3_shift_manager_with_the_policy_filter_gets_an_empty_set`, `test_req_audit_08_5_hr_admin_with_the_policy_filter_gets_exactly_that_action`, `test_req_audit_07_3_employee_gets_an_empty_set_for_every_filter`, `test_req_audit_08_2_effective_actions_for_every_role_and_every_filter_value_equals_the_reference_table`.
    - _Requirements: REQ-AUDIT-07.3, REQ-AUDIT-08.1, REQ-AUDIT-08.2, REQ-AUDIT-08.3, REQ-AUDIT-08.5_

  - [ ] 2.4 [T-AUDIT-06] `day_range_to_utc`
    - Build: extend `backend/app/domain/audit.py`: `day_range_to_utc(start, end, tz) -> (start_utc | None, end_utc | None)` returning `[local 00:00 of start, local 00:00 of the day after end)` as UTC, where "the day after" is `end + 1 day` at local midnight and not `+24 hours`; either end may be `None`.
    - Design: 2.1 (last paragraph), 5.3.
    - Depends on: none.
    - Done when: unit tests (Filters) pass with `Asia/Jerusalem`: `test_req_audit_10_13_both_dates_are_inclusive`, `test_req_audit_10_14_start_equal_to_end_gives_one_calendar_day`, `test_req_audit_10_12_dates_are_read_in_the_business_timezone_not_utc`, `test_req_audit_10_13_a_daylight_saving_day_keeps_its_own_length` (the spring and the autumn change days), `test_req_audit_10_1_one_sided_ranges_leave_the_other_end_open`, `test_req_audit_10_13_instants_at_local_00_00_23_59_59_and_next_00_00_fall_in_the_expected_day`.
    - _Requirements: REQ-AUDIT-10.12, REQ-AUDIT-10.13, REQ-AUDIT-10.14_

  - [ ] 2.5 [T-AUDIT-07] Catalogue parity with the migrated database
    - Build: `backend/tests/integration/test_audit_registry_parity.py`: reads the `CHECK` value lists of `action`, `entity_type` and `actor_type` and the predicate of `uq_audit_once_per_entity` from `pg_indexes` of the migrated test database and compares them with `ACTION_CATALOGUE`, `AuditEntityType`, `ActorType` and the `once_per_entity` flags.
    - Design: 3.1 (last paragraph), Testing Strategy (Registry and writer row).
    - Depends on: T-AUDIT-03, T-PLAT-28, T-PLAT-29.
    - Done when: `test_req_audit_01_5_catalogue_keys_equal_the_action_check_list_of_the_migrated_database`, `test_req_audit_01_7_entity_types_equal_the_entity_check_list`, `test_req_audit_02_12_once_per_entity_flags_equal_the_where_list_of_uq_audit_once_per_entity`, `test_req_audit_01_8_actor_types_equal_the_actor_check_list` and `test_nfr_aud_01_2_a_changed_action_list_in_the_catalogue_fails_the_parity_test` pass.
    - _Requirements: REQ-AUDIT-01.5, REQ-AUDIT-01.7, REQ-AUDIT-01.8, REQ-AUDIT-02.12, NFR-AUD-01.2_

- [ ] 3. Details models and the registry

  - [ ] 3.1 [T-AUDIT-08] Details models for schedules and the policy
    - Build: `backend/app/schemas/audit_details.py` (part 1): `SchedulePublishedDetails` (`weekly_hour_cap_at_publish`, 1 to 80), `ScheduleLockedDetails`, `ScheduleCompletedDetails` (`previous_state` and `new_state` as fixed literals), `PolicyValues` (`min_rest_hours` 0 to 24, `weekly_hour_cap` 1 to 80, `lock_offset_hours` 0 to 168, whole numbers) and `PolicyUpdatedDetails` (`old`, `new`). All on the strict base model of `schemas/common.py`, `extra="forbid"`, no name or email field. The shapes are those of the writer designs (design 3.3).
    - Design: 2.4, 3.3.
    - Depends on: T-PLAT-13.
    - Done when: unit tests (Details models) pass: `test_req_audit_01_6_each_model_accepts_the_valid_sample_of_its_writer`, `test_req_audit_01_6_missing_extra_and_wrong_typed_fields_are_refused`, `test_req_audit_01_6_weekly_hour_cap_limits_0_1_80_81`, `test_req_audit_01_6_min_rest_hours_limits_minus_1_0_24_25`, `test_req_audit_01_6_lock_offset_hours_limits_168_169`, `test_req_audit_01_6_previous_and_new_state_literals_are_fixed`, `test_req_audit_06_1_no_field_named_name_email_or_full_name_exists`.
    - _Requirements: REQ-AUDIT-01.6, REQ-AUDIT-06.1_

  - [ ] 3.2 [T-AUDIT-09] Details models for handoffs: `HandoffApprovedDetails`, `HandoffRejectedDetails`, `HandoffCancelledDetails`, `HandoffExpiredDetails`
    - Build: extend `backend/app/schemas/audit_details.py`: the four models of design 3.3 (`shift_slot_id`, `offering_employee_id`, `claimant_id`; `claimant_id` may be `None` for cancelled and expired; `rejection_reason: str | None` for rejected; `previous_status` and `cancellation_source` for cancelled; `previous_status` and a timezone-aware UTC `shift_start_time` for expired). This is the item that `T-HANDOFF-08`, `T-HANDOFF-13`, `T-HANDOFF-15`, `T-HANDOFF-16` and `T-HANDOFF-18` name.
    - Design: 2.4, 3.3.
    - Depends on: T-AUDIT-08.
    - Done when: unit tests (Details models) pass: `test_req_audit_01_6_each_handoff_model_accepts_the_valid_sample_of_shift_handoffs_design_10`, `test_req_audit_01_6_claimant_id_none_is_accepted_for_cancelled_and_expired_and_refused_for_approved_and_rejected`, `test_req_audit_01_6_previous_status_accepts_open_and_claimed_only`, `test_req_audit_01_6_naive_shift_start_time_is_refused`, `test_req_audit_01_6_cancellation_source_accepts_employee_and_system_only`, `test_req_audit_06_1_handoff_models_have_no_name_or_email_field`.
    - _Requirements: REQ-AUDIT-01.6, REQ-AUDIT-06.1_

  - [ ] 3.3 [T-AUDIT-10] `DetailsSpec` and `DETAILS_REGISTRY`, with the `EMERGENCY_OVERRIDE` registration
    - Build: extend `backend/app/schemas/audit_details.py`: `DetailsSpec` (`model`, `user_id_fields`, `object_id_fields`, `check`) and `DETAILS_REGISTRY` with one entry per `AuditAction`: the four handoff models, the three schedule models, `PolicyUpdatedDetails` and `EmergencyOverrideDetails` imported from `schemas/override.py` (`T-OVER-10`; registered here, not redefined). The `check` of `HandoffCancelledDetails` ties `cancellation_source == "SYSTEM"` to `ActorType.SYSTEM`; the `check` of `EmergencyOverrideDetails` ties `covered_action` to the entity type and ID (`PUBLISH` to `WEEKLY_SCHEDULE` and `weekly_schedule_id`, `ASSIGN` to `SHIFT_SLOT` and `shift_slot_id`, `APPROVE_HANDOFF` to `HANDOFF_OFFER` and `handoff_offer_id`). This is "audit-log: details registry for EMERGENCY_OVERRIDE".
    - Design: 3.2, 3.3 (last paragraph).
    - Depends on: T-AUDIT-03, T-AUDIT-08, T-AUDIT-09, T-OVER-10.
    - Done when: unit tests (Registry and writer) pass: `test_req_audit_01_6_registry_has_exactly_one_entry_for_each_audit_action`, `test_req_audit_06_1_user_id_fields_are_those_of_design_3_3_for_each_action`, `test_req_audit_01_6_cancelled_check_refuses_source_system_with_a_user_actor_and_source_employee_with_the_system_actor`, `test_req_audit_01_6_override_check_refuses_covered_action_publish_with_a_slot_entity`, `test_req_audit_01_6_override_check_accepts_the_three_matching_pairs`, `test_req_audit_01_6_emergency_override_details_is_the_class_of_schemas_override`.
    - _Requirements: REQ-AUDIT-01.6, REQ-AUDIT-06.1_

  - [ ] 3.4 [T-AUDIT-11] Registry-wide tests: UUID fields, free text and names
    - Build: `backend/tests/unit/schemas/test_audit_details_registry.py`: walks every model of `DETAILS_REGISTRY` by reflection of its fields.
    - Design: 3.3 (last paragraph), Testing Strategy (Details models row).
    - Depends on: T-AUDIT-10.
    - Done when: `test_req_audit_06_1_every_uuid_field_is_in_user_id_fields_or_object_id_fields`, `test_req_audit_06_1_a_uuid_field_in_neither_tuple_fails_the_test` (a sample model kept under `backend/tests/unit/schemas/samples/`), `test_req_audit_06_1_the_only_free_text_fields_are_rejection_reason_and_justification`, `test_req_audit_06_1_a_str_field_outside_those_two_fails_the_test` (sample model), `test_req_audit_06_3_no_model_has_a_display_name_field`, `test_req_audit_06_1_every_model_forbids_extra_fields` pass.
    - _Requirements: REQ-AUDIT-06.1, REQ-AUDIT-06.3_

- [ ] 4. Repository

  - [ ] 4.1 [T-AUDIT-12] `audit_repository.add`
    - Build: `backend/app/repositories/audit_repository.py` (part 1): `add(session, *, entry_id, timestamp_utc, actor_type, actor_user_id, action, entity_type, entity_id, details) -> int` (returns `seq`, never sets it). No commit, no catch. The module has no function that updates or deletes.
    - Design: 2.3, 4.1.
    - Depends on: T-AUDIT-01.
    - Done when: integration tests pass: `test_req_audit_01_1_add_stores_the_five_fields_and_returns_the_seq`, `test_req_audit_01_9_two_adds_give_two_different_entry_ids_and_increasing_seq`, `test_req_audit_01_2_timestamp_utc_is_stored_and_read_back_as_the_same_instant`, `test_req_audit_05_1_the_module_exposes_only_add_count_and_page`, `test_req_audit_05_2_no_function_name_or_sql_text_in_the_module_updates_or_deletes`, `test_nfr_aud_03_3_a_duplicate_schedule_locked_for_one_schedule_raises_integrity_error_named_uq_audit_once_per_entity`, `test_nfr_aud_03_3_two_handoff_approved_entries_for_one_offer_are_allowed`.
    - _Requirements: REQ-AUDIT-01.1, REQ-AUDIT-01.2, REQ-AUDIT-01.9, REQ-AUDIT-05.1, REQ-AUDIT-05.2, NFR-AUD-03.3_

  - [ ] 4.2 [T-AUDIT-13] `audit_repository.count` and `page`
    - Build: extend `backend/app/repositories/audit_repository.py`: `count(session, *, actions, entity_type, start_utc, end_utc)` and `page(..., limit, offset)` with `action IN (...)` always applied, the date range as `>= start_utc AND < end_utc`, and `ORDER BY timestamp_utc DESC, seq DESC`. An empty `actions` set returns `0` and `[]` without a query.
    - Design: 2.3, 5.2, 5.3.
    - Depends on: T-AUDIT-12.
    - Done when: integration tests (Paging and order) pass: `test_req_audit_11_7_page_is_ordered_by_timestamp_utc_newest_first`, `test_req_audit_11_14_equal_timestamps_are_ordered_by_seq_newest_first_on_every_page`, `test_req_audit_08_4_a_page_is_filled_only_from_rows_with_an_allowed_action`, `test_req_audit_11_10_count_equals_the_number_of_rows_for_the_same_filters`, `test_req_audit_08_4_empty_actions_set_returns_zero_and_no_rows_without_a_query`, `test_req_audit_11_14_the_query_plan_uses_ix_audit_log_entries_timestamp_utc_seq` (`EXPLAIN` on 2000 generated rows).
    - _Requirements: REQ-AUDIT-08.4, REQ-AUDIT-11.7, REQ-AUDIT-11.10, REQ-AUDIT-11.14_

- [ ] 5. `AuditWriter`

  - [ ] 5.1 [T-AUDIT-14] `AuditWriter.record`: the write-time checks
    - Build: `backend/app/services/audit_service.py` (part 1): class `AuditWriter` with `record(self, session, *, actor, action, entity_type, entity_id, details, timestamp) -> UUID` exactly as design 2.2 and the five checks of design 3.4 in order, each raising `AuditContractError` before any SQL: unknown action, `check_contract`, naive or non-UTC `timestamp`, `details` model validation (a mapping goes through `model_validate`, a model must be an instance of the registered class), `DetailsSpec.check`. The class is stateless and has no clock and no user lookup.
    - Design: 2.2, 3.4, 4.3.
    - Depends on: T-AUDIT-03, T-AUDIT-04, T-AUDIT-10.
    - Done when: unit tests (Registry and writer) with a recording fake `session` pass: `test_req_audit_02_12_unknown_action_login_is_refused_before_sql`, `test_req_audit_01_5_a_plain_string_that_is_not_an_enum_member_is_refused`, `test_req_audit_01_2_naive_timestamp_is_refused_before_sql`, `test_req_audit_01_2_timestamp_with_a_plus_02_00_offset_is_refused`, `test_req_audit_01_7_wrong_entity_type_is_refused_before_sql`, `test_req_audit_01_8_wrong_actor_type_or_role_is_refused_before_sql`, `test_req_audit_04_3_override_with_mismatching_covered_action_is_refused_before_sql`, `test_req_audit_04_3_details_with_an_extra_field_are_refused`, `test_req_audit_04_3_a_mapping_and_a_model_with_the_same_content_are_both_accepted`, `test_req_audit_04_3_the_checks_run_in_the_order_of_design_3_4`.
    - _Requirements: REQ-AUDIT-01.2, REQ-AUDIT-01.5, REQ-AUDIT-01.7, REQ-AUDIT-01.8, REQ-AUDIT-02.12, REQ-AUDIT-04.3_

  - [ ] 5.2 [T-AUDIT-15] `AuditWriter.record`: the insert, in the caller's session
    - Build: extend `AuditWriter.record` in `backend/app/services/audit_service.py` with the steps of design 4.1: `entry_id = uuid4()`, `actor_type` and `actor_user_id` from the actor (`None` for `SYSTEM`), `details = model.model_dump(mode="json")`, `audit_repository.add`, `session.flush()`, return the Entry ID. `record` does not commit and does not catch (a database error and the unique violation of `uq_audit_once_per_entity` pass through). This completes the item "audit-log: AuditWriter".
    - Design: 2.2, 4.1, 4.2, 4.5.
    - Depends on: T-AUDIT-12, T-AUDIT-14.
    - Done when: integration tests pass: `test_req_audit_01_1_record_saves_one_row_with_the_five_fields_in_the_callers_transaction`, `test_req_audit_01_3_user_actor_stores_the_user_id_and_system_actor_stores_null`, `test_req_audit_01_4_entity_type_and_id_are_stored_as_given`, `test_req_audit_01_6_details_are_stored_as_json_and_read_back_equal_to_the_input`, `test_req_audit_01_9_record_returns_the_entry_id_that_the_row_has`, `test_req_audit_01_2_timestamp_is_the_value_the_caller_passed`, `test_req_audit_04_1_record_does_not_commit_and_a_rollback_by_the_caller_removes_the_row`, `test_req_audit_04_1_flush_sends_the_insert_so_a_database_error_raises_inside_record`, `test_req_audit_04_1_the_unique_violation_of_a_second_schedule_published_passes_through_unchanged`.
    - _Requirements: REQ-AUDIT-01.1, REQ-AUDIT-01.2, REQ-AUDIT-01.3, REQ-AUDIT-01.4, REQ-AUDIT-01.6, REQ-AUDIT-01.9, REQ-AUDIT-04.1_

  - [ ] 5.3 [T-AUDIT-16] Writer atomicity on the probe service (Property 3, writer level)
    - Build: `backend/tests/integration/test_audit_writer_atomicity.py` on the probe service and the fault-injection helpers of `T-PLAT-48` with the real `AuditWriter`: for each of the nine Action Names a valid sample call, once with a failing insert and once with a failing change after `record`; one case with `AuditContractError`.
    - Design: 4.2, 4.3, 7.1, Property 3.
    - Depends on: T-AUDIT-15.
    - Done when: tests pass for each Action Name (parametrized): `test_req_audit_04_2_failing_audit_insert_leaves_the_probe_change_unsaved`, `test_req_audit_04_3_failing_audit_insert_answers_500_internal_error_with_the_fixed_body`, `test_req_audit_03_2_failing_change_after_record_leaves_no_entry`, `test_nfr_aud_02_1_response_holds_no_sql_text_stack_trace_or_path`, `test_req_audit_04_3_audit_contract_error_rolls_back_and_answers_500_internal_error`, `test_req_audit_04_3_the_log_line_for_a_contract_error_names_the_action_and_holds_no_details`.
    - _Requirements: REQ-AUDIT-03.2, REQ-AUDIT-04.1, REQ-AUDIT-04.2, REQ-AUDIT-04.3, NFR-AUD-02.1, NFR-AUD-02.2_

  - [ ] 5.4 [T-AUDIT-17] User IDs only: import boundary and marker tests for the writer
    - Build: `backend/tests/unit/static/test_audit_writer_imports.py` (AST: `services/audit_service.py` imports no user repository and no `UserDirectory`), and `backend/tests/integration/test_audit_privacy_markers.py` that registers the nine action samples in the flow registry of `T-PLAT-46` with marker names and emails on all users.
    - Design: 1.1, Architecture (last paragraph), 4.5, Property 8.
    - Depends on: T-AUDIT-15, T-AUDIT-11, T-PLAT-46.
    - Done when: `test_req_audit_06_1_audit_writer_module_imports_no_user_repository_or_user_directory`, `test_req_audit_06_1_the_check_fails_for_a_sample_module_that_imports_the_user_repository`, `test_req_audit_06_1_stored_actor_user_id_and_filled_details_hold_no_marker_name_or_email_for_all_nine_actions`, `test_req_audit_06_3_logs_of_a_record_call_hold_no_marker`, `test_nfr_priv_02_1_audit_rows_identify_users_by_user_id_only` pass.
    - _Requirements: REQ-AUDIT-06.1, REQ-AUDIT-06.3, NFR-PRIV-02.1_

- [ ] 6. Replace the writers' stubs and test the joint behaviour

  - [ ] 6.1 [T-AUDIT-18] Replace the stubs: policy, schedule publication and settle
    - Build: wire the real `AuditWriter` into the service factories of `policy_service` (`T-RULE-19`) and `lifecycle_service` (`T-SCHED-12`, `T-SCHED-28`) in the test fixtures and in `backend/app/main.py`; `backend/tests/integration/test_audit_stub_replacement.py` with a signature test that compares `AuditWriter.record` with the stub signature and with design 2.2 using `inspect.signature`. Delete nothing that another task still imports; the stub file is deleted in `T-AUDIT-19` after both groups pass.
    - Design: 2.2, 3.1 (rows `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED`, `SCHEDULING_POLICY_UPDATED`), 4.2.
    - Depends on: T-AUDIT-15, T-AUDIT-10, T-RULE-19, T-SCHED-12, T-SCHED-28.
    - Done when: `test_req_audit_01_5_record_signature_equals_the_stub_signature_and_design_2_2` passes, and the audit tests of these tasks pass again with the real writer, run by test name (`pytest backend/tests -k` with the names listed in each task): the audit tests of `T-RULE-19` (`test_req_rule_07_7_...`, `test_req_rule_07_10_...`, `test_nfr_aud_02_1_...`, `test_nfr_aud_02_2_...`), of `T-SCHED-12` (`test_req_sched_15_2_...`, `test_req_sched_15_5_...`, `test_req_sched_15_7_...`, `test_nfr_aud_02_2_...`, `test_req_sched_05_8_...`) and of `T-SCHED-28` (its `SCHEDULE_PUBLISHED` entry tests). A test that fails here is fixed in the owning module of this spec, never by editing the writer's test.
    - _Requirements: REQ-AUDIT-02.1, REQ-AUDIT-02.2, REQ-AUDIT-02.3, REQ-AUDIT-02.9, REQ-AUDIT-04.4_

  - [ ] 6.2 [T-AUDIT-19] Replace the stubs: handoffs and the override entry
    - Build: wire the real `AuditWriter` into `handoff_service` (`T-HANDOFF-08`, `T-HANDOFF-13`, `T-HANDOFF-15`, `T-HANDOFF-16`, `T-HANDOFF-18`) and `override_service.apply` (`T-OVER-14`) in the test fixtures and in `main.py`; delete the recording `AuditWriter` stubs under `backend/tests/support/` once the tests below pass with the real writer (the stub tests of the writer tasks stay as they are).
    - Design: 2.2, 3.1 (handoff and `EMERGENCY_OVERRIDE` rows), 4.2.
    - Depends on: T-AUDIT-18, T-HANDOFF-08, T-HANDOFF-13, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-18, T-OVER-14.
    - Done when: the audit tests of these tasks pass again with the real writer, run by test name: `T-HANDOFF-08` (`test_req_handoff_20_5_...`, `test_req_handoff_20_6_...`, `test_req_handoff_20_8_...`, `test_req_handoff_20_11_...`, `test_req_handoff_20_12_...`), `T-HANDOFF-13` (its `HANDOFF_APPROVED` entry tests), `T-HANDOFF-15` (its `HANDOFF_REJECTED` entry tests), `T-HANDOFF-16` (its `HANDOFF_CANCELLED` entry tests), `T-HANDOFF-18` (its `HANDOFF_CANCELLED` entry tests with `actor SYSTEM`) and `T-OVER-14` (`test_req_over_09_1_...`, `test_req_over_09_2_...`, `test_req_over_09_9_...`, `test_req_over_09_11_...`); no file under `backend/tests/support/` still defines a recording `AuditWriter`.
    - _Requirements: REQ-AUDIT-02.4, REQ-AUDIT-02.5, REQ-AUDIT-02.6, REQ-AUDIT-02.7, REQ-AUDIT-02.8, REQ-AUDIT-04.4_

  - [ ] 6.3 [T-AUDIT-20] Audit matrix through the real routes (Property 1)
    - Build: `backend/tests/integration/test_audit_matrix.py`: table-driven over `route_table` of platform design 6.5 with `client_as(user)`, `FakeClock` and the factories. Rows as in the Testing Strategy: R2 `[SCHEDULING_POLICY_UPDATED]` (`T-RULE-28`); S9 `[SCHEDULE_PUBLISHED]` and with an override `[SCHEDULE_PUBLISHED, EMERGENCY_OVERRIDE]` (`T-SCHED-39`); H8 `[HANDOFF_APPROVED]` and with an override `[HANDOFF_APPROVED, EMERGENCY_OVERRIDE]` (`T-HANDOFF-32`); H9 `[HANDOFF_REJECTED]` (`T-HANDOFF-33`); H10 `[HANDOFF_CANCELLED]` (`T-HANDOFF-28`); S7 with no override and no offer `[]`, with an override `[EMERGENCY_OVERRIDE]`, with an active offer `[HANDOFF_CANCELLED (SYSTEM)]`, with both `[HANDOFF_CANCELLED, EMERGENCY_OVERRIDE]` (`T-SCHED-38`); every `not_audited` and `n/a` route `[]`. SYSTEM cases through the settle functions `T-SCHED-13` and `T-HANDOFF-10`: due lock, due lock and completion (`LOCKED` first), due expiry. The cases are added to the action registry of `T-PLAT-48`.
    - Design: Testing Strategy (Audit matrix), Property 1, 3.1.
    - Depends on: T-AUDIT-18, T-AUDIT-19, T-RULE-28, T-SCHED-13, T-SCHED-38, T-SCHED-39, T-HANDOFF-10, T-HANDOFF-28, T-HANDOFF-32, T-HANDOFF-33, T-OVER-16, T-PLAT-44, T-PLAT-48.
    - Done when: `test_req_audit_02_1_publication_adds_exactly_schedule_published_with_the_manager_as_actor`, `test_req_audit_02_2_due_lock_adds_schedule_locked_with_actor_system`, `test_req_audit_02_3_due_lock_and_completion_add_locked_then_completed_in_seq_order`, `test_req_audit_02_4_approval_adds_handoff_approved`, `test_req_audit_02_5_rejection_adds_handoff_rejected`, `test_req_audit_02_6_employee_cancellation_and_system_cancellation_add_handoff_cancelled_with_the_right_actor_type`, `test_req_audit_02_7_due_expiry_adds_handoff_expired_with_actor_system`, `test_req_audit_02_8_override_adds_emergency_override_for_the_three_entity_types`, `test_req_audit_02_9_policy_update_adds_scheduling_policy_updated_for_the_policy_row`, `test_req_audit_01_1_every_entry_of_the_run_has_the_five_fields`, `test_nfr_aud_01_1_each_completed_action_has_exactly_one_entry`, `test_nfr_aud_01_2_the_registry_fails_when_an_action_name_has_no_case`, `test_req_audit_04_4_override_and_main_entry_share_the_request_time_and_the_same_transaction` pass; a route with no row in the matrix fails the test.
    - _Requirements: REQ-AUDIT-01.1, REQ-AUDIT-01.3, REQ-AUDIT-01.4, REQ-AUDIT-01.5, REQ-AUDIT-02.1, REQ-AUDIT-02.2, REQ-AUDIT-02.3, REQ-AUDIT-02.4, REQ-AUDIT-02.5, REQ-AUDIT-02.6, REQ-AUDIT-02.7, REQ-AUDIT-02.8, REQ-AUDIT-02.9, REQ-AUDIT-04.4, NFR-AUD-01.1, NFR-AUD-01.2_

  - [ ] 6.4 [T-AUDIT-21] Refusals write no entry (Property 2)
    - Build: `backend/tests/integration/test_audit_refusals.py`: the same table; for every state-changing route and every refusal of the check order (`401`, `403` CSRF, `403` role, `404`, `409`, `422`) with nothing due, the number and the rows of `audit_log_entries` are equal before and after; the login routes (`T-AUTH-17`, `T-AUTH-18`) after a successful login, a failed login, a lockout and a logout.
    - Design: 4.4, Testing Strategy (Refusals row), Property 2.
    - Depends on: T-AUDIT-20, T-AUTH-17, T-AUTH-18.
    - Done when: `test_req_audit_03_1_refused_request_on_every_audited_route_writes_no_entry`, `test_req_audit_03_3_status_409_and_422_leave_the_entry_count_unchanged`, `test_req_audit_02_10_successful_login_failed_login_and_account_lockout_write_no_entry`, `test_req_audit_02_10_logout_writes_no_entry`, `test_nfr_aud_01_4_non_2xx_on_an_audited_route_leaves_the_entry_count_unchanged`, `test_req_audit_03_1_not_audited_routes_add_no_entry_on_success` pass.
    - _Requirements: REQ-AUDIT-02.10, REQ-AUDIT-03.1, REQ-AUDIT-03.3, NFR-AUD-01.4_

  - [ ] 6.5 [T-AUDIT-22] Fault injection through the routes, including the settle steps (Property 3)
    - Build: `backend/tests/integration/test_audit_fault_injection.py` with `T-PLAT-48`: for each Action Name, `audit_repository.add` raises through the real route (or the settle function for the three SYSTEM-only actions and `HANDOFF_CANCELLED` by system), and a second case in which the change raises after `record`; check the state, the entries, `500 INTERNAL_ERROR` and the response body with the scanner of `T-PLAT-45`.
    - Design: 4.3, Testing Strategy (Fault injection row), Property 3.
    - Depends on: T-AUDIT-20, T-PLAT-45.
    - Done when: parametrized tests pass: `test_req_audit_04_2_failing_audit_insert_leaves_the_change_unsaved_for_each_action_name`, `test_req_audit_04_3_failing_audit_insert_answers_500_internal_error_with_a_body_free_of_sql_and_paths`, `test_req_audit_03_2_failing_change_after_record_leaves_no_entry_for_each_action_name`, `test_req_audit_04_1_failing_settle_insert_rolls_back_the_status_change_and_the_request_ends_with_500`, `test_req_audit_04_4_the_override_entry_and_the_handoff_cancelled_entry_roll_back_together_with_the_assignment`, `test_nfr_aud_02_1_every_action_name_is_covered_by_a_failing_insert_case`, `test_nfr_aud_02_2_every_action_name_is_covered_by_a_failing_change_case`, `test_nfr_aud_02_3_the_three_time_based_actions_are_covered_by_settle_cases`.
    - _Requirements: REQ-AUDIT-03.2, REQ-AUDIT-04.1, REQ-AUDIT-04.2, REQ-AUDIT-04.3, REQ-AUDIT-04.4, NFR-AUD-02.1, NFR-AUD-02.2, NFR-AUD-02.3_

- [ ] 7. `AuditViewService`

  - [ ] 7.1 [T-AUDIT-23] `schemas/audit.py`: the query and the read DTOs
    - Build: `backend/app/schemas/audit.py`: `AuditViewQuery` (`from_date` alias `from`, `to_date` alias `to`, `action`, `entity_type`, `page`, `page_size`; `extra="forbid"`; a `before` validator that accepts numbers only as `-?[0-9]+` and dates only as `YYYY-MM-DD` of a real calendar date; a model validator that reports `from > to` on the field `from` with the message "The start date must not be after the end date."), `AuditActorRead`, `AuditEntityRead`, `DetailsUserRead`, `AuditEntryRead`, `AuditPage = Page[AuditEntryRead]`. Every field is always present.
    - Design: 2.4, 5.3.
    - Depends on: T-AUDIT-03, T-PLAT-13.
    - Done when: unit tests (Paging and order, Filters) pass: `test_req_audit_11_1_no_page_size_gives_50`, `test_req_audit_11_2_page_size_1_and_200_are_accepted`, `test_req_audit_11_3_page_size_201_is_refused`, `test_req_audit_11_4_page_size_0_is_refused`, `test_req_audit_11_5_page_size_minus_1_is_refused`, `test_req_audit_11_6_page_size_10_5_1e1_and_leading_space_are_refused`, `test_req_audit_11_9_first_page_is_1`, `test_req_audit_11_13_page_0_is_refused`, `test_req_audit_10_6_from_after_to_is_refused_with_the_field_from`, `test_req_audit_10_7_2026_02_30_and_not_a_date_are_refused`, `test_req_audit_10_9_the_four_entity_types_are_accepted`, `test_req_audit_10_10_action_login_is_refused`, `test_req_audit_10_11_entity_type_user_is_refused`, `test_req_audit_10_6_all_invalid_fields_are_reported_together_and_unknown_parameters_are_refused`.
    - _Requirements: REQ-AUDIT-10.6, REQ-AUDIT-10.7, REQ-AUDIT-10.9, REQ-AUDIT-10.10, REQ-AUDIT-10.11, REQ-AUDIT-11.1, REQ-AUDIT-11.3, REQ-AUDIT-11.4, REQ-AUDIT-11.5, REQ-AUDIT-11.6, REQ-AUDIT-11.9, REQ-AUDIT-11.13_

  - [ ] 7.2 [T-AUDIT-24] `AuditViewService.list_entries`: parse, settle, read snapshot
    - Build: extend `backend/app/services/audit_service.py`: `ScheduleSettler`, `OfferSettler` and `UserDirectoryPort` protocols and `AuditViewService.list_entries(*, actor, query)` in the order of design 5.1 up to the page: `query.parse()` (a `422` before any settle), `settle_due_schedules()` then `settle_all_due_offers()`, then one `read_only` `REPEATABLE READ` transaction with `effective_actions`, `count`, `page`; no query and an empty page when the set is empty; no `OFFSET` is sent when `offset >= count` (D8). The mapping to `AuditEntryRead` with names is `T-AUDIT-25`; here the service returns the rows and the total in an internal result.
    - Design: 2.2, 5.1 (steps 3 to 5), 5.2, 5.3.
    - Depends on: T-AUDIT-05, T-AUDIT-06, T-AUDIT-13, T-AUDIT-23, T-SCHED-13, T-HANDOFF-10, T-PLAT-14, T-PLAT-16.
    - Done when: integration tests pass with the real settle functions: `test_req_audit_07_1_hr_admin_reads_all_actions_read_only`, `test_req_audit_07_2_shift_manager_reads_the_allowed_actions`, `test_req_audit_08_4_shift_manager_with_60_entries_of_which_15_are_policy_pages_by_10_without_gaps`, `test_req_audit_08_3_shift_manager_with_the_policy_filter_gets_an_empty_page_and_no_query_is_sent`, `test_req_audit_08_5_hr_admin_with_the_policy_filter_gets_only_policy_entries`, `test_req_audit_11_11_shift_manager_total_count_excludes_policy_entries`, `test_req_audit_11_12_page_after_the_last_gives_an_empty_list_and_sends_no_offset`, `test_req_audit_07_6_the_current_role_of_the_actor_decides_not_a_stored_one`, `test_req_audit_11_8_the_read_runs_in_one_repeatable_read_transaction_after_both_settle_calls_have_committed`, `test_req_audit_10_1_the_first_settle_call_precedes_the_second_and_both_precede_the_read` (call order recorded with fakes).
    - _Requirements: REQ-AUDIT-07.1, REQ-AUDIT-07.2, REQ-AUDIT-07.6, REQ-AUDIT-08.1, REQ-AUDIT-08.2, REQ-AUDIT-08.3, REQ-AUDIT-08.4, REQ-AUDIT-08.5, REQ-AUDIT-10.1, REQ-AUDIT-10.2, REQ-AUDIT-10.3, REQ-AUDIT-10.4, REQ-AUDIT-10.5, REQ-AUDIT-10.8, REQ-AUDIT-11.2, REQ-AUDIT-11.8, REQ-AUDIT-11.11, REQ-AUDIT-11.12_

  - [ ] 7.3 [T-AUDIT-25] Display Names and the response mapping
    - Build: extend `AuditViewService.list_entries`: step 6 and 7 of design 5.1 and the rules of 5.6: collect `actor_user_id` of the page and every field named in `DETAILS_REGISTRY[action].user_id_fields` (skipping `None`), one call to `UserDirectory.display_names` (`T-AUTH-08`), build `AuditEntryRead` with `details` exactly as stored and `details_users` in the order of `user_id_fields`, the `SYSTEM` actor with `user_id` and `display_name` both `None`. An ID with no name raises `InternalError`. The call has no `is_active` filter.
    - Design: 2.4, 5.4, 5.6.
    - Depends on: T-AUDIT-24, T-AUDIT-10, T-AUTH-08.
    - Done when: integration tests (Display Names) pass: `test_req_audit_09_1_each_entry_has_the_actor_user_id_and_the_current_display_name`, `test_req_audit_09_1_a_renamed_user_shows_the_new_name_and_the_stored_row_is_unchanged`, `test_req_audit_09_2_a_deactivated_actor_still_has_a_display_name`, `test_req_audit_09_3_system_actor_has_no_display_name`, `test_req_audit_09_4_names_are_returned_only_to_hr_admin_and_shift_manager`, `test_req_audit_09_5_user_ids_in_details_come_with_a_display_name_in_details_users`, `test_req_audit_09_6_a_deactivated_user_inside_details_still_has_a_display_name`, `test_req_audit_09_7_names_appear_only_in_display_name_fields_and_the_stored_details_are_unchanged`, `test_req_audit_06_3_no_display_name_is_written_back_to_the_entry`, `test_req_audit_09_1_display_names_is_called_once_per_request_with_all_ids_of_the_page`, `test_nfr_priv_02_1_details_hold_ids_and_names_only_in_details_users`; round trip `record` to view equals the input for every action.
    - _Requirements: REQ-AUDIT-06.3, REQ-AUDIT-09.1, REQ-AUDIT-09.2, REQ-AUDIT-09.3, REQ-AUDIT-09.4, REQ-AUDIT-09.5, REQ-AUDIT-09.6, REQ-AUDIT-09.7, NFR-PRIV-02.1_

  - [ ] 7.4 [T-AUDIT-26] Settle-first is complete and idempotent (Property 10)
    - Build: `backend/tests/integration/test_audit_settle_first.py` with `FakeClock` and `instants_around` at the lock deadline, the end of the Work Week with the last slot end, and the shift start; the real `lifecycle_service` and `handoff_service`; parallel views through the harness of `T-PLAT-47`.
    - Design: 5.1 (step 4 and last paragraph), 7.2, Property 10.
    - Depends on: T-AUDIT-25.
    - Done when: `test_req_audit_02_2_view_one_second_before_the_lock_deadline_returns_no_locked_entry`, `test_req_audit_02_2_view_at_and_one_second_after_the_deadline_returns_schedule_locked`, `test_req_audit_02_3_view_after_the_week_and_all_slots_have_ended_returns_locked_and_then_completed`, `test_req_audit_02_7_view_at_the_shift_start_returns_handoff_expired_with_actor_system`, `test_req_audit_04_4_repeated_and_parallel_views_leave_one_entry_per_entity_for_the_four_once_per_entity_actions`, `test_req_audit_03_3_a_view_with_an_invalid_query_writes_no_settle_entry`, `test_req_audit_02_11_a_view_writes_no_entry_of_its_own_when_nothing_is_due`, `test_req_audit_04_4_a_failing_settle_insert_ends_the_view_with_500_and_no_partial_page` pass.
    - _Requirements: REQ-AUDIT-02.2, REQ-AUDIT-02.3, REQ-AUDIT-02.7, REQ-AUDIT-02.11, REQ-AUDIT-03.3, REQ-AUDIT-04.4_

  - [ ] 7.5 [T-AUDIT-27] Filters and paging against a reference model (Properties 5 and 6)
    - Build: `backend/tests/integration/test_audit_view_filters_paging.py`: a fixed fixture of entries (all nine actions, four entity types, boundary instants at local 00:00, 23:59:59 and next 00:00, equal `timestamp_utc` pairs) and a plain Python reference filter; grids over `from`, `to`, `action`, `entity_type` and `page_size`.
    - Design: 5.3, Testing Strategy (Filters, Paging and order rows), Properties 5 and 6.
    - Depends on: T-AUDIT-25.
    - Done when: `test_req_audit_10_1_date_range_returns_only_entries_in_the_range`, `test_req_audit_10_2_action_filter_returns_only_that_action`, `test_req_audit_10_3_entity_type_filter_returns_only_that_type`, `test_req_audit_10_4_every_combination_of_filters_equals_the_reference_model`, `test_req_audit_10_5_no_filter_returns_every_visible_entry`, `test_req_audit_10_8_a_filter_with_no_visible_entry_gives_an_empty_list`, `test_req_audit_10_13_entries_on_the_start_date_and_on_the_end_date_are_both_returned`, `test_req_audit_10_14_start_equal_to_end_returns_that_one_day`, `test_req_audit_11_2_page_size_grid_pages_join_into_the_unpaged_list_without_repeat_or_gap`, `test_req_audit_11_7_order_is_non_increasing_by_timestamp_utc_and_seq`, `test_req_audit_11_8_page_two_follows_page_one_with_the_same_filters`, `test_req_audit_11_10_total_count_is_the_same_on_every_page`, `test_req_audit_11_12_a_huge_page_number_gives_200_and_an_empty_list`, `test_req_audit_11_14_two_entries_of_one_request_are_listed_override_above_approval` pass.
    - _Requirements: REQ-AUDIT-10.1, REQ-AUDIT-10.2, REQ-AUDIT-10.3, REQ-AUDIT-10.4, REQ-AUDIT-10.5, REQ-AUDIT-10.8, REQ-AUDIT-10.13, REQ-AUDIT-10.14, REQ-AUDIT-11.2, REQ-AUDIT-11.7, REQ-AUDIT-11.8, REQ-AUDIT-11.10, REQ-AUDIT-11.12, REQ-AUDIT-11.14_

- [ ] 8. Routes U1 to U5

  - [ ] 8.1 [T-AUDIT-28] Route U1: the Audit View
    - Build: `backend/app/api/audit_log_entries.py` (part 1): `GET /api/v1/audit-log-entries` (roles Shift Manager and HR Admin, `ShiftFlowRouter`, response `AuditPage`, no FastAPI-validated parameters, `DeferredQuery[AuditViewQuery]`, one call to `AuditViewService.list_entries`); `get_audit_view_service` in the module that binds the settlers to `lifecycle_service` and `handoff_service`; registration of the router in `backend/app/main.py`; the `Cache-Control: no-store` header comes from `T-PLAT-21`.
    - Design: 2.5, 5.1, 5.4, 5.5.
    - Depends on: T-AUDIT-25, T-AUDIT-26, T-PLAT-19, T-PLAT-23.
    - Done when: integration tests (Check order) pass: `test_req_audit_07_4_missing_invalid_and_expired_session_gives_401_unauthenticated`, `test_req_audit_07_3_employee_gets_403_forbidden_and_no_entry`, `test_req_audit_07_5_employee_with_page_size_201_gets_403_not_422`, `test_req_audit_12_2_invalid_query_without_a_session_gives_401`, `test_req_audit_12_1_employee_with_an_invalid_query_gets_403`, `test_req_audit_12_1_valid_query_gives_200`, `test_req_audit_12_1_unknown_parameter_gives_422_validation_error_with_the_field_list`, `test_req_audit_07_6_a_deactivated_user_gets_401_and_a_role_change_applies_to_the_next_request`, `test_req_audit_12_3_every_error_has_the_detail_code_message_format`, `test_req_audit_07_1_hr_admin_gets_200_with_the_page_shape_of_design_5_4`, `test_req_audit_07_2_shift_manager_gets_200_without_policy_entries`, `test_req_audit_02_11_a_get_writes_no_audit_entry`, `test_nfr_priv_05_4_no_audit_entry_is_returned_to_an_employee`; the response carries `Cache-Control: no-store`.
    - _Requirements: REQ-AUDIT-02.11, REQ-AUDIT-07.1, REQ-AUDIT-07.2, REQ-AUDIT-07.3, REQ-AUDIT-07.4, REQ-AUDIT-07.5, REQ-AUDIT-07.6, REQ-AUDIT-12.1, REQ-AUDIT-12.2, REQ-AUDIT-12.3, NFR-PRIV-05.4_

  - [ ] 8.2 [T-AUDIT-29] Routes U2 to U5: always `405`
    - Build: extend `backend/app/api/audit_log_entries.py`: the four routes `GET`, `PUT`, `PATCH`, `DELETE` on `/api/v1/audit-log-entries/{entry_id}` for all three roles, all with the handler `entry_not_offered(entry_id: str)` that raises `MethodNotAllowedError` with a fixed message, reads no body, no entry and no database row (D7). Stage 1 and, for `PUT`, `PATCH` and `DELETE`, the CSRF check run before the handler (`ShiftFlowRoute`).
    - Design: 2.5, 6.1.
    - Depends on: T-AUDIT-28.
    - Done when: integration tests (Append-only) pass for each of Employee, Shift Manager and HR Admin and for a real, an unknown and a malformed `entry_id` and a malformed body: `test_req_audit_05_3_put_and_patch_give_405_method_not_allowed_and_the_entry_is_unchanged`, `test_req_audit_05_4_delete_gives_405_method_not_allowed_and_the_entry_is_still_present`, `test_req_audit_05_5_the_employee_and_the_hr_admin_get_405_not_403`, `test_req_audit_05_8_no_session_gives_401_and_a_missing_csrf_token_gives_403_csrf_failed`, `test_req_audit_07_7_get_for_a_single_entry_gives_405_and_returns_no_entry_data`, `test_req_audit_07_8_get_without_a_session_gives_401_and_get_has_no_csrf_check`, `test_req_audit_05_1_no_route_edits_an_entry`, `test_req_audit_05_2_no_route_deletes_an_entry`, `test_nfr_aud_03_1_the_message_is_fixed_and_the_handler_never_calls_a_service_or_the_database`.
    - _Requirements: REQ-AUDIT-05.1, REQ-AUDIT-05.2, REQ-AUDIT-05.3, REQ-AUDIT-05.4, REQ-AUDIT-05.5, REQ-AUDIT-05.8, REQ-AUDIT-07.7, REQ-AUDIT-07.8, NFR-AUD-03.1_

  - [ ] 8.3 [T-AUDIT-30] Register U1 to U5 in the cross-cutting harnesses
    - Build: add the request samples of U1 to U5 to the Route Inventory test (`T-PLAT-44`, classifications `n/a` for U1 and `always_405` for U2 to U5); the method-matrix helper of `T-PLAT-48` for U2 to U5; the Employee flows to the privacy marker harness (`T-PLAT-46`) so that an Employee response never holds an audit row; the error-leak harness (`T-PLAT-45`) picks up the routes from the Route Inventory.
    - Design: 6.1, Testing Strategy (Append-only row), platform design 6.5.
    - Depends on: T-AUDIT-28, T-AUDIT-29, T-PLAT-44, T-PLAT-45, T-PLAT-46, T-PLAT-48.
    - Done when: `test_nfr_aud_01_3_u1_to_u5_are_in_the_route_table_and_the_openapi_document_in_both_directions`, `test_nfr_aud_01_3_u2_to_u5_are_classified_always_405_and_u1_is_classified_not_audited`, `test_req_audit_07_3_every_route_inventory_check_passes_for_u1_to_u5`, `test_nfr_priv_05_4_the_privacy_scanner_finds_no_audit_row_in_any_employee_response`, `test_nfr_aud_03_1_method_matrix_gives_405_for_every_role_on_u2_to_u5` pass.
    - _Requirements: REQ-AUDIT-07.3, NFR-AUD-01.3, NFR-PRIV-05.4_

- [ ] 9. Append-only protection

  - [ ] 9.1 [T-AUDIT-31] Static scan and code layers
    - Build: `backend/tests/unit/static/test_audit_append_only.py` that uses the scan of `T-PLAT-43` on the real code and adds checks on the repository and the model: no `UPDATE`, `DELETE` or `TRUNCATE` on `audit_log_entries` and no `update(AuditLogEntry)`, `delete(AuditLogEntry)` or `session.delete` of an entry in `api/`, `services/`, `repositories/`; `audit_repository` exposes `add`, `count`, `page` only; sample files under `backend/tests/unit/static/samples/` that must fail the scan.
    - Design: 6.2 (Code row), Testing Strategy (Append-only row).
    - Depends on: T-AUDIT-12, T-AUDIT-28, T-AUDIT-29, T-PLAT-43.
    - Done when: `test_nfr_aud_03_3_no_update_delete_or_truncate_on_the_audit_table_in_application_layers`, `test_req_audit_05_1_no_application_workflow_edits_an_entry`, `test_req_audit_05_2_no_application_workflow_deletes_an_entry`, `test_req_audit_05_7_the_scan_fails_for_each_deliberately_wrong_sample_file`, `test_nfr_aud_03_3_audit_repository_public_functions_are_add_count_and_page` pass.
    - _Requirements: REQ-AUDIT-05.1, REQ-AUDIT-05.2, REQ-AUDIT-05.7, NFR-AUD-03.3_

  - [ ] 9.2 [T-AUDIT-32] Grants and the permission test (SQLSTATE `42501`)
    - Build: `backend/tests/integration/test_audit_permissions.py`: connects as the application user, inserts one entry, then runs `UPDATE audit_log_entries SET details = '{}'`, `DELETE FROM audit_log_entries` and `TRUNCATE audit_log_entries`; adds the grant matrix check for `audit_log_entries` in both directions. If the `INSERT` fails on the identity sequence, the fix is the `USAGE` grant of platform design 5.6 in the migration of `T-PLAT-28`, recorded in the pull request.
    - Design: 6.2 (Database row), permission test paragraph, platform 5.6.
    - Depends on: T-AUDIT-12, T-PLAT-30.
    - Done when: `test_nfr_aud_03_4_update_fails_with_sqlstate_42501_and_the_row_is_unchanged`, `test_nfr_aud_03_4_delete_fails_with_sqlstate_42501_and_the_row_is_still_present`, `test_nfr_aud_03_4_truncate_fails_with_sqlstate_42501`, `test_nfr_aud_03_4_insert_works_without_a_separate_grant_on_the_identity_sequence`, `test_nfr_aud_03_4_the_audit_table_grants_for_the_application_role_are_select_and_insert_only_in_both_directions`, `test_req_audit_05_7_the_application_role_is_not_the_table_owner`, `test_nfr_aud_03_2_a_read_after_the_failed_statements_shows_every_field_unchanged` pass.
    - _Requirements: REQ-AUDIT-05.7, NFR-AUD-03.2, NFR-AUD-03.4_

  - [ ] 9.3 [T-AUDIT-33] Stored entries never change (Property 7)
    - Build: `backend/tests/integration/test_audit_snapshot.py` and a session-finish fixture in `backend/tests/integration/conftest.py`: the snapshot helper of `T-PLAT-48` takes all entries before a mix of requests (every route of the Route Inventory, `405` calls by every role, views, user rename and deactivation, settle runs) and compares every earlier entry afterwards; the same snapshot compare runs once at the end of the whole integration run.
    - Design: 6.2, Property 7, Testing Strategy (Append-only row).
    - Depends on: T-AUDIT-20, T-AUDIT-28, T-AUDIT-29, T-PLAT-48.
    - Done when: `test_req_audit_05_6_every_earlier_entry_has_the_same_five_fields_in_every_later_view`, `test_req_audit_06_2_deactivating_a_user_leaves_every_entry_with_that_user_id_unchanged`, `test_req_audit_06_2_renaming_a_user_leaves_the_stored_entries_unchanged`, `test_nfr_aud_03_2_snapshot_after_a_mix_of_all_routes_and_405_calls_equals_the_snapshot_before`, `test_nfr_aud_03_2_snapshot_taken_at_the_end_of_the_integration_run_equals_the_snapshot_of_the_first_test_for_every_entry_that_existed_in_both` pass.
    - _Requirements: REQ-AUDIT-05.6, REQ-AUDIT-06.2, NFR-AUD-03.2_

- [ ] 10. Screen SCR-25 `/staff/audit`

  - [ ] 10.1 [T-AUDIT-34] Types, API function and hook
    - Build: `frontend/src/types/audit.ts` (`AuditEntry`, `AuditActor`, `DetailsUser`, `AuditPage`, `AuditAction`, `AuditEntityType`, `AuditFilters`, written by hand from design 5.4), `frontend/src/api/audit.ts` (one typed function `listAuditEntries(filters)` through `apiRequest`; maps `fromDate` to `from` and `toDate` to `to`; no page calls `fetch`), `frontend/src/hooks/useAuditLog.ts` (query key `['audit-log-entries', 'list', filters]`, refetch on focus from `T-PLAT-36`).
    - Design: 8 (intro), platform design 8.3, 8.4.
    - Depends on: T-AUDIT-25, T-PLAT-36.
    - Done when: `vitest` tests pass: `REQ-AUDIT-10.1 listAuditEntries sends from and to as YYYY-MM-DD query parameters`, `REQ-AUDIT-10.2 the action filter is sent as the action parameter and omitted when empty`, `REQ-AUDIT-10.3 the entity type filter is sent as the entity_type parameter`, `REQ-AUDIT-11.1 no page and page_size are sent for the defaults`, `REQ-AUDIT-11.9 the page parameter starts at 1`, `REQ-AUDIT-10.1 the query key holds the filters`, and `npx tsc --noEmit` passes.
    - _Requirements: REQ-AUDIT-10.1, REQ-AUDIT-10.2, REQ-AUDIT-10.3, REQ-AUDIT-11.1, REQ-AUDIT-11.9_

  - [ ] 10.2 [T-AUDIT-35] `AuditDetailsCell`: the details display of design 8.2
    - Build: `frontend/src/components/AuditDetailsCell.tsx`: builds the sentence for each of the nine actions from `details` and takes names from `details_users` by `field`; a missing optional value reads "none"; the claimant of a cancelled or expired offer reads "no one"; a rejection without a reason reads "No reason given"; no raw JSON is shown; `shift_start_time` is formatted in the Business Timezone with the existing `lib/` formatter; the `SCHEDULING_POLICY_UPDATED` text is one row per setting ("Minimum rest hours: 8 → 10", "unchanged").
    - Design: 8.2, 5.6.
    - Depends on: T-AUDIT-34.
    - Done when: `vitest` tests (Components) pass: `REQ-AUDIT-01.6 the cell renders the sentence of design 8.2 for each of the nine actions`, `REQ-AUDIT-09.5 the names come from details_users and not from details`, `REQ-AUDIT-09.6 a deactivated user shows the returned name`, `REQ-AUDIT-09.3 the SYSTEM cancellation reads Cancelled by System`, `REQ-AUDIT-01.6 missing optional values read none, no one or No reason given`, `REQ-AUDIT-01.6 an unchanged policy setting reads unchanged`, `REQ-AUDIT-01.6 no raw JSON appears in the output`.
    - _Requirements: REQ-AUDIT-01.6, REQ-AUDIT-09.3, REQ-AUDIT-09.5, REQ-AUDIT-09.6_

  - [ ] 10.3 [T-AUDIT-36] `AuditPage`: filters and table
    - Build: `frontend/src/pages/audit/AuditPage.tsx` (replaces the SCR-25 placeholder of `routes.tsx`): the `<form>` with `Field` controls and visible labels **From**, **To** (`type="date"`), **Action**, **Entity type** (selects with "All" first), **Page size** (10, 25, 50, 100, 200; default 50), buttons **Apply filters** and **Reset**; the Action list of a Shift Manager omits `SCHEDULING_POLICY_UPDATED`; filters and page live in the URL search parameters and applying filters sets `page=1`; the convenience check that blocks "From after To"; the read-only table with `<caption>` "Audit Log entries", `th scope="col"`, the columns Time (`<time datetime>`), Actor (name or "System", user ID in `<code>`), Action, Entity (type and ID in `<code>`) and Details (`AuditDetailsCell`); no edit, delete or row-action control.
    - Design: 8.1.
    - Depends on: T-AUDIT-34, T-AUDIT-35, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests (Components) pass: `REQ-AUDIT-08.2 the Shift Manager action list has no SCHEDULING_POLICY_UPDATED option`, `REQ-AUDIT-08.2 the HR Admin action list has all nine options`, `REQ-AUDIT-10.9 the entity type list has the four values`, `REQ-AUDIT-10.1 apply filters writes from, to, action and entity_type to the URL and sets page to 1`, `REQ-AUDIT-10.2 reset clears the filters`, `REQ-AUDIT-10.3 from after to shows the message and sends no request`, `REQ-AUDIT-05.1 the table body has no button or link that edits or deletes`, `NFR-ACC-02.1 every control has a visible label`, `NFR-ACC-01.1 the form and the table are reachable with the keyboard only`.
    - _Requirements: REQ-AUDIT-05.1, REQ-AUDIT-08.2, REQ-AUDIT-10.1, REQ-AUDIT-10.2, REQ-AUDIT-10.3, REQ-AUDIT-10.9, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 10.4 [T-AUDIT-37] `AuditPage`: paging, empty states and errors
    - Build: extend `AuditPage.tsx`: **Previous** and **Next** (disabled at the ends), "Page {p} of {n}" with `n = max(1, ceil(total_count / page_size))`, the `role="status"` line "Showing {a} to {b} of {total}" and "Loading audit entries."; the empty state "No audit entries match the selected filters." with Reset; for a page after the last with `total_count > 0` the text "This page has no entries." and a button to page 1; `ErrorSummary` with `role="alert"` (a `422` marks `from`, `to`, `action`, `entity_type` or `page_size` under its control; `403` and `500` show the server message, `500` with the request ID; `401` goes to `/login`); an Employee is sent away by `RequireRole`.
    - Design: 8.3.
    - Depends on: T-AUDIT-36.
    - Done when: `vitest` tests pass: `REQ-AUDIT-11.1 page 1 of 1 for an empty result and Previous and Next are disabled`, `REQ-AUDIT-11.10 the status line shows the total count from the response`, `REQ-AUDIT-11.12 a page after the last shows This page has no entries and a button to page 1`, `REQ-AUDIT-10.6 a 422 for from shows the message under the From control`, `REQ-AUDIT-12.3 a 403 and a 500 show the server message and the 500 shows the request ID`, `REQ-AUDIT-07.3 an Employee opening the route is redirected to the Employee home route`, `NFR-ACC-01.1 Previous and Next work with Enter and Space`, and the empty state test `REQ-AUDIT-10.8 shows No audit entries match the selected filters`.
    - _Requirements: REQ-AUDIT-10.6, REQ-AUDIT-11.1, REQ-AUDIT-11.10, REQ-AUDIT-11.12, REQ-AUDIT-12.3, NFR-ACC-01.1_

  - [ ] 10.5 [T-AUDIT-38] The privacy hint under the two free-text inputs
    - Build: `frontend/tests/audit/privacyHint.test.tsx`: renders `RejectOfferDialog` (`T-HANDOFF-41`) and `OverrideDialog` (`T-OVER-31`) and checks the hint of REQ-AUDIT-06.4. If a hint is missing or not linked, the fix is made in the component of the owning spec in a small pull request that names this task.
    - Design: 1.2 (REQ-AUDIT-06 row), 3.3 (last paragraph).
    - Depends on: T-HANDOFF-41, T-OVER-31.
    - Done when: `vitest` tests pass: `REQ-AUDIT-06.4 the reject dialog shows "Do not write names or contact details." under the Reason input`, `REQ-AUDIT-06.4 the override dialog shows the same hint under the Justification input`, `REQ-AUDIT-06.4 each hint is linked to its input with aria-describedby`, `NFR-ACC-02.1 both inputs keep their visible labels`.
    - _Requirements: REQ-AUDIT-06.4, NFR-ACC-02.1_

- [ ] 11. End-to-end journey

  - [ ] 11.1 [T-AUDIT-39] Playwright: the Audit View journey
    - Build: `frontend/e2e/audit-log/audit-view.spec.ts` on the Compose stack with the e2e override (`T-PLAT-50`), Chromium, the seeded accounts and the real login (`T-AUTH-27`), real clock. Steps of the design's Journey: (1) setup through the API (the HR Admin updates the Scheduling Policy; the Shift Manager creates a future week with two slots, assigns, opens availability and publishes; an Employee offers a slot and a coworker claims it; the Shift Manager rejects it) with the routes of `T-RULE-28`, `T-SCHED-36` to `T-SCHED-39` and `T-HANDOFF-28` to `T-HANDOFF-33`; (2) the Shift Manager opens `/staff/audit` and sees `SCHEDULE_PUBLISHED` and `HANDOFF_REJECTED` with Display Names, newest first, no policy entry and no policy option in the Action list; (3) `page_size=1` in the URL, the keyboard moves to page 2, the filter `action=HANDOFF_REJECTED` shows one row; (4) the HR Admin logs in, sees `SCHEDULING_POLICY_UPDATED` with old and new values and filters by it; (5) a `From` date in the future shows the empty state and Reset restores the list; (6) the table body has no button or link that edits or deletes, and an Employee opening `/staff/audit` is sent to the Employee home route. Keyboard only. Each title starts with the REQ ID.
    - Design: Testing Strategy (Journey), Screen SCR-25.
    - Depends on: T-AUDIT-28, T-AUDIT-37, T-PLAT-50, T-AUTH-27, T-RULE-28, T-SCHED-39, T-HANDOFF-33.
    - Done when: the Playwright tests `REQ-AUDIT-07.2 the Shift Manager sees publication and rejection entries and no policy entry`, `REQ-AUDIT-08.2 the Shift Manager action list has no policy option`, `REQ-AUDIT-09.1 actors and users inside the details are shown by Display Name`, `REQ-AUDIT-11.7 the newest entry is first`, `REQ-AUDIT-10.2 filtering by HANDOFF_REJECTED shows one row`, `REQ-AUDIT-07.1 the HR Admin sees the policy update with old and new values`, `REQ-AUDIT-10.2 the HR Admin filters by SCHEDULING_POLICY_UPDATED`, `REQ-AUDIT-10.8 a future From date shows the empty state and Reset restores the list`, `REQ-AUDIT-05.1 the table body has no edit or delete control`, `REQ-AUDIT-07.1 an Employee is sent to the Employee home route`, `NFR-ACC-01.1 the whole journey runs with the keyboard only` and `NFR-ACC-01.2 the audit view step of the keyboard journey completes from login to the final check` pass in Chromium.
    - _Requirements: REQ-AUDIT-07.1, REQ-AUDIT-07.2, REQ-AUDIT-08.2, REQ-AUDIT-09.1, REQ-AUDIT-10.2, REQ-AUDIT-11.7, NFR-ACC-01.1, NFR-ACC-01.2_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1", "2.4", "3.1", "3.2", "10.5"] },
  { "id": 1, "tasks": ["1.2", "2.2", "2.3", "2.5", "3.3", "4.1", "7.1"] },
  { "id": 2, "tasks": ["3.4", "4.2", "5.1", "9.2"] },
  { "id": 3, "tasks": ["5.2", "7.2"] },
  { "id": 4, "tasks": ["5.3", "5.4", "6.1", "7.3", "7.4"] },
  { "id": 5, "tasks": ["6.2", "7.5", "8.1", "10.1"] },
  { "id": 6, "tasks": ["6.3", "8.2", "10.2"] },
  { "id": 7, "tasks": ["6.4", "6.5", "8.3", "9.1", "9.3", "10.3"] },
  { "id": 8, "tasks": ["10.4"] },
  { "id": 9, "tasks": ["11.1"] }
]
}
```

## Coverage: requirement to tasks

| Requirement | Task IDs (`T-AUDIT-nn`) |
| --- | --- |
| REQ-AUDIT-01.1 | 12, 15, 20 |
| REQ-AUDIT-01.2 | 12, 14, 15 |
| REQ-AUDIT-01.3 | 04, 15, 20 |
| REQ-AUDIT-01.4 | 04, 15, 20 |
| REQ-AUDIT-01.5 | 03, 07, 14, 20 |
| REQ-AUDIT-01.6 | 08, 09, 10, 15, 35 |
| REQ-AUDIT-01.7 | 03, 07, 14 |
| REQ-AUDIT-01.8 | 03, 07, 14 |
| REQ-AUDIT-01.9 | 01, 12, 15 |
| REQ-AUDIT-02.1 | 18, 20 |
| REQ-AUDIT-02.2 | 18, 20, 26 |
| REQ-AUDIT-02.3 | 18, 20, 26 |
| REQ-AUDIT-02.4 | 19, 20 |
| REQ-AUDIT-02.5 | 19, 20 |
| REQ-AUDIT-02.6 | 19, 20 |
| REQ-AUDIT-02.7 | 19, 20, 26 |
| REQ-AUDIT-02.8 | 19, 20 |
| REQ-AUDIT-02.9 | 18, 20 |
| REQ-AUDIT-02.10 | 04, 21 |
| REQ-AUDIT-02.11 | 26, 28 |
| REQ-AUDIT-02.12 | 03, 04, 07, 14 |
| REQ-AUDIT-03.1 | 21 |
| REQ-AUDIT-03.2 | 16, 22 |
| REQ-AUDIT-03.3 | 21, 26 |
| REQ-AUDIT-04.1 | 15, 16, 22 |
| REQ-AUDIT-04.2 | 16, 22 |
| REQ-AUDIT-04.3 | 14, 16, 22 |
| REQ-AUDIT-04.4 | 18, 19, 20, 22, 26 |
| REQ-AUDIT-05.1 | 12, 29, 31, 36 |
| REQ-AUDIT-05.2 | 12, 29, 31 |
| REQ-AUDIT-05.3 | 29 |
| REQ-AUDIT-05.4 | 29 |
| REQ-AUDIT-05.5 | 29 |
| REQ-AUDIT-05.6 | 33 |
| REQ-AUDIT-05.7 | 02, 31, 32 |
| REQ-AUDIT-05.8 | 29 |
| REQ-AUDIT-06.1 | 08, 09, 10, 11, 17 |
| REQ-AUDIT-06.2 | 33 |
| REQ-AUDIT-06.3 | 11, 17, 25 |
| REQ-AUDIT-06.4 | 38 |
| REQ-AUDIT-07.1 | 24, 28, 39 |
| REQ-AUDIT-07.2 | 24, 28, 39 |
| REQ-AUDIT-07.3 | 05, 28, 30 |
| REQ-AUDIT-07.4 | 28 |
| REQ-AUDIT-07.5 | 28 |
| REQ-AUDIT-07.6 | 24, 28 |
| REQ-AUDIT-07.7 | 29 |
| REQ-AUDIT-07.8 | 29 |
| REQ-AUDIT-08.1 | 05, 24 |
| REQ-AUDIT-08.2 | 05, 24, 36, 39 |
| REQ-AUDIT-08.3 | 05, 24 |
| REQ-AUDIT-08.4 | 13, 24 |
| REQ-AUDIT-08.5 | 05, 24 |
| REQ-AUDIT-09.1 | 25, 39 |
| REQ-AUDIT-09.2 | 25 |
| REQ-AUDIT-09.3 | 25, 35 |
| REQ-AUDIT-09.4 | 25 |
| REQ-AUDIT-09.5 | 25, 35 |
| REQ-AUDIT-09.6 | 25, 35 |
| REQ-AUDIT-09.7 | 25 |
| REQ-AUDIT-10.1 | 24, 27, 34, 36 |
| REQ-AUDIT-10.2 | 24, 27, 34, 36, 39 |
| REQ-AUDIT-10.3 | 24, 27, 34, 36 |
| REQ-AUDIT-10.4 | 24, 27 |
| REQ-AUDIT-10.5 | 24, 27 |
| REQ-AUDIT-10.6 | 23, 37 |
| REQ-AUDIT-10.7 | 23 |
| REQ-AUDIT-10.8 | 24, 27 |
| REQ-AUDIT-10.9 | 23, 36 |
| REQ-AUDIT-10.10 | 23 |
| REQ-AUDIT-10.11 | 23 |
| REQ-AUDIT-10.12 | 06 |
| REQ-AUDIT-10.13 | 06, 27 |
| REQ-AUDIT-10.14 | 06, 27 |
| REQ-AUDIT-11.1 | 23, 34, 37 |
| REQ-AUDIT-11.2 | 24, 27 |
| REQ-AUDIT-11.3 | 23 |
| REQ-AUDIT-11.4 | 23 |
| REQ-AUDIT-11.5 | 23 |
| REQ-AUDIT-11.6 | 23 |
| REQ-AUDIT-11.7 | 13, 27, 39 |
| REQ-AUDIT-11.8 | 24, 27 |
| REQ-AUDIT-11.9 | 23, 34 |
| REQ-AUDIT-11.10 | 13, 27, 37 |
| REQ-AUDIT-11.11 | 24 |
| REQ-AUDIT-11.12 | 24, 27, 37 |
| REQ-AUDIT-11.13 | 23 |
| REQ-AUDIT-11.14 | 13, 27 |
| REQ-AUDIT-12.1 | 28 |
| REQ-AUDIT-12.2 | 28 |
| REQ-AUDIT-12.3 | 28, 37 |
| NFR-AUD-01.1 | 20 |
| NFR-AUD-01.2 | 07, 20 |
| NFR-AUD-01.3 | 30 |
| NFR-AUD-01.4 | 21 |
| NFR-AUD-02.1 | 16, 22 |
| NFR-AUD-02.2 | 16, 22 |
| NFR-AUD-02.3 | 22 |
| NFR-AUD-03.1 | 29 |
| NFR-AUD-03.2 | 32, 33 |
| NFR-AUD-03.3 | 01, 02, 12, 31 |
| NFR-AUD-03.4 | 32 |
| NFR-PRIV-02.1 | 17, 25 |
| NFR-PRIV-05.4 | 28, 30 |
| NFR-ACC-01.1 | 36, 37, 39 |
| NFR-ACC-01.2 | 39 |
| NFR-ACC-02.1 | 36, 38 |
