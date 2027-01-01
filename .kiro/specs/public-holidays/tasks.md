Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-14 | `T-HOL-38` verifies the use of `HolidayFlag` instead of replacing local markup: the screen tasks of weekly-schedule (v1.3) and shift-handoffs (v1.2) now depend on `T-HOL-36` and use it from the start. | Review of v1.0. |
| 2026-12-14 | Initial implementation plan for the `public-holidays` specification: 39 sub-tasks, `T-HOL-01` to `T-HOL-39`. | Tasks phase of `public-holidays` (requirements v1.1, design v1.3, platform design v1.10, platform tasks v1.3, rule-engine tasks v1.1, auth-and-roles tasks v1.1, weekly-schedule tasks v1.2, shift-handoffs tasks v1.1, emergency-override tasks v1.0, audit-log tasks v1.0). |

# Implementation Plan: Public Holidays and the MCP Server

## Overview

This plan builds the holiday part of ShiftFlow: the pure holiday rules, storage with replace-by-year, validation of the untrusted Hebcal response, `HolidayService` with its three hooks, the Manual Refresh route P1, the three read-only tools of `shift-holiday-ops-mcp`, and the holiday part of the screens. It adds no table, column, route, role, environment variable, dependency or error code that the designs do not list.

Reading guide:

- The task ID in square brackets (`T-HOL-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Test names follow platform design 13.5: Python tests start with the lower-case ID (`test_req_hol_05_6_...`), `vitest` and Playwright titles start with the ID.
- "Design" names sections of `.kiro/specs/public-holidays/design.md` unless it says "platform". Section numbers of the Correctness Properties are written "Property n".

Decisions that apply to the whole plan:

1. **The platform base is extended, not rebuilt.** The holiday tables come from `T-PLAT-28` (`T-HOL-01` proves the ORM classes against them). The MCP server skeleton with the token middleware, the read-only engine and the empty `register_tools` is `T-PLAT-34`; `T-HOL-26`, `T-HOL-27` and `T-HOL-28` fill `register_tools`. The backend client is `T-PLAT-35` (`HolidayLookup`, `HolidayRetrievalFailed` with its five reasons, `McpHolidayClient`, `mcp_session.py`, the base of `schemas/holiday.py`, the in-process MCP stub); `T-HOL-10` and `T-HOL-11` extend `schemas/holiday.py`. The Failure Mode harness and its flow registry are `T-PLAT-49` (`StubHolidayLookup`, `httpx.MockTransport`); the end-to-end Compose override with `hebcal-stub` is `T-PLAT-50`. Errors (`T-PLAT-12`), `UnitOfWork` (`T-PLAT-14`), lock helpers and `after_lock` (`T-PLAT-15`), `DeferredBody` (`T-PLAT-16`), `FakeClock` (`T-PLAT-40`), the offline guard (`T-PLAT-41`) and `client_as` (`T-PLAT-42`) are used as they are.
2. **Names that other plans wait for.** Each name is answered by one task here:

   | Name used in another `tasks.md` | Task | Used by |
   | --- | --- | --- |
   | `public-holidays: holiday_service.ensure_years` | `T-HOL-13` (the guarantee that it never raises is built there and proved for every Failure Mode in `T-HOL-14`) | `T-SCHED-15` |
   | `public-holidays: holiday_service.holiday_dates` and `public-holidays: holiday_service.holiday_dates and status_for_years` | `T-HOL-12` | `T-SCHED-16`, `T-HANDOFF-07` |
   | `public-holidays: HolidayStatusRead` | `T-HOL-11` | `T-SCHED-10` |
   | `public-holidays: check_rule_violations tool` | `T-HOL-28` | `T-RULE-41` |
   | `public-holidays: manual holiday refresh (P1) component` | `T-HOL-37` (data function and hook in `T-HOL-35`, route in `T-HOL-18`) | `T-SCHED-47` (SCR-21) |

3. **The three hook signatures stay exactly as in design 2.2** (weekly-schedule design 2.5): `ensure_years(years: set[int]) -> list[HolidayStatusRead]`, `holiday_dates(session, years: set[int]) -> frozenset[date]`, `status_for_years(session, years: set[int], now: datetime) -> list[HolidayStatusRead]`. Weekly-schedule and shift-handoffs test against stubs of these signatures; `T-HOL-17` replaces the stubs with the real `HolidayService` and re-runs the callers' holiday tests by task ID.
4. **The rule logic of `check_rule_violations` belongs to `rule-engine`.** The tool in `T-HOL-28` only loads data through the same repository read methods and calls `domain/rules.evaluate_scope` (`T-RULE-09`) and the mapper `ViolationRead` (`T-RULE-15`). It contains no rule code (design 7.5).
5. **The correctness properties are tested by parametrized pytest tables.** No property-testing library is added (design, Correctness Properties). The properties map to tasks as follows:

   | Property | Task |
   | --- | --- |
   | 1 A failed attempt never changes stored dates | `T-HOL-14` |
   | 2 Success replaces exactly one year | `T-HOL-07` |
   | 3 Status follows the rule | `T-HOL-03` |
   | 4 Flag from the local start date | `T-HOL-05` |
   | 5 Covered years are the years of the seven dates | `T-HOL-02` |
   | 6 Holiday data never changes a schedule result | `T-HOL-23` |
   | 7 The MCP server never writes | `T-HOL-29` |
   | 8 Diagnostics equal the backend | `T-HOL-34` |
   | 9 The token gates everything | `T-HOL-30` |
   | 10 Any invalid response is rejected whole | `T-HOL-09` (provider) and `T-HOL-10` (backend) |

6. **No test reaches the network.** Provider calls use `httpx.MockTransport`, backend calls use `StubHolidayLookup` or the in-process MCP stub (`T-PLAT-35`, `T-PLAT-49`), recorded Hebcal responses live in `backend/tests/fixtures/hebcal/`, and the offline guard of `T-PLAT-41` is active in every Python test (NFR-REL-02).
7. **No audit entry is written by this spec** (REQ-HOL-02.11, REQ-HOL-09.6). P1 has the audit classification `not_audited` in the route table of platform design 6.5.
8. **Boundary cases.** Use the approved tables in `requirements.md` and design 5 and 6.1 as the test baseline. Apply the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) to local start dates, cache age and failed retrievals. Compare each proposal with its requirement before adding tests. See the [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md).
9. **Open questions of the design** (SDK details of R-03; a different Hebcal title in a later recorded year) do not block the plan. If the pinned SDK needs a difference that touches the design, the design gets a new version before the code is merged. A new title only changes `MODERN_PUBLIC_HOLIDAY_TITLES` and the fixtures.

## Tasks

- [ ] 1. ORM models

  - [ ] 1.1 [T-HOL-01] ORM models `PublicHoliday` and `HolidayRetrieval`
    - Build: `backend/app/models/public_holiday.py` (`PublicHoliday`: `id`, `holiday_date`, `name`, `fetched_at`) and `backend/app/models/holiday_retrieval.py` (`HolidayRetrieval`: `calendar_year`, `last_attempt_at`, `last_attempt_succeeded`, `last_success_at`) with the constraint names of platform design 4.3 and 5.3 (`uq_public_holidays_date`, the year `CHECK` of `holiday_retrievals`). No logic and no new migration (`T-PLAT-28`).
    - Design: 1.1, Data Models (4.4), platform 5.3, 5.6.
    - Depends on: T-PLAT-24, T-PLAT-28, T-PLAT-42.
    - Done when: integration tests pass against the migrated schema: `test_req_hol_03_2_orm_columns_equal_the_migrated_columns`, `test_req_hol_03_5_second_row_for_one_date_violates_uq_public_holidays_date`, `test_req_hol_01_9_retrieval_year_outside_2000_to_2100_violates_the_check`, `test_req_hol_03_8_application_role_may_delete_public_holidays_but_not_holiday_retrievals`.
    - _Requirements: REQ-HOL-01.9, REQ-HOL-03.2, REQ-HOL-03.5, REQ-HOL-03.8_

- [ ] 2. Domain: `domain/holiday.py`

  - [ ] 2.1 [T-HOL-02] Valid years and covered years
    - Build: `backend/app/domain/holiday.py` (part 1): `MIN_YEAR`, `MAX_YEAR`, `is_valid_year` (a `bool` is not accepted) and `covered_years(week_start)`, the set of years of `week_start` through `week_start + 6 days` on local calendar dates, over `domain/time_rules.py`. Standard library and `domain/time_rules.py` only; no clock call.
    - Design: 2.2, 3.2.
    - Depends on: T-PLAT-10.
    - Done when: unit tests pass: `test_req_hol_10_12_is_valid_year_at_1999_2000_2100_2101_and_true`, `test_req_hol_01_1_covered_years_of_sunday_2026_12_20_is_2026_only`, `test_req_hol_01_4_covered_years_of_sunday_2026_12_27_are_2026_and_2027`, `test_req_hol_01_4_property_5_covered_years_equal_the_years_of_the_seven_dates_for_every_sunday_2000_to_2100`, `test_req_hol_02_10_is_valid_year_rejects_non_integers`, `test_nfr_rel_03_2_domain_holiday_imports_no_core_module`.
    - _Requirements: REQ-HOL-01.1, REQ-HOL-01.4, REQ-HOL-02.10, REQ-HOL-10.12, NFR-REL-03.2_

  - [ ] 2.2 [T-HOL-03] Status of a year: `FRESH`, `STALE`, `NO_DATA`
    - Build: extend `backend/app/domain/holiday.py`: `STALE_AFTER = timedelta(days=30)`, `HolidayStatus`, frozen `RetrievalState`, `status_of(state, now)` by the four steps of design 6.1 and `needs_retrieval(state, now)` (the status is not `FRESH`). Elapsed UTC seconds, never calendar days. `now` is an argument.
    - Design: 2.2, 6.1.
    - Depends on: T-HOL-02, T-PLAT-40.
    - Done when: unit tests on `FakeClock` instants pass: `test_req_hol_05_6_exactly_30_days_is_not_stale`, `test_req_hol_05_7_30_days_and_one_second_is_stale`, `test_req_hol_05_6_29_days_23_hours_59_minutes_59_seconds_is_not_stale`, `test_req_hol_05_5_failed_last_attempt_is_stale_although_the_success_is_one_day_old`, `test_req_hol_05_8_success_after_a_failed_attempt_is_fresh`, `test_req_hol_01_9_state_without_a_success_is_no_data_and_needs_retrieval`, `test_req_hol_05_1_success_time_after_now_is_fresh`, `test_req_hol_01_2_needs_retrieval_is_true_for_no_data_and_stale`, `test_req_hol_01_3_needs_retrieval_is_false_for_fresh`, `test_req_hol_05_7_stale_after_counts_elapsed_seconds_across_a_daylight_saving_change`, `test_nfr_rel_03_3_status_boundary_one_second_before_at_and_after_30_days`, `test_req_hol_05_1_property_3_status_equals_the_reference_table_for_every_combination`.
    - _Requirements: REQ-HOL-01.2, REQ-HOL-01.3, REQ-HOL-01.9, REQ-HOL-05.1, REQ-HOL-05.5, REQ-HOL-05.6, REQ-HOL-05.7, REQ-HOL-05.8, NFR-REL-03.3_

  - [ ] 2.3 [T-HOL-04] Merge of several events on one date
    - Build: extend `backend/app/domain/holiday.py`: `merge_holidays(items)` (group by date, remove equal names, sort the names by `(casefold, name)`, join with `"; "`, add whole names while the joined text stays within 200 characters, the first name always fits; returns one entry per date).
    - Design: 4.2, 2.2.
    - Depends on: T-HOL-02.
    - Done when: unit tests pass: `test_req_hol_03_5_two_events_on_one_date_give_one_entry`, `test_req_hol_03_5_equal_names_are_kept_once`, `test_req_hol_03_5_names_are_sorted_by_casefold_then_name_and_joined_with_semicolon_space`, `test_req_hol_03_5_joined_name_stops_before_200_characters_and_the_first_name_always_fits`, `test_req_hol_03_5_the_set_of_dates_does_not_depend_on_the_merge`, `test_req_hol_03_6_empty_input_gives_an_empty_mapping`.
    - _Requirements: REQ-HOL-03.5, REQ-HOL-03.6_

  - [ ] 2.4 [T-HOL-05] Holiday Shift flag in the business time zone
    - Build: extend `backend/app/domain/holiday.py`: `is_holiday_shift(start, holiday_dates, tz)` returning `local_date_of(start, tz) in holiday_dates` (`domain/time_rules.py`). Only the start instant is used.
    - Design: 5, 2.2.
    - Depends on: T-HOL-02, T-PLAT-10.
    - Done when: unit tests for the table of design 5 (zone `Asia/Jerusalem`, holiday on D) pass: `test_req_hol_04_1_start_d_0800_is_a_holiday_shift`, `test_req_hol_04_3_start_d_minus_1_2359_is_not_a_holiday_shift`, `test_req_hol_04_1_start_d_0000_is_a_holiday_shift`, `test_req_hol_04_2_slot_from_d_2200_to_d_plus_1_0600_is_a_holiday_shift`, `test_req_hol_04_3_slot_from_d_minus_1_2200_to_d_0600_is_not_a_holiday_shift`, `test_req_hol_04_8_start_d_minus_1_2130_utc_is_local_d_0030_and_flagged`, `test_req_hol_04_7_empty_date_set_gives_false`, `test_req_hol_04_1_property_4_flag_equals_local_start_date_in_the_set_for_every_sunday_week_of_2026_whatever_the_end`.
    - _Requirements: REQ-HOL-04.1, REQ-HOL-04.2, REQ-HOL-04.3, REQ-HOL-04.7, REQ-HOL-04.8_

- [ ] 3. Repository

  - [ ] 3.1 [T-HOL-06] `holiday_repository`: read methods
    - Build: `backend/app/repositories/holiday_repository.py` (part 1, read only): `get_states(session, years) -> dict[int, RetrievalState]` and `list_dates(session, years) -> frozenset[date]` (dates from 1 January to 31 December of the given years). No lock, no commit.
    - Design: 2.2 (repository row).
    - Depends on: T-HOL-01, T-HOL-03, T-PLAT-14.
    - Done when: integration tests pass: `test_req_hol_05_1_get_states_returns_one_state_for_each_stored_year_and_none_for_others`, `test_req_hol_04_1_list_dates_returns_only_dates_of_the_requested_years`, `test_req_hol_04_7_list_dates_without_rows_is_empty`, `test_req_hol_05_10_read_methods_take_no_lock_and_run_in_the_callers_session`.
    - _Requirements: REQ-HOL-04.1, REQ-HOL-04.7, REQ-HOL-05.1, REQ-HOL-05.10_

  - [ ] 3.2 [T-HOL-07] `holiday_repository`: year lock and replace-by-year under L17
    - Build: extend `backend/app/repositories/holiday_repository.py`: `lock_year(session, year, now)` (insert the placeholder `(year, now, false, NULL)` with `ON CONFLICT DO NOTHING`, then `FOR UPDATE` on the row, mode `LEAF` of `lock_guard`, through `after_lock`), `replace_year(session, year, holidays, fetched_at)` (delete the dates of that year, insert one row per merged date) and `mark_attempt(session, year, at, succeeded)` (sets `last_success_at` only on success). No commit.
    - Design: 4.4, 2.2, 3.3.
    - Depends on: T-HOL-04, T-HOL-06, T-PLAT-12, T-PLAT-14, T-PLAT-15.
    - Done when: integration tests pass: `test_req_hol_03_9_lock_year_inserts_the_placeholder_once_and_locks_the_row`, `test_req_hol_03_9_second_session_waits_on_the_year_lock_and_times_out_as_a_conflict`, `test_req_hol_03_8_replace_year_deletes_the_dates_of_the_year_and_inserts_the_merged_ones`, `test_req_hol_03_8_a_date_missing_from_the_new_result_is_no_longer_stored`, `test_req_hol_01_5_replace_year_leaves_every_other_year_untouched`, `test_req_hol_03_6_empty_result_deletes_the_dates_and_records_a_success`, `test_req_hol_03_2_mark_attempt_sets_the_success_time_only_on_success`, `test_req_hol_03_3_rollback_removes_the_placeholder_row`, `test_req_hol_03_5_uq_public_holidays_date_rejects_a_duplicate_date`, `test_req_hol_03_2_property_2_success_replaces_exactly_one_year_and_the_status_is_fresh` (table of stored states and results, including the empty result).
    - _Requirements: REQ-HOL-01.5, REQ-HOL-03.2, REQ-HOL-03.3, REQ-HOL-03.5, REQ-HOL-03.6, REQ-HOL-03.8, REQ-HOL-03.9_

- [ ] 4. Event filter, validation of the untrusted response, DTOs

  - [ ] 4.1 [T-HOL-08] Hebcal event filter and recorded fixtures
    - Build: `backend/app/mcp_server/provider.py` (part 1): `MODERN_PUBLIC_HOLIDAY_TITLES` and `parse_hebcal(payload, start, end) -> list[HolidayItem]` that keeps only the items of the table in design 4.1 (`category` `holiday` with `yomtov` true; Yom HaAtzma'ut by the normalised `title_orig` or `title`; every other `category` ignored without inspecting its other fields). Recorded responses in `backend/tests/fixtures/hebcal/`: the full year 2026, the week 2026-12-27 to 2027-01-02, an empty answer, two events on one date. The fixtures hold no personal data.
    - Design: 4.1, 1.2 (D1, D2), Testing Strategy.
    - Depends on: T-PLAT-34, T-PLAT-35.
    - Done when: unit tests on the fixtures pass: `test_req_hol_10_1_yom_tov_days_of_2026_are_kept`, `test_req_hol_10_1_yom_haatzmaut_is_kept_with_both_apostrophe_spellings`, `test_req_hol_10_1_erev_chol_hamoed_purim_chanukah_fasts_yom_hazikaron_and_herzl_day_are_dropped`, `test_req_hol_10_1_candles_parashat_roshchodesh_and_havdalah_are_ignored_without_inspecting_other_fields`, `test_req_hol_10_3_week_over_a_year_change_keeps_the_holidays_of_both_years`, `test_req_hol_10_2_empty_answer_gives_an_empty_list`, `test_req_hol_10_10_every_kept_item_has_a_date_and_an_english_name`, `test_req_hol_10_1_two_events_on_one_date_stay_two_items_in_the_tool_result`.
    - _Requirements: REQ-HOL-10.1, REQ-HOL-10.2, REQ-HOL-10.3, REQ-HOL-10.10_

  - [ ] 4.2 [T-HOL-09] Validation of the Hebcal response in the MCP server
    - Build: extend `backend/app/mcp_server/provider.py`: the checks of design 4.3 for the layers "shape", "kept items", "name" and "size" (JSON object with `items` a list of at most 2000 objects; `category` a `str`; for kept items `date` a `str` matching `^\d{4}-\d{2}-\d{2}$`, a calendar date inside `[start, end]`, `title` a `str`, `subcat` a `str` or absent, `yomtov` a `bool` or absent; unknown fields dropped; the response `range` field not used; name without characters of Unicode category `Cc`, `Cf`, `Zl`, `Zp`, white space collapsed, length 1 to 200; at most 100 kept items). Any fault rejects the whole response; the tool maps it to `PROVIDER_ERROR` (`T-HOL-26`).
    - Design: 4.3, 1.2 (D9).
    - Depends on: T-HOL-08.
    - Done when: unit tests pass: `test_req_hol_11_3_wrong_type_of_items_category_title_subcat_or_yomtov_rejects_the_whole_response`, `test_req_hol_11_3_date_not_matching_the_pattern_or_not_a_calendar_date_or_outside_the_range_rejects_the_whole_response`, `test_req_hol_10_7_more_than_2000_items_or_more_than_100_kept_items_rejects_the_whole_response`, `test_req_hol_10_7_name_empty_after_cleaning_or_over_200_characters_rejects_the_whole_response`, `test_req_hol_11_3_control_characters_are_removed_and_white_space_is_collapsed_without_truncating`, `test_req_hol_11_4_unknown_fields_are_dropped_and_the_range_field_is_not_used`, `test_req_hol_03_7_non_json_and_non_object_bodies_are_rejected`, `test_req_hol_10_7_property_10_every_single_field_mutation_of_the_valid_recorded_response_is_rejected_with_no_data`.
    - _Requirements: REQ-HOL-03.7, REQ-HOL-10.7, REQ-HOL-11.3, REQ-HOL-11.4_

  - [ ] 4.3 [T-HOL-10] Validation of the tool result in the backend
    - Build: extend `backend/app/schemas/holiday.py` (base from `T-PLAT-35`): strict `HolidayItem` (`date` matching the pattern and parsing, `name` a `str` of 1 to 200 characters without `Cc`, `Cf`, `Zl`, `Zp` characters) and `HolidayLookupResult` (`extra="forbid"`, at most 100 holidays, every date inside the requested year); extend `McpHolidayClient` so that a result that fails validation or has a year mismatch raises `HolidayRetrievalFailed(INVALID_DATA)` before any database write.
    - Design: 4.3 (last row), 3.4, 2.2.
    - Depends on: T-HOL-02, T-HOL-08, T-PLAT-35.
    - Done when: unit tests with the in-process MCP stub pass: `test_req_hol_03_1_backend_checks_types_date_formats_and_bounds_before_storing`, `test_req_hol_03_3_date_outside_the_requested_year_rejects_the_whole_result`, `test_req_hol_03_3_wrong_type_missing_field_and_bad_date_reject_the_whole_result`, `test_req_hol_03_7_unknown_field_name_over_200_characters_and_control_characters_are_rejected`, `test_req_hol_03_3_more_than_100_holidays_is_rejected`, `test_req_hol_03_4_rejected_result_raises_holiday_retrieval_failed_invalid_data`, `test_req_hol_01_10_invalid_result_is_a_failed_retrieval_attempt`, `test_req_hol_03_1_property_10_every_single_field_mutation_of_the_valid_result_is_rejected_by_the_client`.
    - _Requirements: REQ-HOL-01.10, REQ-HOL-03.1, REQ-HOL-03.3, REQ-HOL-03.4, REQ-HOL-03.7_

  - [ ] 4.4 [T-HOL-11] `HolidayStatusRead`, `RefreshRequest` and `RefreshRead`
    - Build: extend `backend/app/schemas/holiday.py`: `HolidayStatusRead` (`calendar_year`, `status` as `FRESH`, `STALE` or `NO_DATA`, `last_success_at`; non-null for `FRESH` and `STALE`, null for `NO_DATA`; no field for the failure reason), `RefreshRequest` (strict `int` that is not a `bool`, 2000 to 2100, `extra="forbid"`) and `RefreshRead` (`calendar_year`, `outcome` as `SUCCEEDED` or `FAILED`, `holiday_status`), all `extra="forbid"` and strict.
    - Design: 6.2, 8.1, 2.2 (schemas row).
    - Depends on: T-HOL-02, T-PLAT-13, T-PLAT-35.
    - Done when: unit tests pass: `test_req_hol_05_3_holiday_status_read_equals_the_payload_of_platform_6_2`, `test_req_hol_05_9_no_data_entry_has_a_null_last_success_at_and_the_other_two_have_a_value`, `test_req_hol_05_3_no_holiday_dto_has_a_failure_reason_field`, `test_req_hol_02_10_refresh_request_accepts_2000_and_2100_and_rejects_1999_and_2101`, `test_req_hol_02_4_refresh_request_rejects_a_string_a_bool_null_a_missing_year_and_an_unknown_field`, `test_req_hol_02_2_refresh_read_outcome_is_succeeded_or_failed_only`, `test_nfr_priv_05_2_no_holiday_dto_has_a_person_or_contact_field`.
    - _Requirements: REQ-HOL-02.2, REQ-HOL-02.4, REQ-HOL-02.10, REQ-HOL-05.3, REQ-HOL-05.9, NFR-PRIV-05.2_

- [ ] 5. `HolidayService`

  - [ ] 5.1 [T-HOL-12] `holiday_dates` and `status_for_years`
    - Build: `backend/app/services/holiday_service.py` (part 1): `HolidayService.__init__(uow, repo, lookup, clock)`, `holiday_dates(session, years)` and `status_for_years(session, years, now)` exactly as in design 2.2. Both run in the caller's session and take no lock. `status_for_years` returns one entry per requested year, ordered by `calendar_year`; a year outside 2000 to 2100 or without a row is `NO_DATA` with `last_success_at` null.
    - Design: 2.2, 5, 6.1, 6.2.
    - Depends on: T-HOL-03, T-HOL-06, T-HOL-11, T-PLAT-14.
    - Done when: integration tests pass: `test_req_hol_04_1_holiday_dates_returns_the_stored_dates_of_the_requested_years`, `test_req_hol_04_7_holiday_dates_is_empty_when_nothing_is_stored`, `test_req_hol_05_3_status_for_years_has_one_entry_per_year_ordered_by_year`, `test_req_hol_05_9_year_without_a_row_is_no_data_with_a_null_last_success_at`, `test_req_hol_05_4_all_fresh_years_give_no_stale_and_no_no_data_entry`, `test_req_hol_05_10_status_uses_the_now_argument_and_starts_no_thread_or_timer`, `test_req_hol_04_6_changed_dates_show_on_the_next_read_and_change_no_schedule_row`, `test_req_hol_05_10_hooks_take_no_lock_and_open_no_transaction`.
    - _Requirements: REQ-HOL-04.1, REQ-HOL-04.6, REQ-HOL-04.7, REQ-HOL-05.3, REQ-HOL-05.4, REQ-HOL-05.9, REQ-HOL-05.10_

  - [ ] 5.2 [T-HOL-13] `ensure_years` and the attempt
    - Build: extend `backend/app/services/holiday_service.py`: `ensure_years(years)` by the three steps of design 3.3 (read the states of the years inside 2000 to 2100 in one short read-only transaction; run `_attempt(year)` for each year with `needs_retrieval` in a local `ThreadPoolExecutor(max_workers=2)`; return `status_for_years` read in a new read-only transaction) and `_attempt(year) -> bool` (`lookup.fetch_year`, then one transaction: `lock_year`, a new `clock.now()` read after the lock is held (D4), `replace_year` and `mark_attempt` or `mark_attempt` only, commit; `ConflictError` from the lock ends the attempt as not stored (D5)). No session or lock is open while the lookup runs. `ensure_years` catches any exception of one year, logs the exception class only, and never raises.
    - Design: 3.1, 3.2, 3.3, 3.5, 1.2 (D4, D5, D6).
    - Depends on: T-HOL-07, T-HOL-10, T-HOL-12, T-PLAT-35, T-PLAT-40, T-PLAT-49.
    - Done when: integration tests with `StubHolidayLookup` and `FakeClock` pass: `test_req_hol_01_2_year_without_holiday_data_gets_one_retrieval_attempt`, `test_req_hol_01_9_never_retrieved_year_gets_an_attempt`, `test_req_hol_01_2_stale_year_gets_an_attempt`, `test_req_hol_01_3_fresh_year_gets_no_attempt`, `test_req_hol_01_4_spanning_week_with_one_fresh_year_makes_an_attempt_for_the_other_year_only`, `test_req_hol_01_5_failure_of_one_year_keeps_the_other_year_stored_and_independent`, `test_req_hol_03_2_success_stores_the_dates_and_the_success_time`, `test_req_hol_03_6_empty_validated_result_is_a_success_with_no_dates_and_status_fresh`, `test_req_hol_01_7_every_attempt_goes_through_the_holiday_lookup_protocol_only`, `test_req_hol_03_2_no_session_or_lock_is_open_while_the_lookup_runs`, `test_req_hol_03_9_attempt_time_is_read_after_the_year_lock_is_held`, `test_req_hol_01_1_years_outside_2000_to_2100_are_never_fetched_and_store_no_row`, `test_req_hol_01_8_ensure_years_never_raises_when_the_lookup_raises_any_exception`.
    - _Requirements: REQ-HOL-01.1, REQ-HOL-01.2, REQ-HOL-01.3, REQ-HOL-01.4, REQ-HOL-01.5, REQ-HOL-01.7, REQ-HOL-01.8, REQ-HOL-01.9, REQ-HOL-03.2, REQ-HOL-03.6_

  - [ ] 5.3 [T-HOL-14] Failure Modes and the time limits of 3.4
    - Build: `backend/tests/integration/test_holiday_failure_modes.py` and any small fix it exposes in `holiday_service` or `McpHolidayClient`: the six Failure Modes of `StubHolidayLookup` (`T-PLAT-49`) plus a lock timeout in the write phase, run against each prior state (`NO_DATA`, `FRESH`, `STALE`) with limits in milliseconds; the limits are constructor arguments of `McpHolidayClient` (default 8 seconds) and `provider.fetch_hebcal` (default 5 seconds); two years run in parallel.
    - Design: 3.3, 3.4, 3.5, Correctness Properties (Property 1).
    - Depends on: T-HOL-13, T-PLAT-49.
    - Done when: the tests pass: `test_req_hol_05_2_property_1_a_failed_attempt_never_changes_the_stored_dates_for_every_failure_mode_and_prior_state`, `test_req_hol_05_9_failed_attempt_with_nothing_stored_gives_no_data`, `test_req_hol_05_5_failed_attempt_after_a_recent_success_gives_stale`, `test_req_hol_06_4_mcp_unreachable_and_token_rejected_are_failed_attempts_and_ensure_years_returns`, `test_req_hol_06_5_provider_timeout_is_a_failed_attempt_and_ensure_years_returns`, `test_req_hol_06_7_call_over_the_limit_ends_as_call_timeout_with_a_millisecond_limit`, `test_req_hol_01_10_invalid_data_is_a_failed_attempt_and_stores_nothing`, `test_req_hol_03_4_every_failure_reason_is_logged_by_reason_only`, `test_req_hol_03_10_lock_timeout_in_the_write_phase_ends_the_attempt_as_not_stored_and_raises_nothing`, `test_nfr_rel_01_2_two_years_run_in_parallel_and_one_call_takes_about_one_lookup`, `test_req_hol_06_7_default_limits_are_5_seconds_for_the_provider_and_8_seconds_for_the_client`, `test_nfr_rel_01_3_stored_dates_are_used_for_flagging_after_a_failure`, `test_nfr_rel_01_1_ensure_years_returns_statuses_for_every_failure_mode`.
    - _Requirements: REQ-HOL-01.10, REQ-HOL-03.4, REQ-HOL-03.10, REQ-HOL-05.2, REQ-HOL-05.5, REQ-HOL-05.9, REQ-HOL-06.4, REQ-HOL-06.5, REQ-HOL-06.7, NFR-REL-01.1, NFR-REL-01.2, NFR-REL-01.3_

  - [ ] 5.4 [T-HOL-15] `HolidayService.refresh`
    - Build: extend `backend/app/services/holiday_service.py`: `refresh(*, actor, body: DeferredBody[RefreshRequest]) -> RefreshRead` (`body.parse()` first, so an invalid year raises `ValidationFailedError` with the field `calendar_year` and makes no attempt; `_attempt(year)`; the status read after the write in a new read-only transaction; `outcome` `SUCCEEDED` or `FAILED`). It reads no Weekly Schedule, accepts any Lifecycle State and never calls `AuditWriter`.
    - Design: 3.1, 3.3, 8.1, 9.2.
    - Depends on: T-HOL-11, T-HOL-13, T-HOL-14, T-PLAT-16.
    - Done when: service tests pass: `test_req_hol_02_1_refresh_makes_an_attempt_although_the_year_is_fresh`, `test_req_hol_02_2_successful_refresh_stores_the_dates_and_returns_succeeded_with_status_fresh`, `test_req_hol_02_3_failed_refresh_returns_failed_and_leaves_the_stored_dates_unchanged`, `test_req_hol_02_4_invalid_year_makes_no_attempt_and_stores_nothing`, `test_req_hol_02_9_refresh_reads_no_weekly_schedule`, `test_req_hol_02_11_refresh_writes_no_audit_entry_for_either_outcome`, `test_req_hol_05_8_later_successful_refresh_ends_the_stale_status`, `test_req_hol_04_6_refresh_changes_dates_and_no_schedule_slot_or_assignment_row`.
    - _Requirements: REQ-HOL-02.1, REQ-HOL-02.2, REQ-HOL-02.3, REQ-HOL-02.4, REQ-HOL-02.9, REQ-HOL-02.11, REQ-HOL-04.6, REQ-HOL-05.8_

  - [ ] 5.5 [T-HOL-16] Lock L17 under concurrent attempts
    - Build: `backend/tests/integration/test_holiday_locks.py` with the `after_lock` probe and the harness of `T-PLAT-47` (separate sessions): two attempts for one year, ten concurrent attempts, a failure that commits after a success, a lock timeout, two years at the same time. Fix `holiday_repository` or `holiday_service` if a test shows a defect.
    - Design: 3.3, 4.4, Testing Strategy (Integration, L17), platform 4.2, 13.4.
    - Depends on: T-HOL-14, T-HOL-15, T-PLAT-47.
    - Done when: the tests pass: `test_req_hol_03_9_two_attempts_for_one_year_both_finish_and_the_data_of_the_last_committed_stays`, `test_req_hol_03_9_a_failure_committed_after_a_success_leaves_the_year_stale`, `test_req_hol_03_10_neither_concurrent_caller_gets_an_error_because_of_the_other`, `test_req_hol_03_10_lock_timeout_gives_a_failed_outcome_and_never_a_conflict`, `test_req_hol_03_9_attempts_for_two_years_do_not_block_each_other`, `test_nfr_conc_01_5_no_unhandled_error_in_20_repetitions_of_ten_concurrent_attempts`.
    - _Requirements: REQ-HOL-03.9, REQ-HOL-03.10, NFR-CONC-01.5_

- [ ] 6. Replacing the stubs of the callers

  - [ ] 6.1 [T-HOL-17] Wire the real `HolidayService` and re-run the callers' holiday tests
    - Build: register `HolidayService` (with `McpHolidayClient` built from the settings, the injectable clock and `UnitOfWork`) at the registration point of `backend/app/main.py` (`T-PLAT-23`), so `schedule_service` and `handoff_service` receive it; delete the stubs of the three hooks that the weekly-schedule and shift-handoffs tests keep under `backend/tests/support/`, so their tests use the real service with `StubHolidayLookup` as the lookup; add `backend/tests/integration/test_holiday_hook_signatures.py`.
    - Design: 2.2 (hooks), 3.1, 8.2, weekly-schedule design 2.5.
    - Depends on: T-HOL-12, T-HOL-13, T-HOL-14, T-SCHED-10, T-SCHED-15, T-SCHED-16, T-SCHED-36, T-SCHED-43, T-HANDOFF-07, T-HANDOFF-20, T-HANDOFF-21, T-PLAT-23, T-PLAT-35.
    - Done when: `test_req_hol_05_3_the_three_hooks_keep_the_signatures_of_weekly_schedule_design_2_5`, `test_req_hol_01_1_schedule_service_and_handoff_service_receive_the_real_holiday_service`, `test_nfr_rel_02_1_real_service_and_client_run_against_the_in_process_stub_with_no_blocked_connection` pass, and the following tests of the callers pass again with the stubs removed: of `T-SCHED-15` `test_req_sched_01_9_holiday_failure_still_creates_the_schedule_and_returns_the_stale_status` and `test_req_sched_01_9_holiday_service_is_called_after_the_commit_with_the_covered_years_and_outside_a_transaction`; of `T-SCHED-36` `test_req_sched_01_1_s2_creates_201_with_holiday_status`; of `T-SCHED-43` `test_req_sched_01_9_s2_gives_201_in_every_holiday_failure_mode`; of `T-SCHED-10` `test_req_sched_14_4_employee_schedule_dto_has_no_cap_snapshot_and_no_holiday_status`; and the full "Done when" lists of `T-SCHED-16`, `T-HANDOFF-07`, `T-HANDOFF-20` and `T-HANDOFF-21`.
    - _Requirements: REQ-HOL-01.1, REQ-HOL-04.1, REQ-HOL-05.3, REQ-HOL-06.1, NFR-REL-02.1_

- [ ] 7. Route P1

  - [ ] 7.1 [T-HOL-18] Route P1: outcomes and access
    - Build: `backend/app/api/public_holidays.py`: `POST /api/v1/public-holidays/refresh`, `roles={SHIFT_MANAGER}`, `route_class` `ShiftFlowRoute`, a `DeferredBody[RefreshRequest]`, one call to `holiday_service.refresh`, response `RefreshRead` with `Cache-Control: no-store`; registration in `backend/app/main.py`. No audit call.
    - Design: 8.1, 2.2 (API row), platform 6.4, 6.5.
    - Depends on: T-HOL-15, T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: route tests with `client_as` pass: `test_req_hol_02_1_p1_valid_year_gives_200_with_a_refresh_read`, `test_req_hol_02_2_p1_success_gives_outcome_succeeded_and_status_fresh`, `test_req_hol_02_3_p1_failed_attempt_gives_200_failed_with_status_stale_or_no_data_for_each_failure_mode`, `test_req_hol_02_5_p1_employee_and_hr_admin_get_403_forbidden_and_no_attempt`, `test_req_hol_02_6_p1_without_a_session_gives_401_unauthenticated_and_no_attempt`, `test_req_hol_02_7_p1_with_a_missing_or_wrong_csrf_token_gives_403_csrf_failed_and_no_attempt`, `test_req_hol_02_9_p1_is_accepted_with_a_schedule_in_each_of_the_five_lifecycle_states`, `test_req_hol_02_11_p1_writes_no_audit_entry_for_either_outcome`, `test_req_hol_03_10_two_concurrent_refreshes_both_return_200`, `test_req_hol_02_2_p1_response_has_cache_control_no_store`.
    - _Requirements: REQ-HOL-02.1, REQ-HOL-02.2, REQ-HOL-02.3, REQ-HOL-02.5, REQ-HOL-02.6, REQ-HOL-02.7, REQ-HOL-02.9, REQ-HOL-02.11, REQ-HOL-03.10_

  - [ ] 7.2 [T-HOL-19] Route P1: body validation and check order
    - Build: `backend/tests/integration/test_p1_validation_and_order.py` and any small fix it exposes in the route or `RefreshRequest`: the boundary table of the calendar year and the check order `401`, `403` (role or CSRF), `422` of design 8.1 (stages 3 to 5 do not apply).
    - Design: 8.1, 2.2, platform 3.1.
    - Depends on: T-HOL-18.
    - Done when: the tests pass: `test_req_hol_02_4_p1_year_1999_and_2101_give_422_validation_error_and_no_attempt`, `test_req_hol_02_10_p1_year_2000_and_2100_make_an_attempt`, `test_req_hol_02_4_p1_string_bool_null_missing_year_unknown_field_empty_body_and_non_json_give_422_with_the_field_calendar_year`, `test_req_hol_02_4_p1_invalid_request_leaves_stored_dates_and_retrieval_rows_unchanged`, `test_req_hol_02_8_p1_no_session_with_an_invalid_body_gives_401`, `test_req_hol_02_8_p1_employee_with_an_invalid_body_gives_403_forbidden`, `test_req_hol_02_8_p1_wrong_csrf_with_a_wrong_role_gives_403_csrf_failed`, `test_req_hol_02_8_p1_shift_manager_with_an_invalid_body_gives_422`, `test_req_hol_02_5_p1_hr_admin_with_an_invalid_body_gives_403_and_not_422`.
    - _Requirements: REQ-HOL-02.4, REQ-HOL-02.5, REQ-HOL-02.8, REQ-HOL-02.10_

  - [ ] 7.3 [T-HOL-20] Register P1 in the shared harnesses
    - Build: add the P1 request samples to the Route Inventory test (`T-PLAT-44`, classification `not_audited`), P1 and a Manual Refresh flow to the privacy marker flow registry (`T-PLAT-46`), and P1 as a flow of the Failure Mode harness (`T-PLAT-49`). The error-leak harness (`T-PLAT-45`) takes the route from the Route Inventory.
    - Design: 8.1, Testing Strategy (Integration, P1), platform 6.5, 13.1.
    - Depends on: T-HOL-18, T-HOL-19, T-PLAT-44, T-PLAT-45, T-PLAT-46, T-PLAT-49.
    - Done when: the shared tests pass with the new entries: `test_nfr_sec_01_2_p1_roles_and_audit_classification_match_the_route_table`, `test_nfr_sec_01_1_p1_without_a_session_gives_401_in_the_route_inventory`, `test_nfr_sec_03_2_p1_unexpected_service_exception_gives_the_fixed_500_body`, `test_nfr_priv_03_3_p1_responses_hold_no_marker_or_secret`, `test_nfr_rel_01_1_p1_gives_200_in_every_failure_mode`, `test_nfr_rel_01_4_p1_gives_no_5xx_in_any_failure_mode`, `test_req_hol_02_11_p1_adds_no_audit_row_in_the_audit_harness`, `test_req_hol_06_2_p1_failed_outcome_does_not_delay_the_response_beyond_9_seconds`.
    - _Requirements: REQ-HOL-02.11, REQ-HOL-06.2, NFR-SEC-01.1, NFR-SEC-01.2, NFR-SEC-03.2, NFR-REL-01.1, NFR-REL-01.4, NFR-PRIV-03.3_

- [ ] 8. Integration with the scheduling flows

  - [ ] 8.1 [T-HOL-21] Retrieval at schedule creation (S2)
    - Build: `backend/tests/integration/test_holiday_schedule_creation.py` through route S2 (`T-SCHED-36`) with the real `HolidayService` and `StubHolidayLookup`; register the flow in the Failure Mode flow registry if `T-SCHED-43` has not. Fix `holiday_service` if a test shows a defect.
    - Design: 3.1, 3.5, 8.2, 9.1, Testing Strategy (Integration, S2).
    - Depends on: T-HOL-17, T-SCHED-36, T-PLAT-49.
    - Done when: the tests pass: `test_req_hol_01_1_s2_for_the_week_of_2026_12_20_asks_for_the_year_2026_only`, `test_req_hol_01_4_s2_for_the_week_of_2026_12_27_evaluates_2026_and_2027_separately`, `test_req_hol_01_3_s2_with_fresh_years_makes_no_attempt`, `test_req_hol_01_2_s2_with_a_never_retrieved_year_makes_an_attempt`, `test_req_hol_01_5_s2_with_one_year_failing_stores_the_other_year_and_creates_the_schedule`, `test_req_hol_01_6_s2_rejected_with_409_or_422_makes_no_attempt`, `test_req_hol_01_8_s2_gives_201_with_the_success_body_in_every_failure_mode`, `test_req_hol_06_1_s2_with_a_failed_retrieval_differs_from_a_fresh_one_only_in_holiday_status`, `test_req_hol_06_2_s2_with_stale_missing_or_running_retrieval_is_not_rejected_or_delayed`, `test_req_hol_05_9_s2_with_a_no_data_year_creates_the_schedule_and_returns_a_no_data_entry`, `test_nfr_rel_01_2_s2_in_every_failure_mode_answers_within_9_seconds`, `test_nfr_rel_01_4_s2_gives_no_5xx_in_any_failure_mode`, `test_nfr_rel_01_5_s2_runs_with_the_mcp_server_stopped`.
    - _Requirements: REQ-HOL-01.1, REQ-HOL-01.2, REQ-HOL-01.3, REQ-HOL-01.4, REQ-HOL-01.5, REQ-HOL-01.6, REQ-HOL-01.8, REQ-HOL-05.9, REQ-HOL-06.1, REQ-HOL-06.2, NFR-REL-01.2, NFR-REL-01.4, NFR-REL-01.5_

  - [ ] 8.2 [T-HOL-22] Holiday flags and `holiday_status` in the responses
    - Build: `backend/tests/integration/test_holiday_flags.py` and `backend/tests/unit/static/test_holiday_flag_schemas.py` (an `ast` scan of the response schemas in `schemas/`, not `mcp_tools.py`, that fails when a model with the fields `start_time`, `end_time` and `required_job_role` has no `is_holiday_shift`). Fix a caller's mapper if a test shows a missing flag.
    - Design: 5 (consumers), 6.2, 6.3, 8.2, Testing Strategy (Integration, flags and visibility).
    - Depends on: T-HOL-17, T-SCHED-36, T-SCHED-41, T-HANDOFF-20, T-HANDOFF-21, T-PLAT-43.
    - Done when: the tests pass: `test_req_hol_04_4_every_response_that_shows_a_slot_carries_is_holiday_shift` (S1 to S3, S7 to S9 results, S11, S12 and the handoff slot DTOs), `test_req_hol_04_4_every_response_schema_with_start_end_and_job_role_has_is_holiday_shift`, `test_req_hol_04_5_the_flag_changes_no_slot_and_no_field_visible_to_an_employee`, `test_req_hol_04_6_a_refresh_changes_the_flag_on_the_next_read_and_no_schedule_row`, `test_req_hol_04_7_slot_in_a_year_without_data_is_not_flagged_and_gives_no_error`, `test_req_hol_05_3_holiday_status_is_present_for_shift_manager_and_hr_admin`, `test_req_hol_05_12_holiday_status_is_absent_for_an_employee`, `test_req_hol_05_4_all_fresh_years_show_no_stale_or_no_data_entry`, `test_req_hol_05_13_hr_admin_gets_the_status_and_p1_gives_403`.
    - _Requirements: REQ-HOL-04.4, REQ-HOL-04.5, REQ-HOL-04.6, REQ-HOL-04.7, REQ-HOL-05.3, REQ-HOL-05.4, REQ-HOL-05.12, REQ-HOL-05.13_

  - [ ] 8.3 [T-HOL-23] Holiday state never blocks scheduling (Property 6)
    - Build: `backend/tests/integration/test_holiday_never_blocks.py` and `backend/tests/unit/static/test_holiday_isolation.py` (`ast`: `domain/rules.py`, `domain/lifecycle.py` and `services/validation_service.py` import nothing from `domain/holiday.py` or `holiday_service`, and no lifecycle function takes a holiday argument). Fix a caller if a test shows a dependency.
    - Design: 3.5, Correctness Properties (Property 6).
    - Depends on: T-HOL-17, T-RULE-18, T-SCHED-04, T-SCHED-12, T-PLAT-43.
    - Done when: the tests pass: `test_req_hol_06_3_property_6_validate_schedule_due_transitions_and_s2_outcome_are_equal_for_none_stale_and_fresh_holiday_data`, `test_req_hol_06_3_validation_returns_the_same_violations_whatever_the_holiday_data`, `test_req_hol_06_6_settle_schedule_gives_the_same_transitions_with_no_holiday_data`, `test_req_hol_06_6_no_lifecycle_function_takes_a_holiday_argument`, `test_req_hol_06_2_rules_lifecycle_and_validation_service_import_nothing_from_the_holiday_modules`, `test_req_hol_06_2_stale_missing_or_running_retrieval_does_not_change_any_validation_or_lifecycle_result`.
    - _Requirements: REQ-HOL-06.2, REQ-HOL-06.3, REQ-HOL-06.6, NFR-REL-01.4_

- [ ] 9. MCP server tools

  - [ ] 9.1 [T-HOL-24] Tool input and output models with strict input validation
    - Build: `backend/app/schemas/mcp_tools.py` (strict, `extra="forbid"`, frozen): `HolidayLookupInput` (dates as strings matching `^\d{4}-\d{2}-\d{2}$` that parse as calendar dates, start not after end, both years 2000 to 2100, at most 366 days counting both ends, equal ends valid), `ScheduleCheckInput` (canonical UUID string), `HolidayLookupOutput`, `StaffingGapItem`, `StaffingGapsOutput`, `RuleViolationsOutput` (with `ViolationRead` of `T-RULE-15`), `ToolError` (`code` one of `VALIDATION_ERROR`, `NOT_FOUND`, `PROVIDER_ERROR`; `message`), and `HolidayItem` shared with `schemas/holiday.py`. No field for a person other than `employee_id` inside `ViolationRead`.
    - Design: 7.2, 7.3, 1.2 (D8).
    - Depends on: T-HOL-02, T-RULE-15, T-PLAT-35.
    - Done when: unit tests pass: `test_req_hol_10_8_start_2026_13_40_and_start_11_12_2026_are_validation_errors`, `test_req_hol_10_14_end_before_start_is_rejected`, `test_req_hol_10_13_range_of_366_days_is_valid_and_367_days_is_rejected`, `test_req_hol_10_13_start_equal_to_end_is_valid`, `test_req_hol_10_12_years_1999_and_2101_are_rejected_and_2000_and_2100_are_accepted`, `test_req_hol_10_8_year_0000_and_non_numeric_dates_are_rejected`, `test_req_hol_11_2_a_missing_argument_is_a_validation_error`, `test_req_hol_09_2_an_extra_argument_is_rejected_by_extra_forbid`, `test_req_hol_12_5_schedule_id_missing_or_not_a_canonical_uuid_is_rejected`, `test_req_hol_13_6_the_same_inputs_are_rejected_for_the_rule_violation_check`, `test_req_hol_11_1_input_types_formats_and_bounds_are_checked_by_the_models_alone`, `test_req_hol_11_4_output_models_carry_only_the_defined_fields`, `test_req_hol_11_5_output_models_have_no_free_text_field_for_instructions`, `test_req_hol_14_2_output_models_have_no_name_email_or_contact_field`.
    - _Requirements: REQ-HOL-09.2, REQ-HOL-10.8, REQ-HOL-10.12, REQ-HOL-10.13, REQ-HOL-10.14, REQ-HOL-11.1, REQ-HOL-11.2, REQ-HOL-11.4, REQ-HOL-11.5, REQ-HOL-12.5, REQ-HOL-13.6, REQ-HOL-14.2_

  - [ ] 9.2 [T-HOL-25] `provider.fetch_hebcal`: one request, 5-second deadline, no PII
    - Build: extend `backend/app/mcp_server/provider.py`: `fetch_hebcal(start, end, base_url, timeout_s=5.0)`: one `httpx` GET to `HEBCAL_API_BASE_URL` with the fixed keys `v=1`, `cfg=json`, `i=on`, `maj=on`, `mod=on`, `leyning=off`, `start`, `end` and no region; `follow_redirects=False`, `trust_env=False`, no cookies, no header other than `Accept` and `User-Agent`; HTTP `200` only; body read as a stream with a limit of 1 MiB; the deadline covers the whole request including the body (`asyncio.timeout`, with `httpx.Timeout` as a second guard); no retry. Create or complete `THIRD_PARTY_NOTICES.md` with the Hebcal REST API entry under CC BY 4.0.
    - Design: 3.4, 4.3 ("transport"), 7.2 (provider call), 7.7, 1.2 (D7).
    - Depends on: T-HOL-09, T-PLAT-34, T-PLAT-41.
    - Done when: unit tests with `httpx.MockTransport` and millisecond limits pass: `test_req_hol_10_6_one_provider_request_per_call_and_no_retry_after_a_failure`, `test_req_hol_10_4_an_answer_that_never_arrives_ends_as_a_timeout_after_one_request`, `test_req_hol_06_5_an_answer_at_half_the_limit_is_processed`, `test_req_hol_06_5_the_deadline_covers_the_body_and_not_only_the_headers`, `test_req_hol_10_5_status_other_than_200_and_connection_errors_are_provider_errors`, `test_req_hol_10_5_a_redirect_is_not_followed`, `test_req_hol_10_7_a_body_over_1_mib_is_rejected_without_reading_all_of_it`, `test_req_hol_07_2_the_request_holds_only_the_fixed_query_keys_the_two_dates_and_two_headers`, `test_req_hol_07_4_the_request_has_no_authorization_header_and_no_cookie`, `test_req_hol_10_11_the_request_has_no_region_parameter`, `test_req_hol_10_1_third_party_notices_lists_the_hebcal_rest_api_under_cc_by_4_0`, `test_nfr_rel_02_2_a_provider_pointed_at_the_real_hebcal_host_is_stopped_by_the_offline_guard`.
    - _Requirements: REQ-HOL-06.5, REQ-HOL-07.2, REQ-HOL-07.4, REQ-HOL-10.1, REQ-HOL-10.4, REQ-HOL-10.5, REQ-HOL-10.6, REQ-HOL-10.7, REQ-HOL-10.11, NFR-REL-02.2_

  - [ ] 9.3 [T-HOL-26] Tool `get_public_holidays`
    - Build: `backend/app/mcp_server/tools/holidays.py`: `get_public_holidays(start_date, end_date)` takes raw arguments, validates them with `HolidayLookupInput` as its first statement (before any provider request), makes one `fetch_hebcal` call, returns the kept items sorted by `(date, name)` as `HolidayLookupOutput`, and returns an error result for `VALIDATION_ERROR` and `PROVIDER_ERROR`; registered in the `register_tools` of `T-PLAT-34` with `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=true` and a static description. It opens no database session and stores nothing.
    - Design: 7.2, 7.3, 7.8, 1.2 (D7, D8, D10).
    - Depends on: T-HOL-08, T-HOL-09, T-HOL-24, T-HOL-25, T-PLAT-34.
    - Done when: tests through the in-process ASGI app with a mocked provider pass: `test_req_hol_10_1_valid_range_returns_the_holidays_inside_the_range`, `test_req_hol_10_2_provider_answer_without_holidays_gives_an_empty_list_and_no_error`, `test_req_hol_10_3_range_over_a_year_change_returns_both_years_from_one_provider_request`, `test_req_hol_10_4_provider_timeout_gives_provider_error_and_no_dates`, `test_req_hol_10_5_provider_unavailable_or_error_status_gives_provider_error`, `test_req_hol_10_7_invalid_provider_data_gives_provider_error_and_none_of_the_data`, `test_req_hol_10_8_every_invalid_input_gives_validation_error_and_no_provider_request`, `test_req_hol_10_9_the_same_input_gives_the_same_result_for_two_callers`, `test_req_hol_10_10_each_holiday_has_a_date_and_an_english_name`, `test_req_hol_10_11_the_tool_has_no_region_parameter`, `test_req_hol_09_4_the_tool_stores_nothing_and_opens_no_database_session`, `test_req_hol_09_1_the_tool_carries_the_read_only_annotations`, `test_req_hol_11_3_hostile_provider_text_is_cleaned_before_it_is_returned`, `test_req_hol_11_4_the_result_has_only_the_defined_fields`, `test_req_hol_11_1_the_advertised_input_schema_or_the_description_names_the_date_format`.
    - _Requirements: REQ-HOL-09.1, REQ-HOL-09.4, REQ-HOL-10.1, REQ-HOL-10.2, REQ-HOL-10.3, REQ-HOL-10.4, REQ-HOL-10.5, REQ-HOL-10.7, REQ-HOL-10.8, REQ-HOL-10.9, REQ-HOL-10.10, REQ-HOL-10.11, REQ-HOL-11.1, REQ-HOL-11.3, REQ-HOL-11.4_

  - [ ] 9.4 [T-HOL-27] Diagnostic snapshot and tool `check_staffing_gaps`
    - Build: `backend/app/mcp_server/tools/diagnostics.py` (part 1): one read-only snapshot per call (`READ ONLY`, `REPEATABLE READ`, session from `mcp_server/db.py`), the due `lifecycle_state` (the last entry of `domain.lifecycle.due_transitions(...)`, else the stored status; never saved), and `check_staffing_gaps(weekly_schedule_id)`: arguments validated first with `ScheduleCheckInput`, `NOT_FOUND` for an unknown schedule, and for a due state `PUBLISHED` or `LOCKED` the slots without an assigned Employee ordered by `start_time, id` with the Job Role name, otherwise an empty list. It uses the read methods of `shift_slot_repository` (`T-SCHED-07`) and `policy_repository` (`T-RULE-12`) and imports no `services/` module. Registered with `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=false`.
    - Design: 7.2, 7.4, 7.5, 9.3.
    - Depends on: T-HOL-24, T-HOL-26, T-SCHED-01, T-SCHED-04, T-SCHED-07, T-RULE-12, T-PLAT-34, T-PLAT-40.
    - Done when: tests through the in-process ASGI app with the MCP database user pass: `test_req_hol_12_1_returns_the_gaps_of_the_schedule_ordered_by_start_time_and_id`, `test_req_hol_12_2_a_published_or_locked_schedule_with_every_slot_assigned_gives_an_empty_list`, `test_req_hol_12_3_draft_open_and_completed_schedules_report_no_gap`, `test_req_hol_12_4_unknown_schedule_gives_not_found_and_no_schedule_data`, `test_req_hol_12_5_missing_or_invalid_id_gives_validation_error_and_reads_nothing`, `test_req_hol_12_6_the_result_follows_the_assignments_stored_at_the_call`, `test_req_hol_12_7_a_published_schedule_past_its_lock_deadline_is_reported_as_locked_and_not_saved`, `test_req_hol_12_7_a_locked_schedule_past_its_week_end_is_reported_as_completed_with_no_gaps`, `test_req_hol_09_6_a_due_transition_is_neither_saved_nor_audited`, `test_req_hol_14_1_a_gap_item_has_the_job_role_name_and_no_employee_field`.
    - _Requirements: REQ-HOL-09.6, REQ-HOL-12.1, REQ-HOL-12.2, REQ-HOL-12.3, REQ-HOL-12.4, REQ-HOL-12.5, REQ-HOL-12.6, REQ-HOL-12.7, REQ-HOL-14.1_

  - [ ] 9.5 [T-HOL-28] Tool `check_rule_violations`
    - Build: extend `backend/app/mcp_server/tools/diagnostics.py`: `check_rule_violations(weekly_schedule_id)` reads the policy first and once, then the same four reads as `validate_schedule` (`T-RULE-18`: slots of the schedule, assigned slots of all Employees in the window, Qualifications through the read method of `T-RULE-14`) in the same order and isolation level, calls `domain/rules.evaluate_scope` (`T-RULE-09`) with all assigned slots as scope, and maps with `ViolationRead`. Any Lifecycle State; the due state is returned and not saved. It saves no Validation Finding, changes no assignment and contains no rule logic of its own. Registered like `check_staffing_gaps`.
    - Design: 7.2, 7.5, 9.3, platform 2.4 (validation_service paragraph).
    - Depends on: T-HOL-27, T-RULE-09, T-RULE-12, T-RULE-14, T-RULE-15, T-RULE-18, T-SCHED-07.
    - Done when: tests through the in-process ASGI app pass: `test_req_hol_13_1_returns_every_violation_of_the_whole_schedule`, `test_req_hol_13_2_violations_have_the_fields_and_the_rounding_of_req_rule_06`, `test_req_hol_13_3_no_violation_gives_an_empty_list`, `test_req_hol_13_4_the_policy_is_read_once_at_the_start_of_the_call`, `test_req_hol_13_5_unknown_schedule_gives_not_found_and_no_schedule_data`, `test_req_hol_13_6_missing_or_invalid_id_gives_validation_error`, `test_req_hol_13_7_the_call_saves_no_finding_and_changes_no_assignment`, `test_req_hol_13_8_every_lifecycle_state_returns_its_violations`, `test_req_hol_13_9_the_due_state_is_reported_and_not_saved`, `test_req_hol_14_1_violations_name_employees_by_id_only`, `test_req_hol_13_1_the_tool_issues_the_four_read_statements_of_validate_schedule`, `test_req_hol_13_1_the_module_calls_evaluate_scope_and_defines_no_rule_function` (static, `ast`).
    - _Requirements: REQ-HOL-13.1, REQ-HOL-13.2, REQ-HOL-13.3, REQ-HOL-13.4, REQ-HOL-13.5, REQ-HOL-13.6, REQ-HOL-13.7, REQ-HOL-13.8, REQ-HOL-13.9, REQ-HOL-14.1_

  - [ ] 9.6 [T-HOL-29] Read-only enforcement (Property 7)
    - Build: `backend/tests/integration/test_mcp_read_only.py` and `backend/tests/unit/static/test_mcp_read_only_code.py`: a hash of every table before and after each call; DML and `SELECT` attempts through the MCP database user; `tools/list` through the ASGI app; the static rules of design 7.4. Fix `mcp_server/` or a grant if a test shows a defect.
    - Design: 7.4, Correctness Properties (Property 7), platform 5.6.
    - Depends on: T-HOL-26, T-HOL-27, T-HOL-28, T-PLAT-30, T-PLAT-42, T-PLAT-43.
    - Done when: the tests pass: `test_req_hol_09_3_property_7_table_hashes_are_equal_before_and_after_every_tool_and_input_class` (valid, invalid, unknown schedule, each Lifecycle State including one with a due transition, extra argument, unknown tool), `test_req_hol_09_5_dml_through_the_mcp_database_user_fails`, `test_req_hol_09_5_the_mcp_role_cannot_select_users_public_holidays_holiday_retrievals_or_audit_log_entries`, `test_req_hol_09_5_the_connection_defaults_to_read_only_and_the_diagnostic_transaction_is_read_only_repeatable_read`, `test_req_hol_09_1_tools_list_shows_exactly_the_three_tool_names`, `test_req_hol_09_2_an_unknown_tool_name_is_rejected_and_changes_nothing`, `test_req_hol_09_2_an_argument_meant_to_modify_data_is_rejected`, `test_req_hol_09_4_get_public_holidays_creates_no_holiday_row`, `test_req_hol_09_6_a_due_transition_writes_no_state_and_no_audit_entry`, `test_req_hol_13_7_check_rule_violations_leaves_findings_and_assignments_unchanged`, `test_nfr_sec_01_8_mcp_server_imports_no_services_module_calls_no_commit_and_no_write_method`, `test_nfr_sec_01_8_all_three_tools_carry_read_only_hint_and_not_destructive_hint`.
    - _Requirements: REQ-HOL-09.1, REQ-HOL-09.2, REQ-HOL-09.3, REQ-HOL-09.4, REQ-HOL-09.5, REQ-HOL-09.6, REQ-HOL-13.7, NFR-SEC-01.8_

  - [ ] 9.7 [T-HOL-30] Token gate on every tool (Property 9)
    - Build: `backend/tests/integration/test_mcp_token_gate.py`: spy counters for tool calls, database sessions and provider requests on the full ASGI app of `server.create_app`, run for each tool, `/mcp`, an unknown path and each token fault. Fix `auth.py` (`T-PLAT-34`) if a test shows a defect.
    - Design: 7.1, Correctness Properties (Property 9), platform 7.3.
    - Depends on: T-HOL-26, T-HOL-27, T-HOL-28, T-PLAT-09, T-PLAT-34.
    - Done when: the tests pass: `test_req_hol_08_2_property_9_a_missing_token_gives_401_with_zero_tool_calls_sessions_and_provider_requests`, `test_req_hol_08_3_an_empty_token_a_wrong_token_a_wrong_scheme_and_two_authorization_headers_give_401`, `test_req_hol_08_1_a_valid_token_is_processed_by_each_of_the_three_tools`, `test_req_hol_08_4_a_rejected_request_sends_no_request_to_the_provider`, `test_req_hol_08_2_a_rejected_request_returns_no_holiday_or_schedule_data`, `test_req_hol_08_5_the_401_body_is_the_fixed_body_with_www_authenticate_bearer_and_no_internal_detail`, `test_req_hol_08_6_compose_publishes_the_mcp_port_on_loopback_only_and_the_backend_reaches_it_by_service_name`, `test_req_hol_08_6_the_kiro_example_config_names_localhost_8001_mcp_and_a_placeholder_token`, `test_nfr_sec_01_7_every_path_of_the_mcp_server_is_behind_the_token_check`.
    - _Requirements: REQ-HOL-08.1, REQ-HOL-08.2, REQ-HOL-08.3, REQ-HOL-08.4, REQ-HOL-08.5, REQ-HOL-08.6, NFR-SEC-01.7_

  - [ ] 9.8 [T-HOL-31] Output privacy of the tools
    - Build: `backend/tests/integration/test_mcp_privacy.py` with the markers of `T-PLAT-46` seeded in `full_name`, `email` and `password_hash` of Employees assigned to slots, and the log capture of `T-PLAT-41`: every result, every error result and every record of the logger `shiftflow.mcp_server` is searched. Fix the tools or the logger if a marker appears.
    - Design: 7.6, 3.8 (platform), 7.2.
    - Depends on: T-HOL-26, T-HOL-27, T-HOL-28, T-PLAT-41, T-PLAT-46.
    - Done when: the tests pass: `test_req_hol_14_1_results_identify_employees_by_id_only`, `test_req_hol_14_2_no_name_email_or_contact_detail_in_any_tool_result`, `test_req_hol_14_3_no_marker_in_any_error_result`, `test_req_hol_14_4_no_marker_in_the_mcp_log_records`, `test_req_hol_14_5_no_password_hash_in_a_result_an_error_or_a_log_record`, `test_nfr_priv_02_3_a_log_record_holds_only_tool_name_outcome_error_code_duration_and_schedule_id`, `test_nfr_priv_03_3_the_mcp_token_never_appears_in_a_result_an_error_or_a_log_record`, `test_req_hol_11_5_tool_descriptions_and_results_contain_no_instruction_text_added_by_shiftflow`, `test_req_hol_11_5_provider_text_never_appears_in_a_log_record`.
    - _Requirements: REQ-HOL-11.5, REQ-HOL-14.1, REQ-HOL-14.2, REQ-HOL-14.3, REQ-HOL-14.4, REQ-HOL-14.5, NFR-PRIV-02.3, NFR-PRIV-03.3_

  - [ ] 9.9 [T-HOL-32] Error results and codes of 7.8
    - Build: `backend/tests/integration/test_mcp_error_results.py`: the table of design 7.8 for all three tools, the fixed messages (a field name and no input value), the generic message for an unexpected failure, and the platform error-leak check of `T-PLAT-45` run against the real tools. Fix the tools if a test shows a leak.
    - Design: 7.2, 7.8, Error Handling.
    - Depends on: T-HOL-26, T-HOL-27, T-HOL-28, T-PLAT-45.
    - Done when: the tests pass: `test_req_hol_11_7_each_situation_of_the_table_returns_one_of_the_three_codes`, `test_req_hol_11_2_invalid_input_reads_no_stored_data_and_calls_no_provider`, `test_req_hol_11_6_no_error_text_contains_traceback_sqlalchemy_psycopg_a_file_path_or_sql`, `test_req_hol_11_6_a_message_names_the_field_and_never_echoes_the_input_value`, `test_req_hol_11_7_a_database_failure_inside_a_diagnostic_tool_gives_provider_error_with_the_generic_message`, `test_req_hol_08_5_the_token_rejection_body_has_no_traceback_sql_or_path`, `test_nfr_sec_03_4_an_error_result_has_is_error_true_and_one_text_content_with_code_and_message_only`, `test_nfr_sec_03_4_mcp_error_result_has_one_of_three_codes_and_no_detail_on_the_real_tools`.
    - _Requirements: REQ-HOL-08.5, REQ-HOL-11.2, REQ-HOL-11.6, REQ-HOL-11.7, NFR-SEC-03.4_

  - [ ] 9.10 [T-HOL-33] Outbound request data minimization
    - Build: `backend/tests/integration/test_outbound_minimization.py`: all Scheduling Flows of the Failure Mode flow registry and a Manual Refresh run with the real `McpHolidayClient` and the real provider code; an ASGI recorder in front of the in-process MCP app records the backend request, and `httpx.MockTransport` records the Hebcal request; the markers of `T-PLAT-46` are searched in both. Fix the code if a marker or the token appears where it must not.
    - Design: 7.7, Testing Strategy (Outbound recording).
    - Depends on: T-HOL-17, T-HOL-18, T-HOL-25, T-HOL-26, T-PLAT-41, T-PLAT-46, T-PLAT-49.
    - Done when: the tests pass: `test_req_hol_07_1_the_backend_request_holds_only_the_url_the_bearer_token_and_the_two_date_arguments`, `test_req_hol_07_3_no_outbound_request_holds_an_employee_name_email_user_id_slot_assignment_or_schedule_detail`, `test_req_hol_07_2_the_hebcal_request_holds_only_the_fixed_query_keys_with_the_two_dates_and_two_headers`, `test_req_hol_07_4_the_mcp_token_is_absent_from_every_hebcal_request`, `test_req_hol_01_7_the_backend_sends_no_request_to_the_provider_except_through_the_mcp_server`, `test_nfr_priv_03_4_the_recording_covers_every_scheduling_flow_and_the_manual_refresh`.
    - _Requirements: REQ-HOL-01.7, REQ-HOL-07.1, REQ-HOL-07.2, REQ-HOL-07.3, REQ-HOL-07.4, NFR-PRIV-03.4_

- [ ] 10. Parity with the backend

  - [ ] 10.1 [T-HOL-34] Parity of the diagnostic tools with S10 and S11 (Property 8)
    - Build: `backend/tests/integration/test_mcp_parity.py`, next to `test_validation_parity.py` of `T-RULE-41`: the same database state is read through S10 (`T-SCHED-40`) and `check_rule_violations`, and through S11 (`T-SCHED-41`) and `check_staffing_gaps`, over the parity table of design 7.5; the `lifecycle_state` is compared with the state that the settle step (`T-SCHED-12`) would save. Fix the loading glue of the tool or of `validation_service` if the results differ.
    - Design: 7.5, Correctness Properties (Property 8), Testing Strategy (Parity).
    - Depends on: T-HOL-27, T-HOL-28, T-RULE-41, T-SCHED-12, T-SCHED-40, T-SCHED-41.
    - Done when: the tests pass, and the tests of `T-RULE-41` pass again: `test_req_hol_13_4_property_8_violations_of_the_tool_equal_s10_for_every_dataset` (no Violation, each of `R1_ROLE_MATCH` to `R4_WEEKLY_CAP`, several at once, a neighbour shift in an adjacent week), `test_req_hol_12_1_property_8_gaps_of_the_tool_equal_s11_for_every_dataset`, `test_req_hol_13_4_a_policy_change_between_two_calls_changes_both_outputs_equally`, `test_req_hol_12_7_lifecycle_state_of_the_tool_equals_the_state_the_settle_step_would_save`, `test_req_hol_13_8_parity_holds_in_each_of_the_five_lifecycle_states`, `test_req_hol_13_2_the_violation_format_is_equal_in_both_outputs`, `test_req_hol_13_9_a_due_state_gives_the_same_violations_as_after_settling`.
    - _Requirements: REQ-HOL-12.1, REQ-HOL-12.7, REQ-HOL-13.1, REQ-HOL-13.2, REQ-HOL-13.4, REQ-HOL-13.8, REQ-HOL-13.9_

- [ ] 11. Frontend

  - [ ] 11.1 [T-HOL-35] Types, API function and hook for Manual Refresh
    - Build: `frontend/src/types/holiday.ts` (`HolidayStatus`, `HolidayStatusRead`, `RefreshRead`, written by hand from design 8.1), `frontend/src/api/holidays.ts` (`refreshHolidays(year)` through `apiRequest`, `T-PLAT-36`) and `frontend/src/hooks/useRefreshHolidays.ts` (a mutation that, when it settles, invalidates `['weekly-schedules','detail',id]` and `['hours-summaries']`; no polling).
    - Design: 10, 6.3 ("After P1"), platform 8.3, 8.4.
    - Depends on: T-SCHED-45, T-PLAT-36.
    - Done when: `vitest` tests pass: `REQ-HOL-02.1 refreshHolidays posts calendar_year to /public-holidays/refresh with the X-CSRF-Token header`, `REQ-HOL-02.3 a failed outcome is returned as data and is not thrown`, `REQ-HOL-02.4 a 422 becomes an ApiError with the field calendar_year`, `REQ-HOL-04.6 a settled mutation invalidates the schedule detail and the hours summary keys`, `REQ-HOL-05.8 the hook starts no polling`; `npx tsc --noEmit` exits 0.
    - _Requirements: REQ-HOL-02.1, REQ-HOL-02.3, REQ-HOL-02.4, REQ-HOL-04.6, REQ-HOL-05.8_

  - [ ] 11.2 [T-HOL-36] Component `HolidayFlag`
    - Build: `frontend/src/components/HolidayFlag.tsx`: a text badge with the visible text "Public holiday" and `aria-label` "Public holiday", rendered only when `is_holiday_shift` is true; no information by colour alone.
    - Design: 10 (Slot flag), 5.
    - Depends on: none.
    - Done when: `vitest` tests pass: `REQ-HOL-04.4 HolidayFlag renders the visible text Public holiday with the aria-label Public holiday`, `REQ-HOL-04.4 the flag text is present without any colour style`, `REQ-HOL-04.7 a slot with is_holiday_shift false renders no flag`.
    - _Requirements: REQ-HOL-04.4, REQ-HOL-04.7_

  - [ ] 11.3 [T-HOL-37] Component `HolidayNotices` with the Manual Refresh button
    - Build: `frontend/src/components/HolidayNotices.tsx` (props: the `holiday_status` list, `canRefresh`, the `business_timezone` of the DTO, the schedule id): one paragraph per `STALE` year in a `role="status"` region ("Holiday data for 2026 may be out of date. The last update was on 14 Nov 2026. Holiday flags use the stored data."), one warning per `NO_DATA` year ("No holiday data is stored for 2027, so holiday shifts are not flagged for that year."), one native `button` "Refresh holidays 2026" per covered year (also for `FRESH`) only when `canRefresh`, disabled while the mutation runs, a result message in a `role="status"` region (success "Holiday data for 2026 was updated."; failure "Holiday data for 2026 could not be updated. The stored data is still in use."), `ErrorSummary` for `422` and `403`, focus kept on the button. It renders nothing without `holiday_status`, disables no other control and opens no dialog. The date is formatted in the business time zone by a helper in `frontend/src/lib/`.
    - Design: 10, 6.3, platform 8.5.
    - Depends on: T-HOL-35, T-PLAT-37, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-HOL-05.3 a STALE year shows the notice with the year and the last update date in the business time zone`, `REQ-HOL-05.3 with two years only the STALE year is named`, `REQ-HOL-05.9 a NO_DATA year shows the warning with the year`, `REQ-HOL-05.4 FRESH years render no notice`, `REQ-HOL-02.1 the button Refresh holidays 2026 is rendered for FRESH STALE and NO_DATA years when canRefresh is true`, `REQ-HOL-05.13 the HR Admin sees the notices and no refresh button`, `REQ-HOL-05.12 without holiday_status nothing is rendered`, `REQ-HOL-02.2 a successful refresh shows Holiday data for 2026 was updated.`, `REQ-HOL-02.3 a failed outcome shows the failure message and keeps the stored data note`, `REQ-HOL-02.4 a 422 and a 403 show the ErrorSummary`, `REQ-HOL-05.11 notices disable no control and open no dialog`, `REQ-HOL-02.1 the button is disabled while the mutation runs and keeps focus`, `REQ-HOL-05.8 after a successful refresh and a refetch the notice of that year is gone`, `NFR-ACC-01.1 the refresh button is reachable with the keyboard and has a visible label`.
    - _Requirements: REQ-HOL-02.1, REQ-HOL-02.2, REQ-HOL-02.3, REQ-HOL-02.4, REQ-HOL-05.3, REQ-HOL-05.4, REQ-HOL-05.8, REQ-HOL-05.9, REQ-HOL-05.11, REQ-HOL-05.12, REQ-HOL-05.13, NFR-ACC-01.1, NFR-ACC-02.1_

  - [ ] 11.4 [T-HOL-38] `HolidayFlag` on every screen that shows a Shift Slot
    - Build: use `HolidayFlag` for each slot row of SCR-10 (`T-SCHED-52`), SCR-11 (`T-SCHED-51`), SCR-12 (`T-HANDOFF-37`), SCR-21 (`SlotList` of `T-SCHED-47`) and SCR-23 (`T-HANDOFF-39`), which use `HolidayFlag` from the start (their tasks depend on `T-HOL-36`, weekly-schedule tasks v1.3 and shift-handoffs tasks v1.2); this task adds the per-screen tests and add `frontend/tests/holidayFlagUsage.test.ts` (a source scan).
    - Design: 10, 5.
    - Depends on: T-HOL-36, T-HOL-37, T-SCHED-47, T-SCHED-51, T-SCHED-52, T-HANDOFF-37, T-HANDOFF-39.
    - Done when: `vitest` tests pass: `REQ-HOL-04.4 SCR-10 renders HolidayFlag for a slot with is_holiday_shift true`, `REQ-HOL-04.4 SCR-11 renders HolidayFlag in the legend of a slot`, `REQ-HOL-04.4 SCR-12 renders HolidayFlag in each open offer row`, `REQ-HOL-04.4 SCR-21 SlotList renders HolidayFlag`, `REQ-HOL-04.4 SCR-23 renders HolidayFlag in each offer row`, `REQ-HOL-04.5 the Employee screens show the flag and no field that the Employee DTO does not carry`, `REQ-HOL-04.4 no source file other than HolidayFlag.tsx renders the text Public holiday`; the tests of the five owning tasks still pass.
    - _Requirements: REQ-HOL-04.4, REQ-HOL-04.5_

- [ ] 12. End-to-end journey

  - [ ] 12.1 [T-HOL-39] Playwright: Manual Refresh, failed refresh and HR Admin view
    - Build: `frontend/e2e/public-holidays/refresh-holidays.spec.ts` on the Compose stack with the override of `T-PLAT-50` (`frontend/e2e/docker-compose.e2e.yml`, service `hebcal-stub`, `HEBCAL_API_BASE_URL` pointing to it), Chromium, the seeded Shift Manager and HR Admin and the real login. The fixture in `frontend/e2e/hebcal-fixtures/` is a recorded Hebcal answer for the year 2099, which the stub returns whatever the query, so the journey creates the week of Sunday 2099-01-04 and does not depend on today's date. Steps: log in as the Shift Manager, create that week, add a Shift Slot on a Holiday Date of the fixture, press "Refresh holidays 2099", read the success message and the flag, stop `hebcal-stub`, press the button again, read the failure message, the notice and the unchanged flag, then log in as the HR Admin and check that the notice shows and no refresh button exists.
    - Design: Testing Strategy (Playwright), 10, platform 9.1 (End-to-end override).
    - Depends on: T-HOL-18, T-HOL-37, T-HOL-38, T-SCHED-46, T-SCHED-47, T-PLAT-50.
    - Done when: the Playwright test `REQ-HOL-02.1, 02.3, 05.3, 05.8, 05.13 a Shift Manager refreshes holidays, then a failed refresh keeps the flags and shows the notice, and the HR Admin sees the notice without a button` passes; the creation of the week already shows the flag (`REQ-HOL-01.2` retrieval at creation through the stub); the run needs no access to the real Hebcal host.
    - _Requirements: REQ-HOL-01.2, REQ-HOL-02.1, REQ-HOL-02.3, REQ-HOL-04.1, REQ-HOL-05.3, REQ-HOL-05.8, REQ-HOL-05.13_

## Task Dependency Graph

Task numbers are the sub-task numbers of the checklist above (for example "5.2" is `T-HOL-13`). Dependencies on other specs are met before this plan starts, except `T-HOL-17`, which waits for the callers' tasks that themselves wait for `T-HOL-11`, `T-HOL-12` and `T-HOL-13` and test against stubs until `T-HOL-17` replaces the stubs; that ordering is by task ID in "Depends on".

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1", "4.1", "11.1", "11.2"] },
  { "id": 1, "tasks": ["2.2", "2.3", "2.4", "4.2", "4.3", "4.4", "9.1", "11.3"] },
  { "id": 2, "tasks": ["3.1", "9.2", "11.4"] },
  { "id": 3, "tasks": ["3.2", "5.1", "9.3"] },
  { "id": 4, "tasks": ["5.2", "9.4"] },
  { "id": 5, "tasks": ["5.3", "9.5"] },
  { "id": 6, "tasks": ["5.4", "6.1", "9.6", "9.7", "9.8", "9.9", "10.1"] },
  { "id": 7, "tasks": ["5.5", "7.1", "8.1", "8.2", "8.3"] },
  { "id": 8, "tasks": ["7.2", "9.10", "12.1"] },
  { "id": 9, "tasks": ["7.3"] }
]
}
```

## Requirements Coverage

Every acceptance criterion of `requirements.md` v1.1 appears in at least one `_Requirements:` tag. The NFR rows list the non-functional criteria that tests of this plan also verify; their owners are the platform and feature specs.

| Requirement | Task IDs |
| --- | --- |
| REQ-HOL-01.1 | T-HOL-02, T-HOL-13, T-HOL-17, T-HOL-21 |
| REQ-HOL-01.2 | T-HOL-03, T-HOL-13, T-HOL-21, T-HOL-39 |
| REQ-HOL-01.3 | T-HOL-03, T-HOL-13, T-HOL-21 |
| REQ-HOL-01.4 | T-HOL-02, T-HOL-13, T-HOL-21 |
| REQ-HOL-01.5 | T-HOL-07, T-HOL-13, T-HOL-21 |
| REQ-HOL-01.6 | T-HOL-21 |
| REQ-HOL-01.7 | T-HOL-13, T-HOL-33 |
| REQ-HOL-01.8 | T-HOL-13, T-HOL-21 |
| REQ-HOL-01.9 | T-HOL-01, T-HOL-03, T-HOL-13 |
| REQ-HOL-01.10 | T-HOL-10, T-HOL-14 |
| REQ-HOL-02.1 | T-HOL-15, T-HOL-18, T-HOL-35, T-HOL-37, T-HOL-39 |
| REQ-HOL-02.2 | T-HOL-11, T-HOL-15, T-HOL-18, T-HOL-37 |
| REQ-HOL-02.3 | T-HOL-15, T-HOL-18, T-HOL-35, T-HOL-37, T-HOL-39 |
| REQ-HOL-02.4 | T-HOL-11, T-HOL-15, T-HOL-19, T-HOL-35, T-HOL-37 |
| REQ-HOL-02.5 | T-HOL-18, T-HOL-19 |
| REQ-HOL-02.6 | T-HOL-18 |
| REQ-HOL-02.7 | T-HOL-18 |
| REQ-HOL-02.8 | T-HOL-19 |
| REQ-HOL-02.9 | T-HOL-15, T-HOL-18 |
| REQ-HOL-02.10 | T-HOL-02, T-HOL-11, T-HOL-19 |
| REQ-HOL-02.11 | T-HOL-15, T-HOL-18, T-HOL-20 |
| REQ-HOL-03.1 | T-HOL-10 |
| REQ-HOL-03.2 | T-HOL-01, T-HOL-07, T-HOL-13 |
| REQ-HOL-03.3 | T-HOL-07, T-HOL-10 |
| REQ-HOL-03.4 | T-HOL-10, T-HOL-14 |
| REQ-HOL-03.5 | T-HOL-01, T-HOL-04, T-HOL-07 |
| REQ-HOL-03.6 | T-HOL-04, T-HOL-07, T-HOL-13 |
| REQ-HOL-03.7 | T-HOL-09, T-HOL-10 |
| REQ-HOL-03.8 | T-HOL-01, T-HOL-07 |
| REQ-HOL-03.9 | T-HOL-07, T-HOL-16 |
| REQ-HOL-03.10 | T-HOL-14, T-HOL-16, T-HOL-18 |
| REQ-HOL-04.1 | T-HOL-05, T-HOL-06, T-HOL-12, T-HOL-17, T-HOL-39 |
| REQ-HOL-04.2 | T-HOL-05 |
| REQ-HOL-04.3 | T-HOL-05 |
| REQ-HOL-04.4 | T-HOL-22, T-HOL-36, T-HOL-38 |
| REQ-HOL-04.5 | T-HOL-22, T-HOL-38 |
| REQ-HOL-04.6 | T-HOL-12, T-HOL-15, T-HOL-22, T-HOL-35 |
| REQ-HOL-04.7 | T-HOL-05, T-HOL-06, T-HOL-12, T-HOL-22, T-HOL-36 |
| REQ-HOL-04.8 | T-HOL-05 |
| REQ-HOL-05.1 | T-HOL-03, T-HOL-06 |
| REQ-HOL-05.2 | T-HOL-14 |
| REQ-HOL-05.3 | T-HOL-11, T-HOL-12, T-HOL-17, T-HOL-22, T-HOL-37, T-HOL-39 |
| REQ-HOL-05.4 | T-HOL-12, T-HOL-22, T-HOL-37 |
| REQ-HOL-05.5 | T-HOL-03, T-HOL-14 |
| REQ-HOL-05.6 | T-HOL-03 |
| REQ-HOL-05.7 | T-HOL-03 |
| REQ-HOL-05.8 | T-HOL-03, T-HOL-15, T-HOL-35, T-HOL-37, T-HOL-39 |
| REQ-HOL-05.9 | T-HOL-11, T-HOL-12, T-HOL-14, T-HOL-21, T-HOL-37 |
| REQ-HOL-05.10 | T-HOL-06, T-HOL-12 |
| REQ-HOL-05.11 | T-HOL-37 |
| REQ-HOL-05.12 | T-HOL-22, T-HOL-37 |
| REQ-HOL-05.13 | T-HOL-22, T-HOL-37, T-HOL-39 |
| REQ-HOL-06.1 | T-HOL-17, T-HOL-21 |
| REQ-HOL-06.2 | T-HOL-20, T-HOL-21, T-HOL-23 |
| REQ-HOL-06.3 | T-HOL-23 |
| REQ-HOL-06.4 | T-HOL-14 |
| REQ-HOL-06.5 | T-HOL-14, T-HOL-25 |
| REQ-HOL-06.6 | T-HOL-23 |
| REQ-HOL-06.7 | T-HOL-14 |
| REQ-HOL-07.1 | T-HOL-33 |
| REQ-HOL-07.2 | T-HOL-25, T-HOL-33 |
| REQ-HOL-07.3 | T-HOL-33 |
| REQ-HOL-07.4 | T-HOL-25, T-HOL-33 |
| REQ-HOL-08.1 | T-HOL-30 |
| REQ-HOL-08.2 | T-HOL-30 |
| REQ-HOL-08.3 | T-HOL-30 |
| REQ-HOL-08.4 | T-HOL-30 |
| REQ-HOL-08.5 | T-HOL-30, T-HOL-32 |
| REQ-HOL-08.6 | T-HOL-30 |
| REQ-HOL-09.1 | T-HOL-26, T-HOL-29 |
| REQ-HOL-09.2 | T-HOL-24, T-HOL-29 |
| REQ-HOL-09.3 | T-HOL-29 |
| REQ-HOL-09.4 | T-HOL-26, T-HOL-29 |
| REQ-HOL-09.5 | T-HOL-29 |
| REQ-HOL-09.6 | T-HOL-27, T-HOL-29 |
| REQ-HOL-10.1 | T-HOL-08, T-HOL-25, T-HOL-26 |
| REQ-HOL-10.2 | T-HOL-08, T-HOL-26 |
| REQ-HOL-10.3 | T-HOL-08, T-HOL-26 |
| REQ-HOL-10.4 | T-HOL-25, T-HOL-26 |
| REQ-HOL-10.5 | T-HOL-25, T-HOL-26 |
| REQ-HOL-10.6 | T-HOL-25 |
| REQ-HOL-10.7 | T-HOL-09, T-HOL-25, T-HOL-26 |
| REQ-HOL-10.8 | T-HOL-24, T-HOL-26 |
| REQ-HOL-10.9 | T-HOL-26 |
| REQ-HOL-10.10 | T-HOL-08, T-HOL-26 |
| REQ-HOL-10.11 | T-HOL-25, T-HOL-26 |
| REQ-HOL-10.12 | T-HOL-02, T-HOL-24 |
| REQ-HOL-10.13 | T-HOL-24 |
| REQ-HOL-10.14 | T-HOL-24 |
| REQ-HOL-11.1 | T-HOL-24, T-HOL-26 |
| REQ-HOL-11.2 | T-HOL-24, T-HOL-32 |
| REQ-HOL-11.3 | T-HOL-09, T-HOL-26 |
| REQ-HOL-11.4 | T-HOL-09, T-HOL-24, T-HOL-26 |
| REQ-HOL-11.5 | T-HOL-24, T-HOL-31 |
| REQ-HOL-11.6 | T-HOL-32 |
| REQ-HOL-11.7 | T-HOL-32 |
| REQ-HOL-12.1 | T-HOL-27, T-HOL-34 |
| REQ-HOL-12.2 | T-HOL-27 |
| REQ-HOL-12.3 | T-HOL-27 |
| REQ-HOL-12.4 | T-HOL-27 |
| REQ-HOL-12.5 | T-HOL-24, T-HOL-27 |
| REQ-HOL-12.6 | T-HOL-27 |
| REQ-HOL-12.7 | T-HOL-27, T-HOL-34 |
| REQ-HOL-13.1 | T-HOL-28, T-HOL-34 |
| REQ-HOL-13.2 | T-HOL-28, T-HOL-34 |
| REQ-HOL-13.3 | T-HOL-28 |
| REQ-HOL-13.4 | T-HOL-28, T-HOL-34 |
| REQ-HOL-13.5 | T-HOL-28 |
| REQ-HOL-13.6 | T-HOL-24, T-HOL-28 |
| REQ-HOL-13.7 | T-HOL-28, T-HOL-29 |
| REQ-HOL-13.8 | T-HOL-28, T-HOL-34 |
| REQ-HOL-13.9 | T-HOL-28, T-HOL-34 |
| REQ-HOL-14.1 | T-HOL-27, T-HOL-28, T-HOL-31 |
| REQ-HOL-14.2 | T-HOL-24, T-HOL-31 |
| REQ-HOL-14.3 | T-HOL-31 |
| REQ-HOL-14.4 | T-HOL-31 |
| REQ-HOL-14.5 | T-HOL-31 |
| NFR-REL-01.1 | T-HOL-14, T-HOL-20 |
| NFR-REL-01.2 | T-HOL-14, T-HOL-21 |
| NFR-REL-01.3 | T-HOL-14 |
| NFR-REL-01.4 | T-HOL-20, T-HOL-21, T-HOL-23 |
| NFR-REL-01.5 | T-HOL-21 |
| NFR-REL-02.1 | T-HOL-17 |
| NFR-REL-02.2 | T-HOL-25 |
| NFR-REL-03.2 | T-HOL-02 |
| NFR-REL-03.3 | T-HOL-03 |
| NFR-SEC-01.1 | T-HOL-20 |
| NFR-SEC-01.2 | T-HOL-20 |
| NFR-SEC-01.7 | T-HOL-30 |
| NFR-SEC-01.8 | T-HOL-29 |
| NFR-SEC-03.2 | T-HOL-20 |
| NFR-SEC-03.4 | T-HOL-32 |
| NFR-PRIV-02.3 | T-HOL-31 |
| NFR-PRIV-03.3 | T-HOL-20, T-HOL-31 |
| NFR-PRIV-03.4 | T-HOL-33 |
| NFR-PRIV-05.2 | T-HOL-11 |
| NFR-CONC-01.5 | T-HOL-16 |
| NFR-ACC-01.1 | T-HOL-37 |
| NFR-ACC-02.1 | T-HOL-37 |
