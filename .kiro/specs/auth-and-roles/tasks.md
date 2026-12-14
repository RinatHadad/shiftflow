Version: 1.1

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-14 | T-AUTH-05 no longer renames a helper and T-AUTH-25 only verifies the seed accounts, because platform tasks v1.2 builds both with the names of this design. | Review: fix the source task instead of correcting it later. |
| 2026-12-14 | Initial implementation plan for the `auth-and-roles` specification: 33 sub-tasks, `T-AUTH-01` to `T-AUTH-33`. | Tasks phase of `auth-and-roles` (requirements v1.1, design v1.2, platform design v1.10, platform tasks v1.1). |

# Implementation Plan: Authentication and Role-Based Access

## Overview

This plan builds the `AUTH` domain on top of the platform foundation (`T-PLAT-01` to `T-PLAT-54`, `.kiro/specs/platform/tasks.md`). It does not repeat platform work. The tables `users` and `failed_logins` and their grants come from `T-PLAT-25`, the demo accounts from `T-PLAT-31`, the check pipeline and `ShiftFlowRouter` from `T-PLAT-16` to `T-PLAT-19`, the CORS middleware from `T-PLAT-21`, and the shared test client `client_as(user)` from `T-PLAT-42`. This plan adds the ORM classes, the lockout rule, the login, logout and current-user flows, the real actor resolver, the routes A1 to A4, the screens SCR-01 to SCR-04, and the tests that prove REQ-AUTH-01 to REQ-AUTH-13.

Reading guide:

- The task ID in square brackets (`T-AUTH-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Python test names start with the lower-case requirement ID (`test_req_auth_03_5_...`). Playwright and `vitest` titles start with the ID (platform design 13.5).
- "Design" names sections of `.kiro/specs/auth-and-roles/design.md` ("2.4" is section 2.4). "Platform" in a Design bullet names `.kiro/specs/platform/design.md`.

Decisions that apply to the whole plan:

1. **Links for other specs.** `rule-engine/tasks.md` depends on two items of this spec by name. They are:
   - `auth-and-roles: User ORM model` = `T-AUTH-01`.
   - `auth-and-roles: login (A2), GET /auth/me (A4) and SCR-01` = `T-AUTH-15` (actor resolver), `T-AUTH-17` (login A2), `T-AUTH-18` (A3 and A4) and `T-AUTH-27` (SCR-01).
2. **"Actor loader" and "actor resolver" are one thing.** `T-PLAT-18` registers an actor loader for tests; design 2.7 calls the real one the actor resolver (`app.state.actor_resolver`, bound to `AuthService.resolve_actor`). `T-AUTH-15` registers it in `main.py`. `client_as` of `T-PLAT-42` keeps its own test loader, so feature route tests do not need this spec's login.
3. **No schema change.** No migration, table, column, route, role, environment variable, dependency or error code is added. Settings used (`JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES`, `COOKIE_SECURE`, `CORS_ORIGINS`, `SEED_ACCOUNT_PASSWORD`) and error classes (`InvalidCredentialsError`, `AuthenticationError`, `CsrfError`, `ForbiddenError`) already exist in platform design 9.2 and 3.6.
4. **Cross-cutting tests run on the routes that exist.** The CSRF, RBAC matrix, error-leak and privacy-marker tests (group 7) run over the routes registered at that time (A1 to A4 and the probe routes of `T-PLAT-44`). Each later feature adds its routes to the same registries. The comparison of the full `route_table` with the real application is the gate of the `m-beta` Verification Record (`T-PLAT-54`).
5. **The lockout journey is not run in a browser** (design 9.3). It is covered with the fake clock in `T-AUTH-19`.
6. **Bottom-up order.** Group 1 models, 2 domain, 3 security helpers and DTOs, 4 repositories, 5 services, 6 wiring and routes, 7 request-pipeline integration tests, 8 frontend, 9 end-to-end.

## Tasks

- [ ] 1. ORM models

  - [ ] 1.1 [T-AUTH-01] User ORM model
    - Build: `backend/app/models/user.py` (`User`: `id`, `full_name`, `email`, `password_hash`, `system_role`, `is_active`, `locked_until`) with the constraint names of platform design 5.3 (`uq_users_email`, lower-case email check, role check). No logic. No mapper copies `password_hash` into a DTO (platform 3.7).
    - Design: Data Models, 2.3.
    - Depends on: T-PLAT-25, T-PLAT-42.
    - Done when: integration tests pass through the application role: `test_req_auth_09_2_users_table_has_no_plaintext_password_column`, `test_req_auth_11_8_users_has_one_system_role_column_limited_to_three_values`, `test_req_auth_01_7_email_check_rejects_mixed_case_address`, `test_req_auth_01_7_orm_columns_equal_migrated_columns`.
    - _Requirements: REQ-AUTH-01.7, REQ-AUTH-09.2, REQ-AUTH-11.8_

  - [ ] 1.2 [T-AUTH-02] FailedLogin ORM model
    - Build: `backend/app/models/failed_login.py` (`FailedLogin`: `id`, `user_id`, `attempted_at`) with `ix_failed_logins_user_id_attempted_at` and the `RESTRICT` foreign key to `users`. No logic.
    - Design: Data Models, 3.2.
    - Depends on: T-AUTH-01, T-PLAT-25, T-PLAT-42.
    - Done when: integration tests pass: `test_req_auth_03_8_failed_logins_holds_id_user_id_and_attempted_at_only`, `test_req_auth_03_8_orm_columns_equal_migrated_columns`, `test_req_auth_03_7_application_role_can_select_insert_and_delete_but_not_update_failed_logins`, `test_req_auth_03_7_row_for_unknown_user_id_violates_the_foreign_key`.
    - _Requirements: REQ-AUTH-03.7, REQ-AUTH-03.8_

- [ ] 2. Domain: lockout rule

  - [ ] 2.1 [T-AUTH-03] Lockout rule in `domain/lockout.py`
    - Build: `backend/app/domain/lockout.py` with `LOCKOUT_WINDOW`, `LOCKOUT_DURATION`, `LOCKOUT_MAX_FAILURES`, `FailureDecision`, `is_locked`, `counts_in_window`, `evaluate_failure`; all datetimes aware (`ValueError` otherwise); standard library only, no clock call.
    - Design: 2.2, 3.1.
    - Depends on: T-PLAT-40.
    - Done when: unit tests in `backend/tests/unit/domain/test_lockout.py` pass with `instants_around` of the fake clock: `test_req_auth_03_8_failure_aged_14m59s_counts_15m00s_and_15m01s_do_not`, `test_req_auth_03_1_three_four_five_earlier_failures_plus_current_no_lock_no_lock_lock`, `test_req_auth_03_2_lock_time_is_now_plus_15_minutes`, `test_req_auth_03_4_locked_until_minus_1s_locked_at_and_after_not_locked`, `test_req_auth_03_5_correct_password_at_14m59s_is_still_locked`, `test_req_auth_03_6_lock_decision_uses_only_the_now_argument`, `test_req_auth_03_8_naive_datetime_raises_value_error`.
    - _Requirements: REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.6, REQ-AUTH-03.8_

  - [ ] 2.2 [T-AUTH-04] Lockout timeline and boundary table
    - Build: `backend/tests/unit/domain/test_lockout_timeline.py`: every row of the worked timeline (design 3.5) and every row of the boundary table of `requirements.md` that concerns the pure rule, driven through `evaluate_failure` and `is_locked` with an independent reference written in the test.
    - Design: 3.1, 3.5, 9.1.
    - Depends on: T-AUTH-03.
    - Done when: `test_req_auth_03_2_timeline_row_10_16_is_the_fifth_counted_failure_and_locks_until_10_31`, `test_req_auth_03_8_timeline_row_10_15_counts_four_because_10_00_is_exactly_15m00s_old`, `test_req_auth_03_8_sliding_window_10_00_10_05_10_10_10_14_10_16_does_not_lock`, `test_req_auth_03_4_timeline_row_10_31_is_not_locked`, `test_req_auth_03_5_timeline_row_10_30_59_is_locked` pass.
    - _Requirements: REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.8_

- [ ] 3. Security helpers and DTOs

  - [ ] 3.1 [T-AUTH-05] Password hashing API in `core/security.py`
    - Build: in `backend/app/core/security.py` fix the public names of design 2.1 over the helpers of `T-PLAT-17`: `hash_password`, `verify_password` (returns `False` on mismatch, never raises on mismatch), `verify_dummy` (verifies against `DUMMY_HASH` built at import with `PasswordHasher()` and a random string, result discarded). `T-PLAT-17` (platform tasks v1.2) already uses these names; this task adds the behaviour and tests of design 2.1.
    - Design: 2.1.
    - Depends on: T-PLAT-17.
    - Done when: unit tests pass: `test_req_auth_09_1_hash_starts_with_argon2id_prefix_and_uses_default_parameters`, `test_req_auth_09_2_hash_does_not_contain_the_plain_password`, `test_req_auth_09_1_verify_password_returns_false_on_mismatch_and_true_on_match`, `test_req_auth_09_1_verify_dummy_returns_nothing_and_runs_one_verification`.
    - _Requirements: REQ-AUTH-09.1, REQ-AUTH-09.2_

  - [ ] 3.2 [T-AUTH-06] Session token and CSRF functions in `core/security.py`
    - Build: in `backend/app/core/security.py` add `SessionClaims`, `IssuedSession`, `Actor`, `issue_session` (`issued_at = int(now.timestamp())`, `expires_at = issued_at + expire_minutes * 60`, new CSRF token from `secrets.token_urlsafe(32)`, only its SHA-256 hex in the token), `decode_session` (pinned algorithm, `verify_exp=False`, required claims `sub`, `iat`, `exp`, `csrf`, then `now >= expires_at` raises `AuthenticationError`), `check_csrf` (header, cookie and claim compared with `hmac.compare_digest` on UTF-8 bytes). Messages are the fixed English texts of design 2.1.
    - Design: 2.1, 4.6.
    - Depends on: T-PLAT-10, T-PLAT-12, T-PLAT-17, T-PLAT-40.
    - Done when: unit tests in `backend/tests/unit/core/test_security_session.py` pass: `test_req_auth_04_9_token_accepted_at_exp_minus_1s_and_rejected_at_exp_and_exp_plus_1s`, `test_req_auth_04_7_wrong_key_wrong_algorithm_and_tampered_token_raise_authentication_error`, `test_req_auth_10_5_empty_missing_malformed_token_and_missing_claim_raise_authentication_error`, `test_req_auth_10_5_non_integer_exp_and_non_uuid_sub_raise_authentication_error`, `test_req_auth_04_4_default_expiry_is_60_minutes_after_issue`, `test_req_auth_04_5_other_expire_minutes_gives_other_expiry`, `test_req_auth_04_8_decode_never_changes_exp`, `test_req_auth_04_6_expired_token_raises_authentication_error`, `test_req_auth_05_1_csrf_token_is_43_urlsafe_characters_and_differs_per_issue`, `test_req_auth_05_2_valid_header_cookie_claim_triple_passes`, `test_req_auth_05_3_missing_or_empty_header_raises_csrf_error`, `test_req_auth_05_4_header_differs_from_cookie_or_cookie_differs_from_claim_raises_csrf_error`, `test_req_auth_05_5_token_of_another_session_raises_csrf_error`, `test_req_auth_05_4_non_ascii_header_raises_csrf_error_not_type_error`.
    - _Requirements: REQ-AUTH-04.4, REQ-AUTH-04.5, REQ-AUTH-04.6, REQ-AUTH-04.7, REQ-AUTH-04.8, REQ-AUTH-04.9, REQ-AUTH-05.1, REQ-AUTH-05.2, REQ-AUTH-05.3, REQ-AUTH-05.4, REQ-AUTH-05.5, REQ-AUTH-10.4, REQ-AUTH-10.5_

  - [ ] 3.3 [T-AUTH-07] Auth DTOs in `schemas/auth.py`
    - Build: `backend/app/schemas/auth.py`: `LoginRequest` (`email` 1 to 254 characters, `password` 1 to 256 characters, `extra="forbid"`, email normalised with `strip().lower()`, password never trimmed), `MeRead` (`id`, `full_name`, `system_role`), `HealthRead` (`status: Literal["ok"]`). Types in `frontend/src/types/auth.ts` are written in `T-AUTH-26`.
    - Design: 2.5.
    - Depends on: T-PLAT-10, T-PLAT-13.
    - Done when: unit tests pass: `test_req_auth_01_6_me_read_fields_are_exactly_id_full_name_system_role`, `test_req_auth_08_2_me_read_has_no_email_password_or_hash_field`, `test_req_auth_09_3_health_read_has_only_status`, `test_req_auth_01_7_login_request_strips_and_lower_cases_the_email_and_keeps_the_password_unchanged`, `test_req_auth_09_3_login_request_rejects_extra_fields`, `test_req_auth_01_7_login_request_rejects_empty_and_over_long_fields`.
    - _Requirements: REQ-AUTH-01.6, REQ-AUTH-08.2, REQ-AUTH-09.3_

- [ ] 4. Repositories

  - [ ] 4.1 [T-AUTH-08] `user_repository.py`
    - Build: `backend/app/repositories/user_repository.py`: `lock_by_email` (`FOR NO KEY UPDATE` through `lock_guard` mode `GUARD_EXCLUSIVE`, calls `after_lock`), `get_by_id` (no lock), `set_locked_until`, `count`, `add`, `ping` (`SELECT 1`), `UserDirectory.display_names`. No commit, no business decision.
    - Design: 2.3.
    - Depends on: T-AUTH-01, T-PLAT-15, T-PLAT-42.
    - Done when: integration tests pass: `test_req_auth_01_7_lock_by_email_finds_the_user_by_the_normalised_address`, `test_req_auth_03_2_lock_by_email_calls_after_lock_once_and_blocks_a_second_session`, `test_req_auth_11_10_get_by_id_returns_the_current_role_and_is_active_without_a_lock`, `test_req_auth_10_11_get_by_id_returns_none_for_unknown_id`, `test_req_auth_03_2_set_locked_until_sets_and_clears_the_value`, `test_req_auth_01_7_count_and_add_create_a_user_with_the_given_role`, `test_req_auth_10_11_display_names_returns_names_for_given_ids_only`.
    - _Requirements: REQ-AUTH-01.7, REQ-AUTH-10.11, REQ-AUTH-11.10_

  - [ ] 4.2 [T-AUTH-09] `failed_login_repository.py`
    - Build: `backend/app/repositories/failed_login_repository.py`: `attempts_after` (`attempted_at > after`), `delete_not_after` (`attempted_at <= cutoff`), `add`, `delete_all`. No commit.
    - Design: 2.3, 3.2.
    - Depends on: T-AUTH-02, T-PLAT-42.
    - Done when: integration tests pass: `test_req_auth_03_8_attempts_after_excludes_a_row_exactly_at_the_cutoff`, `test_req_auth_03_8_delete_not_after_removes_the_row_exactly_at_the_cutoff_and_older`, `test_req_auth_03_7_delete_all_removes_only_the_rows_of_one_user`, `test_req_auth_03_8_add_stores_the_given_instant`.
    - _Requirements: REQ-AUTH-03.7, REQ-AUTH-03.8_

- [ ] 5. Services

  - [ ] 5.1 [T-AUTH-10] `AuthService.login`
    - Build: `backend/app/services/auth_service.py`: `AuthService.__init__(uow, clock, settings)`, `login` with the branches and storage of design 3.2 and 3.3 (unknown, inactive and locked use `verify_dummy`; wrong password stores a failure and maybe the lock; right password resets), one `clock.now()` read, default isolation, `InvalidCredentialsError` raised after the transaction ends, `LoginSession`. Log lines `login_succeeded` and `login_failed reason=...` on `shiftflow.security` with no email, password or token. No Audit Log write.
    - Design: 2.4, 3.1, 3.2, 3.3, 4.1.
    - Depends on: T-AUTH-03, T-AUTH-05, T-AUTH-06, T-AUTH-07, T-AUTH-08, T-AUTH-09, T-PLAT-12, T-PLAT-14, T-PLAT-22, T-PLAT-40.
    - Done when: integration tests (service level, fake clock) pass: `test_req_auth_01_1_active_unlocked_user_gets_login_session_with_new_csrf_token`, `test_req_auth_01_2_two_logins_give_different_csrf_tokens`, `test_req_auth_01_7_email_with_capitals_and_padding_logs_in`, `test_req_auth_01_8_login_failure_and_lock_leave_audit_log_entries_unchanged`, `test_req_auth_02_1_wrong_password_raises_invalid_credentials`, `test_req_auth_02_2_unknown_email_raises_invalid_credentials_and_stores_nothing`, `test_req_auth_02_3_deactivated_user_with_right_password_raises_invalid_credentials`, `test_req_auth_02_4_locked_user_raises_invalid_credentials`, `test_req_auth_02_5_all_four_cases_raise_the_same_error_class_code_and_message`, `test_req_auth_02_6_error_text_does_not_name_account_state`, `test_req_auth_02_7_error_code_is_invalid_credentials`, `test_req_auth_03_1_fourth_failure_does_not_lock`, `test_req_auth_03_2_fifth_failure_in_window_locks_for_15_minutes`, `test_req_auth_03_3_correct_password_while_locked_is_rejected`, `test_req_auth_03_4_correct_password_at_t_plus_15m00s_succeeds`, `test_req_auth_03_5_correct_password_at_t_plus_14m59s_is_rejected`, `test_req_auth_03_6_each_request_compares_its_own_now_with_locked_until`, `test_req_auth_03_7_success_deletes_all_failures_and_clears_locked_until`, `test_req_auth_03_8_failure_outside_the_window_is_deleted_and_not_counted`, `test_req_auth_03_9_attempt_while_locked_stores_no_failure`, `test_req_auth_03_10_attempt_while_locked_keeps_locked_until`, `test_req_auth_03_11_unknown_email_stores_no_row`, `test_req_auth_03_12_deactivated_user_attempts_store_no_row`, `test_req_auth_09_4_log_records_hold_no_email_password_or_token`.
    - _Requirements: REQ-AUTH-01.1, REQ-AUTH-01.2, REQ-AUTH-01.7, REQ-AUTH-01.8, REQ-AUTH-02.1, REQ-AUTH-02.2, REQ-AUTH-02.3, REQ-AUTH-02.4, REQ-AUTH-02.5, REQ-AUTH-02.6, REQ-AUTH-02.7, REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.3, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.6, REQ-AUTH-03.7, REQ-AUTH-03.8, REQ-AUTH-03.9, REQ-AUTH-03.10, REQ-AUTH-03.11, REQ-AUTH-03.12, REQ-AUTH-09.4_

  - [ ] 5.2 [T-AUTH-11] Lock L16 under parallel logins
    - Build: `backend/tests/integration/test_login_concurrency.py` on the harness of `T-PLAT-47`: 10 parallel wrong passwords for one account at 4 stored failures; one parallel run in which the lock wait is forced past the 3-second `lock_timeout`. Fix `AuthService.login` if a test shows a defect (the lock wait gives the generic `401`, never `409`).
    - Design: 3.4, 2.4.
    - Depends on: T-AUTH-10, T-PLAT-47.
    - Done when: `test_req_auth_03_2_ten_parallel_wrong_passwords_at_four_failures_give_one_lock_and_at_most_five_rows`, `test_req_auth_03_2_second_parallel_attempt_sees_the_lock_and_stores_nothing`, `test_req_auth_02_6_lock_wait_timeout_gives_generic_invalid_credentials_not_409` (also for an existing account) and `test_req_auth_03_2_no_5xx_in_20_repetitions` pass.
    - _Requirements: REQ-AUTH-02.6, REQ-AUTH-03.2_

  - [ ] 5.3 [T-AUTH-12] Property 2: lock is never extended and counts only real failures
    - Build: `backend/tests/unit/services/test_login_property_lockout.py`: for every sequence of up to 6 attempts (outcome wrong or correct, gap 1 s, 14 min 59 s or 15 min 0 s) compare the stored state with a straightforward reference model, using `AuthService.login` on in-memory repositories written in the test. No new property-testing library (design, Correctness Properties).
    - Design: Correctness Properties (Property 2), 3.
    - Depends on: T-AUTH-04, T-AUTH-10.
    - Done when: `test_req_auth_03_property_2_all_46656_attempt_sequences_match_the_reference_model` passes, and inside it the five assertions of Property 2 hold (no change while locked, lock set only by the fifth failure in its window, reset after success, no attempt at or after `locked_until` is locked).
    - _Requirements: REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.7, REQ-AUTH-03.8, REQ-AUTH-03.9, REQ-AUTH-03.10_

  - [ ] 5.4 [T-AUTH-13] Equal response time of the four failure cases
    - Build: `backend/tests/integration/test_login_timing.py` with the marker `timing` (excluded from the default fast run, included in the `integration` CI job): real Argon2 parameters, 5 warm-up requests, then 20 requests per case for unknown email, deactivated User, locked User and wrong password.
    - Design: 4.5, 9.2 (Timing row).
    - Depends on: T-AUTH-10.
    - Done when: `test_req_auth_02_5_median_time_of_the_four_failure_cases_differs_by_at_most_a_factor_of_1_5` and `test_req_auth_02_6_each_failure_case_runs_one_argon2_verification` (spy on `verify_password` and `verify_dummy`) pass.
    - _Requirements: REQ-AUTH-02.5, REQ-AUTH-02.6_

  - [ ] 5.5 [T-AUTH-14] `resolve_actor`, `current_user` and `check_database`
    - Build: in `backend/app/services/auth_service.py`: `resolve_actor(user_id)` (short `read_only` transaction, no lock, returns `Actor` or `None` for a missing or inactive User), `current_user(actor)` (returns `MeRead` of the actor only), `check_database` (`UserRepository.ping`, failures propagate).
    - Design: 2.4, 4.2, 5.
    - Depends on: T-AUTH-06, T-AUTH-08, T-AUTH-10.
    - Done when: integration tests pass: `test_req_auth_11_10_resolve_actor_returns_the_role_stored_now`, `test_req_auth_10_11_resolve_actor_returns_none_for_an_inactive_user`, `test_req_auth_10_11_resolve_actor_returns_none_for_a_missing_user`, `test_req_auth_11_5_actor_holds_only_user_id_and_system_role`, `test_req_auth_08_1_current_user_returns_id_full_name_and_role_of_the_actor`, `test_req_auth_08_3_current_user_returns_no_other_users_data`, `test_req_auth_10_1_check_database_raises_when_the_connection_fails`.
    - _Requirements: REQ-AUTH-08.1, REQ-AUTH-08.3, REQ-AUTH-10.1, REQ-AUTH-10.11, REQ-AUTH-11.5, REQ-AUTH-11.10_

- [ ] 6. Request wiring and API routes

  - [ ] 6.1 [T-AUTH-15] Real actor resolver and account state on every request
    - Build: in `backend/app/main.py` store `AuthService.resolve_actor` as `app.state.actor_resolver` and make `ShiftFlowRoute` stage 1 call it (`None` gives `AuthenticationError`); `request.state.actor` is the only identity services receive. Tests use the probe routes of `T-PLAT-44` with tokens from `issue_session`.
    - Design: 2.7, 5, Correctness Properties (Property 5).
    - Depends on: T-AUTH-14, T-PLAT-18, T-PLAT-19, T-PLAT-23, T-PLAT-42, T-PLAT-44.
    - Done when: `backend/tests/integration/test_account_state.py` passes: `test_req_auth_10_11_deactivated_user_gets_401_unauthenticated_with_the_same_token`, `test_req_auth_11_9_role_change_is_applied_on_the_next_request`, `test_req_auth_11_10_property_5_every_ordered_role_pair_and_deactivation`, `test_req_auth_11_5_acting_user_comes_from_the_session_only`, `test_req_auth_11_6_headers_query_and_body_user_id_or_role_do_not_change_the_actor`, `test_req_auth_11_7_curl_style_request_without_browser_headers_is_checked_the_same_way`, `test_req_auth_11_8_user_with_one_role_is_authorized_by_that_role_only`, `test_req_auth_10_8_unknown_and_inactive_user_use_error_code_unauthenticated`.
    - _Requirements: REQ-AUTH-10.8, REQ-AUTH-10.11, REQ-AUTH-11.5, REQ-AUTH-11.6, REQ-AUTH-11.7, REQ-AUTH-11.8, REQ-AUTH-11.9, REQ-AUTH-11.10_

  - [ ] 6.2 [T-AUTH-16] Health check route A1
    - Build: `backend/app/api/health.py`: `GET /health` with `public=True`, calls `service.check_database()`, returns `HealthRead` with `200`; register the router in `main.py`.
    - Design: 2.6.
    - Depends on: T-AUTH-14, T-PLAT-18, T-PLAT-23.
    - Done when: integration tests pass: `test_req_auth_10_1_health_returns_200_status_ok_without_a_cookie`, `test_req_auth_10_1_health_body_has_no_other_field`, `test_req_auth_10_1_health_with_database_down_returns_500_internal_error`.
    - _Requirements: REQ-AUTH-10.1_

  - [ ] 6.3 [T-AUTH-17] login (A2)
    - Build: `backend/app/api/auth.py` route `POST /auth/login` with `public=True`: parse `LoginRequest` with `DeferredBody`, call `service.login`, set `shiftflow_session` (`HttpOnly`) and `shiftflow_csrf` (readable) with `samesite="lax"`, `secure=settings.COOKIE_SECURE`, `path="/"`, `max_age`, return `MeRead` with `200`. No registration and no password-reset route.
    - Design: 2.6, 4.1.
    - Depends on: T-AUTH-10, T-AUTH-15, T-PLAT-16, T-PLAT-20.
    - Done when: integration tests pass: `test_req_auth_01_1_login_returns_200_and_sets_both_cookies`, `test_req_auth_01_2_response_carries_a_new_csrf_token_in_the_csrf_cookie`, `test_req_auth_01_6_body_is_me_read_without_password_or_hash`, `test_req_auth_01_7_email_case_and_padding_are_accepted`, `test_req_auth_04_1_session_cookie_is_httponly_and_samesite_lax`, `test_req_auth_04_2_secure_attribute_is_set_when_cookie_secure_is_true`, `test_req_auth_04_3_secure_attribute_is_absent_when_cookie_secure_is_false`, `test_req_auth_05_6_login_works_without_csrf_header`, `test_req_auth_10_2_login_works_without_a_session_cookie`, `test_req_auth_01_4_route_table_has_no_registration_route`, `test_req_auth_01_5_route_table_has_no_password_reset_route`.
    - _Requirements: REQ-AUTH-01.1, REQ-AUTH-01.2, REQ-AUTH-01.4, REQ-AUTH-01.5, REQ-AUTH-01.6, REQ-AUTH-01.7, REQ-AUTH-04.1, REQ-AUTH-04.2, REQ-AUTH-04.3, REQ-AUTH-05.6, REQ-AUTH-10.2_

  - [ ] 6.4 [T-AUTH-18] logout (A3) and GET /auth/me (A4)
    - Build: in `backend/app/api/auth.py`: `POST /auth/logout` (all three roles; sets both cookies to an empty value with `Max-Age=0` and the same `Path`, `SameSite` and `Secure` attributes; returns `204`; no server-side state) and `GET /auth/me` (all three roles; `service.current_user(actor=request.state.actor)`).
    - Design: 2.6, 4.2.
    - Depends on: T-AUTH-14, T-AUTH-17.
    - Done when: integration tests pass: `test_req_auth_07_1_logout_with_valid_csrf_returns_204_and_clears_both_cookies`, `test_req_auth_07_2_token_kept_by_a_client_stays_valid_until_expiry_after_logout`, `test_req_auth_07_3_logout_without_session_returns_401`, `test_req_auth_05_7_logout_with_missing_or_wrong_csrf_header_returns_403_csrf_failed`, `test_req_auth_08_1_me_returns_id_full_name_and_role_for_each_role`, `test_req_auth_08_2_me_body_has_no_password_hash_or_email`, `test_req_auth_08_3_me_returns_only_the_caller`, `test_req_auth_08_4_me_with_missing_or_expired_cookie_returns_401_unauthenticated`, `test_req_auth_10_8_logout_and_me_401_use_error_code_unauthenticated`.
    - _Requirements: REQ-AUTH-05.7, REQ-AUTH-07.1, REQ-AUTH-07.2, REQ-AUTH-07.3, REQ-AUTH-08.1, REQ-AUTH-08.2, REQ-AUTH-08.3, REQ-AUTH-08.4, REQ-AUTH-10.8_

  - [ ] 6.5 [T-AUTH-19] Lockout and generic failure over HTTP
    - Build: `backend/tests/integration/test_login_http.py`: the timeline of design 3.5 and the boundary table of `requirements.md` through `POST /auth/login` with the fake clock, with `failed_logins` and `users.locked_until` checked after each step; Property 3 over the eight failure cases (four causes, each with different letter case and padding).
    - Design: 3.3, 3.5, Correctness Properties (Property 3), 9.2.
    - Depends on: T-AUTH-04, T-AUTH-17, T-PLAT-42.
    - Done when: `test_req_auth_03_http_timeline_of_design_3_5_row_by_row`, `test_req_auth_03_7_counter_reset_four_wrong_one_success_four_wrong_does_not_lock`, `test_req_auth_03_11_five_wrong_attempts_for_unknown_email_store_nothing`, `test_req_auth_03_12_five_attempts_for_deactivated_user_store_nothing`, `test_req_auth_03_9_attempt_during_lock_keeps_unlock_time`, `test_req_auth_02_5_property_3_status_headers_body_and_no_set_cookie_are_equal_in_all_eight_cases`, `test_req_auth_02_1_to_02_4_each_case_sets_no_session_cookie`, `test_req_auth_02_7_body_is_invalid_credentials_with_message_invalid_credentials`, `test_req_auth_02_6_no_response_names_account_state`, `test_req_auth_01_8_login_failure_and_lock_add_no_audit_log_entry`, `test_req_auth_01_7_padded_mixed_case_email_locks_the_same_account` pass.
    - _Requirements: REQ-AUTH-01.7, REQ-AUTH-01.8, REQ-AUTH-02.1, REQ-AUTH-02.2, REQ-AUTH-02.3, REQ-AUTH-02.4, REQ-AUTH-02.5, REQ-AUTH-02.6, REQ-AUTH-02.7, REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.3, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.6, REQ-AUTH-03.7, REQ-AUTH-03.8, REQ-AUTH-03.9, REQ-AUTH-03.10, REQ-AUTH-03.11, REQ-AUTH-03.12_

- [ ] 7. Request-pipeline integration tests

  - [ ] 7.1 [T-AUTH-20] CSRF and order of failing checks
    - Build: `backend/tests/integration/test_csrf_and_check_order.py` over every state-changing route of the route table registered at this point (A2 excepted, plus the probe routes of `T-PLAT-44`); Property 1 on a probe state-changing route and a probe `GET` route.
    - Design: 4.4, 2.7, Correctness Properties (Property 1), 9.2 (CSRF row).
    - Depends on: T-AUTH-18, T-PLAT-44.
    - Done when: `test_req_auth_05_2_valid_header_continues_to_the_remaining_checks`, `test_req_auth_05_3_no_header_gives_403_csrf_failed_for_each_role`, `test_req_auth_05_3_wrong_role_without_header_gives_csrf_failed_not_forbidden`, `test_req_auth_05_4_header_differs_from_cookie_gives_403`, `test_req_auth_05_5_header_of_another_session_gives_403`, `test_req_auth_05_6_login_needs_no_csrf_token`, `test_req_auth_05_7_logout_with_bad_header_gives_403`, `test_req_auth_05_8_get_with_a_wrong_csrf_header_succeeds`, `test_req_auth_10_9_csrf_rejection_uses_code_csrf_failed`, `test_req_auth_10_10_role_rejection_uses_code_forbidden`, `test_req_auth_10_8_session_rejection_uses_code_unauthenticated`, `test_req_auth_12_property_1_all_60_state_changing_cases_and_the_get_cases_give_the_first_failing_check`, `test_req_auth_12_2_no_session_and_no_csrf_gives_401`, `test_req_auth_12_3_valid_session_wrong_role_missing_csrf_gives_403`, `test_req_auth_12_4_wrong_role_and_missing_resource_gives_403`, `test_req_auth_12_5_expired_session_and_wrong_role_gives_401` pass.
    - _Requirements: REQ-AUTH-05.2, REQ-AUTH-05.3, REQ-AUTH-05.4, REQ-AUTH-05.5, REQ-AUTH-05.6, REQ-AUTH-05.7, REQ-AUTH-05.8, REQ-AUTH-10.8, REQ-AUTH-10.9, REQ-AUTH-10.10, REQ-AUTH-12.1, REQ-AUTH-12.2, REQ-AUTH-12.3, REQ-AUTH-12.4, REQ-AUTH-12.5_

  - [ ] 7.2 [T-AUTH-21] CORS
    - Build: `backend/tests/integration/test_cors.py` against the application with `CORS_ORIGINS` set to the test frontend origin; no production code unless a test fails (the middleware is `T-PLAT-21`).
    - Design: 4.5, 9.2 (CORS row).
    - Depends on: T-AUTH-17, T-PLAT-21.
    - Done when: `test_req_auth_06_1_allowed_origin_gets_allow_origin_equal_to_it_and_allow_credentials_true`, `test_req_auth_06_2_other_origin_is_not_allowed_on_a_simple_request`, `test_req_auth_06_2_null_origin_is_not_allowed`, `test_req_auth_06_3_no_response_has_wildcard_origin_with_credentials`, `test_req_auth_06_4_other_origin_gets_no_access_control_allow_headers`, `test_req_auth_06_4_preflight_from_other_origin_gets_403_with_error_body`, `test_req_auth_06_1_preflight_from_allowed_origin_succeeds` pass.
    - _Requirements: REQ-AUTH-06.1, REQ-AUTH-06.2, REQ-AUTH-06.3, REQ-AUTH-06.4_

  - [ ] 7.3 [T-AUTH-22] RBAC matrix over the route table
    - Build: `backend/tests/integration/test_rbac_matrix.py`: reads `route_table` of platform design 6.5; for each registered route and for no session and each of the three roles checks the status as in design 9.2 (valid CSRF header, random UUID in the path); a route missing from the table, or a table route that should exist and does not, fails the test (the full comparison is enabled as in decision 4); client-supplied identity cases; a case with `{user_id}` of another User on the probe route.
    - Design: 2.7, 9.2 (RBAC matrix and client-supplied identity rows).
    - Depends on: T-AUTH-16, T-AUTH-18, T-PLAT-42, T-PLAT-44.
    - Done when: `test_req_auth_10_3_every_protected_route_gives_401_without_a_session`, `test_req_auth_11_1_each_route_decides_from_system_role_and_the_route_table`, `test_req_auth_11_2_role_outside_the_route_roles_gives_403_forbidden`, `test_req_auth_11_3_read_only_role_on_a_state_changing_route_gives_403`, `test_req_auth_10_10_forbidden_code_is_used_for_role_rejections`, `test_req_auth_10_1_health_never_gives_unauthenticated`, `test_req_auth_10_2_login_never_gives_unauthenticated`, `test_req_auth_11_7_every_route_class_is_shiftflowroute`, `test_req_auth_11_8_each_user_in_the_matrix_has_exactly_one_role`, `test_req_auth_11_6_x_user_id_x_user_role_query_user_id_and_body_system_role_are_ignored_or_422`, `test_req_auth_11_4_employee_with_another_users_id_in_the_path_gets_403`, `test_req_auth_11_1_route_missing_from_the_table_fails_the_test` pass.
    - _Requirements: REQ-AUTH-10.1, REQ-AUTH-10.2, REQ-AUTH-10.3, REQ-AUTH-10.10, REQ-AUTH-11.1, REQ-AUTH-11.2, REQ-AUTH-11.3, REQ-AUTH-11.4, REQ-AUTH-11.6, REQ-AUTH-11.7, REQ-AUTH-11.8, NFR-SEC-01.1, NFR-SEC-01.2_

  - [ ] 7.4 [T-AUTH-23] Fixed session lifetime over HTTP
    - Build: `backend/tests/integration/test_session_lifetime.py`: Property 4 with the fake clock, `JWT_EXPIRE_MINUTES` read at start (a second application instance with another value), and the check that only login sets `shiftflow_session`.
    - Design: 4.6, Correctness Properties (Property 4).
    - Depends on: T-AUTH-06, T-AUTH-18.
    - Done when: `test_req_auth_04_9_property_4_request_at_exp_minus_1s_is_accepted_and_at_exp_or_later_gives_401`, `test_req_auth_04_6_expired_token_on_a_protected_route_gives_401`, `test_req_auth_04_7_bad_signature_gives_401`, `test_req_auth_04_4_default_expiry_is_60_minutes`, `test_req_auth_04_5_new_expiry_applies_to_tokens_issued_after_restart`, `test_req_auth_04_8_no_authenticated_response_sets_shiftflow_session`, `test_req_auth_10_4_expired_token_gives_401_unauthenticated`, `test_req_auth_10_5_malformed_token_gives_401_unauthenticated` pass.
    - _Requirements: REQ-AUTH-04.4, REQ-AUTH-04.5, REQ-AUTH-04.6, REQ-AUTH-04.7, REQ-AUTH-04.8, REQ-AUTH-04.9, REQ-AUTH-10.4, REQ-AUTH-10.5_

  - [ ] 7.5 [T-AUTH-24] Error shape, secrets and password leak tests
    - Build: add the entries of A1 to A4 to the error-leak harness (`T-PLAT-45`) and the privacy marker flow registry (`T-PLAT-46`): a flow with a marker password, marker session token and marker CSRF token through login, failed login, `me` and logout; a response scan for the hash and password.
    - Design: 9.2 (Error shape, Secrets in logs rows), Error Handling.
    - Depends on: T-AUTH-18, T-AUTH-19, T-PLAT-41, T-PLAT-45, T-PLAT-46.
    - Done when: `test_req_auth_10_6_every_401_and_403_has_detail_code_and_message_only`, `test_req_auth_10_7_no_401_or_403_holds_a_trace_sql_error_or_internal_path`, `test_req_auth_09_3_no_response_holds_a_password_or_hash_including_errors`, `test_req_auth_09_4_marker_password_session_token_and_csrf_token_never_appear_in_captured_logs`, `test_req_auth_01_6_login_and_me_bodies_hold_no_hash_or_password`, `test_req_auth_08_2_me_body_holds_no_email` pass; each scanner fails when a marker is planted in a probe response.
    - _Requirements: REQ-AUTH-01.6, REQ-AUTH-08.2, REQ-AUTH-09.3, REQ-AUTH-09.4, REQ-AUTH-10.6, REQ-AUTH-10.7_

  - [ ] 7.6 [T-AUTH-25] Seed accounts of design section 6
    - Build: verify that `backend/seeds/base_data.py` (`T-PLAT-31`, which takes the names and addresses of design 6 since platform tasks v1.2) creates exactly the accounts of design 6 (1 HR Admin, 2 Shift Managers, 8 Employees, all `@example.com`, all active, `locked_until` empty); `backend/tests/integration/test_seed_accounts.py`. The password comes from `SEED_ACCOUNT_PASSWORD`.
    - Design: 6.
    - Depends on: T-AUTH-05, T-PLAT-31, T-PLAT-32.
    - Done when: `test_req_auth_01_1_empty_database_gets_11_users_with_the_roles_and_addresses_of_design_6`, `test_req_auth_09_1_every_seeded_hash_is_argon2id_and_verifies_against_the_environment_password`, `test_req_auth_09_2_no_seeded_hash_equals_the_password`, `test_req_auth_01_1_second_run_changes_nothing_including_after_the_password_variable_changes`, `test_req_auth_01_1_all_seeded_accounts_are_active_and_not_locked` pass.
    - _Requirements: REQ-AUTH-01.1, REQ-AUTH-09.1, REQ-AUTH-09.2_

- [ ] 8. Frontend

  - [ ] 8.1 [T-AUTH-26] Auth API functions, types and `homeRouteFor`
    - Build: `frontend/src/types/auth.ts` (`MeRead`, `SystemRole`), `frontend/src/api/auth.ts` (`login`, `logout`, `getMe` through `apiRequest`, query key `['auth','me']`), `frontend/src/lib/homeRoute.ts` (`homeRouteFor(role)`: Employee `/employee/schedule`, Shift Manager `/staff/schedules`, HR Admin `/staff/policy`), `frontend/src/hooks/useMe.ts`.
    - Design: 7.1, 7.3, 2.6.
    - Depends on: T-PLAT-36, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-AUTH-08.1 getMe returns id full_name and system_role from the response`, `REQ-AUTH-08.1 homeRouteFor maps the three roles to their home routes`, `REQ-AUTH-07.1 logout sends the CSRF header and accepts 204`, `REQ-AUTH-05.6 login sends no CSRF header`.
    - _Requirements: REQ-AUTH-08.1_

  - [ ] 8.2 [T-AUTH-27] SCR-01 Login screen (login (A2) client)
    - Build: `frontend/src/pages/LoginPage.tsx` at `/login`: `Field` "Work email" (`type="email"`, `autocomplete="username"`) and "Password" (`autocomplete="current-password"`), button "Log in", no registration and no forgot-password link, both fields non-empty before submit, success stores `MeRead` under `['auth','me']` and navigates (replace) to `homeRouteFor(role)`, `401 INVALID_CREDENTIALS` shows `ErrorSummary` with "Invalid credentials" and the fixed line "Check your work email and password and try again." (email kept, password cleared, focus on the summary, never a lock text), `422` field messages, `NETWORK_ERROR` text "The server cannot be reached. Try again.", already logged in redirects to the home route, `role="status"` line "Your session has ended. Please log in again." when `state.reason = "session-ended"`.
    - Design: 7.1.
    - Depends on: T-AUTH-26, T-PLAT-37, T-PLAT-38, T-PLAT-39.
    - Done when: `vitest` tests pass: `REQ-AUTH-02.6 the fixed hint and the server message show for each 401 and no text mentions a lock or a number of attempts`, `REQ-AUTH-01.1 successful login navigates to the home route of each of the three roles`, `REQ-AUTH-01.4 the login page has no registration link`, `REQ-AUTH-01.5 the login page has no forgot-password link`, `REQ-AUTH-02.6 after a failed login the email stays, the password is empty and focus is on the error summary`, `REQ-AUTH-08.1 an already logged-in user is redirected from /login to the home route`, `REQ-AUTH-10.3 the session-ended notice shows when the navigation state carries the reason`.
    - _Requirements: REQ-AUTH-01.1, REQ-AUTH-01.4, REQ-AUTH-01.5, REQ-AUTH-02.6, REQ-AUTH-08.1_

  - [ ] 8.3 [T-AUTH-28] SCR-02 Privacy Notice page
    - Build: `frontend/src/pages/PrivacyPage.tsx` at `/privacy`, replacing the placeholder of `T-PLAT-37`: static, no API call, same for every role and for visitors; `main` with `h1` "Privacy notice", the seven `h2` sections and the final wording of design 7.2, the table "Who can see which data" with a `caption`, and a "Back" link to `/`.
    - Design: 7.2.
    - Depends on: T-PLAT-37, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-AUTH-13.2 the notice states which data Shift Managers and HR Admins can view in the table of design 7.2`, `REQ-AUTH-13.3 the notice lists the audited actions and says logins are not recorded`, `REQ-AUTH-13.4 the page renders without a session and without any API call`, `REQ-AUTH-13.2 the page has the seven h2 headings in the order of design 7.2`, `REQ-AUTH-13.4 the table has a caption and header cells`.
    - _Requirements: REQ-AUTH-13.2, REQ-AUTH-13.3, REQ-AUTH-13.4_

  - [ ] 8.4 [T-AUTH-29] Employee `PrivacyBanner`
    - Build: `frontend/src/components/PrivacyBanner.tsx` with the text of design 7.2 and a link "Read the full privacy notice" to `/privacy`; shown above the content in the Employee layout of `T-PLAT-38` on every `/employee/...` screen; cannot be dismissed; Shift Managers and HR Admins have the header link only.
    - Design: 7.2 (Employee banner).
    - Depends on: T-AUTH-28, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-AUTH-13.1 the banner shows on every Employee route of routes.tsx`, `REQ-AUTH-13.1 the banner has no dismiss control`, `REQ-AUTH-13.2 the banner text names shifts weekly hours availability marks and Job Roles seen by managers`, `REQ-AUTH-13.3 the banner text names the audited actions and says the log cannot be edited`, `REQ-AUTH-13.1 the staff layout shows no banner but keeps the Privacy link`.
    - _Requirements: REQ-AUTH-13.1, REQ-AUTH-13.2, REQ-AUTH-13.3_

  - [ ] 8.5 [T-AUTH-30] SCR-03 redirect, SCR-04 not found and the Log out button
    - Build: `frontend/src/pages/HomeRedirectPage.tsx` (`/`: "Loading" with `role="status"`, then replace the location with `homeRouteFor(role)`; `401` goes to `/login` without a message), `frontend/src/pages/NotFoundPage.tsx` (`*` in the public layout: `h1` "Page not found", text "The page you asked for does not exist.", link "Go to the start page"), a "Log out" button in the header of the layout (calls A3; on `204` or `401` clears the cache and goes to `/login` without a reason; any other result shows `ErrorSummary` and keeps the session).
    - Design: 7.3.
    - Depends on: T-AUTH-26, T-PLAT-38.
    - Done when: `vitest` tests pass: `REQ-AUTH-08.1 the start page redirects each role to its home route`, `REQ-AUTH-10.3 a 401 on the start page goes to /login without a message`, `REQ-AUTH-13.4 the not-found page has the Privacy link and works without a session`, `REQ-AUTH-07.1 Log out on 204 clears the query cache and goes to /login`, `REQ-AUTH-07.1 Log out on 401 also clears the cache and goes to /login`, `REQ-AUTH-07.1 Log out on 500 shows the error summary and keeps the session`.
    - _Requirements: REQ-AUTH-07.1, REQ-AUTH-08.1, REQ-AUTH-10.3, REQ-AUTH-13.4_

  - [ ] 8.6 [T-AUTH-31] Session-expired handling and role change in the UI
    - Build: in `frontend/src/api/client.ts` (`T-PLAT-36`): on a `401` from any call other than login, clear the query cache once (a guard flag stops repeated runs when several calls fail together) and navigate to `/login` with `state.reason = "session-ended"`; a `401` from `GET /auth/me` on `/login`, `/privacy` or `*` means "not logged in" and shows nothing; `RequireRole` redirects to the home route of the new role after `['auth','me']` is refetched.
    - Design: 7.3 (Session ended), 5.
    - Depends on: T-AUTH-27, T-AUTH-30, T-PLAT-36.
    - Done when: `vitest` tests pass: `REQ-AUTH-10.4 a 401 on a protected call clears the cache once and routes to /login with the reason`, `REQ-AUTH-10.4 three parallel 401 responses clear the cache once`, `REQ-AUTH-10.11 a 401 caused by a deactivated account routes to /login with the reason`, `REQ-AUTH-10.3 a 401 from /auth/me on /privacy shows nothing and does not redirect`, `REQ-AUTH-11.9 RequireRole redirects to the new home route when the role changes after a refetch`.
    - _Requirements: REQ-AUTH-10.3, REQ-AUTH-10.4, REQ-AUTH-10.11, REQ-AUTH-11.9_

- [ ] 9. End-to-end journeys

  - [ ] 9.1 [T-AUTH-32] Playwright: login per role, wrong password, logout, role redirect
    - Build: `frontend/e2e/auth-and-roles/login.spec.ts` on the Compose stack with the e2e override (`T-PLAT-50`), Chromium, the seeded accounts and `SEED_ACCOUNT_PASSWORD`. The lockout journey is not run (decision 5).
    - Design: 9.3.
    - Depends on: T-AUTH-17, T-AUTH-18, T-AUTH-27, T-AUTH-30, T-AUTH-31, T-PLAT-32, T-PLAT-50.
    - Done when: Playwright tests pass: `REQ-AUTH-01.1 Employee logs in and lands on /employee/schedule`, `REQ-AUTH-01.1 Shift Manager logs in and lands on /staff/schedules`, `REQ-AUTH-01.1 HR Admin logs in and lands on /staff/policy` (each also checks `GET /auth/me` through the page, REQ-AUTH-08.1), `REQ-AUTH-02.1 wrong password shows Invalid credentials and no role hint`, `REQ-AUTH-07.1 logout returns to /login and /employee/schedule then redirects to /login`, `REQ-AUTH-11.1 an Employee opening /staff/schedules is redirected to /employee/schedule` (REQ-AUTH-11.7).
    - _Requirements: REQ-AUTH-01.1, REQ-AUTH-02.1, REQ-AUTH-02.6, REQ-AUTH-07.1, REQ-AUTH-08.1, REQ-AUTH-11.7_

  - [ ] 9.2 [T-AUTH-33] Playwright: privacy link and Employee banner
    - Build: `frontend/e2e/auth-and-roles/privacy.spec.ts`, same stack and accounts; reuses the privacy walker of `T-PLAT-51` for the reachability check.
    - Design: 9.3, 7.2.
    - Depends on: T-AUTH-17, T-AUTH-18, T-AUTH-28, T-AUTH-29, T-AUTH-30, T-PLAT-50, T-PLAT-51.
    - Done when: Playwright tests pass: `REQ-AUTH-13.4 the Privacy link opens /privacy from /login, an Employee screen, a staff screen and the not-found page` (run as each of the three roles where a session exists), `REQ-AUTH-13.1 the Employee banner is visible on every Employee screen`, `REQ-AUTH-13.2 the notice text lists what Shift Managers and HR Admins can view`, `REQ-AUTH-13.3 the notice text lists the audited actions`, `REQ-AUTH-13.1 the seven headings of design 7.2 are on /privacy`.
    - _Requirements: REQ-AUTH-13.1, REQ-AUTH-13.2, REQ-AUTH-13.3, REQ-AUTH-13.4_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "2.1", "3.1", "3.2", "3.3", "8.1", "8.3"] },
  { "id": 1, "tasks": ["1.2", "2.2", "4.1", "7.6", "8.2", "8.4", "8.5"] },
  { "id": 2, "tasks": ["4.2", "8.6"] },
  { "id": 3, "tasks": ["5.1"] },
  { "id": 4, "tasks": ["5.2", "5.3", "5.4", "5.5"] },
  { "id": 5, "tasks": ["6.1", "6.2"] },
  { "id": 6, "tasks": ["6.3"] },
  { "id": 7, "tasks": ["6.4", "6.5", "7.2"] },
  { "id": 8, "tasks": ["7.1", "7.3", "7.4", "7.5", "9.1", "9.2"] }
]
}
```

## Requirements Coverage

`REQ-AUTH-01.3` is superseded in requirements v1.1 (not testable) and has no task; it is covered by `REQ-AUTH-01.4` and `REQ-AUTH-01.5`. Task numbers below are `T-AUTH-nn`.

| Requirement | Task IDs |
| --- | --- |
| REQ-AUTH-01.1 | 10, 17, 25, 27, 32 |
| REQ-AUTH-01.2 | 10, 17 |
| REQ-AUTH-01.4 | 17, 27 |
| REQ-AUTH-01.5 | 17, 27 |
| REQ-AUTH-01.6 | 07, 17, 24 |
| REQ-AUTH-01.7 | 01, 08, 10, 17, 19 |
| REQ-AUTH-01.8 | 10, 19 |
| REQ-AUTH-02.1 | 10, 19, 32 |
| REQ-AUTH-02.2 | 10, 19 |
| REQ-AUTH-02.3 | 10, 19 |
| REQ-AUTH-02.4 | 10, 19 |
| REQ-AUTH-02.5 | 10, 13, 19 |
| REQ-AUTH-02.6 | 10, 11, 13, 19, 27, 32 |
| REQ-AUTH-02.7 | 10, 19 |
| REQ-AUTH-03.1 | 03, 04, 10, 12, 19 |
| REQ-AUTH-03.2 | 03, 04, 10, 11, 12, 19 |
| REQ-AUTH-03.3 | 10, 19 |
| REQ-AUTH-03.4 | 03, 04, 10, 12, 19 |
| REQ-AUTH-03.5 | 03, 04, 10, 12, 19 |
| REQ-AUTH-03.6 | 03, 10, 19 |
| REQ-AUTH-03.7 | 02, 09, 10, 12, 19 |
| REQ-AUTH-03.8 | 02, 03, 04, 09, 10, 12, 19 |
| REQ-AUTH-03.9 | 10, 12, 19 |
| REQ-AUTH-03.10 | 10, 12, 19 |
| REQ-AUTH-03.11 | 10, 19 |
| REQ-AUTH-03.12 | 10, 19 |
| REQ-AUTH-04.1 | 17 |
| REQ-AUTH-04.2 | 17 |
| REQ-AUTH-04.3 | 17 |
| REQ-AUTH-04.4 | 06, 23 |
| REQ-AUTH-04.5 | 06, 23 |
| REQ-AUTH-04.6 | 06, 23 |
| REQ-AUTH-04.7 | 06, 23 |
| REQ-AUTH-04.8 | 06, 23 |
| REQ-AUTH-04.9 | 06, 23 |
| REQ-AUTH-05.1 | 06 |
| REQ-AUTH-05.2 | 06, 20 |
| REQ-AUTH-05.3 | 06, 20 |
| REQ-AUTH-05.4 | 06, 20 |
| REQ-AUTH-05.5 | 06, 20 |
| REQ-AUTH-05.6 | 17, 20 |
| REQ-AUTH-05.7 | 18, 20 |
| REQ-AUTH-05.8 | 20 |
| REQ-AUTH-06.1 | 21 |
| REQ-AUTH-06.2 | 21 |
| REQ-AUTH-06.3 | 21 |
| REQ-AUTH-06.4 | 21 |
| REQ-AUTH-07.1 | 18, 30, 32 |
| REQ-AUTH-07.2 | 18 |
| REQ-AUTH-07.3 | 18 |
| REQ-AUTH-08.1 | 14, 18, 26, 27, 30, 32 |
| REQ-AUTH-08.2 | 07, 18, 24 |
| REQ-AUTH-08.3 | 14, 18 |
| REQ-AUTH-08.4 | 18 |
| REQ-AUTH-09.1 | 05, 25 |
| REQ-AUTH-09.2 | 01, 05, 25 |
| REQ-AUTH-09.3 | 07, 24 |
| REQ-AUTH-09.4 | 10, 24 |
| REQ-AUTH-10.1 | 14, 16, 22 |
| REQ-AUTH-10.2 | 17, 22 |
| REQ-AUTH-10.3 | 22, 30, 31 |
| REQ-AUTH-10.4 | 06, 23, 31 |
| REQ-AUTH-10.5 | 06, 23 |
| REQ-AUTH-10.6 | 24 |
| REQ-AUTH-10.7 | 24 |
| REQ-AUTH-10.8 | 15, 18, 20 |
| REQ-AUTH-10.9 | 20 |
| REQ-AUTH-10.10 | 20, 22 |
| REQ-AUTH-10.11 | 08, 14, 15, 31 |
| REQ-AUTH-11.1 | 22 |
| REQ-AUTH-11.2 | 22 |
| REQ-AUTH-11.3 | 22 |
| REQ-AUTH-11.4 | 22 |
| REQ-AUTH-11.5 | 14, 15 |
| REQ-AUTH-11.6 | 15, 22 |
| REQ-AUTH-11.7 | 15, 22, 32 |
| REQ-AUTH-11.8 | 01, 15, 22 |
| REQ-AUTH-11.9 | 15, 31 |
| REQ-AUTH-11.10 | 08, 14, 15 |
| REQ-AUTH-12.1 | 20 |
| REQ-AUTH-12.2 | 20 |
| REQ-AUTH-12.3 | 20 |
| REQ-AUTH-12.4 | 20 |
| REQ-AUTH-12.5 | 20 |
| REQ-AUTH-13.1 | 29, 33 |
| REQ-AUTH-13.2 | 28, 29, 33 |
| REQ-AUTH-13.3 | 28, 29, 33 |
| REQ-AUTH-13.4 | 28, 30, 33 |
