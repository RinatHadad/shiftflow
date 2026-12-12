Version: 1.1

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-12 | Resolved open questions with team decisions; four NFRs lowered to Should | Team review of v1.0 |
| 2026-12-12 | Initial version of the cross-cutting non-functional requirements (`NFR-SEC`, `NFR-PRIV`, `NFR-CONC`, `NFR-REL`, `NFR-AUD`, `NFR-PERF`, `NFR-ACC`). | First requirements draft for the `platform` specification. |

# Requirements Document

## Introduction

This specification states the system-wide quality requirements of ShiftFlow that cut across the eight feature specifications. It uses only the NFR prefixes of `spec-conventions.md`: `NFR-SEC`, `NFR-PRIV`, `NFR-CONC`, `NFR-REL`, `NFR-AUD`, `NFR-PERF` and `NFR-ACC`.

The feature specifications already define the behavior. A requirement in this document states the quality that must hold for the whole system, names the `REQ-*` identifiers that implement it, and says how it is verified. It does not repeat the behavior of those requirements. The rules themselves are defined in the steering documents and are referenced, not redefined:

- `security-policies.md`: authentication, session, CSRF, CORS, lockout, the visibility matrix, secrets hygiene, PII boundaries, synthetic data and the MCP database boundary.
- `business-rules.md`: the time-based transitions, the handoff states, the Audit Log invariants and "an entry is saved together with the change it records".
- `tech.md`: the injectable clock, database-enforced concurrency, deterministic external fallback, the offline test discipline, the dependency audits and the Docker Compose runtime.
- `structure.md`: the API error conventions, `INTERNAL_ERROR`, the Check order and the layer boundaries.
- `mcp-integration.md`: the MCP token, read-only enforcement, the 5-second provider timeout, the 8-second backend call timeout and data hygiene.

The feature specifications that these requirements point to are:

- `auth-and-roles`: `REQ-AUTH-*`.
- `weekly-schedule`: `REQ-SCHED-*`.
- `rule-engine`: `REQ-RULE-*`.
- `shift-handoffs`: `REQ-HANDOFF-*`.
- `emergency-override`: `REQ-OVER-*`.
- `public-holidays`: `REQ-HOL-*`.
- `hours-summary`: `REQ-REPORT-*`.
- `audit-log`: `REQ-AUDIT-*`.

Every requirement has a **Verification** entry with one of three methods: an automated test, an audit tool run, or a manual check with a written result (a Verification Record). Items that steering and the request do not decide are listed under "Open Questions" at the end and are not decided here.

## Glossary

- **ShiftFlow System**: For this specification, the ShiftFlow backend and its HTTP API, the `shift-holiday-ops-mcp` service, the web frontend, the Docker Compose setup, and the repository content that is delivered with them.
- **User**, **Weekly Schedule**, **Shift Slot**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**, **Public Holiday**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Protected Endpoint**: Every endpoint of the backend API except the login endpoint and the health check endpoint, as defined by "Authorization (RBAC) & Visibility Matrix" in `security-policies.md`.
- **State-Changing Endpoint**: A Protected Endpoint that accepts `POST`, `PUT`, `PATCH` or `DELETE`.
- **Route Inventory**: The list of all routes that the backend API registers, taken from the running application (for example from its generated OpenAPI document), not from a hand-written list.
- **MCP Server**: The `shift-holiday-ops-mcp` service defined in `mcp-integration.md`.
- **MCP Token**: The environment-configured token that the MCP Server requires, as defined in `mcp-integration.md`.
- **Internal Detail**: A stack trace, a SQL error text, a file system path of the server, or the name of an internal module, class or database object.
- **Secret**: A password, a password hash, a signing key, a session token, a CSRF token, the MCP Token or a database credential.
- **Personal Contact Detail**: An email address or a personal phone number of a User.
- **Application Log**: The log output of the backend and of the MCP Server, including the log output that tests capture.
- **Concurrent Conflict**: A set of two or more requests submitted at the same time that try to change the same Shift Slot or the same Handoff Offer in ways that cannot all be saved, as in REQ-HANDOFF-22.1, REQ-SCHED-09.13 and REQ-OVER-14.
- **Worker Process**: One operating-system process that serves backend API requests.
- **Controllable Clock**: The injectable clock in `core/` that `tech.md` requires, which a test can set to any instant.
- **Failure Mode**: One of: the Holiday Provider times out (more than 5 seconds), the Holiday Provider returns an error, the Holiday Provider returns invalid data, the MCP Server cannot be reached, the MCP Server rejects the MCP Token, the backend call to the MCP Server takes more than 8 seconds.
- **Scheduling Flow**: Any of: creating a Weekly Schedule, adding or editing a Shift Slot, assigning an Employee, opening availability, submitting availability, publishing, offering/claiming/approving/rejecting/cancelling a Handoff Offer, applying an Emergency Override, and reading the hours summary or the Audit View.
- **Milestone Tag**: A Git tag named `m-requirements`, `m-design`, `m-skill`, `m-beta` or `m-final`, as defined in "Versioning" in `spec-conventions.md`.
- **Unresolved Finding**: A finding with severity high or critical that `pip-audit` or `npm audit` reports and that is neither fixed by a dependency change nor, when no fix is available, accepted by an ADR in `docs/decisions/` as in NFR-SEC-04.3.
- **Verification Record**: A written result of a manual check or of a tool run that contains the date, the Git commit hash, the person who ran it, the exact steps or command, and the outcome (pass or fail, with the evidence). Verification Records are stored in `docs/verification/`, one file per Milestone Tag (for example `docs/verification/m-beta.md`), as shown in `structure.md`.
- **Test Browser**: Chromium, the only browser in which the end-to-end tests and the manual accessibility checks of this specification run.
- **Synthetic Data**: Data created for development, testing and demonstration that describes no real person, as required by `security-policies.md`.
- **Reference Dataset**: The Synthetic Data set of NFR-PERF-01: one Weekly Schedule with 200 Shift Slots, each assigned to one of 30 Employees.

## Requirements

### NFR-SEC-01: Security Controls on Every Endpoint
**Priority:** Must
**User Story:** As an HR Admin, I want the authentication, authorization, CSRF, CORS, lockout and MCP controls to apply to every endpoint, so that no endpoint added later is left unprotected.

**Implemented by:** REQ-AUTH-03, REQ-AUTH-04, REQ-AUTH-05, REQ-AUTH-06, REQ-AUTH-09, REQ-AUTH-10, REQ-AUTH-11, REQ-AUTH-12, REQ-HOL-08, REQ-HOL-09.

**Verification:** Automated test. A test reads the Route Inventory from the running backend and runs the checks below for every route. A new route that the test cannot classify fails the test.

#### Acceptance Criteria
- **NFR-SEC-01.1 (Ubiquitous):** THE ShiftFlow System SHALL respond with HTTP `401` and the error code `UNAUTHENTICATED` to a request without a valid session on every Protected Endpoint in the Route Inventory, as specified in REQ-AUTH-10.
- **NFR-SEC-01.2 (Ubiquitous):** THE ShiftFlow System SHALL respond with HTTP `403` to a request from a System Role that the visibility matrix in `security-policies.md` marks `Forbidden` for that operation, on every Protected Endpoint, as specified in REQ-AUTH-11.
- **NFR-SEC-01.3 (Ubiquitous):** THE ShiftFlow System SHALL respond with HTTP `403` and the error code `CSRF_FAILED` to a request without a valid `X-CSRF-Token` header on every State-Changing Endpoint, as specified in REQ-AUTH-05.
- **NFR-SEC-01.4 (Ubiquitous):** THE ShiftFlow System SHALL answer a cross-origin request from an origin that is not the configured frontend origin without an `Access-Control-Allow-Origin` header for that origin, on every endpoint, as specified in REQ-AUTH-06.
- **NFR-SEC-01.5 (Ubiquitous):** THE ShiftFlow System SHALL apply the Check order of `structure.md` to every Protected Endpoint, as specified in REQ-AUTH-12.
- **NFR-SEC-01.6 (Ubiquitous):** THE ShiftFlow System SHALL make the lockout of REQ-AUTH-03, the session cookie attributes of REQ-AUTH-04 and the password protection of REQ-AUTH-09 apply to every login, with no login path that bypasses them.
- **NFR-SEC-01.7 (Ubiquitous):** THE ShiftFlow System SHALL reject with HTTP `401` every request to the MCP Server that has no MCP Token or a wrong MCP Token, for every tool and for any other path of the MCP Server, as specified in REQ-HOL-08.
- **NFR-SEC-01.8 (Ubiquitous):** THE ShiftFlow System SHALL leave all stored data unchanged after any call to the MCP Server, as specified in REQ-HOL-09.

### NFR-SEC-02: No Secrets in the Repository
**Priority:** Must
**User Story:** As an HR Admin, I want no credential or key stored in the repository, so that cloning or publishing the repository exposes no access.

**Implemented by:** none of the feature specifications. This requirement is based on "Secrets Hygiene" in `security-policies.md`, "Zero Secrets in Codebase" in `tech.md` and `mcp-integration.md`.

**Verification:** Automated test for NFR-SEC-02.1 to NFR-SEC-02.3. Audit tool run for NFR-SEC-02.4 and NFR-SEC-02.5 (gitleaks run through Docker) before each Milestone Tag, with the result in the Verification Record of that tag.

#### Acceptance Criteria
- **NFR-SEC-02.1 (Ubiquitous):** THE ShiftFlow System SHALL keep in Git, as the only files that hold environment configuration or MCP client configuration, `.env.example` and `.kiro/settings/mcp.json.example`, and SHALL NOT track a file named `.env` or `.kiro/settings/mcp.json`.
- **NFR-SEC-02.2 (Ubiquitous):** THE ShiftFlow System SHALL list `.env` and `.kiro/settings/mcp.json` in `.gitignore`.
- **NFR-SEC-02.3 (Ubiquitous):** THE ShiftFlow System SHALL contain only placeholder values in `.env.example` and `.kiro/settings/mcp.json.example`, so that a test that starts the application with those placeholders unchanged finds that no placeholder is a working credential of the test database or of the MCP Server.
- **NFR-SEC-02.4 (Event-Driven):** WHEN a Milestone Tag is created, THE ShiftFlow System SHALL contain no Secret in any tracked file and in any commit reachable from the tag, as shown by a secret scan of the tracked files and of the Git history with gitleaks run through Docker, whose result is recorded in the Verification Record of that tag.
- **NFR-SEC-02.5 (Ubiquitous):** THE ShiftFlow System SHALL have an ADR in `docs/decisions/` that records the choice of gitleaks run through Docker as the secret scan tool, as required by the change control of `tech.md`.

### NFR-SEC-03: No Internal Details in Any Response
**Priority:** Must
**User Story:** As an HR Admin, I want error responses to reveal nothing about the server internals, so that failures give an attacker no information.

**Implemented by:** REQ-AUTH-10.7, REQ-AUDIT-04.3, REQ-AUDIT-12, REQ-HOL-08.5, REQ-REPORT-09.6.

**Verification:** Automated test. For each route in the Route Inventory a test makes the service layer raise an unexpected exception, and a second test makes the database call fail. The tests then check the response body.

#### Acceptance Criteria
- **NFR-SEC-03.1 (Unwanted):** IF an unexpected failure occurs while the ShiftFlow System handles a request to any endpoint, THEN THE ShiftFlow System SHALL respond with HTTP `500` and the body `{"detail": {"code": "INTERNAL_ERROR", "message": "<text>"}}` and no other field, as defined in "Common error codes" in `structure.md`.
- **NFR-SEC-03.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT include an Internal Detail in the body, the headers or the status text of any response, for every status code from `400` to `599`, so that the response contains none of the strings `Traceback`, `sqlalchemy`, `psycopg`, `File "`, the working directory of the application, or the text of the failing SQL statement.
- **NFR-SEC-03.3 (Ubiquitous):** THE ShiftFlow System SHALL return every error response of the backend, including `HTTPException`, request validation errors, unknown routes and unsupported methods, in the `{"detail": {"code", "message"}}` format of `structure.md`.
- **NFR-SEC-03.4 (Ubiquitous):** THE ShiftFlow System SHALL return an error result of an MCP Tool that contains one of the codes `VALIDATION_ERROR`, `NOT_FOUND` or `PROVIDER_ERROR` and no Internal Detail, as specified in `mcp-integration.md` and REQ-HOL-08.5.

### NFR-SEC-04: Dependency Audits Before Each Milestone Tag
**Priority:** Must
**User Story:** As an HR Admin, I want known serious vulnerabilities in dependencies removed before each milestone, so that no submitted version ships a known high or critical flaw.

**Implemented by:** none of the feature specifications. This requirement is based on "Security Audits" in `tech.md`.

**Verification:** Audit tool run. Before each Milestone Tag, `pip-audit` runs against the locked Python dependencies and `npm audit --audit-level=high` runs against the locked frontend dependencies. The two outputs and the verdict are recorded in the Verification Record of that tag.

#### Acceptance Criteria
- **NFR-SEC-04.1 (Event-Driven):** WHEN a Milestone Tag is created, THE ShiftFlow System SHALL have zero Unresolved Findings in the output of `pip-audit` for the locked Python dependencies.
- **NFR-SEC-04.2 (Event-Driven):** WHEN a Milestone Tag is created, THE ShiftFlow System SHALL have zero Unresolved Findings in the output of `npm audit --audit-level=high` for the locked frontend dependencies.
- **NFR-SEC-04.3 (Event-Driven):** WHEN a high or critical finding has no available fix, THE ShiftFlow System SHALL accept it only through an ADR in `docs/decisions/` that names the finding (advisory identifier and affected package) and the reason.
- **NFR-SEC-04.4 (Unwanted):** IF a high or critical finding has an available fix, THEN THE ShiftFlow System SHALL count it as an Unresolved Finding until the dependency is changed, and an ADR SHALL NOT make it acceptable.

### NFR-PRIV-01: Data Minimization
**Priority:** Should
**User Story:** As an Employee, I want ShiftFlow to store only what scheduling and login need, so that my private data is not kept.

**Implemented by:** none of the feature specifications. This requirement is based on "Data Minimization" in `security-policies.md`.

**Verification:** Automated test. A test reads the table and column definitions of the database after all migrations are applied and compares them with the allowed list that the design document defines.

#### Acceptance Criteria
- **NFR-PRIV-01.1 (Ubiquitous):** THE ShiftFlow System SHALL store in the table of Users only the fields that `security-policies.md` allows: name, work email or identifier, password hash, System Role, Job Roles, and the `is_active` flag together with the technical identifiers that scheduling needs.
- **NFR-PRIV-01.2 (Ubiquitous):** THE ShiftFlow System SHALL have no table or column for payroll or bank details, national identity numbers, personal phone numbers or GPS data.
- **NFR-PRIV-01.3 (Ubiquitous):** THE ShiftFlow System SHALL fail the schema test of this requirement when a migration adds a column that is not on the allowed list of the design document.

### NFR-PRIV-02: Only User IDs in Audit Entries and Application Logs
**Priority:** Must
**User Story:** As an Employee, I want my name and email kept out of audit entries and logs, so that these records cannot be used to profile me.

**Implemented by:** REQ-AUDIT-06, REQ-HOL-14.1 to REQ-HOL-14.4.

**Verification:** Automated test. A test creates Users whose names and emails are unique marker strings, runs every Scheduling Flow with them, and searches all Audit Log Entries and all captured Application Log output for the markers.

#### Acceptance Criteria
- **NFR-PRIV-02.1 (Ubiquitous):** THE ShiftFlow System SHALL identify a User in every Audit Log Entry by user ID only.
- **NFR-PRIV-02.2 (Ubiquitous):** THE ShiftFlow System SHALL identify a User in every line of the Application Log by user ID only, so that the name and the email of a User appear in no Application Log line.
- **NFR-PRIV-02.3 (Ubiquitous):** THE ShiftFlow System SHALL identify every Employee in every result of the MCP Server, and in its log output, by employee ID only, as specified in REQ-HOL-14.

### NFR-PRIV-03: Secrets and Contact Details Never Logged
**Priority:** Must
**User Story:** As an HR Admin, I want passwords, tokens and contact details kept out of logs, so that reading a log never gives access to an account.

**Implemented by:** REQ-AUTH-09, REQ-HOL-14.4, REQ-HOL-14.5, REQ-HOL-07.4.

**Verification:** Automated test. A test logs in with a marker password, captures the session cookie, the CSRF token and the MCP Token, provokes errors and lockouts, and searches all captured Application Log output and all error responses for those values and for the password hash.

#### Acceptance Criteria
- **NFR-PRIV-03.1 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a password, a password hash, a session token, a CSRF token or the MCP Token to the Application Log, including at debug level.
- **NFR-PRIV-03.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a Personal Contact Detail to the Application Log.
- **NFR-PRIV-03.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include a Secret or a Personal Contact Detail in an error response of the backend or of the MCP Server.
- **NFR-PRIV-03.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT send an Employee name, a Personal Contact Detail or a Secret to the Holiday Provider, as specified in REQ-HOL-07, and a test that records every outbound request during all Scheduling Flows SHALL find none of them.

### NFR-PRIV-04: Synthetic Data Only
**Priority:** Must
**User Story:** As an HR Admin, I want only invented people in the seed data and the tests, so that no real person's data is ever stored in the project.

**Implemented by:** none of the feature specifications. This requirement is based on "Synthetic Data Only" in `security-policies.md` and the test discipline in `tech.md`.

**Verification:** Automated test for NFR-PRIV-04.1 and NFR-PRIV-04.2, and a manual check with a written result for NFR-PRIV-04.3 before the `m-beta` and `m-final` Milestone Tags, recorded in the Verification Record of that tag.

#### Acceptance Criteria
- **NFR-PRIV-04.1 (Ubiquitous):** THE ShiftFlow System SHALL give every email address in `backend/seeds/` and in the test factories an address in the reserved domain `example.com`.
- **NFR-PRIV-04.2 (Ubiquitous):** THE ShiftFlow System SHALL create all of its initial and demonstration data only from `backend/seeds/`.
- **NFR-PRIV-04.3 (Event-Driven):** WHEN a Milestone Tag of `m-beta` or `m-final` is prepared, THE ShiftFlow System SHALL pass a manual review of `backend/seeds/`, the test factories and the demonstration steps that finds no real person's name, email address or phone number, with the result recorded in the Verification Record of that tag.

### NFR-PRIV-05: Employee Privacy Boundaries Hold on Every Endpoint
**Priority:** Must
**User Story:** As an Employee, I want to see only my own schedule and the open offers I may claim, so that coworkers cannot see my hours or contact details.

**Implemented by:** REQ-AUTH-11, REQ-SCHED-14.6, REQ-HANDOFF-04, REQ-HANDOFF-18, REQ-REPORT-07, REQ-AUDIT-07, REQ-AUDIT-08.

**Verification:** Automated test. A test creates two Employees with different Job Roles, assigned shifts and Handoff Offers, calls every endpoint of the Route Inventory as each System Role, and searches each Employee response for the identifiers, names, emails and hours of the other Employee.

#### Acceptance Criteria
- **NFR-PRIV-05.1 (Ubiquitous):** THE ShiftFlow System SHALL NOT include in any response to an Employee the working hours, Shift Assignments, Availability Marks or qualifications of another Employee, as set by the `Own only` entries of the visibility matrix in `security-policies.md`.
- **NFR-PRIV-05.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT include a Personal Contact Detail of any other User in any response to an Employee.
- **NFR-PRIV-05.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include the identity of the Offering Employee in an `OPEN` Handoff Offer that is shown to a coworker, and SHALL include the Display Names only as defined in "PII Boundaries" in `security-policies.md`.
- **NFR-PRIV-05.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT return an Audit Log Entry or an audit view to an Employee.
- **NFR-PRIV-05.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT return a password hash in any response.

### NFR-PRIV-06: Privacy Notice Reachable on Every Screen
**Priority:** Must
**User Story:** As an Employee, I want to read what data managers can see and what is recorded from any screen, so that I know how my data is used.

**Implemented by:** REQ-AUTH-13.

**Verification:** Automated test (Playwright end-to-end, in the Test Browser) that visits every route of the frontend router once as each System Role and checks that the Privacy Notice is reachable.

#### Acceptance Criteria
- **NFR-PRIV-06.1 (Ubiquitous):** THE ShiftFlow System SHALL make the Privacy Notice reachable from every route of the frontend, for every System Role, with at most one activation of a visible link or button, as specified in REQ-AUTH-13.4.

### NFR-CONC-01: Exactly One Winner in a Concurrent Conflict
**Priority:** Must
**User Story:** As a Shift Manager, I want conflicting changes to resolve to one clear result, so that two people never both think they got the same shift.

**Implemented by:** REQ-HANDOFF-05, REQ-HANDOFF-22, REQ-SCHED-09.13, REQ-OVER-14.

**Verification:** Automated integration test against a dedicated test PostgreSQL database, as required by `tech.md`. For each scenario below the test starts 10 requests at the same time from a start barrier and repeats the scenario 20 times. Each repetition checks the numbers of winners and losers, the final state and the Audit Log Entries.

#### Acceptance Criteria
- **NFR-CONC-01.1 (Unwanted):** IF two or more requests of a Concurrent Conflict are submitted together, THEN THE ShiftFlow System SHALL accept exactly one of them with a `2xx` status and reject every other request with HTTP `409` and the error code `CONFLICT`.
- **NFR-CONC-01.2 (Ubiquitous):** THE ShiftFlow System SHALL cover at least these scenarios in the test: several claims of one `OPEN` Handoff Offer; a claim, an approval, a rejection and a cancellation of one Handoff Offer at the same time; two assignment changes to one Shift Slot; an Emergency Override and another change to the same Shift Slot; an Emergency Override and another change to the same Handoff Offer.
- **NFR-CONC-01.3 (Event-Driven):** WHEN a Concurrent Conflict has been processed, THE ShiftFlow System SHALL leave the stored data in exactly the state that the accepted request alone would have produced.
- **NFR-CONC-01.4 (Event-Driven):** WHEN a request of a Concurrent Conflict is rejected with HTTP `409`, THE ShiftFlow System SHALL create no Audit Log Entry and no other stored change for that request, as specified in REQ-AUDIT-03.3.
- **NFR-CONC-01.5 (Ubiquitous):** THE ShiftFlow System SHALL return HTTP `409` and never `500` to any request that loses a Concurrent Conflict, so that no repetition of the test returns a `5xx` status.

### NFR-CONC-02: Concurrency Safety With More Than One Worker Process
**Priority:** Should
**User Story:** As a Shift Manager, I want the one-winner guarantee to hold however the backend is started, so that scaling up the backend process count never causes a double booking.

**Implemented by:** REQ-HANDOFF-05, REQ-HANDOFF-22, REQ-SCHED-09.13, REQ-OVER-14. The database-enforced approach is required by "Database-Enforced Concurrency" in `tech.md`.

**Verification:** Automated test for NFR-CONC-02.1 and NFR-CONC-02.2 (integration test through the HTTP API of a backend started with 4 Worker Processes), and automated static test for NFR-CONC-02.3.

#### Acceptance Criteria
- **NFR-CONC-02.1 (Optional):** WHERE the backend runs with more than one Worker Process, THE ShiftFlow System SHALL meet NFR-CONC-01.1 to NFR-CONC-01.5 for requests that reach different Worker Processes.
- **NFR-CONC-02.2 (Ubiquitous):** THE ShiftFlow System SHALL let the number of backend Worker Processes be set by configuration documented in `.env.example`, with no code change.
- **NFR-CONC-02.3 (Ubiquitous):** THE ShiftFlow System SHALL hold no in-memory lock, in-memory set or in-memory counter as the only protection of a state change, so that a static test that searches `backend/app/` for lock objects of the Python standard library (`threading`, `multiprocessing` and `asyncio` locks) finds none in `api/`, `services/` and `repositories/`.
- **NFR-CONC-02.4 (Ubiquitous):** THE ShiftFlow System SHALL use 4 Worker Processes only as the value that the test of NFR-CONC-02.1 sets explicitly, and SHALL NOT treat 4 as a deployment default.

### NFR-REL-01: Holiday Provider and MCP Failures Never Block Scheduling
**Priority:** Must
**User Story:** As a Shift Manager, I want to keep planning when the holiday service is down, so that an outside outage never stops the week's schedule.

**Implemented by:** REQ-HOL-05, REQ-HOL-06, REQ-HOL-10, REQ-SCHED-01.9.

**Verification:** Automated integration test. The test stubs the Holiday Provider and the MCP Server (no real network call), injects each Failure Mode, and runs each Scheduling Flow. The expected status codes are those of the same flow when the holiday service works.

#### Acceptance Criteria
- **NFR-REL-01.1 (Unwanted):** IF any Failure Mode occurs, THEN THE ShiftFlow System SHALL complete every Scheduling Flow with the same HTTP status and the same Lifecycle State result as when holiday retrieval succeeds.
- **NFR-REL-01.2 (Unwanted):** IF any Failure Mode occurs, THEN THE ShiftFlow System SHALL return every Scheduling Flow response within 9 seconds of the request, which is the 8-second backend call limit of `mcp-integration.md` plus 1 second of processing.
- **NFR-REL-01.3 (Unwanted):** IF any Failure Mode occurs and Holiday Data is stored, THEN THE ShiftFlow System SHALL use the stored Holiday Dates for flagging and SHALL NOT change them, as specified in REQ-HOL-05.2.
- **NFR-REL-01.4 (Unwanted):** IF any Failure Mode occurs, THEN THE ShiftFlow System SHALL return no `5xx` status from a Scheduling Flow and SHALL leave every Lifecycle State transition independent of Holiday Data, as specified in REQ-HOL-06.6.
- **NFR-REL-01.5 (Ubiquitous):** THE ShiftFlow System SHALL start and run the application with the MCP Server stopped, so that all Scheduling Flows still pass the test of NFR-REL-01.1.

### NFR-REL-02: Test Suite Runs Offline
**Priority:** Should
**User Story:** As a team member, I want all tests to pass without internet access, so that review and live demonstration do not depend on the network.

**Implemented by:** none of the feature specifications. This requirement is based on "Test Discipline" in `tech.md`.

**Verification:** Automated test run. The backend and frontend test suites run once with outbound network access to non-local hosts blocked, and every test passes.

#### Acceptance Criteria
- **NFR-REL-02.1 (Ubiquitous):** THE ShiftFlow System SHALL pass the full backend test suite and the full frontend unit test suite with outbound network access to non-local hosts blocked.
- **NFR-REL-02.2 (Unwanted):** IF a test tries to open a connection to a non-local host, THEN THE ShiftFlow System SHALL make that test fail.

### NFR-REL-03: Time-Dependent Behavior Is Testable With a Controllable Clock
**Priority:** Must
**User Story:** As a team member, I want to set the clock in tests, so that locking, completion, expiry, lockout and staleness can be tested at their exact boundaries.

**Implemented by:** REQ-SCHED-05, REQ-AUTH-03, REQ-AUTH-04, REQ-HANDOFF-15, REQ-HOL-05.10.

**Verification:** Automated test. A static test checks the source, and boundary tests set the Controllable Clock.

#### Acceptance Criteria
- **NFR-REL-03.1 (Ubiquitous):** THE ShiftFlow System SHALL take the current time only from the Controllable Clock, so that a static test finds no call to the system clock (`datetime.now`, `datetime.utcnow`, `time.time`, or equivalent) in `backend/app/` outside the clock module in `core/`.
- **NFR-REL-03.2 (Ubiquitous):** THE ShiftFlow System SHALL keep `backend/app/domain/` free of any import of `core/` and of any system clock call, as required by `structure.md`.
- **NFR-REL-03.3 (Ubiquitous):** THE ShiftFlow System SHALL have, for each time-dependent behavior, a test that sets the Controllable Clock to the instant 1 second before, exactly at, and 1 second after its boundary and checks the result. The behaviors are: the lock deadline, `COMPLETED`, handoff expiry at shift start, the 15-minute lockout window, the 60-minute session expiry, and the 30-day holiday staleness limit.
- **NFR-REL-03.4 (Ubiquitous):** THE ShiftFlow System SHALL evaluate all of these behaviors on read or on mutation, with no background scheduler and no timer thread, as required by `tech.md`.

### NFR-REL-04: One-Command Start From a Fresh Clone
**Priority:** Must
**User Story:** As a reviewer, I want the whole system to start with one command after a fresh clone, so that I can review and demonstrate it without setup work.

**Implemented by:** none of the feature specifications. This requirement is based on "Orchestration & Local Runtime" in `tech.md`. The exact command is in `README.md`.

**Verification:** Manual check with a written result for NFR-REL-04.1 to NFR-REL-04.3, run on a clean clone before each Milestone Tag and recorded in the Verification Record of that tag. Automated test for NFR-REL-04.4 to NFR-REL-04.6.

#### Acceptance Criteria
- **NFR-REL-04.1 (Event-Driven):** WHEN a fresh clone of the repository is started with the single Docker Compose command of `README.md` after `.env.example` was copied to `.env` and no other file was changed, THE ShiftFlow System SHALL run the four services `frontend`, `backend`, `db` and `mcp`.
- **NFR-REL-04.2 (Event-Driven):** WHEN that command has been issued and the images are already built, THE ShiftFlow System SHALL answer the health check of the backend with a success status within 300 seconds, with the database migrations applied and the seed data loaded. The time to build or pull the images is not counted.
- **NFR-REL-04.3 (Event-Driven):** WHEN the health check succeeds, THE ShiftFlow System SHALL accept a login with a seeded account in a browser and show the page of that account's System Role.
- **NFR-REL-04.4 (Ubiquitous):** THE ShiftFlow System SHALL list in `.env.example` every environment variable that the backend, the MCP Server and the frontend read, so that a test that compares the settings classes with `.env.example` finds no variable that is read and not listed.
- **NFR-REL-04.5 (Event-Driven):** WHEN the backend starts for the first time and the database is empty, THE ShiftFlow System SHALL load the seed data from `backend/seeds/` automatically, with no separate command, so that the one-command start gives a usable demonstration.
- **NFR-REL-04.6 (Event-Driven):** WHEN the backend starts and the database already contains data, THE ShiftFlow System SHALL leave all stored data unchanged and SHALL NOT load the seed data again.

### NFR-AUD-01: Audit Completeness Across All Specifications
**Priority:** Must
**User Story:** As an HR Admin, I want every audited event to leave exactly one entry and nothing else to leave one, so that the Audit Log can be trusted.

**Implemented by:** REQ-AUDIT-01, REQ-AUDIT-02, REQ-AUDIT-03, REQ-SCHED-15, REQ-HANDOFF-20, REQ-OVER-09, REQ-RULE-07.7, REQ-RULE-07.10.

**Verification:** Automated test. A table-driven integration test is generated from the Action Names of REQ-AUDIT-02. A second test reads the Route Inventory.

#### Acceptance Criteria
- **NFR-AUD-01.1 (Event-Driven):** WHEN an action of the minimum recorded events in "Audit Log Invariants" in `business-rules.md` is completed, THE ShiftFlow System SHALL have created exactly one Audit Log Entry for it, with the five required fields `timestamp_utc`, `actor`, `action`, `entity` and `details`.
- **NFR-AUD-01.2 (Ubiquitous):** THE ShiftFlow System SHALL cover in that test every Action Name of REQ-AUDIT-02: `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED`, `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED`, `HANDOFF_EXPIRED`, `EMERGENCY_OVERRIDE` and `SCHEDULING_POLICY_UPDATED`, including the `SYSTEM` actor cases.
- **NFR-AUD-01.3 (Ubiquitous):** THE ShiftFlow System SHALL list every State-Changing Endpoint of the Route Inventory in the design document as audited or not audited, and the test SHALL fail for an endpoint that is in neither list.
- **NFR-AUD-01.4 (Unwanted):** IF a request ends with a status other than `2xx` on an audited endpoint, THEN THE ShiftFlow System SHALL leave the number of Audit Log Entries unchanged, as specified in REQ-AUDIT-03.

### NFR-AUD-02: An Entry Is Saved Together With Its Change
**Priority:** Must
**User Story:** As an HR Admin, I want a change and its audit entry saved together or not at all, so that no change is ever unrecorded and no entry describes a change that did not happen.

**Implemented by:** REQ-AUDIT-04, REQ-SCHED-10.6, REQ-HANDOFF-20.12, REQ-OVER-10.

**Verification:** Automated integration test with fault injection against the test PostgreSQL database. For each Action Name of REQ-AUDIT-02 the test forces the saving of the Audit Log Entry to fail, then checks the data. A second set of tests forces the saving of the change to fail after the entry was prepared.

#### Acceptance Criteria
- **NFR-AUD-02.1 (Unwanted):** IF the saving of an Audit Log Entry fails, THEN THE ShiftFlow System SHALL leave the change that the entry records unsaved and respond with HTTP `500` and the error code `INTERNAL_ERROR`, as specified in REQ-AUDIT-04.2 and REQ-AUDIT-04.3.
- **NFR-AUD-02.2 (Unwanted):** IF the saving of the change fails after the Audit Log Entry was prepared, THEN THE ShiftFlow System SHALL leave no Audit Log Entry for it.
- **NFR-AUD-02.3 (Ubiquitous):** THE ShiftFlow System SHALL apply NFR-AUD-02.1 and NFR-AUD-02.2 to every Action Name of REQ-AUDIT-02, including the entries written by a time-based transition on read.

### NFR-AUD-03: Audit Log Immutability
**Priority:** Must
**User Story:** As an HR Admin, I want no way to alter or remove audit entries through ShiftFlow, so that the history stays reliable.

**Implemented by:** REQ-AUDIT-05, REQ-AUDIT-06.2.

**Verification:** Automated test. A test calls every HTTP method on every audit-related path as each System Role, and compares a snapshot of all Audit Log Entries before and after a full run of the integration suite. A database-level test covers NFR-AUD-03.4.

#### Acceptance Criteria
- **NFR-AUD-03.1 (Ubiquitous):** THE ShiftFlow System SHALL respond with HTTP `405` and the error code `METHOD_NOT_ALLOWED` to every `PUT`, `PATCH` and `DELETE` request to an Audit Log Entry, for every System Role, as specified in REQ-AUDIT-05.3 to REQ-AUDIT-05.5.
- **NFR-AUD-03.2 (Ubiquitous):** THE ShiftFlow System SHALL keep every stored field of every Audit Log Entry equal to its value at creation, so that a snapshot taken after creation and a snapshot taken after the full integration suite match for every entry that existed in both.
- **NFR-AUD-03.3 (Ubiquitous):** THE ShiftFlow System SHALL have no code path in `api/`, `services/` and `repositories/` that updates or deletes a row of the Audit Log table, so that a static test finds none.
- **NFR-AUD-03.4 (Ubiquitous):** THE ShiftFlow System SHALL give the application's database user no `UPDATE` and no `DELETE` privilege on the Audit Log table, as required by "Audit Log Database Protection" in `security-policies.md`, so that an automated test which connects as that user and tries an `UPDATE` and a `DELETE` on an existing Audit Log Entry receives a database permission error for both and finds the entry unchanged.

### NFR-PERF-01: Whole-Schedule Validation Response Time
**Priority:** Must
**User Story:** As a Shift Manager, I want the validation of a full week to return quickly, so that I can fix problems while I plan.

**Implemented by:** REQ-RULE-05.2 (whole-schedule validation), REQ-SCHED-09.4 (Validation Findings), REQ-SCHED-10 (publication validation).

**Verification:** Automated performance test run against the Docker Compose setup on a developer laptop. The test is described below. Its result and the actual configuration of the laptop (processor, memory, operating system, and the resources given to Docker) are recorded in the Verification Record of the `m-beta` and `m-final` Milestone Tags. No minimum configuration is required.

**Measurement method:** The test loads the Reference Dataset (1 Weekly Schedule, 200 Shift Slots, 30 Employees, created by a documented seed or factory) into the Docker Compose database. A client on the same laptop sends the whole-schedule validation request over HTTP with a valid session. The elapsed time is measured by the client from sending the request until the whole response body is received. The client sends 30 requests one after another and discards the first 5 as warm-up. The remaining 25 measurements are compared with the limit. The test uses two variants of the Reference Dataset: one with no Violation and one with Violations of all four Rule Codes `R1_ROLE_MATCH` to `R4_WEEKLY_CAP`.

#### Acceptance Criteria
- **NFR-PERF-01.1 (Event-Driven):** WHEN a Shift Manager requests the validation of a Weekly Schedule with up to 200 Shift Slots and up to 30 Employees, THE ShiftFlow System SHALL return the complete result in 2.0 seconds or less, for each of the 25 measured requests of each dataset variant.
- **NFR-PERF-01.2 (Event-Driven):** WHEN a Shift Manager requests the publication of the Weekly Schedule of the Reference Dataset variant with Violations, THE ShiftFlow System SHALL return the HTTP `422` response of REQ-SCHED-10 in 2.0 seconds or less, for each of the 25 measured requests.
- **NFR-PERF-01.3 (Ubiquitous):** THE ShiftFlow System SHALL return in the validation of NFR-PERF-01.1 all Violations and not a subset, as specified in REQ-RULE-05.4, so that the time limit is met without stopping at the first Violation.

### NFR-ACC-01: Keyboard-Only Operation
**Priority:** Must
**User Story:** As a user who cannot use a mouse, I want every form and action to work with the keyboard, so that I can do all my tasks.

**Implemented by:** none of the feature specifications. The user interface conventions are in `tech.md`.

**Verification:** Automated test (Playwright end-to-end, in the Test Browser) for NFR-ACC-01.1 and NFR-ACC-01.2, which runs the core journeys of each System Role using keyboard events only. A manual check with a written result in the Test Browser for NFR-ACC-01.3 and NFR-ACC-01.4 on every route before the `m-beta` and `m-final` Milestone Tags, recorded in the Verification Record of that tag.

#### Acceptance Criteria
- **NFR-ACC-01.1 (Ubiquitous):** THE ShiftFlow System SHALL let a user reach and operate every form control, link, button and menu of every frontend route using only the Tab, Shift+Tab, Enter, Space, arrow and Escape keys.
- **NFR-ACC-01.2 (Ubiquitous):** THE ShiftFlow System SHALL let a user complete each of these journeys with the keyboard only, from login to the final confirmation: log in, submit availability, create and publish a Weekly Schedule, assign an Employee, offer, claim and approve a Handoff Offer, apply an Emergency Override with its justification, open the Audit View, and edit the Scheduling Policy.
- **NFR-ACC-01.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT trap the keyboard focus, so that the focus can always be moved out of any dialog or component with the keyboard.
- **NFR-ACC-01.4 (Ubiquitous):** THE ShiftFlow System SHALL give every button, link and control an accessible name that is not empty, including controls that show only an icon.

### NFR-ACC-02: Visible Label for Every Input
**Priority:** Must
**User Story:** As a user, I want every input field to show what it is for, so that I always know what to enter.

**Implemented by:** none of the feature specifications.

**Verification:** Automated test. A Playwright test in the Test Browser visits every frontend route, opens every dialog, and checks every `input`, `select` and `textarea` element.

#### Acceptance Criteria
- **NFR-ACC-02.1 (Ubiquitous):** THE ShiftFlow System SHALL give every `input`, `select` and `textarea` element of the frontend a label element that is programmatically associated with it and that is visible on the screen with non-empty text.
- **NFR-ACC-02.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT use placeholder text or a `title` attribute as the only label of an input.
- **NFR-ACC-02.3 (Ubiquitous):** THE ShiftFlow System SHALL show the label text in English, as set by "UI / UX Conventions" in `tech.md`.

### NFR-ACC-03: Visible Keyboard Focus
**Priority:** Should
**User Story:** As a keyboard user, I want to see which element has the focus, so that I know where I am on the page.

**Implemented by:** none of the feature specifications.

**Verification:** Automated test for NFR-ACC-03.1 (Playwright test in the Test Browser that focuses every focusable element of every route and reads its computed style). Manual check with a written result for NFR-ACC-03.2, made with the developer tools of the Test Browser and no accessibility library, before the `m-beta` and `m-final` Milestone Tags and recorded in the Verification Record of that tag.

#### Acceptance Criteria
- **NFR-ACC-03.1 (State-Driven):** WHILE an element of the frontend has the keyboard focus, THE ShiftFlow System SHALL show a focus indicator on it with an outline style other than `none` and an outline width of at least 2 CSS pixels.
- **NFR-ACC-03.2 (State-Driven):** WHILE an element of the frontend has the keyboard focus, THE ShiftFlow System SHALL show a focus indicator whose colour has a contrast ratio of at least 3:1 against the colours next to it.

## Out of Scope

- High availability, failover and redundant deployment.
- Horizontal scaling beyond the check of NFR-CONC-02 that the one-winner guarantee holds with more than one backend Worker Process.
- Production deployment, hosting, TLS certificate management and operations monitoring. The Docker Compose setup is for local review and demonstration.
- Penetration testing and any other external security assessment. The audits of NFR-SEC-04 and the automated tests of this specification are the only security verification.
- Load testing, stress testing and capacity planning beyond the single measurement of NFR-PERF-01.
- Response-time targets for screens and operations other than whole-schedule validation and publication validation.
- Accessibility requirements beyond keyboard operation, visible labels and visible focus (for example screen reader testing, a claim of conformance to a named accessibility standard, and right-to-left or other languages).
- Claims of compliance with labor-law or privacy statutes, as stated in "Explicit Non-Legal Compliance Boundary" in `security-policies.md`.
- Payroll, GPS or biometric attendance, external SMS or WhatsApp messaging, multi-branch or multi-tenant management, two-way shift swaps, automatic schedule generation, and background schedulers, as set by `product.md`.
- Behavior of the eight feature specifications. It is defined there and is not repeated here.

## Open Questions

7. **Allowed columns list (NFR-PRIV-01).** The exact list of allowed columns belongs to the design document and does not exist yet. Deferred to design.md.
9. **Application Log setup.** The log format, the logger names and the way tests capture the log output of the backend and of the MCP Server are not defined. NFR-PRIV-02 and NFR-PRIV-03 depend on them. Deferred to design.md.
10. **Audited and not audited endpoints (NFR-AUD-01.3).** Which State-Changing Endpoints are not audited (for example availability submission) is not listed in any steering file. The design document has to list them. Deferred to design.md.