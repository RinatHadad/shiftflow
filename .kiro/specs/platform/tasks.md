Version: 1.6

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Link the verified Beta revision from both milestone branches. | Carry forward the local test results. No additional tasks were closed. |
| 2026-12-17 | Record T-PLAT-33 and T-PLAT-52 in the [Beta verification record](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md). | Reference fixtures, harness self-tests and HTTP timing checks passed locally. |
| 2026-12-17 | Record local Beta checks in [the verification record](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md). | Checked items passed the named implementation tests locally. Team review and milestone acceptance remain open. |
| 2026-12-14 | T-PLAT-13 also defines `PageQuery` and `EmptyBody` (platform design 6.1). | weekly-schedule tasks review: shared types used by several features belong in the shared schemas. |
| 2026-12-14 | T-PLAT-17 uses the names of auth-and-roles design 2.1 (`hash_password`, `verify_password`, `verify_dummy`); T-PLAT-31 takes the seed names and addresses from auth-and-roles design 6; the "actor loader" of T-PLAT-18 is the "actor resolver" of auth-and-roles design 2.7. | auth-and-roles tasks review: avoids a rename task and a correction task in auth-and-roles. |
| 2026-12-13 | T-PLAT-42 also provides the shared `client_as(user)` test fixture (session cookie and CSRF header from `core/security.py`, test actor loader); depends on T-PLAT-17 and T-PLAT-18. | rule-engine tasks review: every feature needs an authenticated test client; one shared fixture avoids eight copies. |
| 2026-12-13 | Initial implementation plan for the `platform` specification: 54 sub-tasks, `T-PLAT-01` to `T-PLAT-54`. | Tasks phase of `platform` (requirements v1.1, design v1.9). |

# Implementation Plan: Platform (System Architecture Baseline)

## Overview

This plan builds the shared foundation that the eight feature specs rely on: repository tooling, Docker Compose and database bootstrap, `core/`, migrations and shared models, the seed loader, the MCP server skeleton and backend client, the frontend shell, the test infrastructure, and the Verification Record template. It creates no feature logic. Each feature `tasks.md` adds its routes, services, rules and screens on top of these parts.

Reading guide:

- The task ID in square brackets (`T-PLAT-nn`) is stable and is the ID used for the Jira tickets. Do not renumber it.
- Each sub-task is one person, at most one working day, one pull request. The tests named under "Done when" are part of the task. No task is optional.
- Test names follow platform design 13.5: Python tests start with the lower-case ID (`test_nfr_sec_01_1_...`), Playwright and `vitest` titles start with the ID.
- "Design" names sections of `.kiro/specs/platform/design.md`.

Decisions that apply to the whole plan:

1. **Cross-cutting tests ship green on probe routes and registries.** The Route Inventory test, the error-leak test, the privacy marker test, the audit atomicity test, the Failure Mode test and the concurrency test need feature routes that do not exist yet. Platform builds each test as a table or registry driven test and proves it on test-only probe routes and probe flows under `backend/tests/support/`. Each feature `tasks.md` adds its own entries to the registries. The full run against the real application is the gate recorded in the `m-beta` Verification Record (T-PLAT-54).
2. **Ownership of modules follows platform design 2.4.** `AuditWriter` and the audit `details` models belong to `audit-log`. Platform only builds the fault-injection and immutability harness (T-PLAT-48). ORM model classes of the feature tables are written by the feature that owns the table. The migrations in group 4 are hand-written Alembic operations (no autogenerate), so they do not depend on those classes.
3. **`core/` imports no feature module** (platform design 2.2). `ShiftFlowRoute` therefore loads the acting User through a loader function that `main.py` registers at start-up. Platform tests register a test loader. `auth-and-roles` supplies the real one.
4. **Demonstration schedules in the seed** are created through the feature services, so they are added by the `weekly-schedule` tasks. The platform seed loader loads the base data only (platform design 5.7).
5. **CI is GitHub Actions** because the remote is `github.com/RinatHadad/shiftflow`.
6. No new table, column, route, role, environment variable, dependency or error code is introduced. Every dependency named below is already named in `tech.md` or in platform design (including `tzdata` from ADR-009 and the `psycopg` driver named in `DATABASE_URL`).

## Tasks

- [ ] 1. Repository skeleton and tooling

  - [x] 1.1 [T-PLAT-01] Backend project skeleton with uv
    - Build: `backend/pyproject.toml` (Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, `argon2-cffi`, `PyJWT`, `mcp`, `httpx`, `tzdata`, `psycopg`; dev: `pytest`, `ruff`, `mypy`, `pip-audit`), committed `backend/uv.lock`, package folders with `__init__.py` exactly as in `structure.md` (`api/`, `services/`, `domain/`, `repositories/`, `models/`, `schemas/`, `integrations/`, `mcp_server/`, `core/`), `backend/app/main.py` with an empty FastAPI app, `backend/seeds/__init__.py`, `backend/tests/unit/`, `backend/tests/integration/`, `ruff` and `mypy --strict` configuration, `pytest` configuration with the markers `perf` and `integration`.
    - Design: 2.2, 2.4, 11 (ADR-009), 13.1.
    - Depends on: none.
    - Done when: `uv sync --frozen`, `ruff check`, `ruff format --check`, `mypy` and `pytest` (zero tests collected is accepted) all exit 0 on a clean clone.
    - _Requirements: N/A (scaffolding)_

  - [ ] 1.2 [T-PLAT-02] Frontend project skeleton with npm
    - Build: `frontend/package.json` and committed `package-lock.json` (React 18, TypeScript with `"strict": true`, Vite, React Router, TanStack Query; dev: `vitest`, React Testing Library, Playwright, ESLint, Prettier), `frontend/tsconfig.json`, ESLint and Prettier configuration, `frontend/vite.config.ts`, empty `src/` folders as in `structure.md` (`pages/`, `components/`, `api/`, `hooks/`, `types/`, `lib/`), `frontend/tests/`, `frontend/e2e/`, an `index.html` with `lang="en"` and `dir="ltr"`.
    - Design: 8.1, 13.1.
    - Depends on: none.
    - Done when: `npm ci`, `npx tsc --noEmit`, `npx eslint .`, `npx prettier --check .` and `npx vitest --run` (with one placeholder smoke test named `test_support`) exit 0.
    - _Requirements: N/A (scaffolding)_

  - [ ] 1.3 [T-PLAT-03] Repository hygiene for secrets
    - Build: verify and complete `.gitignore` (`.env`, `.kiro/settings/mcp.json`, build and cache folders); verify that `.env.example` and `.kiro/settings/mcp.json.example` hold placeholders only; `backend/tests/unit/static/test_repository_hygiene.py`.
    - Design: 10.1 (NFR-SEC-02), 11 (ADR-008).
    - Depends on: T-PLAT-01.
    - Done when: `test_nfr_sec_02_1_only_example_env_files_are_tracked` (reads `git ls-files`), `test_nfr_sec_02_2_gitignore_lists_env_and_mcp_json`, `test_nfr_sec_02_3_example_files_contain_only_placeholders` (every secret-like value starts with `replace_with_`) and `test_nfr_sec_02_5_adr_008_records_gitleaks_docker` (file `docs/decisions/ADR-008-*.md` exists and names gitleaks and Docker) pass.
    - _Requirements: NFR-SEC-02.1, NFR-SEC-02.2, NFR-SEC-02.3, NFR-SEC-02.5_

  - [ ] 1.4 [T-PLAT-04] Audit scripts: gitleaks through Docker, `pip-audit`, `npm audit`
    - Build: `scripts/secret-scan.sh` and `scripts/secret-scan.ps1` (gitleaks run through Docker over the tracked files and the Git history), `scripts/dependency-audit.sh` and `scripts/dependency-audit.ps1` (`pip-audit` on the locked Python dependencies, `npm audit --audit-level=high` on the locked frontend dependencies), and a README section "Release checks" with the commands. Each script writes its output to standard output so it can be pasted into a Verification Record.
    - Design: 10.1 (NFR-SEC-02, NFR-SEC-04), 11 (ADR-008), 13.1 (Audit tools).
    - Depends on: T-PLAT-01, T-PLAT-02.
    - Done when: the secret scan exits 0 on the repository; a scan of a temporary directory that contains a fake key exits non-zero (the file is not committed); both dependency audit commands run and print their findings; the README commands match the scripts.
    - _Requirements: NFR-SEC-02.4, NFR-SEC-04.1, NFR-SEC-04.2_

  - [ ] 1.5 [T-PLAT-05] CI workflow, first version
    - Build: `.github/workflows/ci.yml` with jobs `backend` (`uv sync --frozen`, `ruff`, `mypy`, `pytest backend/tests/unit`), `frontend` (`npm ci`, `tsc --noEmit`, ESLint, Prettier, `vitest --run`) and `secret-scan` (gitleaks run through Docker). The integration and end-to-end jobs are added by T-PLAT-53.
    - Design: 13.1, 11 (ADR-008).
    - Depends on: T-PLAT-01, T-PLAT-02, T-PLAT-04.
    - Done when: the workflow is green on a pull request; a pull request with a planted fake key (not merged) turns the `secret-scan` job red; the workflow needs no secret and no network call outside package downloads.
    - _Requirements: NFR-SEC-02.4_

- [ ] 2. Docker Compose and database bootstrap

  - [ ] 2.1 [T-PLAT-06] Database init script and the `db` service
    - Build: `backend/docker/db-init/01-roles-and-databases.sh` (creates the application role and the MCP role from the environment, sets `ALTER ROLE ... SET default_transaction_read_only = on` for the MCP role, creates `shiftflow_test`, revokes `PUBLIC` privileges on the schema, no `CREATE` for the application role), the first version of `docker-compose.yml` with the `db` service only (`postgres:16`, owner variables passed as the image's bootstrap user, `pgdata` volume, init folder mounted read-only, `127.0.0.1:5432:5432`, `pg_isready` health check), `backend/tests/integration/test_db_bootstrap.py` (plain engine from the environment URLs).
    - Design: 5.6, 9.1, 9.2, 9.3, 12 (R-05).
    - Depends on: T-PLAT-01.
    - Done when: `docker compose up -d db` is healthy on an empty volume; `test_nfr_aud_03_4_application_role_is_not_superuser_and_not_owner`, `test_nfr_sec_01_8_mcp_role_is_read_only_by_default`, `test_nfr_aud_03_4_shiftflow_test_database_exists` and `test_nfr_aud_03_4_public_has_no_schema_privileges` pass; a second `up` on the same volume does not re-run the script.
    - _Requirements: NFR-AUD-03.4, NFR-SEC-01.8_

  - [ ] 2.2 [T-PLAT-07] Backend image and entrypoint skeleton
    - Build: `backend/Dockerfile` (Python 3.12, `uv sync --frozen`, one image used by `backend` and `mcp`), `backend/docker/entrypoint.sh` with the three steps of design 9.4 as functions (`alembic upgrade head` with `MIGRATION_DATABASE_URL`, the seed step as a call to a module added by T-PLAT-32, then `exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${WORKER_PROCESSES:-1}"`), a static check in `backend/tests/unit/static/test_entrypoint.py`.
    - Design: 9.1, 9.4, 10.1 (NFR-CONC-02).
    - Depends on: T-PLAT-01.
    - Done when: `docker build backend` succeeds; `test_nfr_conc_02_2_entrypoint_reads_worker_processes_from_environment` and `test_nfr_conc_02_4_worker_default_is_one` (the entrypoint default is `1` and `.env.example` lists `WORKER_PROCESSES=1`) pass.
    - _Requirements: NFR-CONC-02.2, NFR-CONC-02.4, NFR-REL-04.2_

  - [ ] 2.3 [T-PLAT-08] Frontend image and nginx
    - Build: `frontend/Dockerfile` (multi-stage: Node build with `VITE_API_BASE_URL` as a build argument from `.env`, then `nginx:alpine`), `frontend/nginx.conf` (static files, fallback to `index.html` for client-side routes).
    - Design: 9.1.
    - Depends on: T-PLAT-02.
    - Done when: `docker build frontend` succeeds; the container serves `/` and a deep link such as `/staff/schedules` with status `200` and the same `index.html`.
    - _Requirements: NFR-REL-04.1_

  - [ ] 2.4 [T-PLAT-09] Complete `docker-compose.yml` and the README start section
    - Build: add the services `backend`, `mcp` (same image, command `python -m app.mcp_server`, port `127.0.0.1:8001:8001`) and `frontend` (`127.0.0.1:5173:80`) to `docker-compose.yml`; `backend` waits for `db` healthy and does not depend on `mcp`; health check of `backend` through `GET /api/v1/health` with the standard library; `README.md` section "Run" (copy `.env.example` to `.env`, one command `docker compose up --build`, open `http://localhost:5173`, use the host name `localhost` for the SPA and the API because of the CSRF cookie, seeded accounts).
    - Design: 9.1, 9.5, 12 (R-04).
    - Depends on: T-PLAT-06, T-PLAT-07, T-PLAT-08.
    - Done when: `backend/tests/integration/test_compose_file.py` (parses `docker compose config --format json`) passes with `test_nfr_rel_04_1_four_services_frontend_backend_db_mcp`, `test_nfr_rel_01_5_backend_does_not_depend_on_mcp` and `test_nfr_rel_04_1_published_ports_bind_to_loopback_only`; the README command is the command that the manual check of T-PLAT-54 uses.
    - _Requirements: NFR-REL-04.1, NFR-REL-01.5_

- [ ] 3. `core/` foundation

  - [x] 3.1 [T-PLAT-10] Shared enums, time rules and the injectable clock
    - Build: `backend/app/domain/enums.py` (`SystemRole`, `ScheduleStatus`, `HandoffStatus`, `RuleCode`, `AuditAction`, `AuditEntityType`, `AvailabilityMark`), `backend/app/domain/time_rules.py` (Work Week start and end for a date, half-open end at the next Sunday 00:00 local, local calendar date of an instant, Sunday check, lock deadline from the Work Week start and the lock offset in elapsed hours, all taking `tz: ZoneInfo`), `backend/app/core/clock.py` (`Clock` protocol, `SystemClock` as the only reader of the system clock).
    - Design: 2.3, 4.4.
    - Depends on: T-PLAT-01.
    - Done when: unit tests in `backend/tests/unit/domain/` pass: `test_nfr_rel_03_3_lock_deadline_one_second_before_at_and_after` (`lock_offset_hours` 0, 24 and 168), `test_nfr_rel_03_2_domain_modules_import_no_core_module`, Work Week tests across the daylight-saving change dates of `Asia/Jerusalem`, a local-date test for an instant just before and after local midnight, and a test that every enum value is the upper-case name used in the API.
    - _Requirements: NFR-REL-03.1, NFR-REL-03.2, NFR-REL-03.3_

  - [ ] 3.2 [T-PLAT-11] Settings with startup guards
    - Build: `backend/app/core/settings.py`: `Settings` from `os.environ` through an explicit variable registry (every variable of design 9.2); guards: `CORS_ORIGINS` never contains `*`; in `APP_ENV=production` a value starting with `replace_with_` stops the start; `JWT_SECRET_KEY` has at least 32 characters; the MCP token is not empty; `BUSINESS_TIMEZONE` loads through `ZoneInfo` at start (ADR-009).
    - Design: 2.3, 9.2, 9.6, 11 (ADR-009), 14.2 (Q-01).
    - Depends on: T-PLAT-03.
    - Done when: `test_nfr_rel_04_4_settings_registry_matches_env_example` (both directions), `test_nfr_sec_02_3_placeholders_work_only_in_development`, `test_nfr_sec_02_3_production_refuses_placeholders`, `test_nfr_sec_02_3_cors_wildcard_is_refused`, `test_nfr_sec_02_3_short_jwt_key_is_refused` and `test_nfr_rel_04_4_unknown_timezone_stops_start` pass.
    - _Requirements: NFR-REL-04.4, NFR-SEC-02.3_

  - [ ] 3.3 [T-PLAT-12] Error hierarchy and database error mapper
    - Build: `backend/app/core/errors.py`: `CheckStage` (the seven stages), `AppError` and the classes of design 3.6 with their status, code, stage and extra fields (`ForbiddenError(stage)`), `map_db_error` (named unique or exclusion violation to `ConflictError`; `55P03`, `40P01`, `40001` to `ConflictError`; other `DBAPIError` to `InternalError`; the login-route variant that gives `InvalidCredentialsError` for `55P03`).
    - Design: 3.1, 3.6, 4.3.
    - Depends on: T-PLAT-01.
    - Done when: `test_nfr_sec_03_1_each_error_class_has_status_code_and_stage` (one case per class), `test_nfr_conc_01_5_lock_deadlock_and_serialization_errors_map_to_409`, `test_nfr_conc_01_5_unique_violation_by_constraint_name_maps_to_409`, `test_nfr_sec_03_2_other_db_errors_map_to_internal_error_without_text` and `test_nfr_sec_03_2_login_lock_timeout_gives_generic_401` pass.
    - _Requirements: NFR-SEC-03.1, NFR-SEC-03.2, NFR-CONC-01.5_

  - [ ] 3.4 [T-PLAT-13] Shared schemas
    - Build: `backend/app/schemas/common.py`: strict base model (`extra="forbid"`, strict mode), `ErrorBody`, `Page[T]`, `Items[T]`, `PageQuery` (`page`, `page_size`, platform 6.1), `EmptyBody` (no field; any field gives `422`), UTC datetime type (output ISO 8601 with `Z`, whole seconds; input without offset rejected), hours type (2 decimals, half up).
    - Design: 2.3, 6.1.
    - Depends on: T-PLAT-01.
    - Done when: `test_nfr_sec_03_3_error_body_has_only_code_and_message_plus_allowed_extras`, a timestamp round trip test (`2026-12-13T05:00:00Z`), a rejection test for a datetime without offset, rounding tests (`0.125` to `0.13`, `7.994` to `7.99`) and an unknown-field rejection test pass.
    - _Requirements: NFR-SEC-03.3_

  - [ ] 3.5 [T-PLAT-14] Engine and unit of work
    - Build: `backend/app/core/db.py`: engine factory with `hide_parameters=True`, `UnitOfWork.transaction(read_only=False)` (new session, `SET LOCAL lock_timeout = '3s'`, commit on normal exit, rollback on any exception, always close; `read_only=True` uses `REPEATABLE READ` and a read-only transaction).
    - Design: 4.1, 2.3.
    - Depends on: T-PLAT-06, T-PLAT-11, T-PLAT-12.
    - Done when: integration tests (plain test engine until T-PLAT-42): `test_nfr_aud_02_2_exception_after_insert_rolls_back_every_write`, `test_nfr_aud_02_1_commit_only_when_block_ends_normally`, `test_nfr_rel_03_4_read_only_transaction_rejects_writes`, `test_nfr_conc_01_5_lock_timeout_is_three_seconds` and `test_nfr_priv_03_1_sql_error_text_contains_no_parameter_values` pass.
    - _Requirements: NFR-AUD-02.1, NFR-AUD-02.2, NFR-PRIV-03.1, NFR-CONC-01.5_

  - [ ] 3.6 [T-PLAT-15] Lock probe and lock helpers
    - Build: `backend/app/core/probes.py` (`after_lock`, no-op by default), `backend/app/repositories/base.py`: `lock_contested` (`FOR UPDATE NOWAIT`), `lock_guard` with the modes `GUARD_SHARE`, `GUARD_EXCLUSIVE` (`FOR UPDATE` on `weekly_schedules`, `FOR NO KEY UPDATE` on `users` and `job_roles`), `SETTLE` and `LEAF`; IDs are locked in ascending order; every lock call goes through `after_lock`.
    - Design: 2.3, 4.2, 12 (R-02).
    - Depends on: T-PLAT-12, T-PLAT-14.
    - Done when: integration tests with two sessions on a temporary table: `test_nfr_conc_01_1_second_contested_lock_fails_with_55p03`, `test_nfr_conc_01_1_guard_share_waits_then_times_out_as_conflict`, `test_nfr_conc_01_1_ids_are_locked_in_ascending_order`, `test_nfr_conc_01_1_after_lock_is_called_once_per_lock` and `test_nfr_conc_02_3_helpers_use_no_in_memory_lock` pass.
    - _Requirements: NFR-CONC-01.1, NFR-CONC-02.3_

  - [ ] 3.7 [T-PLAT-16] Check pipeline and deferred input
    - Build: `backend/app/core/checks.py`: `CheckPipeline` (steps as `(CheckStage, callable)`, run sorted by stage with a stable order inside a stage, stop at the first `AppError`; with `APP_ENV=test` raise `AssertionError` when a step raises an error of an earlier stage, a later stage is allowed), `Deferred`, `DeferredBody`, `DeferredQuery` (`parse()` strict with `extra="forbid"` raising `ValidationFailedError` with the field list, `peek(name)` lenient and never raising).
    - Design: 3.1, 3.2 items 3 and 4.
    - Depends on: T-PLAT-12, T-PLAT-13.
    - Done when: `test_nfr_sec_01_5_check_order_all_127_stage_subsets` (Property 1), the table-driven order cases of REQ-AUTH-12.1 to 12.5 and the override table of REQ-OVER-12, `test_nfr_sec_01_5_earlier_stage_error_fails_assertion_in_test_mode`, `test_nfr_sec_01_5_later_stage_error_from_a_step_is_allowed`, `test_nfr_sec_03_3_deferred_parse_lists_fields_without_internal_text`, `test_nfr_sec_01_5_peek_never_raises_on_malformed_json` pass.
    - _Requirements: NFR-SEC-01.5, NFR-SEC-03.3_

  - [ ] 3.8 [T-PLAT-17] Security helpers
    - Build: `backend/app/core/security.py`: Argon2id hashing with `PasswordHasher()` defaults under the public names of auth-and-roles design 2.1 (`hash_password`, `verify_password`, `verify_dummy` against a `DUMMY_HASH` built at import), JWT encode and decode (`JWT_ALGORITHM` pinned in `decode(algorithms=[...])`, library `exp` check disabled, `now >= exp` checked against the clock, claims `sub`, `iat`, `exp`, `csrf` only), CSRF token creation (`secrets.token_urlsafe(32)`) and check (header equals cookie and `SHA-256(header)` equals the `csrf` claim, both with `hmac.compare_digest`).
    - Design: 2.3, 3.4.
    - Depends on: T-PLAT-10, T-PLAT-11, T-PLAT-12.
    - Done when: `test_nfr_rel_03_3_session_expiry_59m59s_60m00s_60m01s` (uses a fake clock object until T-PLAT-40), `test_nfr_sec_01_3_csrf_mismatch_cases_header_cookie_claim`, `test_nfr_sec_01_6_algorithm_none_and_other_algorithms_are_rejected`, `test_nfr_priv_03_1_token_claims_hold_no_role_name_or_email`, `test_nfr_sec_01_6_dummy_verify_runs_one_hash_verification` and a hash round trip test pass.
    - _Requirements: NFR-SEC-01.3, NFR-SEC-01.6, NFR-REL-03.3, NFR-PRIV-03.1_

  - [ ] 3.9 [T-PLAT-18] `ShiftFlowRouter` and authentication (stage 1)
    - Build: `backend/app/core/routing.py`: `ShiftFlowRouter.add_api_route(..., roles=None, public=False)` raising at import time when neither is given, role constants, `ShiftFlowRoute` stage 1 (the actor loader registered here is the "actor resolver" of auth-and-roles design 2.7; session cookie, JWT signature and algorithm, expiry by the injectable clock, User loaded on every request through the registered actor loader, inactive or missing User gives `401 UNAUTHENTICATED`), `request.state.actor`.
    - Design: 3.1, 3.2 items 1 and 2, 3.4.
    - Depends on: T-PLAT-10, T-PLAT-12, T-PLAT-17.
    - Done when: ASGI unit tests with a test actor loader: `test_nfr_sec_01_1_missing_invalid_expired_session_gives_401_unauthenticated`, `test_nfr_sec_01_1_inactive_or_missing_user_gives_401`, `test_nfr_sec_01_2_route_without_roles_or_public_fails_at_import`, `test_nfr_sec_01_1_role_comes_from_the_user_row_not_the_token`, and a test that stage 1 runs before the request body is read pass.
    - _Requirements: NFR-SEC-01.1, NFR-SEC-01.2_

  - [ ] 3.10 [T-PLAT-19] Stage 2 (CSRF and role) and raw input handling
    - Build: extend `ShiftFlowRoute`: CSRF check for `POST`, `PUT`, `PATCH`, `DELETE` (login excepted, `GET` ignored), then the role check (`403 CSRF_FAILED` before `403 FORBIDDEN`), raw body bytes and raw query string stored on `request.state`, path IDs declared as `str`; a static helper that lists every route's `route_class` and parameters for T-PLAT-43.
    - Design: 3.1, 3.2 items 2 and 3, 3.4.
    - Depends on: T-PLAT-13, T-PLAT-16, T-PLAT-18.
    - Done when: `test_nfr_sec_01_3_state_changing_route_without_csrf_gives_403_csrf_failed`, `test_nfr_sec_01_2_wrong_role_gives_403_forbidden`, `test_nfr_sec_01_5_csrf_failure_wins_over_role_failure_in_the_code`, `test_nfr_sec_01_5_malformed_body_from_wrong_role_gives_403_and_from_no_session_401`, `test_nfr_sec_01_3_get_ignores_csrf_header` and `test_nfr_sec_01_1_openapi_lists_deferred_inputs_through_openapi_extra` pass.
    - _Requirements: NFR-SEC-01.2, NFR-SEC-01.3, NFR-SEC-01.5_

  - [ ] 3.11 [T-PLAT-20] Exception handlers
    - Build: `backend/app/core/error_handlers.py`: handler for `AppError` (status, code, English message, extra fields `violations` or `fields`), mapping of Starlette `HTTPException` (unknown route to `NOT_FOUND`, unsupported method to `METHOD_NOT_ALLOWED`) and `RequestValidationError` (to `VALIDATION_ERROR`), a generic handler that logs once with the request ID and returns `500` with the fixed body `{"detail": {"code": "INTERNAL_ERROR", "message": "An internal error occurred."}}`.
    - Design: 3.6, 10.1 (NFR-SEC-03).
    - Depends on: T-PLAT-12, T-PLAT-13.
    - Done when: `test_nfr_sec_03_1_unexpected_exception_gives_fixed_500_body` (Property 2), `test_nfr_sec_03_2_response_has_no_traceback_sqlalchemy_psycopg_file_path_or_sql`, `test_nfr_sec_03_3_unknown_route_and_unsupported_method_use_error_format`, `test_nfr_sec_03_3_violations_are_rounded_and_omit_hours_for_r1_and_r2`, `test_nfr_sec_03_2_status_text_and_headers_hold_no_internal_detail` pass.
    - _Requirements: NFR-SEC-03.1, NFR-SEC-03.2, NFR-SEC-03.3_

  - [ ] 3.12 [T-PLAT-21] CORS subclass and response headers
    - Build: `ShiftFlowCORSMiddleware` in `backend/app/core/error_handlers.py` (allowed origins from `CORS_ORIGINS`, `allow_credentials=True`, methods `GET, POST, PUT, PATCH, DELETE`, headers `Content-Type, X-CSRF-Token`, exposed header `X-Request-ID`; a rejected preflight answers `403` with the JSON error body); a middleware that adds `Cache-Control: no-store` to every response.
    - Design: 3.5, 6.1.
    - Depends on: T-PLAT-11, T-PLAT-20.
    - Done when: `test_nfr_sec_01_4_other_origin_gets_no_access_control_allow_headers`, `test_nfr_sec_01_4_configured_origin_gets_credentials_header`, `test_nfr_sec_03_3_rejected_preflight_is_403_with_json_error_body`, `test_nfr_priv_05_5_every_response_has_cache_control_no_store` pass.
    - _Requirements: NFR-SEC-01.4, NFR-SEC-03.3, NFR-PRIV-05.5_

  - [ ] 3.13 [T-PLAT-22] Application logging
    - Build: `backend/app/core/logging.py`: JSON formatter (fields of design 3.8), the five logger names, a redaction filter with a registry of secret values (JWT key, MCP token, database passwords) replacing them with `***` in message and arguments, request-ID middleware (`X-Request-ID` header, never in a body), request log line with the route template and no body, header, cookie or query value, Uvicorn access log disabled.
    - Design: 3.8.
    - Depends on: T-PLAT-11.
    - Done when: `test_nfr_priv_02_2_log_line_has_user_id_and_no_name_or_email`, `test_nfr_priv_03_1_registered_secret_is_replaced_in_message_and_arguments`, `test_nfr_priv_03_2_query_string_values_and_headers_are_not_logged`, `test_nfr_priv_03_1_debug_level_still_redacts`, `test_nfr_sec_03_2_request_id_header_present_and_absent_from_body` pass.
    - _Requirements: NFR-PRIV-02.2, NFR-PRIV-03.1, NFR-PRIV-03.2_

  - [ ] 3.14 [T-PLAT-23] Application factory in `main.py`
    - Build: `backend/app/main.py`: create `Settings`, `SystemClock`, engine, `get_clock` dependency, middleware order (request ID, CORS, no-store), exception handlers, a registration point for feature routers and for the actor loader; no feature route.
    - Design: 2.1, 3.3, 4.4.
    - Depends on: T-PLAT-10, T-PLAT-14, T-PLAT-19, T-PLAT-20, T-PLAT-21, T-PLAT-22.
    - Done when: `test_nfr_sec_03_3_empty_application_answers_unknown_route_with_json_404`, `test_nfr_rel_03_1_clock_is_created_once_and_injected`, `test_nfr_sec_01_4_middleware_order_applies_cors_to_error_responses`, and `mypy --strict` over `backend/app/core/` and `backend/app/main.py` pass.
    - _Requirements: NFR-SEC-03.3, NFR-REL-03.1_

- [ ] 4. Migrations and shared models

  - [ ] 4.1 [T-PLAT-24] Alembic setup, declarative base and grant helper
    - Build: `backend/alembic.ini`, `backend/alembic/env.py` (uses `MIGRATION_DATABASE_URL`, the owner role), `backend/app/models/base.py` (declarative base with the naming convention `pk_`, `fk_`, `uq_`, `ck_`, `ix_`), a grant helper in `backend/alembic/grants.py` that issues explicit `GRANT` statements to the application role and the MCP role named in the environment (no default privileges), an empty first revision.
    - Design: 5.2, 5.6, 9.3.
    - Depends on: T-PLAT-06, T-PLAT-11.
    - Done when: `alembic upgrade head` and `alembic downgrade base` run on the empty `shiftflow_test` database; `test_nfr_rel_04_2_migration_applies_idempotently_twice`; `test_nfr_aud_03_4_grant_helper_issues_only_listed_privileges` pass.
    - _Requirements: NFR-REL-04.2, NFR-AUD-03.4_

  - [ ] 4.2 [T-PLAT-25] Migration: identity and rule tables
    - Build: revision creating `users`, `failed_logins`, `job_roles`, `user_job_roles`, `scheduling_policy` with the columns, `CHECK` constraints, unique indexes (`uq_users_email`, `uq_job_roles_name_lower`, `uq_scheduling_policy_singleton`) and indexes of design 5.3, with grants of 5.6 in the same revision.
    - Design: 5.2, 5.3, 5.6, 4.3.
    - Depends on: T-PLAT-24.
    - Done when: `test_nfr_priv_01_1_users_table_holds_only_allowed_fields`, constraint tests through the owner connection (`system_role` outside the three values, `email` not lower case, policy values outside `0-24`, `1-80`, `0-168`, a second policy row, a duplicate lower-case Job Role name) all fail with the named constraint; `alembic downgrade` removes the tables.
    - _Requirements: NFR-PRIV-01.1, NFR-PRIV-01.2_

  - [ ] 4.3 [T-PLAT-26] Migration: schedule tables
    - Build: revision creating `weekly_schedules`, `shift_slots`, `availability_submissions` with the constraints and indexes of 5.3 (`uq_weekly_schedules_week_start_date`, Sunday check, status check, the publication check on `published_at` and `weekly_hour_cap_at_publish`, `end_time > start_time`, 24-hour maximum, `assigned_via_override` check, partial index on `assigned_employee_id`, `uq_availability_submissions_employee_slot`, `ON DELETE CASCADE` on `availability_submissions.shift_slot_id`), grants of 5.6.
    - Design: 4.3, 5.3, 5.6.
    - Depends on: T-PLAT-25.
    - Done when: constraint tests: `test_nfr_conc_01_1_duplicate_week_start_date_violates_uq_weekly_schedules_week_start_date` (and `map_db_error` gives `ConflictError`), non-Sunday week start rejected, slot with `end <= start` and 24 h 1 s rejected, publication check rejects `PUBLISHED` without `published_at`, deleting a slot cascades its availability rows, upsert on the availability unique index updates the mark.
    - _Requirements: NFR-CONC-01.1, NFR-PRIV-01.2_

  - [ ] 4.4 [T-PLAT-27] Migration: handoff offers and publication override employees
    - Build: revision creating `handoff_offers` (all `CHECK` constraints of 5.3, partial unique index `uq_handoff_offers_active_slot` on `(shift_slot_id)` where status is `OPEN` or `CLAIMED`, indexes) and `publication_override_employees` (composite primary key), grants of 5.6.
    - Design: 4.3, 5.3, 5.6.
    - Depends on: T-PLAT-26.
    - Done when: `test_nfr_conc_01_1_second_active_offer_for_one_slot_violates_uq_handoff_offers_active_slot`, a terminal offer does not block a new offer for the same slot, `claimant_id` equal to `offering_employee_id` rejected, `OPEN` with a claimant rejected, `CLAIMED` without a claimant rejected, `cancellation_source` set only with status `CANCELLED`, `rejection_reason` only with `REJECTED`.
    - _Requirements: NFR-CONC-01.1, NFR-PRIV-01.2_

  - [ ] 4.5 [T-PLAT-28] Migration: holiday and audit tables
    - Build: revision creating `public_holidays` (`uq_public_holidays_date`), `holiday_retrievals` (year check `2000-2100`) and `audit_log_entries` (`GENERATED ALWAYS AS IDENTITY` `seq`, actor check, action and entity type checks listing the nine Action Names and four entity types, the three indexes, `uq_audit_once_per_entity`), grants of 5.6 (`SELECT` and `INSERT` only on the audit table, identity sequence `USAGE` only if the privilege test of T-PLAT-30 needs it).
    - Design: 4.3, 5.3, 5.6.
    - Depends on: T-PLAT-27.
    - Done when: `test_nfr_aud_03_4_application_role_cannot_update_or_delete_audit_entry` (permission error for both, entry unchanged), `test_nfr_aud_01_2_action_check_lists_exactly_the_nine_action_names`, `test_nfr_aud_01_1_actor_check_requires_user_id_only_for_user_actor`, duplicate `SCHEDULE_LOCKED` for one schedule violates `uq_audit_once_per_entity`, two `HANDOFF_APPROVED` entries for one offer do not.
    - _Requirements: NFR-AUD-03.4, NFR-AUD-01.2, NFR-PRIV-01.2_

  - [ ] 4.6 [T-PLAT-29] Schema tests: allowlist, enum parity and no migration data
    - Build: `backend/tests/integration/test_schema.py`: reads the JSON block `allowlist` from `.kiro/specs/platform/design.md` and compares it with `information_schema.columns` of the migrated test database; enum parity test between `domain/enums.py` and the `CHECK` value lists of `system_role`, `status` (both tables), `action`, `entity_type`, `actor_type`.
    - Design: 5.5, 5.2, 10.1 (NFR-PRIV-01, NFR-PRIV-04), 12 (R-13).
    - Depends on: T-PLAT-10, T-PLAT-28.
    - Done when: `test_nfr_priv_01_1_schema_matches_the_allowlist_in_both_directions`, `test_nfr_priv_01_3_unlisted_column_fails_the_schema_test` (a temporary `ALTER TABLE ... ADD COLUMN` in a rolled-back transaction), `test_nfr_priv_01_2_no_table_or_column_for_payroll_bank_national_id_phone_gps`, `test_nfr_priv_04_2_migrations_insert_no_data` (every table is empty after `alembic upgrade head`) and `test_nfr_aud_01_2_enum_values_equal_check_constraint_values` pass.
    - _Requirements: NFR-PRIV-01.1, NFR-PRIV-01.2, NFR-PRIV-01.3, NFR-PRIV-04.2_

  - [ ] 4.7 [T-PLAT-30] Grants and database privilege tests
    - Build: `backend/tests/integration/test_grants.py`: compares `information_schema.role_table_grants` with the privilege matrix of 5.6 in both directions for the application role and the MCP role; connects as each role for the negative checks.
    - Design: 5.6, 10.1 (NFR-AUD-03, NFR-SEC-01), 12 (R-05, R-13).
    - Depends on: T-PLAT-06, T-PLAT-28.
    - Done when: `test_nfr_aud_03_4_grant_matrix_matches_in_both_directions`, `test_nfr_aud_03_4_application_role_update_and_delete_on_audit_fail_and_entry_unchanged`, `test_nfr_sec_01_8_mcp_role_insert_update_delete_fail`, `test_nfr_sec_01_8_mcp_role_select_on_users_and_audit_fails`, `test_nfr_aud_03_4_application_role_is_not_superuser` and `test_nfr_aud_03_4_no_privilege_for_public_on_any_table` pass.
    - _Requirements: NFR-AUD-03.4, NFR-SEC-01.8_

- [ ] 5. Seed loader

  - [ ] 5.1 [T-PLAT-31] Base seed loader
    - Build: `backend/seeds/` (`__init__.py`, `base_data.py`, `run.py`): default Scheduling Policy row (rest 8, cap 42, lock offset 24), three Job Roles (Barista, Cashier, Shift Lead), one HR Admin, two Shift Managers, eight Employees with Qualifications, with exactly the invented names and `@example.com` addresses of auth-and-roles design 6, every password read from `SEED_ACCOUNT_PASSWORD` and hashed with `core/security.py` at load time. Uses SQLAlchemy Core with local `table()` constructs, so no feature ORM class is needed.
    - Design: 5.7, 2.4.
    - Depends on: T-PLAT-11, T-PLAT-17, T-PLAT-25.
    - Done when: `test_nfr_priv_04_1_every_seed_email_is_in_example_com`, `test_nfr_priv_04_2_seed_creates_policy_roles_users_and_qualifications`, `test_nfr_priv_04_2_seed_stores_no_plain_password` (every `password_hash` verifies against the environment password and no table holds the plain text), `test_nfr_sec_02_3_seed_refuses_placeholder_password_in_production` pass.
    - _Requirements: NFR-PRIV-04.1, NFR-PRIV-04.2, NFR-SEC-02.3_

  - [ ] 5.2 [T-PLAT-32] Start sequence and seed on an empty database
    - Build: `backend/seeds/run_if_empty.py` (one transaction, `pg_advisory_xact_lock`, `SELECT count(*) FROM users`, zero runs the loader, non-zero changes nothing), connect it to the seed step of `backend/docker/entrypoint.sh`; the container exits with an error and does not serve when the migration or the seed fails.
    - Design: 9.4, 5.7.
    - Depends on: T-PLAT-07, T-PLAT-28, T-PLAT-31.
    - Done when: `test_nfr_rel_04_5_seed_loads_on_empty_database_without_extra_command`, `test_nfr_rel_04_6_seed_leaves_non_empty_database_unchanged` (row counts and a checksum of every table before and after), `test_nfr_rel_04_6_two_simultaneous_starts_load_the_seed_once`, `test_nfr_rel_04_2_failed_migration_stops_the_container_before_serving` pass.
    - _Requirements: NFR-REL-04.5, NFR-REL-04.6, NFR-REL-04.2_

  - [x] 5.3 [T-PLAT-33] Reference Dataset generator
    - Build: `backend/seeds/reference_dataset.py` (`python -m seeds.reference_dataset --variant clean|violations`): 30 Employees, one Weekly Schedule with 200 Shift Slots each assigned to one of the 30 Employees, deterministic (no randomness, fixed dates), `@example.com` addresses; the `violations` variant holds at least one Violation of each of `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP`. It is not run on start.
    - Design: 5.7, 10.2, 13.1 (Performance).
    - Depends on: T-PLAT-26, T-PLAT-31.
    - Done when: `test_nfr_perf_01_1_reference_dataset_has_30_employees_and_200_assigned_slots`, `test_nfr_perf_01_1_clean_variant_has_no_violation_by_independent_brute_force_check` (the test computes R1 to R4 itself, quadratic and unoptimised), `test_nfr_perf_01_3_violation_variant_has_all_four_rule_codes`, `test_nfr_priv_04_1_reference_dataset_emails_use_example_com` and `test_nfr_priv_04_2_generator_is_not_called_by_the_entrypoint` pass.
    - _Requirements: NFR-PERF-01.1, NFR-PERF-01.3, NFR-PRIV-04.1_

- [ ] 6. MCP server skeleton and backend client

  - [ ] 6.1 [T-PLAT-34] MCP server skeleton with token middleware and read-only engine
    - Build: `backend/app/mcp_server/server.py` (`FastMCP("shift-holiday-ops-mcp", stateless_http=True, json_response=True)`, path `/mcp`, port 8001, a `register_tools` function that the `public-holidays` tasks fill), `auth.py` (ASGI middleware around the whole app: SHA-256 digests compared with `hmac.compare_digest`, missing, empty or wrong token gives `401` with `WWW-Authenticate: Bearer` and the body of design 7.1 before FastMCP sees the request; refuses to start with an empty token), `db.py` (read-only engine with `default_transaction_read_only=on`), `__main__.py`, logging through `shiftflow.mcp_server`. Record the pinned SDK version and the checked server options in a short note in the pull request (design 12, R-03).
    - Design: 7.1, 7.3, 3.8, 12 (R-03).
    - Depends on: T-PLAT-11, T-PLAT-22, T-PLAT-28.
    - Done when: `test_nfr_sec_01_7_no_empty_or_wrong_token_gives_401_on_mcp_path_and_unknown_path`, `test_nfr_sec_01_7_rejected_request_runs_no_tool_and_opens_no_database_connection` (spy), `test_nfr_sec_01_7_server_refuses_to_start_with_empty_token`, `test_nfr_sec_01_8_mcp_engine_reports_default_transaction_read_only_on`, `test_nfr_priv_02_3_mcp_log_line_has_tool_and_status_only` and `test_nfr_sec_03_4_401_body_has_no_internal_detail` pass; `python -m app.mcp_server` starts in the `mcp` container.
    - _Requirements: NFR-SEC-01.7, NFR-SEC-01.8, NFR-PRIV-02.3, NFR-SEC-03.4_

  - [ ] 6.2 [T-PLAT-35] Backend MCP client and in-process MCP stub
    - Build: `backend/app/integrations/holiday_client.py` (`HolidayLookup` protocol with `fetch_year(year)`, `HolidayLookupResult`, `HolidayRetrievalFailed` with the reasons `CALL_TIMEOUT`, `UNREACHABLE`, `TOKEN_REJECTED`, `PROVIDER_ERROR`, `INVALID_DATA`, `McpHolidayClient`), `integrations/mcp_session.py` (one Streamable HTTP session per call, bearer token, `asyncio.run(asyncio.wait_for(call, 8))` in a worker thread, call of the tool `get_public_holidays` for 1 January to 31 December), `backend/app/schemas/holiday.py` (strict result model; `public-holidays` extends it), `backend/tests/support/mcp_stub.py` (in-process ASGI stub with a scriptable `get_public_holidays`). The limit is a constructor argument so tests run in milliseconds.
    - Design: 7.4, 2.2 (Integrations row), 13.3.
    - Depends on: T-PLAT-13, T-PLAT-22, T-PLAT-34.
    - Done when: `test_nfr_rel_01_1_client_returns_validated_holidays_from_stub`, `test_nfr_rel_01_1_each_failure_reason_raises_holiday_retrieval_failed` (five reasons), `test_nfr_rel_01_2_call_over_the_limit_ends_as_call_timeout`, `test_nfr_priv_03_4_request_to_stub_carries_only_date_range_and_token` (recorded request), `test_nfr_priv_03_1_failure_logs_the_reason_only` and the static check that `httpx` is imported only in `integrations/` and `mcp_server/` pass.
    - _Requirements: NFR-REL-01.1, NFR-REL-01.2, NFR-PRIV-03.4, NFR-PRIV-03.1_

- [ ] 7. Frontend shell

  - [ ] 7.1 [T-PLAT-36] Typed API client and query client
    - Build: `frontend/src/api/client.ts` (`apiRequest<T>(method, path, { query, body })`: base URL from `VITE_API_BASE_URL`, `credentials: 'include'`, `X-CSRF-Token` from the `shiftflow_csrf` cookie on `POST`, `PUT`, `PATCH`, `DELETE` except login, `ApiError` with `status`, `code`, `message`, `violations`, `fields` and the request ID from `X-Request-ID`, client-only code `NETWORK_ERROR`, `401` clears the cache and goes to `/login`, `403 CSRF_FAILED` refetches `/auth/me`), `frontend/src/types/` (`ApiError`, `Page`, `Violation`, `FieldError`), `frontend/src/lib/queryClient.ts` (`refetchOnWindowFocus: true`, `staleTime: 0`, one retry only for network errors and `5xx`) and a query-key factory pattern with `['auth', 'me']`.
    - Design: 8.3, 8.4, 3.6.
    - Depends on: T-PLAT-02.
    - Done when: `vitest` tests `NFR-SEC-01.3 client sends X-CSRF-Token on POST PUT PATCH DELETE and not on GET or login`, `NFR-SEC-03.3 client parses the error body into ApiError with violations and fields`, `NFR-SEC-01.1 a 401 clears the query cache and navigates to /login`, `NFR-SEC-01.3 CSRF_FAILED refetches /auth/me and goes to /login on 401`, `NFR-REL-03.4 query client has no polling interval and retries only network errors and 5xx` pass.
    - _Requirements: NFR-SEC-01.3, NFR-SEC-01.1, NFR-SEC-03.3, NFR-REL-03.4_

  - [ ] 7.2 [T-PLAT-37] Layout shell, `PrivacyLink` and accessibility base
    - Build: `frontend/src/components/PrivacyLink.tsx`, `frontend/src/components/Layout.tsx` (landmarks `header`, `nav`, `main`, `footer`, a skip-to-content link as the first focusable element, `PrivacyLink` in the header), `frontend/src/index.css` with the global `:focus-visible { outline: 3px solid #1F4E9D; outline-offset: 2px; }` and no `outline: none` without replacement, a static `/privacy` page component with placeholder text that `auth-and-roles` replaces, left-to-right English layout.
    - Design: 8.6, 8.7.
    - Depends on: T-PLAT-02.
    - Done when: `vitest` tests `NFR-PRIV-06.1 the Layout renders a Privacy link that leads to /privacy in one activation`, `NFR-ACC-01.1 the skip link is the first focusable element and moves focus to main`, `NFR-ACC-03.1 the stylesheet sets a focus outline of at least 2px and never outline none without a replacement` and `NFR-ACC-02.3 the document is English and left to right` pass.
    - _Requirements: NFR-PRIV-06.1, NFR-ACC-01.1, NFR-ACC-03.1, NFR-ACC-02.3_

  - [ ] 7.3 [T-PLAT-38] Routing per System Role
    - Build: `frontend/src/routes.tsx` (route configuration read by the router and by the Playwright walkers: public `/login`, `/privacy`, `*`, area `/employee/...`, area `/staff/...`, entries for every screen SCR-01 to SCR-28 of design 8.8 pointing to placeholder page components that the feature tasks replace), `RequireRole` (sends a user with another System Role to the home route of the own role), the `GET /auth/me` bootstrap through the query client, the not-found page with the Privacy link, the home routes (Employee `/employee/schedule`, Shift Manager `/staff/schedules`, HR Admin `/staff/policy`).
    - Design: 8.1, 8.2, 8.8.
    - Depends on: T-PLAT-36, T-PLAT-37.
    - Done when: `vitest` tests `NFR-PRIV-06.1 every route of routes.tsx renders the Privacy link`, `NFR-SEC-01.2 RequireRole redirects each System Role to its own home route`, `NFR-SEC-01.1 a 401 from /auth/me shows /login`, `NFR-PRIV-05.1 an Employee cannot open a /staff route in the UI` and a test that the route list contains every screen ID SCR-01 to SCR-28 pass.
    - _Requirements: NFR-PRIV-06.1, NFR-SEC-01.2, NFR-PRIV-05.1_

  - [ ] 7.4 [T-PLAT-39] `Field` and `ErrorSummary`
    - Build: `frontend/src/components/Field.tsx` (the only way to render `input`, `select` and `textarea`: visible `<label htmlFor>` with English text, error text linked with `aria-describedby`, no placeholder or `title` as the only label), `frontend/src/components/ErrorSummary.tsx` (`role="alert"`, receives focus after a failed submit, shows `message`, field messages and, for `500`, the request ID), an ESLint rule or test that bans raw `<input>`, `<select>` and `<textarea>` outside `Field`.
    - Design: 8.5, 8.6.
    - Depends on: T-PLAT-36.
    - Done when: `vitest` tests `NFR-ACC-02.1 Field renders a visible associated label with non-empty text`, `NFR-ACC-02.2 Field fails when no label text is given`, `NFR-ACC-01.4 ErrorSummary and Field give every control a non-empty accessible name`, `NFR-SEC-03.2 ErrorSummary for INTERNAL_ERROR shows the generic message and the request ID only`, `NFR-ACC-01.1 ErrorSummary takes focus after a failed submit and the first invalid field is focusable` and the lint test for raw inputs pass.
    - _Requirements: NFR-ACC-02.1, NFR-ACC-02.2, NFR-ACC-01.4, NFR-ACC-01.1, NFR-SEC-03.2_

- [ ] 8. Test infrastructure

  - [ ] 8.1 [T-PLAT-40] Fake clock, boundary helper and requirement-ID hook
    - Build: `backend/tests/support/clock.py` (`FakeClock` with `set` and `advance`, `get_clock` dependency override, helper `instants_around(boundary)` returning the instants 1 second before, at and 1 second after), `backend/tests/conftest.py` (collection hook that fails a test in `unit/` or `integration/` with no `REQ-` or `NFR-` ID in its name or docstring, helper tests named `test_support_*` excepted); switch the tests of T-PLAT-17 to the shared `FakeClock`.
    - Design: 13.3, 13.5, 4.4.
    - Depends on: T-PLAT-01, T-PLAT-10.
    - Done when: `test_nfr_rel_03_3_fake_clock_set_and_advance_drive_the_injected_clock`, `test_nfr_rel_03_3_instants_around_returns_minus_one_zero_plus_one_second`, `test_support_collection_hook_rejects_test_without_requirement_id` (run through `pytester`) and the updated session-expiry test pass.
    - _Requirements: NFR-REL-03.3_

  - [ ] 8.2 [T-PLAT-41] Offline guard, log capture and outbound request recorder
    - Build: in `backend/tests/conftest.py` a patch of `socket.socket.connect` that raises for every host except loopback and the test database host; a fixture that attaches a handler to the `shiftflow` loggers and the MCP logger and collects records; a recording `httpx` transport that lists every outbound request.
    - Design: 13.3, 3.8.
    - Depends on: T-PLAT-01, T-PLAT-22.
    - Done when: `test_nfr_rel_02_2_connection_to_a_non_local_host_makes_the_test_fail`, `test_nfr_rel_02_1_loopback_and_test_database_connections_are_allowed`, `test_nfr_priv_02_2_capture_fixture_collects_records_from_all_five_loggers` and `test_nfr_priv_03_4_recorder_lists_every_outbound_request` pass; the full unit suite runs green with the network cable removed (recorded in the pull request).
    - _Requirements: NFR-REL-02.1, NFR-REL-02.2, NFR-PRIV-02.2, NFR-PRIV-03.4_

  - [ ] 8.3 [T-PLAT-42] Integration database fixture and test factories
    - Build: `backend/tests/integration/conftest.py` (session fixture: `alembic upgrade head` on `shiftflow_test` with the owner role; per-test `TRUNCATE ... CASCADE` through the owner connection, then the minimal seed; application under test connects as the application role; test values for the MCP token and keys are generated per run), `backend/tests/factories.py` (users, Job Roles, schedules, slots, offers; every email `@example.com`); the shared fixture `client_as(user)` that returns a test client with a valid session cookie and the matching `X-CSRF-Token` header built with `core/security.py`, and registers the test actor loader of T-PLAT-18 (used by every feature's route tests; the end-to-end journeys use the real login); move the tests of T-PLAT-14 and T-PLAT-15 onto the shared fixture.
    - Design: 13.2, 13.3, 12 (R-12).
    - Depends on: T-PLAT-06, T-PLAT-17, T-PLAT-18, T-PLAT-28, T-PLAT-31, T-PLAT-40.
    - Done when: a test that `client_as` sends an authenticated, CSRF-valid request and a request without it gets `401`; `test_nfr_priv_04_1_factories_produce_only_example_com_emails`, `test_nfr_priv_04_2_integration_data_comes_only_from_seeds_and_factories`, `test_nfr_sec_02_3_test_database_and_mcp_token_are_generated_not_placeholders`, `test_nfr_aud_03_4_integration_tests_connect_as_the_application_role`, and a test that two tests in any order see a clean database pass.
    - _Requirements: NFR-PRIV-04.1, NFR-PRIV-04.2, NFR-SEC-02.3, NFR-AUD-03.4_

  - [ ] 8.4 [T-PLAT-43] Static architecture tests
    - Build: `backend/tests/unit/static/` using the standard `ast` module: import boundaries of design 2.2 (table of allowed imports, including the `domain/` exceptions marked with an asterisk), no system clock call outside `core/clock.py` (`datetime.now`, `datetime.utcnow`, `time.time`, `date.today`), no `core/` import in `domain/`, no standard-library lock objects (`threading`, `multiprocessing`, `asyncio` locks) in `api/`, `services/`, `repositories/`, `httpx` imported only in `integrations/` and `mcp_server/`, no `UPDATE` or `DELETE` on the audit table in `api/`, `services/`, `repositories/`, every `route_class` is `ShiftFlowRoute` and no endpoint declares a Pydantic body or query parameter, no timer or scheduler import (`threading.Timer`, `sched`, `APScheduler`).
    - Design: 2.2, 3.2, 13.1 (Static).
    - Depends on: T-PLAT-23.
    - Done when: each test passes on the current code and fails on a deliberately wrong sample file kept under `backend/tests/unit/static/samples/`: `test_nfr_rel_03_1_no_system_clock_call_outside_core_clock`, `test_nfr_rel_03_2_domain_imports_no_core_module`, `test_nfr_conc_02_3_no_lock_objects_in_api_services_repositories`, `test_nfr_aud_03_3_no_update_or_delete_on_audit_table_in_application_layers`, `test_nfr_sec_01_2_every_route_class_is_shiftflowroute_and_no_fastapi_validated_params`, `test_nfr_rel_03_4_no_timer_or_scheduler_is_used`, `test_nfr_sec_03_2_import_boundaries_match_layer_table`.
    - _Requirements: NFR-REL-03.1, NFR-REL-03.2, NFR-REL-03.4, NFR-CONC-02.3, NFR-AUD-03.3, NFR-SEC-01.2_

  - [ ] 8.5 [T-PLAT-44] Route Inventory harness
    - Build: `backend/tests/support/route_inventory.py` (reads the JSON block `route_table` from design 6.5, reads the Route Inventory from the OpenAPI document of the running application, classifies each route), `backend/tests/integration/test_route_inventory.py` (for every route: `401 UNAUTHENTICATED` without a session, `403 CSRF_FAILED` without CSRF on state-changing methods, `403 FORBIDDEN` for each System Role outside the set, malformed body from a wrong role gives `403` and from no session `401`, cross-origin request gets no allow-origin header), probe routes under `backend/tests/support/probe_app.py`, a feature-registration hook that adds a feature's request samples.
    - Design: 3.2, 6.4, 6.5, 10.1 (NFR-SEC-01, NFR-AUD-01.3).
    - Depends on: T-PLAT-19, T-PLAT-23, T-PLAT-42.
    - Done when: on the probe application `test_nfr_sec_01_1_every_protected_route_gives_401_without_session`, `test_nfr_sec_01_2_every_route_gives_403_for_each_forbidden_role`, `test_nfr_sec_01_3_every_state_changing_route_gives_403_csrf_failed_without_token`, `test_nfr_sec_01_4_every_route_omits_allow_origin_for_other_origin`, `test_nfr_sec_01_5_check_order_holds_on_every_route`, `test_nfr_aud_01_3_unclassified_route_fails_the_test` and `test_nfr_sec_01_1_route_table_and_openapi_are_compared_in_both_directions` pass; the comparison against the real table is enabled when the first feature router is registered.
    - _Requirements: NFR-SEC-01.1, NFR-SEC-01.2, NFR-SEC-01.3, NFR-SEC-01.4, NFR-SEC-01.5, NFR-AUD-01.3_

  - [ ] 8.6 [T-PLAT-45] Error-leak harness
    - Build: `backend/tests/integration/test_error_leaks.py` over the Route Inventory: for every route a test makes the service layer raise an unexpected exception, a second test makes the database call fail, then searches body, headers and status text for `Traceback`, `sqlalchemy`, `psycopg`, `File "`, the working directory and the failing SQL text; the same for every status code from `400` to `599` that the probe application can produce; a check of the MCP error results for the three codes.
    - Design: 3.6, 10.1 (NFR-SEC-03).
    - Depends on: T-PLAT-20, T-PLAT-22, T-PLAT-44.
    - Done when: `test_nfr_sec_03_1_service_exception_gives_fixed_500_on_every_route`, `test_nfr_sec_03_1_database_failure_gives_fixed_500_on_every_route`, `test_nfr_sec_03_2_no_internal_detail_in_any_4xx_or_5xx_response`, `test_nfr_sec_03_3_all_errors_use_detail_code_message_format` and `test_nfr_sec_03_4_mcp_error_result_has_one_of_three_codes_and_no_detail` pass on the probe application.
    - _Requirements: NFR-SEC-03.1, NFR-SEC-03.2, NFR-SEC-03.3, NFR-SEC-03.4_

  - [ ] 8.7 [T-PLAT-46] Privacy marker harness
    - Build: `backend/tests/support/markers.py` (Users with unique marker names, emails and a marker password; a scanner that searches all audit rows, all captured log records, all MCP results and all error responses for the markers, the password hash, the session token, the CSRF token and the MCP token), `backend/tests/integration/test_privacy_markers.py`, a two-Employee fixture (different Job Roles, shifts, offers) and a scanner for Employee responses over the Route Inventory, a flow registry that each feature extends.
    - Design: 3.7, 3.8, 10.1 (NFR-PRIV-02, NFR-PRIV-03, NFR-PRIV-05).
    - Depends on: T-PLAT-22, T-PLAT-41, T-PLAT-42, T-PLAT-44.
    - Done when: on probe flows `test_nfr_priv_02_1_audit_rows_hold_user_ids_only`, `test_nfr_priv_02_2_log_output_holds_no_name_or_email`, `test_nfr_priv_03_1_no_secret_in_log_output_including_debug`, `test_nfr_priv_03_3_no_secret_or_contact_detail_in_error_responses`, `test_nfr_priv_05_1_employee_response_holds_nothing_of_the_other_employee`, `test_nfr_priv_05_2_no_personal_contact_detail_in_employee_responses` and `test_nfr_priv_05_5_no_password_hash_in_any_response` pass, and each scanner fails when a marker is planted in a probe response.
    - _Requirements: NFR-PRIV-02.1, NFR-PRIV-02.2, NFR-PRIV-03.1, NFR-PRIV-03.2, NFR-PRIV-03.3, NFR-PRIV-05.1, NFR-PRIV-05.2, NFR-PRIV-05.5_

  - [ ] 8.8 [T-PLAT-47] Concurrency harness and 4-worker fixture
    - Build: `backend/tests/support/concurrency.py` (10 requests from a `threading.Barrier` in the test, 20 repetitions, `after_lock` replacement that makes the transaction holding the first contested lock wait until the other requests have answered, result collector with winners, losers, status codes, final state and audit row count), a fixture that starts the backend with `WORKER_PROCESSES=4` set explicitly (uvicorn subprocess against the test database), a scenario registry for the five scenarios of NFR-CONC-01.2 that the feature tasks fill.
    - Design: 4.2, 13.4, 12 (R-11).
    - Depends on: T-PLAT-15, T-PLAT-23, T-PLAT-42.
    - Done when: on a probe operation that uses `lock_contested`: `test_nfr_conc_01_1_exactly_one_2xx_and_all_others_409_conflict`, `test_nfr_conc_01_3_final_state_equals_winner_alone`, `test_nfr_conc_01_4_losers_write_nothing`, `test_nfr_conc_01_5_no_5xx_in_20_repetitions`, `test_nfr_conc_02_1_same_result_with_four_worker_processes`; a deliberately unlocked probe operation makes the harness report two winners (the harness detects missing overlap).
    - _Requirements: NFR-CONC-01.1, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5, NFR-CONC-02.1, NFR-CONC-02.4_

  - [ ] 8.9 [T-PLAT-48] Audit atomicity and immutability harness
    - Build: `backend/tests/support/audit_faults.py` (fault injection: a failing insert into `audit_log_entries`, a failing change after the entry was added, through a SQLAlchemy event hook), an action registry listing the nine Action Names with their `SYSTEM` cases that features fill, a snapshot helper of all audit entries, `backend/tests/integration/test_audit_harness.py` using a probe service built on `UnitOfWork`, a method-matrix helper for the audit paths U2 to U5.
    - Design: 4.1, 10.1 (NFR-AUD-01 to NFR-AUD-03), 13.1.
    - Depends on: T-PLAT-14, T-PLAT-30, T-PLAT-42, T-PLAT-44.
    - Done when: on the probe service `test_nfr_aud_02_1_failing_audit_insert_leaves_change_unsaved_and_returns_500_internal_error`, `test_nfr_aud_02_2_failing_change_leaves_no_audit_entry`, `test_nfr_aud_01_4_non_2xx_leaves_entry_count_unchanged`, `test_nfr_aud_03_2_snapshot_of_entries_equal_before_and_after_a_run`, `test_nfr_aud_03_1_put_patch_delete_on_audit_path_give_405_for_every_role` and `test_nfr_aud_01_2_registry_fails_when_an_action_name_has_no_case` pass.
    - _Requirements: NFR-AUD-01.1, NFR-AUD-01.2, NFR-AUD-01.4, NFR-AUD-02.1, NFR-AUD-02.2, NFR-AUD-02.3, NFR-AUD-03.1, NFR-AUD-03.2_

  - [ ] 8.10 [T-PLAT-49] Holiday Failure Mode harness
    - Build: `backend/tests/support/holiday_stub.py`: `StubHolidayLookup` that scripts the six Failure Modes (provider timeout, provider error, invalid data, MCP unreachable, token rejected, call longer than the limit) with limits as constructor arguments, an `httpx.MockTransport` for the provider call, a flow registry of Scheduling Flows that features fill, `backend/tests/integration/test_failure_modes.py` (status equals the success status, no `5xx`, response in 9 seconds or less, stored dates unchanged, run once with the MCP server stopped).
    - Design: 7.4, 7.5, 13.3, 10.1 (NFR-REL-01).
    - Depends on: T-PLAT-23, T-PLAT-35, T-PLAT-42.
    - Done when: on probe flows `test_nfr_rel_01_1_every_failure_mode_gives_the_success_status`, `test_nfr_rel_01_2_response_within_9_seconds_for_every_failure_mode`, `test_nfr_rel_01_3_stored_holiday_dates_are_unchanged_after_a_failure`, `test_nfr_rel_01_4_no_5xx_and_state_transition_independent_of_holiday_data`, `test_nfr_rel_01_5_application_starts_and_runs_with_mcp_stopped` pass.
    - _Requirements: NFR-REL-01.1, NFR-REL-01.2, NFR-REL-01.3, NFR-REL-01.4, NFR-REL-01.5_

  - [ ] 8.11 [T-PLAT-50] End-to-end Compose override and Playwright configuration
    - Build: `frontend/e2e/docker-compose.e2e.yml` (service `hebcal-stub`: the `backend` image running `python -m http.server 8080 --directory /fixtures`, fixtures mounted read-only from `frontend/e2e/hebcal-fixtures/`, no published port; sets `HEBCAL_API_BASE_URL=http://hebcal-stub:8080/hebcal` for `mcp`), a recorded Hebcal fixture for one calendar year, `frontend/playwright.config.ts` (Chromium only, base URL `http://localhost:5173`), a login helper for seeded accounts, a smoke journey.
    - Design: 9.1, 9.5, 13.1.
    - Depends on: T-PLAT-02, T-PLAT-09, T-PLAT-32.
    - Done when: `docker compose -f docker-compose.yml -f frontend/e2e/docker-compose.e2e.yml up` starts five services; Playwright test `NFR-REL-04.3 a seeded Employee, Shift Manager and HR Admin log in and see the page of their role` passes (placeholder pages are accepted); the plain `docker compose up` does not start `hebcal-stub`.
    - _Requirements: NFR-REL-04.3_

  - [ ] 8.12 [T-PLAT-51] Playwright accessibility and privacy walkers
    - Build: `frontend/e2e/walkers/` reading `src/routes.tsx`: label walker (every `input`, `select`, `textarea` of every route and dialog has an associated visible label with text and no placeholder-only label), focus walker (every focusable element shows an outline style other than `none` and width of at least 2 px), privacy walker (Privacy Notice reachable with at most one activation from every route for each System Role), keyboard-only helper (Tab, Shift+Tab, Enter, Space, arrows, Escape) and a no-focus-trap check for dialogs.
    - Design: 8.6, 8.7, 13.1.
    - Depends on: T-PLAT-37, T-PLAT-38, T-PLAT-39, T-PLAT-50.
    - Done when: Playwright tests `NFR-ACC-02.1 every input of every route has a visible associated label`, `NFR-ACC-02.2 no input relies on placeholder or title alone`, `NFR-ACC-03.1 every focusable element shows an outline of at least 2px`, `NFR-PRIV-06.1 the Privacy Notice is reachable from every route as each System Role`, `NFR-ACC-01.1 every control of every route is reachable with the keyboard only` and `NFR-ACC-01.3 focus is never trapped` pass on the placeholder pages and fail on a deliberately wrong sample page.
    - _Requirements: NFR-ACC-02.1, NFR-ACC-02.2, NFR-ACC-03.1, NFR-PRIV-06.1, NFR-ACC-01.1, NFR-ACC-01.3_

  - [x] 8.13 [T-PLAT-52] Performance harness
    - Build: `backend/tests/perf/` (marker `perf`, not in the default run): loads the Reference Dataset through T-PLAT-33 into the Compose database, logs in, sends the request 30 times one after another, discards the first 5, compares the remaining 25 measurements with 2.0 seconds, for both dataset variants; prints the measurements and the machine configuration fields for the Verification Record. The validation and publication routes are registered by the feature tasks, so the request path is a parameter of the harness.
    - Design: 10.2, 13.1 (Performance), NFR-PERF-01 measurement method.
    - Depends on: T-PLAT-09, T-PLAT-33, T-PLAT-42.
    - Done when: `test_support_perf_harness_discards_five_and_checks_twenty_five_measurements` (against a stub endpoint with a controlled delay), `test_nfr_perf_01_1_harness_fails_when_one_measurement_exceeds_two_seconds` and `test_nfr_perf_01_3_harness_fails_when_the_result_has_fewer_violations_than_the_dataset_holds` pass; the harness is registered under the marker and is skipped by `pytest` without `-m perf`.
    - _Requirements: NFR-PERF-01.1, NFR-PERF-01.2, NFR-PERF-01.3_

  - [ ] 8.14 [T-PLAT-53] CI integration and end-to-end jobs
    - Build: extend `.github/workflows/ci.yml` with a job `integration` (PostgreSQL 16 service, owner, application and MCP roles created by the init script, `alembic upgrade head`, `pytest backend/tests/integration` with the 4-worker test included) and a job `e2e` (Compose with the override of T-PLAT-50, Playwright in Chromium, report as artifact); the `perf` marker is not run in CI.
    - Design: 13.1, 13.2.
    - Depends on: T-PLAT-05, T-PLAT-42, T-PLAT-50.
    - Done when: the three new jobs are green on a pull request; a pull request that adds a column outside the allowlist turns `integration` red through `test_nfr_priv_01_3_unlisted_column_fails_the_schema_test`; the offline guard is active in all jobs.
    - _Requirements: NFR-PRIV-01.3, NFR-REL-02.1, NFR-CONC-02.1_

- [ ] 9. Verification Record template

  - [ ] 9.1 [T-PLAT-54] Verification Record template and milestone checklist
    - Build: `docs/verification/_template.md` with the header fields (Milestone Tag, date, Git commit hash, person, command or steps, outcome pass or fail with evidence) and one section for each check that the platform requirements assign to a Verification Record: gitleaks result (NFR-SEC-02.4), `pip-audit` and `npm audit` output and verdict with Unresolved Findings and ADR references (NFR-SEC-04.1 to 04.4), clean-clone start with the README command and the 300-second health check and login (NFR-REL-04.1 to 04.3), synthetic data review (NFR-PRIV-04.3, `m-beta` and `m-final`), keyboard check and accessible names on every route (NFR-ACC-01.3, 01.4), focus colour contrast with the browser developer tools (NFR-ACC-03.2), the performance result and laptop configuration (NFR-PERF-01, `m-beta` and `m-final`), the full-suite run against the real Route Inventory, concurrency and privacy tests (gate of the plan note 1).
    - Design: 10.1, 13.1 (Manual), Glossary (Verification Record in requirements).
    - Depends on: T-PLAT-04.
    - Done when: a dry run of the template on the current commit is stored as `docs/verification/dry-run.md` and reviewed by a second team member (the file is then deleted before the first Milestone Tag); every row of the "Verification" entries of NFR-SEC-02, NFR-SEC-04, NFR-REL-04, NFR-PRIV-04, NFR-PERF-01, NFR-ACC-01 and NFR-ACC-03 that names a Verification Record has a section in the template.
    - _Requirements: NFR-SEC-02.4, NFR-SEC-04.1, NFR-SEC-04.2, NFR-SEC-04.3, NFR-SEC-04.4, NFR-REL-04.1, NFR-REL-04.2, NFR-REL-04.3, NFR-PRIV-04.3, NFR-PERF-01.1, NFR-ACC-01.3, NFR-ACC-01.4, NFR-ACC-03.2_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1", "1.2"] },
  { "id": 1, "tasks": ["1.3", "1.4", "2.1", "2.2", "2.3", "3.1", "3.3", "3.4", "7.1", "7.2"] },
  { "id": 2, "tasks": ["1.5", "2.4", "3.2", "3.7", "3.11", "7.3", "7.4", "8.1", "9.1"] },
  { "id": 3, "tasks": ["3.5", "3.8", "3.12", "3.13", "4.1"] },
  { "id": 4, "tasks": ["3.6", "3.9", "4.2", "8.2"] },
  { "id": 5, "tasks": ["3.10", "4.3", "5.1"] },
  { "id": 6, "tasks": ["3.14", "4.4", "5.3"] },
  { "id": 7, "tasks": ["4.5", "8.4"] },
  { "id": 8, "tasks": ["4.6", "4.7", "5.2", "6.1", "8.3"] },
  { "id": 9, "tasks": ["6.2", "8.5", "8.8", "8.11", "8.13"] },
  { "id": 10, "tasks": ["8.6", "8.7", "8.9", "8.10", "8.12", "8.14"] }
]
}
```

## Requirements Coverage

Each NFR of `requirements.md` v1.1 maps to the platform tasks that carry it. The last column names what completes the NFR outside this plan: feature `tasks.md` entries that add rows to a registry, and the Verification Record at a Milestone Tag.

| NFR | Platform task IDs | Completed outside this plan by |
| --- | --- | --- |
| NFR-SEC-01 | T-PLAT-06, T-PLAT-16, T-PLAT-17, T-PLAT-18, T-PLAT-19, T-PLAT-21, T-PLAT-30, T-PLAT-34, T-PLAT-36, T-PLAT-38, T-PLAT-43, T-PLAT-44 | `auth-and-roles` (login lockout, cookie attributes, actor loader), feature routes in the route table; full Route Inventory run at `m-beta` |
| NFR-SEC-02 | T-PLAT-03, T-PLAT-04, T-PLAT-05, T-PLAT-11, T-PLAT-31, T-PLAT-42, T-PLAT-54 | gitleaks result in each Verification Record |
| NFR-SEC-03 | T-PLAT-12, T-PLAT-13, T-PLAT-16, T-PLAT-20, T-PLAT-21, T-PLAT-23, T-PLAT-34, T-PLAT-39, T-PLAT-45 | feature routes in the error-leak harness |
| NFR-SEC-04 | T-PLAT-04, T-PLAT-54 | `pip-audit` and `npm audit` output in each Verification Record |
| NFR-PRIV-01 | T-PLAT-25, T-PLAT-26, T-PLAT-27, T-PLAT-28, T-PLAT-29, T-PLAT-53 | none |
| NFR-PRIV-02 | T-PLAT-22, T-PLAT-34, T-PLAT-41, T-PLAT-46 | feature flows in the marker flow registry |
| NFR-PRIV-03 | T-PLAT-14, T-PLAT-17, T-PLAT-22, T-PLAT-35, T-PLAT-41, T-PLAT-46 | feature flows in the marker flow registry |
| NFR-PRIV-04 | T-PLAT-29, T-PLAT-31, T-PLAT-33, T-PLAT-42, T-PLAT-54 | manual seed review at `m-beta` and `m-final` |
| NFR-PRIV-05 | T-PLAT-21, T-PLAT-38, T-PLAT-46 | audience DTOs of each feature, two-Employee fixture entries |
| NFR-PRIV-06 | T-PLAT-37, T-PLAT-38, T-PLAT-51 | wording of the notice (`auth-and-roles`) |
| NFR-CONC-01 | T-PLAT-12, T-PLAT-15, T-PLAT-26, T-PLAT-27, T-PLAT-47 | the five scenarios of NFR-CONC-01.2 in the scenario registry (`weekly-schedule`, `shift-handoffs`, `emergency-override`) |
| NFR-CONC-02 | T-PLAT-07, T-PLAT-15, T-PLAT-43, T-PLAT-47, T-PLAT-53 | feature scenarios run with 4 workers |
| NFR-REL-01 | T-PLAT-09, T-PLAT-35, T-PLAT-49 | `public-holidays` client use, flows in the flow registry |
| NFR-REL-02 | T-PLAT-41, T-PLAT-53 | none |
| NFR-REL-03 | T-PLAT-10, T-PLAT-17, T-PLAT-23, T-PLAT-36, T-PLAT-40, T-PLAT-43 | boundary tests for `COMPLETED`, handoff expiry, lockout and holiday staleness in the feature tasks |
| NFR-REL-04 | T-PLAT-07, T-PLAT-08, T-PLAT-09, T-PLAT-11, T-PLAT-24, T-PLAT-32, T-PLAT-50, T-PLAT-54 | clean-clone manual check in each Verification Record |
| NFR-AUD-01 | T-PLAT-28, T-PLAT-44, T-PLAT-48 | `audit-log` and the writing features fill the action registry |
| NFR-AUD-02 | T-PLAT-14, T-PLAT-48 | action registry cases per feature |
| NFR-AUD-03 | T-PLAT-06, T-PLAT-24, T-PLAT-28, T-PLAT-30, T-PLAT-43, T-PLAT-48 | audit routes U2 to U5 (`audit-log`) |
| NFR-PERF-01 | T-PLAT-33, T-PLAT-52, T-PLAT-54 | validation and publish routes (`rule-engine`, `weekly-schedule`); measurement at `m-beta` and `m-final` |
| NFR-ACC-01 | T-PLAT-37, T-PLAT-39, T-PLAT-51, T-PLAT-54 | keyboard-only journeys of NFR-ACC-01.2 in the feature screens |
| NFR-ACC-02 | T-PLAT-37, T-PLAT-39, T-PLAT-51 | feature screens built with `Field` |
| NFR-ACC-03 | T-PLAT-37, T-PLAT-51, T-PLAT-54 | contrast check at `m-beta` and `m-final` |
