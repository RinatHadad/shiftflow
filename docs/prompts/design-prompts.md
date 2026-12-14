# Design Prompts - ShiftFlow

Version: 1.19

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-13 | Outcome of prompt 10 for platform; the per-spec prompts are written out in full | platform tasks review (ai-review-log #37) |
| 2026-12-13 | Prompt 10 (tasks.md for every spec) | Team decision: tasks.md per spec plus a wave plan (`docs/task-plan.md`) at the Design milestone |
| 2026-12-13 | Outcome of prompt 9b; cross-check of all designs | All designs written (ai-review-log #36) |
| 2026-12-13 | Outcome of prompt 9 and fix prompt 9b (hours-summary design v1.1) | hours-summary design review (ai-review-log #35) |
| 2026-12-13 | Outcome of prompt 8b (public-holidays design v1.1 accepted); prompt 9 (hours-summary) | Last feature in the run order |
| 2026-12-13 | Outcome of prompt 8 and fix prompt 8b (public-holidays design v1.1) | public-holidays design review (ai-review-log #34) |
| 2026-12-13 | Outcome of prompt 7b (audit-log design v1.1 accepted); prompt 8 (public-holidays) | Next spec in the run order |
| 2026-12-13 | Outcome of prompt 7 and fix prompt 7b (audit-log design v1.1) | audit-log design review (ai-review-log #33) |
| 2026-12-13 | Outcome of prompt 6b (emergency-override design v1.1 accepted); prompt 7 (audit-log) | Next spec in the run order |
| 2026-12-13 | Outcome of prompt 6 and fix prompt 6b (emergency-override design v1.1); note for prompt 7 | emergency-override design review (ai-review-log #32) |
| 2026-12-13 | Outcome of prompt 5b (shift-handoffs design v1.1 accepted, platform design v1.5); prompt 6 (emergency-override) | Next spec in the run order |
| 2026-12-13 | Outcome of prompt 5 and fix prompt 5b (shift-handoffs design v1.1); notes for prompts 6 and 7 | shift-handoffs design review (ai-review-log #30) |
| 2026-12-13 | Outcome of prompt 4b (weekly-schedule design v1.1 accepted); prompt 5 (shift-handoffs) | Next spec in the run order |
| 2026-12-13 | Outcome of prompt 4 and fix prompt 4b (weekly-schedule design v1.1); hook notes for prompts 5, 6, 8 | weekly-schedule design review (ai-review-log #29) |
| 2026-12-13 | Outcome of prompt 3b (auth-and-roles design v1.1 accepted); prompt 4 (weekly-schedule) | Next spec in the run order |
| 2026-12-12 | Outcome of prompt 3 and fix prompt 3b (auth-and-roles design v1.1) | auth-and-roles design review (ai-review-log #28) |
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

### Outcome of prompt 3

Kiro wrote `auth-and-roles/design.md` v1.0 (512 lines; over the 400 target because of the notice text, the timeline and the test tables, accepted). Review: ai-review-log #28.

| Point | Decision |
| --- | --- |
| Open question 1: `core/` needs `SystemRole` | Accepted: `core/routing.py` and `core/security.py` may import `domain/enums.py` only (platform design v1.3, 2.2) |
| Open question 2: `X-Request-ID` not readable by the SPA | Accepted: exposed header (platform design v1.3, 3.5) |
| Open question 3: lock timeout on login | Accepted: generic `401`, stores nothing (platform design v1.3, 3.6) |
| Kiro's choices (failure exactly 15:00 old is outside the window, unlocked at `locked_until`, deletion of old rows at each failure, dummy verification, deactivated User `401`, 1 HR + 2 SM + 8 Employees seeded once, non-dismissible Employee banner) | Accepted |
| Seed HR Admin "Rina Hadad" | Too close to team member Rinat Hadad; replaced (prompt 3b) |
| Notice sentence on failed login attempts | Reworded (prompt 3b) |

### 3b. auth-and-roles fix (same session or a new one)

```text
Update .kiro/specs/auth-and-roles/design.md from Version 1.0 to 1.1 with a change log line.
Change only this file. Read first: the change log of .kiro/specs/platform/design.md v1.3 and its
sections 2.2, 3.5 and 3.6.

Team decisions on the review of v1.0:
1. Open Questions 1, 2 and 3 are accepted as proposed and are now written into platform design
   v1.3 (2.2: core/routing.py and core/security.py may import domain/enums.py; 3.5: exposed header
   X-Request-ID; 3.6: lock timeout on the login route gives the generic 401). Remove them from
   Open Questions (write "None." if nothing is left), and change the references in 2.7 and 3.4
   to cite platform 2.2 and 3.6 v1.3. Change "platform design v1.2" to v1.3 in 1.1.
2. Seed accounts (section 6): "Rina Hadad" is almost the name of a team member. Replace all eleven
   names with clearly invented names that match no team member (Rinat Hadad, Daniela Grouz,
   Shay Shalom) and no well-known person. Keep the emails, roles and counts.
3. Privacy Notice (7.2), first section: replace the sentence about failed login attempts with:
   "Failed login attempts are kept only to protect your account. Attempts older than 15 minutes
   are deleted at the next failed attempt, and all of them are deleted when you log in
   successfully."

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 3b

`auth-and-roles/design.md` v1.1 accepted without changes: Open Questions "None.", eleven invented seed names that match no team member, the reworded notice sentence, references to platform design v1.3. Platform Q-07 (Privacy Notice wording) is now closed by auth-and-roles design 7.2; its status in platform 14.2 is updated with the next platform version.

## 4. weekly-schedule

The largest feature (17 requirements, 137 criteria), so the length target is higher than for the other features.

```text
This is the DESIGN phase of the existing spec .kiro/specs/weekly-schedule/. Its requirements.md
(v1.2) is already approved. Write .kiro/specs/weekly-schedule/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/weekly-schedule/requirements.md (REQ-SCHED-01 to REQ-SCHED-17).
- .kiro/specs/platform/design.md v1.3 - the architecture baseline. Especially: 2.4 module map
  (weekly-schedule row), 3.1 check stages, 3.7 privacy by DTO, 4.1 unit of work, 4.2 locks L01 to
  L07, 4.3 constraints, 4.4 clock and time zone, 4.5 lazy transitions (settle), 5.3 tables
  weekly_schedules, shift_slots, availability_submissions, publication_override_employees,
  6.2 shared response shapes, 6.3 Emergency Override request shape, 6.4 routes S1 to S14,
  8.8 screens SCR-10, SCR-11, SCR-20, SCR-21, SCR-22, 10.2 validation performance, 14.2 Q-04,
  Appendix A.
- .kiro/specs/rule-engine/design.md v1.1 (validation_service interface, scopes, ViolationRead).
- The requirements of the specs this one calls or is called by: emergency-override (override on
  S7 and S9), shift-handoffs (auto-cancel of an active offer when a Shift Manager changes the
  assignment), audit-log (SCHEDULE_PUBLISHED, SCHEDULE_LOCKED, SCHEDULE_COMPLETED), public-holidays
  (holiday flags and retrieval started by S2), hours-summary (cap snapshot).
- .kiro/specs/auth-and-roles/design.md v1.1 as an example of the expected format.
- Steering: #business-rules, #security-policies, #structure, #tech, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.3 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, environment variable, dependency or error
  code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- The override part of S7 and S9 belongs to emergency-override: design here only the hook (where
  the override request enters, what weekly-schedule passes and gets back), not the override rules.
  The same for the handoff auto-cancel (shift-handoffs) and the holiday retrieval (public-holidays).
- Every design element names the REQ-SCHED / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 450 to 650 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns and what it delegates (rule-engine, emergency-override,
   shift-handoffs, audit-log, public-holidays), and a requirement coverage table (REQ-SCHED-01 to
   17 -> section).
2. Components: the domain modules (lifecycle.py, shift_slot.py), the five services and the
   repositories of the module map. Public functions with typed signatures; domain/ receives "now",
   the time zone and the policy as arguments.
3. Lifecycle (REQ-SCHED-01, 04, 05, 06): Mermaid state diagram DRAFT -> OPEN_FOR_AVAILABILITY ->
   PUBLISHED -> LOCKED -> COMPLETED with the actor (Shift Manager or SYSTEM) and the guard of each
   transition; the lock deadline computed from the lock offset at transition time; the exact end
   instant of a Work Week and the "exactly at" case (closes platform Q-04); how the settle step of
   platform 4.5 runs these transitions and writes their audit entries; what is allowed and refused
   in each state, as a table.
4. Shift Slots (REQ-SCHED-02, 03): add, edit, delete in each state; the invariants and week
   membership with their equality cases, including slots that cross midnight, the end of the week
   and a daylight-saving change.
5. Assignments (REQ-SCHED-09, 12): assign, reassign, unassign per lifecycle state; which
   rule-engine scope is called and whether a violation is a finding (save succeeds) or a block
   (422); the Availability Warning; the auto-cancel hook to shift-handoffs; the override hook; locks
   (L05) and the order of steps in one transaction.
6. Publication (REQ-SCHED-04, 10, 11, 15): validation of the whole schedule, the cap snapshot,
   the SCHEDULE_PUBLISHED audit entry and its details, the override hook, lock L06.
7. Availability (REQ-SCHED-07, 08, 17): the window, submit and replace a mark, the Employee view
   and the Shift Manager and HR Admin views; lock L04.
8. Staffing Gaps (REQ-SCHED-13).
9. Visibility (REQ-SCHED-14): one DTO per audience (platform 3.7); what an Employee, a Shift
   Manager and an HR Admin get from S1 and S3 in each state.
10. Findings on successful saves (REQ-SCHED-16; closes requirements open question 14): the response
    shape for Validation Findings and Availability Warnings, consistent with platform 6.2.
11. API details for S1 to S14 (closes requirements open question 15): request and response DTOs
    (field names and types), success status, and the error cases per route in the platform check
    order.
12. Sequence diagrams (Mermaid): (a) assignment in PUBLISHED that is blocked by a violation,
    (b) publication with validation, cap snapshot and audit entry, (c) a read that settles a due
    LOCKED transition.
13. Screens: SCR-20, SCR-21 (editor for the Shift Manager, read-only for the HR Admin), SCR-22,
    SCR-11, and the schedule part of SCR-10: what each shows per state, actions, findings and
    warnings display, error display, query keys to invalidate.
14. Correctness properties (for example: no state is ever skipped or reversed; a transition happens
    at most once and writes exactly one audit entry; a refused request changes nothing) with
    requirement IDs.
15. Testing: unit tests for the lifecycle and slot invariants with the fake clock (1 second before,
    at and after each deadline), integration tests for every route, every lock of L01 to L07 and the
    settle step, the NFR-PERF-01 timing test, and Playwright journeys for create, add slots, open
    availability, submit availability, assign and publish. Test names carry REQ IDs.
16. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 4

Kiro wrote `weekly-schedule/design.md` v1.0 (644 lines). Review: ai-review-log #29.

| Point | Decision |
| --- | --- |
| Platform Q-04, end of a Work Week | Accepted: next Sunday `00:00` local, half-open; `COMPLETED` at `now >` that instant and `now >` every slot end. Platform 14.2 updated (v1.4) |
| Requirements open questions 14 and 15 | Closed by design sections 10 and 11 |
| Cap changed between validation and snapshot (noted by Kiro) | L06 also takes the policy row `GUARD_SHARE` (platform design v1.4) |
| `availability_service` used rule-engine's repository | Through `qualification_service.employees_holding` (rule-engine design v1.2) |
| S10 in every state; Employee gets header and no slots from S3 in `OPEN_FOR_AVAILABILITY`; S11 empty outside `PUBLISHED`/`LOCKED`; zero slots `422 VALIDATION_ERROR`; `business_timezone` and `start_date` in DTOs | Accepted |

**Hook notes for the next prompts.** weekly-schedule design 2.5 calls these functions. Each callee design adopts them or proposes a change:
- Prompt 5 (shift-handoffs): `handoff_service.lock_active_offer_for_slot`, `cancel_for_assignment_change`, `settle_offers`.
- Prompt 6 (emergency-override): `override_service.decide` and `apply`, `OverrideOutcome` (`NOT_REQUESTED`, `NORMAL_ACTION`, `ACCEPTED`).
- Prompt 8 (public-holidays): `holiday_service.ensure_years`, `holiday_dates`, `status_for_years`.

### 4b. weekly-schedule fix (same session or a new one)

```text
Update .kiro/specs/weekly-schedule/design.md from Version 1.0 to 1.1 with a change log line.
Change only this file. Read first: the change logs of .kiro/specs/platform/design.md v1.4 and
.kiro/specs/rule-engine/design.md v1.2, platform 4.2 (L06, GUARD_SHARE) and the
qualification_service row of rule-engine design 2.

Team decisions on the review of v1.0:
1. Snapshot race: platform design v1.4 adds the scheduling_policy row GUARD_SHARE, taken last, to
   L06. Add it to step 2 of 6.1 and to 6.3, and replace the sentence in 6.2 about HR Admin changing
   the cap between the two reads: validation and the snapshot now read the same cap, because a
   policy update (L13) waits for the publication to commit. Add a concurrency test: policy update
   started between validation and snapshot waits, and the snapshot equals the cap validation used.
2. Section 2.5 and 7.3: replace qualification_repository.employees_holding with
   qualification_service.employees_holding(session, job_role_id) of rule-engine design v1.2
   (platform 2.2: another feature only through its services).
3. Open Question 1: the rule-engine part is closed by rule-engine design v1.2. The rest stays, marked
   "Passed to the shift-handoffs, emergency-override and public-holidays designs
   (design-prompts.md, prompts 5, 6 and 8)".
4. Change the baseline references from platform design v1.3 to v1.4 and from rule-engine design
   v1.1 to v1.2 (not in the v1.0 change log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 4b

`weekly-schedule/design.md` v1.1 (646 lines) accepted without changes: policy row `GUARD_SHARE` in L06 with a concurrency test, `qualification_service.employees_holding`, Open Question 1 passed to prompts 5, 6 and 8, baselines platform v1.4 and rule-engine v1.2. Backticks checked after Kiro's PowerShell repair: balanced on every line.

## 5. shift-handoffs

```text
This is the DESIGN phase of the existing spec .kiro/specs/shift-handoffs/. Its requirements.md
(v1.2) is already approved. Write .kiro/specs/shift-handoffs/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/shift-handoffs/requirements.md (REQ-HANDOFF-01 to REQ-HANDOFF-22).
- .kiro/specs/platform/design.md v1.4 - the architecture baseline. Especially: 2.4 module map
  (shift-handoffs row), 3.1 check stages, 3.7 privacy by DTO, 4.1 unit of work, 4.2 locks L07 to
  L10 and L12, 4.3 constraints (uq_handoff_offers_active_slot), 4.5 lazy transitions (settle),
  5.3 table handoff_offers, 6.1 paging, 6.3 Emergency Override request shape, 6.4 routes H1 to H10,
  8.8 screens SCR-12, SCR-13, SCR-23, Appendix A.
- .kiro/specs/weekly-schedule/design.md v1.1: section 2.5 (hooks this spec must provide:
  handoff_service.lock_active_offer_for_slot, cancel_for_assignment_change, settle_offers), 3.4
  (settle of schedules), 5.2 (where S7 calls the hooks).
- .kiro/specs/rule-engine/design.md v1.2: the Claimant validation scope (REQ-RULE-05.3).
- The requirements of emergency-override (override on approval, REQ-OVER-02.4) and audit-log
  (HANDOFF_APPROVED, HANDOFF_REJECTED, HANDOFF_CANCELLED, HANDOFF_EXPIRED).
- .kiro/specs/weekly-schedule/design.md v1.1 as an example of the expected format.
- Steering: #business-rules, #security-policies, #structure, #tech, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.4 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, environment variable, dependency or error
  code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- Adopt the three hook signatures of weekly-schedule design 2.5 as written. If one must change,
  keep it and list the change under Open Questions as "Team decision needed: change to
  weekly-schedule design 2.5".
- The override part of H8 belongs to emergency-override: design here only the hook, as
  weekly-schedule design 5.2 does for S7 (override_service.decide and apply).
- Every design element names the REQ-HANDOFF / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 400 to 600 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns and what it delegates (rule-engine, emergency-override,
   weekly-schedule, audit-log), and a requirement coverage table (REQ-HANDOFF-01 to 22 -> section).
2. Components: domain/handoff.py, handoff_service.py, handoff_repository.py, api module and
   schemas of the module map, plus the hooks provided to weekly-schedule. Public functions with
   typed signatures; domain/ receives "now" as an argument.
3. Offer lifecycle: Mermaid state diagram OPEN -> CLAIMED -> APPROVED, with REJECTED, CANCELLED
   (cancellation_source EMPLOYEE or SYSTEM) and EXPIRED; actor and guard of every transition;
   terminal states and no return to OPEN (REQ-HANDOFF-17); a table of what each action does in
   each state.
4. Creating and claiming (REQ-HANDOFF-01 to 06): eligibility checks in check order, one active
   offer per slot, visibility of open offers by Job Role (never the offerer's identity before a
   claim), the atomic claim (L08).
5. Approval (REQ-HANDOFF-07 to 10): Claimant re-validation scope, transfer of the assignment in
   one transaction with the audit entry, the override hook, lock L09 and the order of steps.
6. Rejection, cancellation and automatic cancellation (REQ-HANDOFF-11 to 14): reason rules, who may
   cancel, and the SYSTEM cancellation called by weekly-schedule S7 (the hooks of section 2).
7. Expiry (REQ-HANDOFF-15, 16): the exact instant (shift start, equality case), the settle step of
   offers (L12) and when it runs (H routes, weekly-schedule S7 and S9, reads), why locking a
   schedule does not expire offers.
8. Views (REQ-HANDOFF-18, 19): one DTO per audience (platform 3.7); what an Employee sees before and
   after a claim; Shift Manager and HR Admin lists with filters and paging (closes requirements open
   question 12 together with section 9).
9. API details for H1 to H10: request and response DTOs (field names and types), success status,
   and the error cases per route in the platform check order.
10. Audit entries (REQ-HANDOFF-20): action, actor, entity and details for each of the four actions;
    same transaction as the change.
11. Concurrency (REQ-HANDOFF-22): every pair of competing actions on one offer (claim vs claim,
    claim vs cancel, approve vs reject, approve vs expiry, cancel vs assignment change) and who wins.
12. Sequence diagrams (Mermaid): (a) claim and approval with re-validation, (b) approval blocked by a
    violation, (c) SYSTEM cancellation during a Shift Manager assignment change, (d) expiry settled
    on read.
13. Screens SCR-12, SCR-13, SCR-23: what each shows, actions, error display, query keys to
    invalidate.
14. Correctness properties (for example: at most one active offer per slot; an offer never returns
    to OPEN; every terminal transition writes exactly one audit entry) with requirement IDs.
15. Testing: unit tests for the state machine and expiry with the fake clock (1 second before, at
    and after shift start), integration tests for every route, every lock of L07 to L10 and L12, the
    hooks called by weekly-schedule, and Playwright journeys for offer, claim, approve and reject.
    Test names carry REQ IDs.
16. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 5

Kiro wrote `shift-handoffs/design.md` v1.0 (646 lines). Review: ai-review-log #30.

| Point | Decision |
| --- | --- |
| Open question 1: H8 writes the assignment through weekly-schedule's repository | Through `assignment_service.lock_slot_for_handoff` and `transfer_by_handoff` (weekly-schedule design v1.2, 2.5a) |
| Open question 4: expired offers missing from the Audit View until read | The Audit View settles first (note for prompt 7) |
| Open questions 2 and 3 | Passed to prompts 6 and 7 (notes below) |
| Kiro's choices (lists settle every due offer, H3 not paged, trim then 500-character limit, `403` before `409` with immutable inputs, two extra settle entry points) | Accepted |

**Note for prompt 6 (emergency-override):** adopt `CoveredAction.APPROVE_HANDOFF` and `OverrideTarget(slot, claimant, offer)` for H8 (shift-handoffs design 5.2 and 5.4), next to the weekly-schedule hooks.

**Note for prompt 7 (audit-log):** (1) define the `details` models of `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED` and `HANDOFF_EXPIRED` (shift-handoffs design 10). (2) Before U1 reads, call `handoff_service.settle_all_due_offers()` and `lifecycle_service.settle_due_schedules()`, so the Audit View includes every SYSTEM transition that is already due (team decision on shift-handoffs open question 4).

### 5b. shift-handoffs fix (same session or a new one)

```text
Update .kiro/specs/shift-handoffs/design.md from Version 1.0 to 1.1 with a change log line.
Change only this file. Read first: the change log and section 2.5a of
.kiro/specs/weekly-schedule/design.md v1.2.

Team decisions on the review of v1.0:
1. Open Question 1: handoff_service does not use shift_slot_repository. In 5.2 step 5 lock the slot
   with assignment_service.lock_slot_for_handoff(session, slot_id) (same position in the L09 order),
   and in 5.3 write the transfer with assignment_service.transfer_by_handoff(session, slot_id=...,
   claimant_id=..., via_override=(outcome is ACCEPTED)). Update 2.6 (calls made to other specs) and
   sequence diagram (a). Remove Open Question 1.
2. Open Question 4: the team decided that the Audit View settles due offers and schedules before it
   reads (audit-log design will call settle_all_due_offers and settle_due_schedules). Change 7.3 to
   say so and mark the question "Closed: Audit View settles first (audit-log design, prompt 7)".
3. Open Questions 2 and 3 stay, marked "Passed to emergency-override design (prompt 6)" and
   "Passed to audit-log design (prompt 7)".
4. Change the baseline reference from weekly-schedule design v1.1 to v1.2 (not in the v1.0 change
   log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 5b

`shift-handoffs/design.md` v1.1 accepted without changes. Kiro asked whether H1 must also lock the slot through weekly-schedule's service. Platform design v1.5 (2.2) now states the rule exactly: another feature's data is **changed** only through its service; a feature's own repository may **read and lock** another feature's rows in the lock order of 4.2. H1 stays as written. ai-review-log #31.

## 6. emergency-override

```text
This is the DESIGN phase of the existing spec .kiro/specs/emergency-override/. Its requirements.md
(v1.2) is already approved. Write .kiro/specs/emergency-override/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/emergency-override/requirements.md (REQ-OVER-01 to REQ-OVER-14).
- .kiro/specs/platform/design.md v1.5 - the architecture baseline. Especially: 2.2 layer rules,
  2.4 module map (emergency-override row), 3.1 check stages and the note on stage 5 (decision on
  Q-03: an unknown Rule Code gives 422 before the set comparison), 4.1 unit of work, 4.2 locks L05,
  L06 and L09, 5.3 tables publication_override_employees and shift_slots.assigned_via_override,
  6.2 shared response shapes, 6.3 Emergency Override request shape (it closes requirements open
  question 14 for the request; field-level success responses are decided here), 6.4 routes S7, S9
  and H8, 8.8 screens SCR-21 and SCR-23, Appendix A.
- The callers of this spec, whose hook signatures you must adopt:
  - .kiro/specs/weekly-schedule/design.md v1.2: 2.5 (override_service.decide and apply,
    OverrideOutcome NOT_REQUESTED, NORMAL_ACTION, ACCEPTED), 5.2 (S7 steps), 6.1 (S9 steps).
  - .kiro/specs/shift-handoffs/design.md v1.1: 5.2 and 5.4 (H8 steps, CoveredAction.APPROVE_HANDOFF,
    OverrideTarget(slot, claimant, offer)), open question 2.
- .kiro/specs/rule-engine/design.md v1.2: Violation, the four Rule Codes and the three scopes.
- The requirements of audit-log (EMERGENCY_OVERRIDE) and hours-summary (how it reads
  publication_override_employees and assigned_via_override).
- .kiro/specs/shift-handoffs/design.md v1.1 as an example of the expected format.
- Steering: #business-rules, #security-policies, #structure, #tech, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.5 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, environment variable, dependency or error
  code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- Adopt the hook signatures of weekly-schedule design 2.5 and shift-handoffs design 5.2 and 5.4 as
  written, including CoveredAction.APPROVE_HANDOFF and OverrideTarget. If one must change, keep it
  and list the change under Open Questions as "Team decision needed: change to <design> <section>".
- This spec owns no route: it is called inside S7, S9 and H8. Design the override decision and its
  writes, not the routes themselves.
- Every design element names the REQ-OVER / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 300 to 450 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns (the decision, the EMERGENCY_OVERRIDE entry,
   publication_override_employees, the assigned_via_override flag) and what the callers own, and a
   requirement coverage table (REQ-OVER-01 to 14 -> section).
2. Components: domain/override.py, services/override_service.py,
   repositories/publication_override_repository.py, schemas/override.py of the module map. Public
   functions with typed signatures (decide, apply, OverrideOutcome, CoveredAction, OverrideTarget);
   domain/ receives "now" as an argument.
3. Decision algorithm: one table per Covered Action (S7 assignment, S9 publication, H8 approval)
   and per schedule state, with the exact order of checks inside stage 5 and the 422 checks
   (recognition, completeness, confirmation, justification, unknown Rule Code before the set
   comparison per REQ-OVER-12.8, named set vs current Violation set, past slot, COMPLETED, DRAFT and
   OPEN_FOR_AVAILABILITY). Which outcome each case returns and which error it raises.
4. Writes on ACCEPTED (REQ-OVER-08 to 11): the EMERGENCY_OVERRIDE entry and its details model,
   publication_override_employees for S9, assigned_via_override for S7 and H8, the handoff
   cancellation after an override assignment change; all in the caller's transaction.
5. Concurrency (REQ-OVER-14): what happens when the Violations change between re-validation and
   save, under the caller's locks L05, L06 and L09.
6. Success responses (closes the field-level part of requirements open question 14): what S7, S9
   and H8 return when an override is applied (override_applied, the overridden Rule Codes).
7. Sequence diagrams (Mermaid): (a) S7 in LOCKED with an accepted override, (b) S9 with a named set
   that does not match (409 OVERRIDE_MISMATCH), (c) H8 with an accepted override.
8. Screens: the override dialog used on SCR-21 (assignment and publication) and SCR-23 (approval):
   when it opens (after a 422 RULE_VIOLATION), how the Rule Codes are pre-filled from the
   Violations, confirmation checkbox, justification field with counter, error display, query keys
   to invalidate.
9. Correctness properties (for example: an override never applies to a past slot or a COMPLETED
   schedule; every applied override writes exactly one EMERGENCY_OVERRIDE entry; a rejected override
   changes nothing) with requirement IDs.
10. Testing: unit tests for the decision table (every row), integration tests through S7, S9 and H8
    with the fake clock (1 second before, at and after slot start), the concurrency case of
    REQ-OVER-14, and one Playwright journey per Covered Action. Test names carry REQ IDs.
11. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 6

Kiro wrote `emergency-override/design.md` v1.0 (546 lines). Review: ai-review-log #32. All its open questions were technical gaps in the agreed hooks; Claude fixed them in the caller designs as defaults:

| Open question | Decision | Where |
| --- | --- | --- |
| 1. `apply` cannot get the trimmed Justification | `OverrideOutcome` becomes a frozen dataclass (`kind`, `justification`, `rule_codes`); no state on the service | weekly-schedule design v1.3 (2.5), shift-handoffs design v1.2 (5.4) |
| 2. `decide` needs slot start times for S9 | Caller fills `OverrideTarget.slot_starts` | weekly-schedule design v1.3 (2.5, 6.1) |
| 3. Flag on an accepted unassignment in `LOCKED` | `assigned_via_override` only when a new Employee is assigned | weekly-schedule design v1.3 (5.1) |
| 4. `overridden_rule_codes` in results | Added to S7, S9 and H8 results | platform design v1.6 (6.2), both caller designs |
| 6. `422` raised from the stage-5 step | Allowed: a step may raise an error of its own or a later stage | platform design v1.6 (3.1) |
| 5. `EMERGENCY_OVERRIDE` details model | Passed to prompt 7 | note below |

`CoveredAction.ASSIGN` (Kiro's name) accepted.

**Note for prompt 7 (audit-log), added:** (3) register the `EMERGENCY_OVERRIDE` details model of emergency-override design 4.2.

### 6b. emergency-override fix (same session or a new one)

```text
Update .kiro/specs/emergency-override/design.md from Version 1.0 to 1.1 with a change log line.
Change only this file. Read first: the change logs of .kiro/specs/platform/design.md v1.6,
.kiro/specs/weekly-schedule/design.md v1.3 and .kiro/specs/shift-handoffs/design.md v1.2, and
platform 3.1 (note on stage 5) and 6.2.

Team decisions on your open questions (already written into those designs):
1. OverrideOutcome is a frozen dataclass with kind (NOT_REQUESTED, NORMAL_ACTION, ACCEPTED),
   justification (trimmed, or None) and rule_codes. decide returns it; apply reads the Justification
   from it. Remove the per-request instance state from 2.2, and update 2.1, 3.2, 3.6 and the
   sequence diagrams.
2. For PUBLISH the caller fills OverrideTarget.slot_starts (weekly-schedule design v1.3, 2.5 and 6.1
   step 5). Keep D4 as you wrote it.
3. assigned_via_override is true only when the outcome is ACCEPTED and the new Employee is not null
   (weekly-schedule design v1.3, 5.1). Update 4.4, the S7 table in 3.3 (unassignment in LOCKED:
   flag false) and Property 10.
4. overridden_rule_codes is in the results of S7, S9 and H8 (platform design v1.6, 6.2). Section 6
   now cites platform 6.2 instead of proposing the field.
5. Platform 3.1 v1.6 allows the 422 of D7 inside the stage-5 step. Change the text that refers to
   this question.
6. Remove Open Questions 1, 2, 3, 4 and 6 (keep the numbers of the rest stable and add one line
   saying which were decided in v1.1). Question 5 stays, marked "Passed to audit-log design
   (design-prompts.md, prompt 7)"; question 7 stays.
7. Change the baselines to platform design v1.6, weekly-schedule design v1.3 and shift-handoffs
   design v1.2 (not in the v1.0 change log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 6b

`emergency-override/design.md` v1.1 accepted without changes. Checked: `OverrideOutcome` dataclass, no service state, flag rule with the new S7 row 10 (unassignment in `LOCKED`: entry written, flag false), open questions 5 and 7 left, the testing reference now points to question 7 (the skill), which is correct; backticks balanced.

## 7. audit-log

The three notes collected for this prompt (from prompts 3, 5 and 6) are in the "Inputs" and in sections 4 and 5 below.

```text
This is the DESIGN phase of the existing spec .kiro/specs/audit-log/. Its requirements.md (v1.1)
is already approved. Write .kiro/specs/audit-log/design.md only. Do not change requirements.md,
steering or any other file.

Inputs (read all of them first):
- .kiro/specs/audit-log/requirements.md (REQ-AUDIT-01 to REQ-AUDIT-12).
- .kiro/specs/platform/design.md v1.6 - the architecture baseline. Especially: 2.4 module map
  (audit-log row: AuditWriter and AuditViewService), 3.1 check stages, 3.7 privacy by DTO, 4.1 unit
  of work (rule 4: entry in the same transaction), 4.3 constraints (uq_audit_once_per_entity),
  4.5 lazy transitions (settle), 5.3 table audit_log_entries (seq), 5.6 database users and grants
  (no UPDATE or DELETE for the application user), 6.1 paging, 6.2 Audit view shape (closes the
  platform part of requirements open question 11), 6.4 routes U1 to U5, 6.5 route table and audit
  classes, 8.8 screen SCR-25, ADR-006, Appendix A.
- The writers of entries and the details each one defines:
  - rule-engine design v1.2: SCHEDULING_POLICY_UPDATED, details {"old": {...}, "new": {...}} with
    min_rest_hours, weekly_hour_cap, lock_offset_hours.
  - weekly-schedule design v1.3: SCHEDULE_PUBLISHED ({"weekly_hour_cap_at_publish": n}),
    SCHEDULE_LOCKED, SCHEDULE_COMPLETED; lifecycle_service.settle_due_schedules().
  - shift-handoffs design v1.2, section 10: HANDOFF_APPROVED, HANDOFF_REJECTED, HANDOFF_CANCELLED,
    HANDOFF_EXPIRED; handoff_service.settle_all_due_offers().
  - emergency-override design v1.1, section 4.2: EmergencyOverrideDetails for EMERGENCY_OVERRIDE.
- .kiro/specs/auth-and-roles/design.md v1.1 (Display Names, current user) and
  .kiro/specs/emergency-override/design.md v1.1 as an example of the expected format.
- Steering: #security-policies (Audit Log Database Protection, visibility matrix), #business-rules,
  #structure, #tech, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.6 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, environment variable, dependency or error
  code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- Adopt the details shapes the writer designs already define. If one must change, keep it and list
  the change under Open Questions as "Team decision needed: change to <design> <section>".
- Every design element names the REQ-AUDIT / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 300 to 450 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns (AuditWriter, the Audit View, the append-only protection, the
   details registry) and what the writers own, and a requirement coverage table (REQ-AUDIT-01 to 12
   -> section).
2. Components: AuditWriter.record (signature as the writers already call it), AuditViewService,
   audit_repository, schemas/audit.py and schemas/audit_details.py, the api module. Public functions
   with typed signatures.
3. The action catalogue: one row per action (the nine of REQ-AUDIT-02), with writer spec, actor
   type (USER or SYSTEM), entity_type, entity_id and the details model. The registry that maps an
   action to its details model and rejects an unknown action or wrong details at write time.
4. Writing (REQ-AUDIT-01, 03, 04, 06): same transaction as the change, timestamp from the injected
   clock, seq, user IDs only (no names, no email), what happens when the insert fails (rollback,
   500), uq_audit_once_per_entity for SYSTEM transitions.
5. Reading, the Audit View U1 (REQ-AUDIT-07 to 11; closes requirements open question 11):
   - Settle first (team decision on shift-handoffs open question 4): after the role check of
     stage 2 and before reading, U1 calls handoff_service.settle_all_due_offers() and
     lifecycle_service.settle_due_schedules(), each in its own transactions, so every SYSTEM
     transition that is already due is in the result.
   - Visibility by System Role (a Shift Manager never sees SCHEDULING_POLICY_UPDATED; Employees get
     403), filters, paging and order (timestamp, then seq), Display Names resolved at read time
     (REQ-AUDIT-09; a deactivated user keeps the name), how each details model is shown.
   - Request and response DTOs, success status and error cases in the platform check order.
6. Append-only protection (REQ-AUDIT-05): the four 405 routes U2 to U5, the database grants of
   platform 5.6, and the test that the application user cannot UPDATE or DELETE.
7. Sequence diagrams (Mermaid): (a) an audited change with its entry in one transaction and a failed
   insert that rolls both back, (b) U1 that settles a due offer and then lists it.
8. Screen SCR-25: filters, table columns, details display per action, paging, empty state, error
   display, read-only.
9. Correctness properties (for example: every saved audited change has exactly one entry; no entry
   exists for a refused request; a Shift Manager never receives a policy entry) with requirement
   IDs.
10. Testing: table-driven test over the route table (every audited route writes exactly one entry of
    the right action, every refused request writes none), a test per details model, visibility and
    filter tests, the database grant test, and one Playwright journey for SCR-25. Test names carry
    REQ IDs.
11. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 7

Kiro wrote `audit-log/design.md` v1.0 (534 lines). Review: ai-review-log #33.

| Point | Decision |
| --- | --- |
| Open question 1: no U1 row in platform 4.5 | Added (platform design v1.7) |
| Open question 2: U1 parses its query before settling | Accepted and written into platform 3.2 v1.7; the `CheckPipeline` test assertion now allows a later stage, as 3.1 v1.6 says |
| Open question 3: a name typed into the rejection reason or the Justification | Team decided: hint "Do not write names or contact details." under both inputs; REQ-AUDIT-06.1 covers the fields the System fills (audit-log requirements v1.2, REQ-AUDIT-06.4; `security-policies.md`; shift-handoffs design v1.3, 13.3; emergency-override design v1.2, 8) |
| Kiro's choices (`details_users` next to `details`, write-time registry, `from` or `to` alone, `405` for any id, ORM guard, reference "rule-engine 5") | Accepted |

### 7b. audit-log fix (same session or a new one)

```text
Update .kiro/specs/audit-log/design.md from Version 1.0 to 1.1 with a change log line. Change
only this file. Read first: the change logs of .kiro/specs/audit-log/requirements.md v1.2 and
.kiro/specs/platform/design.md v1.7, platform 3.2 item 4 and 4.5 ("Where it runs first").

Team decisions on your open questions:
1. Open Questions 1 and 2 are written into platform design v1.7 (U1 row in 4.5; U1 parses first
   in 3.2). Cite them where the design refers to these questions, and remove the questions.
2. Open Question 3: the team chose the hint. REQ-AUDIT-06.1 (requirements v1.2) now covers the
   actor and the details fields the System fills, and new REQ-AUDIT-06.4 requires the hint "Do not
   write names or contact details." under the rejection reason and the Justification (shown on
   SCR-23 and in the override dialog, owned by shift-handoffs design v1.3 and emergency-override
   design v1.2). Update the coverage table (06.4 -> those two designs), the writing section and
   the Correctness Property about user IDs so they match, and remove the question.
3. Open Questions then reads "None." unless something new remains.
4. Change the baselines to platform design v1.7, audit-log requirements v1.2, shift-handoffs design
   v1.3 and emergency-override design v1.2 (not in the v1.0 change log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 7b

`audit-log/design.md` v1.1 accepted without changes: open questions "None.", REQ-AUDIT-06.4 mapped to shift-handoffs 13.3 and emergency-override 8, platform v1.7 cited. Kiro's choice to leave the hint tests to the two screen designs is correct.

## 8. public-holidays

This spec also owns the MCP server `shift-holiday-ops-mcp` (platform 2.4), so the design is larger than its 14 requirements suggest.

```text
This is the DESIGN phase of the existing spec .kiro/specs/public-holidays/. Its requirements.md
(v1.1) is already approved. Write .kiro/specs/public-holidays/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/public-holidays/requirements.md (REQ-HOL-01 to REQ-HOL-14).
- .kiro/specs/platform/design.md v1.7 - the architecture baseline. Especially: 2.4 module map
  (public-holidays row and the mcp_server/ package), 3.6 error handling (HolidayRetrievalFailed),
  4.1 rule 5 (external calls outside a transaction), 4.2 lock L17, 4.3 uq_public_holidays_date,
  5.3 tables public_holidays and holiday_retrievals, 5.5 column allowlist, 5.6 MCP database user,
  6.2 Holiday data shape, 6.4 route P1, 7.1 to 7.5 (MCP server, tools, network, backend client,
  fallback and staleness), 8.8 screen SCR-21 (holiday status), 9.1 and 9.2 (mcp container,
  variables), 13.3 stubs and offline guard, 14.2 Q-05, ADR-005, Appendix A.
- .kiro/specs/weekly-schedule/design.md v1.3, section 2.5: the hooks this spec must provide
  (holiday_service.ensure_years, holiday_dates, status_for_years), and 8 (Staffing Gaps).
- .kiro/specs/rule-engine/design.md v1.2: evaluate_scope and the MCP parity test (the diagnostic
  tool check_rule_violations calls the same domain function).
- .kiro/settings/mcp.json.example and .env.example (names only; never real values).
- .kiro/specs/audit-log/design.md v1.1 as an example of the expected format.
- Steering: #mcp-integration (Runtime Rules), #security-policies, #tech, #structure,
  #business-rules, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.7 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, tool, environment variable, dependency or
  error code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- Adopt the three hook signatures of weekly-schedule design 2.5 as written. If one must change, keep
  it and list the change under Open Questions as "Team decision needed: change to weekly-schedule
  design 2.5".
- The MCP server is read-only (MCP user of platform 5.6) and stores nothing; the backend stores
  holiday data (decision DD4, ADR-005). Hebcal output is untrusted input.
- Every design element names the REQ-HOL / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 450 to 600 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns (holiday retrieval, storage, flags, staleness, Manual Refresh, the
   MCP server and its three tools) and what it delegates, and a requirement coverage table
   (REQ-HOL-01 to 14 -> section).
2. Components: services/holiday_service.py, holiday_repository.py, integrations/ (HolidayLookup
   protocol and MCP client), api/public_holidays.py, schemas, and the mcp_server/ package (server,
   auth, tools, provider). Public functions with typed signatures, including the three hooks.
3. Retrieval flow (REQ-HOL-01, 02, 06): retrieval at schedule creation (after the S2 commit,
   outside any transaction), Manual Refresh P1, which calendar years are fetched (a week across a
   year boundary), time limits (5 s MCP to Hebcal, 8 s backend to MCP), and why scheduling is never
   blocked.
4. Storage and validation (REQ-HOL-03; closes platform Q-05): which Hebcal categories count as
   public holidays, how two events on one date are stored, validation of every field of the
   untrusted response, replace-by-year under lock L17, a year with zero holidays.
5. Holiday Shift flag (REQ-HOL-04): computed at read time from the local start date; a slot across
   midnight; the DTO field of platform 6.2.
6. Fallback, No-Data Warning and Staleness Indicator (REQ-HOL-05): the exact staleness rule and its
   equality case, the payloads (closes the payload part of requirements open question 14), what
   SCR-21 shows in each case.
7. MCP server (REQ-HOL-07 to 14): transport and Bearer authentication, the three tools
   (public-holiday lookup, staffing gap check, rule violation check) with names, input and output
   schemas, input validation, read-only enforcement, the parity of the two diagnostic tools with the
   backend functions, output privacy (no names, no contact details), outbound data minimization to
   Hebcal, error codes from #mcp-integration.
8. API details for P1 and the holiday fields in S2 and S3: request and response DTOs, success status,
   error cases in the platform check order.
9. Sequence diagrams (Mermaid): (a) S2 with a successful retrieval, (b) Manual Refresh with Hebcal
   down (stored data kept, failed attempt recorded), (c) Kiro calling check_rule_violations.
10. Screen: the holiday part of SCR-21 (flags on slots, No-Data Warning, Staleness Indicator, Manual
    Refresh button for the Shift Manager, result messages).
11. Correctness properties (for example: a failed retrieval never deletes stored dates; the MCP
    server never writes; a diagnostic tool returns the same Violations as the backend for the same
    data) with requirement IDs.
12. Testing: unit tests for parsing and validation of Hebcal responses (recorded fixtures, no
    network), staleness with the fake clock, integration tests for S2, P1, L17 and the fallback with
    a stub provider, MCP tool tests (auth, input validation, read-only user, parity), the offline
    guard, and one Playwright journey for Manual Refresh. Test names carry REQ IDs.
13. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 8

Kiro wrote `public-holidays/design.md` v1.0 (610 lines). Review: ai-review-log #34.

| Point | Decision |
| --- | --- |
| Which days are public holidays (platform Q-05) | Team decided: statutory rest days only, Kiro's list (Yom Tov days and Yom HaAtzma'ut); platform 14.2 closed (v1.8) |
| Open question 1: who computes the covered years | `schedule_service.create` calls `domain.holiday.covered_years` (weekly-schedule design v1.4, 2.5) |
| Open question 2: Hebcal stub for Playwright | Test-only Compose override `frontend/e2e/docker-compose.e2e.yml` with a `hebcal-stub` service and `HEBCAL_API_BASE_URL` pointing to it (platform design v1.8, 9.1); works on Linux and in CI |
| Open questions 3 and 4 | Stay deferred (MCP spike R-03, first recorded response) |
| Kiro's other choices (30-day rule with equality, one Hebcal call, lock timeout as a failed attempt, attempt time after the lock, reject long names, years outside 2000 to 2100 as `NO_DATA`, no holiday flag in MCP tools) | Accepted |

### 8b. public-holidays fix (same session or a new one)

```text
Update .kiro/specs/public-holidays/design.md from Version 1.0 to 1.1 with a change log line.
Change only this file. Read first: the change logs of .kiro/specs/platform/design.md v1.8 and
.kiro/specs/weekly-schedule/design.md v1.4, platform 9.1 ("End-to-end override") and 14.2 (Q-05),
and the holiday_service row of weekly-schedule design 2.5.

Team decisions on the review of v1.0:
1. The team confirmed D1 (statutory rest days: Yom Tov days and Yom HaAtzma'ut). Platform 14.2 now
   marks Q-05 closed by 4.1 and 4.2; no change to 4.1 is needed.
2. Open Question 1 is closed: weekly-schedule design v1.4 (2.5) calls domain.holiday.covered_years.
   Cite it in 3.2 and remove the question.
3. Open Question 2 is closed by platform design v1.8, 9.1: the Playwright journey runs with the
   Compose override frontend/e2e/docker-compose.e2e.yml, whose hebcal-stub service serves recorded
   responses from frontend/e2e/hebcal-fixtures/, and HEBCAL_API_BASE_URL points to it. Stopping
   hebcal-stub simulates Hebcal down. Update the Testing section and remove the question; do not use
   host.docker.internal.
4. Open Questions 3 and 4 stay as they are (keep their numbers).
5. Change the baselines to platform design v1.8 and weekly-schedule design v1.4 (not in the v1.0
   change log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 8b

`public-holidays/design.md` v1.1 accepted without changes. Kiro chose the year 2099 for the recorded Hebcal response; the journey creates the week of Sunday 2099-01-04 (checked: a Sunday, inside the valid range 2000 to 2100, one calendar year only), so the journey does not depend on today's date.

## 9. hours-summary

```text
This is the DESIGN phase of the existing spec .kiro/specs/hours-summary/. Its requirements.md
(v1.1) is already approved. Write .kiro/specs/hours-summary/design.md only. Do not change
requirements.md, steering or any other file.

Inputs (read all of them first):
- .kiro/specs/hours-summary/requirements.md (REQ-REPORT-01 to REQ-REPORT-11).
- .kiro/specs/platform/design.md v1.8 - the architecture baseline. Especially: 2.2 layer rules
  (read and lock other features' rows only in your own repository; change them never), 2.4 module
  map (hours-summary row), 3.1 check stages, 3.7 privacy by DTO, 4.4 clock and time zone (exact
  seconds, rounding), 4.5 lazy transitions (T1 to T3 settle the schedule of the week), 5.3 tables
  weekly_schedules (weekly_hour_cap_at_publish), shift_slots (assigned_via_override),
  publication_override_employees, 6.1 paging and number formats, 6.2 Hours summary shape (closes
  the platform part of requirements open question 11), 6.4 routes T1 to T3, 8.8 screens SCR-14 and
  SCR-24, 10 performance, Appendix A.
- The specs whose data this one reads:
  - weekly-schedule design v1.4: lifecycle and settle (3, 4.5 of platform), cap snapshot (6.2),
    visibility rules (9), assigned_via_override (5.1).
  - emergency-override design v1.2: when assigned_via_override and publication_override_employees
    are written (4.3, 4.4).
  - shift-handoffs design v1.3: approval moves the assignment to the Claimant (5.3).
  - public-holidays design v1.1: holiday_service.holiday_dates and covered_years (Holiday Shift
    count).
  - rule-engine design v1.2: how R4_WEEKLY_CAP counts hours (3.5), so the totals match exactly.
- .kiro/specs/public-holidays/design.md v1.1 as an example of the expected format.
- Steering: #business-rules, #security-policies (visibility matrix: Employees never see coworkers'
  hours), #structure, #tech, #spec-conventions.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Platform design v1.8 is the baseline: refer to it by section number and do not repeat or
  redefine it. Do not add a table, column, route, role, environment variable, dependency or error
  code that platform design does not list; if one is needed, put it under Open Questions as
  "Team decision needed".
- This spec is read-only (REQ-REPORT-11): it writes nothing except the settle step that platform
  4.5 already assigns to T1 to T3.
- Every design element names the REQ-REPORT / NFR IDs it implements.
- Do not contradict steering or any requirement. Where a requirement says "Deferred to
  design.md", decide it here and name the requirement or open question you close.
- Diagrams in Mermaid inside design.md.
- Keep the document explainable by every team member: target about 300 to 450 lines.
- Do not add a property-based testing library; verify correctness properties with parametrized
  pytest tests. Do not write tasks.md.

Required sections of design.md:
1. Overview: what this spec owns and what it reads from other specs, and a requirement coverage
   table (REQ-REPORT-01 to 11 -> section).
2. Components: domain/hours.py (pure calculation), services/hours_summary_service.py,
   repositories/hours_repository.py, api/hours_summaries.py, schemas/hours.py. Public functions with
   typed signatures; domain/ receives the data and the time zone as arguments.
3. Week selection and counted schedules (REQ-REPORT-01, 02): the week_start parameter (a Sunday in
   the business time zone; closes the date-format part of requirements open question 11), default
   week, which schedule states count, and why a DRAFT or OPEN_FOR_AVAILABILITY week looks exactly
   like a week with no schedule to an Employee.
4. Calculation (REQ-REPORT-03 to 06, 10): Total Assigned Hours in exact seconds (the same counting as
   R4_WEEKLY_CAP: which slots, slots across midnight, daylight saving), the Stored Weekly Cap,
   Hours Remaining and Hours Exceeded with the equality case and rounding only for display, the
   Holiday Shift count, the Override Indicator from assigned_via_override and
   publication_override_employees (current assignments only), and the handoff case. Include a
   worked example table with one Employee per case.
5. Views and privacy (REQ-REPORT-07, 08, 09): T1 own row, T2 Compliance Summary (all Employees,
   including those with zero hours; deactivated Employees), T3 one Employee; what each audience may
   see; never Justification or Rule Codes; check order and error cases.
6. Queries and performance (REQ-REPORT-11, NFR-PERF): which queries, how many per request, indexes
   used, read-only transaction after the settle step.
7. API details for T1 to T3: request and response DTOs (field names, types, units, number format),
   success status, error cases in the platform check order (closes the rest of requirements open
   question 11).
8. Sequence diagrams (Mermaid): (a) T2 for a LOCKED week that settles first, (b) T1 for a DRAFT week.
9. Screens SCR-14 and SCR-24: week picker, table columns, units and formatting, badges for
   exceeded and override, empty state, error display, query keys (and which mutations of other specs
   invalidate ['hours-summaries']).
10. Correctness properties (for example: the Total Assigned Hours of an Employee equal the sum used
    by R4_WEEKLY_CAP for the same week; an Employee never receives another Employee's row; the
    calculation writes nothing) with requirement IDs.
11. Testing: unit tests for the calculation with the fake clock (equality at the cap, daylight-saving
    weeks, slot across midnight, handoff), integration tests for T1 to T3 and the settle step,
    privacy tests, the NFR-PERF timing test, and one Playwright journey per screen. Test names
    carry REQ IDs.
12. Open Questions: only what this document cannot decide.
```

### Outcome of prompt 9

Kiro wrote `hours-summary/design.md` v1.0 (523 lines). Review: ai-review-log #35.

| Point | Decision |
| --- | --- |
| Query parsed before the settle step (not raised as a question) | Accepted; platform design v1.9 (3.2) now names U1 and T1 to T3 |
| Open question 2: timing test | Kept as a design target of 2.0 s on the Reference Dataset, marked as not an NFR |
| Open question 3: P1 does not invalidate `['hours-summaries']` | Fixed in public-holidays design v1.2 (6.3) |
| Open question 1: skill | Stays deferred |
| Kiro's choices (required `week_start`, no API default, per-audience responses, `exceeds_cap`, sorting in Python, repository row types mapped by the service) | Accepted |

### 9b. hours-summary fix (same session or a new one)

```text
Update .kiro/specs/hours-summary/design.md from Version 1.0 to 1.1 with a change log line. Change
only this file. Read first: the change logs of .kiro/specs/platform/design.md v1.9 and
.kiro/specs/public-holidays/design.md v1.2, platform 3.2 item 4, and public-holidays 6.3
("After P1").

Team decisions on the review of v1.0:
1. Parse before settle: platform design v1.9 (3.2) now names T1 to T3 next to U1. Cite it in 1.2
   and wherever the design explains the order.
2. Open Question 2: keep the timing test as a design target of 2.0 seconds on the Reference Dataset,
   marked "design target, not an NFR"; a slower result is reported in the Verification Record and
   does not fail the build. Remove the question.
3. Open Question 3: public-holidays design v1.2 now invalidates ['hours-summaries'] after P1. Add P1
   to the list of mutations in 9 and remove the question.
4. Open Question 1 stays (keep its number).
5. Change the baselines to platform design v1.9 and public-holidays design v1.2 (not in the v1.0
   change log row).

Rules: do not change anything else; keep every REQ ID reference. Do not write tasks.md.
```

### Outcome of prompt 9b and the cross-check

`hours-summary/design.md` v1.1 accepted without changes. Claude then checked the nine designs together (ai-review-log #36): requirement coverage, hook signatures on both sides, open questions and version references. Only metadata changed (baselines and four "passed to" questions closed); no design content changed. The design index and the Design column are in `docs/requirements-overview.md`.

## 10. tasks.md for every spec

Team decision (13 Dec 2026): Kiro writes `tasks.md` for each of the nine specs now; Claude writes `docs/task-plan.md` with the waves and the cross-spec dependencies afterwards. Run order: platform, rule-engine, auth-and-roles, weekly-schedule, shift-handoffs, emergency-override, audit-log, public-holidays, hours-summary. Use one new Kiro session per spec and change only the two values in the first line.

| SPEC | PREFIX |
| --- | --- |
| platform | PLAT |
| rule-engine | RULE |
| auth-and-roles | AUTH |
| weekly-schedule | SCHED |
| shift-handoffs | HANDOFF |
| emergency-override | OVER |
| audit-log | AUDIT |
| public-holidays | HOL |
| hours-summary | REPORT |

```text
SPEC = platform, PREFIX = PLAT

This is the TASKS phase of the existing spec .kiro/specs/<SPEC>/. Its requirements.md and
design.md are approved. Write .kiro/specs/<SPEC>/tasks.md only. Do not change any other file and
do not write code.

Inputs (read all of them first):
- .kiro/specs/<SPEC>/requirements.md and .kiro/specs/<SPEC>/design.md.
- .kiro/specs/platform/design.md v1.9 (the baseline; for a feature spec, its foundation tasks are in
  .kiro/specs/platform/tasks.md, which already exists, so depend on them instead of repeating them).
- The tasks.md files of the specs written before this one, so that you can depend on their task IDs
  instead of repeating their work (the hooks a design calls are built by the spec that owns them).
- Steering: #spec-conventions ("Design & Tasks Traceability Conventions"), #structure, #tech.

Rules:
- Start with "Version: 1.0" and a change log table (#spec-conventions, Versioning).
- Use numbered checklist items as #spec-conventions requires: "- [ ] 1. <group>" with sub-tasks
  "- [ ] 1.1 [T-<PREFIX>-01] <title>". The ID in square brackets is stable and is used for the Jira
  tickets; number IDs in order through the whole file.
- Each sub-task is small: one person, at most one working day, one pull request.
- Under each sub-task write, as short bullets:
  - what to build, naming the files from design.md and structure.md;
  - Design: the design.md section(s) it implements;
  - Depends on: task IDs (in this file or another tasks.md), or "none";
  - Done when: the tests that must pass, named as in the design's Testing Strategy, with the REQ IDs
    in their names;
  - the traceability tag on its own line: _Requirements: REQ-..., NFR-..._ (or
    _Requirements: N/A (scaffolding)_ for pure setup).
- Order the groups bottom-up as the layers are built: migrations and models, domain with unit and
  boundary tests, repositories, services with integration tests (PostgreSQL, RBAC, audit in the same
  transaction, locks), API routes, frontend screens, end-to-end journeys. Tests are part of the task
  they verify, not optional and not left for the end; mark no task as optional.
- Every requirement (REQ or NFR) of this spec appears in at least one _Requirements_ tag. End the
  file with a coverage table: requirement -> task IDs.
- Do not add a table, column, route, role, environment variable, dependency or error code that the
  designs do not list.
- Keep it readable: about 25 to 45 sub-tasks for a feature spec (platform may have more).
```

### Outcome of prompt 10 for platform

`platform/tasks.md` v1.0: 54 sub-tasks (T-PLAT-01 to T-PLAT-54), accepted. Team decision: CI with GitHub Actions (platform design v1.10, 9.7; `structure.md`). From here on each spec gets the prompt with its names already filled in, run in a new Kiro session in Spec mode, in the run order of this section.

### Outcome of prompt 10 for rule-engine

`rule-engine/tasks.md` v1.0 (42 sub-tasks) accepted; Claude added the shared test fixture `client_as(user)` to T-PLAT-42 (platform tasks v1.1) and pointed rule-engine decision 4 at it (v1.1). ai-review-log #38.

### Outcome of prompt 10 for auth-and-roles

`auth-and-roles/tasks.md` v1.0 (33 sub-tasks) accepted. Claude fixed the source tasks in platform tasks v1.2 (helper names, seed names, actor resolver) so that auth-and-roles tasks v1.1 needs no rename or correction task. ai-review-log #39.

### Outcome of prompt 10 for weekly-schedule

`weekly-schedule/tasks.md` v1.0 (55 sub-tasks) accepted with v1.1 notes. Fixed at the source: weekly-schedule design v1.6 and shift-handoffs design v1.5 (`settle_offers` only in S7), platform tasks v1.3 (`PageQuery`, `EmptyBody` in T-PLAT-13). `ViolationList` is built by T-SCHED-48. ai-review-log #40.

### Outcome of prompt 10 for shift-handoffs

`shift-handoffs/tasks.md` v1.0 (45 sub-tasks) accepted with v1.1 notes. Fixed at the source: shift-handoffs design v1.6 and weekly-schedule design v1.7 (H1 locks the slot through `lock_slot_for_handoff`), weekly-schedule tasks v1.2 (T-SCHED-30 callers). ai-review-log #41.

### Outcome of prompt 10 for emergency-override

`emergency-override/tasks.md` v1.0 (37 sub-tasks) accepted without change. The ORM class of `publication_override_employees` is T-OVER-11 (platform tasks decision 2). ai-review-log #42.

### Outcome of prompt 10 for audit-log

`audit-log/tasks.md` v1.0 (39 sub-tasks) accepted without change. ai-review-log #43.

### Outcome of prompt 10 for public-holidays

`public-holidays/tasks.md` v1.0 (39 sub-tasks) accepted with v1.1: the screens of weekly-schedule (tasks v1.3) and shift-handoffs (tasks v1.2) use `HolidayFlag` (T-HOL-36) from the start, and T-HOL-38 only verifies. ai-review-log #44.

### Outcome of prompt 10 for hours-summary

`hours-summary/tasks.md` v1.0 (29 sub-tasks) accepted with v1.1: REQ-REPORT-04.1 and 09.7 added to the tags. Lesson: a coverage claim is checked with a script against requirements.md, not taken from the summary. ai-review-log #45. All nine specs now have a `tasks.md`.

### Task plan

`docs/task-plan.md` v1.0 is generated from the nine `tasks.md` files (374 sub-tasks, 24 waves). A cycle between `ViolationList` and `OverrideDialog` was fixed with the new task `T-SCHED-56`. ai-review-log #46 (tag coverage) and #47 (task plan).
