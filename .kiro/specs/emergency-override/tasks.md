Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-14 | `T-OVER-31` depends on `T-SCHED-56` (`ViolationList`) instead of `T-SCHED-48`. | Cross-spec dependency check for docs/task-plan.md found a cycle: `T-SCHED-48` (which built `ViolationList`) depended on `OverrideDialog` (`T-OVER-31`), and `T-OVER-31` depended on `T-SCHED-48` for `ViolationList`. |
| 2026-12-14 | `T-OVER-30` also tags NFR-CONC-01.2 (the override scenarios in the scenario registry). | Cross-spec check after the last tasks file: platform requirement NFR-CONC-01.2 was tested but appeared in no `_Requirements` tag of any tasks file. |
| 2026-12-14 | Initial implementation plan for the `emergency-override` specification: 37 sub-tasks, `T-OVER-01` to `T-OVER-37`. | Tasks phase of `emergency-override` (requirements v1.2, design v1.3, platform design v1.10, platform tasks v1.3, rule-engine tasks v1.1, auth-and-roles tasks v1.1, weekly-schedule tasks v1.2, shift-handoffs tasks v1.1). |

# Implementation Plan: Emergency Override

## Overview

This plan builds the `OVER` domain: the pure decision function (`domain/override.py`), the DTOs (`OverrideRequest`, `OverrideResultFields`, `EmergencyOverrideDetails`), the ORM class and repository for `publication_override_employees`, `override_service.decide` and `override_service.apply`, the integration tests that prove the joint behaviour with the three callers (S7, S9, H8), the concurrency cases of design 5, the `OverrideDialog` component and the three end-to-end journeys. It builds on the foundation tasks `T-PLAT-01` to `T-PLAT-54` (`.kiro/specs/platform/tasks.md`), `T-RULE-01` to `T-RULE-42`, `T-AUTH-01` to `T-AUTH-33`, `T-SCHED-01` to `T-SCHED-55` and `T-HANDOFF-01` to `T-HANDOFF-45`, and does not repeat them.

Reading guide:

- The task ID in square brackets (`T-OVER-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_over_03_2_...`, `test_nfr_conc_01_1_...`), as in platform design 13.5. `vitest` and Playwright titles start with the ID. The docstring first line of each Python test lists the IDs.
- "Design" names sections of `.kiro/specs/emergency-override/design.md`. Where a task cites a platform section it says "platform design". The levels of the Testing Strategy are named by their number (10.1 unit, 10.2 integration, 10.3 end-to-end).
- `FakeClock` and `instants_around(boundary)` (1 second before, at, 1 second after) are those of `T-PLAT-40`; `client_as(user)`, the factories and the integration database are those of `T-PLAT-42`.

Names that other specs use for items of this spec, and the task that builds each:

| Name used by other tasks files | Used by | Built in |
| --- | --- | --- |
| `emergency-override: override_service.decide` | `T-SCHED-21`, `T-SCHED-29`, `T-HANDOFF-14` | `T-OVER-13` (the pure rule behind it: `T-OVER-04`) |
| `emergency-override: override_service.apply` | `T-SCHED-21`, `T-SCHED-29`, `T-HANDOFF-14` | `T-OVER-14` (entry) and `T-OVER-15` (`publication_override_employees` rows) |
| `emergency-override: OverrideRequest` | `T-SCHED-11` (`AssignmentRequest`, `PublishRequest`), `T-HANDOFF-07` (`ApproveRequest`) | `T-OVER-08` |
| `emergency-override: CoveredAction.APPROVE_HANDOFF and OverrideTarget` | `T-HANDOFF-14`, `T-SCHED-21`, `T-SCHED-29` | `T-OVER-01` |
| `emergency-override: OverrideOutcome` | `T-HANDOFF-14`, `T-SCHED-21`, `T-SCHED-29` | `T-OVER-01` |
| `emergency-override: OverrideDialog` | `T-SCHED-48`, `T-SCHED-49`, `T-HANDOFF-40` | `T-OVER-31` (structure), `T-OVER-32` (request and error states) |
| `EmergencyOverrideDetails` (registered by `audit-log`) | `audit-log` | `T-OVER-10` |

The signatures of design 2.1, 2.2 and 2.4 are kept exactly as written, because `weekly-schedule` and `shift-handoffs` already test against stubs with these signatures (`T-SCHED-21`, `T-SCHED-29`, `T-HANDOFF-14`, `T-HANDOFF-23`). `T-OVER-16` replaces those stubs with the real service.

Decisions that apply to the whole plan:

1. **The callers own their writes** (design 1.1). The engine call (`T-RULE-17`, `T-RULE-18`), the locks, the assignment change (`T-SCHED-20` to `T-SCHED-23`), publication (`T-SCHED-28`, `T-SCHED-29`), the transfer (`T-SCHED-31`), the offer cancellation (`T-HANDOFF-17`, `T-HANDOFF-18`), approval (`T-HANDOFF-13`, `T-HANDOFF-14`), `SCHEDULE_PUBLISHED` and `HANDOFF_APPROVED` are not built here. The joint behaviour (one transaction, atomicity, one `EMERGENCY_OVERRIDE` entry) is tested in group 5 through the routes S7 (`T-SCHED-38`), S9 (`T-SCHED-39`) and H8 (`T-HANDOFF-32`).
2. **Hooks in specs whose `tasks.md` does not exist yet** are named: `audit-log: AuditWriter` and `audit-log: details registry for EMERGENCY_OVERRIDE` (`schemas/audit_details.py` registers `EmergencyOverrideDetails` for the action). `hours-summary: SCR-24 Override Indicator` is used only by the journey `T-OVER-36`. Until `audit-log` builds the writer, the tests of `T-OVER-14` use a recording stub with the signature `record(session, *, actor, action, entity_type, entity_id, details, timestamp)` under `backend/tests/support/`.
3. **No table, column, route, role, environment variable, dependency or error code is added.** The table `publication_override_employees` and its grants come from `T-PLAT-27` and `T-PLAT-30`; `audit_log_entries` from `T-PLAT-28`; the error classes (`ForbiddenError`, `ConflictError`, `ValidationFailedError`, `OverrideMismatchError`, `InternalError`) from `T-PLAT-12`. The ORM class of `publication_override_employees` is written by its owner (platform tasks, decision 2), so it is `T-OVER-11`. The spec owns no route: the `override` object is part of the bodies of S7, S9 and H8.
4. **Property tests are parametrized `pytest` grids** over the inputs of design 10.1 (design, Correctness Properties). No property-testing library is added.
5. **Boundary cases.** Use the approved tables in `requirements.md` and design 10.1 as the test baseline. Apply the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) to the shift start, schedule state and requested override action. Compare each proposal with its requirement before adding tests. See the [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md).
6. **Check order.** Every route test checks `401`, `403` (System Role or CSRF), `404`, `403` (visibility), `409`, `422` in the order of `structure.md`. The domain checks run in the fixed order D0 to D8 of design 3.1.
7. **No test reaches the network.** The clock is `FakeClock`, the offline guard of `T-PLAT-41` is active, and all data comes from the factories of `T-PLAT-42` (`@example.com` addresses, no real personal data).
8. **The Justification is free text.** No task logs it or copies it anywhere except into `details` of the entry (design 2.2, NFR-PRIV-02); `T-OVER-26` proves it.

## Tasks

- [ ] 1. Domain: `domain/override.py`

  - [ ] 1.1 [T-OVER-01] Types, `OverrideTarget`, `OverrideOutcome` and the small helpers
    - Build: `backend/app/domain/override.py` (part 1): `CoveredAction` (`PUBLISH`, `ASSIGN`, `APPROVE_HANDOFF`), `OutcomeKind`, `Verdict`, the `SlotFacts` protocol, frozen `OverrideTarget` (`slot`, `employee_id`, `offer_id`, `weekly_schedule_id`, `slot_starts`), `FieldFault`, frozen `OverrideOutcome` (`kind`, trimmed `justification`, `rule_codes`), `Evaluation`, and the functions `current_codes(violations)`, `assigned_via_override(outcome, new_employee_id)` and `entity_type_for(action)`, with the signatures of design 2.1. Imports only `domain/enums.py`, `domain/violations.py` and the standard library; no clock call.
    - Design: 1.3, 2.1, 4.2 (`entity_type_for`), 4.4.
    - Depends on: T-PLAT-10, T-RULE-03.
    - Done when: unit tests pass in `backend/tests/unit/domain/test_override.py`: `test_req_over_06_3_current_codes_ignores_order_and_the_number_of_violations_per_code`, `test_req_over_09_11_entity_type_is_weekly_schedule_shift_slot_or_handoff_offer`, `test_req_over_02_2_outcome_and_target_are_frozen_values`, `test_req_over_02_4_assigned_via_override_is_true_only_for_accepted_with_a_new_employee` (truth table over the three kinds and a null or non-null Employee), `test_req_over_02_1_publish_target_carries_slot_starts_and_no_slot`, `test_req_over_02_3_covered_action_has_exactly_three_members`.
    - _Requirements: REQ-OVER-02.1, REQ-OVER-02.2, REQ-OVER-02.3, REQ-OVER-02.4, REQ-OVER-06.3, REQ-OVER-09.11_

  - [ ] 1.2 [T-OVER-02] Checks D1 to D4: recognition, `COMPLETED`, status, past slot
    - Build: in `backend/app/domain/override.py`: one small function per check: D1 (`raw_override is None` gives `NOT_REQUESTED`), D2 (`COMPLETED`), D3 (status not allowed for the action: `ASSIGN` in `DRAFT` or `OPEN_FOR_AVAILABILITY`, `PUBLISH` outside `OPEN_FOR_AVAILABILITY`, `APPROVE_HANDOFF` outside `PUBLISHED` and `LOCKED`) and D4 (past slot, `start_time <= now`: the slot of `target`, or for `PUBLISH` any slot named in `violations` with its start from `target.slot_starts`). Each returns a verdict or `None`. Equality with `now` is past.
    - Design: 2.1, 3.1 (D1 to D4).
    - Depends on: T-OVER-01.
    - Done when: unit tests pass: `test_req_over_13_5_none_raw_override_is_not_requested`, `test_req_over_13_1_empty_dict_string_and_list_are_override_requests_not_absence`, `test_req_over_03_3_completed_schedule_is_a_state_conflict_for_every_action`, `test_req_over_02_7_assign_in_draft_and_open_for_availability_is_a_state_conflict`, `test_req_over_03_1_slot_one_second_before_start_is_not_past`, `test_req_over_03_1_slot_starting_exactly_now_is_past`, `test_req_over_03_1_slot_one_second_after_start_is_past` (all three on `instants_around` for `ASSIGN` in `PUBLISHED` and `LOCKED`), `test_req_over_03_2_started_slot_is_refused_for_approve_handoff_with_matching_set`, `test_req_over_03_7_publish_with_a_violation_on_a_started_slot_is_a_past_slot_conflict`, `test_req_over_03_7_publish_with_violations_on_future_slots_only_passes_d4`, `test_req_over_03_5_future_slot_is_not_refused_for_its_start_time`, `test_req_over_02_5_urgent_change_on_a_future_slot_only`, `test_req_over_03_6_d2_to_d4_run_before_the_sets_are_compared`, `test_req_over_03_4_matching_sets_do_not_rescue_a_past_slot_or_a_completed_schedule`.
    - _Requirements: REQ-OVER-02.5, REQ-OVER-02.7, REQ-OVER-03.1, REQ-OVER-03.2, REQ-OVER-03.3, REQ-OVER-03.4, REQ-OVER-03.5, REQ-OVER-03.6, REQ-OVER-03.7, REQ-OVER-03.8, REQ-OVER-13.1, REQ-OVER-13.5_

  - [ ] 1.3 [T-OVER-03] Checks D5 and D7: shape of the override object
    - Build: in `backend/app/domain/override.py`: D5 (`rule_codes` missing, not a list, or any element not one of the four Rule Codes) and D7 (`confirmed` missing or not `true`; `justification` missing, not a string, empty after `str.strip()` or over 500 characters after `strip()`; unknown key in the override object). Both work on the raw value and return every `FieldFault` found (`override.confirmed`, `override.justification`, `override.rule_codes`); the override object itself being a list or a string gives faults for all three fields. The trimmed text is counted in characters.
    - Design: 2.1, 3.1 (D5, D7).
    - Depends on: T-OVER-01.
    - Done when: unit tests pass: `test_req_over_05_2_empty_spaces_tabs_and_line_breaks_only_are_refused`, `test_req_over_05_2_missing_justification_is_refused`, `test_req_over_05_3_one_character_and_500_characters_are_accepted`, `test_req_over_05_4_501_characters_is_refused`, `test_req_over_05_5_500_characters_with_three_spaces_on_each_side_is_accepted`, `test_req_over_05_5_501_characters_with_three_spaces_on_each_side_is_refused`, `test_req_over_04_2_missing_confirmation_is_refused`, `test_req_over_04_3_confirmation_false_zero_string_true_and_null_are_refused`, `test_req_over_04_1_confirmation_true_is_required_in_every_override_request`, `test_req_over_06_1_missing_rule_codes_is_refused`, `test_req_over_06_10_unknown_rule_code_alone_and_next_to_a_known_one_is_refused`, `test_req_over_13_2_all_three_missing_gives_three_faults`, `test_req_over_13_3_justification_only_is_a_fault_on_confirmed_and_rule_codes`, `test_req_over_13_4_rule_codes_only_is_a_fault_on_confirmed_and_justification`, `test_req_over_13_2_unknown_key_in_the_override_object_is_a_fault`, `test_req_over_12_8_d5_faults_are_found_without_looking_at_the_violations`.
    - _Requirements: REQ-OVER-04.1, REQ-OVER-04.2, REQ-OVER-04.3, REQ-OVER-04.4, REQ-OVER-05.1, REQ-OVER-05.2, REQ-OVER-05.3, REQ-OVER-05.4, REQ-OVER-05.5, REQ-OVER-06.1, REQ-OVER-06.10, REQ-OVER-12.8, REQ-OVER-13.2, REQ-OVER-13.3, REQ-OVER-13.4_

  - [ ] 1.4 [T-OVER-04] Checks D6 and D8, the outcome table and `evaluate`
    - Build: in `backend/app/domain/override.py`: D6 (`set(rule_codes) != current_codes(violations)` gives `MISMATCH`), D8 with the outcome table of design 3.2 (`ASSIGN` in `LOCKED` is `ACCEPTED` also for an empty set; the other actions with an empty set are `NORMAL_ACTION`; `ACCEPTED` carries the trimmed justification and the named set) and `evaluate(*, action, schedule_status, raw_override, violations, target, now)` that runs D1 to D8 in the fixed order and returns exactly one `Evaluation` (verdict, faults, outcome). A code named twice counts once.
    - Design: 2.1, 3.1 (D6, D8, the paragraph on order), 3.2.
    - Depends on: T-OVER-02, T-OVER-03.
    - Done when: unit tests pass: `test_req_over_06_4_equal_non_empty_sets_are_accepted`, `test_req_over_06_3_equal_sets_in_another_order_are_accepted`, `test_req_over_06_5_different_single_code_is_a_mismatch`, `test_req_over_06_5_named_subset_is_a_mismatch`, `test_req_over_06_5_named_superset_is_a_mismatch`, `test_req_over_06_5_empty_named_set_with_violations_is_a_mismatch`, `test_req_over_06_7_non_empty_named_set_with_no_violation_is_a_mismatch`, `test_req_over_06_8_the_comparison_is_the_same_for_all_three_actions`, `test_req_over_06_11_code_named_twice_counts_once`, `test_req_over_06_3_several_violations_with_one_code_equal_one_named_code`, `test_req_over_06_6_empty_set_and_no_violation_is_accepted_for_assign_in_locked`, `test_req_over_06_12_empty_set_and_no_violation_is_a_normal_action_for_publish_assign_published_and_approve`, `test_req_over_05_6_accepted_outcome_carries_the_trimmed_justification`, `test_req_over_12_6_a_mismatch_beats_a_501_character_justification`, `test_req_over_12_8_unknown_code_beats_a_mismatch_and_loses_to_a_past_slot`, `test_req_over_12_6_a_mismatch_beats_a_missing_confirmation`, `test_req_over_12_4_evaluate_returns_exactly_one_verdict_for_an_input_and_the_same_on_repeat`.
    - _Requirements: REQ-OVER-05.6, REQ-OVER-06.3, REQ-OVER-06.4, REQ-OVER-06.5, REQ-OVER-06.6, REQ-OVER-06.7, REQ-OVER-06.8, REQ-OVER-06.11, REQ-OVER-06.12, REQ-OVER-12.4, REQ-OVER-12.6, REQ-OVER-12.8_

  - [ ] 1.5 [T-OVER-05] Per-action tables and the check-order cases
    - Build: extend `backend/tests/unit/domain/test_override.py` with one parametrized test per table of design 3.3 (S7, rows 1 to 10), 3.4 (S9, rows 1 to 7) and 3.5 (H8, rows 1 to 8) checking verdict and outcome, and the domain-level rows of the REQ-OVER-12 check-order table (past shift with an empty Justification, past shift with a mismatch, `COMPLETED` with a mismatch, mismatch with a 501-character Justification, `DRAFT` assignment with a missing Confirmation, unknown code next to a mismatch, past shift with an unknown code). Test code only; fix `domain/override.py` if a row fails.
    - Design: 3.3, 3.4, 3.5, 10.1 (first row).
    - Depends on: T-OVER-04.
    - Done when: unit tests pass: `test_req_over_02_2_assign_in_published_table_rows_1_to_10`, `test_req_over_02_3_assign_in_locked_assign_reassign_unassign_rows`, `test_req_over_02_7_assign_in_draft_and_open_for_availability_rows`, `test_req_over_02_1_publish_table_rows_1_to_7`, `test_req_over_03_7_publish_past_slot_row_beats_the_codes`, `test_req_over_02_4_approve_handoff_table_rows_1_to_8`, `test_req_over_06_6_unassign_in_locked_with_empty_set_is_accepted_with_no_rule_codes`, `test_req_over_06_7_unassign_with_a_named_code_is_a_mismatch_with_no_violations`, `test_req_over_06_12_override_sent_but_not_needed_gives_normal_action_in_published`, `test_req_over_12_4_check_order_table_domain_rows`, `test_req_over_12_6_a_409_check_beats_every_422_check`, `test_req_over_12_7_past_shift_and_completed_beat_the_mismatch`, `test_req_over_12_8_unknown_code_is_a_422_even_with_a_mismatch`.
    - _Requirements: REQ-OVER-02.1, REQ-OVER-02.2, REQ-OVER-02.3, REQ-OVER-02.4, REQ-OVER-02.7, REQ-OVER-03.7, REQ-OVER-06.5, REQ-OVER-06.6, REQ-OVER-06.7, REQ-OVER-06.12, REQ-OVER-12.4, REQ-OVER-12.6, REQ-OVER-12.7, REQ-OVER-12.8_

  - [ ] 1.6 [T-OVER-06] Properties 1, 2 and 5 on the fake clock
    - Build: `backend/tests/unit/domain/test_override_properties.py` (part 1): exhaustive parametrized grids of design 10.1 with an independent reference written in the test. Property 1 over every action, status, slot start offset in {-1 s, 0, +1 s} (from `instants_around`), any named set, any current set and any shape; Property 2 (`ACCEPTED` needs every condition; one verdict per input; same verdict on repeat); Property 5 (empty set with no Violation, and a non-empty set with no Violation).
    - Design: 9 (Properties 1, 2, 5), 10.1 (properties row).
    - Depends on: T-OVER-04, T-PLAT-40.
    - Done when: `test_req_over_03_1_property_1_past_slots_and_completed_schedules_are_never_overridden`, `test_req_over_03_7_property_1_publish_with_a_past_slot_in_a_violation_is_never_accepted`, `test_req_over_03_4_property_1_matching_sets_never_rescue_a_past_slot`, `test_req_over_12_7_property_1_a_conflict_verdict_is_never_invalid_input_or_mismatch`, `test_req_over_04_2_property_2_accepted_needs_confirmation_true`, `test_req_over_05_2_property_2_accepted_needs_a_trimmed_justification_of_1_to_500`, `test_req_over_06_4_property_2_accepted_needs_equal_sets`, `test_req_over_13_2_property_2_accepted_needs_no_unknown_key`, `test_req_over_06_6_property_5_empty_set_and_no_violation_by_action`, `test_req_over_06_7_property_5_non_empty_set_and_no_violation_is_always_a_mismatch`, `test_req_over_06_12_property_5_normal_action_for_publish_assign_published_and_approve` pass.
    - _Requirements: REQ-OVER-03.1, REQ-OVER-03.2, REQ-OVER-03.3, REQ-OVER-03.4, REQ-OVER-03.7, REQ-OVER-04.2, REQ-OVER-05.2, REQ-OVER-05.4, REQ-OVER-06.4, REQ-OVER-06.6, REQ-OVER-06.7, REQ-OVER-06.12, REQ-OVER-12.7, REQ-OVER-13.2_

  - [ ] 1.7 [T-OVER-07] Properties 3 and 4 and the domain import check
    - Build: extend `backend/tests/unit/domain/test_override_properties.py` with Property 3 (every permutation and duplication of the named list gives the same verdict) and Property 4 (for every grid input that fails several checks, the verdict equals that of the first failing check in the order D2 to D7, computed by a reference list of predicates in the test); add `backend/tests/unit/static/test_override_domain_imports.py` (parses `domain/override.py` with `ast`: only `domain/` and the standard library, no `datetime.now` or other clock call).
    - Design: 9 (Properties 3, 4), 10.1 (properties row, Static row).
    - Depends on: T-OVER-04, T-PLAT-43.
    - Done when: `test_req_over_06_3_property_3_permutation_of_the_named_list_does_not_change_the_verdict`, `test_req_over_06_11_property_3_duplicates_in_the_named_list_do_not_change_the_verdict`, `test_req_over_12_4_property_4_first_failing_check_decides`, `test_req_over_12_6_property_4_a_409_check_precedes_every_422_check`, `test_req_over_12_7_property_4_conflict_precedes_mismatch`, `test_req_over_12_8_property_4_unknown_code_precedes_the_set_comparison`, `test_nfr_rel_03_1_override_domain_imports_only_domain_and_standard_library` and `test_nfr_rel_03_1_override_domain_has_no_clock_call` pass.
    - _Requirements: REQ-OVER-06.3, REQ-OVER-06.11, REQ-OVER-12.4, REQ-OVER-12.6, REQ-OVER-12.7, REQ-OVER-12.8, NFR-REL-03.1_

- [ ] 2. DTOs in `schemas/override.py`

  - [ ] 2.1 [T-OVER-08] `OverrideRequest` and `OverrideResultFields`
    - Build: `backend/app/schemas/override.py` (part 1): `OverrideRequest` (`confirmed: Literal[True]` strict, `justification: str` strict with `strip_whitespace` and 1 to 500 characters after trimming, `rule_codes: list[RuleCode]`; all three required; `extra="forbid"`) on the strict base model of `schemas/common.py`, and `OverrideResultFields` (`override_applied: bool`, `overridden_rule_codes: list[RuleCode]`, always present, sorted R1 to R4). The type of the `override` field in the DTOs of `weekly-schedule` and `shift-handoffs` is `OverrideRequest | None`.
    - Design: 2.4, 6.
    - Depends on: T-PLAT-13, T-PLAT-10.
    - Done when: unit tests pass in `backend/tests/unit/schemas/test_override_dto.py`: `test_req_over_04_1_confirmed_is_required`, `test_req_over_04_3_confirmed_accepts_only_boolean_true`, `test_req_over_05_1_justification_is_required`, `test_req_over_05_5_justification_is_trimmed_before_the_length_check`, `test_req_over_05_4_justification_of_501_characters_is_refused`, `test_req_over_06_1_rule_codes_is_required_and_may_be_empty`, `test_req_over_06_10_unknown_rule_code_is_refused`, `test_req_over_13_2_unknown_key_is_refused`, `test_req_over_06_12_result_fields_are_always_present_with_codes_sorted_r1_to_r4`.
    - _Requirements: REQ-OVER-04.1, REQ-OVER-04.3, REQ-OVER-05.1, REQ-OVER-05.4, REQ-OVER-05.5, REQ-OVER-06.1, REQ-OVER-06.10, REQ-OVER-06.12, REQ-OVER-13.2_

  - [ ] 2.2 [T-OVER-09] Parity test: `evaluate` against `OverrideRequest`
    - Build: `backend/tests/unit/test_override_request_parity.py`: over the grid of inputs of design 10.1 where D5 and D7 give no fault, `OverrideRequest.model_validate(raw, strict=True)` succeeds, and for every input with a fault it raises. Covers every Justification boundary, `confirmed` values, `rule_codes` values, missing and unknown keys. Test code only; if the two disagree, fix the check that is wrong.
    - Design: 2.4 (last paragraph), 10.1 (Parity row).
    - Depends on: T-OVER-04, T-OVER-08.
    - Done when: `test_req_over_04_3_parity_confirmation_values_agree`, `test_req_over_05_4_parity_justification_boundaries_agree`, `test_req_over_06_10_parity_rule_code_values_agree`, `test_req_over_13_2_parity_missing_and_unknown_keys_agree` and `test_req_over_13_3_parity_partial_override_objects_are_refused_by_both` pass.
    - _Requirements: REQ-OVER-04.2, REQ-OVER-04.3, REQ-OVER-05.2, REQ-OVER-05.4, REQ-OVER-06.10, REQ-OVER-13.2, REQ-OVER-13.3, REQ-OVER-13.4_

  - [ ] 2.3 [T-OVER-10] `EmergencyOverrideDetails`
    - Build: extend `backend/app/schemas/override.py`: `EmergencyOverrideDetails` with the nine fields of design 4.2 (`covered_action`, `schedule_status`, `weekly_schedule_id`, `shift_slot_id`, `employee_id`, `previous_employee_id`, `handoff_offer_id`, `rule_codes` sorted R1 to R4, `justification` 1 to 500 characters), `extra="forbid"`, user IDs only, no name or email field. `audit-log` registers this class for the action `EMERGENCY_OVERRIDE`.
    - Design: 2.4, 4.2.
    - Depends on: T-OVER-01, T-PLAT-13.
    - Done when: unit tests pass: `test_req_over_09_3_details_hold_action_status_schedule_slot_and_employee`, `test_req_over_09_4_details_hold_the_codes_and_an_empty_list_for_an_empty_set`, `test_req_over_09_5_details_hold_the_justification_of_1_to_500_characters`, `test_req_over_09_12_details_hold_previous_and_new_employee_and_none_for_unassign`, `test_req_over_09_11_details_for_publish_have_no_slot_and_no_employee`, `test_req_over_09_6_details_have_no_field_for_a_name_or_an_email`, `test_req_over_09_6_unknown_field_is_refused`, `test_req_over_09_9_details_json_round_trip_for_each_covered_action` (serialise, parse, equal); plus a schema check that the example of design 4.2 validates.
    - _Requirements: REQ-OVER-05.6, REQ-OVER-09.3, REQ-OVER-09.4, REQ-OVER-09.5, REQ-OVER-09.6, REQ-OVER-09.9, REQ-OVER-09.11, REQ-OVER-09.12, NFR-PRIV-01.1_

- [ ] 3. Model and repository for `publication_override_employees`

  - [ ] 3.1 [T-OVER-11] ORM class `PublicationOverrideEmployee`
    - Build: `backend/app/models/publication_override_employee.py` (`PublicationOverrideEmployee`: `weekly_schedule_id`, `employee_id`, composite primary key) as in platform design 5.3, unchanged, on the declarative base of `T-PLAT-24`. No logic and no new migration.
    - Design: 2.3, 2.5.
    - Depends on: T-PLAT-24, T-PLAT-27.
    - Done when: `backend/tests/integration/test_override_model.py`: `test_req_over_08_1_model_columns_and_primary_key_match_the_migrated_table` (compares the class with `information_schema` of the test database; the allowlist test `T-PLAT-29` stays green).
    - _Requirements: REQ-OVER-08.1_

  - [ ] 3.2 [T-OVER-12] `publication_override_repository`
    - Build: `backend/app/repositories/publication_override_repository.py`: `add_employees(session, *, weekly_schedule_id, employee_ids)` as `INSERT ... ON CONFLICT DO NOTHING` through the ORM class; an empty iterable runs no statement. No commit, no decision. The application role holds `SELECT, INSERT` only (`T-PLAT-30`).
    - Design: 2.3, 2.5.
    - Depends on: T-OVER-11, T-PLAT-14, T-PLAT-30.
    - Done when: integration tests pass in `backend/tests/integration/test_publication_override_repository.py` as the application user: `test_req_over_08_1_add_employees_inserts_one_row_per_distinct_employee`, `test_req_over_08_1_adding_the_same_employee_twice_keeps_one_row`, `test_req_over_08_1_empty_employee_list_writes_nothing`, `test_req_over_08_5_rolled_back_session_leaves_no_row`, `test_req_over_08_1_application_role_cannot_update_or_delete_rows`.
    - _Requirements: REQ-OVER-08.1, REQ-OVER-08.5_

- [ ] 4. Service: `override_service.decide` and `apply`

  - [ ] 4.1 [T-OVER-13] `OverrideService.decide`
    - Build: `backend/app/services/override_service.py` (part 1): class `OverrideService(audit, publication_repo)` with `decide(*, actor, action, schedule_status, body, violations, target, now) -> OverrideOutcome` exactly as design 2.2; it takes no session and writes nothing. D0 first (`ForbiddenError` when `actor.system_role` is not `SHIFT_MANAGER`); then `domain.override.evaluate(raw_override=body.peek("override"), ...)` and the mapping of design 3.2: `NOT_REQUESTED` and `NORMAL_ACTION` returned as outcomes, `CONFLICT_STATE` and `CONFLICT_PAST_SLOT` as `ConflictError`, `INVALID_INPUT` as `ValidationFailedError(fields=faults)`, `MISMATCH` as `OverrideMismatchError` with all current Violations through the mapper of `T-RULE-15` (an empty list when there is none), `ACCEPTED` returned with its outcome. A provider function builds the service per request, as the other services (platform design 4.4). The service never logs `body` or the Justification.
    - Design: 2.2, 3.1 (D0), 3.2, Error Handling.
    - Depends on: T-OVER-04, T-OVER-08, T-PLAT-12, T-PLAT-16, T-AUTH-06, T-RULE-15.
    - Done when: unit tests pass in `backend/tests/unit/services/test_override_service.py` with a fake `DeferredBody`: `test_req_over_01_1_employee_gets_forbidden_even_with_a_valid_override`, `test_req_over_01_2_hr_admin_gets_forbidden_even_with_a_valid_override`, `test_req_over_01_3_employee_with_a_mismatch_and_a_bad_justification_still_gets_forbidden`, `test_req_over_01_4_shift_manager_continues_to_the_other_checks`, `test_req_over_01_5_decide_takes_the_approver_from_the_actor_and_ignores_an_approver_key_in_the_body`, `test_req_over_13_5_no_override_returns_not_requested`, `test_req_over_13_1_decide_reads_the_override_with_peek_and_never_parses_the_body`, `test_req_over_06_5_mismatch_raises_override_mismatch_with_all_current_violations`, `test_req_over_06_7_mismatch_without_violations_carries_an_empty_list`, `test_req_over_12_6_conflict_raises_conflict_error_before_validation_error`, `test_req_over_05_2_invalid_input_raises_validation_failed_with_the_field_names`, `test_req_over_06_8_the_mapping_is_the_same_for_all_three_actions`, `test_req_over_05_6_decide_logs_neither_the_body_nor_the_justification` (log capture of `T-PLAT-41`).
    - _Requirements: REQ-OVER-01.1, REQ-OVER-01.2, REQ-OVER-01.3, REQ-OVER-01.4, REQ-OVER-01.5, REQ-OVER-05.6, REQ-OVER-06.5, REQ-OVER-06.7, REQ-OVER-06.8, REQ-OVER-12.6, REQ-OVER-13.1, REQ-OVER-13.5_

  - [ ] 4.2 [T-OVER-14] `OverrideService.apply`: the `EMERGENCY_OVERRIDE` entry
    - Build: extend `backend/app/services/override_service.py`: `apply(session, *, actor, outcome, action, target, violations, now) -> None` as design 2.2. It does nothing unless `outcome.kind` is `ACCEPTED`. For `ACCEPTED` it builds `EmergencyOverrideDetails` (`previous_employee_id` from `target.slot.assigned_employee_id` read after the caller's lock, `employee_id` and `handoff_offer_id` from `target`, Justification and sorted codes from `outcome`) and calls `AuditWriter.record(session, actor=actor, action=EMERGENCY_OVERRIDE, entity_type=entity_type_for(action), entity_id=<schedule, slot or offer id>, details=..., timestamp=now)`. No commit; actor type `USER` and the actor id come from the session only.
    - Design: 2.2, 4.1, 4.2.
    - Depends on: T-OVER-01, T-OVER-10, T-OVER-13, audit-log: AuditWriter, audit-log: details registry for EMERGENCY_OVERRIDE.
    - Done when: unit tests pass with the recording writer stub: `test_req_over_09_1_accepted_outcome_writes_exactly_one_entry`, `test_req_over_09_8_not_requested_and_normal_action_write_no_entry`, `test_req_over_09_2_entry_has_the_actor_id_and_the_request_time`, `test_req_over_09_9_entry_action_is_emergency_override`, `test_req_over_09_11_entity_is_schedule_slot_or_offer_by_action`, `test_req_over_09_3_details_hold_the_target_slot_and_employee`, `test_req_over_09_12_reassignment_details_hold_previous_and_new_employee`, `test_req_over_09_12_unassignment_details_hold_none_as_new_employee`, `test_req_over_09_4_empty_named_set_in_locked_records_an_empty_code_list`, `test_req_over_05_6_entry_holds_the_trimmed_justification`, `test_req_over_09_6_entry_details_hold_user_ids_and_no_name_or_email`, `test_req_over_09_10_apply_never_writes_schedule_published_or_handoff_approved` (those are the callers').
    - _Requirements: REQ-OVER-05.6, REQ-OVER-09.1, REQ-OVER-09.2, REQ-OVER-09.3, REQ-OVER-09.4, REQ-OVER-09.5, REQ-OVER-09.6, REQ-OVER-09.8, REQ-OVER-09.9, REQ-OVER-09.10, REQ-OVER-09.11, REQ-OVER-09.12_

  - [ ] 4.3 [T-OVER-15] `apply`: `publication_override_employees` rows and the guards
    - Build: extend `OverrideService.apply`: for `PUBLISH` and `ACCEPTED` call `PublicationOverrideRepository.add_employees(session, weekly_schedule_id=..., employee_ids={v.employee_id for v in violations})`; no row for `NORMAL_ACTION`, `NOT_REQUESTED`, S7 or H8. `apply` raises `AssertionError` (mapped to `500`) when `outcome.justification` is `None` for `ACCEPTED` or when `current_codes(violations)` differs from `outcome.rule_codes`, before any write.
    - Design: 2.2 (last bullets), 4.3, 9 (Property 10).
    - Depends on: T-OVER-12, T-OVER-14.
    - Done when: unit tests pass: `test_req_over_08_1_publish_accepted_adds_one_row_per_distinct_employee_in_the_violations`, `test_req_over_08_1_publish_with_two_violations_for_one_employee_adds_one_row`, `test_req_over_06_12_publish_normal_action_adds_no_row`, `test_req_over_08_2_assign_and_approve_add_no_row`, `test_req_over_09_8_apply_with_a_missing_justification_raises_assertion_error_and_writes_nothing`, `test_req_over_09_8_apply_with_codes_that_differ_from_the_violations_raises_assertion_error_and_writes_nothing`, `test_req_over_10_1_a_failing_row_insert_raises_after_the_entry_and_the_caller_rolls_back` (the rollback itself is proven in `T-OVER-25`).
    - _Requirements: REQ-OVER-06.12, REQ-OVER-08.1, REQ-OVER-08.2, REQ-OVER-09.8, REQ-OVER-10.1_

- [ ] 5. Integration tests per caller and schedule state

  - [ ] 5.1 [T-OVER-16] Replace the stubs and test the requests without an override
    - Build: `backend/tests/integration/test_override_hooks.py`: wire the real `OverrideService` into `assignment_service` (`T-SCHED-21`), `lifecycle_service` (`T-SCHED-29`) and `handoff_service` (`T-HANDOFF-14`) and delete the stub `override_service` under `backend/tests/support/` once the tests of those tasks pass with the real one (the stub tests stay as they are); a signature test compares `decide` and `apply` with weekly-schedule design 2.5 and shift-handoffs design 5.2 and 5.4 with `inspect.signature`; tests for requests with no `override` (the `NOT_REQUESTED` path through each route).
    - Design: 2.2, 3.6, 10.2 (Writes row).
    - Depends on: T-OVER-15, T-SCHED-21, T-SCHED-29, T-SCHED-38, T-SCHED-39, T-HANDOFF-14, T-HANDOFF-32, T-PLAT-42.
    - Done when: integration tests pass: `test_req_over_02_2_decide_and_apply_signatures_match_the_weekly_schedule_hook`, `test_req_over_02_4_decide_and_apply_signatures_match_the_shift_handoffs_hook`, `test_req_over_07_1_published_assignment_with_violations_and_no_override_gives_422_rule_violation_with_all_violations`, `test_req_over_07_1_publish_with_violations_and_no_override_gives_422_rule_violation`, `test_req_over_07_1_approval_with_violations_and_no_override_gives_422_rule_violation`, `test_req_over_07_2_a_blocked_request_changes_nothing_and_writes_no_emergency_override_entry`, `test_req_over_07_3_locked_assignment_without_override_gives_409`, `test_req_over_13_5_a_request_with_no_override_field_is_handled_as_a_request_without_an_override`.
    - _Requirements: REQ-OVER-02.1, REQ-OVER-02.2, REQ-OVER-02.3, REQ-OVER-02.4, REQ-OVER-07.1, REQ-OVER-07.2, REQ-OVER-07.3, REQ-OVER-13.5_

  - [ ] 5.2 [T-OVER-17] S7 in `PUBLISHED`: every case of design 3.3 rows 3 to 8
    - Build: `backend/tests/integration/test_override_assignment_published.py` through route S7 (`T-SCHED-38`, service `T-SCHED-21`) with `client_as(shift_manager)`, `FakeClock` and factories: slot start boundary at `instants_around(S)` with equal sets and with a mismatch; `422` for an unknown code (row 4); mismatch (row 5); invalid Confirmation or Justification (row 6); accepted with `override_applied: true` and the codes sorted (row 7); override sent but not needed (row 8, `override_applied: false`, no entry). Test code only.
    - Design: 3.3, 4.1 (row `ASSIGN`), 4.4, 6, 10.2 (Time boundary, Writes, "Override sent but not needed").
    - Depends on: T-OVER-16.
    - Done when: integration tests pass: `test_req_over_03_1_slot_starting_in_one_second_is_accepted`, `test_req_over_03_1_slot_starting_now_gives_409_conflict_and_changes_nothing`, `test_req_over_03_1_slot_started_one_second_ago_gives_409_conflict`, `test_req_over_12_7_started_slot_with_a_mismatch_gives_409_conflict_not_override_mismatch`, `test_req_over_06_10_unknown_rule_code_gives_422_validation_error_with_the_field`, `test_req_over_06_5_different_codes_give_409_override_mismatch_with_all_violations`, `test_req_over_12_6_mismatch_with_a_501_character_justification_gives_409`, `test_req_over_05_4_501_character_justification_with_equal_sets_gives_422`, `test_req_over_04_2_missing_confirmation_with_equal_sets_gives_422`, `test_req_over_08_2_accepted_override_saves_the_assignment_with_violations`, `test_req_over_09_1_accepted_override_writes_one_emergency_override_entry_for_the_slot`, `test_req_over_09_6_p10_flag_assigned_via_override_is_true_for_the_new_employee`, `test_req_over_06_12_empty_set_and_no_violation_is_a_normal_action_without_an_entry`, `test_req_over_06_9_the_policy_in_force_at_the_start_of_validation_decides_the_violation_set`.
    - _Requirements: REQ-OVER-02.2, REQ-OVER-03.1, REQ-OVER-03.5, REQ-OVER-04.2, REQ-OVER-05.4, REQ-OVER-06.5, REQ-OVER-06.9, REQ-OVER-06.10, REQ-OVER-06.12, REQ-OVER-08.2, REQ-OVER-09.1, REQ-OVER-12.6, REQ-OVER-12.7_

  - [ ] 5.3 [T-OVER-18] S7 in `LOCKED` and the offer cancellation
    - Build: `backend/tests/integration/test_override_assignment_locked.py` through S7: assign, reassign and unassign in `LOCKED` with an empty and a non-empty set (rows 9 and 10); the slot start boundary; the flag after an unassignment; an active Handoff Offer on the slot (`T-HANDOFF-17`, `T-HANDOFF-18`, `T-SCHED-23`): the order of `seq` is `HANDOFF_CANCELLED` then `EMERGENCY_OVERRIDE`; the same Employee kept leaves the offer; a refused override leaves the offer in its state. Test code only.
    - Design: 3.3 (rows 9, 10), 4.4, 4.5, 10.2 (States, Writes).
    - Depends on: T-OVER-16, T-HANDOFF-17, T-HANDOFF-18, T-SCHED-23.
    - Done when: integration tests pass: `test_req_over_02_3_locked_reassignment_with_equal_non_empty_sets_is_accepted`, `test_req_over_06_6_locked_assignment_with_empty_set_and_no_violation_is_accepted`, `test_req_over_09_4_locked_empty_set_entry_has_an_empty_code_list`, `test_req_over_08_3_locked_unassignment_is_saved_and_flag_is_false_and_the_entry_is_written`, `test_req_over_09_12_locked_unassignment_entry_has_the_previous_employee_and_no_new_employee`, `test_req_over_02_5_locked_change_on_a_started_slot_gives_409_conflict`, `test_req_over_11_1_override_reassignment_cancels_the_active_offer_with_source_system`, `test_req_over_11_1_open_and_claimed_offers_are_both_cancelled`, `test_req_over_11_2_the_manager_assignment_stays_after_the_offer_is_cancelled`, `test_req_over_10_4_cancellation_entry_and_override_entry_are_written_in_one_transaction_in_that_order`, `test_req_over_11_3_a_refused_override_leaves_the_offer_open_or_claimed`, `test_req_over_11_1_same_employee_kept_by_an_override_keeps_the_offer`.
    - _Requirements: REQ-OVER-02.3, REQ-OVER-02.5, REQ-OVER-06.6, REQ-OVER-08.3, REQ-OVER-09.4, REQ-OVER-09.12, REQ-OVER-10.4, REQ-OVER-11.1, REQ-OVER-11.2, REQ-OVER-11.3_

  - [ ] 5.4 [T-OVER-19] Refused states on the three routes
    - Build: `backend/tests/integration/test_override_states.py`: S7 in `DRAFT` and `OPEN_FOR_AVAILABILITY` with an override; `COMPLETED` on S7, S9 and H8 with matching and with differing sets; S9 outside `OPEN_FOR_AVAILABILITY`; H8 in `LOCKED` with the offer `CLAIMED` (accepted). Each refusal compares the rows of `weekly_schedules`, `shift_slots`, `handoff_offers`, `publication_override_employees` and `audit_log_entries` before and after. Test code only.
    - Design: 3.3 (rows 1, 2), 3.4 (row 1), 3.5 (rows 1, 2), 10.2 (States row).
    - Depends on: T-OVER-16, T-SCHED-39, T-HANDOFF-32.
    - Done when: integration tests pass: `test_req_over_02_7_assignment_override_in_draft_gives_409_and_changes_nothing`, `test_req_over_02_7_assignment_override_in_open_for_availability_gives_409_and_changes_nothing`, `test_req_over_03_3_completed_schedule_gives_409_on_s7_s9_and_h8_with_matching_sets`, `test_req_over_03_4_completed_schedule_with_a_mismatch_still_gives_409_conflict`, `test_req_over_08_5_publish_override_on_a_published_schedule_gives_409`, `test_req_over_12_6_draft_assignment_with_a_missing_confirmation_gives_409`, `test_req_over_08_5_a_refused_state_writes_no_entry_and_no_publication_override_row`.
    - _Requirements: REQ-OVER-02.7, REQ-OVER-03.3, REQ-OVER-03.4, REQ-OVER-08.5, REQ-OVER-12.6_

  - [ ] 5.5 [T-OVER-20] S9: publication with an override
    - Build: `backend/tests/integration/test_override_publication.py` through S9 (`T-SCHED-39`, services `T-SCHED-28`, `T-SCHED-29`): rows 2 to 7 of design 3.4 (violation on a slot starting at, before and after `now`; unknown code; mismatch with all current Violations; invalid Confirmation; accepted; both sets empty); the cap snapshot and state unchanged on every refusal; the rows of `publication_override_employees`; `SCHEDULE_PUBLISHED` and `EMERGENCY_OVERRIDE` as two entries with the same `timestamp_utc`. Test code only.
    - Design: 3.4, 4.1, 4.3, 9 (Property 10), 10.2.
    - Depends on: T-OVER-16, T-OVER-15.
    - Done when: integration tests pass: `test_req_over_03_7_violation_on_a_slot_starting_one_second_ago_gives_409_and_keeps_open_for_availability`, `test_req_over_03_7_violation_on_a_slot_starting_now_gives_409_and_stores_no_snapshot`, `test_req_over_03_7_violations_on_future_slots_only_are_accepted`, `test_req_over_03_8_past_slot_conflict_beats_a_mismatch`, `test_req_over_06_5_publish_mismatch_returns_all_current_violations_and_publishes_nothing`, `test_req_over_08_1_accepted_override_publishes_with_violations`, `test_req_over_08_1_publication_override_rows_hold_the_distinct_employees_of_the_violations`, `test_req_over_09_10_schedule_published_and_emergency_override_are_two_entries_with_equal_timestamps`, `test_req_over_09_11_entry_entity_is_the_weekly_schedule`, `test_req_over_06_12_publish_with_empty_set_and_no_violation_is_a_normal_action_without_rows_or_override_entry`, `test_req_over_08_5_a_refused_publish_leaves_no_publication_override_row`.
    - _Requirements: REQ-OVER-02.1, REQ-OVER-03.7, REQ-OVER-03.8, REQ-OVER-06.5, REQ-OVER-06.12, REQ-OVER-08.1, REQ-OVER-08.5, REQ-OVER-09.10, REQ-OVER-09.11_

  - [ ] 5.6 [T-OVER-21] H8: approval with an override
    - Build: `backend/tests/integration/test_override_approval.py` through H8 (`T-HANDOFF-32`, services `T-HANDOFF-13`, `T-HANDOFF-14`, `T-SCHED-31`): rows 3 to 8 of design 3.5; the shift start boundary at `instants_around(S)`; offer stays `CLAIMED` on a refusal; the Claimant, not the Offering Employee, has `assigned_via_override`; `HANDOFF_APPROVED` and `EMERGENCY_OVERRIDE` as two entries; H8 never cancels an offer. Test code only.
    - Design: 3.5, 4.1, 4.4, 4.5, 10.2.
    - Depends on: T-OVER-16, T-SCHED-31.
    - Done when: integration tests pass: `test_req_over_03_2_started_slot_with_matching_set_gives_409_and_offer_stays_claimed`, `test_req_over_03_2_slot_starting_in_one_second_is_accepted`, `test_req_over_12_7_started_slot_with_a_mismatch_gives_409_conflict`, `test_req_over_06_5_approval_mismatch_gives_409_override_mismatch_and_keeps_the_assignment`, `test_req_over_05_2_empty_justification_with_equal_sets_gives_422_and_keeps_the_offer_claimed`, `test_req_over_08_4_accepted_override_approves_despite_violations_and_transfers_the_shift`, `test_req_over_09_10_handoff_approved_and_emergency_override_are_two_entries`, `test_req_over_09_11_entry_entity_is_the_handoff_offer`, `test_req_over_09_12_entry_details_hold_the_offering_employee_as_previous_and_the_claimant_as_new`, `test_req_over_11_4_approval_with_an_override_does_not_cancel_any_offer`, `test_req_over_06_12_approval_with_empty_set_and_no_violation_is_a_normal_action_without_an_entry`, `test_req_over_08_4_flag_is_true_for_the_claimant_and_false_for_a_normal_transfer`.
    - _Requirements: REQ-OVER-02.4, REQ-OVER-03.2, REQ-OVER-05.2, REQ-OVER-06.5, REQ-OVER-06.12, REQ-OVER-08.4, REQ-OVER-09.10, REQ-OVER-09.11, REQ-OVER-09.12, REQ-OVER-11.4, REQ-OVER-12.7_

  - [ ] 5.7 [T-OVER-22] A violation set that changed after the Shift Manager looked
    - Build: `backend/tests/integration/test_override_mismatch_after_commit.py`: on S7, S9 and H8 another assignment of the Employee commits (through the services of `T-SCHED-20` or `T-SCHED-31`) so that a second code appears, or one that removes the named code, before the override request; the request gets `409 OVERRIDE_MISMATCH` with all current Violations, also with an empty list when none is left; nothing changes. A request that arrives after the winner of a concurrent change finds a started slot or a non-`CLAIMED` offer and gets `409 CONFLICT`. Test code only.
    - Design: 3.2, 5 (first bullet), 10.2 (Mismatch after commit row).
    - Depends on: T-OVER-17, T-OVER-20, T-OVER-21.
    - Done when: integration tests pass: `test_req_over_06_5_a_second_violation_after_the_manager_looked_gives_409_override_mismatch_on_s7`, `test_req_over_06_5_the_same_on_s9`, `test_req_over_06_5_the_same_on_h8`, `test_req_over_06_7_a_removed_violation_gives_409_with_an_empty_violations_list`, `test_req_over_06_8_the_mismatch_response_has_the_same_shape_on_all_three_routes`, `test_req_over_06_9_the_engine_result_is_the_one_read_after_the_locks`, `test_req_over_06_2_the_covered_action_is_revalidated_at_the_time_of_the_request`.
    - _Requirements: REQ-OVER-06.2, REQ-OVER-06.5, REQ-OVER-06.7, REQ-OVER-06.8, REQ-OVER-06.9_

  - [ ] 5.8 [T-OVER-23] Roles, authentication, CSRF and the order of checks
    - Build: `backend/tests/integration/test_override_check_order.py` over S7, S9 and H8 with `client_as(user)`: Employee and HR Admin with every bad input; missing and invalid `X-CSRF-Token`; no session; unknown slot, schedule and offer with a bad Justification; the 12 check-order cases of the table in `requirements.md` (REQ-OVER-12); a test that the approver id never comes from the body. Test code only; fix the route or service if a case fails.
    - Design: 3.1 (D0), 3.2, 10.2 (Roles and order row).
    - Depends on: T-OVER-16, T-SCHED-39, T-HANDOFF-32.
    - Done when: integration tests pass: `test_req_over_01_1_employee_override_gives_403_forbidden_and_changes_nothing`, `test_req_over_01_2_hr_admin_override_gives_403_forbidden_and_changes_nothing`, `test_req_over_01_3_employee_with_a_mismatch_and_a_past_slot_gives_403`, `test_req_over_01_3_hr_admin_with_an_empty_justification_gives_403`, `test_req_over_01_5_an_approver_id_in_the_body_is_refused_and_the_actor_comes_from_the_session`, `test_req_over_12_1_all_three_routes_require_session_csrf_and_role`, `test_req_over_12_2_no_session_with_a_mismatch_gives_401_unauthenticated`, `test_req_over_12_3_missing_csrf_with_an_empty_justification_gives_403_csrf_failed`, `test_req_over_12_4_every_row_of_the_check_order_table`, `test_req_over_12_5_unknown_slot_with_an_empty_justification_gives_404_not_found`, `test_req_over_12_5_unknown_schedule_and_unknown_offer_give_404`, `test_req_over_12_6_past_shift_with_an_empty_justification_gives_409`, `test_req_over_12_7_completed_schedule_with_a_mismatch_gives_409_conflict`.
    - _Requirements: REQ-OVER-01.1, REQ-OVER-01.2, REQ-OVER-01.3, REQ-OVER-01.5, REQ-OVER-12.1, REQ-OVER-12.2, REQ-OVER-12.3, REQ-OVER-12.4, REQ-OVER-12.5, REQ-OVER-12.6, REQ-OVER-12.7_

  - [ ] 5.9 [T-OVER-24] An override sent to an endpoint that is not a Covered Action
    - Build: `backend/tests/integration/test_override_not_covered.py`: a Shift Manager sends a complete `override` object to the Shift Manager routes that are not Covered Actions (S4 add slot, S5 edit slot, S8 open availability, H9 reject, S2 create schedule) and to a path with a body that takes none; each gets `422 VALIDATION_ERROR` through the strict `extra="forbid"` bodies, with the rows unchanged and no entry. Test code only; if a route accepts the key, fix its DTO in the owning spec's task.
    - Design: 1.1 (routes table), 2.4, 10.2.
    - Depends on: T-OVER-16, T-SCHED-37, T-SCHED-39, T-HANDOFF-33.
    - Done when: integration tests pass: `test_req_over_02_6_override_on_add_slot_gives_422_and_changes_nothing`, `test_req_over_02_6_override_on_edit_slot_gives_422`, `test_req_over_02_6_override_on_open_availability_gives_422`, `test_req_over_02_6_override_on_reject_gives_422_and_keeps_the_offer_claimed`, `test_req_over_02_6_override_on_create_schedule_gives_422`, `test_req_over_09_8_a_refused_override_on_a_non_covered_endpoint_writes_no_entry`.
    - _Requirements: REQ-OVER-02.6, REQ-OVER-09.8_

  - [ ] 5.10 [T-OVER-25] Atomicity and "a refused override changes nothing"
    - Build: `backend/tests/integration/test_override_atomicity.py` with the fault injection of `T-PLAT-48` over S7, S9 and H8: a failing insert of the `EMERGENCY_OVERRIDE` entry after the change and the cancellation were written; a failing change; a failing `publication_override_employees` insert; the snapshot helper compares all five tables. A table-driven test runs every refused verdict on every route and compares the snapshot (Property 7). The `500` body is checked with the error-leak scanner of `T-PLAT-45`. Test code only.
    - Design: 4.6, 9 (Properties 7, 8), 10.2 (Writes row).
    - Depends on: T-OVER-17, T-OVER-20, T-OVER-21, T-PLAT-45, T-PLAT-48.
    - Done when: integration tests pass: `test_req_over_10_2_failing_entry_insert_rolls_back_the_change_on_s7_s9_and_h8`, `test_req_over_10_3_failing_change_writes_no_entry`, `test_req_over_10_1_p8_no_table_differs_from_the_snapshot_after_a_failed_audit_insert`, `test_req_over_10_4_failing_entry_insert_also_rolls_back_the_offer_cancellation`, `test_req_over_10_1_failing_publication_override_row_rolls_back_the_publication_and_the_entry`, `test_req_over_10_2_failure_gives_500_internal_error_with_the_fixed_body`, `test_req_over_10_5_failure_response_has_no_stack_trace_sql_or_path`, `test_req_over_08_5_p7_every_refused_verdict_on_every_route_changes_nothing`, `test_req_over_09_8_p7_no_refused_verdict_writes_an_entry`, `test_req_over_11_3_p7_a_refused_override_leaves_every_offer_in_its_state`, `test_nfr_aud_02_1_override_entry_and_change_are_saved_together_or_not_at_all`.
    - _Requirements: REQ-OVER-08.5, REQ-OVER-09.8, REQ-OVER-10.1, REQ-OVER-10.2, REQ-OVER-10.3, REQ-OVER-10.4, REQ-OVER-10.5, REQ-OVER-11.3, NFR-AUD-02.1_

  - [ ] 5.11 [T-OVER-26] Register `EMERGENCY_OVERRIDE` in the audit, privacy and route harnesses
    - Build: add the case `EMERGENCY_OVERRIDE` (actor `USER`; entities `WEEKLY_SCHEDULE`, `SHIFT_SLOT`, `HANDOFF_OFFER`) to the action registry of `T-PLAT-48`; the three override flows to the privacy marker harness of `T-PLAT-46` (a Justification that holds no marker; user markers in names and emails must not appear in the entry, the logs or any error body); override request samples for S7, S9 and H8 to the Route Inventory test of `T-PLAT-44`; a test that no flow logs the Justification. Test code only.
    - Design: 4.2, 2.2 (last bullet), 10.2 (Roles and order, Writes rows).
    - Depends on: T-OVER-16, T-PLAT-44, T-PLAT-46, T-PLAT-48.
    - Done when: integration tests pass: `test_req_over_09_9_registry_case_emergency_override_has_the_action_name_and_three_entity_types`, `test_req_over_09_2_registry_case_actor_is_a_user_id_never_system`, `test_req_over_09_6_entry_holds_user_ids_and_none_of_the_marker_names_or_emails`, `test_req_over_09_7_the_application_role_cannot_update_or_delete_an_override_entry`, `test_nfr_priv_02_2_no_log_record_of_an_override_request_holds_the_justification_or_a_marker`, `test_req_over_12_1_route_inventory_has_override_samples_for_s7_s9_and_h8`.
    - _Requirements: REQ-OVER-09.2, REQ-OVER-09.6, REQ-OVER-09.7, REQ-OVER-09.9, REQ-OVER-12.1, NFR-PRIV-02.2_

- [ ] 6. Concurrency (design 5)

  - [ ] 6.1 [T-OVER-27] S7: override against another change on the same slot
    - Build: `backend/tests/integration/test_override_locks_assignment.py` on the harness of `T-PLAT-47` (10 concurrent requests, 20 repetitions, separate sessions, the `after_lock` probe holds the first contested slot lock): an S7 override against a plain S7 on the same slot; an S7 override against another S7 override on the same slot. Fix the callers if a test shows a missing lock.
    - Design: 5 (table row S7, first bullet), 10.2 (Concurrency row).
    - Depends on: T-OVER-17, T-PLAT-47.
    - Done when: `test_req_over_14_1_override_against_a_plain_assignment_on_one_slot_commits_exactly_one`, `test_req_over_14_1_override_against_an_override_on_one_slot_commits_exactly_one`, `test_req_over_14_3_all_losers_get_409_conflict_and_none_gets_5xx`, `test_req_over_14_1_the_final_state_equals_the_winner_alone`, `test_req_over_14_1_at_most_one_emergency_override_entry_and_none_from_a_loser` and `test_nfr_conc_01_4_no_in_memory_lock_is_used_by_the_override_flow` pass.
    - _Requirements: REQ-OVER-14.1, REQ-OVER-14.3, NFR-CONC-01.1, NFR-CONC-01.4, NFR-CONC-01.5_

  - [ ] 6.2 [T-OVER-28] S9: publication override against an assignment change
    - Build: `backend/tests/integration/test_override_locks_publication.py` on `T-PLAT-47`: an S9 override against an S7 on the same schedule (the S9 locks the schedule and every assigned Employee exclusively); ten concurrent S9 overrides; an S9 override while another transaction holds the schedule guard past `lock_timeout` (`409 CONFLICT`). The snapshot and the validation read the same policy (the policy row is locked `GUARD_SHARE`).
    - Design: 5 (table row S9, third bullet), 10.2 (Concurrency row).
    - Depends on: T-OVER-20, T-PLAT-47.
    - Done when: `test_req_over_14_1_publication_override_against_an_assignment_change_commits_exactly_one`, `test_req_over_14_1_ten_concurrent_publication_overrides_commit_one_and_write_one_entry`, `test_req_over_14_3_losers_get_409_conflict_and_none_gets_5xx`, `test_req_over_14_1_a_guard_lock_not_free_within_lock_timeout_gives_409_conflict_and_no_entry` and `test_nfr_conc_01_5_publication_override_leaves_no_rows_of_a_loser` pass.
    - _Requirements: REQ-OVER-14.1, REQ-OVER-14.3, NFR-CONC-01.1, NFR-CONC-01.5_

  - [ ] 6.3 [T-OVER-29] H8: approval override against reject and cancel on the same offer
    - Build: `backend/tests/integration/test_override_locks_approval.py` on `T-PLAT-47`: an H8 override against H9 (reject) and H10 (cancel) on the same `CLAIMED` offer; an H8 override against a second H8 override; the `after_lock` probe holds the first contested offer lock.
    - Design: 5 (table row H8, first bullet), 10.2 (Concurrency row).
    - Depends on: T-OVER-21, T-PLAT-47.
    - Done when: `test_req_over_14_2_approval_override_against_reject_and_cancel_commits_exactly_one`, `test_req_over_14_2_two_approval_overrides_commit_exactly_one`, `test_req_over_14_3_losers_get_409_conflict_and_none_gets_5xx`, `test_req_over_14_2_the_offer_ends_in_the_state_of_the_winner_alone` and `test_req_over_14_2_a_loser_writes_no_emergency_override_entry` pass.
    - _Requirements: REQ-OVER-14.2, REQ-OVER-14.3, NFR-CONC-01.1, NFR-CONC-01.5_

  - [ ] 6.4 [T-OVER-30] Decision after the locks, scenario registry and four worker processes
    - Build: `backend/tests/integration/test_override_decide_after_lock.py`: a spy on `OverrideService.decide` proves that on S7, S9 and H8 it runs after every lock call (through `after_lock` ordering); add the three override scenarios of `T-OVER-27` to `T-OVER-29` to the concurrency scenario registry of `T-PLAT-47` and run them with `WORKER_PROCESSES=4`. Test code only.
    - Design: 5 (intro, last bullet), 10.2 (Concurrency row, last sentence).
    - Depends on: T-OVER-27, T-OVER-28, T-OVER-29.
    - Done when: `test_req_over_14_1_decide_runs_after_the_slot_lock_on_s7`, `test_req_over_14_1_decide_runs_after_the_schedule_and_employee_locks_on_s9`, `test_req_over_14_2_decide_runs_after_the_offer_lock_on_h8`, `test_nfr_conc_01_1_override_scenarios_pass_with_four_worker_processes` and `test_req_over_14_3_exactly_one_of_two_concurrent_changes_is_committed_with_four_workers` pass.
    - _Requirements: REQ-OVER-14.1, REQ-OVER-14.2, REQ-OVER-14.3, NFR-CONC-01.1, NFR-CONC-01.2_

- [ ] 7. Frontend: `OverrideDialog`

  - [ ] 7.1 [T-OVER-31] `OverrideDialog`: structure, rule list, Confirmation and Justification
    - Build: `frontend/src/types/override.ts` (the `override` object `{confirmed, justification, rule_codes}`) and `frontend/src/components/OverrideDialog.tsx`: one presentational component built on a native `<dialog>` opened with `showModal()`; read-only list "Rules to override" pre-filled from the `violations` prop (distinct `rule_code` values sorted R1 to R4) with the Violation rows below, or "No rule is broken" and `[]` in `LOCKED` with none; a native checkbox "I confirm this Emergency Override. It is recorded in the audit log with my justification."; a labelled textarea through `Field` with the hint "Do not write names or contact details." and a counter "n / 500" of the trimmed length linked with `aria-describedby`; the submit button disabled until the box is checked and the trimmed length is 1 to 500. The component never shows for an Employee or an HR Admin (the opening button is the caller's).
    - Design: 8 (When it opens, Rule Codes, Confirmation, Justification, Container rows).
    - Depends on: T-PLAT-02, T-PLAT-39, T-SCHED-56.
    - Done when: `vitest` tests pass in `frontend/tests/OverrideDialog.test.tsx`: `REQ-OVER-06.1 rule list shows the distinct codes sorted R1 to R4 and sends them as rule_codes`, `REQ-OVER-06.6 locked with no violation shows "No rule is broken" and sends an empty list`, `REQ-OVER-04.1 the confirmation checkbox is required before submit`, `REQ-OVER-05.1 the submit button is disabled while the trimmed justification is empty`, `REQ-OVER-05.4 the counter shows the trimmed length and the button is disabled over 500`, `REQ-OVER-05.5 spaces around a 500 character text do not disable the button`, `REQ-OVER-05.1 the hint "Do not write names or contact details." is linked with aria-describedby`.
    - _Requirements: REQ-OVER-04.1, REQ-OVER-05.1, REQ-OVER-05.4, REQ-OVER-05.5, REQ-OVER-06.1, REQ-OVER-06.6, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 7.2 [T-OVER-32] `OverrideDialog`: submit, mismatch, validation error, conflict, success
    - Build: extend `OverrideDialog.tsx`: submit calls the caller's mutation with the `override` object; `OVERRIDE_MISMATCH` replaces the list with the new `detail.violations`, re-fills `rule_codes`, unchecks the Confirmation, keeps the Justification and shows "The violations changed. Review them and confirm again." in `ErrorSummary`; `VALIDATION_ERROR` shows `fields` (`override.confirmed`, `override.justification`, `override.rule_codes`) under their controls and focuses the first invalid control; `409 CONFLICT`, `403` and `404` show the server message, close the dialog and ask the caller to refetch; `500` shows the generic text and the request ID; success closes the dialog and shows a `role="status"` message "Emergency Override recorded." when `override_applied` is `true`, otherwise the normal success message. The server decides; the UI never computes a rule result.
    - Design: 8 (Submit, `OVERRIDE_MISMATCH`, `VALIDATION_ERROR`, `409`, Success rows).
    - Depends on: T-OVER-31, T-PLAT-36, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-OVER-02.2 submit repeats the request with the override object`, `REQ-OVER-06.5 override mismatch replaces the list, unchecks the confirmation and keeps the justification`, `REQ-OVER-06.7 override mismatch with an empty list shows "No rule is broken"`, `REQ-OVER-04.2 a validation error on override.confirmed shows under the checkbox and focuses it`, `REQ-OVER-05.2 a validation error on override.justification shows under the textarea and focuses it`, `REQ-OVER-06.10 a validation error on override.rule_codes shows the message`, `REQ-OVER-12.6 a 409 conflict shows the server message and closes the dialog`, `REQ-OVER-12.5 a 404 shows the server message and closes the dialog`, `REQ-OVER-10.5 a 500 shows the generic text and the request id and no detail`, `REQ-OVER-08.1 success with override_applied true shows "Emergency Override recorded."`, `REQ-OVER-06.12 success with override_applied false shows the normal success message`.
    - _Requirements: REQ-OVER-02.2, REQ-OVER-04.2, REQ-OVER-05.2, REQ-OVER-06.5, REQ-OVER-06.7, REQ-OVER-06.10, REQ-OVER-06.12, REQ-OVER-08.1, REQ-OVER-10.5, REQ-OVER-12.5, REQ-OVER-12.6, NFR-ACC-01.1_

  - [ ] 7.3 [T-OVER-33] `OverrideDialog`: keyboard use and accessibility
    - Build: component tests in `frontend/tests/OverrideDialogAccessibility.test.tsx` and the registration of the dialog in the label and focus walkers of `T-PLAT-51`: focus moves to the first field on open, Escape closes and returns focus to the button that opened it, Tab order is rule list, checkbox, textarea, submit, cancel; every control has a visible label with text; the focus outline of `index.css` is not removed; the error summary receives focus after a failed submit; no focus trap. Fix `OverrideDialog.tsx` if a check fails.
    - Design: 8 (Container row), platform design 8.6, 8.7.
    - Depends on: T-OVER-32, T-PLAT-51.
    - Done when: `vitest` tests pass: `NFR-ACC-01.1 focus moves to the first field when the dialog opens`, `NFR-ACC-01.1 escape closes the dialog and focus returns to the opening button`, `NFR-ACC-01.1 tab order follows the visual order and the dialog can be left with the keyboard`, `NFR-ACC-02.1 every control has a visible label with text and no placeholder-only label`, `NFR-ACC-03.1 focused controls keep a visible outline`, `REQ-OVER-04.2 the error summary takes focus after a failed submit`.
    - _Requirements: REQ-OVER-04.1, REQ-OVER-05.1, NFR-ACC-01.1, NFR-ACC-02.1, NFR-ACC-03.1_

  - [ ] 7.4 [T-OVER-34] Query keys invalidated after a successful override request
    - Build: `frontend/tests/OverrideInvalidation.test.tsx`: with the mutation hooks of `T-SCHED-45` (S7, S9) and `T-HANDOFF-36` (H8) and a spy on the query client, a successful override request invalidates exactly the keys of the table in design 8 (S7: schedule detail, validation, staffing gaps, `handoff-offers`, `hours-summaries`, `audit-log-entries`; S9: list, detail, validation, staffing gaps, `hours-summaries`, `audit-log-entries`; H8: `handoff-offers`, schedule detail and validation of the offer's schedule, `hours-summaries`, `audit-log-entries`). After `409` or `OVERRIDE_MISMATCH` only the object concerned is refetched. Test code only; fix the hook of the owning task if a key is missing.
    - Design: 8 (query key table and the sentence after it).
    - Depends on: T-OVER-32, T-SCHED-45, T-SCHED-48, T-SCHED-49, T-HANDOFF-36, T-HANDOFF-40.
    - Done when: `vitest` tests pass: `REQ-OVER-08.2 a successful S7 override invalidates the six keys of the table`, `REQ-OVER-08.1 a successful S9 override invalidates the six keys of the table`, `REQ-OVER-08.4 a successful H8 override invalidates the five keys of the table`, `REQ-OVER-06.5 an override mismatch refetches only the object it concerns`, `REQ-OVER-12.6 a 409 conflict refetches only the object it concerns`.
    - _Requirements: REQ-OVER-06.5, REQ-OVER-08.1, REQ-OVER-08.2, REQ-OVER-08.4, REQ-OVER-12.6_

- [ ] 8. End-to-end journeys (Playwright, keyboard only)

  - [ ] 8.1 [T-OVER-35] Journey: assignment with an override
    - Build: `frontend/e2e/override-assignment.spec.ts` (Compose override and login helper of `T-PLAT-50`): on SCR-21 a Shift Manager assigns an Employee in a `PUBLISHED` week who breaks `R3_MIN_REST`; `ViolationList` appears; the Shift Manager opens `OverrideDialog`, ticks the Confirmation, enters a Justification and submits; the shift shows the Employee and the Employee's own view (SCR-10, `T-SCHED-52`) lists it. Keyboard only; each title starts with the REQ ID.
    - Design: 10.3 (Assignment row), 8.
    - Depends on: T-OVER-17, T-OVER-32, T-SCHED-48, T-SCHED-52, T-PLAT-50.
    - Done when: `REQ-OVER-02.2 the assignment is blocked with the violation list and saved after the override`, `REQ-OVER-08.2 the assigned Employee sees the shift in the own schedule` and `REQ-OVER-04.1 the whole journey uses the keyboard only` pass.
    - _Requirements: REQ-OVER-02.2, REQ-OVER-04.1, REQ-OVER-08.2, NFR-ACC-01.1_

  - [ ] 8.2 [T-OVER-36] Journey: publication with an override
    - Build: `frontend/e2e/override-publication.spec.ts`: on SCR-21 a Shift Manager publishes a week that holds violations; the publication is blocked with `ViolationList`; `OverrideDialog` is confirmed and the schedule shows `PUBLISHED`; SCR-24 shows the Override Indicator for the named Employee. Keyboard only; each title starts with the REQ ID.
    - Design: 10.3 (Publication row), 4.3.
    - Depends on: T-OVER-20, T-OVER-32, T-SCHED-49, T-PLAT-50, hours-summary: SCR-24 Override Indicator.
    - Done when: `REQ-OVER-02.1 publication is blocked with the violation list and succeeds after the override`, `REQ-OVER-08.1 the schedule shows PUBLISHED and the hours summary shows the Override Indicator` and `REQ-OVER-04.1 the whole journey uses the keyboard only` pass.
    - _Requirements: REQ-OVER-02.1, REQ-OVER-04.1, REQ-OVER-08.1, NFR-ACC-01.1_

  - [ ] 8.3 [T-OVER-37] Journey: approval with an override
    - Build: `frontend/e2e/override-approval.spec.ts`: a `CLAIMED` offer whose Claimant would break `R4_WEEKLY_CAP`; on SCR-23 the Shift Manager approves, sees `ViolationList`, applies the override in `OverrideDialog` and the shift moves to the Claimant (seen on SCR-10 of both Employees). Keyboard only; each title starts with the REQ ID. It differs from `T-HANDOFF-45` (rule `R3_MIN_REST`, checks the approval only) by the rule code and by the check of the transfer.
    - Design: 10.3 (Approval row), 8.
    - Depends on: T-OVER-21, T-OVER-32, T-HANDOFF-39, T-HANDOFF-40, T-PLAT-50.
    - Done when: `REQ-OVER-02.4 approval is blocked by R4_WEEKLY_CAP and succeeds after the override`, `REQ-OVER-08.4 the shift moves to the Claimant and leaves the Offering Employee` and `REQ-OVER-04.1 the whole journey uses the keyboard only` pass.
    - _Requirements: REQ-OVER-02.4, REQ-OVER-04.1, REQ-OVER-08.4, NFR-ACC-01.1_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1", "3.1", "7.1"] },
  { "id": 1, "tasks": ["1.2", "1.3", "2.3", "3.2", "7.2"] },
  { "id": 2, "tasks": ["1.4", "7.3", "7.4"] },
  { "id": 3, "tasks": ["1.5", "1.6", "1.7", "2.2", "4.1"] },
  { "id": 4, "tasks": ["4.2"] },
  { "id": 5, "tasks": ["4.3"] },
  { "id": 6, "tasks": ["5.1"] },
  { "id": 7, "tasks": ["5.2", "5.3", "5.4", "5.5", "5.6", "5.8", "5.9", "5.11"] },
  { "id": 8, "tasks": ["5.7", "5.10", "6.1", "6.2", "6.3", "8.1", "8.2", "8.3"] },
  { "id": 9, "tasks": ["6.4"] }
]
}
```

## Requirement Coverage

Every acceptance criterion `REQ-OVER-nn.m` appears in at least one `_Requirements_` tag above. The table lists the parent requirements and the tasks whose tags hold their criteria.

| Requirement | Task IDs |
| --- | --- |
| REQ-OVER-01 Only a Shift Manager | T-OVER-13, T-OVER-23 |
| REQ-OVER-02 Covered Actions | T-OVER-01, T-OVER-02, T-OVER-05, T-OVER-16, T-OVER-17, T-OVER-18, T-OVER-19, T-OVER-20, T-OVER-21, T-OVER-24, T-OVER-32, T-OVER-35, T-OVER-36, T-OVER-37 |
| REQ-OVER-03 Past shift, `COMPLETED` | T-OVER-02, T-OVER-05, T-OVER-06, T-OVER-17, T-OVER-19, T-OVER-20, T-OVER-21 |
| REQ-OVER-04 Confirmation | T-OVER-03, T-OVER-06, T-OVER-08, T-OVER-09, T-OVER-17, T-OVER-31, T-OVER-32, T-OVER-33, T-OVER-35, T-OVER-36, T-OVER-37 |
| REQ-OVER-05 Justification | T-OVER-03, T-OVER-04, T-OVER-06, T-OVER-08, T-OVER-09, T-OVER-10, T-OVER-13, T-OVER-14, T-OVER-17, T-OVER-21, T-OVER-31, T-OVER-32, T-OVER-33 |
| REQ-OVER-06 Named Rule Codes and re-validation | T-OVER-01, T-OVER-03, T-OVER-04, T-OVER-05, T-OVER-06, T-OVER-07, T-OVER-08, T-OVER-13, T-OVER-15, T-OVER-17, T-OVER-18, T-OVER-20, T-OVER-21, T-OVER-22, T-OVER-31, T-OVER-32, T-OVER-34 |
| REQ-OVER-07 Blocked without override | T-OVER-16 |
| REQ-OVER-08 Accepted override applies the change | T-OVER-11, T-OVER-12, T-OVER-15, T-OVER-17, T-OVER-18, T-OVER-19, T-OVER-20, T-OVER-21, T-OVER-25, T-OVER-32, T-OVER-34, T-OVER-35, T-OVER-36, T-OVER-37 |
| REQ-OVER-09 Audit Log Entry | T-OVER-10, T-OVER-14, T-OVER-15, T-OVER-17, T-OVER-18, T-OVER-20, T-OVER-21, T-OVER-24, T-OVER-25, T-OVER-26 |
| REQ-OVER-10 Saved together | T-OVER-15, T-OVER-18, T-OVER-25, T-OVER-32 |
| REQ-OVER-11 Offer cancellation | T-OVER-18, T-OVER-21, T-OVER-25 |
| REQ-OVER-12 Check order | T-OVER-02, T-OVER-03, T-OVER-04, T-OVER-05, T-OVER-06, T-OVER-07, T-OVER-13, T-OVER-17, T-OVER-21, T-OVER-23, T-OVER-26, T-OVER-32, T-OVER-34 |
| REQ-OVER-13 Recognition, completeness | T-OVER-02, T-OVER-03, T-OVER-06, T-OVER-08, T-OVER-09, T-OVER-13, T-OVER-16 |
| REQ-OVER-14 Concurrent change | T-OVER-27, T-OVER-28, T-OVER-29, T-OVER-30 |
| NFR-REL-03.1 | T-OVER-07 |
| NFR-PRIV-01.1, NFR-PRIV-02.2 | T-OVER-10, T-OVER-26 |
| NFR-AUD-02.1 | T-OVER-25 |
| NFR-CONC-01.1, 01.4, 01.5 | T-OVER-27, T-OVER-28, T-OVER-29, T-OVER-30 |
| NFR-ACC-01.1, 02.1, 03.1 | T-OVER-31, T-OVER-32, T-OVER-33, T-OVER-35, T-OVER-36, T-OVER-37 |
