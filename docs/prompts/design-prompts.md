# Design Prompts - ShiftFlow

Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-12 | Outcome of prompt 2b (rule-engine design v1.1 accepted); prompt 3 (auth-and-roles) | Next spec in the run order |
| 2026-12-12 | Outcome of prompt 2 and fix prompt 2b (rule-engine design v1.1); note for prompt 7 | rule-engine design review (ai-review-log #27) |
| 2026-12-12 | Outcome of prompt 1 and team decisions on the platform design; prompt 2 (rule-engine) with the common rules for every feature design | Platform design v1.1 accepted |
| 2026-12-12 | Initial version: design kickoff decisions and prompt 1 (platform architecture) | Design milestone (21 Dec 2026) |

## Team decisions taken before the design prompts

| # | Decision | Reason |
| --- | --- | --- |
| DD1 | Concurrency with row-level locks (SELECT ... FOR UPDATE) and partial unique indexes | Simple to explain and test; matches tech.md (database-enforced concurrency) |
| DD2 | Design diagrams: Mermaid inside design.md for ER, sequence and state; PlantUML for the system component diagram in docs/diagrams/ | Course allows Mermaid/UML and asks for editable sources; Mermaid renders in GitHub and Kiro without manual export |
| DD3 | Frontend: screen map in platform design plus mockups of the key screens | Presentation and reviewers can see the UI before implementation |
| DD4 | The backend stores holiday data; the MCP server only fetches and returns it | The MCP database user is read-only (steering fix, ai-review-log #24) |

## Run order

1 platform (architecture baseline) → 2 rule-engine → 3 auth-and-roles → 4 weekly-schedule → 5 shift-handoffs → 6 emergency-override → 7 audit-log → 8 public-holidays → 9 hours-summary → tasks.md for each spec.

## 1. platform (system architecture)

```text
Write the system-level design of ShiftFlow in .kiro/specs/platform/design.md. This is the
architecture baseline that the eight feature design.md files will reference, so it owns every
cross-cutting design decision; feature designs will only add their own components, endpoints and
flows.

Inputs (read all of them first):
- Steering: #product, #business-rules, #security-policies, #tech, #structure, #mcp-integration,
  #spec-conventions.
- Requirements: all nine .kiro/specs/*/requirements.md files, starting with
  .kiro/specs/platform/requirements.md (NFRs) and docs/requirements-overview.md.
- Existing diagrams: docs/diagrams/domain-class.puml, deployment.puml, use-case.puml.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Do not contradict steering or any requirement. Do not add behaviour that no requirement asks
  for. Where a requirement says "Deferred to design.md", decide it here (if it is cross-cutting)
  and name the requirement or Open Question you are closing.
- Every design element names the REQ-/NFR- IDs it implements.
- Diagrams: Mermaid inside design.md for ER, sequence and state diagrams. The system component
  diagram is PlantUML in docs/diagrams/component.puml (same skinparam style as
  docs/diagrams/deployment.puml); reference it from design.md.
- Files you may write: .kiro/specs/platform/design.md, docs/diagrams/component.puml and the ADR
  files listed in section 11. Nothing else.

Team decisions already taken (apply them, do not reopen them):
- Concurrency: row-level locks (SELECT ... FOR UPDATE) on the contested row inside the
  transaction, plus partial unique indexes for "at most one" rules (one Weekly Schedule per Work
  Week, at most one active Handoff Offer per Shift Slot, one Availability Submission per Employee
  per Shift Slot). No optimistic version columns, no in-memory locks.
- Holiday data: shift-holiday-ops-mcp fetches from Hebcal and returns the result; the backend
  validates and stores it with the application database user. The MCP server never writes.
- Audit: an Audit Log Entry is written by the service layer in the same database transaction as
  the change it records; the application database user has no UPDATE or DELETE privilege on the
  audit table.
- Time-based transitions (LOCKED, COMPLETED, handoff EXPIRED) are evaluated on read or mutation in
  the service layer, with the current time from the injectable clock in core/.
- Session: JWT in an httpOnly cookie as in #security-policies. CSRF: double-submit token; at login
  the backend sets a separate readable cookie holding a random token whose hash is a claim in the
  JWT, and every state-changing request must send the same value in X-CSRF-Token.
- MCP transport: Streamable HTTP from the official MCP Python SDK; the token is sent in the
  Authorization: Bearer header.
- Frontend: screen map in this design (mockups are produced separately).

Required sections of design.md:
1. Overview: purpose of this document and how feature designs use it.
2. Architecture: component view (reference component.puml) and the layer rules of #structure;
   a module map listing, for each feature spec, its modules in api/, services/, domain/,
   repositories/, models/, schemas/ and integrations/.
3. Request pipeline: authentication, CSRF check, System Role guard, visibility-scope check,
   validation, and how the "Check order" of #structure is enforced in code; error handling with
   one exception hierarchy mapped to the "Common error codes" and the error body of #structure.
4. Transactions, concurrency and time: unit of work per request, which rows are locked for each
   contested operation (claim, approval, assignment change, override, publication), the partial
   unique indexes, the injectable clock and where lazy transitions run.
5. Data model: Mermaid ER diagram and a table per database table (columns, types, nullability,
   constraints, indexes, owning spec). It must stay consistent with docs/diagrams/domain-class.puml;
   add only what requirements need (for example Job Role qualifications, failed-login tracking,
   holiday retrieval status per calendar year, audit table). Database users and grants (application
   user, read-only MCP user, audit table without UPDATE/DELETE).
6. API conventions: base path, JSON and naming style, UTC ISO 8601 timestamps, UUID IDs,
   pagination format, error body, HTTP status use; then an endpoint index (method, path, System
   Roles, owning spec) for all endpoints the nine specs require. Detailed request and response
   schemas belong to the feature designs.
7. MCP integration: server tools (names, inputs, outputs, errors), authentication, network
   placement, the backend client in integrations/, timeouts and fallback; trust boundaries.
8. Frontend architecture: routing per System Role, server state with TanStack Query, typed API
   client, CSRF header handling, error display. Screen map: one row per screen with route, System
   Roles, purpose, endpoints used and REQ IDs.
9. Deployment and configuration: Docker Compose services, ports, environment variables (match
   .env.example), migrations and automatic seed on first start, health check.
10. Non-functional design: one row per NFR (NFR-SEC-01 to NFR-ACC-03) saying which design element
    satisfies it and how it will be verified.
11. Design decisions and alternatives: one ADR file per decision in docs/decisions/, named
    ADR-001-<slug>.md to ADR-008-<slug>.md, each with Context, Decision, Alternatives considered
    (at least two, with their trade-offs), Consequences, and the REQ/NFR IDs involved:
    ADR-001 layered architecture with a pure domain layer; ADR-002 concurrency with row locks and
    partial unique indexes; ADR-003 JWT cookie session with double-submit CSRF; ADR-004
    time-based transitions on read or mutation; ADR-005 holiday retrieval through MCP with a
    backend-owned cache; ADR-006 audit immutability through same-transaction writes and database
    privileges; ADR-007 diagram formats (Mermaid in specs, PlantUML for system diagrams); ADR-008
    secret scanning with gitleaks through Docker. design.md lists them with one line each.
12. Risks: table of risk, likelihood, impact, mitigation, owner spec.
13. Testing strategy: unit, integration (test PostgreSQL), end-to-end (Playwright, Chromium),
    fake clock, MCP and Hebcal stubs, how test names carry REQ/NFR IDs.
14. Open Questions: only what this document cannot decide; mark each "Deferred to <spec>
    design.md" or "Team decision needed".

Do not write tasks.md.
```

### Outcome of prompt 1

Kiro wrote `platform/design.md` v1.0 (1,476 lines), `docs/diagrams/component.puml` and ADR-001 to ADR-008. Review: ai-review-log #25 and #26. Team decisions on its open questions:

| Question | Decision |
| --- | --- |
| Q-01 placeholders vs. working credentials | Placeholders work only with `APP_ENV=development`; refused in `production` |
| Q-02 `tzdata` | Added, ADR-009 |
| Q-03 unknown Rule Code next to a mismatch | Always `422 VALIDATION_ERROR`, checked before the set comparison; `409 CONFLICT` checks still win. emergency-override v1.2 (REQ-OVER-12.6 amended, REQ-OVER-12.8 added) |
| Q-06 `.env.example`, `mcp.json.example` | Updated by Claude (placeholders only) |
| Q-08 `domain-class.puml` | Updated by Claude; PNGs of `domain-class` and `component` rendered by the team |
| Q-09 `GET /employees` | Part of rule-engine |
| Q-04, Q-05, Q-07, Q-10 | Deferred to the feature designs |
| Q-11 | Deferred to the Skill milestone |

Also changed after review: ADR-002 now describes `NOWAIT` on contested rows. Platform design is v1.1.

## Common rules for prompts 2 to 9 (feature designs)

Every feature prompt below repeats these rules so that each can run in a new Kiro session:

- Platform design v1.1 is the baseline. Refer to it by section number; do not repeat or redefine it.
- Add nothing that platform design 1.2 forbids adding silently (table, column, route, role, environment variable, dependency, error code). If one is needed, list it under Open Questions as "Team decision needed".
- Keep the document short enough for every team member to explain it: target about 300 to 500 lines.
- Do not add a property-based testing library; it would be a new dependency. Correctness properties are verified with parametrized `pytest` boundary tests.
- Do not write `tasks.md` yet.

## 2. rule-engine

```text
This is the DESIGN phase of the existing spec .kiro/specs/rule-engine/. Its requirements.md
(v1.1) is already approved. Write .kiro/specs/rule-engine/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/rule-engine/requirements.md (REQ-RULE-01 to REQ-RULE-12).
- .kiro/specs/platform/design.md v1.1 - the architecture baseline. Especially: 2.4 module map
  (rule-engine row), 3.1 check stages, 4.2 locks L13 to L15, 5.3 tables job_roles,
  user_job_roles, scheduling_policy, 6.4 routes R1 to R11 and the note on S10, 8.8 screens
  SCR-26 and SCR-28, 10.2 validation performance design, Appendix A.
- Steering: #business-rules, #security-policies, #structure, #tech, #spec-conventions.
- The requirements of the specs that call the rule engine: weekly-schedule (assignment and
  whole-schedule validation), shift-handoffs (Claimant validation), emergency-override (named
  rule codes vs current violations), hours-summary (counted hours).

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.1 is the baseline: refer to it by section number ("per platform design
  4.2") and do not repeat or redefine it. Do not add a table, column, route, role, environment
  variable, dependency or error code that platform design does not list; if one is needed, put
  it under Open Questions as "Team decision needed".
- Every design element names the REQ-RULE / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement of this spec says
  "Deferred to design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document short enough for every team member to explain it: target about 300 to 500
  lines.
- Do not add a property-based testing library (it would be a new dependency under #tech).
  State correctness properties, and verify them with parametrized pytest boundary tests.
- Do not write tasks.md.

Required sections of design.md:
1. Overview: what the rule engine owns (R1 to R4, violation format, validation scopes,
   Scheduling Policy, Job Role catalogue, Qualifications) and who calls it.
2. Components: domain/rules.py, domain/violations.py, domain/policy.py,
   services/validation_service.py and the other services and API modules of the platform
   module map. For each: responsibility, public functions with typed signatures, inputs and
   outputs. domain/ receives "now" and all data as arguments (no clock, no database).
3. Rule algorithms: R1_ROLE_MATCH, R2_NO_OVERLAP, R3_MIN_REST, R4_WEEKLY_CAP - exact boundary
   handling (equality cases, intervals, which shifts count, Work Week boundaries in the
   Business Time Zone, daylight saving), and how complete violation reporting works
   (REQ-RULE-05, REQ-RULE-06). Include a small worked example per rule.
4. Validation scopes: assignment, whole Weekly Schedule, Claimant - the call made by each
   caller (weekly-schedule, shift-handoffs, emergency-override), what data is loaded and in
   which queries (platform design 10.2), and the result type.
5. Scheduling Policy: read and update flow, validation of the three values, applicability of a
   change (REQ-RULE-09), lock L-number used, audit entry (who writes it, same transaction).
6. Job Roles and Qualifications: create, rename, deactivate with its guard, reactivate, add and
   remove Qualification; locks used; which actions are audited and which are not (as in platform
   design 6.4).
7. API details for routes R1 to R11: request and response DTOs (field names and types), success
   status, and the error cases per route in the platform check order.
8. Sequence diagrams (Mermaid): (a) assignment validation called by weekly-schedule,
   (b) Scheduling Policy update with audit entry, (c) Job Role deactivation rejected by the guard.
9. Screens SCR-26 and SCR-28: fields, actions, read-only view for the Shift Manager, error display.
10. Correctness properties of R1 to R4 (for example: the result does not depend on the order in
    which shifts are passed in; the same input always gives the same violations in the same
    order; an Employee with no shifts has no violations) with the requirement IDs they check.
11. Testing: unit boundary tests per rule (the tables of requirements.md), integration tests for
    the routes and locks, and the NFR-PERF-01 timing test; test names carry the REQ IDs.
12. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 2

Kiro wrote `rule-engine/design.md` v1.0 (525 lines). Review: ai-review-log #27. Team decisions:

| Point | Decision |
| --- | --- |
| Policy value `8.0` | Rejected with `422`; only JSON integers. REQ-RULE-07.5 example updated (rule-engine requirements v1.2) |
| Employee's own Qualifications (REQ-RULE-12.9) | "My Job Roles" panel on SCR-10 (platform design v1.2, 8.8) |
| Design open question 1 (MCP loading, `ViolationRead` omission) | Both exceptions written into platform design v1.2 (2.4 and 6.1) |
| Design open question 3 (`SCHEDULING_POLICY_UPDATED` details) | Passed to prompt 7 (audit-log) |
| Kiro's own choices (R3 neighbours, R4 week of local start date, same-value update audited, idempotent deactivate and reactivate, `409` for a duplicate Qualification, `404` for removing a missing one, MCP parity test) | Accepted |
| Missing SCR-27 | Claude's prompt omitted it; added by prompt 2b |

**Note for prompt 7 (audit-log):** the `details` of `SCHEDULING_POLICY_UPDATED` is `{"old": {...}, "new": {...}}`, each with `min_rest_hours`, `weekly_hour_cap` and `lock_offset_hours` (rule-engine design, Scheduling Policy).

### 2b. rule-engine fix (same session or a new one)

```text
Update .kiro/specs/rule-engine/design.md from Version 1.0 to 1.1 with a change log line. Change
only this file. Read first: .kiro/specs/rule-engine/requirements.md v1.2 and
.kiro/specs/platform/design.md v1.2 (change log, 2.4, 6.1, 8.8).

Team decisions on the review of v1.0:
1. Policy values: keep StrictInt. REQ-RULE-07.5 v1.2 now lists `8.0` as rejected; cite it in 7.1
   and in the Policy test row.
2. Add section 9.3 for screen SCR-27 `/staff/job-roles` (routes R3 to R7; REQ-RULE-10, 11), in the
   same table format as 9.1 and 9.2: table of Job Roles with status, HR Admin actions (create,
   rename, deactivate, reactivate), read-only view for the Shift Manager, the 409 guard message
   of R6 ("Job Role is required by N future Shift Slots."), duplicate-name 409, 422 field errors,
   success messages, query keys to invalidate (`['job-roles']`, `['employees']`), code files.
3. Add section 9.4 for the "My Job Roles" panel on SCR-10 `/employee/schedule` (platform 8.8 v1.2):
   read-only list of the Employee's own Job Roles from R9 with the Employee's own id from the
   current user (A4), inactive roles marked "(inactive)", empty state text, loading and error
   states, no edit controls (REQ-RULE-12.9, 12.11).
4. Open Question 1 is closed by platform design v1.2 (2.4 and 6.1): remove it from Open
   Questions and change the sentence in 7.3 that refers to it.
5. Open Question 2 is closed by the panel of item 3: remove it.
6. Open Question 3 stays, marked "Passed to audit-log design (design-prompts.md, prompt 7)".
7. Update 1.3 (Requirement coverage) and the Testing Strategy for the two screens (one
   Playwright check that an Employee sees own Job Roles and no other Employee's).

Rules: do not change anything else; keep every REQ ID reference; keep the document under about
560 lines. Do not write tasks.md.
```

### Outcome of prompt 2b

`rule-engine/design.md` v1.1 (548 lines) accepted without changes. Kiro added SCR-27 (9.3) and the "My Job Roles" panel (9.4, query key `['qualifications', userId]`), closed open questions 1 and 2, updated the baseline versions in 1.1 and added a Playwright check for SCR-27 that was not asked for (kept).

## 3. auth-and-roles

Platform design already decides most of this spec (3.1, 3.2, 3.4, 3.5, 3.6, 4.2 L16, 5.3, 8.2, 8.4, 8.7), so this design is expected to be short.

```text
This is the DESIGN phase of the existing spec .kiro/specs/auth-and-roles/. Its requirements.md
(v1.1) is already approved. Write .kiro/specs/auth-and-roles/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/auth-and-roles/requirements.md (REQ-AUTH-01 to REQ-AUTH-13).
- .kiro/specs/platform/design.md v1.2 - the architecture baseline. Especially: 2.3 core/security.py,
  2.4 module map (auth-and-roles row), 3.1 and 3.2 check stages and how the order is enforced,
  3.4 authentication, session and CSRF (it already closes requirements open questions 2, 3 and
  12), 3.5 CORS, 3.6 error handling, 3.8 application log, 4.2 lock L16, 5.3 tables users and
  failed_logins, 5.7 seed data, 6.4 routes A1 to A4, 8.2 routing per System Role, 8.4 API client
  and CSRF header, 8.7 privacy notice, 8.8 screens SCR-01 to SCR-04, 14.2 Q-07, Appendix A.
- .kiro/specs/rule-engine/design.md v1.1 as an example of the expected format and length.
- Steering: #security-policies, #structure, #tech, #product, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.2 is the baseline: refer to it by section number and do not repeat or
  redefine it. In particular, do not restate 3.4; add only what it leaves open. Do not add a
  table, column, route, role, environment variable, dependency or error code that platform design
  does not list; if one is needed, put it under Open Questions as "Team decision needed".
- Every design element names the REQ-AUTH / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement of this spec says
  "Deferred to design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document short: target about 250 to 400 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns, what platform design already decides (with section numbers),
   and a requirement coverage table (REQ-AUTH-01 to 13 -> section).
2. Components: domain/lockout.py, services/auth_service.py, the repositories, api/auth.py and
   api/health.py, and how the System Role guard of every route uses this spec's current-user
   dependency. Public functions with typed signatures; domain/ receives "now" as an argument.
3. Lockout algorithm (REQ-AUTH-03): the sliding window and lock duration from
   #security-policies, exact equality cases (attempt exactly at the window edge, exactly at
   locked_until), what is stored and deleted in failed_logins and users.locked_until, behaviour
   for unknown, deactivated and locked accounts, concurrency under L16. A small worked timeline.
4. Login, logout and current user: one sequence diagram each for successful login, failed login
   that triggers the lock, and a state-changing request with CSRF check; the generic failure
   message and equal response time (REQ-AUTH-02).
5. Account state on every request (REQ-AUTH-10): deactivation or System Role change during a
   session, and what the next request returns.
6. Seed accounts (REQ-AUTH-01): which demo accounts exist per System Role (synthetic names,
   example.com emails), how SEED_ACCOUNT_PASSWORD is used, idempotent seeding on restart.
7. Screens: SCR-01 login (fields, generic error, lockout message without revealing whether the
   account exists, redirect per role), SCR-02 privacy notice with the final English wording and
   layout (closes requirements open question 14 and platform Q-07; base the text on
   #security-policies and #product: which personal data is stored, why, who sees it, retention,
   no real PII in seeds), SCR-03 redirect, SCR-04 not found, and the session-expired behaviour of
   the SPA (platform 8.4).
8. Correctness properties (for example: the order of failing checks matches REQ-AUTH-12 for every
   combination; an attempt during a lock never extends it) with requirement IDs.
9. Testing: unit tests for the lockout timeline with the fake clock (1 second before, at and after
   each limit), integration tests for login, logout, me, CSRF, CORS, RBAC matrix against the
   route table, timing comparison for REQ-AUTH-02, and Playwright journeys for login per role and
   the privacy link. Test names carry REQ IDs.
10. Open Questions: only what this document cannot decide.
```
