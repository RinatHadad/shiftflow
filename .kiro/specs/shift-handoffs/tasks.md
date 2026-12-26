Version: 1.5

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-14 | `ViolationList` is now `T-SCHED-56` (weekly-schedule tasks v1.5): decision 3 and `T-HANDOFF-40`. | Cross-spec dependency check for docs/task-plan.md found a cycle: `T-SCHED-48` (which built `ViolationList`) depended on `OverrideDialog` (`T-OVER-31`), and `T-OVER-31` depended on `T-SCHED-48` for `ViolationList`. |
| 2026-12-14 | `T-HANDOFF-34` also tags NFR-CONC-01.2 (scenario registry entries); `T-HANDOFF-29` also tags NFR-PRIV-05.3 (H3 returns no identity of the Offering Employee). | Cross-spec check after the last tasks file: platform requirement NFR-CONC-01.2 and NFR-PRIV-05.3 was tested but appeared in no `_Requirements` tag of any tasks file. |
| 2026-12-14 | `T-HANDOFF-37` and `T-HANDOFF-39` render the holiday flag with the shared `HolidayFlag` component of `T-HOL-36` and depend on it. | public-holidays tasks review. |
| 2026-12-14 | Review of v1.0 accepted: H1 locks the slot through `T-SCHED-30` (now written in design v1.6 4.1 and weekly-schedule design v1.7 2.5a); approval split into `T-HANDOFF-13` and `T-HANDOFF-14`; named stubs for emergency-override, audit-log and public-holidays; frontend file names follow the `pages/<area>/` and `components/` pattern of weekly-schedule tasks. | Review of v1.0. |
| 2026-12-14 | Initial implementation plan for the `shift-handoffs` specification: 45 sub-tasks, `T-HANDOFF-01` to `T-HANDOFF-45`. | Tasks phase of `shift-handoffs` (requirements v1.2, design v1.5 (v1.6 since the review), platform design v1.10, platform tasks v1.3, rule-engine tasks v1.1, auth-and-roles tasks v1.1, weekly-schedule tasks v1.1). |

# Implementation Plan: Controlled One-Way Shift Handoffs

## Overview

This plan builds the `HANDOFF` domain: the ORM class of `handoff_offers`, the pure state machine and expiry instant in `domain/handoff.py`, the repository, the audience DTOs, the settle step for expiry, the services (create, claim, approve, reject, cancel), the three hooks and the two settle functions provided to other specs, the views per audience, the lock tests L07 to L10 and L12, the routes H1 to H10, the screens SCR-12, SCR-13 and SCR-23, the offer button on SCR-10, and the end-to-end journeys. It builds on the foundation tasks `T-PLAT-01` to `T-PLAT-54` (`.kiro/specs/platform/tasks.md`), on `T-RULE-01` to `T-RULE-42` (`.kiro/specs/rule-engine/tasks.md`), on `T-AUTH-01` to `T-AUTH-33` (`.kiro/specs/auth-and-roles/tasks.md`) and on `T-SCHED-01` to `T-SCHED-55` (`.kiro/specs/weekly-schedule/tasks.md`), and does not repeat them.

Reading guide:

- The task ID in square brackets (`T-HANDOFF-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_handoff_05_2_...`, `test_nfr_conc_01_1_...`), as in platform design 13.5. `vitest` and Playwright titles start with the ID. The docstring first line of each Python test lists the IDs.
- "Design" names sections of `.kiro/specs/shift-handoffs/design.md`. Where a task cites a platform section it says "platform design". The levels of the Testing Strategy are named in quotation marks, for example "Integration, locks".
- Every service method takes `actor: Actor` (`T-AUTH-06`), reads `clock.now()` once at its start and passes `now` to `domain/` (design 2.1).
- The unit "SB" (service base) used in "Depends on" means: `T-PLAT-12` (errors), `T-PLAT-14` (`UnitOfWork`), `T-PLAT-15` (lock helpers and probe), `T-PLAT-16` (`CheckPipeline`), `T-PLAT-40` (`FakeClock`), `T-PLAT-42` (database fixture and factories), `T-AUTH-06` (`Actor`), `T-AUTH-08` (`UserDirectory.display_names`) and `audit-log: AuditWriter`.

Decisions that apply to the whole plan:

1. **Links for other specs.** `weekly-schedule/tasks.md` names these items of this spec:
   - `shift-handoffs: handoff_service.settle_offers` = `T-HANDOFF-08`.
   - `shift-handoffs: handoff_service.lock_active_offer_for_slot` = `T-HANDOFF-17`.
   - `shift-handoffs: handoff_service.cancel_for_assignment_change` = `T-HANDOFF-18`.
   - `shift-handoffs: handoff_service.create_offer (H1)` = `T-HANDOFF-11` (service) and `T-HANDOFF-28` (route).

   Functions used by `audit-log` (Audit View, design 7.3): `handoff_service.settle_all_due_offers` = `T-HANDOFF-10`; `handoff_service.settle_offer` = `T-HANDOFF-09`. The screens and components that other specs wait for are `T-HANDOFF-42` (the offer button on SCR-10) and `T-HANDOFF-37`, `T-HANDOFF-38`, `T-HANDOFF-39` (SCR-12, SCR-13, SCR-23).
2. **Hooks in specs whose `tasks.md` does not exist yet** are named, not numbered (design 2.5, 2.6, 5.4, 10): `audit-log: AuditWriter`; `audit-log: HandoffApprovedDetails, HandoffRejectedDetails, HandoffCancelledDetails and HandoffExpiredDetails` (`schemas/audit_details.py`); `emergency-override: override_service.decide`; `emergency-override: override_service.apply`; `emergency-override: CoveredAction.APPROVE_HANDOFF and OverrideTarget`; `emergency-override: OverrideOutcome`; `emergency-override: OverrideRequest`; `emergency-override: OverrideDialog`; `public-holidays: holiday_service.holiday_dates`. Tests of this spec use stubs of these hooks until the owning spec has built them. The stubs follow the signatures of design 2.6 exactly and are kept under `backend/tests/support/`.
3. **Functions of other specs that this plan calls** are cited by task ID: `validation_service.validate_claimant` = `T-RULE-17`; `assignment_service.lock_slot_for_handoff` = `T-SCHED-30`; `assignment_service.transfer_by_handoff` = `T-SCHED-31`; `lifecycle_service.settle_schedule` = `T-SCHED-12`; `ViolationList` = `T-SCHED-56`; the assignment change `assignment_service.change` with the three calls to this spec = `T-SCHED-23`; route S7 = `T-SCHED-38`; the schedule reads used to see a transfer = `T-SCHED-16`.
4. **No migration, table, column, route, role, environment variable, dependency or error code is added.** The table and its constraints come from `T-PLAT-27`; the enum `HandoffStatus` from `T-PLAT-10`; `Page`, `Items`, `PageQuery` and `EmptyBody` from `T-PLAT-13`; `JobRoleRead` from `T-RULE-16`; the routes H1 to H10 are those of platform design 6.4 and the error classes those of platform design 3.6. `CancellationSource` is defined in `domain/handoff.py` (design 2.2).
5. **Lock tests run at service level** with separate sessions and the `after_lock` probe (`T-PLAT-15`, `T-PLAT-47`), ten requests, 20 repetitions. The runs with four worker processes and the scenario registry entries are in `T-HANDOFF-34`, after the routes exist.
6. **Check order.** Every route test checks `401`, `403` (System Role or CSRF), `404`, `403` (visibility), `409`, `422` in the order of `structure.md`; the matrix over all routes is `T-HANDOFF-35`.
7. **Boundary cases.** Use the approved tables in `requirements.md` and design 7.1 as the test baseline. Apply the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) to one second before, at and after the offered shift starts. Compare each proposal with its requirement before adding tests. See the [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md).
8. **`settle_offers` is called only in S7** of weekly-schedule (design 7.3, weekly-schedule design v1.6). This plan calls `settle_schedule` before H1 and H7 to H10 and never in H2 to H6.
9. **No test reaches the network.** The clock is `FakeClock`, holiday data comes from the stub of decision 2, and the offline guard of `T-PLAT-41` is active.

## Tasks

- [ ] 1. ORM model

  - [ ] 1.1 [T-HANDOFF-01] ORM class `HandoffOffer`
    - Build: `backend/app/models/handoff_offer.py` (`HandoffOffer`) with all columns, constraint names and index names of platform design 5.3 and 4.3 (design 2.7): `uq_handoff_offers_active_slot`, the `CHECK` on `status`, the three `CHECK` on `claimant_id`, the `CHECK` on `rejection_reason`, the `CHECK` on `cancellation_source`, and the indexes `ix_handoff_offers_status`, `ix_handoff_offers_offering_employee_id`, `ix_handoff_offers_claimant_id`. No logic and no new migration.
    - Design: 2.4 (`models/`), 2.7.
    - Depends on: T-PLAT-10, T-PLAT-27, T-PLAT-42, T-AUTH-01, T-SCHED-01.
    - Done when: integration tests pass through the application role: `test_req_handoff_17_1_status_check_lists_exactly_the_six_handoff_states`, `test_req_handoff_03_4_a_terminal_offer_does_not_block_a_new_offer_for_the_same_slot`, `test_req_handoff_05_5_claimant_equal_to_the_offering_employee_is_refused_by_the_check`, `test_req_handoff_05_5_an_open_offer_with_a_claimant_and_a_claimed_offer_without_one_are_refused`, `test_req_handoff_12_1_rejection_reason_of_500_characters_is_stored_and_only_with_status_rejected`, `test_req_handoff_18_10_cancellation_source_is_set_if_and_only_if_status_is_cancelled`, `test_req_handoff_18_2_a_cancelled_or_expired_offer_keeps_its_claimant`, `test_req_handoff_17_1_orm_columns_equal_migrated_columns_of_handoff_offers`.
    - _Requirements: REQ-HANDOFF-03.4, REQ-HANDOFF-05.5, REQ-HANDOFF-12.1, REQ-HANDOFF-17.1, REQ-HANDOFF-18.2, REQ-HANDOFF-18.10_

- [ ] 2. Domain: state machine, expiry instant, viewer relation and reason rules

  - [ ] 2.1 [T-HANDOFF-02] `domain/handoff.py`: enums, constants and the state machine
    - Build: `backend/app/domain/handoff.py` (part 1): `CancellationSource` (`EMPLOYEE`, `SYSTEM`), `HandoffAction` (`CLAIM`, `APPROVE`, `REJECT`, `CANCEL`, `SYSTEM_CANCEL`, `EXPIRE`), `ViewerRelation` (`OFFERING`, `CLAIMANT`, `ELIGIBLE_OPEN`, `NONE`), `MAX_REASON_LENGTH = 500`, `ACTIVE_STATUSES`, `TERMINAL_STATUSES`, `TRANSITIONS` (the nine entries of design 3.1), `is_active`, `is_terminal`, `next_status`. Standard library and `domain/enums.py` only; no clock call.
    - Design: 2.2, 3.1, 3.2.
    - Depends on: T-PLAT-10.
    - Done when: unit tests in `backend/tests/unit/domain/test_handoff_state_machine.py` pass: `test_req_handoff_17_2_all_36_status_action_pairs_match_the_nine_transitions`, `test_req_handoff_17_2_next_status_is_none_for_every_terminal_status_and_every_action`, `test_req_handoff_17_3_no_transition_has_open_as_target`, `test_req_handoff_17_5_open_is_the_target_of_no_action_so_only_creation_sets_it`, `test_req_handoff_17_4_the_action_enum_has_no_claimant_withdraw_member`, `test_req_handoff_03_4_active_statuses_are_open_and_claimed_and_terminal_statuses_are_the_other_four`, `test_req_handoff_15_6_expire_is_allowed_only_from_open_and_claimed_so_never_twice`, `test_req_handoff_17_1_property_2_no_status_action_sequence_reaches_open_or_leaves_a_terminal_status`, `test_nfr_rel_03_2_handoff_module_imports_no_core_module_and_no_clock_call`.
    - _Requirements: REQ-HANDOFF-03.4, REQ-HANDOFF-15.6, REQ-HANDOFF-17.1, REQ-HANDOFF-17.2, REQ-HANDOFF-17.3, REQ-HANDOFF-17.4, REQ-HANDOFF-17.5, NFR-REL-03.2_

  - [ ] 2.2 [T-HANDOFF-03] `domain/handoff.py`: the expiry instant
    - Build: extend `backend/app/domain/handoff.py`: `can_offer(*, slot_start, now)` (`slot_start > now`) and `is_due_for_expiry(*, status, slot_start, now)` (active and `slot_start <= now`). Both take `now` as an argument and read no clock; the due test has no schedule input (design 7.4).
    - Design: 2.2, 7.1, 7.4.
    - Depends on: T-HANDOFF-02, T-PLAT-40.
    - Done when: unit tests with `instants_around` of the fake clock pass (shift start S, grid of design 7.1): `test_req_handoff_02_2_can_offer_is_true_one_second_before_the_start`, `test_req_handoff_02_2_can_offer_is_false_exactly_at_the_start`, `test_req_handoff_02_2_can_offer_is_false_one_second_after_the_start`, `test_req_handoff_15_2_open_and_claimed_are_not_due_one_second_before_the_start`, `test_req_handoff_15_1_open_and_claimed_are_due_exactly_at_the_start`, `test_req_handoff_15_1_open_and_claimed_are_due_one_second_after_the_start`, `test_req_handoff_15_1_terminal_statuses_are_never_due`, `test_req_handoff_15_1_property_5_due_is_true_if_and_only_if_active_and_start_not_later_than_now`, `test_req_handoff_15_7_expiry_functions_take_now_as_an_argument_and_use_no_timer`, `test_nfr_rel_03_3_expiry_one_second_before_at_and_after_the_start_for_a_midnight_crossing_slot`.
    - _Requirements: REQ-HANDOFF-02.2, REQ-HANDOFF-15.1, REQ-HANDOFF-15.2, REQ-HANDOFF-15.7, NFR-REL-03.3_

  - [ ] 2.3 [T-HANDOFF-04] `domain/handoff.py`: viewer relation and rejection reason rules
    - Build: extend `backend/app/domain/handoff.py`: `viewer_relation(*, viewer_id, offering_employee_id, claimant_id, status, viewer_holds_role)` (`OFFERING` first, then `CLAIMANT`, then `ELIGIBLE_OPEN` only for status `OPEN` and a held Job Role, else `NONE`), `normalize_reason(raw)` (trim; empty becomes `None`) and `reason_too_long(reason)` (more than 500 characters after trimming).
    - Design: 2.2, 4.3, 6.1.
    - Depends on: T-HANDOFF-02.
    - Done when: unit tests pass: `test_req_handoff_04_3_viewer_without_the_job_role_and_not_a_party_gets_none_in_every_status`, `test_req_handoff_04_4_an_eligible_viewer_gets_none_for_a_claimed_offer_and_for_each_terminal_status`, `test_req_handoff_04_3_an_eligible_viewer_of_an_open_offer_gets_eligible_open`, `test_req_handoff_18_5_offering_and_claimant_relations_win_over_the_job_role_in_every_status`, `test_req_handoff_04_3_viewer_relation_is_exhaustive_over_all_combinations_of_party_status_and_role`, `test_req_handoff_12_2_normalize_reason_returns_none_for_none`, `test_req_handoff_12_4_a_reason_of_only_whitespace_becomes_none`, `test_req_handoff_12_3_a_reason_of_501_characters_is_too_long_and_500_is_not`, `test_req_handoff_12_1_a_reason_of_500_characters_followed_by_spaces_is_accepted_after_trimming`, `test_req_handoff_12_1_the_reason_is_stored_trimmed_and_not_otherwise_changed`.
    - _Requirements: REQ-HANDOFF-04.3, REQ-HANDOFF-04.4, REQ-HANDOFF-12.1, REQ-HANDOFF-12.2, REQ-HANDOFF-12.3, REQ-HANDOFF-12.4, REQ-HANDOFF-18.5_

- [ ] 3. Repository

  - [ ] 3.1 [T-HANDOFF-05] `handoff_repository`: reads, the offer row and list queries
    - Build: `backend/app/repositories/handoff_repository.py` (part 1): the frozen dataclass `OfferRow` (offer columns, `weekly_schedule_id`, slot start and end, assigned Employee, required Job Role id, name and `is_active`, schedule status), `get`, `find_active_for_slot`, `employee_holds_job_role` (no `is_active` filter on the Job Role), `list_open_for` (status `OPEN`, Job Role held, Offering Employee not the actor, order `slot_start`, `id`), `list_by_offering`, `list_by_claimant`, `list_page(status, weekly_schedule_id, page, page_size) -> tuple[list[OfferRow], int]` (order `created_at` descending, `id`), `due_active_ids(now)` and `due_active_for_slot(slot_id, now)`. Every method takes the `Session`, never commits, uses parameterized queries.
    - Design: 2.4 (repository row), 4.3, 8.3.
    - Depends on: T-HANDOFF-01, T-HANDOFF-02, T-SCHED-06, T-SCHED-07.
    - Done when: integration tests pass: `test_req_handoff_04_1_list_open_for_returns_only_open_offers_of_a_held_job_role`, `test_req_handoff_04_1_list_open_for_excludes_the_actors_own_offers`, `test_req_handoff_06_2_employee_holds_job_role_counts_a_deactivated_job_role_the_employee_still_holds`, `test_req_handoff_03_1_find_active_for_slot_returns_the_open_or_claimed_offer_and_none_for_a_terminal_one`, `test_req_handoff_18_1_list_by_offering_returns_every_status_in_created_at_order`, `test_req_handoff_18_2_list_by_claimant_returns_cancelled_and_expired_offers_that_kept_their_claimant`, `test_req_handoff_18_4_lists_return_rejected_cancelled_and_expired_offers`, `test_req_handoff_19_1_list_page_combines_status_and_schedule_filters_with_and_and_returns_the_total`, `test_req_handoff_19_1_list_page_with_an_unknown_schedule_id_returns_an_empty_page_and_total_zero`, `test_req_handoff_15_3_due_active_ids_returns_every_due_offer_across_pages_and_schedules`, `test_req_handoff_15_2_due_active_for_slot_ignores_an_offer_with_a_later_start`, `test_req_handoff_04_1_queries_use_bound_parameters_and_return_no_orm_object`.
    - _Requirements: REQ-HANDOFF-03.1, REQ-HANDOFF-04.1, REQ-HANDOFF-06.2, REQ-HANDOFF-15.2, REQ-HANDOFF-15.3, REQ-HANDOFF-18.1, REQ-HANDOFF-18.2, REQ-HANDOFF-18.4, REQ-HANDOFF-19.1_

  - [ ] 3.2 [T-HANDOFF-06] `handoff_repository`: locks and conditional writes
    - Build: extend `backend/app/repositories/handoff_repository.py`: `lock_for_update(offer_id)` (`CONTESTED`, `NOWAIT`), `lock_for_settle(offer_id)` (`SETTLE`, `FOR UPDATE`, blocking), `lock_active_for_slot(slot_id) -> UUID | None` (`CONTESTED`), `insert(slot_id, offering_employee_id, now)`, `mark_claimed(offer_id, claimant_id)` (`WHERE id = :id AND status = 'OPEN'`), `mark_resolved(offer_id, *, new_status, expected, now, reviewed_by_id, rejection_reason, cancellation_source)` (`WHERE id = :id AND status IN (...)`). A row count of 0 is returned to the caller as a failed condition. The lock helpers come from `repositories/base.py` (`T-PLAT-15`); every lock call goes through `after_lock`.
    - Design: 2.4 (repository row), 4.2, 11.
    - Depends on: T-HANDOFF-05, T-PLAT-15.
    - Done when: integration tests with two sessions pass: `test_req_handoff_05_2_lock_for_update_in_a_second_session_fails_at_once_with_55p03_mapped_to_conflict`, `test_req_handoff_15_6_lock_for_settle_waits_for_the_holder_and_then_reads_the_new_status`, `test_req_handoff_22_2_lock_active_for_slot_returns_the_id_and_none_without_an_active_offer`, `test_req_handoff_22_2_lock_active_for_slot_in_a_second_session_fails_with_conflict`, `test_req_handoff_03_2_second_insert_for_one_slot_violates_the_active_slot_index_and_maps_to_conflict`, `test_req_handoff_05_5_mark_claimed_on_a_claimed_offer_updates_zero_rows`, `test_req_handoff_17_2_mark_resolved_on_a_terminal_offer_updates_zero_rows`, `test_req_handoff_12_1_mark_resolved_stores_reason_reviewer_and_resolved_at_for_rejected`, `test_req_handoff_18_10_mark_resolved_stores_the_cancellation_source_only_for_cancelled`, `test_nfr_conc_01_1_repository_methods_never_commit_so_a_rollback_undoes_every_write`, `test_nfr_conc_01_1_every_lock_call_goes_through_after_lock`.
    - _Requirements: REQ-HANDOFF-03.2, REQ-HANDOFF-05.2, REQ-HANDOFF-05.5, REQ-HANDOFF-12.1, REQ-HANDOFF-15.6, REQ-HANDOFF-17.2, REQ-HANDOFF-18.10, REQ-HANDOFF-22.2, NFR-CONC-01.1_

- [ ] 4. DTOs and audience mappers

  - [ ] 4.1 [T-HANDOFF-07] Request and response DTOs, audience mappers and the `HandoffService` skeleton
    - Build: `backend/app/schemas/handoff.py` with the DTOs of design 9.1 (`HandoffCreateRequest`, `ApproveRequest`, `RejectRequest` with `MAX_REASON_LENGTH`, `OfferListQuery`, `EmptyQuery`, `HandoffSlotRead`, `UserRefRead`, `OpenHandoffOfferRead`, `HandoffOfferParticipantRead`, `HandoffOfferStaffRead`, `ApproveResult`), all `extra="forbid"` and strict; `backend/app/services/handoff_service.py` with the class `HandoffService` (its dependencies as in platform design 2.4: clock, `UnitOfWork`, `HandoffRepository`, `UserDirectory`, `AuditWriter`, `holiday_service`), and the private mapper functions from `OfferRow` to the three audience DTOs (Display Names read at response time through `UserDirectory.display_names`, holiday flag through `holiday_service.holiday_dates`). `OpenHandoffOfferRead` has no field that can carry the Offering Employee (no id, no name, no `created_at`).
    - Design: 2.3, 2.4 (schemas row), 8.1, 9.1.
    - Depends on: T-HANDOFF-02, T-HANDOFF-04, T-HANDOFF-05, T-PLAT-13, T-AUTH-08, T-RULE-16, `public-holidays: holiday_service.holiday_dates`.
    - Done when: unit tests pass: `test_req_handoff_04_7_open_dto_has_no_field_for_the_offering_employee_and_no_created_at`, `test_req_handoff_04_2_open_dto_carries_start_end_required_job_role_and_status`, `test_req_handoff_04_7_serialized_open_dto_contains_neither_the_offering_employee_id_nor_name`, `test_req_handoff_18_7_participant_dto_of_the_offering_employee_carries_the_claimants_display_name`, `test_req_handoff_18_8_participant_dto_of_the_claimant_carries_the_offering_employees_display_name`, `test_req_handoff_18_7_other_party_display_name_is_null_while_no_claimant_exists`, `test_req_handoff_18_9_rejection_reason_is_returned_only_for_a_rejected_offer`, `test_req_handoff_18_10_cancellation_source_is_returned_for_a_cancelled_offer_and_null_otherwise`, `test_req_handoff_19_1_staff_dto_carries_both_user_ids_and_display_names_and_the_reviewer_id`, `test_req_handoff_04_6_no_dto_has_a_contact_detail_or_working_hours_field`, `test_req_handoff_21_2_create_request_rejects_offering_employee_id_and_every_unknown_field`, `test_req_handoff_12_3_reject_request_rejects_a_non_string_reason_and_an_override_field`, `test_req_handoff_04_1_empty_query_rejects_any_query_parameter`, `test_nfr_priv_05_2_no_handoff_dto_has_an_email_or_password_hash_field`.
    - _Requirements: REQ-HANDOFF-04.1, REQ-HANDOFF-04.2, REQ-HANDOFF-04.6, REQ-HANDOFF-04.7, REQ-HANDOFF-12.3, REQ-HANDOFF-18.7, REQ-HANDOFF-18.8, REQ-HANDOFF-18.9, REQ-HANDOFF-18.10, REQ-HANDOFF-19.1, REQ-HANDOFF-21.2, NFR-PRIV-05.2_

- [ ] 5. Expiry: the settle step (lock L12)

  - [ ] 5.1 [T-HANDOFF-08] `handoff_service.settle_offers` and the shared settle step
    - Build: extend `backend/app/services/handoff_service.py`: the private `_settle_one(offer_id)` of design 7.2 (read without a lock, return when not due and open no transaction; otherwise a transaction with `lock_for_settle`, re-read, new `now`, evaluate again; if still due `mark_resolved(EXPIRED, expected={OPEN, CLAIMED}, resolved_at=now)` and `AuditWriter.record(actor SYSTEM, HANDOFF_EXPIRED, timestamp=now)` with the ids and `previous_status` and `shift_start_time`; a violation of `uq_audit_once_per_entity` counts as "already settled"; a failed audit insert rolls back the step) and the hook `settle_offers(*, slot_id)` that settles the active offer of one slot. The assignment is never touched.
    - Design: 2.5 (`settle_offers` row), 7.2, 10.
    - Depends on: T-HANDOFF-03, T-HANDOFF-05, T-HANDOFF-06, T-HANDOFF-07, SB, `audit-log: HandoffExpiredDetails`.
    - Done when: integration tests with `FakeClock` pass: `test_req_handoff_15_1_an_open_offer_is_expired_at_the_shift_start_with_actor_system`, `test_req_handoff_15_1_a_claimed_offer_is_expired_at_the_shift_start`, `test_req_handoff_15_2_an_open_offer_one_second_before_the_start_stays_open_and_opens_no_transaction`, `test_req_handoff_15_6_settling_twice_writes_one_handoff_expired_entry`, `test_req_handoff_20_8_a_uq_audit_once_per_entity_violation_is_treated_as_already_settled`, `test_req_handoff_20_11_the_entry_timestamp_and_resolved_at_are_the_evaluation_time_and_details_hold_the_shift_start_time`, `test_req_handoff_20_5_the_entry_has_action_handoff_expired_entity_handoff_offer_and_actor_system`, `test_req_handoff_20_6_the_entry_details_hold_user_ids_and_slot_ids_only`, `test_req_handoff_15_5_expiry_keeps_the_offering_employee_assigned_and_the_claimant_recorded`, `test_req_handoff_20_12_a_failing_audit_insert_rolls_back_the_expiry_and_ends_with_500`, `test_req_handoff_15_7_settle_offers_for_a_slot_without_an_active_offer_does_nothing`.
    - _Requirements: REQ-HANDOFF-15.1, REQ-HANDOFF-15.2, REQ-HANDOFF-15.5, REQ-HANDOFF-15.6, REQ-HANDOFF-15.7, REQ-HANDOFF-20.5, REQ-HANDOFF-20.6, REQ-HANDOFF-20.8, REQ-HANDOFF-20.11, REQ-HANDOFF-20.12_

  - [ ] 5.2 [T-HANDOFF-09] `handoff_service.settle_offer`
    - Build: extend `backend/app/services/handoff_service.py`: `settle_offer(*, offer_id)` that runs `_settle_one` for one offer. An unknown id is a no-op (the route answers `404` afterwards). Used by H6 to H10 and by the Audit View of `audit-log`.
    - Design: 2.3, 7.2, 7.3.
    - Depends on: T-HANDOFF-08.
    - Done when: integration tests with `FakeClock` pass, one for each row of the boundary table: `test_req_handoff_15_2_open_offer_read_one_second_before_the_start_is_still_open`, `test_req_handoff_15_1_open_offer_read_at_the_start_is_expired_with_one_handoff_expired_entry`, `test_req_handoff_15_1_claimed_offer_read_at_the_start_is_expired`, `test_req_handoff_15_1_offer_read_one_second_after_the_start_is_expired`, `test_req_handoff_15_6_open_offer_read_at_the_start_and_again_one_minute_later_has_one_entry`, `test_req_handoff_17_2_settling_a_terminal_offer_changes_nothing_and_writes_nothing`, `test_req_handoff_15_1_settling_an_unknown_offer_id_does_nothing`.
    - _Requirements: REQ-HANDOFF-15.1, REQ-HANDOFF-15.2, REQ-HANDOFF-15.6, REQ-HANDOFF-17.2_

  - [ ] 5.3 [T-HANDOFF-10] `handoff_service.settle_all_due_offers`
    - Build: extend `backend/app/services/handoff_service.py`: `settle_all_due_offers()` reads `due_active_ids(now)` (every active offer with `slot_start <= now`, not only one page) and runs `_settle_one` for each in its own transaction. Used first by H2 to H5 and by the Audit View (route U1) of `audit-log`, before it reads.
    - Design: 2.3, 7.3 (table, last paragraph), 16 (Open Question 4).
    - Depends on: T-HANDOFF-05, T-HANDOFF-08.
    - Done when: integration tests pass: `test_req_handoff_15_3_every_due_offer_is_expired_not_only_the_ones_of_one_page`, `test_req_handoff_15_3_offers_of_several_schedules_and_both_statuses_are_expired_in_one_call`, `test_req_handoff_15_6_a_second_call_writes_no_new_entry`, `test_req_handoff_15_2_offers_with_a_later_start_are_left_untouched`, `test_req_handoff_15_1_an_offer_of_a_completed_schedule_is_expired_by_the_next_call`, `test_req_handoff_20_5_each_expired_offer_has_exactly_one_system_entry_before_an_audit_read`, `test_req_handoff_20_12_a_failing_audit_insert_rolls_back_only_that_offer_and_the_call_ends_with_500`, `test_req_handoff_15_7_the_module_starts_no_timer_thread_or_scheduler`.
    - _Requirements: REQ-HANDOFF-15.1, REQ-HANDOFF-15.2, REQ-HANDOFF-15.3, REQ-HANDOFF-15.6, REQ-HANDOFF-15.7, REQ-HANDOFF-20.5, REQ-HANDOFF-20.12_

- [ ] 6. Services: creating and claiming

  - [ ] 6.1 [T-HANDOFF-11] `handoff_service.create_offer` (H1, lock L07)
    - Build: extend `backend/app/services/handoff_service.py`: `create_offer(*, actor, body)` by the seven steps of design 4.1 through `CheckPipeline`: `peek("shift_slot_id")`, `settle_schedule` and `settle_offers`, unknown slot `404`, `DRAFT` or not assigned `403` before the time check, main transaction with schedule `GUARD_SHARE` and slot `CONTESTED` (the slot lock and re-read go through `assignment_service.lock_slot_for_handoff`, the one function that locks a slot `CONTESTED` and returns it read after the lock; no other slot lock is added), checks repeated on the locked rows, state and time and active-offer `409`, `body.parse()`, insert `OPEN`. No audit entry; the assignment is unchanged.
    - Design: 4.1, 4.2, 9.2 (H1 row).
    - Depends on: T-HANDOFF-03, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-08, T-SCHED-07, T-SCHED-12, T-SCHED-30, SB.
    - Done when: integration tests with `FakeClock` pass: `test_req_handoff_01_1_assigned_employee_creates_an_open_offer_one_second_before_the_start`, `test_req_handoff_02_2_creation_at_the_start_gives_409_and_no_offer`, `test_req_handoff_02_2_creation_one_second_after_the_start_gives_409`, `test_req_handoff_01_1_creation_works_in_a_locked_schedule`, `test_req_handoff_01_2_the_offering_employee_stays_assigned_after_creation`, `test_req_handoff_02_1_slot_assigned_to_another_employee_gives_403_and_no_offer`, `test_req_handoff_02_1_unassigned_slot_gives_403`, `test_req_handoff_02_3_unknown_slot_gives_404`, `test_req_handoff_02_4_coworker_requesting_for_a_started_slot_gets_403_not_409`, `test_req_handoff_02_5_draft_schedule_gives_403`, `test_req_handoff_02_6_open_for_availability_and_completed_schedules_give_409`, `test_req_handoff_03_1_second_offer_for_a_slot_with_an_open_or_claimed_offer_gives_409_and_leaves_it_unchanged`, `test_req_handoff_03_3_new_offer_is_accepted_after_a_terminal_offer_for_a_future_slot`, `test_req_handoff_21_2_missing_or_malformed_shift_slot_id_gives_422`, `test_req_handoff_20_10_creation_writes_no_audit_entry`.
    - _Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-01.2, REQ-HANDOFF-02.1, REQ-HANDOFF-02.2, REQ-HANDOFF-02.3, REQ-HANDOFF-02.4, REQ-HANDOFF-02.5, REQ-HANDOFF-02.6, REQ-HANDOFF-03.1, REQ-HANDOFF-03.3, REQ-HANDOFF-20.10, REQ-HANDOFF-21.2_

  - [ ] 6.2 [T-HANDOFF-12] `handoff_service.claim` (H7, lock L08)
    - Build: extend `backend/app/services/handoff_service.py`: `claim(*, actor, offer_id, body)` by the six steps of design 4.4: `settle_offer` and `settle_schedule`, `404`, `403` for the Offering Employee and for a missing Job Role before the state check, main transaction with the offer `CONTESTED` (`NOWAIT`), re-read, `409` for status not `OPEN`, started slot or schedule not `PUBLISHED` or `LOCKED`, `EmptyBody`, `mark_claimed`. The claim checks the Job Role only: it never calls `validation_service`. No audit entry; the assignment stays with the Offering Employee.
    - Design: 4.3, 4.4, 9.2 (H7 row).
    - Depends on: T-HANDOFF-04, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-09, T-SCHED-12, SB.
    - Done when: integration tests with `FakeClock` pass: `test_req_handoff_05_1_eligible_coworker_claims_an_open_offer_and_the_claimant_is_recorded`, `test_req_handoff_05_1_claim_one_second_before_the_start_gives_claimed`, `test_req_handoff_15_4_claim_at_the_start_gives_409_and_the_offer_is_expired`, `test_req_handoff_16_2_claim_works_in_a_locked_schedule`, `test_req_handoff_05_4_claim_of_a_claimed_offer_gives_409_and_keeps_the_claimant`, `test_req_handoff_05_6_the_offering_employee_stays_assigned_after_the_claim`, `test_req_handoff_06_1_offering_employee_claiming_own_offer_gets_403_and_the_offer_is_unchanged`, `test_req_handoff_06_2_employee_without_the_job_role_gets_403`, `test_req_handoff_06_4_unknown_and_malformed_offer_ids_give_404`, `test_req_handoff_06_5_claimant_who_would_break_r3_can_still_claim_and_validation_service_is_not_called`, `test_req_handoff_06_6_claim_does_not_evaluate_r1_to_r4`, `test_req_handoff_17_1_claim_of_each_terminal_status_gives_409`, `test_req_handoff_21_5_employee_without_the_job_role_claiming_a_terminal_offer_gets_403_not_409`, `test_req_handoff_20_10_a_claim_writes_no_audit_entry`.
    - _Requirements: REQ-HANDOFF-05.1, REQ-HANDOFF-05.4, REQ-HANDOFF-05.6, REQ-HANDOFF-06.1, REQ-HANDOFF-06.2, REQ-HANDOFF-06.4, REQ-HANDOFF-06.5, REQ-HANDOFF-06.6, REQ-HANDOFF-15.4, REQ-HANDOFF-16.2, REQ-HANDOFF-17.1, REQ-HANDOFF-20.10, REQ-HANDOFF-21.5_

- [ ] 7. Services: approval (lock L09)

  - [ ] 7.1 [T-HANDOFF-13] `handoff_service.approve`: re-validation, transfer and audit
    - Build: extend `backend/app/services/handoff_service.py`: `approve(*, actor, offer_id, body)` by the steps 1 to 7, 9, 10 and 11 of design 5.2 for a request without an override: `settle_offer` and `settle_schedule`; `404`; unlocked status check `409`; L09 locks in order (schedule `GUARD_SHARE`, offering Employee and Claimant `GUARD_EXCLUSIVE` in ascending id, slot through `assignment_service.lock_slot_for_handoff`, offer `CONTESTED`); re-read; `409` for an inactive Claimant, a started slot or a slot no longer assigned to the Offering Employee; `validation_service.validate_claimant` once; `body.parse()` into `ApproveRequest`; with Violations `RuleViolationError` carrying all Violations; otherwise `assignment_service.transfer_by_handoff(via_override=False)`, `mark_resolved(APPROVED, expected={CLAIMED}, reviewed_by_id, resolved_at=now)` and `HANDOFF_APPROVED`, all in one transaction. The override step 8 is added by `T-HANDOFF-14`.
    - Design: 5.1, 5.2, 5.3, 9.2 (H8 row), 10.
    - Depends on: T-HANDOFF-03, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-09, T-RULE-17, T-SCHED-12, T-SCHED-16, T-SCHED-30, T-SCHED-31, SB, `audit-log: HandoffApprovedDetails`.
    - Done when: integration tests pass: `test_req_handoff_07_1_claimant_is_validated_for_r1_r2_r3_and_r4_at_approval`, `test_req_handoff_07_3_violations_give_422_rule_violation_with_all_violations_and_the_offer_stays_claimed`, `test_req_handoff_07_3_after_a_422_the_shift_assignment_is_unchanged_and_no_audit_entry_exists`, `test_req_handoff_07_2_policy_and_qualification_changed_after_the_claim_are_used_at_approval`, `test_req_handoff_07_5_claimant_assignments_changed_after_the_claim_cause_a_violation_that_gives_422`, `test_req_handoff_07_6_claimant_assignments_changed_after_the_claim_without_a_violation_are_approved`, `test_req_handoff_07_4_no_violation_approves_the_offer`, `test_req_handoff_08_1_approval_sets_approved_and_assigns_the_slot_to_the_claimant`, `test_req_handoff_08_2_a_failing_transfer_or_a_failing_audit_insert_commits_neither_change`, `test_req_handoff_08_3_approval_in_a_locked_schedule_needs_no_override`, `test_req_handoff_08_4_the_approved_slot_is_in_the_claimants_schedule_view`, `test_req_handoff_08_5_the_approved_slot_is_not_in_the_former_offering_employees_schedule_view`, `test_req_handoff_14_4_approval_does_not_call_cancel_for_assignment_change`, `test_req_handoff_07_7_inactive_claimant_gives_409_and_the_offer_stays_claimed`, `test_req_handoff_09_4_approval_of_a_started_slot_gives_409`, `test_req_handoff_10_3_approval_of_an_open_offer_gives_409`, `test_req_handoff_10_4_unknown_offer_gives_404`, `test_req_handoff_15_4_approval_one_second_after_the_start_gives_409_and_the_offer_is_expired`, `test_req_handoff_17_1_approval_of_a_terminal_offer_gives_409`, `test_req_handoff_20_1_approval_writes_handoff_approved_with_the_slot_offering_employee_and_claimant_ids`, `test_req_handoff_20_7_a_refused_approval_writes_no_handoff_approved_entry`.
    - _Requirements: REQ-HANDOFF-07.1, REQ-HANDOFF-07.2, REQ-HANDOFF-07.3, REQ-HANDOFF-07.4, REQ-HANDOFF-07.5, REQ-HANDOFF-07.6, REQ-HANDOFF-07.7, REQ-HANDOFF-08.1, REQ-HANDOFF-08.2, REQ-HANDOFF-08.3, REQ-HANDOFF-08.4, REQ-HANDOFF-08.5, REQ-HANDOFF-09.4, REQ-HANDOFF-10.3, REQ-HANDOFF-10.4, REQ-HANDOFF-14.4, REQ-HANDOFF-15.4, REQ-HANDOFF-17.1, REQ-HANDOFF-20.1, REQ-HANDOFF-20.7_

  - [ ] 7.2 [T-HANDOFF-14] `handoff_service.approve`: the Emergency Override hook
    - Build: extend `approve` in `backend/app/services/handoff_service.py` with step 8 of design 5.2 and the write of 5.3: `override_service.decide(actor, action=CoveredAction.APPROVE_HANDOFF, schedule_status, body, violations, target=OverrideTarget(slot, claimant, offer), now)` after the checks of step 6 (so `409 CONFLICT` comes before `OVERRIDE_MISMATCH`); outcome `NOT_REQUESTED` continues as in `T-HANDOFF-13`, `NORMAL_ACTION` approves with `override_applied: false`, `ACCEPTED` approves despite Violations with `via_override=True`; `override_service.apply` in the same transaction; `ApproveResult` with `override_applied` and `overridden_rule_codes`. A refusal by the hook raises and rolls back.
    - Design: 5.4, 2.6 (`override_service` rows), 9.1 (`ApproveResult`).
    - Depends on: T-HANDOFF-13, `emergency-override: override_service.decide`, `emergency-override: override_service.apply`, `emergency-override: CoveredAction.APPROVE_HANDOFF and OverrideTarget`, `emergency-override: OverrideOutcome`.
    - Done when: integration tests with the stub of the override hook pass: `test_req_handoff_09_1_approval_with_an_override_calls_decide_with_the_violations_and_the_target`, `test_req_handoff_09_2_an_accepted_override_approves_despite_violations_and_sets_assigned_via_override`, `test_req_handoff_09_2_an_accepted_override_returns_override_applied_true_and_the_rule_codes`, `test_req_handoff_09_2_an_override_with_no_violation_is_a_normal_approval_with_override_applied_false`, `test_req_handoff_09_3_a_hook_refusal_keeps_the_offer_claimed_and_the_assignment_unchanged`, `test_req_handoff_09_3_an_override_mismatch_gives_409_with_the_current_violations_and_saves_nothing`, `test_req_handoff_09_4_approval_with_an_override_for_a_started_slot_gives_409_before_the_override_is_decided`, `test_req_handoff_07_7_inactive_claimant_with_an_override_gives_409`, `test_req_handoff_09_1_conflict_409_comes_before_override_mismatch_when_both_apply`, `test_req_handoff_08_2_apply_and_the_approval_commit_together_or_not_at_all`, `test_req_handoff_09_2_an_override_sent_to_an_approval_without_violation_is_not_recorded_as_an_override`.
    - _Requirements: REQ-HANDOFF-07.7, REQ-HANDOFF-08.2, REQ-HANDOFF-09.1, REQ-HANDOFF-09.2, REQ-HANDOFF-09.3, REQ-HANDOFF-09.4_

- [ ] 8. Services: rejection and cancellation (lock L10)

  - [ ] 8.1 [T-HANDOFF-15] `handoff_service.reject` (H9, lock L10)
    - Build: extend `backend/app/services/handoff_service.py`: `reject(*, actor, offer_id, body)` by design 6.1: `settle_offer`, `settle_schedule`, `404`, main transaction with the offer `CONTESTED`, re-read, status not `CLAIMED` gives `409`, `body.parse()` into `RejectRequest`, `normalize_reason`, `reason_too_long` gives `422 VALIDATION_ERROR` with the field `reason`, `mark_resolved(REJECTED, reviewed_by_id, rejection_reason, resolved_at=now)`, `HANDOFF_REJECTED` with the reason in `details`. The Offering Employee stays assigned.
    - Design: 6.1, 9.2 (H9 row), 10.
    - Depends on: T-HANDOFF-04, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-09, T-SCHED-12, SB, `audit-log: HandoffRejectedDetails`.
    - Done when: integration tests pass: `test_req_handoff_11_1_rejection_sets_rejected_and_keeps_the_offering_employee_assigned`, `test_req_handoff_11_3_rejection_of_an_open_offer_gives_409`, `test_req_handoff_11_4_unknown_offer_gives_404`, `test_req_handoff_12_1_a_reason_of_500_characters_is_stored`, `test_req_handoff_12_3_a_reason_of_501_characters_gives_422_validation_error_and_the_offer_stays_claimed`, `test_req_handoff_12_2_rejection_without_a_reason_is_accepted_and_stores_null`, `test_req_handoff_12_4_a_reason_of_only_whitespace_is_stored_as_null`, `test_req_handoff_12_1_a_reason_of_500_characters_with_trailing_spaces_is_accepted`, `test_req_handoff_20_2_rejection_writes_handoff_rejected_with_the_three_ids`, `test_req_handoff_20_9_the_reason_is_stored_in_the_entry_details_when_given_and_null_otherwise`, `test_req_handoff_20_7_a_refused_rejection_writes_no_entry`, `test_req_handoff_15_4_rejection_of_an_expired_offer_gives_409`, `test_req_handoff_17_1_rejection_of_a_terminal_offer_gives_409`, `test_req_handoff_11_1_an_override_field_in_the_body_gives_422`.
    - _Requirements: REQ-HANDOFF-11.1, REQ-HANDOFF-11.3, REQ-HANDOFF-11.4, REQ-HANDOFF-12.1, REQ-HANDOFF-12.2, REQ-HANDOFF-12.3, REQ-HANDOFF-12.4, REQ-HANDOFF-15.4, REQ-HANDOFF-17.1, REQ-HANDOFF-20.2, REQ-HANDOFF-20.7, REQ-HANDOFF-20.9_

  - [ ] 8.2 [T-HANDOFF-16] `handoff_service.cancel` (H10, lock L10)
    - Build: extend `backend/app/services/handoff_service.py`: `cancel(*, actor, offer_id, body)` by design 6.2: `settle_offer`, `settle_schedule`, `404`, `403` when the actor is not the Offering Employee (this includes the Claimant), main transaction with the offer `CONTESTED`, status not `OPEN` or `CLAIMED` gives `409`, `EmptyBody`, `mark_resolved(CANCELLED, cancellation_source=EMPLOYEE, resolved_at=now)`, `HANDOFF_CANCELLED` with the Offering Employee as `actor`, `previous_status` and `cancellation_source`. Allowed in `LOCKED`. The assignment is unchanged.
    - Design: 6.2, 9.2 (H10 row), 10.
    - Depends on: T-HANDOFF-04, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-09, T-SCHED-12, SB, `audit-log: HandoffCancelledDetails`.
    - Done when: integration tests pass: `test_req_handoff_13_1_the_offering_employee_cancels_an_open_offer`, `test_req_handoff_13_1_the_offering_employee_cancels_a_claimed_offer_and_stays_assigned`, `test_req_handoff_13_2_the_claimant_cancelling_gets_403_and_the_offer_is_unchanged`, `test_req_handoff_13_2_another_employee_cancelling_gets_403`, `test_req_handoff_17_4_the_claimant_has_no_way_to_withdraw_so_the_offer_stays_claimed`, `test_req_handoff_13_4_unknown_offer_gives_404`, `test_req_handoff_16_3_cancellation_works_in_a_locked_schedule`, `test_req_handoff_17_1_cancellation_of_a_terminal_offer_gives_409`, `test_req_handoff_15_4_cancellation_at_the_start_gives_409_and_the_offer_is_expired`, `test_req_handoff_18_10_the_cancelled_offer_reports_the_source_employee`, `test_req_handoff_20_3_cancellation_writes_handoff_cancelled_with_the_offering_employee_as_actor_and_source_employee`, `test_req_handoff_20_7_a_refused_cancellation_writes_no_entry`, `test_req_handoff_03_3_a_new_offer_is_accepted_after_the_cancellation`.
    - _Requirements: REQ-HANDOFF-03.3, REQ-HANDOFF-13.1, REQ-HANDOFF-13.2, REQ-HANDOFF-13.4, REQ-HANDOFF-15.4, REQ-HANDOFF-16.3, REQ-HANDOFF-17.1, REQ-HANDOFF-17.4, REQ-HANDOFF-18.10, REQ-HANDOFF-20.3, REQ-HANDOFF-20.7_

- [ ] 9. Functions provided to `weekly-schedule` and `audit-log`

  - [ ] 9.1 [T-HANDOFF-17] `handoff_service.lock_active_offer_for_slot`
    - Build: extend `backend/app/services/handoff_service.py`: `lock_active_offer_for_slot(session, slot_id) -> UUID | None` with the signature of weekly-schedule design 2.5, through `handoff_repository.lock_active_for_slot` (`CONTESTED`, `NOWAIT`, lock L05). It runs in the caller's transaction and returns `None` when the slot has no active offer. A lock held by another transaction raises `55P03`, mapped to `409 CONFLICT`.
    - Design: 2.5 (`lock_active_offer_for_slot` row), 6.3, 11.
    - Depends on: T-HANDOFF-06, SB.
    - Done when: integration tests pass: `test_req_handoff_14_1_returns_the_id_of_the_open_offer_of_the_slot`, `test_req_handoff_14_1_returns_the_id_of_the_claimed_offer_of_the_slot`, `test_req_handoff_14_2_returns_none_for_a_slot_without_an_active_offer_and_for_a_terminal_offer`, `test_req_handoff_22_2_an_offer_locked_by_another_transaction_gives_409_conflict_at_once`, `test_req_handoff_22_2_the_lock_is_held_until_the_callers_transaction_ends_and_released_on_rollback`, `test_req_handoff_14_1_the_function_changes_no_row_and_writes_no_audit_entry`, `test_nfr_conc_01_1_the_lock_call_goes_through_after_lock`.
    - _Requirements: REQ-HANDOFF-14.1, REQ-HANDOFF-14.2, REQ-HANDOFF-22.2, NFR-CONC-01.1_

  - [ ] 9.2 [T-HANDOFF-18] `handoff_service.cancel_for_assignment_change`
    - Build: extend `backend/app/services/handoff_service.py`: `cancel_for_assignment_change(session, *, offer_id, now) -> None` with the signature of weekly-schedule design 2.5: sets the locked offer to `CANCELLED` with `cancellation_source = SYSTEM` and `resolved_at = now`, and writes `HANDOFF_CANCELLED` with `actor SYSTEM`, `previous_status` and `cancellation_source: "SYSTEM"` in the caller's transaction. It does not touch the assignment and takes no lock (the caller holds it). An offer that is not active raises `ConflictError`.
    - Design: 2.5 (`cancel_for_assignment_change` row), 6.3, 10.
    - Depends on: T-HANDOFF-02, T-HANDOFF-06, T-HANDOFF-07, SB, `audit-log: HandoffCancelledDetails`.
    - Done when: integration tests pass: `test_req_handoff_14_1_an_open_offer_becomes_cancelled_with_source_system`, `test_req_handoff_14_1_a_claimed_offer_becomes_cancelled_and_keeps_its_claimant`, `test_req_handoff_14_5_the_function_does_not_change_the_shift_assignment`, `test_req_handoff_20_4_the_entry_has_action_handoff_cancelled_actor_system_and_the_given_now_as_timestamp`, `test_req_handoff_20_4_the_entry_details_hold_ids_previous_status_and_source_system`, `test_req_handoff_14_6_a_failing_audit_insert_rolls_back_the_cancellation_with_the_callers_transaction`, `test_req_handoff_14_6_a_rollback_of_the_caller_leaves_the_offer_active`, `test_req_handoff_14_2_a_terminal_offer_raises_conflict_error_and_changes_nothing`, `test_req_handoff_20_12_no_entry_is_written_when_the_change_fails`.
    - _Requirements: REQ-HANDOFF-14.1, REQ-HANDOFF-14.2, REQ-HANDOFF-14.5, REQ-HANDOFF-14.6, REQ-HANDOFF-20.4, REQ-HANDOFF-20.12_

  - [ ] 9.3 [T-HANDOFF-19] Hooks through S7 and the contract with `weekly-schedule` and `audit-log`
    - Build: replace the stub `handoff_service` of `T-SCHED-23` by the real service in `backend/tests/integration/test_handoff_hooks.py`; no production code. A signature test compares `settle_offers`, `lock_active_offer_for_slot` and `cancel_for_assignment_change` with weekly-schedule design 2.5, and `settle_offer` and `settle_all_due_offers` with the calls of the Audit View (design 7.3).
    - Design: 2.5, 6.3, 7.3, "Integration, hooks called by weekly-schedule".
    - Depends on: T-HANDOFF-08, T-HANDOFF-09, T-HANDOFF-10, T-HANDOFF-17, T-HANDOFF-18, T-SCHED-23, T-SCHED-38.
    - Done when: integration tests through S7 pass: `test_req_handoff_14_1_changing_the_employee_in_published_cancels_the_open_offer_with_actor_system`, `test_req_handoff_14_1_removing_the_employee_in_published_cancels_the_claimed_offer`, `test_req_handoff_14_2_an_accepted_override_in_locked_cancels_the_active_offer`, `test_req_handoff_14_5_the_managers_new_assignment_stays_after_the_cancellation`, `test_req_handoff_14_6_the_offer_the_assignment_and_the_audit_entries_commit_together`, `test_req_handoff_14_7_the_same_employee_keeps_the_offer_and_no_entry_is_written`, `test_req_handoff_14_3_a_rejected_s7_request_leaves_the_offer_in_its_state`, `test_req_handoff_22_2_s7_against_an_offer_lock_held_by_another_action_gives_409_and_the_assignment_is_unchanged`, `test_req_handoff_15_1_s7_on_a_started_slot_settles_the_offer_first_in_its_own_transaction`, `test_req_handoff_14_1_the_hook_signatures_equal_weekly_schedule_design_2_5`, `test_req_handoff_15_3_settle_all_due_offers_run_before_an_audit_read_leaves_no_due_entry_missing`.
    - _Requirements: REQ-HANDOFF-14.1, REQ-HANDOFF-14.2, REQ-HANDOFF-14.3, REQ-HANDOFF-14.5, REQ-HANDOFF-14.6, REQ-HANDOFF-14.7, REQ-HANDOFF-15.1, REQ-HANDOFF-15.3, REQ-HANDOFF-22.2_

- [ ] 10. Services: views per audience

  - [ ] 10.1 [T-HANDOFF-20] `handoff_service.list_open`, `list_mine` and `list_claims` (H3, H4, H5)
    - Build: extend `backend/app/services/handoff_service.py`: `list_open(*, actor, query)` (`EmptyQuery`, `settle_all_due_offers` first, `list_open_for(actor.id)`, `OpenHandoffOfferRead` with holiday flag), `list_mine` and `list_claims` (`PageQuery`, `settle_all_due_offers` first, `list_by_offering` and `list_by_claimant`, `HandoffOfferParticipantRead` with `my_role` and the other party's Display Name once a Claimant exists). The actor id comes from the session only.
    - Design: 4.3, 7.3, 8.1, 8.2, 8.3, 9.2 (H3 to H5 rows).
    - Depends on: T-HANDOFF-05, T-HANDOFF-07, T-HANDOFF-10, SB.
    - Done when: integration tests pass: `test_req_handoff_04_1_list_open_returns_only_open_offers_of_held_job_roles_of_other_employees`, `test_req_handoff_04_7_the_serialized_list_holds_neither_the_offering_employees_id_nor_name`, `test_req_handoff_15_3_due_offers_are_expired_before_the_list_is_built`, `test_req_handoff_18_1_list_mine_returns_every_own_offer_with_state_and_slot_data`, `test_req_handoff_18_2_list_claims_returns_every_offer_the_employee_claimed`, `test_req_handoff_18_4_lists_include_rejected_cancelled_and_expired_offers`, `test_req_handoff_18_3_the_next_response_shows_the_new_state_after_each_change`, `test_req_handoff_18_5_no_list_returns_an_offer_of_another_employee_except_the_open_ones_of_04_1`, `test_req_handoff_18_7_the_offering_employee_sees_the_claimants_display_name_after_a_claim`, `test_req_handoff_18_8_the_claimant_sees_the_offering_employees_display_name`, `test_req_handoff_18_9_a_rejected_offer_shows_its_reason_to_both_parties`, `test_req_handoff_18_10_a_cancelled_offer_shows_whether_the_employee_or_system_cancelled_it`, `test_req_handoff_04_1_an_employee_without_a_held_job_role_gets_an_empty_list`.
    - _Requirements: REQ-HANDOFF-04.1, REQ-HANDOFF-04.7, REQ-HANDOFF-15.3, REQ-HANDOFF-18.1, REQ-HANDOFF-18.2, REQ-HANDOFF-18.3, REQ-HANDOFF-18.4, REQ-HANDOFF-18.5, REQ-HANDOFF-18.7, REQ-HANDOFF-18.8, REQ-HANDOFF-18.9, REQ-HANDOFF-18.10_

  - [ ] 10.2 [T-HANDOFF-21] `handoff_service.list_all` and `get_offer` (H2, H6)
    - Build: extend `backend/app/services/handoff_service.py`: `list_all(*, actor, query)` (`OfferListQuery`, `settle_all_due_offers`, `list_page`, `HandoffOfferStaffRead` with both parties' ids and Display Names) and `get_offer(*, actor, offer_id)` (`settle_offer`, `404`, then the audience from `viewer_relation` for an Employee: open DTO for `ELIGIBLE_OPEN`, participant DTO for `OFFERING` and `CLAIMANT` in any state, `403` for `NONE`; staff DTO for a Shift Manager and an HR Admin). The union return type stays inside `services/`.
    - Design: 4.3, 8.1, 8.2, 8.3, 9.2 (H2 and H6 rows).
    - Depends on: T-HANDOFF-04, T-HANDOFF-05, T-HANDOFF-07, T-HANDOFF-09, T-HANDOFF-10, SB.
    - Done when: integration tests pass: `test_req_handoff_19_1_shift_manager_list_returns_offers_in_every_state_with_both_user_ids`, `test_req_handoff_19_2_hr_admin_gets_the_same_content_as_the_shift_manager`, `test_req_handoff_19_1_status_and_schedule_filters_combine_with_and_and_order_is_created_at_descending`, `test_req_handoff_19_1_an_unknown_schedule_id_returns_an_empty_page`, `test_req_handoff_04_2_get_offer_gives_an_eligible_coworker_the_open_dto_of_an_open_offer`, `test_req_handoff_04_3_get_offer_gives_403_to_an_employee_without_the_job_role`, `test_req_handoff_04_4_get_offer_gives_403_to_an_eligible_coworker_for_a_claimed_or_terminal_offer`, `test_req_handoff_04_5_get_offer_gives_404_for_an_unknown_and_for_a_malformed_id`, `test_req_handoff_18_5_get_offer_gives_the_offering_employee_and_the_claimant_the_participant_dto_in_every_state`, `test_req_handoff_18_7_and_18_8_each_party_sees_the_other_partys_display_name_once_claimed`, `test_req_handoff_15_1_get_offer_expires_a_due_offer_before_it_answers`, `test_req_handoff_15_3_list_all_expires_every_due_offer_before_it_counts_the_total`.
    - _Requirements: REQ-HANDOFF-04.2, REQ-HANDOFF-04.3, REQ-HANDOFF-04.4, REQ-HANDOFF-04.5, REQ-HANDOFF-15.1, REQ-HANDOFF-15.3, REQ-HANDOFF-18.5, REQ-HANDOFF-18.7, REQ-HANDOFF-18.8, REQ-HANDOFF-19.1, REQ-HANDOFF-19.2_

- [ ] 11. Service integration tests: locks, competing actions, expiry, sequences and audit

  - [ ] 11.1 [T-HANDOFF-22] Locks L07 and L08: creation and claim
    - Build: `backend/tests/integration/test_handoff_create_claim_locks.py` with the probe and `T-PLAT-47`: ten concurrent creations, creation against a Shift Manager assignment change (S7 through `T-SCHED-23`), ten concurrent claims, claim against cancellation. The weekly-schedule side of the creation race is `T-SCHED-35`; this task checks the outcome for the offer.
    - Design: 4.2, 4.4, 11, "Integration, locks".
    - Depends on: T-HANDOFF-11, T-HANDOFF-12, T-HANDOFF-16, T-SCHED-23, T-PLAT-47.
    - Done when: integration tests with 10 requests and 20 repetitions pass: `test_req_handoff_03_2_ten_concurrent_creations_give_one_201_and_nine_409`, `test_req_handoff_05_2_ten_concurrent_claims_give_one_200_and_nine_409_conflict`, `test_req_handoff_05_3_the_recorded_claimant_is_the_employee_whose_claim_succeeded`, `test_req_handoff_05_5_the_offer_holds_exactly_one_claimant_after_the_race`, `test_req_handoff_22_1_claim_against_cancellation_gives_one_winner_and_one_409`, `test_req_handoff_22_1_creation_after_an_assignment_change_commits_gives_403`, `test_req_handoff_22_1_creation_that_commits_first_is_cancelled_by_the_assignment_change`, `test_req_handoff_22_3_the_final_state_equals_the_state_of_the_winner_alone`, `test_nfr_conc_01_1_exactly_one_winner_in_every_repetition`, `test_nfr_conc_01_3_final_offer_assignment_and_audit_rows_equal_those_of_the_winner_alone`, `test_nfr_conc_01_4_losers_write_nothing`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-HANDOFF-03.2, REQ-HANDOFF-05.2, REQ-HANDOFF-05.3, REQ-HANDOFF-05.5, REQ-HANDOFF-22.1, REQ-HANDOFF-22.3, NFR-CONC-01.1, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 11.2 [T-HANDOFF-23] Lock L09: approval against every competing action
    - Build: `backend/tests/integration/test_handoff_approve_locks.py`: approval against rejection, cancellation by the Offering Employee, expiry at the shift start, a Shift Manager assignment change, and a second approval; claim against approval as a pair that cannot overlap. Uses the stubs of the override hook of `T-HANDOFF-14`.
    - Design: 5.2, 11 (rows "Approve vs reject", "Approve vs expiry", "Claim, reject or approve vs assignment change", "Claim vs approve"), "Integration, locks".
    - Depends on: T-HANDOFF-14, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-18, T-PLAT-47.
    - Done when: integration tests with 10 requests and 20 repetitions pass: `test_req_handoff_22_1_approval_against_rejection_gives_one_winner_and_one_409`, `test_req_handoff_22_1_approval_against_cancellation_gives_one_winner_and_one_409`, `test_req_handoff_22_1_ten_concurrent_approvals_give_one_200_and_nine_409`, `test_req_handoff_15_4_approval_against_expiry_at_the_start_gives_409_and_an_expired_offer`, `test_req_handoff_22_2_approval_against_an_assignment_change_gives_one_winner_and_one_409`, `test_req_handoff_22_1_claim_and_approval_cannot_overlap_because_they_need_different_states`, `test_req_handoff_08_2_the_losing_approval_leaves_the_assignment_and_the_offer_of_the_winner`, `test_req_handoff_22_3_the_final_state_equals_the_state_of_the_committed_action`, `test_nfr_conc_01_3_final_state_equals_the_state_the_winner_alone_produces`, `test_nfr_conc_01_4_losers_write_no_audit_entry_cancellation_or_assignment_change`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-HANDOFF-08.2, REQ-HANDOFF-15.4, REQ-HANDOFF-22.1, REQ-HANDOFF-22.2, REQ-HANDOFF-22.3, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 11.3 [T-HANDOFF-24] Lock L10: rejection and cancellation against competing actions
    - Build: `backend/tests/integration/test_handoff_reject_cancel_locks.py`: rejection against cancellation, rejection against a claim (the offer is `OPEN` at the start of the race), cancellation against a Shift Manager assignment change in both lock orders, rejection against an assignment change.
    - Design: 6.1, 6.2, 6.3, 11 (rows "Claim vs cancel", "Cancel vs assignment change", "Claim, reject or approve vs assignment change"), "Integration, locks".
    - Depends on: T-HANDOFF-12, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-18, T-HANDOFF-19, T-PLAT-47.
    - Done when: integration tests with 10 requests and 20 repetitions pass: `test_req_handoff_22_1_rejection_against_cancellation_gives_one_winner_and_one_409`, `test_req_handoff_22_1_rejection_against_a_claim_on_an_open_offer_gives_409_for_the_rejection`, `test_req_handoff_22_2_cancellation_that_holds_the_offer_lock_makes_the_assignment_change_give_409`, `test_req_handoff_22_1_an_assignment_change_that_holds_both_locks_makes_the_cancellation_give_409`, `test_req_handoff_22_2_rejection_against_an_assignment_change_gives_one_winner_and_one_409`, `test_req_handoff_14_6_the_losing_assignment_change_leaves_the_assignment_unchanged_and_the_offer_in_its_state`, `test_req_handoff_14_3_a_refused_assignment_change_keeps_the_offer`, `test_req_handoff_22_3_the_final_state_equals_the_state_of_the_committed_action`, `test_nfr_conc_01_1_exactly_one_winner_in_every_repetition`, `test_nfr_conc_01_4_losers_write_nothing`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-HANDOFF-14.3, REQ-HANDOFF-14.6, REQ-HANDOFF-22.1, REQ-HANDOFF-22.2, REQ-HANDOFF-22.3, NFR-CONC-01.1, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 11.4 [T-HANDOFF-25] Lock L12: expiry against reads and actions
    - Build: `backend/tests/integration/test_handoff_expiry_locks.py` with the probe: two concurrent reads of one due offer, claim against expiry, cancellation against expiry and approval against expiry at the shift start.
    - Design: 7.2, 11 (rows "Approve vs expiry", "Claim vs expiry, cancel vs expiry"), "Integration, locks".
    - Depends on: T-HANDOFF-10, T-HANDOFF-12, T-HANDOFF-13, T-HANDOFF-16, T-PLAT-47.
    - Done when: integration tests with 10 requests and 20 repetitions pass: `test_req_handoff_15_6_two_concurrent_reads_of_a_due_offer_write_one_handoff_expired_entry`, `test_req_handoff_20_8_ten_concurrent_reads_leave_exactly_one_entry_for_the_offer`, `test_req_handoff_15_4_claim_against_expiry_gives_409_and_an_expired_offer`, `test_req_handoff_15_4_cancellation_against_expiry_gives_409_and_an_expired_offer`, `test_req_handoff_22_1_approval_that_judged_a_time_before_the_start_and_holds_the_lock_first_wins_and_the_expiry_is_a_no_op`, `test_req_handoff_15_6_a_waiting_settle_re_reads_the_new_status_and_writes_nothing`, `test_req_handoff_22_3_the_final_state_is_the_state_of_the_committed_action`, `test_nfr_conc_01_3_final_state_equals_the_state_the_winner_alone_produces`, `test_nfr_conc_01_4_losers_write_no_audit_entry`, `test_nfr_conc_01_5_no_5xx_or_unhandled_error_in_20_repetitions`.
    - _Requirements: REQ-HANDOFF-15.4, REQ-HANDOFF-15.6, REQ-HANDOFF-20.8, REQ-HANDOFF-22.1, REQ-HANDOFF-22.3, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 11.5 [T-HANDOFF-26] Expiry on read, schedule locking and action sequences
    - Build: `backend/tests/integration/test_handoff_lifecycle.py`: the offers survive `settle_schedule` from `PUBLISHED` to `LOCKED`; claim, cancel and approval in `LOCKED`; expiry on read for H2 to H6 service calls in both states; a refused request that caused an expiry keeps it; a sequence test over create, claim, approve, reject, cancel, expiry and assignment change on one slot.
    - Design: 3.3, 7.3, 7.4, "Integration, expiry and lock", Property 1, Property 2, Property 6.
    - Depends on: T-HANDOFF-12, T-HANDOFF-13, T-HANDOFF-16, T-HANDOFF-20, T-HANDOFF-21, T-SCHED-12.
    - Done when: integration tests pass: `test_req_handoff_16_1_an_open_and_a_claimed_offer_keep_their_state_when_the_schedule_moves_from_published_to_locked`, `test_req_handoff_16_2_a_claim_in_the_locked_schedule_succeeds`, `test_req_handoff_16_3_a_cancellation_in_the_locked_schedule_succeeds`, `test_req_handoff_08_3_an_approval_in_the_locked_schedule_needs_no_override`, `test_req_handoff_15_3_expiry_runs_on_read_for_list_and_detail_in_open_and_claimed_state`, `test_req_handoff_15_4_a_refused_request_that_caused_an_expiry_keeps_the_expiry`, `test_req_handoff_15_5_expiry_never_changes_the_assignment`, `test_req_handoff_15_7_no_expiry_happens_without_a_request`, `test_req_handoff_03_4_property_1_after_every_step_of_a_sequence_the_slot_has_at_most_one_active_offer`, `test_req_handoff_17_2_property_2_no_request_changes_a_terminal_offer`, `test_req_handoff_05_6_property_6_an_active_offer_implies_the_slot_is_assigned_to_the_offering_employee`, `test_req_handoff_08_1_property_6_after_approval_the_slot_is_assigned_to_the_claimant`, `test_req_handoff_11_1_property_6_after_rejection_cancellation_and_expiry_the_assignment_is_as_before`.
    - _Requirements: REQ-HANDOFF-03.4, REQ-HANDOFF-05.6, REQ-HANDOFF-08.1, REQ-HANDOFF-08.3, REQ-HANDOFF-11.1, REQ-HANDOFF-15.3, REQ-HANDOFF-15.4, REQ-HANDOFF-15.5, REQ-HANDOFF-15.7, REQ-HANDOFF-16.1, REQ-HANDOFF-16.2, REQ-HANDOFF-16.3, REQ-HANDOFF-17.2_

  - [ ] 11.6 [T-HANDOFF-27] Audit entries and atomicity of the four handoff actions
    - Build: `backend/tests/integration/test_handoff_audit.py` with the fault injection of `T-PLAT-48`: each of `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED` (Employee and SYSTEM) and `HANDOFF_EXPIRED` writes the fields of design 10; a failing audit insert and a failing change for each of the four actions.
    - Design: 10, 5.3, Property 3, Property 4, "Integration, audit".
    - Depends on: T-HANDOFF-08, T-HANDOFF-13, T-HANDOFF-14, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-18, T-PLAT-48.
    - Done when: integration tests pass: `test_req_handoff_20_1_approval_writes_one_entry_with_actor_the_manager_the_offer_as_entity_and_three_ids`, `test_req_handoff_20_2_rejection_writes_one_entry_with_the_three_ids_and_the_reason`, `test_req_handoff_20_3_cancellation_by_the_employee_writes_one_entry_with_actor_the_employee`, `test_req_handoff_20_4_system_cancellation_writes_one_entry_with_actor_system`, `test_req_handoff_20_5_expiry_writes_one_entry_with_actor_system`, `test_req_handoff_20_6_every_entry_holds_user_ids_only_and_no_name_or_email`, `test_req_handoff_20_7_a_refused_approval_rejection_or_cancellation_writes_no_entry`, `test_req_handoff_20_8_settling_twice_writes_one_expiry_entry`, `test_req_handoff_20_10_creation_and_claim_write_no_entry`, `test_req_handoff_20_11_the_expiry_entry_timestamp_is_the_evaluation_time_and_details_hold_the_shift_start`, `test_req_handoff_20_12_a_failing_audit_insert_leaves_the_change_unsaved_for_each_of_the_four_actions`, `test_req_handoff_08_2_a_failing_change_leaves_no_entry_for_each_of_the_four_actions`, `test_req_handoff_14_6_a_failing_audit_insert_in_the_system_cancellation_rolls_back_the_assignment_change`, `test_nfr_aud_02_1_a_failing_audit_insert_ends_with_500_internal_error_and_nothing_saved`, `test_nfr_aud_02_2_a_failing_change_leaves_no_audit_entry`, `test_req_handoff_20_1_property_3_each_terminal_transition_writes_exactly_one_entry`.
    - _Requirements: REQ-HANDOFF-08.2, REQ-HANDOFF-14.6, REQ-HANDOFF-20.1, REQ-HANDOFF-20.2, REQ-HANDOFF-20.3, REQ-HANDOFF-20.4, REQ-HANDOFF-20.5, REQ-HANDOFF-20.6, REQ-HANDOFF-20.7, REQ-HANDOFF-20.8, REQ-HANDOFF-20.10, REQ-HANDOFF-20.11, REQ-HANDOFF-20.12, NFR-AUD-02.1, NFR-AUD-02.2_

- [ ] 12. API routes H1 to H10

  - [ ] 12.1 [T-HANDOFF-28] Routes H1 and H10: create and cancel an offer
    - Build: `backend/app/api/handoff_offers.py` (router, registered in `main.py` through the registration point of `T-PLAT-23`): `POST /api/v1/handoff-offers` (H1, `201` `HandoffOfferParticipantRead`) and `POST /api/v1/handoff-offers/{offer_id}/cancel` (H10, `200` `HandoffOfferParticipantRead`), roles as in platform design 6.5, one service call per route, path id as `str`, inputs as `DeferredBody`.
    - Design: 2.4 (API row), 9.2 (H1 and H10 rows).
    - Depends on: T-HANDOFF-11, T-HANDOFF-16, T-PLAT-19, T-PLAT-23.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_01_1_h1_returns_201_with_the_participant_dto_and_status_open`, `test_req_handoff_01_3_h1_for_a_shift_manager_and_for_an_hr_admin_gives_403_and_creates_no_offer`, `test_req_handoff_02_1_h1_for_a_slot_of_another_employee_gives_403_forbidden`, `test_req_handoff_02_2_h1_at_the_start_gives_409_conflict`, `test_req_handoff_02_3_h1_for_an_unknown_slot_gives_404_not_found`, `test_req_handoff_02_5_h1_for_a_draft_schedule_gives_403`, `test_req_handoff_02_6_h1_for_open_for_availability_and_completed_schedules_gives_409`, `test_req_handoff_03_1_h1_for_a_slot_with_an_active_offer_gives_409`, `test_req_handoff_21_2_h1_with_offering_employee_id_or_a_role_field_gives_422_validation_error`, `test_req_handoff_21_6_h1_error_bodies_use_the_codes_forbidden_not_found_conflict_and_validation_error`, `test_req_handoff_13_1_h10_returns_200_with_status_cancelled`, `test_req_handoff_13_2_h10_for_the_claimant_gives_403`, `test_req_handoff_13_3_h10_for_a_shift_manager_and_an_hr_admin_gives_403`, `test_req_handoff_13_4_h10_for_an_unknown_and_a_malformed_id_gives_404`, `test_req_handoff_17_1_h10_for_a_terminal_offer_gives_409`.
    - _Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-01.3, REQ-HANDOFF-02.1, REQ-HANDOFF-02.2, REQ-HANDOFF-02.3, REQ-HANDOFF-02.5, REQ-HANDOFF-02.6, REQ-HANDOFF-03.1, REQ-HANDOFF-13.1, REQ-HANDOFF-13.2, REQ-HANDOFF-13.3, REQ-HANDOFF-13.4, REQ-HANDOFF-17.1, REQ-HANDOFF-21.2, REQ-HANDOFF-21.6_

  - [ ] 12.2 [T-HANDOFF-29] Routes H2, H3, H4 and H5: lists
    - Build: extend `backend/app/api/handoff_offers.py`: `GET /api/v1/handoff-offers` (H2, `Page[HandoffOfferStaffRead]`), `GET /api/v1/handoff-offers/open` (H3, `Items[OpenHandoffOfferRead]`), `GET /api/v1/handoff-offers/mine` (H4) and `GET /api/v1/handoff-offers/claims` (H5) (`Page[HandoffOfferParticipantRead]`). The static paths `/open`, `/mine` and `/claims` are registered before `/{offer_id}` (platform design 6.4 notes). Inputs as `DeferredQuery`.
    - Design: 2.4 (API row), 8.3, 9.2 (H2 to H5 rows).
    - Depends on: T-HANDOFF-20, T-HANDOFF-21, T-HANDOFF-28.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_04_1_h3_returns_only_the_open_offers_of_the_actors_job_roles`, `test_req_handoff_04_7_h3_body_has_no_offering_employee_id_or_name`, `test_req_handoff_04_1_h3_with_any_query_parameter_gives_422`, `test_req_handoff_18_1_h4_returns_every_own_offer_in_every_state_with_paging`, `test_req_handoff_18_2_h5_returns_every_claimed_offer_with_paging`, `test_req_handoff_18_4_h4_and_h5_include_rejected_cancelled_and_expired_offers`, `test_req_handoff_19_1_h2_for_a_shift_manager_returns_both_user_ids_and_every_state`, `test_req_handoff_19_2_h2_for_an_hr_admin_returns_the_same_content`, `test_req_handoff_19_1_h2_with_an_unknown_status_a_malformed_schedule_id_or_bad_paging_gives_422`, `test_req_handoff_15_3_h2_to_h5_expire_due_offers_before_answering`, `test_req_handoff_21_6_the_static_paths_open_mine_and_claims_are_not_taken_as_an_offer_id`, `test_req_handoff_21_1_h2_to_h5_answer_401_403_by_role_and_carry_cache_control_no_store`.
    - _Requirements: REQ-HANDOFF-04.1, REQ-HANDOFF-04.7, REQ-HANDOFF-15.3, REQ-HANDOFF-18.1, REQ-HANDOFF-18.2, REQ-HANDOFF-18.4, REQ-HANDOFF-19.1, REQ-HANDOFF-19.2, REQ-HANDOFF-21.1, REQ-HANDOFF-21.6, NFR-PRIV-05.3_

  - [ ] 12.3 [T-HANDOFF-30] Route H6: one offer in the DTO of the audience
    - Build: extend `backend/app/api/handoff_offers.py`: `GET /api/v1/handoff-offers/{offer_id}` (H6) without a `response_model`, returning the audience DTO as `JSONResponse` and listing `OpenHandoffOfferRead`, `HandoffOfferParticipantRead` and `HandoffOfferStaffRead` in `responses=` (design 2.3), registered after the static paths of `T-HANDOFF-29`.
    - Design: 2.3 (note on the union), 8.1, 8.2, 9.2 (H6 row).
    - Depends on: T-HANDOFF-21, T-HANDOFF-29.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_04_2_h6_gives_an_eligible_coworker_the_open_dto_of_an_open_offer`, `test_req_handoff_04_3_h6_gives_403_to_an_employee_without_the_job_role`, `test_req_handoff_04_4_h6_gives_403_to_an_eligible_coworker_for_a_claimed_offer`, `test_req_handoff_04_5_h6_gives_404_for_an_unknown_and_for_a_malformed_id`, `test_req_handoff_18_7_h6_gives_the_offering_employee_the_claimants_display_name`, `test_req_handoff_18_8_h6_gives_the_claimant_the_offering_employees_display_name`, `test_req_handoff_18_9_h6_returns_the_rejection_reason_to_both_parties`, `test_req_handoff_18_10_h6_returns_the_cancellation_source`, `test_req_handoff_18_5_h6_gives_403_to_an_employee_who_is_neither_a_party_nor_eligible`, `test_req_handoff_19_1_h6_gives_a_shift_manager_the_staff_dto`, `test_req_handoff_19_2_h6_gives_an_hr_admin_the_same_staff_dto`, `test_req_handoff_21_6_openapi_lists_the_three_audience_schemas_for_h6_and_no_union_response_model`.
    - _Requirements: REQ-HANDOFF-04.2, REQ-HANDOFF-04.3, REQ-HANDOFF-04.4, REQ-HANDOFF-04.5, REQ-HANDOFF-18.5, REQ-HANDOFF-18.7, REQ-HANDOFF-18.8, REQ-HANDOFF-18.9, REQ-HANDOFF-18.10, REQ-HANDOFF-19.1, REQ-HANDOFF-19.2, REQ-HANDOFF-21.6_

  - [ ] 12.4 [T-HANDOFF-31] Route H7: claim
    - Build: extend `backend/app/api/handoff_offers.py`: `POST /api/v1/handoff-offers/{offer_id}/claim` (H7, `200` `HandoffOfferParticipantRead`), one call to `handoff_service.claim`, body as `DeferredBody[EmptyBody]` (a missing body is read as `{}`).
    - Design: 9.2 (H7 row), 4.4.
    - Depends on: T-HANDOFF-12, T-HANDOFF-28.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_05_1_h7_returns_200_with_status_claimed`, `test_req_handoff_05_4_h7_for_a_claimed_offer_gives_409_conflict_and_keeps_the_claimant`, `test_req_handoff_06_1_h7_by_the_offering_employee_gives_403`, `test_req_handoff_06_2_h7_by_an_employee_without_the_job_role_gives_403`, `test_req_handoff_06_3_h7_by_a_shift_manager_and_by_an_hr_admin_gives_403`, `test_req_handoff_06_4_h7_for_an_unknown_offer_gives_404`, `test_req_handoff_15_4_h7_at_the_start_gives_409`, `test_req_handoff_17_1_h7_for_a_terminal_offer_gives_409`, `test_req_handoff_21_5_h7_by_an_employee_without_the_job_role_for_a_terminal_offer_gives_403_not_409`, `test_req_handoff_19_3_h7_by_an_hr_admin_gives_403_and_the_offer_is_unchanged`, `test_req_handoff_21_2_h7_with_a_body_field_gives_422`.
    - _Requirements: REQ-HANDOFF-05.1, REQ-HANDOFF-05.4, REQ-HANDOFF-06.1, REQ-HANDOFF-06.2, REQ-HANDOFF-06.3, REQ-HANDOFF-06.4, REQ-HANDOFF-15.4, REQ-HANDOFF-17.1, REQ-HANDOFF-19.3, REQ-HANDOFF-21.2, REQ-HANDOFF-21.5_

  - [ ] 12.5 [T-HANDOFF-32] Route H8: approve
    - Build: extend `backend/app/api/handoff_offers.py`: `POST /api/v1/handoff-offers/{offer_id}/approve` (H8, `200` `ApproveResult`), one call to `handoff_service.approve`, body as `DeferredBody[ApproveRequest]`. The `422 RULE_VIOLATION` body carries `violations` in the format of `structure.md` (`ViolationList` data of `T-RULE-15`).
    - Design: 9.1 (`ApproveResult`), 9.2 (H8 row), 5.2.
    - Depends on: T-HANDOFF-14, T-HANDOFF-28.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_08_1_h8_returns_200_with_the_staff_dto_override_applied_false_and_an_empty_rule_code_list`, `test_req_handoff_07_3_h8_with_violations_gives_422_rule_violation_with_the_structure_md_body`, `test_req_handoff_09_2_h8_with_an_accepted_override_returns_override_applied_true_and_the_rule_codes`, `test_req_handoff_09_3_h8_with_an_override_mismatch_gives_409_override_mismatch_and_the_current_violations`, `test_req_handoff_09_4_h8_with_an_override_for_a_started_slot_gives_409`, `test_req_handoff_07_7_h8_for_an_inactive_claimant_gives_409`, `test_req_handoff_08_3_h8_in_a_locked_schedule_without_an_override_gives_200`, `test_req_handoff_10_1_h8_by_an_employee_the_offering_employee_or_the_claimant_gives_403_and_changes_nothing`, `test_req_handoff_10_2_h8_by_an_hr_admin_gives_403`, `test_req_handoff_10_3_h8_for_an_open_offer_gives_409`, `test_req_handoff_10_4_h8_for_an_unknown_offer_gives_404`, `test_req_handoff_21_4_h8_by_an_employee_for_a_terminal_offer_gives_403_not_409`, `test_req_handoff_19_3_h8_by_an_hr_admin_leaves_the_offer_unchanged`, `test_req_handoff_21_6_h8_with_a_bad_override_shape_or_an_unknown_field_gives_422_validation_error`.
    - _Requirements: REQ-HANDOFF-07.3, REQ-HANDOFF-07.7, REQ-HANDOFF-08.1, REQ-HANDOFF-08.3, REQ-HANDOFF-09.2, REQ-HANDOFF-09.3, REQ-HANDOFF-09.4, REQ-HANDOFF-10.1, REQ-HANDOFF-10.2, REQ-HANDOFF-10.3, REQ-HANDOFF-10.4, REQ-HANDOFF-19.3, REQ-HANDOFF-21.4, REQ-HANDOFF-21.6_

  - [ ] 12.6 [T-HANDOFF-33] Route H9: reject
    - Build: extend `backend/app/api/handoff_offers.py`: `POST /api/v1/handoff-offers/{offer_id}/reject` (H9, `200` `HandoffOfferStaffRead`), one call to `handoff_service.reject`, body as `DeferredBody[RejectRequest]`.
    - Design: 9.2 (H9 row), 6.1.
    - Depends on: T-HANDOFF-15, T-HANDOFF-28.
    - Done when: integration tests through `client_as` pass: `test_req_handoff_11_1_h9_returns_200_with_status_rejected`, `test_req_handoff_11_2_h9_by_an_employee_and_by_an_hr_admin_gives_403_and_the_offer_is_unchanged`, `test_req_handoff_11_3_h9_for_an_open_offer_gives_409`, `test_req_handoff_11_4_h9_for_an_unknown_offer_gives_404`, `test_req_handoff_12_1_h9_with_a_reason_of_500_characters_returns_the_reason`, `test_req_handoff_12_2_h9_without_a_reason_gives_200_and_a_null_reason`, `test_req_handoff_12_3_h9_with_a_reason_of_501_characters_gives_422_validation_error_with_the_field_reason`, `test_req_handoff_12_4_h9_with_a_whitespace_only_reason_stores_null`, `test_req_handoff_17_1_h9_for_a_terminal_offer_gives_409`, `test_req_handoff_19_3_h9_by_an_hr_admin_leaves_the_offer_unchanged`, `test_req_handoff_21_6_h9_with_an_override_field_gives_422_validation_error`.
    - _Requirements: REQ-HANDOFF-11.1, REQ-HANDOFF-11.2, REQ-HANDOFF-11.3, REQ-HANDOFF-11.4, REQ-HANDOFF-12.1, REQ-HANDOFF-12.2, REQ-HANDOFF-12.3, REQ-HANDOFF-12.4, REQ-HANDOFF-17.1, REQ-HANDOFF-19.3, REQ-HANDOFF-21.6_

  - [ ] 12.7 [T-HANDOFF-34] Register H1 to H10 in the cross-cutting harnesses
    - Build: add the request samples of H1 to H10 to the Route Inventory test (`T-PLAT-44`, with the `audit` classification of platform design 6.5: H8, H9, H10 audited, H1 and H7 not audited, reads `-`); the two-Employee fixture and the flows of H1, H3 to H7 and H10 to the privacy marker harness (`T-PLAT-46`); the cases `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED` (Employee and `SYSTEM` actor) and `HANDOFF_EXPIRED` (`SYSTEM` actor) to the audit action registry (`T-PLAT-48`); the scenarios of claim against claim and approval against rejection to the concurrency scenario registry, run with `WORKER_PROCESSES=4` (`T-PLAT-47`); a check with the outbound request recorder (`T-PLAT-41`) that no flow sends a message outside the application. The error-leak harness (`T-PLAT-45`) picks the routes up from the Route Inventory.
    - Design: 9.2, 11, 15 ("Integration, privacy"), platform design 6.5.
    - Depends on: T-HANDOFF-28, T-HANDOFF-29, T-HANDOFF-30, T-HANDOFF-31, T-HANDOFF-32, T-HANDOFF-33, T-HANDOFF-27, T-PLAT-41, T-PLAT-44, T-PLAT-45, T-PLAT-46, T-PLAT-47, T-PLAT-48.
    - Done when: the harness tests run green with the H1 to H10 entries: `test_nfr_sec_01_1_route_table_and_openapi_agree_for_h1_to_h10`, `test_nfr_sec_01_2_every_h_route_gives_403_for_each_forbidden_role`, `test_nfr_aud_01_3_h1_and_h7_to_h10_are_classified_in_the_route_table`, `test_nfr_aud_01_2_the_four_handoff_actions_have_cases_including_the_system_actor`, `test_nfr_sec_03_2_h_routes_leak_no_internal_detail_for_service_and_database_failures`, `test_nfr_priv_05_1_employee_responses_of_h1_and_h3_to_h7_hold_nothing_of_the_other_employee`, `test_req_handoff_04_6_marker_scan_finds_no_contact_detail_or_working_hours_of_another_employee`, `test_req_handoff_04_7_marker_scan_finds_no_offering_employee_marker_in_h3_or_h6_for_an_eligible_coworker`, `test_req_handoff_18_5_marker_scan_finds_no_offer_of_another_employee_in_any_employee_response`, `test_req_handoff_18_6_no_flow_of_h1_to_h10_sends_a_request_outside_the_application`, `test_nfr_conc_02_1_claim_and_approval_scenarios_give_one_winner_with_four_worker_processes`.
    - _Requirements: REQ-HANDOFF-04.6, REQ-HANDOFF-04.7, REQ-HANDOFF-18.5, REQ-HANDOFF-18.6, NFR-SEC-01.1, NFR-SEC-01.2, NFR-SEC-03.2, NFR-PRIV-05.1, NFR-AUD-01.2, NFR-AUD-01.3, NFR-CONC-02.1, NFR-CONC-01.2_

  - [ ] 12.8 [T-HANDOFF-35] Check order, identity from the session and refused requests over H1 to H10
    - Build: `backend/tests/integration/test_handoff_check_order.py` over the route table: for each route a request that fails two checks at once, a request with a user id, System Role or Job Role in the body or query, and for every refused request a comparison of offers, assignments and audit entries before and after. Test code only.
    - Design: 3.3, 9.2, 15 ("Unit, service with fake repositories", "Integration, every route H1 to H10").
    - Depends on: T-HANDOFF-28, T-HANDOFF-29, T-HANDOFF-30, T-HANDOFF-31, T-HANDOFF-32, T-HANDOFF-33.
    - Done when: integration tests pass: `test_req_handoff_21_3_an_unknown_offer_requested_by_the_wrong_role_gives_403_before_404`, `test_req_handoff_21_3_a_terminal_offer_with_a_bad_body_gives_409_before_422`, `test_req_handoff_21_3_an_approval_with_a_rule_violation_and_a_started_slot_gives_409_before_422`, `test_req_handoff_21_4_an_employee_approving_a_terminal_offer_gets_403`, `test_req_handoff_21_5_an_employee_without_the_job_role_claiming_a_terminal_offer_gets_403`, `test_req_handoff_21_2_a_user_id_system_role_or_job_role_in_a_body_or_query_gives_422_and_is_never_used`, `test_req_handoff_21_1_every_h_route_gives_401_without_a_session_and_403_csrf_failed_without_the_token`, `test_req_handoff_21_6_each_status_403_404_409_422_carries_its_error_code`, `test_req_handoff_20_7_every_refused_request_leaves_offers_assignments_and_audit_entries_unchanged_except_an_expiry_it_caused`, `test_nfr_sec_01_5_check_order_holds_on_every_h_route`.
    - _Requirements: REQ-HANDOFF-20.7, REQ-HANDOFF-21.1, REQ-HANDOFF-21.2, REQ-HANDOFF-21.3, REQ-HANDOFF-21.4, REQ-HANDOFF-21.5, REQ-HANDOFF-21.6, NFR-SEC-01.5_

- [ ] 13. Frontend screens

  - [ ] 13.1 [T-HANDOFF-36] Types, API functions and hooks for handoff offers
    - Build: `frontend/src/types/handoff.ts` (types of the DTOs of design 9.1), `frontend/src/api/handoffOffers.ts` (functions for H1 to H10 through `apiRequest`), `frontend/src/hooks/useHandoffOffers.ts` (the query keys `['handoff-offers','open']`, `['handoff-offers','mine',page]`, `['handoff-offers','claims',page]`, `['handoff-offers','staff',filters]`, `['handoff-offers','detail',id]` and the invalidation table of design 13). No request carries a user id or a System Role.
    - Design: 13 (intro and invalidation table), 9.1.
    - Depends on: T-HANDOFF-07, T-PLAT-36, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-21.2 no handoff request sends a user id a System Role or a Job Role`, `REQ-HANDOFF-04.1 the open list uses the key handoff-offers open and sends no query parameter`, `REQ-HANDOFF-18.1 the mine and claims lists send page and page_size`, `REQ-HANDOFF-01.1 an offer or a cancel invalidates handoff-offers and the schedule detail`, `REQ-HANDOFF-05.1 a claim invalidates handoff-offers`, `REQ-HANDOFF-08.1 an approval invalidates handoff-offers the schedule detail the validation key and hours-summaries`, `REQ-HANDOFF-11.1 a rejection invalidates handoff-offers`, `REQ-HANDOFF-21.1 every state-changing function sends the X-CSRF-Token header`.
    - _Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-04.1, REQ-HANDOFF-05.1, REQ-HANDOFF-08.1, REQ-HANDOFF-11.1, REQ-HANDOFF-18.1, REQ-HANDOFF-21.1, REQ-HANDOFF-21.2_

  - [ ] 13.2 [T-HANDOFF-37] SCR-12 `/employee/handoffs/open`
    - Build: `frontend/src/pages/handoffs/OpenHandoffOffersPage.tsx` (fills the SCR-12 placeholder of `T-PLAT-38`): the table "Open shift offers" with date and time in the business time zone, Job Role, `HolidayFlag` (`T-HOL-36`) and a "Claim" button per row whose `aria-label` names the shift; no column can show the Offering Employee; a short note that the manager checks the scheduling rules at approval; after a claim a `role="status"` message "You claimed this shift. A Shift Manager decides next." with a link to SCR-13; `409` shows the server message and refetches, `403` and `404` show it in `ErrorSummary`.
    - Design: 13.1.
    - Depends on: T-HANDOFF-36, T-PLAT-39, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-04.1 the table lists the open offers of the actor's job roles with date time job role and holiday flag`, `REQ-HANDOFF-04.7 no cell and no accessible name shows the offering employee`, `REQ-HANDOFF-05.1 a claim sends H7 and shows the status message with a link to SCR-13`, `REQ-HANDOFF-06.5 the note says the manager checks the scheduling rules at approval`, `REQ-HANDOFF-05.2 a 409 shows the server message and refetches the list`, `REQ-HANDOFF-06.2 a 403 and a 404 show the message in the error summary`, `NFR-ACC-01.1 every Claim button is reachable and operable with the keyboard`, `NFR-ACC-02.1 the table has a caption and every button has an accessible name that names the shift`.
    - _Requirements: REQ-HANDOFF-04.1, REQ-HANDOFF-04.7, REQ-HANDOFF-05.1, REQ-HANDOFF-05.2, REQ-HANDOFF-06.2, REQ-HANDOFF-06.5, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 13.3 [T-HANDOFF-38] SCR-13 `/employee/handoffs`
    - Build: `frontend/src/pages/handoffs/MyHandoffOffersPage.tsx` (fills the SCR-13 placeholder): the tables "Offers I made" and "Offers I claimed" with paging; columns shift, status, other person (name once claimed) and a "Details" cell: the rejection reason for `REJECTED`; "Cancelled by you" or "Cancelled automatically after a manager changed the assignment" for `CANCELLED`; "Expired at shift start" for `EXPIRED`; a "Cancel offer" button on offers I made with status `OPEN` or `CLAIMED` (H10); after a `409` or `404` on cancel the row is refreshed with H6.
    - Design: 13.2.
    - Depends on: T-HANDOFF-36, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-18.1 the offers I made table lists every own offer with state and shift`, `REQ-HANDOFF-18.2 the offers I claimed table lists every claimed offer`, `REQ-HANDOFF-18.4 rejected cancelled and expired offers are listed`, `REQ-HANDOFF-18.7 the claimant's name is shown to the offering employee once claimed`, `REQ-HANDOFF-18.8 the offering employee's name is shown to the claimant`, `REQ-HANDOFF-18.9 a rejected offer shows its reason in the details cell`, `REQ-HANDOFF-18.10 the details cell tells cancelled by you from cancelled automatically`, `REQ-HANDOFF-15.1 an expired offer shows Expired at shift start`, `REQ-HANDOFF-13.1 Cancel offer is shown only for open and claimed offers I made and sends H10`, `REQ-HANDOFF-13.2 after a 409 or a 404 on cancel the row is refreshed with the detail call`, `NFR-ACC-01.1 both tables and every button work with the keyboard only`.
    - _Requirements: REQ-HANDOFF-13.1, REQ-HANDOFF-13.2, REQ-HANDOFF-15.1, REQ-HANDOFF-18.1, REQ-HANDOFF-18.2, REQ-HANDOFF-18.4, REQ-HANDOFF-18.7, REQ-HANDOFF-18.8, REQ-HANDOFF-18.9, REQ-HANDOFF-18.10, NFR-ACC-01.1_

  - [ ] 13.4 [T-HANDOFF-39] SCR-23 `/staff/handoffs`: table, filters and Approve
    - Build: `frontend/src/pages/handoffs/StaffHandoffOffersPage.tsx` (fills the SCR-23 placeholder): the table "Handoff offers" with a status filter (a labelled `select`) and paging; a `weekly_schedule_id` in the page URL is applied and shown as a removable filter; columns shift (with `HolidayFlag` (`T-HOL-36`)), status, offering Employee, Claimant, decided by, reason; the Shift Manager has an "Approve" button on `CLAIMED` rows that sends H8 without an override; the HR Admin sees the same table with no buttons; a `409` shows the server message and refreshes the row with H6.
    - Design: 13.3 (first part), 8.3.
    - Depends on: T-HANDOFF-36, T-PLAT-39, T-HOL-36.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-19.1 the table lists offers in every state with offering Employee Claimant decided by and reason`, `REQ-HANDOFF-19.1 the status filter and a schedule id in the URL narrow the list and the schedule filter can be removed`, `REQ-HANDOFF-19.2 the HR Admin sees the table and no Approve or Reject button`, `REQ-HANDOFF-19.3 no action button is rendered for the HR Admin`, `REQ-HANDOFF-08.1 Approve is shown on claimed rows for the Shift Manager and sends H8 without an override`, `REQ-HANDOFF-10.3 Approve is not shown on open rows`, `REQ-HANDOFF-17.1 a 409 shows the server message and refreshes the row with the detail call`, `NFR-ACC-02.1 the status filter has a visible label`, `NFR-ACC-01.1 the table the filter and every button work with the keyboard only`.
    - _Requirements: REQ-HANDOFF-08.1, REQ-HANDOFF-10.3, REQ-HANDOFF-17.1, REQ-HANDOFF-19.1, REQ-HANDOFF-19.2, REQ-HANDOFF-19.3, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 13.5 [T-HANDOFF-40] SCR-23: Violations and Emergency Override on approval
    - Build: extend `StaffHandoffOffersPage.tsx`: a `422 RULE_VIOLATION` from H8 opens `ViolationList` with the Claimant's name taken from the row and the button "Apply Emergency Override" for the Shift Manager; `OverrideDialog` repeats H8 with the `override` object and shows the new list on `OVERRIDE_MISMATCH` (platform design 8.5); a successful approval closes the dialog and refetches the table.
    - Design: 13.3 (second part), 5.4, platform design 8.5.
    - Depends on: T-HANDOFF-39, T-SCHED-56, `emergency-override: OverrideDialog`, `emergency-override: OverrideRequest`.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-07.3 a 422 RULE_VIOLATION from H8 shows ViolationList with the claimant's name and the rule codes`, `REQ-HANDOFF-09.1 the button Apply Emergency Override opens OverrideDialog for the Shift Manager`, `REQ-HANDOFF-09.2 the dialog repeats H8 with the override object and the table is refetched on success`, `REQ-HANDOFF-09.3 an OVERRIDE_MISMATCH shows the new violation list`, `REQ-HANDOFF-09.4 a 409 for a started shift shows the server message and no dialog`, `REQ-HANDOFF-07.7 a 409 for an inactive claimant shows the server message`, `REQ-HANDOFF-19.3 the HR Admin never sees the override button`.
    - _Requirements: REQ-HANDOFF-07.3, REQ-HANDOFF-07.7, REQ-HANDOFF-09.1, REQ-HANDOFF-09.2, REQ-HANDOFF-09.3, REQ-HANDOFF-09.4, REQ-HANDOFF-19.3_

  - [ ] 13.6 [T-HANDOFF-41] SCR-23: the reject dialog with its hint
    - Build: `frontend/src/components/RejectOfferDialog.tsx` and its use in `StaffHandoffOffersPage.tsx`: "Reject" on `CLAIMED` rows opens a native `<dialog>` with an optional textarea "Reason" (through `Field`), the hint "Do not write names or contact details." linked with `aria-describedby`, a 500-character counter, and the buttons "Reject offer" and "Cancel"; `VALIDATION_ERROR` shows the message under the field; a `409` shows the server message and refreshes the row.
    - Design: 13.3 (third part), 6.1.
    - Depends on: T-HANDOFF-39, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-11.1 Reject opens the dialog and Reject offer sends H9 and refetches the table`, `REQ-HANDOFF-12.1 a reason of 500 characters is sent as typed`, `REQ-HANDOFF-12.2 an empty reason sends a rejection without a reason`, `REQ-HANDOFF-12.3 a VALIDATION_ERROR is shown under the reason field and the dialog stays open`, `REQ-HANDOFF-12.4 a reason of only spaces is sent and treated as no reason`, `REQ-HANDOFF-12.1 the counter shows the typed length against 500`, `REQ-HANDOFF-20.9 the hint Do not write names or contact details is shown under the field and linked with aria-describedby`, `NFR-ACC-02.1 the textarea has a visible label`, `NFR-ACC-01.1 the dialog opens focuses the textarea closes with Escape and does not trap focus`.
    - _Requirements: REQ-HANDOFF-11.1, REQ-HANDOFF-12.1, REQ-HANDOFF-12.2, REQ-HANDOFF-12.3, REQ-HANDOFF-12.4, REQ-HANDOFF-20.9, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 13.7 [T-HANDOFF-42] "Offer this shift" button on SCR-10
    - Build: extend `frontend/src/pages/schedule/EmployeeSchedulePage.tsx` (from `T-SCHED-52`): the per-shift button "Offer this shift" for own future shifts of `PUBLISHED` and `LOCKED` weeks (design 13.4) that calls H1 and invalidates the keys of design 13; a `409` shows the server message. The `MyJobRolesPanel` stays mounted.
    - Design: 13.4.
    - Depends on: T-HANDOFF-36, T-SCHED-52.
    - Done when: `vitest` tests pass: `REQ-HANDOFF-01.1 the button is shown for an own future shift of a published and of a locked week`, `REQ-HANDOFF-02.2 the button is not shown for a shift that has started`, `REQ-HANDOFF-02.5 no button is shown for a week the employee cannot see`, `REQ-HANDOFF-02.6 no button is shown in open for availability and completed weeks`, `REQ-HANDOFF-01.1 a click sends H1 with the slot id only and invalidates the offers and the schedule detail`, `REQ-HANDOFF-03.1 a 409 shows the server message and keeps the page usable`, `REQ-HANDOFF-02.1 no button is shown for a shift of another employee`.
    - _Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-02.1, REQ-HANDOFF-02.2, REQ-HANDOFF-02.5, REQ-HANDOFF-02.6, REQ-HANDOFF-03.1_

- [ ] 14. End-to-end journeys

  - [ ] 14.1 [T-HANDOFF-43] Playwright: offer, claim and approve
    - Build: `frontend/e2e/handoff-approve.spec.ts` (with the Compose override of `T-PLAT-50`): a seeded Employee offers a future shift from SCR-10; a second Employee with the same Job Role claims it on SCR-12 and sees it on SCR-13; the Shift Manager approves it on SCR-23; the shift appears on SCR-10 of the Claimant and disappears from SCR-10 of the former owner. Keyboard only. Each title starts with the REQ ID.
    - Design: 15 ("Playwright journeys").
    - Depends on: T-HANDOFF-30, T-HANDOFF-31, T-HANDOFF-32, T-HANDOFF-37, T-HANDOFF-38, T-HANDOFF-39, T-HANDOFF-42, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-HANDOFF-01.1 an Employee offers an own future shift from SCR-10`, `REQ-HANDOFF-04.1 a coworker with the Job Role sees the open offer on SCR-12 and one without it does not`, `REQ-HANDOFF-05.1 the coworker claims the offer and sees it as claimed on SCR-13`, `REQ-HANDOFF-07.4 the Shift Manager approves the claimed offer on SCR-23`, `REQ-HANDOFF-08.4 the shift is on the schedule of the Claimant after the approval`, `REQ-HANDOFF-08.5 the shift is no longer on the schedule of the former owner`, `REQ-HANDOFF-19.2 the HR Admin sees the approved offer on SCR-23 and has no action button`, `NFR-ACC-01.1 the whole journey works with the keyboard only`.
    - _Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-04.1, REQ-HANDOFF-05.1, REQ-HANDOFF-07.4, REQ-HANDOFF-08.4, REQ-HANDOFF-08.5, REQ-HANDOFF-19.2, NFR-ACC-01.1_

  - [ ] 14.2 [T-HANDOFF-44] Playwright: reject with a reason and cancel an offer
    - Build: `frontend/e2e/handoff-reject-cancel.spec.ts`: an offer is claimed and the Shift Manager rejects it with a reason on SCR-23; both Employees see the state and the reason on SCR-13; the shift stays with the Offering Employee; a second offer is cancelled by the Offering Employee on SCR-13 and shows the state "cancelled" and the text "Cancelled by you" to the Offering Employee. Keyboard only. Each title starts with the REQ ID.
    - Design: 15 ("Playwright journeys").
    - Depends on: T-HANDOFF-31, T-HANDOFF-32, T-HANDOFF-33, T-HANDOFF-38, T-HANDOFF-41, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-HANDOFF-11.1 the Shift Manager rejects a claimed offer on SCR-23 and the shift stays with the offering Employee`, `REQ-HANDOFF-12.1 a reason is typed in the dialog and shown to both parties on SCR-13`, `REQ-HANDOFF-12.3 a reason of 501 characters shows the error under the field`, `REQ-HANDOFF-18.9 the claimant sees the rejection reason on SCR-13`, `REQ-HANDOFF-13.1 the Offering Employee cancels an offer on SCR-13 and the state is cancelled`, `REQ-HANDOFF-18.10 the cancelled offer shows that the Employee cancelled it`, `REQ-HANDOFF-13.2 the claimant has no Cancel offer button`, `NFR-ACC-01.1 the dialog and the cancel button work with the keyboard only`.
    - _Requirements: REQ-HANDOFF-11.1, REQ-HANDOFF-12.1, REQ-HANDOFF-12.3, REQ-HANDOFF-13.1, REQ-HANDOFF-13.2, REQ-HANDOFF-18.9, REQ-HANDOFF-18.10, NFR-ACC-01.1_

  - [ ] 14.3 [T-HANDOFF-45] Playwright: approval blocked by a violation, then Emergency Override
    - Build: `frontend/e2e/handoff-override.spec.ts`: a claimed offer whose Claimant would break `R3_MIN_REST` at approval; the Shift Manager approves on SCR-23, sees `ViolationList`, applies an Emergency Override with a justification in `OverrideDialog`, and the approval succeeds. Keyboard only. Each title starts with the REQ ID.
    - Design: 15 ("Playwright journeys"), 13.3.
    - Depends on: T-HANDOFF-30, T-HANDOFF-32, T-HANDOFF-40, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-HANDOFF-07.3 approval of a claim that breaks R3_MIN_REST shows the violation list and the offer stays claimed`, `REQ-HANDOFF-09.1 the Shift Manager opens the Emergency Override dialog from the list`, `REQ-HANDOFF-09.2 the override with a justification approves the offer and the slot moves to the Claimant`, `REQ-HANDOFF-09.3 an approval whose violations changed meanwhile shows the new list`, `REQ-HANDOFF-20.1 the approved offer is shown as approved on SCR-23`, `NFR-ACC-01.1 the violation list the dialog and the buttons work with the keyboard only`.
    - _Requirements: REQ-HANDOFF-07.3, REQ-HANDOFF-09.1, REQ-HANDOFF-09.2, REQ-HANDOFF-09.3, REQ-HANDOFF-20.1, NFR-ACC-01.1_

## Task Dependency Graph

Task numbers are the sub-task numbers of the checklist above (for example "5.1" is `T-HANDOFF-08`). Dependencies on other specs are met before this plan starts, except where "Depends on" names a hook of a spec without a `tasks.md`; those hooks are replaced by the stubs of decision 2 until the owning spec exists.

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1"] },
  { "id": 1, "tasks": ["2.2", "2.3", "3.1"] },
  { "id": 2, "tasks": ["3.2", "4.1"] },
  { "id": 3, "tasks": ["5.1", "9.1", "9.2", "13.1"] },
  { "id": 4, "tasks": ["5.2", "5.3", "6.1", "13.2", "13.3", "13.4", "13.7"] },
  { "id": 5, "tasks": ["6.2", "7.1", "8.1", "8.2", "9.3", "10.1", "10.2", "13.5", "13.6"] },
  { "id": 6, "tasks": ["7.2", "11.1", "11.3", "11.4", "11.5", "12.1"] },
  { "id": 7, "tasks": ["11.2", "11.6", "12.2", "12.4", "12.5", "12.6"] },
  { "id": 8, "tasks": ["12.3"] },
  { "id": 9, "tasks": ["12.7", "12.8", "14.1", "14.2", "14.3"] }
]
}
```

## Requirements Coverage

Every acceptance criterion of `requirements.md` v1.2 appears in at least one `_Requirements:` tag. The NFR rows list the non-functional criteria that tests of this plan also verify; their owners are the platform and feature specs.

| Requirement | Task IDs |
| --- | --- |
| REQ-HANDOFF-01.1 | T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-36, T-HANDOFF-42, T-HANDOFF-43 |
| REQ-HANDOFF-01.2 | T-HANDOFF-11 |
| REQ-HANDOFF-01.3 | T-HANDOFF-28 |
| REQ-HANDOFF-02.1 | T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-42 |
| REQ-HANDOFF-02.2 | T-HANDOFF-03, T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-42 |
| REQ-HANDOFF-02.3 | T-HANDOFF-11, T-HANDOFF-28 |
| REQ-HANDOFF-02.4 | T-HANDOFF-11 |
| REQ-HANDOFF-02.5 | T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-42 |
| REQ-HANDOFF-02.6 | T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-42 |
| REQ-HANDOFF-03.1 | T-HANDOFF-05, T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-42 |
| REQ-HANDOFF-03.2 | T-HANDOFF-06, T-HANDOFF-22 |
| REQ-HANDOFF-03.3 | T-HANDOFF-11, T-HANDOFF-16 |
| REQ-HANDOFF-03.4 | T-HANDOFF-01, T-HANDOFF-02, T-HANDOFF-26 |
| REQ-HANDOFF-04.1 | T-HANDOFF-05, T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-29, T-HANDOFF-36, T-HANDOFF-37, T-HANDOFF-43 |
| REQ-HANDOFF-04.2 | T-HANDOFF-07, T-HANDOFF-21, T-HANDOFF-30 |
| REQ-HANDOFF-04.3 | T-HANDOFF-04, T-HANDOFF-21, T-HANDOFF-30 |
| REQ-HANDOFF-04.4 | T-HANDOFF-04, T-HANDOFF-21, T-HANDOFF-30 |
| REQ-HANDOFF-04.5 | T-HANDOFF-21, T-HANDOFF-30 |
| REQ-HANDOFF-04.6 | T-HANDOFF-07, T-HANDOFF-34 |
| REQ-HANDOFF-04.7 | T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-29, T-HANDOFF-34, T-HANDOFF-37 |
| REQ-HANDOFF-05.1 | T-HANDOFF-12, T-HANDOFF-31, T-HANDOFF-36, T-HANDOFF-37, T-HANDOFF-43 |
| REQ-HANDOFF-05.2 | T-HANDOFF-06, T-HANDOFF-22, T-HANDOFF-37 |
| REQ-HANDOFF-05.3 | T-HANDOFF-22 |
| REQ-HANDOFF-05.4 | T-HANDOFF-12, T-HANDOFF-31 |
| REQ-HANDOFF-05.5 | T-HANDOFF-01, T-HANDOFF-06, T-HANDOFF-22 |
| REQ-HANDOFF-05.6 | T-HANDOFF-12, T-HANDOFF-26 |
| REQ-HANDOFF-06.1 | T-HANDOFF-12, T-HANDOFF-31 |
| REQ-HANDOFF-06.2 | T-HANDOFF-05, T-HANDOFF-12, T-HANDOFF-31, T-HANDOFF-37 |
| REQ-HANDOFF-06.3 | T-HANDOFF-31 |
| REQ-HANDOFF-06.4 | T-HANDOFF-12, T-HANDOFF-31 |
| REQ-HANDOFF-06.5 | T-HANDOFF-12, T-HANDOFF-37 |
| REQ-HANDOFF-06.6 | T-HANDOFF-12 |
| REQ-HANDOFF-07.1 | T-HANDOFF-13 |
| REQ-HANDOFF-07.2 | T-HANDOFF-13 |
| REQ-HANDOFF-07.3 | T-HANDOFF-13, T-HANDOFF-32, T-HANDOFF-40, T-HANDOFF-45 |
| REQ-HANDOFF-07.4 | T-HANDOFF-13, T-HANDOFF-43 |
| REQ-HANDOFF-07.5 | T-HANDOFF-13 |
| REQ-HANDOFF-07.6 | T-HANDOFF-13 |
| REQ-HANDOFF-07.7 | T-HANDOFF-13, T-HANDOFF-14, T-HANDOFF-32, T-HANDOFF-40 |
| REQ-HANDOFF-08.1 | T-HANDOFF-13, T-HANDOFF-26, T-HANDOFF-32, T-HANDOFF-36, T-HANDOFF-39 |
| REQ-HANDOFF-08.2 | T-HANDOFF-13, T-HANDOFF-14, T-HANDOFF-23, T-HANDOFF-27 |
| REQ-HANDOFF-08.3 | T-HANDOFF-13, T-HANDOFF-26, T-HANDOFF-32 |
| REQ-HANDOFF-08.4 | T-HANDOFF-13, T-HANDOFF-43 |
| REQ-HANDOFF-08.5 | T-HANDOFF-13, T-HANDOFF-43 |
| REQ-HANDOFF-09.1 | T-HANDOFF-14, T-HANDOFF-40, T-HANDOFF-45 |
| REQ-HANDOFF-09.2 | T-HANDOFF-14, T-HANDOFF-32, T-HANDOFF-40, T-HANDOFF-45 |
| REQ-HANDOFF-09.3 | T-HANDOFF-14, T-HANDOFF-32, T-HANDOFF-40, T-HANDOFF-45 |
| REQ-HANDOFF-09.4 | T-HANDOFF-13, T-HANDOFF-14, T-HANDOFF-32, T-HANDOFF-40 |
| REQ-HANDOFF-10.1 | T-HANDOFF-32 |
| REQ-HANDOFF-10.2 | T-HANDOFF-32 |
| REQ-HANDOFF-10.3 | T-HANDOFF-13, T-HANDOFF-32, T-HANDOFF-39 |
| REQ-HANDOFF-10.4 | T-HANDOFF-13, T-HANDOFF-32 |
| REQ-HANDOFF-11.1 | T-HANDOFF-15, T-HANDOFF-26, T-HANDOFF-33, T-HANDOFF-36, T-HANDOFF-41, T-HANDOFF-44 |
| REQ-HANDOFF-11.2 | T-HANDOFF-33 |
| REQ-HANDOFF-11.3 | T-HANDOFF-15, T-HANDOFF-33 |
| REQ-HANDOFF-11.4 | T-HANDOFF-15, T-HANDOFF-33 |
| REQ-HANDOFF-12.1 | T-HANDOFF-01, T-HANDOFF-04, T-HANDOFF-06, T-HANDOFF-15, T-HANDOFF-33, T-HANDOFF-41, T-HANDOFF-44 |
| REQ-HANDOFF-12.2 | T-HANDOFF-04, T-HANDOFF-15, T-HANDOFF-33, T-HANDOFF-41 |
| REQ-HANDOFF-12.3 | T-HANDOFF-04, T-HANDOFF-07, T-HANDOFF-15, T-HANDOFF-33, T-HANDOFF-41, T-HANDOFF-44 |
| REQ-HANDOFF-12.4 | T-HANDOFF-04, T-HANDOFF-15, T-HANDOFF-33, T-HANDOFF-41 |
| REQ-HANDOFF-13.1 | T-HANDOFF-16, T-HANDOFF-28, T-HANDOFF-38, T-HANDOFF-44 |
| REQ-HANDOFF-13.2 | T-HANDOFF-16, T-HANDOFF-28, T-HANDOFF-38, T-HANDOFF-44 |
| REQ-HANDOFF-13.3 | T-HANDOFF-28 |
| REQ-HANDOFF-13.4 | T-HANDOFF-16, T-HANDOFF-28 |
| REQ-HANDOFF-14.1 | T-HANDOFF-17, T-HANDOFF-18, T-HANDOFF-19 |
| REQ-HANDOFF-14.2 | T-HANDOFF-17, T-HANDOFF-18, T-HANDOFF-19 |
| REQ-HANDOFF-14.3 | T-HANDOFF-19, T-HANDOFF-24 |
| REQ-HANDOFF-14.4 | T-HANDOFF-13 |
| REQ-HANDOFF-14.5 | T-HANDOFF-18, T-HANDOFF-19 |
| REQ-HANDOFF-14.6 | T-HANDOFF-18, T-HANDOFF-19, T-HANDOFF-24, T-HANDOFF-27 |
| REQ-HANDOFF-14.7 | T-HANDOFF-19 |
| REQ-HANDOFF-15.1 | T-HANDOFF-03, T-HANDOFF-08, T-HANDOFF-09, T-HANDOFF-10, T-HANDOFF-19, T-HANDOFF-21, T-HANDOFF-38 |
| REQ-HANDOFF-15.2 | T-HANDOFF-03, T-HANDOFF-05, T-HANDOFF-08, T-HANDOFF-09, T-HANDOFF-10 |
| REQ-HANDOFF-15.3 | T-HANDOFF-05, T-HANDOFF-10, T-HANDOFF-19, T-HANDOFF-20, T-HANDOFF-21, T-HANDOFF-26, T-HANDOFF-29 |
| REQ-HANDOFF-15.4 | T-HANDOFF-12, T-HANDOFF-13, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-23, T-HANDOFF-25, T-HANDOFF-26, T-HANDOFF-31 |
| REQ-HANDOFF-15.5 | T-HANDOFF-08, T-HANDOFF-26 |
| REQ-HANDOFF-15.6 | T-HANDOFF-02, T-HANDOFF-06, T-HANDOFF-08, T-HANDOFF-09, T-HANDOFF-10, T-HANDOFF-25 |
| REQ-HANDOFF-15.7 | T-HANDOFF-03, T-HANDOFF-08, T-HANDOFF-10, T-HANDOFF-26 |
| REQ-HANDOFF-16.1 | T-HANDOFF-26 |
| REQ-HANDOFF-16.2 | T-HANDOFF-12, T-HANDOFF-26 |
| REQ-HANDOFF-16.3 | T-HANDOFF-16, T-HANDOFF-26 |
| REQ-HANDOFF-17.1 | T-HANDOFF-01, T-HANDOFF-02, T-HANDOFF-12, T-HANDOFF-13, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-28, T-HANDOFF-31, T-HANDOFF-33, T-HANDOFF-39 |
| REQ-HANDOFF-17.2 | T-HANDOFF-02, T-HANDOFF-06, T-HANDOFF-09, T-HANDOFF-26 |
| REQ-HANDOFF-17.3 | T-HANDOFF-02 |
| REQ-HANDOFF-17.4 | T-HANDOFF-02, T-HANDOFF-16 |
| REQ-HANDOFF-17.5 | T-HANDOFF-02 |
| REQ-HANDOFF-18.1 | T-HANDOFF-05, T-HANDOFF-20, T-HANDOFF-29, T-HANDOFF-36, T-HANDOFF-38 |
| REQ-HANDOFF-18.2 | T-HANDOFF-01, T-HANDOFF-05, T-HANDOFF-20, T-HANDOFF-29, T-HANDOFF-38 |
| REQ-HANDOFF-18.3 | T-HANDOFF-20 |
| REQ-HANDOFF-18.4 | T-HANDOFF-05, T-HANDOFF-20, T-HANDOFF-29, T-HANDOFF-38 |
| REQ-HANDOFF-18.5 | T-HANDOFF-04, T-HANDOFF-20, T-HANDOFF-21, T-HANDOFF-30, T-HANDOFF-34 |
| REQ-HANDOFF-18.6 | T-HANDOFF-34 |
| REQ-HANDOFF-18.7 | T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-21, T-HANDOFF-30, T-HANDOFF-38 |
| REQ-HANDOFF-18.8 | T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-21, T-HANDOFF-30, T-HANDOFF-38 |
| REQ-HANDOFF-18.9 | T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-30, T-HANDOFF-38, T-HANDOFF-44 |
| REQ-HANDOFF-18.10 | T-HANDOFF-01, T-HANDOFF-06, T-HANDOFF-07, T-HANDOFF-16, T-HANDOFF-20, T-HANDOFF-30, T-HANDOFF-38, T-HANDOFF-44 |
| REQ-HANDOFF-19.1 | T-HANDOFF-05, T-HANDOFF-07, T-HANDOFF-21, T-HANDOFF-29, T-HANDOFF-30, T-HANDOFF-39 |
| REQ-HANDOFF-19.2 | T-HANDOFF-21, T-HANDOFF-29, T-HANDOFF-30, T-HANDOFF-39, T-HANDOFF-43 |
| REQ-HANDOFF-19.3 | T-HANDOFF-31, T-HANDOFF-32, T-HANDOFF-33, T-HANDOFF-39, T-HANDOFF-40 |
| REQ-HANDOFF-20.1 | T-HANDOFF-13, T-HANDOFF-27, T-HANDOFF-45 |
| REQ-HANDOFF-20.2 | T-HANDOFF-15, T-HANDOFF-27 |
| REQ-HANDOFF-20.3 | T-HANDOFF-16, T-HANDOFF-27 |
| REQ-HANDOFF-20.4 | T-HANDOFF-18, T-HANDOFF-27 |
| REQ-HANDOFF-20.5 | T-HANDOFF-08, T-HANDOFF-10, T-HANDOFF-27 |
| REQ-HANDOFF-20.6 | T-HANDOFF-08, T-HANDOFF-27 |
| REQ-HANDOFF-20.7 | T-HANDOFF-13, T-HANDOFF-15, T-HANDOFF-16, T-HANDOFF-27, T-HANDOFF-35 |
| REQ-HANDOFF-20.8 | T-HANDOFF-08, T-HANDOFF-25, T-HANDOFF-27 |
| REQ-HANDOFF-20.9 | T-HANDOFF-15, T-HANDOFF-41 |
| REQ-HANDOFF-20.10 | T-HANDOFF-11, T-HANDOFF-12, T-HANDOFF-27 |
| REQ-HANDOFF-20.11 | T-HANDOFF-08, T-HANDOFF-27 |
| REQ-HANDOFF-20.12 | T-HANDOFF-08, T-HANDOFF-10, T-HANDOFF-18, T-HANDOFF-27 |
| REQ-HANDOFF-21.1 | T-HANDOFF-29, T-HANDOFF-35, T-HANDOFF-36 |
| REQ-HANDOFF-21.2 | T-HANDOFF-07, T-HANDOFF-11, T-HANDOFF-28, T-HANDOFF-31, T-HANDOFF-35, T-HANDOFF-36 |
| REQ-HANDOFF-21.3 | T-HANDOFF-35 |
| REQ-HANDOFF-21.4 | T-HANDOFF-32, T-HANDOFF-35 |
| REQ-HANDOFF-21.5 | T-HANDOFF-12, T-HANDOFF-31, T-HANDOFF-35 |
| REQ-HANDOFF-21.6 | T-HANDOFF-28, T-HANDOFF-29, T-HANDOFF-30, T-HANDOFF-32, T-HANDOFF-33, T-HANDOFF-35 |
| REQ-HANDOFF-22.1 | T-HANDOFF-22, T-HANDOFF-23, T-HANDOFF-24, T-HANDOFF-25 |
| REQ-HANDOFF-22.2 | T-HANDOFF-06, T-HANDOFF-17, T-HANDOFF-19, T-HANDOFF-23, T-HANDOFF-24 |
| REQ-HANDOFF-22.3 | T-HANDOFF-22, T-HANDOFF-23, T-HANDOFF-24, T-HANDOFF-25 |
| NFR-ACC-01.1 | T-HANDOFF-37, T-HANDOFF-38, T-HANDOFF-39, T-HANDOFF-41, T-HANDOFF-43, T-HANDOFF-44, T-HANDOFF-45 |
| NFR-ACC-02.1 | T-HANDOFF-37, T-HANDOFF-39, T-HANDOFF-41 |
| NFR-AUD-01.2 | T-HANDOFF-34 |
| NFR-AUD-01.3 | T-HANDOFF-34 |
| NFR-AUD-02.1 | T-HANDOFF-27 |
| NFR-AUD-02.2 | T-HANDOFF-27 |
| NFR-CONC-01.1 | T-HANDOFF-06, T-HANDOFF-17, T-HANDOFF-22, T-HANDOFF-24 |
| NFR-CONC-01.3 | T-HANDOFF-22, T-HANDOFF-23, T-HANDOFF-25 |
| NFR-CONC-01.4 | T-HANDOFF-22, T-HANDOFF-23, T-HANDOFF-24, T-HANDOFF-25 |
| NFR-CONC-01.5 | T-HANDOFF-22, T-HANDOFF-23, T-HANDOFF-24, T-HANDOFF-25 |
| NFR-CONC-02.1 | T-HANDOFF-34 |
| NFR-PRIV-05.1 | T-HANDOFF-34 |
| NFR-PRIV-05.2 | T-HANDOFF-07 |
| NFR-REL-03.2 | T-HANDOFF-02 |
| NFR-REL-03.3 | T-HANDOFF-03 |
| NFR-SEC-01.1 | T-HANDOFF-34 |
| NFR-SEC-01.2 | T-HANDOFF-34 |
| NFR-SEC-01.5 | T-HANDOFF-35 |
| NFR-SEC-03.2 | T-HANDOFF-34 |
