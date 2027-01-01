Version: 1.13

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-17 | Update the Skill reference and Q-11. | At that revision, IDE verification was still pending. |
| 2026-12-17 | §10.2 covers all R2 pairs and bounds the result size. | The Beta regression for a long shift overlapping two shorter shifts follows REQ-RULE-02.1 and rule-engine §3.3. Review pending. |
| 2026-12-13 | New 9.7: continuous integration with GitHub Actions. | Team decision on platform tasks (T-PLAT-05, T-PLAT-53); `structure.md` lists `.github/workflows/`. |
| 2026-12-13 | 3.2: T1 to T3 also parse their query before the settle step (as U1). | hours-summary design review: the same reason as audit-log D4, a `422` must never follow a committed settle. |
| 2026-12-13 | 9.1: test-only Compose override `frontend/e2e/docker-compose.e2e.yml` with a Hebcal stub for the end-to-end journeys. 14.2: Q-05 closed by public-holidays design 4.1 and 4.2. | public-holidays design review (its open question 2): the `mcp` container must reach a Hebcal stub on Linux and in CI, where `host.docker.internal` does not exist. |
| 2026-12-13 | 3.2: U1 parses its query before the settle step; the test assertion of `CheckPipeline` allows a later stage, as 3.1 v1.6 already says. 4.5: U1 settles all due schedules and all due offers first. | audit-log design review (its open questions 1 and 2); team decision on shift-handoffs open question 4. |
| 2026-12-13 | 3.1: after the set comparison, the override step may raise `422 VALIDATION_ERROR` for Confirmation and Justification; `CheckPipeline` allows a step to raise an error of a later stage. 6.2: `overridden_rule_codes` next to `override_applied` in the results of S7, S9 and H8. | emergency-override design review (its open questions 4 and 6). |
| 2026-12-13 | 2.2 Services row: another feature's data is changed only through its service; a feature's own repository may read and lock another feature's rows in the lock order of 4.2. | shift-handoffs design review (H1 locks the slot of weekly-schedule while creating an offer); makes the rule applied in rule-engine design v1.2 and weekly-schedule design v1.2 explicit. |
| 2026-12-13 | 4.2: L06 also takes the `scheduling_policy` row `GUARD_SHARE` (last), so the cap that validation reads and the cap stored as `weekly_hour_cap_at_publish` are the same; `GUARD_SHARE` now covers `scheduling_policy`. 14.2: Q-04 closed by weekly-schedule design 3.3, Q-07 closed by auth-and-roles design 7.2. | weekly-schedule design review: a policy update between validation and the snapshot could store a cap that validation did not use. |
| 2026-12-12 | 2.2: `core/routing.py` and `core/security.py` may import `domain/enums.py`. 3.5: `X-Request-ID` is an exposed header. 3.6: a lock timeout on the login route gives the generic `401`, not `409`. | auth-and-roles design review (its open questions 1 to 3). |
| 2026-12-12 | 2.4: the MCP tool `check_rule_violations` reads with the same repository methods and calls the same domain function as `validation_service`. 6.1: `ViolationRead` is the one DTO that omits fields (hours for R1 and R2, as `structure.md` requires). 8.8: SCR-10 shows the Employee's own Job Roles (R9, REQ-RULE-12.9). | rule-engine design review (rule-engine design open questions 1 and 2). |
| 2026-12-12 | Team decisions on open questions Q-01, Q-02, Q-03, Q-06, Q-08 and Q-09 recorded in 14.2; ADR-009 (`tzdata`) added to section 11; 5.4 and 9.2 updated because `domain-class.puml`, `.env.example` and `.kiro/settings/mcp.json.example` now carry the additions. | Team review of design v1.0. |
| 2026-12-12 | Initial system-level design: architecture, request pipeline, transactions and time, data model, API conventions, MCP integration, frontend architecture, deployment, NFR design, ADR-001 to ADR-008, risks, testing strategy. | Design milestone for the `platform` specification (requirements v1.1). |

# Design Document: Platform (System Architecture Baseline)

## Overview

### 1.1 Purpose

This document is the architecture baseline of ShiftFlow. It owns every cross-cutting design decision: the layer and module structure, the request pipeline and the order of failing checks, error handling, transactions and concurrency, the injectable clock and time-based transitions, the data model with database users and grants, API conventions with an index of all endpoints, the MCP integration, the frontend architecture with the screen map, the Docker Compose deployment, and the way each non-functional requirement is satisfied and verified.

It implements `.kiro/specs/platform/requirements.md` v1.1 (`NFR-SEC-01` to `NFR-ACC-03`) and gives the eight feature designs (`auth-and-roles`, `weekly-schedule`, `rule-engine`, `shift-handoffs`, `emergency-override`, `public-holidays`, `hours-summary`, `audit-log`) one place to refer to. It does not change steering or any requirement.

### 1.2 How feature designs use this document

1. A feature `design.md` refers to this document by section number (for example "per platform design 3.1") and does not repeat or redefine what is stated here.
2. A feature design adds only its own components (modules named in section 2.4), endpoint details (request and response schemas for the routes in section 6.4), flows (sequence diagrams) and tables or columns already assigned to it in section 5.
3. A feature design states, for each operation that changes a contested row, which locks it takes in the order of section 4.2, and which settle step (section 4.5) runs first.
4. A feature design that needs a new table, column, route, role, environment variable, dependency or error code changes this document first (new version, new change log line). A feature design must not add one silently.
5. Every element of a feature design names the `REQ-*` and `NFR-*` IDs it implements, as `spec-conventions.md` requires.

### 1.3 Notation

- "Implements:" lines and "Implements" columns list the requirement IDs a design element satisfies. A bare parent ID (for example `REQ-AUTH-05`) stands for all its acceptance criteria.
- Diagram sources: PlantUML files in `docs/diagrams/` and Mermaid blocks in this file (ADR-007). The system component diagram is `docs/diagrams/component.puml`. Together with `deployment.puml`, `use-case.puml` and `domain-class.puml` it forms the diagram set of the project.
- Section numbers in cross references (for example "section 4.2") are the numbers of the third-level headings. The numbers of the main sections are: 1 Overview, 2 Architecture, 3 Request Pipeline, 4 Transactions, Concurrency and Time, 5 Data Models, 6 API Conventions, 7 MCP Integration, 8 Frontend Architecture, 9 Deployment and Configuration, 10 Non-Functional Design, 11 Design Decisions and Alternatives, 12 Risks, 13 Testing Strategy, 14 Open Questions. The sections "Components and Interfaces", "Error Handling" and "Correctness Properties" are short indexes without a number.
- "Application user" is the PostgreSQL role the backend uses at runtime. "MCP user" is the read-only role of `shift-holiday-ops-mcp`. "Owner role" is the role that owns the tables and runs migrations (section 5.6).

## Architecture

### 2.1 Component view

The system component diagram is [`docs/diagrams/component.puml`](../../../docs/diagrams/component.puml) (same style as `deployment.puml`; the PNG export is produced with the other diagrams, ADR-007). It shows five runtime parts:

| Part | Runs as | Responsibility |
| --- | --- | --- |
| ShiftFlow SPA | Static bundle served by the `frontend` container, executed in the browser | Rendering and UI state only. All authentication, authorization, rule enforcement, locking and audit logging stay in the backend (`structure.md`, "Thin Frontend Client"). |
| Backend API | `backend` container: Uvicorn with FastAPI, synchronous endpoints, synchronous SQLAlchemy | The only writer of application data. Contains the layers of section 2.2 and the runtime MCP client. |
| MCP server | `mcp` container: the same backend image started with another command (`python -m app.mcp_server`) | Read-only holiday lookup and two diagnostic tools (section 7). Separate process, separate database user. |
| PostgreSQL 16 | `db` container | Data, constraints, locks, audit immutability by privileges (section 5.6). Holds `shiftflow_db` and the separate `shiftflow_test` database. |
| External holiday provider | Hebcal REST API (`i=on`) | Reached only from the MCP server over HTTPS. |

Implements: NFR-REL-04.1, NFR-CONC-02.1 (stateless backend processes), NFR-SEC-01.8 (the MCP process cannot write), REQ-HOL-01.7.

### 2.2 Layer rules

The import direction of `structure.md` is the rule. This design adds edges that `structure.md` does not list because it does not mention `schemas/`, `models/` and `core/` as importers: `schemas/` and `models/` may import enum and value-type modules of `domain/`, and `core/routing.py` and `core/security.py` may import `domain/enums.py` only, because the System Role guard needs `SystemRole` (never the other way). They are marked with an asterisk.

| Layer | Folder | May import | Does | Must not |
| --- | --- | --- | --- | --- |
| API | `api/` | `services/`, `schemas/`, `core/` | Declares routes with `ShiftFlowRouter` (roles required), collects raw input, calls one service method, maps the result to a response. | Contain rules or SQL, call another router, return an ORM object. |
| Services | `services/` | `domain/`, `repositories/`, `integrations/`, `models/`, `schemas/`, `core/` | One class per use-case group. Opens transactions, takes locks in the order of section 4.2, runs settle steps, calls `domain/`, writes audit entries, calls other features only through their services. Another feature's data is changed only through that feature's service; a feature's own repository may read and lock another feature's rows (joins, `FOR SHARE`, `FOR UPDATE`) in the lock order of 4.2. | Contain scheduling rule logic. |
| Domain | `domain/` | `domain/` and the standard library | Pure rules, state logic and arithmetic on frozen dataclasses. Receives `now`, the time zone, the policy and the data as arguments. | Do I/O, import `core/`, read the clock, import SQLAlchemy or Pydantic. |
| Repositories | `repositories/` | `models/`, `core/` | Queries, row-lock statements, bulk reads. No commit. | Make business decisions. |
| Models | `models/` | SQLAlchemy, `domain/`* | ORM tables, constraint names. | Contain logic. |
| Schemas | `schemas/` | Pydantic, standard library, `domain/`* | Request and response DTOs, MCP result models, audit `details` models. One DTO class per audience where visibility differs (section 3.7). | Wrap ORM objects. |
| Integrations | `integrations/` | `schemas/`, `core/` | Thin client of the MCP server; returns validated Pydantic objects. | Return raw MCP objects. |
| MCP server | `mcp_server/` | `domain/`, `repositories/` (read methods), `schemas/`, `core/` | FastMCP tools and token middleware. | Write to the database, duplicate a rule. |
| Core | `core/` | Standard library, third-party libraries, `domain/enums.py`* (only `core/routing.py` and `core/security.py`) | Settings, clock, database engine and unit of work, security helpers, error classes, check pipeline, logging. | Import `api/`, `services/`, any other `domain/` module, or any feature module. |

Enforcement is by static tests that parse the imports of `backend/app/` with the standard `ast` module: import boundaries (the table above), no system clock outside `core/clock.py` (`datetime.now`, `datetime.utcnow`, `time.time`, `date.today`), no import of `core/` in `domain/`, no standard-library lock objects in `api/`, `services/`, `repositories/`, `httpx` imported only in `integrations/` and `mcp_server/`, and no `UPDATE` or `DELETE` statement on the audit table in `api/`, `services/` and `repositories/`.

Implements: ADR-001, NFR-REL-03.1, NFR-REL-03.2, NFR-CONC-02.3, NFR-AUD-03.3, REQ-RULE-05.8, REQ-HOL-01.7.

### 2.3 Shared modules (platform-owned)

| Module | Content | Implements |
| --- | --- | --- |
| `core/settings.py` | `Settings` built from `os.environ` through an explicit registry of variable names (no extra settings library). Validates: `CORS_ORIGINS` never contains `*`; in `APP_ENV=production` no secret value starts with `replace_with_`; `JWT_SECRET_KEY` has at least 32 characters. | NFR-SEC-02.3, NFR-REL-04.4, REQ-AUTH-06.3 |
| `core/clock.py` | `Clock` protocol with `now() -> datetime` (aware, UTC). `SystemClock` is the only place that reads the system clock. | NFR-REL-03.1 |
| `core/db.py` | Engine (`hide_parameters=True`), `UnitOfWork` (section 4.1), per-transaction `lock_timeout`. | NFR-AUD-02, NFR-PRIV-03.1 |
| `core/security.py` | Argon2id hashing, JWT encode and decode, CSRF token creation and check (section 3.4). | REQ-AUTH-04, REQ-AUTH-05, REQ-AUTH-09 |
| `core/errors.py` | `CheckStage`, the `AppError` hierarchy, the DB-error mapper (section 3.6). | NFR-SEC-03, REQ-AUTH-10.6 to REQ-AUTH-10.10 |
| `core/checks.py` | `CheckPipeline` and `Deferred` input classes (section 3.2). | REQ-AUTH-12 |
| `core/routing.py` | `ShiftFlowRouter`, `ShiftFlowRoute`, role constants. | NFR-SEC-01 |
| `core/error_handlers.py` | Exception handlers and the CORS subclass (section 3.6). | NFR-SEC-03.3 |
| `core/logging.py` | JSON formatter, redaction filter, request-ID middleware (section 3.8). | NFR-PRIV-02.2, NFR-PRIV-03 |
| `core/probes.py` | `after_lock` hook, a no-op by default; tests replace it to hold a lock (section 13.4). | NFR-CONC-01 |
| `domain/enums.py` | `SystemRole`, `ScheduleStatus`, `HandoffStatus`, `RuleCode`, `AuditAction`, `AuditEntityType`, `AvailabilityMark`. | REQ-AUDIT-01.7, REQ-AUDIT-02 |
| `domain/time_rules.py` | Business-time-zone arithmetic: Work Week start and end for a date, local calendar date of an instant, lock deadline, Sunday check. | REQ-SCHED-01.6, REQ-SCHED-05, REQ-HOL-04.8, REQ-AUDIT-10.12 |
| `schemas/common.py` | `ErrorBody`, `Page[T]`, `Items[T]`, strict base model (`extra="forbid"`, strict), UTC datetime and hours types. | Section 6 |
| `models/base.py` | Declarative base with the constraint naming convention (section 5.2). | Section 4.3 |
| `repositories/base.py` | Lock helper functions (`lock_contested`, `lock_guard`) that wrap `with_for_update` and call `core.probes.after_lock`. | ADR-002 |

### 2.4 Module map

Each feature owns the modules listed in its row, under `backend/app/`. A dash means the feature has no module in that layer. Cross-feature work goes through the `services/` modules named here.

| Feature spec | `api/` | `services/` | `domain/` | `repositories/` | `models/` | `schemas/` | `integrations/` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `auth-and-roles` (`REQ-AUTH-*`) | `auth.py`, `health.py` | `auth_service.py` | `lockout.py` | `user_repository.py`, `failed_login_repository.py` | `user.py`, `failed_login.py` | `auth.py` | - |
| `rule-engine` (`REQ-RULE-*`) | `scheduling_policy.py`, `job_roles.py`, `employees.py` | `policy_service.py`, `job_role_service.py`, `qualification_service.py`, `validation_service.py` | `rules.py`, `violations.py`, `policy.py` | `policy_repository.py`, `job_role_repository.py`, `qualification_repository.py` | `scheduling_policy.py`, `job_role.py`, `user_job_role.py` | `policy.py`, `job_role.py`, `qualification.py`, `violation.py` | - |
| `weekly-schedule` (`REQ-SCHED-*`) | `weekly_schedules.py`, `shift_slots.py`, `availability.py` | `schedule_service.py`, `shift_slot_service.py`, `assignment_service.py`, `availability_service.py`, `lifecycle_service.py` | `lifecycle.py`, `shift_slot.py` | `schedule_repository.py`, `shift_slot_repository.py`, `availability_repository.py` | `weekly_schedule.py`, `shift_slot.py`, `availability_submission.py` | `schedule.py`, `shift_slot.py`, `availability.py` | - |
| `shift-handoffs` (`REQ-HANDOFF-*`) | `handoff_offers.py` | `handoff_service.py` | `handoff.py` | `handoff_repository.py` | `handoff_offer.py` | `handoff.py` | - |
| `emergency-override` (`REQ-OVER-*`) | - (the `override` object is part of three routes, section 6.3) | `override_service.py` | `override.py` | `publication_override_repository.py` | `publication_override_employee.py` | `override.py` | - |
| `public-holidays` (`REQ-HOL-*`) | `public_holidays.py` | `holiday_service.py` | `holiday.py` | `holiday_repository.py` | `public_holiday.py`, `holiday_retrieval.py` | `holiday.py`, `mcp_tools.py` | `holiday_client.py`, `mcp_session.py` |
| `hours-summary` (`REQ-REPORT-*`) | `hours_summaries.py` | `hours_summary_service.py` | `hours.py` | `hours_repository.py` | - | `hours.py` | - |
| `audit-log` (`REQ-AUDIT-*`) | `audit_log_entries.py` | `audit_service.py` (`AuditWriter`, `AuditViewService`) | `audit.py` | `audit_repository.py` | `audit_log_entry.py` | `audit.py`, `audit_details.py` | - |
| `public-holidays`, `mcp_server/` package | - | - | reuses `rules.py`, `lifecycle.py` | reuses read methods | - | reuses `holiday.py`, `violation.py` | - |

The `mcp_server/` package (owner `public-holidays`, REQ-HOL-08 to REQ-HOL-14) contains `server.py` (FastMCP app), `auth.py` (token middleware), `tools/holidays.py`, `tools/diagnostics.py`, `provider.py` (Hebcal call with `httpx`), `db.py` (read-only engine) and `__main__.py`.

`validation_service.py` (owner `rule-engine`) is the one place that loads shifts, qualifications and policy, calls `domain/rules.py` and returns `Violation` objects. `weekly-schedule`, `shift-handoffs` and `emergency-override` call it for the three scopes of REQ-RULE-05.1 to REQ-RULE-05.3. The one exception is the MCP tool `check_rule_violations`: `mcp_server/` may not import `services/` (2.2), so it calls the same read methods of `repositories/` and the same function `domain/rules.evaluate_scope`; a parity test proves equal results (REQ-RULE-05.8).

`lifecycle_service.py` (owner `weekly-schedule`) provides `settle_schedule(schedule_id)`. `handoff_service.py` provides `settle_offers(...)`. Every service that touches a schedule or an offer calls them first (section 4.5). `audit_service.AuditWriter.record(session, ...)` is the only way to write an audit entry.

## Components and Interfaces

Where each component and interface of the system is defined. Feature designs add detail to their own rows and to nothing else.

| Component or interface | Defined in | Owner |
| --- | --- | --- |
| Backend layers and import rules | 2.2 | platform |
| Shared modules (`core/`, `domain/enums.py`, `domain/time_rules.py`) | 2.3 | platform |
| Feature modules per layer | 2.4 | each feature spec |
| Route guard, deferred input, check pipeline (internal interfaces between `api/` and `services/`) | 3.2 | platform |
| `UnitOfWork`, lock helpers, `Clock`, settle steps (internal interfaces of `services/` and `repositories/`) | 4.1, 4.2, 4.4, 4.5 | platform |
| HTTP API (routes, roles, owners) | 6.4, 6.5 | platform index, request and response schemas in the feature design |
| Shared response shapes and the override request | 6.2, 6.3 | platform |
| MCP tools (interface to Kiro and to the backend) | 7.2 | public-holidays |
| `HolidayLookup` protocol and MCP client (interface between `services/` and the MCP server) | 7.4 | public-holidays |
| Database schema, database roles | 5.3, 5.6 | platform index, tables owned as listed |
| Frontend modules, typed API client, screens | 8.1, 8.4, 8.8 | platform |
| Compose services and configuration | 9.1, 9.2 | platform |

## Request Pipeline

### 3.1 Check stages

Every request passes through the stages below in this order. The first failing stage decides the response, which is the "Check order" of `structure.md`. Each stage has one `CheckStage` value; each error class has the stage in which it may be raised.

| Stage | `CheckStage` | Check | Response | Runs in | Implements |
| --- | --- | --- | --- | --- | --- |
| 1 | `AUTHENTICATION` | Session cookie present; JWT signature and pinned algorithm valid; `now < exp` by the injectable clock; User exists and `is_active`. | `401 UNAUTHENTICATED` | `ShiftFlowRoute`, before any body parsing | REQ-AUTH-04.6, 04.7, 04.9, REQ-AUTH-10.3 to 10.5, 10.8, 10.11 |
| 2 | `CSRF_AND_ROLE` | State-changing method: CSRF check (section 3.4), then the System Role is in the route's `roles`. | `403 CSRF_FAILED`, `403 FORBIDDEN` | `ShiftFlowRoute` | REQ-AUTH-05, REQ-AUTH-10.9, 10.10, REQ-AUTH-11 |
| 3 | `EXISTENCE` | Target objects are loaded (path IDs). Due transitions of the loaded objects are settled first (section 4.5). Malformed or unknown ID. | `404 NOT_FOUND` | service | REQ-AUTH-12.4 |
| 4 | `VISIBILITY` | Object-level scope: own data only, matching Job Role, participant of an offer, `DRAFT` hidden from Employees. | `403 FORBIDDEN` | service | NFR-PRIV-05, REQ-SCHED-14.1, REQ-HANDOFF-21.4, 21.5 |
| 5 | `STATE` | Lifecycle and handoff state, past shift, inactive Employee, uniqueness, lock contention, Emergency Override checks of REQ-OVER-03 and REQ-OVER-06. | `409 CONFLICT`, `409 OVERRIDE_MISMATCH` (`422 VALIDATION_ERROR` for an unknown Rule Code, REQ-OVER-12.8) | service | REQ-AUTH-12.1, REQ-OVER-12.6 to 12.8 |
| 6 | `REQUEST_VALIDATION` | Deferred inputs (JSON body, query) are parsed with strict Pydantic models. | `422 VALIDATION_ERROR` | service, through `Deferred.parse()` | REQ-OVER-12.6, REQ-REPORT-09 |
| 7 | `RULE_VALIDATION` | Scheduling rules R1 to R4 block the action. | `422 RULE_VIOLATION` | service | REQ-OVER-07.1 |

Notes:

- Stage 2 checks CSRF before the role. Both give `403`, so the status does not depend on the order (REQ-AUTH-12.3). The code (`CSRF_FAILED` or `FORBIDDEN`) follows this order (REQ-OVER-12.3).
- The rule engine runs once per request. For an Emergency Override request its result is used at stage 5 (comparison of the named rule codes with the current ones, REQ-OVER-06.5), and a request without override uses it at stage 7 (REQ-OVER-07.1). Inside stage 5 the `CONFLICT` checks of REQ-OVER-03 run first; then the values of `rule_codes` are checked against the four Rule Codes, and an unknown value ends the request with `422 VALIDATION_ERROR` before the set comparison, because an unknown code cannot be compared (REQ-OVER-12.8, decision on Q-03). After the set comparison the override step checks Confirmation and Justification and raises `422 VALIDATION_ERROR` there (REQ-OVER-12.6: every `409` comes first), so a bad override object never runs as a normal action. `CheckPipeline` therefore allows a step to raise an error of its own stage or a later one, never an earlier one. The full order inside stage 5 is in emergency-override design 3.1.
- Request validation comes after stages 3 to 5, so a missing object gives `404` before a malformed body gives `422`, and a `LOCKED` schedule gives `409` before an invalid Justification gives `422` (REQ-OVER-12.6). Inputs that a stage 3 to 5 check needs (path IDs, the target ID in the body) are read with `Deferred.peek(field)`, which returns the raw value or `None` and never raises.

```mermaid
stateDiagram-v2
    [*] --> Authentication
    Authentication --> CsrfAndRole : session valid
    Authentication --> Rejected401 : missing, invalid, expired, inactive user
    CsrfAndRole --> Existence : CSRF and System Role ok
    CsrfAndRole --> Rejected403 : CSRF_FAILED or FORBIDDEN
    Existence --> Visibility : settled and found
    Existence --> Rejected404 : NOT_FOUND
    Visibility --> State : in scope
    Visibility --> Rejected403 : FORBIDDEN
    State --> RequestValidation : no conflict
    State --> Rejected409 : CONFLICT or OVERRIDE_MISMATCH
    RequestValidation --> RuleValidation : input valid
    RequestValidation --> Rejected422 : VALIDATION_ERROR
    RuleValidation --> Committed : no blocking violation
    RuleValidation --> Rejected422 : RULE_VIOLATION
    Committed --> [*]
    Rejected401 --> [*]
    Rejected403 --> [*]
    Rejected404 --> [*]
    Rejected409 --> [*]
    Rejected422 --> [*]
```

### 3.2 How the order is enforced in code

1. **`ShiftFlowRouter.add_api_route(..., roles=..., public=False)`.** A route must declare `roles` (a non-empty set of `SystemRole`) or `public=True`. Neither one raises an error at import time, so a route cannot be added without a decision. Only `POST /auth/login` and `GET /health` are public (REQ-AUTH-10.1, 10.2). Implements NFR-SEC-01.1, NFR-SEC-01.2.
2. **`ShiftFlowRoute`** is the `route_class` of the router. Its handler wrapper performs stages 1 and 2 before FastAPI parses anything, then stores the actor in `request.state.actor` and the raw body bytes and raw query string in `request.state`. Endpoint functions take no FastAPI-validated body or query parameters. Path IDs are declared as `str`. This is the reason why a malformed JSON body cannot produce `422` before `401` or `403`. Implements REQ-AUTH-12.2, 12.3, 12.5.
3. **`Deferred[T]`** (`DeferredBody[T]`, `DeferredQuery[T]`) wraps the raw input and a strict Pydantic model class. `parse()` validates (JSON in strict mode, `extra="forbid"`) and raises `ValidationFailedError` with the field list; `peek(name)` is the lenient read. Because all request models forbid unknown fields, an `override` object on a route that does not declare it gives `422 VALIDATION_ERROR` (REQ-OVER-02.6). OpenAPI schemas for deferred inputs are added to the route with `openapi_extra`, so the Route Inventory generated from the OpenAPI document stays complete.
4. **`CheckPipeline`** is used by services for stages 3 to 7. A service registers steps as `(CheckStage, callable)` and runs them; the pipeline executes them sorted by stage (stable inside a stage) and stops at the first `AppError`. With `APP_ENV=test` the pipeline also raises `AssertionError` if the error raised by a step has an earlier stage than the step (a later stage is allowed, 3.1), which catches misplaced checks in tests. Four read routes parse their query before the settle step: U1 and T1 to T3, so that a `422` never follows a settle that saved due SYSTEM entries (REQ-AUDIT-03.3, REQ-REPORT-11.5; audit-log design D4, hours-summary design 1.2).
5. **Error classes carry their stage** (section 3.6), so the stage of a response is a property of the error class and not of the place where it was raised.

Handler pattern (all feature designs use it):

```python
@router.post("/handoff-offers/{offer_id}/approve", roles={SystemRole.SHIFT_MANAGER})
def approve_offer(offer_id: str, request: Request,
                  svc: HandoffService = Depends(get_handoff_service)) -> HandoffOfferStaffRead:
    body = DeferredBody(request, ApproveRequest)      # raw, not yet validated
    return svc.approve(actor=request.state.actor, offer_id=offer_id, body=body)
```

Tests that verify the order:

| Test | Source of cases | Implements |
| --- | --- | --- |
| Table-driven unit test of `CheckPipeline` | REQ-AUTH-12.1 to 12.5, REQ-OVER-12 check-order table, REQ-REPORT-09 boundary table, REQ-HANDOFF-21.4, 21.5 | NFR-SEC-01.5 |
| Route Inventory test | The route table in section 6.5: every route returns `401` without a session, `403 CSRF_FAILED` without CSRF (state-changing), `403 FORBIDDEN` for each role outside its set, and a malformed body from a wrong role gives `403`, from no session `401` | NFR-SEC-01.1 to 01.5 |
| Static test | Every `route_class` is `ShiftFlowRoute`; no endpoint declares a Pydantic body or query parameter | Section 3.2 item 2 |

### 3.3 Generic request sequence

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant R as ShiftFlowRoute
    participant A as API handler
    participant S as Service
    participant DB as PostgreSQL
    B->>R: HTTP request with cookies and X-CSRF-Token
    R->>DB: load User by sub (is_active, system_role)
    R->>R: stage 1 authentication, stage 2 CSRF and role
    R->>A: actor and raw input in request.state
    A->>S: call use case with Deferred input
    S->>DB: settle due transitions (own short transactions)
    S->>DB: BEGIN, take locks in hierarchy order
    S->>S: stages 3 to 7 through CheckPipeline
    S->>DB: write change and audit entry, COMMIT
    S-->>A: result DTO
    A-->>B: 2xx JSON
    Note over S,DB: Any AppError rolls back the main transaction and becomes the error body of section 3.6
```

### 3.4 Authentication, session and CSRF

Implements: REQ-AUTH-01, REQ-AUTH-02, REQ-AUTH-04, REQ-AUTH-05, REQ-AUTH-07, REQ-AUTH-08, REQ-AUTH-09, REQ-AUTH-10.11, ADR-003. Closes `auth-and-roles` open questions 2 and 3.

| Item | Decision |
| --- | --- |
| Session cookie | Name `shiftflow_session`. Value: the JWT. `HttpOnly`, `SameSite=Lax`, `Path=/`, `Max-Age` equal to the expiry, `Secure` when `COOKIE_SECURE=true`. |
| CSRF cookie | Name `shiftflow_csrf`. Value: 32 random bytes from `secrets.token_urlsafe(32)`. Readable by JavaScript (not `HttpOnly`), same `SameSite`, `Secure`, `Path` and `Max-Age`. |
| JWT claims | `sub` (user ID), `iat`, `exp` (`iat` plus `JWT_EXPIRE_MINUTES`, fixed, never renewed), `csrf` (SHA-256 hex of the CSRF token). No role, no name, no email. |
| Signature | `PyJWT`, `JWT_ALGORITHM` (HS256) pinned in `decode(algorithms=[...])`, key `JWT_SECRET_KEY`. The library `exp` check is disabled and `now >= exp` is checked against the injectable clock (REQ-AUTH-04.9, NFR-REL-03.3). |
| CSRF check | For `POST`, `PUT`, `PATCH`, `DELETE` except login: header `X-CSRF-Token` must equal the `shiftflow_csrf` cookie, and `SHA-256(header)` must equal the `csrf` claim, both with `hmac.compare_digest`. Otherwise `403 CSRF_FAILED`. `GET` ignores the header (REQ-AUTH-05.8). |
| Account state | Stage 1 loads the User by `sub` on every request and rejects an inactive or missing User with `401`. The System Role comes from this row, not from the token (REQ-AUTH-11.9, 11.10). |
| Login | `POST /api/v1/auth/login`, body `{"email", "password"}`, success `200` with `MeRead` (`id`, `full_name`, `system_role`) and the two `Set-Cookie` headers. The CSRF token is not in the body. |
| Logout | `POST /api/v1/auth/logout`, success `204`, both cookies cleared (`Max-Age=0`). No server-side revocation (REQ-AUTH-07.2). |
| Current user | `GET /api/v1/auth/me`, `200` with `MeRead`. Contains no email, no password hash. |
| Health | `GET /api/v1/health`, `200 {"status": "ok"}` after a `SELECT 1`. It exposes nothing else. A database failure gives the standard `500 INTERNAL_ERROR`. Closes `auth-and-roles` open question 12. |
| Password hashing | `argon2-cffi` `PasswordHasher()` defaults (Argon2id). For an unknown login identifier, a deactivated User or a locked account a dummy hash is verified, so the response time does not show which case applies (REQ-AUTH-02.5, 02.6). |

Login algorithm (one transaction, user row locked `FOR NO KEY UPDATE`, ADR-002):

1. Normalise the identifier (trim, lower case). No matching User: dummy verify, `401 INVALID_CREDENTIALS`, nothing stored (REQ-AUTH-03.11).
2. `is_active = false`: dummy verify, `401`, nothing stored (REQ-AUTH-03.12).
3. `locked_until` set and `now < locked_until`: dummy verify, `401`, nothing stored, `locked_until` unchanged (REQ-AUTH-03.5, 03.9, 03.10). At `now >= locked_until` the account is not locked (REQ-AUTH-03.4).
4. Password wrong: insert a `failed_logins` row with `attempted_at = now`, delete rows older than 15 minutes for the User, count rows with `attempted_at > now - 15 minutes`. At 5 or more set `locked_until = now + 15 minutes`. The transaction is committed and then `401 INVALID_CREDENTIALS` is returned (the service returns a failure outcome and the API raises after the commit). Implements REQ-AUTH-03.1, 03.2, 03.8.
5. Password right: delete all `failed_logins` rows of the User, clear `locked_until` (REQ-AUTH-03.7), issue the cookies.

Lockout uses the injectable clock only. The decision function is pure (`domain/lockout.py`: failure timestamps, `now`, `locked_until` in, decision out) and is unit-tested at the boundary instants of the REQ-AUTH-03 table.

```mermaid
sequenceDiagram
    autonumber
    participant SPA as Browser SPA
    participant API as Backend
    participant DB as PostgreSQL
    SPA->>API: POST /api/v1/auth/login (email, password)
    API->>DB: BEGIN, SELECT user FOR NO KEY UPDATE
    API->>API: lockout decision (clock), verify Argon2id
    API->>DB: reset or record failure, COMMIT
    API-->>SPA: 200 MeRead, Set-Cookie shiftflow_session (HttpOnly), Set-Cookie shiftflow_csrf
    SPA->>API: POST /api/v1/handoff-offers (cookie, X-CSRF-Token from shiftflow_csrf)
    API->>API: header equals cookie, hash equals csrf claim
    API-->>SPA: 201 or error body
    SPA->>API: POST /api/v1/auth/logout
    API-->>SPA: 204, both cookies cleared
```

### 3.5 CORS

`ShiftFlowCORSMiddleware` (a subclass of the Starlette `CORSMiddleware`) allows only the origins in `CORS_ORIGINS`, `allow_credentials=True`, methods `GET, POST, PUT, PATCH, DELETE`, headers `Content-Type, X-CSRF-Token`, exposed header `X-Request-ID` (so the SPA can show it for a `500`, section 8.5). A request from another origin gets no `Access-Control-Allow-*` header. The subclass replaces the plain-text `400` of a rejected preflight with `403` and the standard JSON error body, so that no response of the backend leaves the error format (NFR-SEC-03.3). Settings reject `*` at startup. Implements REQ-AUTH-06, NFR-SEC-01.4.

### 3.6 Error handling

One exception hierarchy in `core/errors.py`. Services and repositories raise only these classes. The handlers in `core/error_handlers.py` turn them into the body `{"detail": {"code": "...", "message": "..."}}` of `structure.md`.

| Class | Status | `code` | Stage | Extra body fields | Used for |
| --- | --- | --- | --- | --- | --- |
| `AppError` (base) | - | - | - | - | Never raised directly. |
| `InvalidCredentialsError` | 401 | `INVALID_CREDENTIALS` | 1 | - | Login failure, always the message `"Invalid credentials"` (REQ-AUTH-02.5, 02.7). |
| `AuthenticationError` | 401 | `UNAUTHENTICATED` | 1 | - | Missing, invalid, expired session, inactive User. |
| `CsrfError` | 403 | `CSRF_FAILED` | 2 | - | Missing or invalid CSRF token. |
| `ForbiddenError(stage)` | 403 | `FORBIDDEN` | 2 (role) or 4 (scope) | - | System Role or visibility scope. The constructor takes the stage. |
| `NotFoundError` | 404 | `NOT_FOUND` | 3 | - | Missing object, malformed path ID, unknown route. |
| `MethodNotAllowedError` | 405 | `METHOD_NOT_ALLOWED` | 2 (after 1) | - | Audit entry routes (REQ-AUDIT-05.3 to 05.5, 07.8), unsupported method. |
| `ConflictError` | 409 | `CONFLICT` | 5 | - | State, uniqueness, lock contention, concurrent loser. |
| `OverrideMismatchError` | 409 | `OVERRIDE_MISMATCH` | 5 | `violations` | REQ-OVER-06.5, 06.7. |
| `ValidationFailedError` | 422 | `VALIDATION_ERROR` | 6 | `fields`: list of `{field, message}` | Invalid request input. |
| `RuleViolationError` | 422 | `RULE_VIOLATION` | 7 | `violations` | REQ-SCHED-16, REQ-HANDOFF-07.3. |
| `InternalError` | 500 | `INTERNAL_ERROR` | - | none | Any unexpected exception (generic message, no detail). |

Handlers:

- `AppError` is rendered with its status, code, a human-readable English message and its extra fields. `violations` entries have the format of `structure.md` (`rule_code`, `employee_id`, `shift_slot_ids`, and `measured_hours`, `limit_hours` for `R3_MIN_REST` and `R4_WEEKLY_CAP` only, rounded to 2 decimals).
- Starlette `HTTPException` (unknown route, unsupported method) is mapped to `NOT_FOUND` or `METHOD_NOT_ALLOWED`; `RequestValidationError` (not expected, since input is deferred) is mapped to `VALIDATION_ERROR`.
- Any other exception is logged once with the request ID (traceback allowed in the log, engine parameters hidden, section 3.8) and answered with `500` and the body `{"detail": {"code": "INTERNAL_ERROR", "message": "An internal error occurred."}}`, no other field and no internal text (NFR-SEC-03.1, 03.2).
- Database errors are mapped by `core/errors.map_db_error`: unique or exclusion violation of a named constraint (table in section 4.3) to `ConflictError`; `55P03` (lock not available, lock timeout), `40P01` (deadlock) and `40001` (serialization failure) to `ConflictError`, so that a lost concurrent request is a `409` and never a `500` (NFR-CONC-01.5); every other `DBAPIError` to `InternalError`. One exception: on the login route (A2) a lock timeout (`55P03`) gives the generic `401 INVALID_CREDENTIALS` and stores nothing, because a `409` happens only for an existing account and would reveal it (REQ-AUTH-02.6; auth-and-roles design 3.4).
- The `VALIDATION_ERROR` field list is the one addition to the body of `structure.md`. It carries API field names and a message, never internal text, and lets the UI mark the field (tech.md, "clear validation feedback").
- Responses never include stack traces, SQL, file paths, module names or secrets (NFR-SEC-03.2, NFR-PRIV-03.3).

Implements: NFR-SEC-03.1 to 03.3, REQ-AUTH-10.6, 10.7, REQ-AUDIT-04.3, REQ-AUDIT-12.3, NFR-CONC-01.5.

### 3.7 Privacy by DTO

- Every response DTO is a Pydantic model built for one audience; the response model of a route is never a union of audiences, and no DTO has an optional field that is filled for some roles only. Example: `OpenHandoffOfferRead` (Employee, no offering Employee), `HandoffOfferParticipantRead` (offering Employee or Claimant, with the other party's Display Name), `HandoffOfferStaffRead` (Shift Manager and HR Admin, user IDs and Display Names).
- ORM objects never leave `services/`. DTOs have `extra="forbid"`. The `users` model is mapped to DTOs through explicit mapper functions that never read `password_hash`.
- Display Names are resolved at read time by `UserDirectory.display_names(ids)` (in `user_repository.py`), only for Shift Manager and HR Admin responses, and for the two parties of a claimed offer (REQ-HANDOFF-18.7, 18.8). A resolved name is never written back to a stored row (REQ-AUDIT-06.3, 09.7).
- The MCP user has no privilege on `users`, so MCP tools cannot return names or emails (section 5.6).

Implements: NFR-PRIV-05, NFR-PRIV-02.3, REQ-HANDOFF-04.7, REQ-SCHED-14.6, REQ-REPORT-07.3.

### 3.8 Application log (closes platform open question 9)

| Item | Decision |
| --- | --- |
| Library and format | Standard `logging` with a JSON formatter in `core/logging.py`, one JSON object per line on standard output. The Uvicorn access log is disabled and replaced by the request log below. |
| Fields | `ts` (UTC ISO 8601), `level`, `logger`, `message`, `request_id`, `user_id` (UUID or `null`), `method`, `route` (the route template, not the raw path), `status`, `duration_ms`. No request body, no headers, no cookies, no query string values. |
| Logger names | `shiftflow.request`, `shiftflow.security`, `shiftflow.service`, `shiftflow.integrations.mcp`, `shiftflow.mcp_server`. |
| Request ID | `X-Request-ID` generated per request, returned as a response header, never put into a body. |
| Identity | Users appear only as `user_id`. Names and emails are never passed to a logger (NFR-PRIV-02.2). |
| Secrets | `core/logging.py` keeps a registry of secret values loaded from settings (JWT key, MCP token, database passwords). A `logging.Filter` replaces any occurrence with `***` in message and arguments. The CSRF token, session token and password never exist as variables passed to a logger. The engine is created with `hide_parameters=True`, so SQL error text in a logged traceback shows no parameter values (NFR-PRIV-03.1). |
| MCP server | Same module and format, logger `shiftflow.mcp_server`, tool name and result status only, employee IDs only (REQ-HOL-14.4). |
| Test capture | A pytest fixture attaches a handler to the `shiftflow` logger and to the MCP logger and collects every record; the privacy tests of NFR-PRIV-02 and NFR-PRIV-03 search these records and every response body for the marker strings. The MCP ASGI app is run in the same process in tests. |

Implements: NFR-PRIV-02.2, NFR-PRIV-02.3, NFR-PRIV-03.1, NFR-PRIV-03.2, REQ-AUTH-09.4, REQ-HOL-14.4.

## Error Handling

Summary of how each kind of failure is handled. The details are in the sections named in the last column.

| Failure | Detected by | Handling | What the client sees | Section |
| --- | --- | --- | --- | --- |
| Missing, invalid or expired session; inactive User | `ShiftFlowRoute` stage 1 | Nothing is changed | `401 UNAUTHENTICATED` | 3.1, 3.4 |
| Wrong credentials, locked or inactive account | `auth_service` | Failure row committed, nothing else | `401 INVALID_CREDENTIALS`, same message for every cause | 3.4 |
| Missing or invalid CSRF token; System Role not allowed | `ShiftFlowRoute` stage 2 | Nothing is changed | `403 CSRF_FAILED` or `403 FORBIDDEN` | 3.1 |
| Unknown or malformed ID | service, stage 3 | Nothing is changed | `404 NOT_FOUND` | 3.1 |
| Object outside the caller's scope | service, stage 4 | Nothing is changed | `403 FORBIDDEN` | 3.1, 3.7 |
| State conflict, past shift, uniqueness | service, stage 5, or unique index | Main transaction rolled back, no audit entry | `409 CONFLICT` | 3.6, 4.3 |
| Lock held by another request, lock timeout, deadlock, serialization failure | database, mapped by `map_db_error` | Main transaction rolled back, no audit entry | `409 CONFLICT` | 4.2 |
| Override names other rule codes than the current violations | service, stage 5 | Nothing is changed | `409 OVERRIDE_MISMATCH` with `violations` | 3.1, 6.3 |
| Invalid request input | `Deferred.parse()`, stage 6 | Nothing is changed | `422 VALIDATION_ERROR` with `fields` | 3.2, 3.6 |
| Scheduling rule violation without accepted override | service, stage 7 | Nothing is changed (or findings saved in `DRAFT` and `OPEN_FOR_AVAILABILITY`) | `422 RULE_VIOLATION` with `violations` | 3.1, 6.2 |
| Audit entry cannot be saved | service transaction | Whole transaction rolled back | `500 INTERNAL_ERROR` | 4.1 |
| Change fails after the audit entry was added | service transaction | Whole transaction rolled back, no entry | `500 INTERNAL_ERROR` | 4.1 |
| Unexpected exception, database unavailable | generic handler | Logged once with the request ID, traceback in the log only | `500 INTERNAL_ERROR`, fixed body | 3.6, 3.8 |
| Due LOCKED, COMPLETED or EXPIRED transition on a request that is then rejected | settle step | Transition committed in its own transaction before the rejection | The rejection status of the request | 4.5 |
| Holiday provider, MCP server or token failure; call over the time limit | `integrations/` client | `HolidayRetrievalFailed`; failed attempt recorded; stored dates kept; the scheduling flow continues | The flow's normal success response with `holiday_status` `STALE` or `NO_DATA` | 7.4, 7.5 |
| MCP tool input or provider failure | MCP server | Error result, nothing stored | `VALIDATION_ERROR`, `NOT_FOUND` or `PROVIDER_ERROR` result without internal text | 7.2 |
| Migration or seed failure at start | `entrypoint.sh` | The container exits with an error and does not serve | Health check never succeeds | 9.4 |
| API error in the browser | `apiRequest` | Parsed into `ApiError`; `401` goes to login | `ErrorSummary`, field messages, violation list | 8.4, 8.5 |

## Transactions, Concurrency and Time

### 4.1 Unit of work per request

`core/db.UnitOfWork.transaction(read_only=False)` is a context manager that opens a new SQLAlchemy `Session`, begins a transaction, sets `lock_timeout` (3 seconds) with `SET LOCAL`, commits when the block ends normally, rolls back on any exception and always closes the session. Only `services/` call it. `api/` and `repositories/` never commit.

Rules:

1. A request has one **main transaction**. The change, its audit entry, the automatic cancellation of an offer and every other write of the use case are made in it, so they commit together or not at all (REQ-AUDIT-04, REQ-SCHED-10.6, REQ-HANDOFF-14.6, REQ-HANDOFF-08.2, REQ-OVER-10).
2. `GET` use cases run in a `read_only=True` transaction with `REPEATABLE READ`, so one response is built from one snapshot.
3. **Separate short transactions** commit before the main transaction starts or before an error is raised: settle steps (section 4.5) and the recording of a failed login (section 3.4). A rejected request therefore keeps a due SYSTEM transition it triggered (REQ-HANDOFF-15.4, REQ-SCHED-05.7) and a counted login failure (REQ-AUTH-03.2).
4. The audit entry is written through `AuditWriter.record(session, ...)` with the session of the main transaction. If the insert raises, the transaction rolls back and the client gets `500 INTERNAL_ERROR` (REQ-AUDIT-04.2, 04.3, NFR-AUD-02.1). If the change raises after the entry was added, the rollback removes the entry (NFR-AUD-02.2).
5. A call to the MCP server or any other network call is never made inside a transaction that holds a lock (section 7.4).
6. A service function returns data or raises `AppError`. It never returns an HTTP status.

Implements: NFR-AUD-02, NFR-AUD-01.4, NFR-CONC-01.4, ADR-006.

### 4.2 Locks per contested operation

**Lock modes** (SQLAlchemy `with_for_update` in the `repositories/` lock helpers; every lock call goes through `core.probes.after_lock`):

| Mode | SQL | Used for | If not available |
| --- | --- | --- | --- |
| `CONTESTED` | `FOR UPDATE NOWAIT` | The Shift Slot or Handoff Offer that the request wants to change | At once `55P03`, mapped to `409 CONFLICT` |
| `GUARD_SHARE` | `FOR SHARE` | `weekly_schedules`, `job_roles` or `scheduling_policy` row that must not change while the request runs | Waits up to `lock_timeout`, then `409 CONFLICT` |
| `GUARD_EXCLUSIVE` | `FOR UPDATE` on `weekly_schedules`; `FOR NO KEY UPDATE` on `users` and `job_roles` | A lifecycle change, or the Employee whose rules R2 to R4 depend on the saved assignments | Waits up to `lock_timeout`, then `409 CONFLICT` |
| `SETTLE` | `FOR UPDATE` | The row of a due SYSTEM transition, in its own transaction | Waits; the due check is repeated after the lock |
| `LEAF` | `FOR UPDATE` | `scheduling_policy` (update) and `holiday_retrievals` (replace) | Waits up to `lock_timeout` |

`FOR NO KEY UPDATE` is used on `users` and `job_roles` because inserts that reference these rows (offers, availability) take `FOR KEY SHARE` on them, which does not conflict with it.

**Hierarchy.** Locks are acquired in this order and, inside one table, by ascending `id`: `weekly_schedules`, `job_roles`, `users`, `shift_slots`, `handoff_offers`. Leaf locks are taken last or alone. An operation that starts from an offer ID reads the offer without a lock, finds the schedule and slot, locks in hierarchy order, then re-reads and checks the offer ("lock, then verify"). `CONTESTED` locks never wait, so they cannot take part in a deadlock; a blocking lock is always requested before any `CONTESTED` lock of the same transaction.

**Meaning of "concurrent".** A request loses when it finds the contested row locked by another transaction (`CONTESTED`) or when it reads a state that no longer allows its action (for example an offer that is already `CLAIMED`). Requests that run one after the other are both judged against the state the earlier one left. The tests create the overlap on purpose with `core.probes.after_lock` (section 13.4).

| ID | Operation (routes of section 6.4) | Locks in order | What is protected | Loser result | Implements |
| --- | --- | --- | --- | --- | --- |
| L01 | Create Weekly Schedule (S2) | None. Unique index `uq_weekly_schedules_week_start_date`. Holiday retrieval runs after the commit. | One schedule per Work Week | `409 CONFLICT` | REQ-SCHED-01.2, 01.3 |
| L02 | Add, edit, delete Shift Slot (S4, S5, S6) | Schedule `GUARD_SHARE`, required Job Role `GUARD_SHARE` (S4, S5), slot `CONTESTED` (S5, S6) | Slots change only in `DRAFT`; a deactivated Job Role is not required | `409` | REQ-SCHED-02, REQ-RULE-11.2, 11.5 |
| L03 | Open availability (S8) | Schedule `GUARD_EXCLUSIVE` | No slot or assignment change while the state changes | `409` | REQ-SCHED-04 |
| L04 | Submit availability (S13) | Schedule `GUARD_SHARE`; upsert on `uq_availability_submissions_employee_slot` | Window closes at publication; last mark counts | `409` | REQ-SCHED-08.6, 08.10 |
| L05 | Assignment change, also with Emergency Override (S7) | Schedule `GUARD_SHARE`; Employees (previous and new) `GUARD_EXCLUSIVE`; slot `CONTESTED`; the active offer of the slot `CONTESTED` (cancelled in the same transaction) | One writer per slot and per Employee; offer and assignment change together | `409 CONFLICT` | REQ-SCHED-09.13, REQ-HANDOFF-14, 22.2, REQ-OVER-14.1, 14.3 |
| L06 | Publish, also with override (S9) | Schedule `GUARD_EXCLUSIVE`; every assigned Employee `GUARD_EXCLUSIVE`; `scheduling_policy` row `GUARD_SHARE` (last, leaf) | The validated assignments are the ones published, also across week boundaries; the cap used by validation is the cap stored as snapshot (REQ-SCHED-11.1) | `409` | REQ-SCHED-10, REQ-OVER-14 |
| L07 | Create Handoff Offer (H1) | Schedule `GUARD_SHARE`; slot `CONTESTED`; unique index `uq_handoff_offers_active_slot` | One active offer per slot; assignee unchanged while the offer is created | `409` | REQ-HANDOFF-03.1, 03.2 |
| L08 | Claim (H7) | Offer `CONTESTED` | One Claimant | `409 CONFLICT` | REQ-HANDOFF-05.2 to 05.5, 22.1 |
| L09 | Approve, also with override (H8) | Schedule `GUARD_SHARE`; offering Employee and Claimant `GUARD_EXCLUSIVE`; slot `CONTESTED`; offer `CONTESTED` | Re-validation of the Claimant and the transfer see the same data | `409 CONFLICT` | REQ-HANDOFF-07, 08.2, 22, REQ-OVER-14.2 |
| L10 | Reject (H9), cancel (H10) | Offer `CONTESTED` | One outcome per offer | `409 CONFLICT` | REQ-HANDOFF-11, 13, 22.1 |
| L11 | Settle schedule | Schedule `SETTLE`, own transaction | One `SCHEDULE_LOCKED` or `SCHEDULE_COMPLETED` entry | none (no-op) | REQ-SCHED-05.8 |
| L12 | Settle offers | Each due offer `SETTLE`, own transaction | One `HANDOFF_EXPIRED` entry | none (no-op) | REQ-HANDOFF-15.6, 20.8 |
| L13 | Update Scheduling Policy (R2) | Policy row `LEAF` | Old and new values in the audit entry are consistent | waits | REQ-RULE-07.6, 07.10 |
| L14 | Deactivate Job Role (R6) | Job Role `GUARD_EXCLUSIVE`, then count future slots | No future slot requires a deactivated role | `409` | REQ-RULE-11.2 |
| L15 | Add or remove Qualification (R10, R11) | Job Role `GUARD_SHARE` (add), Employee `GUARD_EXCLUSIVE` | No qualification removal while an assignment is validated | `409` | REQ-RULE-12.6, 12.7 |
| L16 | Login (A2) | User row `GUARD_EXCLUSIVE` | Failure counting is serial per account | waits | REQ-AUTH-03 |
| L17 | Replace holiday data of a year (S2, P1) | `holiday_retrievals` row `LEAF` (inserted with `ON CONFLICT DO NOTHING`, then locked) | Two attempts for one year both finish, the last one wins | waits, no error | REQ-HOL-03.8 to 03.10 |
| L18 | All reads | None, `REPEATABLE READ` read-only | Consistent snapshot | - | NFR-PERF-01 |

How the five scenarios of NFR-CONC-01.2 are decided:

1. Several claims of one `OPEN` offer: L08. The first claim holds the offer lock or has committed `CLAIMED`; every other claim fails `NOWAIT` or the state check (`409 CONFLICT`).
2. Claim, approval, rejection and cancellation of one offer: L08 to L10 take the same offer lock. After the winner commits, the others find a state that does not allow their action.
3. Two assignment changes to one slot: L05, slot lock.
4. Emergency Override and another change to the same slot: both use L05; the one that does not get the slot lock gets `409 CONFLICT` and writes nothing (REQ-OVER-14.1).
5. Emergency Override (approval) and another change to the same offer: L09 and L10, offer lock (REQ-OVER-14.2).

Implements: NFR-CONC-01.1 to 01.5, NFR-CONC-02.1, 02.3, 02.4 (nothing depends on process memory), ADR-002.

### 4.3 Constraints that state the "at most one" rules

| Name | Table | Definition | Rule enforced | On violation |
| --- | --- | --- | --- | --- |
| `uq_weekly_schedules_week_start_date` | `weekly_schedules` | `UNIQUE (week_start_date)` | One Weekly Schedule per Work Week in any state | `409 CONFLICT` |
| `uq_handoff_offers_active_slot` | `handoff_offers` | `UNIQUE (shift_slot_id) WHERE status IN ('OPEN','CLAIMED')` | At most one active offer per Shift Slot | `409 CONFLICT` |
| `uq_availability_submissions_employee_slot` | `availability_submissions` | `UNIQUE (employee_id, shift_slot_id)` | One Availability Submission per Employee and Shift Slot (written with `INSERT ... ON CONFLICT DO UPDATE`, so the last mark counts) | no error |
| `uq_job_roles_name_lower` | `job_roles` | `UNIQUE (lower(name))` | Case-insensitive unique Job Role name | `409 CONFLICT` |
| `uq_users_email` | `users` | `UNIQUE (email)`, `email` stored trimmed and lower case | Unique Login Identifier | startup or seed error |
| `uq_public_holidays_date` | `public_holidays` | `UNIQUE (holiday_date)` | Each Holiday Date stored once | internal |
| `uq_scheduling_policy_singleton` | `scheduling_policy` | `UNIQUE ((true))` | Exactly one policy row | internal |
| `uq_audit_once_per_entity` | `audit_log_entries` | `UNIQUE (entity_type, entity_id, action) WHERE action IN ('SCHEDULE_PUBLISHED','SCHEDULE_LOCKED','SCHEDULE_COMPLETED','HANDOFF_EXPIRED')` | A schedule is published, locked, completed once; an offer expires once | settle treats it as "already done" |

Constraint names follow the SQLAlchemy naming convention of section 5.2 so that `map_db_error` can map a violation by name. Every `CHECK` constraint of section 5.3 is also a design element of the schema; the Shift Slot invariants (`end > start`, at most 24 hours, REQ-SCHED-03.1 to 03.3) are checked in `domain/shift_slot.py` (for the `422`) and again by `CHECK` constraints.

### 4.4 Injectable clock and time zone

- `core.clock.Clock.now()` returns an aware UTC `datetime`. `SystemClock` is the only user of the system clock. The clock is created once in `main.py` and passed to services through FastAPI dependencies. Tests pass a `FakeClock` with `set()` and `advance()`.
- A service method calls `clock.now()` once at its start and uses that value for settle steps, state checks, audit timestamps and the arguments `now` of `domain/` functions. A settle transaction takes a new reading when it starts its due check.
- `domain/` never reads a clock. Functions take `now: datetime` and `tz: ZoneInfo` (business time zone from `BUSINESS_TIMEZONE`).
- Time arithmetic: instants are compared as UTC. Durations and rest gaps are exact integer seconds (`timedelta`), compared with `limit_hours * 3600` without floating point, and rounded to 2 decimals only when a value is shown (half up, REQ-RULE-06.5, REQ-REPORT-04.9). Calendar dates (Work Week start, holiday date, audit date range) are local dates in the business time zone.
- Lock deadline: local Sunday 00:00 of the week converted to UTC, minus `lock_offset_hours` of elapsed time, computed from the policy read in the settle transaction (REQ-SCHED-05.9). Equality rules follow the wording of the requirements ("has reached" is `>=`, "later than" and "has passed" are `>`), and the weekly-schedule design fixes the end instant of the Work Week (section 14, question Q-04).
- The static test of NFR-REL-03.1 scans `backend/app/` for system clock calls outside `core/clock.py`.

Implements: NFR-REL-03, REQ-SCHED-05.9, REQ-RULE-05.11, REQ-RULE-06.5.

### 4.5 Lazy transitions (settle)

Time-dependent transitions are evaluated in `services/` on read or mutation, never by a background process (ADR-004). A **settle step** runs before stage 3 completes (section 3.1), in its own short transaction.

| Transition | Evaluated by | Condition (computed in `domain/`) | Audit entry, `actor_type = SYSTEM` | Implements |
| --- | --- | --- | --- | --- |
| `PUBLISHED` to `LOCKED` | `lifecycle_service.settle_schedule` | `now >= lock_deadline` | `SCHEDULE_LOCKED`, `details`: previous and new state | REQ-SCHED-05.1, 15.2, 15.7 |
| `LOCKED` to `COMPLETED` | `lifecycle_service.settle_schedule` | `now >` end of the Work Week and `now >` end of every Shift Slot | `SCHEDULE_COMPLETED`, previous and new state | REQ-SCHED-05.3, 05.5, 15.7 |
| both in one step | same function; `domain.lifecycle.due_transitions` returns a list | both conditions hold | two entries, `LOCKED` first | REQ-SCHED-05.4 |
| `OPEN` or `CLAIMED` to `EXPIRED` | `handoff_service.settle_offers` | slot `start_time <= now` | `HANDOFF_EXPIRED`, `details`: slot start time | REQ-HANDOFF-15.1, 15.3, 20.5, 20.11 |

Not stored transitions, evaluated at the point of use: login lockout (section 3.4), session expiry (stage 1), holiday staleness (section 7.5).

Algorithm (double-checked, per object):

1. Read candidates without a lock and evaluate `domain` due logic. Nothing due: return.
2. Open a new transaction and lock the row `SETTLE` (blocking).
3. Re-read the row, take a new `now`, evaluate again. If still due: update the row, write the audit entry, commit. If not: commit nothing.
4. A violation of `uq_audit_once_per_entity` is caught and treated as "already settled".

Where it runs first:

| Routes | Schedule settle | Offer settle |
| --- | --- | --- |
| S1 | all `PUBLISHED` and `LOCKED` schedules that are due | - |
| S3 to S14 | the schedule of the path | - |
| H1 | the schedule of the slot | offers of the slot |
| H2 to H6 | - | all due offers that the response could contain (REQ-HANDOFF-15.3) |
| H7 to H10 | the schedule of the offer | the offer |
| T1 to T3 | the schedule of the requested week | - |
| U1 | all `PUBLISHED` and `LOCKED` schedules that are due (`settle_due_schedules`) | all due offers (`settle_all_due_offers`) |
| Assignment, publish, override flows | the schedule | the offer of the slot |

The MCP diagnostic tools call the same pure `domain/` function with the read-only repositories and use the due state without saving it (section 7.2). Implements: REQ-SCHED-05.6 to 05.9, REQ-HANDOFF-15.7, REQ-HOL-09.6, NFR-REL-03.4.

```mermaid
sequenceDiagram
    autonumber
    participant E as Eligible coworker
    participant API as Backend
    participant DB as PostgreSQL
    Note over E,DB: Claim at the exact start time S of the shift
    E->>API: POST /handoff-offers/{id}/claim at S
    API->>DB: read offer and slot start (no lock)
    API->>API: due check, start_time less than or equal to now
    API->>DB: BEGIN, SELECT offer FOR UPDATE (settle)
    API->>DB: UPDATE status EXPIRED, INSERT audit HANDOFF_EXPIRED (SYSTEM), COMMIT
    API->>DB: BEGIN main transaction, lock offer NOWAIT, state check
    API-->>E: 409 CONFLICT (offer is EXPIRED and stays EXPIRED)
```

## Data Models

### 5.1 Entity-relationship diagram

```mermaid
erDiagram
    USERS ||--o{ USER_JOB_ROLES : holds
    JOB_ROLES ||--o{ USER_JOB_ROLES : qualifies
    WEEKLY_SCHEDULES ||--o{ SHIFT_SLOTS : contains
    JOB_ROLES ||--o{ SHIFT_SLOTS : required_by
    USERS |o--o{ SHIFT_SLOTS : assigned_to
    SHIFT_SLOTS ||--o{ AVAILABILITY_SUBMISSIONS : receives
    USERS ||--o{ AVAILABILITY_SUBMISSIONS : submits
    SHIFT_SLOTS ||--o{ HANDOFF_OFFERS : subject_of
    USERS ||--o{ HANDOFF_OFFERS : offers
    USERS |o--o{ HANDOFF_OFFERS : claims
    USERS |o--o{ HANDOFF_OFFERS : reviews
    USERS |o--o{ SCHEDULING_POLICY : updates
    USERS |o--o{ AUDIT_LOG_ENTRIES : acts
    USERS ||--o{ FAILED_LOGINS : fails
    WEEKLY_SCHEDULES ||--o{ PUBLICATION_OVERRIDE_EMPLOYEES : overridden_in
    USERS ||--o{ PUBLICATION_OVERRIDE_EMPLOYEES : named_in

    USERS {
        uuid id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar system_role
        boolean is_active
        timestamptz locked_until
    }
    FAILED_LOGINS {
        uuid id PK
        uuid user_id FK
        timestamptz attempted_at
    }
    JOB_ROLES {
        uuid id PK
        varchar name UK
        boolean is_active
    }
    USER_JOB_ROLES {
        uuid user_id PK
        uuid job_role_id PK
    }
    SCHEDULING_POLICY {
        uuid id PK
        smallint min_rest_hours
        smallint weekly_hour_cap
        smallint lock_offset_hours
        timestamptz updated_at
        uuid updated_by FK
    }
    WEEKLY_SCHEDULES {
        uuid id PK
        date week_start_date UK
        varchar status
        timestamptz published_at
        smallint weekly_hour_cap_at_publish
    }
    SHIFT_SLOTS {
        uuid id PK
        uuid weekly_schedule_id FK
        timestamptz start_time
        timestamptz end_time
        uuid required_job_role_id FK
        uuid assigned_employee_id FK
        boolean assigned_via_override
    }
    AVAILABILITY_SUBMISSIONS {
        uuid id PK
        uuid shift_slot_id FK
        uuid employee_id FK
        boolean is_available
        timestamptz submitted_at
    }
    HANDOFF_OFFERS {
        uuid id PK
        uuid shift_slot_id FK
        uuid offering_employee_id FK
        uuid claimant_id FK
        uuid reviewed_by_id FK
        varchar status
        timestamptz created_at
        timestamptz resolved_at
        varchar rejection_reason
        varchar cancellation_source
    }
    PUBLIC_HOLIDAYS {
        uuid id PK
        date holiday_date UK
        varchar name
        timestamptz fetched_at
    }
    HOLIDAY_RETRIEVALS {
        smallint calendar_year PK
        timestamptz last_attempt_at
        boolean last_attempt_succeeded
        timestamptz last_success_at
    }
    AUDIT_LOG_ENTRIES {
        uuid id PK
        bigint seq UK
        timestamptz timestamp_utc
        varchar actor_type
        uuid actor_user_id FK
        varchar action
        varchar entity_type
        uuid entity_id
        jsonb details
    }
    PUBLICATION_OVERRIDE_EMPLOYEES {
        uuid weekly_schedule_id PK
        uuid employee_id PK
    }
```

`PUBLIC_HOLIDAYS` and `HOLIDAY_RETRIEVALS` are linked by the calendar year of `holiday_date` and have no foreign key (a year can have a retrieval row and no holiday rows). `AUDIT_LOG_ENTRIES.entity_id` has no foreign key because it points to one of four tables.

### 5.2 Conventions

- Primary keys are `uuid` values generated by the application (`uuid.uuid4()`).
- Timestamps are `timestamptz` and hold UTC instants. `date` columns hold local calendar dates in the business time zone (`week_start_date`, `holiday_date`).
- Enumerations are `varchar` with a `CHECK` constraint listing the values (no PostgreSQL enum types, so a new value is a simple migration).
- Names follow the SQLAlchemy `naming_convention`: `pk_<table>`, `fk_<table>_<column>_<referred_table>`, `uq_<table>_<name>`, `ck_<table>_<name>`, `ix_<table>_<columns>`.
- Foreign keys use `ON DELETE RESTRICT`, except `availability_submissions.shift_slot_id` (`CASCADE`, REQ-SCHED-02.9) and `failed_logins.user_id` (`RESTRICT`, rows are deleted explicitly). Users, schedules, offers and audit entries are never deleted.
- Table names are plural `snake_case` (`structure.md`).

### 5.3 Tables

Owner column: the feature spec that owns the table, writes it and defines its behavior.

**`users`** (owner `auth-and-roles`; `NFR-PRIV-01`, `REQ-AUTH-01`, `REQ-AUTH-09`, `REQ-AUTH-03`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `full_name` | `varchar(120)` | no | `CHECK (btrim(full_name) <> '')`. The Display Name. |
| `email` | `varchar(254)` | no | `CHECK (email = lower(btrim(email)))`, `uq_users_email`. The work email, used as Login Identifier (REQ-AUTH-01.7). Synthetic `@example.com` only (NFR-PRIV-04.1). |
| `password_hash` | `varchar(255)` | no | Argon2id encoded hash. Never in a DTO, log or MCP result. |
| `system_role` | `varchar(16)` | no | `CHECK IN ('EMPLOYEE','SHIFT_MANAGER','HR_ADMIN')`. Exactly one role (REQ-AUTH-11.8). |
| `is_active` | `boolean` | no | default `true`. Soft deactivation only. |
| `locked_until` | `timestamptz` | yes | Set by the 5th failed login; ignored once `now >= locked_until`. |

**`failed_logins`** (owner `auth-and-roles`; `REQ-AUTH-03`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `user_id` | `uuid` | no | FK `users`. Index `ix_failed_logins_user_id_attempted_at` on `(user_id, attempted_at)`. |
| `attempted_at` | `timestamptz` | no | Time of the failed attempt (injectable clock). Rows older than 15 minutes are deleted at the next failure of that User; all rows are deleted at a successful login. |

**`job_roles`** (owner `rule-engine`; `REQ-RULE-10`, `REQ-RULE-11`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `name` | `varchar(80)` | no | `CHECK (btrim(name) <> '')`, `uq_job_roles_name_lower` on `lower(name)`. |
| `is_active` | `boolean` | no | default `true`. |

**`user_job_roles`** (Qualification; owner `rule-engine`; `REQ-RULE-12`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `user_id` | `uuid` | no | PK part, FK `users`. That the User is an Employee is checked in the service (REQ-RULE-12.5). |
| `job_role_id` | `uuid` | no | PK part, FK `job_roles`. Index `ix_user_job_roles_job_role_id`. |

**`scheduling_policy`** (owner `rule-engine`; `REQ-RULE-07` to `REQ-RULE-09`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK; `uq_scheduling_policy_singleton`. |
| `min_rest_hours` | `smallint` | no | `CHECK (min_rest_hours BETWEEN 0 AND 24)` |
| `weekly_hour_cap` | `smallint` | no | `CHECK (weekly_hour_cap BETWEEN 1 AND 80)` |
| `lock_offset_hours` | `smallint` | no | `CHECK (lock_offset_hours BETWEEN 0 AND 168)` |
| `updated_at` | `timestamptz` | no | Injectable clock. |
| `updated_by` | `uuid` | yes | FK `users`; null for the seed row. |

**`weekly_schedules`** (owner `weekly-schedule`; `REQ-SCHED-01`, `REQ-SCHED-04`, `REQ-SCHED-11`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `week_start_date` | `date` | no | `uq_weekly_schedules_week_start_date`; `CHECK (extract(dow from week_start_date) = 0)` (Sunday). |
| `status` | `varchar(24)` | no | `CHECK IN ('DRAFT','OPEN_FOR_AVAILABILITY','PUBLISHED','LOCKED','COMPLETED')`. Index `ix_weekly_schedules_status`. |
| `published_at` | `timestamptz` | yes | Set at publication. |
| `weekly_hour_cap_at_publish` | `smallint` | yes | `CHECK`: both this column and `published_at` are null in `DRAFT` and `OPEN_FOR_AVAILABILITY` and both are set in `PUBLISHED`, `LOCKED`, `COMPLETED` (REQ-SCHED-11.3); value between 1 and 80. |

The lock deadline is not stored (REQ-SCHED-05.9).

**`shift_slots`** (owner `weekly-schedule`; `REQ-SCHED-02`, `REQ-SCHED-03`, `REQ-SCHED-09`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `weekly_schedule_id` | `uuid` | no | FK `weekly_schedules`. Index `ix_shift_slots_weekly_schedule_id_start_time`. That `start_time` lies in the Work Week is checked in the service (REQ-SCHED-03.8). |
| `start_time` | `timestamptz` | no | UTC. |
| `end_time` | `timestamptz` | no | `CHECK (end_time > start_time)`, `CHECK (end_time - start_time <= interval '24 hours')`. |
| `required_job_role_id` | `uuid` | no | FK `job_roles`. Index `ix_shift_slots_required_job_role_id_start_time`. |
| `assigned_employee_id` | `uuid` | yes | FK `users`. At most one Employee per slot by design (REQ-SCHED-03.4). Partial index `ix_shift_slots_assigned_employee_id_start_time` `WHERE assigned_employee_id IS NOT NULL` serves rules R2 to R4 and the hours summary. |
| `assigned_via_override` | `boolean` | no | default `false`; `CHECK (NOT assigned_via_override OR assigned_employee_id IS NOT NULL)`. True while the current assignment was saved through an accepted Emergency Override; set to false by every other assignment change (REQ-REPORT-06.1, 06.4, 06.8). |

The Holiday Shift flag is not stored: it is computed at read time from `public_holidays` and the local start date (REQ-HOL-04.6).

**`availability_submissions`** (owner `weekly-schedule`; `REQ-SCHED-07`, `REQ-SCHED-08`, `REQ-SCHED-17`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `shift_slot_id` | `uuid` | no | FK `shift_slots` `ON DELETE CASCADE`; index `ix_availability_submissions_shift_slot_id`. |
| `employee_id` | `uuid` | no | FK `users`. `uq_availability_submissions_employee_slot` on `(employee_id, shift_slot_id)`. |
| `is_available` | `boolean` | no | `true` is `AVAILABLE`, `false` is `UNAVAILABLE`. |
| `submitted_at` | `timestamptz` | no | Injectable clock; updated by the upsert. |

**`handoff_offers`** (owner `shift-handoffs`; `REQ-HANDOFF-01` to `REQ-HANDOFF-22`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `shift_slot_id` | `uuid` | no | FK `shift_slots`. `uq_handoff_offers_active_slot` (partial, section 4.3). |
| `offering_employee_id` | `uuid` | no | FK `users`; index `ix_handoff_offers_offering_employee_id`. |
| `claimant_id` | `uuid` | yes | FK `users`; index `ix_handoff_offers_claimant_id`. `CHECK (claimant_id IS NULL OR claimant_id <> offering_employee_id)`; `CHECK (status <> 'OPEN' OR claimant_id IS NULL)`; `CHECK (status NOT IN ('CLAIMED','APPROVED','REJECTED') OR claimant_id IS NOT NULL)`. |
| `reviewed_by_id` | `uuid` | yes | FK `users`; the Shift Manager who approved or rejected. |
| `status` | `varchar(10)` | no | `CHECK IN ('OPEN','CLAIMED','APPROVED','REJECTED','CANCELLED','EXPIRED')`. Index `ix_handoff_offers_status`. |
| `created_at` | `timestamptz` | no | |
| `resolved_at` | `timestamptz` | yes | Set when the offer reaches a terminal state. |
| `rejection_reason` | `varchar(500)` | yes | `CHECK (rejection_reason IS NULL OR status = 'REJECTED')`. Trimmed; empty becomes null (REQ-HANDOFF-12.4). |
| `cancellation_source` | `varchar(8)` | yes | `CHECK IN ('EMPLOYEE','SYSTEM')`; `CHECK ((status = 'CANCELLED') = (cancellation_source IS NOT NULL))` (REQ-HANDOFF-18.10). |

**`public_holidays`** (owner `public-holidays`; `REQ-HOL-03`, `REQ-HOL-04`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK |
| `holiday_date` | `date` | no | `uq_public_holidays_date`. |
| `name` | `varchar(200)` | no | English name from the provider, validated. |
| `fetched_at` | `timestamptz` | no | Time of the successful retrieval that stored the row. |

**`holiday_retrievals`** (owner `public-holidays`; `REQ-HOL-05`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `calendar_year` | `smallint` | no | PK; `CHECK (calendar_year BETWEEN 2000 AND 2100)`. |
| `last_attempt_at` | `timestamptz` | no | Time of the latest Retrieval Attempt. |
| `last_attempt_succeeded` | `boolean` | no | Outcome of the latest attempt. |
| `last_success_at` | `timestamptz` | yes | Time of the latest successful attempt; null if none. A year with zero holidays still has a success time (REQ-HOL-03.6). |

**`audit_log_entries`** (owner `audit-log`; `REQ-AUDIT-01` to `REQ-AUDIT-06`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `id` | `uuid` | no | PK. The Entry ID. |
| `seq` | `bigint` | no | `GENERATED ALWAYS AS IDENTITY`, `UNIQUE`. Creation order, used as the tie-break of the Audit View (REQ-AUDIT-11.14: for equal `timestamp_utc`, the entry created last comes first). |
| `timestamp_utc` | `timestamptz` | no | Injectable clock. |
| `actor_type` | `varchar(6)` | no | `CHECK IN ('USER','SYSTEM')`. |
| `actor_user_id` | `uuid` | yes | FK `users`. `CHECK ((actor_type = 'USER') = (actor_user_id IS NOT NULL))`. User ID only (REQ-AUDIT-06.1). |
| `action` | `varchar(32)` | no | `CHECK IN` the nine Action Names of REQ-AUDIT-02. |
| `entity_type` | `varchar(20)` | no | `CHECK IN ('WEEKLY_SCHEDULE','SHIFT_SLOT','HANDOFF_OFFER','SCHEDULING_POLICY')`. |
| `entity_id` | `uuid` | no | ID of the changed object. |
| `details` | `jsonb` | no | Structured metadata validated by a Pydantic model per action (`schemas/audit_details.py`, `extra="forbid"`). User IDs only. |

Indexes: `ix_audit_log_entries_timestamp_utc_seq` on `(timestamp_utc DESC, seq DESC)`, `ix_audit_log_entries_action_timestamp_utc` on `(action, timestamp_utc DESC)`, `ix_audit_log_entries_entity_type_timestamp_utc` on `(entity_type, timestamp_utc DESC)`, `uq_audit_once_per_entity` (section 4.3). Interpretation recorded here: "Entry ID with the newest entry first" (REQ-AUDIT-11.14) is implemented as `seq DESC`, because a random UUID has no creation order.

**`publication_override_employees`** (owner `emergency-override`; read by `hours-summary`; `REQ-REPORT-06.7`, `REQ-OVER-08.1`)

| Column | Type | Null | Constraints and notes |
| --- | --- | --- | --- |
| `weekly_schedule_id` | `uuid` | no | PK part, FK `weekly_schedules`. |
| `employee_id` | `uuid` | no | PK part, FK `users`. An Employee named in a Violation that an accepted publication override overrode. The Override Indicator applies only while the Employee still holds a Counted Shift Slot (REQ-REPORT-06.8). |

### 5.4 Consistency with `docs/diagrams/domain-class.puml`

All eight classes and three enumerations of the diagram exist with the same names and fields (`User`, `JobRole`, `WeeklySchedule`, `ShiftSlot`, `AvailabilitySubmission`, `HandoffOffer`, `SchedulingPolicy`, `PublicHoliday`, `AuditLogEntry`). The diagram's relationship `User - JobRole` is `user_job_roles`; "currently assigned to" is `shift_slots.assigned_employee_id`; "offered by", "claimed by" and "reviewed by" are the three user columns of `handoff_offers`; "actor (null if SYSTEM)" is `actor_user_id` with `actor_type`. The lock deadline stays computed.

Additions that requirements need and the diagram does not show:

| Addition | Reason |
| --- | --- |
| `users.password_hash`, `users.locked_until`, table `failed_logins` | Login and lockout (REQ-AUTH-01, REQ-AUTH-03). |
| `shift_slots.assigned_via_override`, table `publication_override_employees` | Override Indicator of the hours summary (REQ-REPORT-06). |
| `handoff_offers.cancellation_source` | Employee or SYSTEM cancellation shown to participants (REQ-HANDOFF-18.10). |
| Table `holiday_retrievals` | Holiday retrieval status per calendar year, staleness and no-data warning (REQ-HOL-05). |
| `audit_log_entries.seq` | Deterministic order of entries with equal timestamps (REQ-AUDIT-11.14). |
| `scheduling_policy.updated_by` | Already in the diagram as a relationship. |

`domain-class.puml` was updated with these additions after the team decision on Q-08 (design v1.1).

### 5.5 Column allowlist (NFR-PRIV-01)

The schema test reads this JSON block from this file, compares it with `information_schema.columns` of the migrated test database, and fails for any table or column that is not listed (NFR-PRIV-01.3). The block is the allowed list of NFR-PRIV-01 and closes platform open question 7. A migration that adds a column must add it here in the same change, with a new version and change log line.

```json allowlist
{
  "users": ["id", "full_name", "email", "password_hash", "system_role", "is_active", "locked_until"],
  "failed_logins": ["id", "user_id", "attempted_at"],
  "job_roles": ["id", "name", "is_active"],
  "user_job_roles": ["user_id", "job_role_id"],
  "scheduling_policy": ["id", "min_rest_hours", "weekly_hour_cap", "lock_offset_hours", "updated_at", "updated_by"],
  "weekly_schedules": ["id", "week_start_date", "status", "published_at", "weekly_hour_cap_at_publish"],
  "shift_slots": ["id", "weekly_schedule_id", "start_time", "end_time", "required_job_role_id", "assigned_employee_id", "assigned_via_override"],
  "availability_submissions": ["id", "shift_slot_id", "employee_id", "is_available", "submitted_at"],
  "handoff_offers": ["id", "shift_slot_id", "offering_employee_id", "claimant_id", "reviewed_by_id", "status", "created_at", "resolved_at", "rejection_reason", "cancellation_source"],
  "public_holidays": ["id", "holiday_date", "name", "fetched_at"],
  "holiday_retrievals": ["calendar_year", "last_attempt_at", "last_attempt_succeeded", "last_success_at"],
  "audit_log_entries": ["id", "seq", "timestamp_utc", "actor_type", "actor_user_id", "action", "entity_type", "entity_id", "details"],
  "publication_override_employees": ["weekly_schedule_id", "employee_id"],
  "alembic_version": ["version_num"]
}
```

The `users` table holds the name, the work email, the password hash, the System Role (Job Roles are in `user_job_roles`), the `is_active` flag and technical fields only. No table or column exists for payroll, bank details, national ID, personal phone or GPS data (NFR-PRIV-01.1, 01.2).

### 5.6 Database users and grants

Three roles exist. Roles are created by the database init script on the first start of the `db` container (section 9.4); grants are applied by an Alembic migration run as the owner role, and every migration that creates a table grants explicitly (no default privileges).

| Role | Env variables | Attributes | Used by |
| --- | --- | --- | --- |
| Owner | `DB_OWNER_USER`, `DB_OWNER_PASSWORD` | Owns `shiftflow_db`, `shiftflow_test` and all tables. Runs Alembic. | Migration step only (`MIGRATION_DATABASE_URL`). Never used by a running server. |
| Application user | `POSTGRES_USER`, `POSTGRES_PASSWORD` | `LOGIN`, not superuser, not owner, no `CREATE` on the schema. | Backend (`DATABASE_URL`). |
| MCP read-only user | `MCP_DB_USER`, `MCP_DB_PASSWORD` | `LOGIN`, `ALTER ROLE ... SET default_transaction_read_only = on`, `SELECT` only. The MCP engine also sets `default_transaction_read_only=on` in its connection options. | MCP server (`MCP_DATABASE_URL`). |

Privilege matrix (`S` select, `I` insert, `U` update, `D` delete; `-` none):

| Table | Application user | MCP read-only user |
| --- | --- | --- |
| `users` | S, I, U | - |
| `failed_logins` | S, I, D | - |
| `job_roles` | S, I, U | S |
| `user_job_roles` | S, I, D | S |
| `scheduling_policy` | S, I, U | S |
| `weekly_schedules` | S, I, U | S |
| `shift_slots` | S, I, U, D | S |
| `availability_submissions` | S, I, U | - |
| `handoff_offers` | S, I, U | - |
| `public_holidays` | S, I, U, D | - |
| `holiday_retrievals` | S, I, U | - |
| `audit_log_entries` | **S, I only** (no `UPDATE`, `DELETE`, `TRUNCATE`) | - |
| `publication_override_employees` | S, I | - |
| `alembic_version` | - | - |

Notes: `USAGE` on the identity sequence of `audit_log_entries.seq` is granted to the application user if the privilege test shows that it is needed. `PUBLIC` has no privilege on the schema or the tables. The MCP user has no access to `users`, so it can never read a name, an email or a password hash, which is stricter than "non-PII tables" (`security-policies.md`). The cascade delete of availability rows runs with the owner's rights. Table cleanup between integration tests uses the owner role.

Tests: a grants test compares `information_schema.role_table_grants` with this matrix in both directions (catches a forgotten or an extra grant); a test connects as the application user and checks that `UPDATE` and `DELETE` on an existing audit entry fail with a permission error and leave it unchanged (NFR-AUD-03.4); a test connects as the MCP user and checks that every `INSERT`, `UPDATE`, `DELETE` and every `SELECT` on `users` fails (NFR-SEC-01.8, REQ-HOL-09.5).

Implements: NFR-AUD-03.3, NFR-AUD-03.4, NFR-SEC-01.8, REQ-HOL-09.5, ADR-006.

### 5.7 Seed data

The seed loader in `backend/seeds/` is the only source of initial and demonstration data (NFR-PRIV-04.2). It runs automatically when the `users` table is empty (section 9.4) and loads: the default Scheduling Policy row (rest 8, cap 42, lock offset 24), three Job Roles (for example Barista, Cashier, Shift Lead), one HR Admin, two Shift Managers, eight Employees with Qualifications, all with `@example.com` addresses and synthetic names (NFR-PRIV-04.1). The password of every seeded account is read from `SEED_ACCOUNT_PASSWORD` and hashed at load time, so no password is stored in the repository. Demonstration schedules for future weeks are created through the same services as the API (so invariants hold), with a seeded Shift Manager as actor.

`python -m seeds.reference_dataset` creates the Reference Dataset of NFR-PERF-01 (30 Employees, one Weekly Schedule with 200 Shift Slots) in the two variants (no Violation, Violations of all four rule codes). It is not run on start.

## API Conventions

### 6.1 Conventions

| Topic | Decision | Implements |
| --- | --- | --- |
| Base path and version | All routes are under `/api/v1`. | `structure.md` |
| Paths | Plural nouns in `kebab-case`; action sub-resources for state transitions (`/publish`, `/claim`). A path ID that is not a valid UUID is treated like an unknown ID (`404 NOT_FOUND`). A nested ID that does not belong to its parent (a slot under another schedule) gives `404`. | REQ-SCHED-08.9, 17.5 |
| Format | `application/json`. Field names are `snake_case`. Enumerations are the upper-case names of the domain (`PUBLISHED`, `R3_MIN_REST`). Every field of a DTO is always present; an absent value is `null`. One exception: `ViolationRead` omits `measured_hours` and `limit_hours` for `R1_ROLE_MATCH` and `R2_NO_OVERLAP`, as `structure.md` ("Rule violation details") requires. | REQ-RULE-06.3 |
| Identifiers | UUID in canonical lower-case text. The client never supplies the acting user or role (REQ-AUTH-11.5, 11.6): `/auth/me`, `/handoff-offers/mine`, `/hours-summaries/me` use the session. | REQ-AUTH-11 |
| Timestamps | Output: ISO 8601 in UTC with `Z`, whole seconds, for example `2026-12-13T05:00:00Z`. Input: ISO 8601 with `Z` or an offset, converted to UTC; a value without offset gives `422`. | REQ-SCHED-03.7, NFR-REL-03 |
| Dates | `YYYY-MM-DD`, local calendar dates of the business time zone (`week_start_date`, `week_start`, holiday dates, audit date range). | REQ-SCHED-01.6, REQ-AUDIT-10.12 |
| Hours | JSON numbers rounded to 2 decimals (half up). Comparisons use exact seconds before rounding. | REQ-RULE-06.5, REQ-REPORT-04.9 |
| Input strictness | Pydantic v2 strict mode, `extra="forbid"`, string fields trimmed where a requirement says so. Unknown fields and unknown query parameters give `422 VALIDATION_ERROR`. | REQ-OVER-02.6, REQ-RULE-07.5 |
| Pagination | Query `page` (whole number, minimum 1, default 1) and `page_size` (whole number 1 to 200, default 50). Response `{"items": [...], "page": 1, "page_size": 50, "total_count": 123}`. A page after the last gives `200` with `items: []` and the unchanged `total_count`. Invalid values give `422`. Lists that are bounded by the team size are not paged and return `{"items": [...]}`. | REQ-AUDIT-11 |
| Success codes | `200` for reads, updates and actions; `201` for creation of a resource; `204` for logout and `DELETE`. | REQ-AUTH-07.1 |
| Error body | `{"detail": {"code", "message"}}` plus `violations` (for `RULE_VIOLATION` and `OVERRIDE_MISMATCH`) or `fields` (for `VALIDATION_ERROR`), section 3.6. | `structure.md` |
| HTTP status use | `401` no valid session; `403` role, CSRF or visibility scope; `404` missing object; `405` operation not offered; `409` state, uniqueness or concurrency; `422` input or rule violation; `500` unexpected. Order: section 3.1. | `structure.md` |
| Caching | Responses carry `Cache-Control: no-store`. | NFR-PRIV-05 |
| Documentation | FastAPI generates the OpenAPI document; the Route Inventory test reads it. | NFR-SEC-01 |

### 6.2 Shared response shapes (closes feature open questions at platform level)

- **Assignment result** (route S7; closes `weekly-schedule` open question 14): `{"shift_slot": <ShiftSlotStaffRead>, "validation_findings": [<Violation>], "availability_warnings": [{"code": "EMPLOYEE_MARKED_UNAVAILABLE", "employee_id": "...", "shift_slot_id": "..."}], "override_applied": false, "overridden_rule_codes": []}`. The publication result (S9) and the approval result (H8) carry the same two fields; `overridden_rule_codes` is empty unless `override_applied` is `true` (emergency-override design 6).. The two lists are separate fields (REQ-SCHED-09.11). `validation_findings` is filled in `DRAFT` and `OPEN_FOR_AVAILABILITY` and is empty after a successful `PUBLISHED` or `LOCKED` change (a blocked change is a `422 RULE_VIOLATION`).
- **Whole-schedule validation** (route S10): `{"weekly_schedule_id": "...", "validation_findings": [<Violation>]}`. `Violation` is the object of `structure.md`.
- **Holiday data** (closes the payload question of `public-holidays` open question 14, details stay in its design): every Shift Slot DTO of every audience has `is_holiday_shift` (boolean). Schedule detail responses for Shift Manager and HR Admin only have `holiday_status`: a list with one object per covered calendar year, `{"calendar_year": 2026, "status": "FRESH" | "STALE" | "NO_DATA", "last_success_at": "..." | null}`. The Staleness Indicator is a `STALE` entry and the No-Data Warning is a `NO_DATA` entry; the Employee DTO has no such field (REQ-HOL-05.12). The refresh route returns `{"calendar_year": 2026, "outcome": "SUCCEEDED" | "FAILED", "holiday_status": {<one entry>}}` with `200` for both outcomes (REQ-HOL-02.3).
- **Audit view** (route U1; closes the platform part of `audit-log` open question 11): query `from`, `to` (dates), `action`, `entity_type`, `page`, `page_size`; response is a paged list; each item carries `id`, `timestamp_utc`, `actor` (`{"type": "USER" | "SYSTEM", "user_id": ..., "display_name": ...}`), `action`, `entity` (`{"type", "id"}`) and `details` with user IDs next to resolved display names. Field details belong to the `audit-log` design.
- **Hours summary** (routes T1 to T3; closes the platform part of `hours-summary` open question 11): query `week_start` (date, Sunday). Responses carry Employee Rows; field details belong to the `hours-summary` design.

### 6.3 Emergency Override request shape (closes `emergency-override` open question 14)

Three routes accept an optional `override` object in the JSON body: publish (S9), assignment (S7) and approval (H8).

```json
{"override": {"confirmed": true, "justification": "Cook is ill, shift must be covered", "rule_codes": ["R3_MIN_REST"]}}
```

| Rule | Decision | Implements |
| --- | --- | --- |
| Recognition | A non-null `override` value is an Override Request even if the object is empty or has one field. `null` or absence means no override. | REQ-OVER-13.1, 13.5 |
| Completeness | `confirmed` (boolean `true`), `justification` (string) and `rule_codes` (list of strings, may be empty) are all required. A missing field gives `422 VALIDATION_ERROR` and the action is not carried out as a normal action. | REQ-OVER-04, 05, 13.2 to 13.4 |
| Justification | Trimmed; 1 to 500 characters after trimming; the trimmed text is stored. | REQ-OVER-05.2 to 05.6 |
| Rule codes | Compared as a set with the current violations; duplicates count once; a value outside `R1_ROLE_MATCH` to `R4_WEEKLY_CAP` gives `422`. | REQ-OVER-06 |
| Other routes | The field `override` is unknown there, so strict input gives `422 VALIDATION_ERROR`. | REQ-OVER-02.6 |
| Approver | Never in the body; taken from the session. | REQ-OVER-01.5 |
| Result | The success body of the three routes has `override_applied` (`true` when an `EMERGENCY_OVERRIDE` entry was written; `false` when the action ran as a normal action under REQ-OVER-06.12). | REQ-OVER-09, 06.12 |

The assignment body is `{"employee_id": "<uuid>" | null, "override": {...}}`; `null` removes the Employee (REQ-SCHED-09.8, REQ-OVER-09.12).

### 6.4 Endpoint index

All paths start with `/api/v1`. Roles: E = Employee, SM = Shift Manager, HR = HR Admin. "Audit" is the audit classification of state-changing routes (section 6.5). Request and response schemas are defined in the feature designs.

| ID | Method and path | Roles | Owner | Purpose | Audit | Implements |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | `GET /health` | public | auth-and-roles | Liveness and database check | - | REQ-AUTH-10.1, NFR-REL-04.2 |
| A2 | `POST /auth/login` | public | auth-and-roles | Log in, set cookies | not audited | REQ-AUTH-01 to 04, 05.6 |
| A3 | `POST /auth/logout` | E, SM, HR | auth-and-roles | Clear cookies | not audited | REQ-AUTH-07 |
| A4 | `GET /auth/me` | E, SM, HR | auth-and-roles | Current user | - | REQ-AUTH-08 |
| R1 | `GET /scheduling-policy` | SM, HR | rule-engine | Read policy (read-only for SM) | - | REQ-RULE-07.1, 08.3, 08.4 |
| R2 | `PUT /scheduling-policy` | HR | rule-engine | Replace all three values | audited | REQ-RULE-07, 08, 09 |
| R3 | `GET /job-roles` | SM, HR | rule-engine | Job Role catalogue | - | REQ-RULE-10.5 |
| R4 | `POST /job-roles` | HR | rule-engine | Create Job Role | not audited | REQ-RULE-10.1, 10.2, 10.8 |
| R5 | `PATCH /job-roles/{job_role_id}` | HR | rule-engine | Rename | not audited | REQ-RULE-10.6, 10.8, 10.9 |
| R6 | `POST /job-roles/{job_role_id}/deactivate` | HR | rule-engine | Deactivate (guarded) | not audited | REQ-RULE-11 |
| R7 | `POST /job-roles/{job_role_id}/reactivate` | HR | rule-engine | Reactivate | not audited | REQ-RULE-10.10 |
| R8 | `GET /employees` | SM, HR | rule-engine | Employee list with Job Roles, no email (assignment picker, qualification editor) | - | REQ-RULE-12.10, REQ-SCHED-09 |
| R9 | `GET /users/{user_id}/qualifications` | E (own only), SM, HR | rule-engine | Qualifications of one user | - | REQ-RULE-12.9 to 12.11 |
| R10 | `POST /users/{user_id}/qualifications` | HR | rule-engine | Add Qualification | not audited | REQ-RULE-12.1, 12.3 to 12.5, 12.7 |
| R11 | `DELETE /users/{user_id}/qualifications/{job_role_id}` | HR | rule-engine | Remove Qualification | not audited | REQ-RULE-12.2, 12.6 |
| S1 | `GET /weekly-schedules` | E, SM, HR | weekly-schedule | List (paged; Employees see no `DRAFT`) | - | REQ-SCHED-14 |
| S2 | `POST /weekly-schedules` | SM | weekly-schedule | Create (also starts holiday retrieval) | not audited | REQ-SCHED-01, REQ-HOL-01 |
| S3 | `GET /weekly-schedules/{schedule_id}` | E, SM, HR | weekly-schedule | Detail with slots by audience, holiday flags, `holiday_status` (SM, HR) | - | REQ-SCHED-14, 11.4, REQ-HOL-04, 05 |
| S4 | `POST /weekly-schedules/{schedule_id}/shift-slots` | SM | weekly-schedule | Add Shift Slot | not audited | REQ-SCHED-02, 03 |
| S5 | `PATCH /weekly-schedules/{schedule_id}/shift-slots/{slot_id}` | SM | weekly-schedule | Edit Shift Slot | not audited | REQ-SCHED-02, 03 |
| S6 | `DELETE /weekly-schedules/{schedule_id}/shift-slots/{slot_id}` | SM | weekly-schedule | Delete Shift Slot | not audited | REQ-SCHED-02.3, 02.9 |
| S7 | `PUT /weekly-schedules/{schedule_id}/shift-slots/{slot_id}/assignment` | SM | weekly-schedule (override: emergency-override) | Assign, reassign, unassign, with optional override | conditional | REQ-SCHED-06, 09, 12, REQ-OVER-02.2, 02.3, 11 |
| S8 | `POST /weekly-schedules/{schedule_id}/open-availability` | SM | weekly-schedule | Open Window Action | not audited | REQ-SCHED-04 |
| S9 | `POST /weekly-schedules/{schedule_id}/publish` | SM | weekly-schedule (override: emergency-override) | Publish, optional override | audited | REQ-SCHED-04, 10, 11, 15, REQ-OVER-02.1, 08.1 |
| S10 | `GET /weekly-schedules/{schedule_id}/validation` | SM, HR | weekly-schedule (engine: rule-engine) | Whole-schedule validation | - | REQ-SCHED-09.4, 09.17, REQ-RULE-05.2, NFR-PERF-01 |
| S11 | `GET /weekly-schedules/{schedule_id}/staffing-gaps` | SM, HR | weekly-schedule | Staffing Gaps | - | REQ-SCHED-13 |
| S12 | `GET /weekly-schedules/{schedule_id}/availability` | E | weekly-schedule | Own availability view | - | REQ-SCHED-07 |
| S13 | `PUT /weekly-schedules/{schedule_id}/shift-slots/{slot_id}/availability` | E | weekly-schedule | Submit or replace own mark | not audited | REQ-SCHED-08 |
| S14 | `GET /weekly-schedules/{schedule_id}/shift-slots/{slot_id}/availability-submissions` | SM, HR | weekly-schedule | Marks per qualified Employee | - | REQ-SCHED-17 |
| H1 | `POST /handoff-offers` | E | shift-handoffs | Offer an own future shift (body `shift_slot_id`) | not audited | REQ-HANDOFF-01 to 03 |
| H2 | `GET /handoff-offers` | SM, HR | shift-handoffs | All offers (paged, filters `status`, `weekly_schedule_id`) | - | REQ-HANDOFF-19 |
| H3 | `GET /handoff-offers/open` | E | shift-handoffs | Open offers matching own Job Roles | - | REQ-HANDOFF-04.1 |
| H4 | `GET /handoff-offers/mine` | E | shift-handoffs | Offers I made, every state | - | REQ-HANDOFF-18.1 |
| H5 | `GET /handoff-offers/claims` | E | shift-handoffs | Offers I claimed, every state | - | REQ-HANDOFF-18.2 |
| H6 | `GET /handoff-offers/{offer_id}` | E (scope), SM, HR | shift-handoffs | One offer, DTO by audience | - | REQ-HANDOFF-04.2 to 04.5, 18, 19 |
| H7 | `POST /handoff-offers/{offer_id}/claim` | E | shift-handoffs | Atomic claim | not audited | REQ-HANDOFF-05, 06 |
| H8 | `POST /handoff-offers/{offer_id}/approve` | SM | shift-handoffs (override: emergency-override) | Approve, optional override | audited | REQ-HANDOFF-07 to 10, REQ-OVER-02.4 |
| H9 | `POST /handoff-offers/{offer_id}/reject` | SM | shift-handoffs | Reject, optional `reason` | audited | REQ-HANDOFF-11, 12 |
| H10 | `POST /handoff-offers/{offer_id}/cancel` | E | shift-handoffs | Cancel own offer | audited | REQ-HANDOFF-13 |
| P1 | `POST /public-holidays/refresh` | SM | public-holidays | Manual Refresh (body `calendar_year`) | not audited | REQ-HOL-02 |
| T1 | `GET /hours-summaries/me` | E | hours-summary | Own Employee Row | - | REQ-REPORT-07 |
| T2 | `GET /hours-summaries` | SM, HR | hours-summary | Compliance Summary | - | REQ-REPORT-08.1, 08.2 |
| T3 | `GET /hours-summaries/employees/{user_id}` | SM, HR | hours-summary | Employee Row by ID | - | REQ-REPORT-08.3, 09.4, 09.8 |
| U1 | `GET /audit-log-entries` | SM, HR | audit-log | Audit View | - | REQ-AUDIT-07 to 11 |
| U2 | `GET /audit-log-entries/{entry_id}` | E, SM, HR | audit-log | Always `405` | always 405 | REQ-AUDIT-07.7, 07.8 |
| U3 | `PUT /audit-log-entries/{entry_id}` | E, SM, HR | audit-log | Always `405` | always 405 | REQ-AUDIT-05.3, 05.5 |
| U4 | `PATCH /audit-log-entries/{entry_id}` | E, SM, HR | audit-log | Always `405` | always 405 | REQ-AUDIT-05.3, 05.5 |
| U5 | `DELETE /audit-log-entries/{entry_id}` | E, SM, HR | audit-log | Always `405` | always 405 | REQ-AUDIT-05.4, 05.5 |

Notes:

- Route registration order places static paths before parameter paths (`/handoff-offers/open` before `/handoff-offers/{offer_id}`).
- Routes U2 to U5 exist so that the authentication and CSRF checks run first and the answer is `405` for every System Role, including an Employee (REQ-AUDIT-05.5, 05.8). They have no handler logic.
- The validation scopes "assignment" and "Claimant" of REQ-RULE-05.1 and REQ-RULE-05.3 are service-level calls made by S7, S9, H8 and the override flow. They have no route of their own, which closes `rule-engine` open question 14 (only the whole-schedule scope has a route, S10).
- `GET` routes can write: they may record SYSTEM transitions through a settle step (section 4.5). Those entries are written in separate transactions and are not part of the classification below.
- The Employee list (R8) is not named by a single requirement. It follows from the visibility matrix rows "All team members" for Shift Manager and HR Admin and is needed by REQ-SCHED-09 and REQ-RULE-12. Fields: `id`, `full_name`, `is_active`, Job Roles; no email.

### 6.5 Route table for the Route Inventory test (machine-readable)

The Route Inventory test (NFR-SEC-01, NFR-AUD-01.3) compares the routes of the running application with this table in both directions: a route that is not listed, a listed route that does not exist, a different set of roles, or a state-changing route without an audit classification fails the test. `audit` values: `audited` (every success writes an entry), `conditional` (an entry only in the cases stated in the feature design), `not_audited`, `always_405`, `n/a` (not state-changing).

```json route_table
{
  "GET /api/v1/health": {"roles": "PUBLIC", "audit": "n/a"},
  "POST /api/v1/auth/login": {"roles": "PUBLIC", "audit": "not_audited"},
  "POST /api/v1/auth/logout": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "not_audited"},
  "GET /api/v1/auth/me": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/scheduling-policy": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "PUT /api/v1/scheduling-policy": {"roles": ["HR_ADMIN"], "audit": "audited"},
  "GET /api/v1/job-roles": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/job-roles": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "PATCH /api/v1/job-roles/{job_role_id}": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "POST /api/v1/job-roles/{job_role_id}/deactivate": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "POST /api/v1/job-roles/{job_role_id}/reactivate": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "GET /api/v1/employees": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/users/{user_id}/qualifications": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/users/{user_id}/qualifications": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "DELETE /api/v1/users/{user_id}/qualifications/{job_role_id}": {"roles": ["HR_ADMIN"], "audit": "not_audited"},
  "GET /api/v1/weekly-schedules": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/weekly-schedules": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "GET /api/v1/weekly-schedules/{schedule_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/weekly-schedules/{schedule_id}/shift-slots": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "PATCH /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "DELETE /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "PUT /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}/assignment": {"roles": ["SHIFT_MANAGER"], "audit": "conditional"},
  "POST /api/v1/weekly-schedules/{schedule_id}/open-availability": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "POST /api/v1/weekly-schedules/{schedule_id}/publish": {"roles": ["SHIFT_MANAGER"], "audit": "audited"},
  "GET /api/v1/weekly-schedules/{schedule_id}/validation": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/weekly-schedules/{schedule_id}/staffing-gaps": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/weekly-schedules/{schedule_id}/availability": {"roles": ["EMPLOYEE"], "audit": "n/a"},
  "PUT /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}/availability": {"roles": ["EMPLOYEE"], "audit": "not_audited"},
  "GET /api/v1/weekly-schedules/{schedule_id}/shift-slots/{slot_id}/availability-submissions": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/handoff-offers": {"roles": ["EMPLOYEE"], "audit": "not_audited"},
  "GET /api/v1/handoff-offers": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/handoff-offers/open": {"roles": ["EMPLOYEE"], "audit": "n/a"},
  "GET /api/v1/handoff-offers/mine": {"roles": ["EMPLOYEE"], "audit": "n/a"},
  "GET /api/v1/handoff-offers/claims": {"roles": ["EMPLOYEE"], "audit": "n/a"},
  "GET /api/v1/handoff-offers/{offer_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "POST /api/v1/handoff-offers/{offer_id}/claim": {"roles": ["EMPLOYEE"], "audit": "not_audited"},
  "POST /api/v1/handoff-offers/{offer_id}/approve": {"roles": ["SHIFT_MANAGER"], "audit": "audited"},
  "POST /api/v1/handoff-offers/{offer_id}/reject": {"roles": ["SHIFT_MANAGER"], "audit": "audited"},
  "POST /api/v1/handoff-offers/{offer_id}/cancel": {"roles": ["EMPLOYEE"], "audit": "audited"},
  "POST /api/v1/public-holidays/refresh": {"roles": ["SHIFT_MANAGER"], "audit": "not_audited"},
  "GET /api/v1/hours-summaries/me": {"roles": ["EMPLOYEE"], "audit": "n/a"},
  "GET /api/v1/hours-summaries": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/hours-summaries/employees/{user_id}": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/audit-log-entries": {"roles": ["SHIFT_MANAGER", "HR_ADMIN"], "audit": "n/a"},
  "GET /api/v1/audit-log-entries/{entry_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "always_405"},
  "PUT /api/v1/audit-log-entries/{entry_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "always_405"},
  "PATCH /api/v1/audit-log-entries/{entry_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "always_405"},
  "DELETE /api/v1/audit-log-entries/{entry_id}": {"roles": ["EMPLOYEE", "SHIFT_MANAGER", "HR_ADMIN"], "audit": "always_405"}
}
```

Audited and not audited, summarized (NFR-AUD-01.3): audited are R2 (`SCHEDULING_POLICY_UPDATED`), S9 (`SCHEDULE_PUBLISHED`, plus `EMERGENCY_OVERRIDE` when applied), H8 (`HANDOFF_APPROVED`, plus `EMERGENCY_OVERRIDE`), H9 (`HANDOFF_REJECTED`), H10 (`HANDOFF_CANCELLED`). Conditional is S7 (`EMERGENCY_OVERRIDE` when an override is applied; `HANDOFF_CANCELLED` with SYSTEM actor when an active offer of the slot is cancelled). All other state-changing routes write no entry: login and logout (REQ-AUTH-01.8), Job Role and Qualification changes, schedule and slot management, opening availability, availability submission (REQ-AUDIT-02.12), offer creation and claim (REQ-HANDOFF-20.10), and manual holiday refresh (REQ-HOL-02.11). Closes platform open question 10.

## MCP Integration

Implements: REQ-HOL-01 to REQ-HOL-14, NFR-SEC-01.7, NFR-SEC-01.8, NFR-SEC-03.4, NFR-REL-01, NFR-PRIV-02.3, NFR-PRIV-03.4, ADR-005. Steering: `mcp-integration.md`. Closes `public-holidays` open question 14 for tool names and inputs and outputs; the payloads for the warnings are in section 6.2.

### 7.1 Server and transport

| Item | Decision |
| --- | --- |
| Process | `python -m app.mcp_server` in the `mcp` container (same image as the backend). |
| SDK | Official MCP Python SDK, `FastMCP("shift-holiday-ops-mcp", stateless_http=True, json_response=True)`, Streamable HTTP at path `/mcp`, port 8001. No session state, so a restart or a second process needs no coordination. The exact options are fixed against the pinned SDK version when the server is built (section 12, R-03). |
| Authentication | Every HTTP request carries `Authorization: Bearer <MCP_AUTH_TOKEN>`. An ASGI middleware wraps the whole app (all paths, not only `/mcp`) and compares the SHA-256 digests of the supplied and the configured token with `hmac.compare_digest`. Missing, empty or wrong token: `401`, header `WWW-Authenticate: Bearer`, body `{"detail": {"code": "UNAUTHENTICATED", "message": "Missing or invalid token."}}`, before FastMCP sees the request, so no tool runs, no database access happens and no provider call is made (REQ-HOL-08.2 to 08.5). The server refuses to start with an empty token. |
| Database | `MCP_DATABASE_URL`, read-only role (section 5.6), engine option `default_transaction_read_only=on`. Only `repositories/` read methods are called. |
| Tools | Three, all annotated read-only (`readOnlyHint`). A call to an unknown tool is rejected by the SDK and changes nothing (REQ-HOL-09.2). |
| Logging | Tool name, outcome, duration; employee IDs only (section 3.8). |

### 7.2 Tools

All inputs are validated by strict Pydantic models before any database access or provider call (REQ-HOL-11.1, 11.2). Results are structured data defined by Pydantic models in `schemas/mcp_tools.py` (owner `public-holidays`); they contain no instruction text (REQ-HOL-11.5). Employees appear as employee IDs only (REQ-HOL-14).

| Tool | Input | Output | Error codes | Implements |
| --- | --- | --- | --- | --- |
| `get_public_holidays` | `start_date`, `end_date` (`YYYY-MM-DD`; years 2000 to 2100; at most 366 days counting both ends; start not after end) | `{"holidays": [{"date": "YYYY-MM-DD", "name": "<English name>"}]}`, only holidays inside the range, possibly empty | `VALIDATION_ERROR` (input, no provider request), `PROVIDER_ERROR` (timeout after 5 s, provider unavailable or error, invalid provider data) | REQ-HOL-10, 11 |
| `check_staffing_gaps` | `weekly_schedule_id` (UUID) | `{"weekly_schedule_id", "lifecycle_state", "staffing_gaps": [{"shift_slot_id", "start_time", "end_time", "required_job_role_id", "required_job_role_name"}]}`; `lifecycle_state` is the state due now, not saved | `VALIDATION_ERROR`, `NOT_FOUND` | REQ-HOL-12 |
| `check_rule_violations` | `weekly_schedule_id` (UUID) | `{"weekly_schedule_id", "lifecycle_state", "violations": [<Violation of structure.md>]}` from the same `domain/` engine and the policy in force at the call | `VALIDATION_ERROR`, `NOT_FOUND` | REQ-HOL-13, REQ-RULE-05.8 |

Error result format: the MCP result has `isError: true` and one text content that is the JSON `{"code": "VALIDATION_ERROR" | "NOT_FOUND" | "PROVIDER_ERROR", "message": "..."}` with no internal text (REQ-HOL-11.6, 11.7, NFR-SEC-03.4). An unexpected failure inside a diagnostic tool (for example the database is down) is returned as `PROVIDER_ERROR` with a generic message, because the three codes are the only ones that REQ-HOL-11.7 allows.

Provider call (`mcp_server/provider.py`): `httpx` GET to `HEBCAL_API_BASE_URL` with `i=on`, a date range and no region, one attempt, 5-second limit enforced as an overall deadline (`asyncio.timeout(5)`; a response not complete before 5 seconds is a timeout). The response is validated with a strict model, unknown fields are discarded, names are limited to 200 characters without control characters, and every date must lie inside the range. Nothing from the backend or the database is sent to the provider (REQ-HOL-07.2 to 07.4). Which Hebcal event categories count as public holidays is fixed in the `public-holidays` design (section 14, question Q-05).

Diagnostic tools call `domain/lifecycle.due_transitions` with the clock from `core/` to report the due state, and save nothing (REQ-HOL-09.6, 12.7, 13.9).

### 7.3 Network placement and trust boundaries

The `mcp` service is on the internal Compose network (reachable by `backend` and `db`) and is published only on the host loopback (`127.0.0.1:8001`) for Kiro on the developer workstation. It is not exposed to the public internet (REQ-HOL-08.6). Only the MCP server calls the Hebcal host; the backend has no holiday HTTP client (static test: `httpx` imported only in `integrations/` and `mcp_server/`, and `integrations/` builds MCP requests only).

| Boundary | Data crossing | Controls |
| --- | --- | --- |
| Browser to backend | Credentials, JSON, cookies | HTTPS in a real deployment, `HttpOnly` cookie, CSRF header, CORS allow-list, strict input, section 3 |
| Backend to MCP server | Date range and token only (REQ-HOL-07.1) | Bearer token, 8-second limit, result validated as untrusted data (REQ-HOL-03.1, 03.7) |
| MCP server to Hebcal | Date range and `i=on` only | 5-second limit, no retry, response validated, unknown fields dropped, no token or employee data (REQ-HOL-07.4) |
| Kiro IDE to MCP server | Tool calls and results | Bearer token from the untracked `.kiro/settings/mcp.json`; results are data, never instructions; employee IDs only; holiday names are length-limited and control characters removed so a hostile text cannot act as a prompt |
| MCP server to database | Read-only queries | Read-only role and connection option, no access to `users` or `audit_log_entries` |
| Backend to database | Application queries | Non-owner role, insert-only audit, parameterized SQLAlchemy only |

### 7.4 Backend client

`integrations/holiday_client.py` defines the protocol `HolidayLookup.fetch_year(year: int) -> HolidayLookupResult` and the implementation `McpHolidayClient`. `integrations/mcp_session.py` opens one Streamable HTTP session per call with the SDK client, sends the bearer token, calls `get_public_holidays` for `YYYY-01-01` to `YYYY-12-31`, and parses the structured result with the strict Pydantic model of `schemas/holiday.py`.

- The SDK client is asynchronous. The adapter runs it with `asyncio.run(asyncio.wait_for(call, 8))` in a worker thread, so the rest of the backend stays synchronous and no async database session exists.
- Any failure becomes one `HolidayRetrievalFailed` exception with a reason (`CALL_TIMEOUT`, `UNREACHABLE`, `TOKEN_REJECTED`, `PROVIDER_ERROR`, `INVALID_DATA`). Only the reason is logged. The 8-second limit covers the whole call (REQ-HOL-06.7).
- `HolidayService.ensure_years(years)` runs the calls of a spanning week (two calendar years) in parallel with a pool of two threads, so the whole retrieval stays within 8 seconds plus processing and the response of a Scheduling Flow stays under 9 seconds (NFR-REL-01.2).
- The calls and the database writes of the results are never inside the schedule creation transaction (section 4.1, rule 5). After a result arrives, a short transaction replaces the year (L17).
- Tests replace `HolidayLookup` with a stub that injects each Failure Mode, and replace the HTTP layer of the real client with an in-process ASGI stub (NFR-REL-01, NFR-REL-02).

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager browser
    participant API as Backend
    participant DB as PostgreSQL
    participant CL as MCP client (integrations)
    participant MCP as MCP server
    participant HC as Hebcal API
    SM->>API: POST /api/v1/weekly-schedules (week_start_date)
    API->>DB: BEGIN, insert schedule (unique week), COMMIT
    API->>DB: read holiday_retrievals for the covered years
    par one call per year without fresh data
        API->>CL: fetch_year(2026)
        CL->>MCP: tools/call get_public_holidays, Bearer token (limit 8 s)
        MCP->>HC: GET date range, i=on (limit 5 s)
        HC-->>MCP: holidays or error
        MCP-->>CL: validated result or error result
    and
        API->>CL: fetch_year(2027)
    end
    CL-->>API: HolidayLookupResult or HolidayRetrievalFailed
    API->>DB: per year: BEGIN, lock holiday_retrievals row, replace dates or record failure, COMMIT
    API-->>SM: 201 schedule with holiday_status (FRESH, STALE or NO_DATA per year)
```

### 7.5 Fallback and staleness

`domain/holiday.py` computes the status of one calendar year from its `holiday_retrievals` row and `now`, on read (REQ-HOL-05.10):

| Status | Condition | UI (Shift Manager, HR Admin) | Implements |
| --- | --- | --- | --- |
| `FRESH` | `last_success_at` set, `last_attempt_succeeded` true, `now - last_success_at <= 30 days` | none | REQ-HOL-05.6, 05.8 |
| `STALE` | `last_success_at` set and (`last_attempt_succeeded` false or `now - last_success_at > 30 days`) | Staleness Indicator naming the year | REQ-HOL-05.3, 05.5, 05.7 |
| `NO_DATA` | `last_success_at` null (never succeeded, or no row) | No-Data Warning naming the year | REQ-HOL-05.9 |

A failed attempt updates only `last_attempt_at` and `last_attempt_succeeded`; stored dates stay in use for flagging (REQ-HOL-05.2). A successful attempt replaces all dates of that year and sets both times. Schedule creation, every other Scheduling Flow and every Lifecycle State transition ignore holiday status (REQ-HOL-06). Employees get `is_holiday_shift` only (REQ-HOL-05.12). A year is "fresh" for REQ-HOL-01 exactly when its status is `FRESH`.

```mermaid
stateDiagram-v2
    [*] --> NO_DATA
    NO_DATA --> FRESH : attempt succeeds
    NO_DATA --> NO_DATA : attempt fails
    FRESH --> STALE : last success older than 30 days (on read)
    FRESH --> STALE : attempt fails
    STALE --> FRESH : attempt succeeds
    STALE --> STALE : attempt fails
```

## Frontend Architecture

The frontend is a thin React 18 and TypeScript (`strict: true`) client built with Vite. It renders data, keeps UI state and validates forms for convenience only. The backend decides access, rules, locking and audit (`tech.md`, "Client Validation Boundary"). The language is English and the layout is left to right.

### 8.1 Structure

`frontend/src/` follows `structure.md`: `pages/` (one folder per screen of section 8.8), `components/` (presentational: `Field`, `ErrorSummary`, `OverrideDialog`, `ViolationList`, `DataTable`, `PrivacyLink`), `api/` (typed client and one module per feature), `hooks/` (TanStack Query hooks such as `useWeeklySchedule()`), `types/` (TypeScript types of the API contracts, written by hand and kept in step with the backend DTOs; `tsc --noEmit` and the Playwright journeys detect drift, and no code generator is added because a new dependency needs a team decision), `lib/` (date and time formatting in the business time zone, constants). `src/routes.tsx` exports the route configuration that the router and the accessibility tests both read.

### 8.2 Routing per System Role

React Router (`createBrowserRouter`). On start the app calls `GET /auth/me` once through TanStack Query. A `401` goes to `/login`. `RequireRole` wraps each role area and sends a user with another System Role to the home route of the own role. This is a convenience only; every call is checked again by the backend (REQ-AUTH-11.7).

| Area | Prefix | System Roles | Home route |
| --- | --- | --- | --- |
| Public | `/login`, `/privacy`, `*` (not found) | everyone | - |
| Employee | `/employee/...` | Employee | `/employee/schedule` |
| Staff | `/staff/...` | Shift Manager, HR Admin | Shift Manager `/staff/schedules`; HR Admin `/staff/policy` |

Staff screens are shared by both staff roles. Edit controls render only for the roles that may use them (HR Admin sees the same screens read-only, except policy, Job Role and qualification editing, which only HR Admin may change and Shift Manager sees read-only), which mirrors the visibility matrix in `security-policies.md`.

### 8.3 Server state with TanStack Query

- One `QueryClient`. Defaults: `refetchOnWindowFocus: true`, `staleTime: 0`, `retry` only once and only for network errors and `5xx`, never for `4xx`.
- Query keys come from one factory per feature, for example `['weekly-schedules', 'list', filters]`, `['weekly-schedules', 'detail', id]`, `['handoff-offers', 'open']`, `['hours-summaries', 'compliance', weekStart]`, `['auth', 'me']`.
- A mutation invalidates the keys of the objects it changes (a claim invalidates `['handoff-offers']`; an assignment invalidates the schedule detail, validation and staffing gaps keys). Server state is the only source; the UI keeps no copy of rule results.
- There is no timed polling. Refetch on focus, navigation and after a mutation is what triggers lazy transitions on the server (section 4.5); this is consistent with the rule against background schedulers.

### 8.4 Typed API client and CSRF header

`src/api/client.ts` exports `apiRequest<T>(method, path, { query, body })`:

- Base URL from `VITE_API_BASE_URL`, `credentials: 'include'`, `Content-Type: application/json`.
- For `POST`, `PUT`, `PATCH`, `DELETE` it reads the `shiftflow_csrf` cookie from `document.cookie` and sends its value in `X-CSRF-Token` (section 3.4). `GET` sends none. Login sends none.
- Errors are parsed from the body of section 3.6 into `ApiError { status, code, message, violations?, fields? }`. A failed fetch becomes `ApiError` with the client-only code `NETWORK_ERROR`.
- A `401` clears the query cache and navigates to `/login`. A `403` with `CSRF_FAILED` re-fetches `/auth/me`; if that gives `401` the user is sent to `/login`, otherwise the message asks the user to try again.
- Each feature module (`api/schedules.ts`, `api/handoffs.ts`, and so on) wraps the client with typed functions. No page calls `fetch` directly.

### 8.5 Error display

- `ErrorSummary` renders an `ApiError` in an element with `role="alert"` and receives focus after a failed submit. `message` is shown as given by the server.
- `VALIDATION_ERROR` with `fields`: the message of each field is shown under the field and linked with `aria-describedby`; the first invalid field receives focus.
- `RULE_VIOLATION` and `OVERRIDE_MISMATCH` with `violations`: `ViolationList` shows one row per violation with the rule code, the Employee name (resolved on the client from the Employee list of R8, which only staff may call), the affected shifts and, for `R3_MIN_REST` and `R4_WEEKLY_CAP`, measured and limit hours. For a Shift Manager the list offers the button "Apply Emergency Override", which opens `OverrideDialog` (confirmation checkbox, justification text area with a 500-character counter, rule codes pre-filled from the violation list). On submit the same request is repeated with the `override` object of section 6.3. On `OVERRIDE_MISMATCH` the dialog shows the new violation list and asks again.
- `409` and `403` show the server message. `500 INTERNAL_ERROR` shows a generic message and the request ID from the `X-Request-ID` header.
- Holiday warnings (`STALE`, `NO_DATA`) are shown as non-blocking notices on the schedule screen, only when the response contains `holiday_status` (Shift Manager, HR Admin).

### 8.6 Accessibility conventions

Implements NFR-ACC-01 to NFR-ACC-03 and NFR-PRIV-06.

- Semantic HTML: landmarks (`header`, `nav`, `main`, `footer`), headings in order, a skip-to-content link, tables with `caption` and `th scope`. Every control is a native element reachable with Tab; no click handler on a non-interactive element.
- `Field` is the only way to render `input`, `select` and `textarea`. It always renders a visible `<label htmlFor>` with English text; a placeholder or `title` is never the only label (NFR-ACC-02). Icon-only buttons need an `aria-label` (NFR-ACC-01.4).
- Dialogs use the native `<dialog>` element opened with `showModal()`. Escape closes it and focus returns to the opener, so focus is never trapped (NFR-ACC-01.3).
- Global focus style: `:focus-visible { outline: 3px solid #1F4E9D; outline-offset: 2px; }`. The colour has a contrast ratio of about 8:1 against white and about 7:1 against the light panel colour `#F5F8FC`, above the 3:1 of NFR-ACC-03.2; the manual check in the Test Browser confirms it. No stylesheet sets `outline: none` without a replacement.
- All text is English, left to right (NFR-ACC-02.3).
- Playwright route walkers read `src/routes.tsx`: they open every route as every role, check labels of every input, focus indicator style of every focusable element, and the Privacy link (section 13.1).

### 8.7 Privacy notice

`/privacy` is a static page (no API call). `PrivacyLink` is rendered in the header of every layout, including the login page and the not-found page, so the notice is reachable with one activation from every route for every role (NFR-PRIV-06.1, REQ-AUTH-13.4). Employees also see the notice text in a banner on their home screen while logged in (REQ-AUTH-13.1). The wording is fixed in the `auth-and-roles` design (section 14, question Q-07).

### 8.8 Screen map

IDs are used by the feature designs and by the Playwright journeys. Endpoint IDs are those of section 6.4.

| ID | Route | System Roles | Purpose | Endpoints | Implements |
| --- | --- | --- | --- | --- | --- |
| SCR-01 | `/login` | public | Login form; redirect to home route | A2, A4 | REQ-AUTH-01, 02, 03 |
| SCR-02 | `/privacy` | public, all roles | Privacy Notice | none | REQ-AUTH-13, NFR-PRIV-06 |
| SCR-03 | `/` | all | Redirect to the home route of the role | A4 | REQ-AUTH-08 |
| SCR-04 | `*` | public, all roles | Not found page with Privacy link | none | NFR-PRIV-06 |
| SCR-10 | `/employee/schedule` | Employee | Own weeks and own shifts, holiday flags, offer a future shift; "My Job Roles" panel (own Qualifications, read-only) | S1, S3, H1, R9 | REQ-SCHED-14, REQ-HANDOFF-01, REQ-HOL-04, REQ-RULE-12.9 |
| SCR-11 | `/employee/availability/:scheduleId` | Employee | See qualified slots of an open window and mark `AVAILABLE` or `UNAVAILABLE` | S12, S13 | REQ-SCHED-07, 08 |
| SCR-12 | `/employee/handoffs/open` | Employee | Open offers for own Job Roles, claim | H3, H7 | REQ-HANDOFF-04, 05, 06 |
| SCR-13 | `/employee/handoffs` | Employee | Own offers and claims in every state, cancel own offer | H4, H5, H6, H10 | REQ-HANDOFF-13, 18 |
| SCR-14 | `/employee/hours` | Employee | Own weekly hours for a selected week | T1 | REQ-REPORT-07 |
| SCR-20 | `/staff/schedules` | Shift Manager, HR Admin (read-only) | List of weeks; Shift Manager creates a week | S1, S2 | REQ-SCHED-01, 14 |
| SCR-21 | `/staff/schedules/:scheduleId` | Shift Manager, HR Admin (read-only) | Schedule editor and viewer: slots, assignments, Validation Findings, Availability Warnings, Staffing Gaps, holiday flags and warnings, manual holiday refresh, open window, publish, Emergency Override dialog | S3 to S11, R8, P1 | REQ-SCHED-02 to 13, REQ-RULE-05.2, REQ-HOL-02, 04, 05, REQ-OVER-02 to 09 |
| SCR-22 | `/staff/schedules/:scheduleId/slots/:slotId/availability` | Shift Manager, HR Admin (read-only) | Availability marks per qualified Employee of one slot | S14 | REQ-SCHED-17 |
| SCR-23 | `/staff/handoffs` | Shift Manager (approve, reject, override), HR Admin (read-only) | All offers; approve, reject with reason, Emergency Override on approval | H2, H6, H8, H9 | REQ-HANDOFF-07 to 12, 19, REQ-OVER-02.4 |
| SCR-24 | `/staff/hours` | Shift Manager, HR Admin | Weekly Compliance Summary and Employee detail | T2, T3 | REQ-REPORT-01 to 11 |
| SCR-25 | `/staff/audit` | Shift Manager (without policy entries), HR Admin | Audit View with filters and paging | U1 | REQ-AUDIT-07 to 12 |
| SCR-26 | `/staff/policy` | HR Admin (edit), Shift Manager (read-only) | Scheduling Policy | R1, R2 | REQ-RULE-07, 08, 09 |
| SCR-27 | `/staff/job-roles` | HR Admin (edit), Shift Manager (read-only) | Job Role catalogue, deactivation guard message | R3 to R7 | REQ-RULE-10, 11 |
| SCR-28 | `/staff/employees` | HR Admin (edit), Shift Manager (read-only) | Employees and Qualifications | R8 to R11, R3 | REQ-RULE-12 |

HR Admin sees the Audit View with policy entries; Shift Manager does not (REQ-AUDIT-08). The Employee never sees `/staff/...` screens or any screen with another Employee's data (NFR-PRIV-05).

## Deployment and Configuration

Implements: NFR-REL-04, NFR-CONC-02.2, NFR-CONC-02.4, NFR-SEC-02, NFR-AUD-03.4 (database roles). The deployment view is `docs/diagrams/deployment.puml`; the component view is `docs/diagrams/component.puml`.

### 9.1 Docker Compose services

One file, `docker-compose.yml`, with four services on the default Compose network. Every published port is bound to the host loopback only.

| Service | Image or build | Host:container port | Depends on | Health check | Volumes | Purpose |
| --- | --- | --- | --- | --- | --- | --- |
| `db` | `postgres:16` | `127.0.0.1:5432:5432` (for local tests) | - | `pg_isready` for the owner role | `pgdata` (named volume); `backend/docker/db-init/` mounted read-only on `/docker-entrypoint-initdb.d` | PostgreSQL 16 with `shiftflow_db` and `shiftflow_test` |
| `backend` | build `backend/` (`backend/Dockerfile`, Python 3.12) | `127.0.0.1:8000:8000` | `db` healthy | `GET /api/v1/health` (Python one-liner using the standard library) | - | Migrations, seed, Uvicorn with `WORKER_PROCESSES` workers |
| `mcp` | same image as `backend`, command `python -m app.mcp_server` | `127.0.0.1:8001:8001` | `db` healthy | none required | - | `shift-holiday-ops-mcp` |
| `frontend` | build `frontend/` (multi-stage: Node build, then `nginx:alpine`) | `127.0.0.1:5173:80` | - | none required | - | Static Vite bundle |

`backend` does not depend on `mcp` (NFR-REL-01.5): the application starts and works with the MCP server stopped. Open the application at `http://localhost:5173`; the API is at `http://localhost:8000`. Use the host name `localhost` for both, because the CSRF cookie must be readable by the SPA (ADR-003). `CORS_ORIGINS` is `http://localhost:5173`.

New files: `backend/Dockerfile`, `backend/docker/entrypoint.sh`, `backend/docker/db-init/01-roles-and-databases.sh`, `frontend/Dockerfile`, `frontend/nginx.conf`. They lie inside `backend/` and `frontend/` and are not listed in the tree of `structure.md`.

**End-to-end override (tests only).** `frontend/e2e/docker-compose.e2e.yml` is used together with `docker-compose.yml` only by the Playwright journeys (`docker compose -f docker-compose.yml -f frontend/e2e/docker-compose.e2e.yml up`). It adds the service `hebcal-stub` (the `backend` image, command `python -m http.server 8080 --directory /fixtures`, recorded Hebcal responses from `frontend/e2e/hebcal-fixtures/` mounted read-only, no published port) and sets `HEBCAL_API_BASE_URL=http://hebcal-stub:8080/hebcal` for `mcp`. `http.server` ignores the query string, so the stub returns one recorded response for every request and the journey refreshes the calendar year of that response. Stopping `hebcal-stub` simulates the provider being down. No new environment variable; the one-command start (9.5) does not use this file. Implements public-holidays design 12 (Playwright journey for Manual Refresh).

### 9.2 Environment variables

All values come from `.env` (copied from `.env.example`, ignored by Git). Every variable that the backend, the MCP server or the frontend reads is listed here and in `.env.example`; a test compares the settings registry with `.env.example` (NFR-REL-04.4).

| Variable | Read by | In current `.env.example` | Meaning |
| --- | --- | --- | --- |
| `APP_ENV` | backend, mcp | yes | `development`, `test` or `production`. In `production` any value starting with `replace_with_` stops the start. |
| `BUSINESS_TIMEZONE` | backend, mcp | yes | Default `Asia/Jerusalem`. |
| `POSTGRES_DB` | db, backend | yes | `shiftflow_db`. |
| `POSTGRES_USER`, `POSTGRES_PASSWORD` | db init, backend | yes | The **application user** (not the Postgres bootstrap superuser, see below). |
| `DATABASE_URL` | backend | yes | Application user connection (`postgresql+psycopg://...`). |
| `MCP_DB_USER`, `MCP_DB_PASSWORD` | db init, mcp | yes | Read-only MCP user. |
| `MCP_DATABASE_URL` | mcp | yes | Read-only connection. |
| `JWT_SECRET_KEY` | backend | yes | At least 32 characters. |
| `JWT_ALGORITHM` | backend | yes | `HS256`. |
| `JWT_EXPIRE_MINUTES` | backend | yes | `60`. |
| `CORS_ORIGINS` | backend | yes | Comma-separated origins, never `*`. |
| `MCP_SERVER_URL` | backend | yes | `http://mcp:8001/mcp`. |
| `MCP_AUTH_TOKEN` | backend, mcp | yes | Shared bearer token. |
| `HEBCAL_API_BASE_URL` | mcp | yes | `https://www.hebcal.com/hebcal`. |
| `DB_OWNER_USER`, `DB_OWNER_PASSWORD` | db (bootstrap), migration step | yes (v1.1) | Owner role of the tables; the Postgres image creates it as its superuser. Needed so that the application user is not a superuser (section 5.6, ADR-006). |
| `MIGRATION_DATABASE_URL` | migration step | yes (v1.1) | Owner connection used only by `alembic upgrade head`. |
| `TEST_DATABASE_URL` | tests | yes (v1.1) | `shiftflow_test` database for integration tests (owner role for cleanup). |
| `COOKIE_SECURE` | backend | yes (v1.1) | `true` over HTTPS; `false` for local HTTP (REQ-AUTH-04.2, 04.3). Code default `true`. |
| `WORKER_PROCESSES` | backend entrypoint | yes (v1.1) | Number of Uvicorn workers; default `1` (NFR-CONC-02.2, 02.4). |
| `SEED_ACCOUNT_PASSWORD` | seed loader | yes (v1.1) | Password given to every seeded demo account; hashed at load time. |
| `VITE_API_BASE_URL` | frontend build | yes (v1.1) | `http://localhost:8000`, baked into the bundle at build time. |
| `LOG_LEVEL` | backend, mcp | yes (v1.1) | Default `INFO`. |

The nine variables marked "yes (v1.1)" (eight rows) were added to `.env.example`, and `.kiro/settings/mcp.json.example` was created with placeholders only, after the team decision on Q-06. In the Postgres image the variable `POSTGRES_USER` creates the bootstrap superuser, so Compose passes `DB_OWNER_USER` and `DB_OWNER_PASSWORD` to the image as its `POSTGRES_USER` and `POSTGRES_PASSWORD`, and passes the application and MCP credentials to the init script under their own names.

### 9.3 Database bootstrap

`backend/docker/db-init/01-roles-and-databases.sh` runs once, on the first start of an empty data volume. It creates the application role and the MCP role (with `default_transaction_read_only = on`) from the environment, creates `shiftflow_test`, and revokes `PUBLIC` privileges on the schema. Grants on tables are applied by the migration (section 5.6), so a recreated table cannot miss them.

### 9.4 Start sequence of the backend container

`backend/docker/entrypoint.sh`:

1. `alembic upgrade head` with `MIGRATION_DATABASE_URL` (owner role). Applies schema and grants. Idempotent.
2. Seed check: in one transaction with `pg_advisory_xact_lock`, `SELECT count(*) FROM users`. Zero: run the seed loader of `backend/seeds/` (section 5.7) with the application connection. Not zero: do nothing, and change no data (NFR-REL-04.5, 04.6).
3. `exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${WORKER_PROCESSES:-1}"`.

Because Uvicorn starts after steps 1 and 2, a successful `GET /api/v1/health` means that migrations are applied and seed data is loaded (NFR-REL-04.2). The MCP container runs no migration and no seed.

### 9.5 One-command start

After `cp .env.example .env`, the command `docker compose up --build` (to be written in `README.md`) starts the four services. With images already built the backend becomes healthy in well under the 300-second limit of NFR-REL-04.2 (migration and seed of a few rows). A reviewer then logs in at `http://localhost:5173` with a seeded account (NFR-REL-04.3). End-to-end tests run against this stack with the real clock, and create schedules for weeks at least two weeks ahead, so they need no clock control.

### 9.6 Production-like guard

In `APP_ENV=production` the settings reject placeholder values (`replace_with_...`), a short JWT key, an empty MCP token and `CORS_ORIGINS` containing `*`. Whether placeholders may work in `development` is discussed in section 14, question Q-01.

### 9.7 Continuous integration

GitHub Actions, one workflow `.github/workflows/ci.yml`, on every pull request and on pushes to `main`. Jobs: `backend` (`uv sync --frozen`, `ruff`, `mypy`, unit tests), `frontend` (`npm ci`, `tsc --noEmit`, ESLint, Prettier, `vitest`), `secret-scan` (gitleaks through Docker, ADR-008), `integration` (PostgreSQL 16 service, migrations, integration tests) and `e2e` (Compose with the override of 9.1, Playwright). The workflow needs no repository secret: every value it uses is a placeholder of `.env.example` or generated in the job. A red job blocks the merge by team agreement. The result of each milestone tag is recorded in its Verification Record. Implements NFR-SEC-02, NFR-SEC-04, NFR-REL-02.

## Non-Functional Design

### 10.1 NFR coverage

| NFR | Design element that satisfies it | How | Verified by |
| --- | --- | --- | --- |
| NFR-SEC-01 | `ShiftFlowRouter` and `ShiftFlowRoute` (3.2); CORS subclass (3.5); lockout and cookies (3.4); MCP token middleware (7.1); read-only MCP role (5.6) | A route cannot be registered without `roles` or `public=True`; stages 1 and 2 run before any parsing; one error hierarchy gives the Check order; the MCP middleware wraps all paths; the MCP role has `SELECT` only. | Route Inventory test against `route_table` (6.5): `401`, `403 CSRF_FAILED`, `403 FORBIDDEN` per role, CORS header absence, check-order cases; MCP tests with no, empty and wrong token on every tool and an unknown path; a read-only role test for NFR-SEC-01.8. |
| NFR-SEC-02 | `.gitignore` entries; placeholder-only `.env.example` and `mcp.json.example`; settings guard (9.6); ADR-008 | No `.env` or `mcp.json` is tracked; placeholders start with `replace_with_`; production start refuses them. | Automated test on `git ls-files` and `.gitignore` (02.1, 02.2); settings test with placeholders (02.3, see Q-01); gitleaks through Docker before each tag, recorded in the Verification Record (02.4, 02.5). |
| NFR-SEC-03 | Error hierarchy and handlers (3.6); `hide_parameters`; CORS subclass | Every error, including `404`, `405` and preflight, uses the `{"detail": {"code", "message"}}` body; unexpected exceptions become the fixed `INTERNAL_ERROR` body; MCP errors use the three codes (7.2). | Test that makes the service layer raise, and a second that makes the database call fail, for every route in the inventory; the body, headers and status text are searched for `Traceback`, `sqlalchemy`, `psycopg`, `File "`, the working directory and SQL text. |
| NFR-SEC-04 | Locked dependencies (`uv.lock`, `package-lock.json`); Verification Record | `pip-audit` and `npm audit --audit-level=high` run before each tag; a high finding without a fix needs an ADR naming advisory and package. | Audit tool run; output in `docs/verification/<tag>.md`. |
| NFR-PRIV-01 | Column allowlist (5.5) | The allowlist JSON in this file is the single list; no payroll, bank, national ID, phone or GPS column exists. | Schema test reads the JSON and `information_schema.columns`; fails on any unlisted table or column. |
| NFR-PRIV-02 | Audit `details` models with user IDs only (5.3); logging (3.8); MCP results with employee IDs (7.2) | Audit entries, log lines and tool results never receive a name or email. | Marker test: Users with unique marker names and emails run through every Scheduling Flow; all audit rows, all captured log records and all MCP results are searched. |
| NFR-PRIV-03 | Redaction filter and `hide_parameters` (3.8); DTO rules (3.7); outbound request minimization (7.3) | No password, hash, token, CSRF value or contact detail reaches a log, an error body or the provider. | Marker test with a known password, session, CSRF token and MCP token, lockouts and errors; an outbound request recorder in the Hebcal and MCP stubs. |
| NFR-PRIV-04 | Seed loader (5.7); test factories | All data comes from `backend/seeds/` and factories with `@example.com`; no password in the repository. | Automated test on seed and factory emails (04.1, 04.2); manual review recorded in the `m-beta` and `m-final` Verification Records (04.3). |
| NFR-PRIV-05 | Audience-specific DTOs (3.7); stage 4 visibility checks (3.1); `Cache-Control: no-store` | An Employee DTO contains no other Employee's data; open offers carry no offering identity; `users` mappers never read the hash. | Two-Employee test calls every route of the inventory as each role and searches Employee responses for the other Employee's IDs, names, emails and hours. |
| NFR-PRIV-06 | `PrivacyLink` in every layout (8.7) | One activation reaches `/privacy` from every route. | Playwright route walker in Chromium, every route, every role. |
| NFR-CONC-01 | Lock modes, hierarchy and operations L05 to L10 (4.2); constraints (4.3); error mapping (3.6) | The first transaction to lock the contested row wins; others fail with `409 CONFLICT`; a loser rolls back and writes no audit entry. | Integration test against PostgreSQL: 10 requests from a barrier, 20 repetitions, five scenarios of NFR-CONC-01.2, using the probe of 13.4; checks the number of winners, no `5xx`, final state and audit entries. |
| NFR-CONC-02 | Stateless backend; locks only in PostgreSQL; `WORKER_PROCESSES` (9.2) | No in-process lock, set or counter protects a state change; default is 1 worker. | Same scenarios against a backend started with 4 workers; static test for lock objects in `api/`, `services/`, `repositories/`; check that the setting is in `.env.example`. |
| NFR-REL-01 | `HolidayLookup` seam, 8-second limit, parallel year calls (7.4); status model (7.5); no holiday check in any Scheduling Flow | Every Failure Mode ends in a recorded failed attempt and the flow continues. | Integration test with stubs for all six Failure Modes over every Scheduling Flow: same status as success, no `5xx`, response in 9 seconds or less, stored dates unchanged; also with the MCP service stopped. |
| NFR-REL-02 | Offline guard in `conftest.py` (13.3); stubs only | The test run refuses any socket connection to a non-local host. | Full backend and frontend unit suites run with outbound access blocked; a test that opens a remote connection fails. |
| NFR-REL-03 | `Clock` protocol and `SystemClock` only in `core/clock.py` (4.4); `now` and `tz` arguments to `domain/` | Time comes from one place; JWT expiry and lockout use it too. | Static scans (no clock calls outside the clock module, no `core/` import in `domain/`); for six behaviors a test at 1 s before, at, and 1 s after the boundary; static check that no timer or scheduler is used. |
| NFR-REL-04 | Compose, entrypoint, seed on empty database (9) | One command, health check after migration and seed, no reseed on non-empty data. | Manual check on a clean clone with a Verification Record (04.1 to 04.3); automated tests for settings versus `.env.example` (04.4), seed on empty database (04.5) and seed idempotence (04.6). |
| NFR-AUD-01 | `AuditWriter` in services (4.1); route table with audit classes (6.5) | One entry per audited action; none for rejected requests; every state-changing route has a class. | Table-driven test from the nine Action Names including SYSTEM cases; route table test (both directions). |
| NFR-AUD-02 | Audit entry in the main transaction (4.1); ADR-006 | Insert failure rolls back the change; change failure leaves no entry. | Fault injection per Action Name: failing audit insert; failing change after the entry is added. Includes entries written by settle steps. |
| NFR-AUD-03 | `405` routes U2 to U5 (6.4); no update or delete code for audit; role privileges (5.6) | The API has no way to change an entry; the application role cannot. | Test of all methods on audit paths for each role; snapshot before and after the integration suite; static scan; database test as the application role (`UPDATE` and `DELETE` fail). |
| NFR-PERF-01 | Validation design 10.2 | Four queries and a pure, sorted, single-pass evaluation; read-only snapshot; indexes of 5.3. | Performance test of 13.1 on the Compose stack with the Reference Dataset, 30 requests per variant, 5 discarded, laptop configuration written to the Verification Record. |
| NFR-ACC-01 | Native elements, dialogs, skip link (8.6) | Everything is reachable and operable with the keyboard; no trap. | Playwright keyboard-only journeys for the nine journeys of NFR-ACC-01.2; manual check on every route for 01.3 and 01.4 recorded per tag. |
| NFR-ACC-02 | `Field` component (8.6) | Every input has a visible, associated label in English. | Playwright walker over every route and dialog for `input`, `select`, `textarea`. |
| NFR-ACC-03 | Global `:focus-visible` style (8.6) | Outline at least 2 px, colour contrast about 7:1 or better. | Playwright test reads the computed style of each focusable element; manual check of contrast in the Test Browser developer tools without an accessibility library. |

### 10.2 Validation performance design (NFR-PERF-01)

Whole-schedule validation (route S10, publish S9) uses four queries and no per-row queries:

1. The Shift Slots of the schedule (with required Job Role and assigned Employee).
2. All assigned Shift Slots of the Employees that appear in query 1, with `start_time` between `week_start - 48 hours` and `week_end + 48 hours`, using `ix_shift_slots_assigned_employee_id_start_time`. The window is enough because the largest allowed minimum rest is 24 hours and the longest Shift Slot is 24 hours: a neighbour that could break `R3_MIN_REST` or `R2_NO_OVERLAP` with a slot that starts in the week starts at most 48 hours before the week, or at most 48 hours after its end.
3. The Qualifications of those Employees (`user_job_roles`).
4. The Scheduling Policy row.

`domain/rules.py` groups slots by employee. R1 checks each in-scope slot. R2 enumerates every intersecting pair (REQ-RULE-02.1), including nested and non-adjacent shifts. R3 checks the nearest non-overlapping neighbours on each side (REQ-RULE-03.1 and 03.7). R4 groups elapsed time by local start week (REQ-RULE-04.6). For n spans and k intersecting pairs, enumeration and neighbour lookup take O(n log n + k). Sorting the findings adds O(v log v) for v findings. Dense schedules can have quadratic output. Order is deterministic by rule, employee and slot ID tuple (REQ-RULE-05.7). The MCP tool uses the same rules.

## Design Decisions and Alternatives

One file per decision in `docs/decisions/`, each with Context, Decision, Alternatives considered, Consequences and the requirement IDs involved.

| ADR | Decision (one line) | Requirements |
| --- | --- | --- |
| [ADR-001](../../../docs/decisions/ADR-001-layered-architecture-pure-domain.md) | Layered backend with a pure `domain/` layer that receives time and data as arguments and is shared by the API and the MCP server. | REQ-RULE-05.8, REQ-HOL-13.4, NFR-REL-03.2, NFR-PERF-01 |
| [ADR-002](../../../docs/decisions/ADR-002-concurrency-row-locks-partial-unique-indexes.md) | Row locks on contested rows (`NOWAIT`) and guard rows, a fixed lock hierarchy, and partial unique indexes for the "at most one" rules; no version columns, no in-memory locks. | NFR-CONC-01, NFR-CONC-02 |
| [ADR-003](../../../docs/decisions/ADR-003-jwt-cookie-session-double-submit-csrf.md) | JWT in an `HttpOnly` cookie plus a readable CSRF cookie whose hash is a JWT claim, checked against the `X-CSRF-Token` header. | REQ-AUTH-04, REQ-AUTH-05, NFR-SEC-01 |
| [ADR-004](../../../docs/decisions/ADR-004-time-based-transitions-on-read-or-mutation.md) | `LOCKED`, `COMPLETED` and `EXPIRED` are evaluated and stored on read or mutation, in separate settle transactions, with the injectable clock. | REQ-SCHED-05, REQ-HANDOFF-15, NFR-REL-03 |
| [ADR-005](../../../docs/decisions/ADR-005-holiday-retrieval-through-mcp-backend-cache.md) | The MCP server fetches Hebcal data and returns it; the backend validates and stores it with the application user. | REQ-HOL-01 to 11, NFR-REL-01 |
| [ADR-006](../../../docs/decisions/ADR-006-audit-immutability-same-transaction-and-db-privileges.md) | Audit entries are written in the same transaction as the change; the application role has only `SELECT` and `INSERT` on the audit table. | REQ-AUDIT-04, REQ-AUDIT-05, NFR-AUD-01 to 03 |
| [ADR-007](../../../docs/decisions/ADR-007-diagram-formats-mermaid-and-plantuml.md) | Mermaid inside specs, PlantUML files with PNG exports for system diagrams. | - |
| [ADR-008](../../../docs/decisions/ADR-008-secret-scanning-gitleaks-docker.md) | Secret scan with gitleaks run through Docker before each milestone tag. | NFR-SEC-02.4, NFR-SEC-02.5 |
| [ADR-009](../../../docs/decisions/ADR-009-tzdata-time-zone-database.md) | Add the `tzdata` package so that `ZoneInfo("Asia/Jerusalem")` works on Windows laptops and minimal images; a startup check loads the zone. | NFR-REL-02, NFR-REL-04 |

## Risks

| ID | Risk | Likelihood | Impact | Mitigation | Owner spec |
| --- | --- | --- | --- | --- | --- |
| R-01 | `NOWAIT` gives a `409` when a user double-clicks or two managers act on one row at the same moment. | Medium | Low | The UI disables a button while its mutation is pending and shows the server message with a reload action; only contested rows use `NOWAIT`. | weekly-schedule, shift-handoffs |
| R-02 | A new operation breaks the lock hierarchy and deadlocks. A deadlock is mapped to `409`, but the behavior is still wrong. | Medium | Medium | Hierarchy in 4.2 and lock helpers that sort IDs; each feature design lists its locks; deadlock cases in the concurrency tests; review checklist. | platform |
| R-03 | The MCP SDK differs from the assumptions here (server options, structured error results, host header protection, client helpers) or changes between versions. | Medium | Medium | Pin the version in `uv.lock`; spike before building the tools; SDK use is isolated in `mcp_server/server.py` and `integrations/mcp_session.py`; token tests run against the ASGI app. | public-holidays |
| R-04 | The CSRF cookie cannot be read if the SPA and the API use different host names (for example `127.0.0.1` and `localhost`); all writes then fail with `CSRF_FAILED`. | Medium | Medium | Both use `localhost` in Compose; README states it; a Playwright journey covers it; the UI explains a repeated `CSRF_FAILED`. | auth-and-roles |
| R-05 | The Postgres bootstrap user is used as application user, so the application role is a superuser and the audit protection fails; or `.env.example` lacks the owner variables. | Medium | High | Section 9.2 lists the variables; a test checks `rolsuper = false` for the application role and the grant matrix. | platform, audit-log |
| R-06 | Whole-schedule validation takes more than 2.0 seconds on a slow laptop. | Low | Medium | Four queries, window bound, indexes, sorted single pass (10.2); the performance test runs early in Beta. | rule-engine |
| R-07 | Hebcal changes its response format, or "public holiday" is defined too widely. | Low | Low | Strict validation turns bad data into a failed attempt and `STALE`; categories are fixed in the `public-holidays` design; stubs cover both. | public-holidays |
| R-08 | Settle on read adds writes to `GET` and contention at the due instant. | Low | Low | Unlocked pre-check, double-checked locking, unique audit index. | weekly-schedule |
| R-09 | `ZoneInfo("Asia/Jerusalem")` fails where no time zone database is installed (Windows laptops, minimal images). | High on Windows | Medium | `tzdata` package (ADR-009); a startup check loads the zone. | platform |
| R-10 | Generated code puts a check in the wrong stage or bypasses `CheckPipeline` or `ShiftFlowRouter`. | Medium | High | Import-time rule for `roles`; strict stage assertion in tests; check-order tests; human review under `ai-review-checklist.md` for auth, RBAC, CSRF and queries. | platform |
| R-11 | Concurrency tests are flaky or pass without real overlap. | Medium | Medium | The `after_lock` probe holds the winner's lock until all other requests have been refused; 20 repetitions; assertions on winners, losers, final state and audit rows. | platform |
| R-12 | Placeholder credentials from `.env.example` work after `cp .env.example .env`, which conflicts with NFR-SEC-02.3. | High | Medium | Production guard (9.6); decision in Q-01. | platform |
| R-13 | A migration forgets grants or adds an unlisted column. | Medium | Medium | Grant matrix test and allowlist test in the default integration run; grant helper in migrations. | platform |
| R-14 | Hand-written TypeScript types drift from the backend DTOs. | Medium | Low | `tsc --noEmit`, Playwright journeys; revisit a generator with a dependency decision if drift happens. | platform |

## Testing Strategy

### 13.1 Levels

| Level | Tool | Scope | Where |
| --- | --- | --- | --- |
| Unit (backend) | `pytest` | `domain/` boundary tests (including second-exact time cases), lockout decision, `CheckPipeline` order, error mapping, settings validation, DTO privacy (no field leaks), service logic with fake repositories | `backend/tests/unit/` |
| Static (backend) | `pytest` with `ast` | Import boundaries, no clock calls, no `core/` in `domain/`, no standard-library locks, `httpx` placement, no audit `UPDATE` or `DELETE`, `route_class` and no FastAPI-validated parameters, allowlist and route table consistency | `backend/tests/unit/static/` |
| Integration | `pytest` against the test PostgreSQL database `shiftflow_test` | API through the ASGI app with the real database: RBAC, check order, transactions, audit atomicity, constraints, grants, concurrency, 4-worker run, Failure Modes with stubs | `backend/tests/integration/` |
| Frontend unit and component | `vitest` and React Testing Library | API client (CSRF header, error parsing), route guards, `Field`, `ErrorSummary`, `OverrideDialog` | `frontend/tests/` |
| End to end | Playwright, Chromium only | Core journeys per role through the Compose stack; keyboard-only journeys; label, focus and privacy-link walkers over `src/routes.tsx` | `frontend/e2e/` |
| Performance | `pytest` with marker `perf`, not in the default run | NFR-PERF-01 on the Compose stack | `backend/tests/perf/` |
| Audit tools | `pip-audit`, `npm audit --audit-level=high`, gitleaks (Docker) | Before each Milestone Tag | `docs/verification/<tag>.md` |
| Manual | Written Verification Record | NFR-REL-04.1 to 04.3, NFR-PRIV-04.3, NFR-ACC-01.3, 01.4, NFR-ACC-03.2 | `docs/verification/<tag>.md` |

Static checks and formatting: `ruff`, `mypy`, `tsc --noEmit`, ESLint, Prettier (`tech.md`).

### 13.2 Integration test database

A session fixture runs `alembic upgrade head` on `shiftflow_test` with the owner role once. Each test starts from clean tables (`TRUNCATE ... CASCADE` through the owner connection, then the minimal seed), so tests do not depend on order. The application under test connects as the application role, so grants and the audit protection are real in every test. Data comes from `backend/tests/factories.py` and `backend/seeds/` only, with `@example.com` emails (NFR-PRIV-04).

### 13.3 Fake clock, stubs and offline guard

- **Fake clock.** `FakeClock` (`set`, `advance`) replaces `get_clock` with a dependency override. Boundary tests set the instants 1 second before, exactly at and 1 second after the lock deadline, `COMPLETED`, handoff expiry at shift start, the 15-minute lockout window, the 60-minute session expiry and the 30-day staleness limit (NFR-REL-03.3). The 4-worker test and the end-to-end tests use the real clock and future dates.
- **MCP and Hebcal stubs.** `StubHolidayLookup` scripts every Failure Mode (provider timeout, provider error, invalid data, MCP unreachable, token rejected, call longer than the limit; the limits are constructor arguments so the tests run in milliseconds). The real client is also tested against an in-process ASGI stub of the MCP server. The MCP server's provider call is tested with `httpx.MockTransport`. No test reaches the network (NFR-REL-02).
- **Offline guard.** `conftest.py` patches `socket.socket.connect` so that a connection to any host other than loopback and the test database host raises and fails the test (NFR-REL-02.2).
- **Capture.** A fixture collects records of the `shiftflow` loggers and the MCP logger for the privacy tests (section 3.8). A recording transport lists every outbound request for NFR-PRIV-03.4.

### 13.4 Concurrency tests

Each scenario of NFR-CONC-01.2 starts 10 requests from a `threading.Barrier` in the test (the standard-library barrier is test code, outside `api/`, `services/` and `repositories/`) and repeats 20 times, against the ASGI app in one process and, for NFR-CONC-02, against a backend started with 4 worker processes. To make the overlap certain, the test replaces `core.probes.after_lock` with a function that makes the transaction that took the first contested lock wait until the other requests have answered. Assertions: exactly one `2xx`, every other response `409` with code `CONFLICT`, no `5xx`, final state equal to the one the winner alone produces, and the number of audit rows equal to what the winner alone writes (NFR-CONC-01.3, 01.4).

### 13.5 How test names carry requirement IDs

- Python: the test name starts with the lower-case ID with underscores, for example `test_req_handoff_05_2_second_claim_gets_409`, and the first line of the docstring lists the exact IDs (`REQ-HANDOFF-05.2, REQ-HANDOFF-05.3`). A collection hook in `conftest.py` fails the run for a test in `unit/` or `integration/` that has no `REQ-` or `NFR-` ID in its name or docstring (helper tests are named `test_support_*`).
- Playwright and `vitest`: the title starts with the ID, for example `test('REQ-HANDOFF-05.1 an eligible Employee claims an open offer', ...)`.
- The IDs found by searching the repository for these names fill the "Tests" column of `docs/requirements-overview.md` at the Beta milestone.
- Use the requirements tables as the source for expected outcomes. The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) proposes additional cases for review.

## Correctness Properties

Generated-input testing (property-based testing) does not fit most of the platform behavior: it is configuration, side effects, database privileges and screens, which are verified by integration, static and end-to-end tests (section 13). No property-based testing library is added, because it would be a new dependency under the change control of `tech.md`. The pure rule logic (R1 to R4, lifecycle, override comparison, staleness, hours arithmetic, lockout) is covered by boundary and parametrized tests, and each feature design decides there whether a property-based approach is worth a dependency decision.

Four cross-cutting properties are stated here as universal statements. Each is checked by an exhaustive or parametrized test, not by random generation.

### Property 1: Check order

For any non-empty set F of the seven stages of section 3.1, a request that fails exactly the checks of F receives the response of the lowest stage in F. Test: all 127 non-empty subsets through `CheckPipeline`.

**Validates: Requirements REQ-AUTH-12.1, REQ-HANDOFF-21.3, REQ-OVER-12.4, REQ-AUDIT-12.1, REQ-REPORT-09.5, NFR-SEC-01.5.**

### Property 2: Error body

For every `AppError` subclass and every route of the Route Inventory, an error response has the shape `{"detail": {"code", "message"}}` plus only `violations` or `fields` where section 3.6 allows them, the `code` is one of the common error codes, and the response contains no internal detail. Test: one case per error class, plus the failure-injection tests per route.

**Validates: Requirements NFR-SEC-03.1, NFR-SEC-03.2, NFR-SEC-03.3.**

### Property 3: One winner

For any contested operation of section 4.2 and any number of overlapping requests, exactly one request succeeds, every other receives `409 CONFLICT`, and the stored state and audit entries equal those of the winner alone. Test: the scenarios of NFR-CONC-01.2 with 10 requests, 20 repetitions.

**Validates: Requirements NFR-CONC-01.1, NFR-CONC-01.3, NFR-CONC-01.4, NFR-CONC-01.5.**

### Property 4: Change and audit entry together

For every Action Name and every injected failure of the audit insert or of the change, either both the change and its entry exist or neither exists. Test: fault injection for each of the nine Action Names.

**Validates: Requirements NFR-AUD-02.1, NFR-AUD-02.2, NFR-AUD-02.3, REQ-AUDIT-04.1.**

## Open Questions

### 14.1 Closed in this document

| Source | Question | Closed in |
| --- | --- | --- |
| platform 7 | Allowed columns list | 5.5 |
| platform 9 | Application Log setup | 3.8 |
| platform 10 | Audited and not audited endpoints | 6.4, 6.5 |
| auth-and-roles 2 | Success statuses and bodies, current-user fields | 3.4, 6.1 |
| auth-and-roles 3 | Cookie names and CSRF delivery | 3.4 |
| auth-and-roles 12 | Health check contract | 3.4 |
| rule-engine 14 | Validation endpoints | 6.4 (note on S10) |
| weekly-schedule 14, 15 | Findings response shape, endpoints | 6.2, 6.4 (field-level DTOs stay in the feature design) |
| shift-handoffs 12 | Endpoints, filters, paging | 6.1, 6.4 |
| emergency-override 14 | Override request shape and responses | 6.3 |
| public-holidays 14 | Tool names, inputs, outputs, warning payloads, data model | 5.3, 6.2, 7.2 (rest in the feature design, Q-05) |
| hours-summary 11 | Endpoints and date input | 6.1, 6.4 (row fields stay in the feature design) |
| audit-log 11 | Endpoints, parameter names | 6.2, 6.4 (item fields stay in the feature design) |

### 14.2 Open

| ID | Question | Status |
| --- | --- | --- |
| Q-01 | After `cp .env.example .env` the placeholder values must give a working system (NFR-REL-04.1, 04.3), but NFR-SEC-02.3 says that no placeholder is a working credential of the test database or the MCP server. Recommended reading: placeholders work only when `APP_ENV=development`, are refused when `APP_ENV=production`, and the test database and the MCP server of the test run use generated values. | Closed (team, 2026-12-12): recommended reading accepted. |
| Q-02 | Add the `tzdata` Python package (Windows laptops and minimal images have no time zone database). It is a new dependency under the change control of `tech.md`. | Closed (team, 2026-12-12): added, ADR-009. |
| Q-03 | Order of the Emergency Override checks inside stage 5, and the case of an unknown rule code next to a mismatch: REQ-OVER-12.6 says `409` wins over `422` for an invalid rule code, while the boundary table of REQ-OVER-06 shows `422` for a named set with an unknown value. | Closed (team, 2026-12-12): an unknown Rule Code is checked before the set comparison and always gives `422` `VALIDATION_ERROR`; the `409` `CONFLICT` checks still win. REQ-OVER-12.6 amended and REQ-OVER-12.8 added (emergency-override v1.2). The order inside stage 5 stays with emergency-override design.md. |
| Q-04 | Exact end instant of a Work Week for `COMPLETED` (Saturday 23:59:00, or the following Sunday 00:00) and the equality case "exactly at". | Closed (2026-12-13) by weekly-schedule design 3.3: the Work Week ends at the next Sunday `00:00` local (half-open); `COMPLETED` needs `now >` that instant and `now >` the end of every slot. |
| Q-05 | Which Hebcal event categories count as public holidays, and how two events on one date are stored (the table keeps one row per date, REQ-HOL-03.5). | Closed (2026-12-13) by public-holidays design 4.1 and 4.2: Yom Tov days and Yom HaAtzma'ut (the statutory rest days); one row per date, names joined with "; ". |
| Q-06 | `.env.example` needs the nine additional variables of 9.2, and `.kiro/settings/mcp.json.example` must be created. This design does not write them. | Closed (team, 2026-12-12): variables added, `mcp.json.example` created (9.2). |
| Q-07 | Wording and layout of the Privacy Notice. | Closed (2026-12-12) by auth-and-roles design 7.2 (final wording and layout). |
| Q-08 | `domain-class.puml` additions of 5.4 and the PNG export of `component.puml`. | Closed (team, 2026-12-12): `domain-class.puml` updated (5.4); PNG exports of `domain-class` and `component` are made by the team. |
| Q-09 | Route R8 (`GET /employees`) is derived from the visibility matrix and not named by one requirement. Confirm it as part of `rule-engine`. | Closed (team, 2026-12-12): R8 confirmed as part of `rule-engine`. |
| Q-10 | Field-level request and response DTOs of every route. | Deferred to the feature design.md files |
| Q-11 | Compare Skill output with approved criteria and preserve the original response. | The [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md) documents a guided R3 run in Kiro and an R2 review. Other tables still need review. |

## Appendix A: Where each feature spec finds its cross-cutting design

| Feature spec | Sections of this document |
| --- | --- |
| auth-and-roles | 3.1, 3.2, 3.4, 3.5, 3.6, 8.2, 8.4, 8.7 |
| rule-engine | 2.4, 4.2 (L13 to L15), 5.3, 6.4, 10.2 |
| weekly-schedule | 4.2 (L01 to L07), 4.4, 4.5, 5.3, 6.2, 6.4, 8.8 |
| shift-handoffs | 3.7, 4.2 (L07 to L10), 4.5, 5.3, 6.4 |
| emergency-override | 3.1 (stage 5), 4.2, 6.3, 5.3 (`publication_override_employees`) |
| public-holidays | 4.2 (L17), 5.3, 6.2, 7 |
| hours-summary | 4.4, 5.3, 6.4 |
| audit-log | 4.1, 4.3, 5.3, 5.6, 6.5 |
| platform (NFR) | 10, 13 |
