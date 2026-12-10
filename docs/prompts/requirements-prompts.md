# Kiro Prompts: Requirements Phase (Milestone 14 Dec 2026)

This file holds the exact prompts used to create the requirement specs in Kiro. Keep it in the
repository (`docs/prompts/requirements-prompts.md`) as reproducible evidence of key prompts.

## How to use
1. Before running a prompt, settle its **Open decisions**: keep the recommended answer or replace it,
   and delete the `Recommended:` wording so the prompt states the decision as fact.
2. In Kiro: **Specs → `+` → Feature → paste the prompt → Requirements-First**.
3. When Kiro finishes `requirements.md`, **stop**. Do not continue to Design until the reviewer (A)
   has gone through it with `#ai-review-checklist` and the Review button, and you have applied fixes.
4. Log every real error Kiro made in `docs/ai-review-log.md` (date, what Kiro proposed, what was
   wrong, what you changed).
5. Suggested order (later specs reference earlier ones):
   1 rule-engine → 2 weekly-schedule → 3 auth-and-roles → 4 shift-handoffs → 5 emergency-override
   → 6 audit-log → 7 hours-summary → 8 public-holidays → 9 platform (cross-cutting NFRs).

## Common header (already included at the top of every prompt below)
```text
Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them (for example R3_MIN_REST, LOCKED, Shift Manager) instead of
redefining them, and do not contradict them. Use the glossary terms from #product.
Use HTTP status codes and the error format from the API Error Conventions in #structure.
Only write requirements.md. Do not write design or tasks yet.
```

---

## 1. rule-engine (prefix RULE)

```text
Create requirements for the feature "Scheduling Rule Engine and Policy" in spec folder
.kiro/specs/rule-engine/ with requirement prefix RULE.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope:
- Validation of an assignment, a whole Weekly Schedule, and a handoff claimant against
  R1_ROLE_MATCH, R2_NO_OVERLAP, R3_MIN_REST and R4_WEEKLY_CAP.
- Scheduling Policy configuration by HR Admin: min rest hours, weekly hour cap, lock offset hours,
  with the defaults and allowed ranges from #business-rules. Shift Manager has read-only access.
- Job Role catalogue and employee qualifications (the input for R1_ROLE_MATCH), managed by HR Admin.

Must cover:
- Each rule as its own requirement with boundary acceptance criteria. Use the
  shift-rule-boundary-builder format if available; otherwise include at minimum:
  R3 with min rest 8 h: gap 7:59 is a violation, 8:00 is allowed, 8:01 is allowed.
  R4 with cap 42 h: total 41:59 allowed, 42:00 allowed, 42:01 is a violation.
  R2: back-to-back shifts (A.end == B.start) do not overlap.
- Midnight-crossing shifts and rest/overlap across week boundaries.
- A changed policy value applies only to validations made after it is saved.
- Invalid policy values (outside the allowed ranges, non-integers) are rejected with 422.
- Each violation result identifies: rule code, employee ID, the Shift Slot ID(s) involved, the
  measured value and the configured limit.

Open decisions (settle before running):
- Recommended: validation returns ALL violations found, never only the first one.
- Recommended: for R3, "consecutive" means the nearest earlier and nearest later assigned shift of
  the same Employee, regardless of week.
- Recommended: deactivating a Job Role is allowed only if no future Shift Slot requires it.

Out of scope: automatic schedule generation, overtime pay, statutory legal compliance.
```

---

## 2. weekly-schedule (prefix SCHED)

```text
Create requirements for the feature "Weekly Schedule, Shift Slots and Availability" in spec
folder .kiro/specs/weekly-schedule/ with requirement prefix SCHED.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope:
- Shift Manager creates a Weekly Schedule for a week (Sunday to Saturday, business timezone).
- Shift Slots: create, edit, delete; slot invariants from #business-rules (end > start, max 24 h,
  at most one assigned Employee, midnight crossing belongs to the start day).
- Lifecycle DRAFT -> OPEN_FOR_AVAILABILITY -> PUBLISHED -> LOCKED -> COMPLETED with the allowed
  actions per state from #business-rules. LOCKED and COMPLETED are evaluated on read or mutation
  (no background scheduler) and recorded as SYSTEM transitions.
- Availability: Employees mark each Shift Slot AVAILABLE or UNAVAILABLE while the schedule is
  OPEN_FOR_AVAILABILITY. Assigning an Employee who marked UNAVAILABLE gives a non-blocking warning.
- Assignments by the Shift Manager, validated by the rule engine (spec rule-engine). In DRAFT and
  OPEN_FOR_AVAILABILITY violations are saved as validation findings; publication and
  post-publication assignments are blocked unless an Emergency Override is used (spec
  emergency-override).
- Staffing Gaps view for the Shift Manager.
- Employees see only their own assigned shifts, and only from PUBLISHED onward.

Must cover failure cases: duplicate schedule for the same week, actions in the wrong state (409),
direct assignment changes while LOCKED (409 unless Emergency Override), any change to a COMPLETED
schedule (409), slot invariant violations (422), Employee access to a DRAFT schedule.

Open decisions (settle before running):
- Recommended: only one Weekly Schedule per week (week_start unique).
- Recommended: adding, editing or deleting Shift Slots is allowed only in DRAFT; assignments are
  allowed in DRAFT, OPEN_FOR_AVAILABILITY and PUBLISHED.
- Recommended: the availability window closes when the schedule is published (no separate deadline).
- Recommended: a schedule published after its lock deadline becomes LOCKED immediately.
- Recommended: a schedule with zero Shift Slots cannot be opened or published.

Out of scope: automatic schedule generation, recurring templates, copying previous weeks,
notifications outside the app.
```

---

## 3. auth-and-roles (prefix AUTH)

```text
Create requirements for the feature "Authentication and Role-Based Access" in spec folder
.kiro/specs/auth-and-roles/ with requirement prefix AUTH.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope:
- Login with seeded accounts (email and password), logout, current-user endpoint.
- Session: signed JWT in an HttpOnly, SameSite=Lax cookie, 60-minute default expiry from env.
- CSRF: token issued at login, X-CSRF-Token header required on POST/PUT/PATCH/DELETE.
- Brute-force lockout: 5 failed attempts within 15 minutes lock the account for 15 minutes,
  evaluated with the injectable clock.
- Generic error message that does not reveal whether an account exists or is locked.
- RBAC: every endpoint except login and health requires authentication and a System Role check,
  following the visibility matrix in #security-policies.
- Soft-deactivated users (is_active = false) cannot log in.
- In-app privacy notice for Employees (what managers and HR can see, what is audited).

Must cover: boundary of lockout (4th failure not locked, 5th locks; unlock exactly after 15
minutes), expired session (401), missing or wrong CSRF token (403), wrong System Role (403),
password never returned or logged.

Open decisions (settle before running):
- Recommended: a successful login resets the failed-attempt counter.
- Recommended: logout clears the cookie; no server-side token blacklist.

Out of scope: self-registration, password reset, user management screens, single sign-on,
multi-factor authentication.
```

---

## 4. shift-handoffs (prefix HANDOFF)

```text
Create requirements for the feature "Controlled One-Way Shift Handoffs" in spec folder
.kiro/specs/shift-handoffs/ with requirement prefix HANDOFF.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope (the handoff state machine in #business-rules):
- Offer: only the currently assigned Employee, only a future Shift Slot, only while the schedule is
  PUBLISHED or LOCKED, at most one active (OPEN or CLAIMED) offer per Shift Slot.
- Visibility: OPEN offers are listed only to Employees holding the slot's Job Role, never to the
  offering Employee.
- Claim: atomic at database level; the first valid claim wins, a second concurrent claim gets 409.
- Approve or reject by the Shift Manager. On approval, re-validate R1_ROLE_MATCH to R4_WEEKLY_CAP
  for the claimant at approval time; violations block approval unless an Emergency Override is used
  (spec emergency-override). Approval transfers the assignment in the same transaction.
- Cancel by the offering Employee while OPEN or CLAIMED.
- Expire when the shift start passes, evaluated on read or mutation, recorded with actor SYSTEM.
- Status of own offers and claims visible in the app (no external notifications).

Must cover: concurrency (two simultaneous claims), approval after the claimant's schedule changed
since the claim, offer on a past shift, offer on someone else's shift, second active offer on the
same slot, Employee trying to approve, actions on terminal states (409).

Open decisions (settle before running):
- Recommended: offering Employee claiming own offer -> 403; Employee without the slot's Job Role
  claiming or viewing the offer -> 404 (the offer is hidden from them by RBAC scope).
- Recommended: if a Shift Manager changes the slot's assignment through an Emergency Override while
  an offer is active, the offer becomes CANCELLED with actor SYSTEM.
- Recommended: a claimant cannot withdraw a claim; the offering Employee may cancel instead.
- Recommended: a rejection reason is optional, maximum 500 characters.

Out of scope: two-way (1-for-1) swaps, handoffs between businesses, notifications outside the app.
```

---

## 5. emergency-override (prefix OVER)

```text
Create requirements for the feature "Emergency Override" in spec folder
.kiro/specs/emergency-override/ with requirement prefix OVER.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope (Emergency Overrides section of #business-rules):
- Only a Shift Manager may override.
- Actions that may be overridden: publishing a schedule with rule violations, a post-publication
  assignment with rule violations, approving a handoff with rule violations, and an urgent assign /
  unassign / reassign on a future Shift Slot while the schedule is LOCKED.
- Never allowed for past shifts or COMPLETED schedules.
- Requires explicit confirmation and a non-empty operational justification.
- Every override creates one immutable Audit Log Entry with actor, UTC timestamp, target Shift
  Slot / Employee, overridden rule code(s) and justification, in the same transaction as the change.
- Without an override, the blocked action returns 422 listing the violated rule codes.

Must cover: Employee or HR Admin attempting an override (403), empty or whitespace-only
justification (422), override on a past shift or COMPLETED schedule (409), override that lists
rule codes different from the actual violations.

Open decisions (settle before running):
- Recommended: justification is trimmed, at least 10 and at most 500 characters.
- Recommended: the override request must name the rule codes being overridden; if the current
  violations differ (for example the schedule changed meanwhile), the request is rejected with 409
  and the current violations are returned.

Out of scope: overrides by Employees or HR Admin, bulk overrides, undoing an override.
```

---

## 6. audit-log (prefix AUDIT)

```text
Create requirements for the feature "Append-Only Audit Log" in spec folder
.kiro/specs/audit-log/ with requirement prefix AUDIT.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope (Audit Log Invariants in #business-rules):
- Recording every minimum event listed in #business-rules, each with timestamp_utc, actor (user ID
  or SYSTEM), action, entity type and ID, and structured details.
- An audit entry is written in the same database transaction as the change it records; if the
  change fails, no entry is written, and if the entry cannot be written, the change fails.
- Append-only: no API, UI or service may update or delete an entry.
- Audit entries store user IDs only, never names or email addresses (#security-policies).
- Viewing: list with filters (date range, action, entity type) and pagination for Shift Manager
  and HR Admin; Employees have no access (403).

Open decisions (settle before running):
- Recommended: HR Admin sees all entries; Shift Manager sees schedule, assignment, handoff and
  override entries but not scheduling-policy updates. (This defines "operational scope" from
  #security-policies; if you choose differently, update #security-policies too.)
- Recommended: the viewing screen shows names by joining user IDs at read time for Shift Manager and
  HR Admin; names are never stored in the entry.
- Recommended: default page size 50, maximum 200, newest first.

Out of scope: exporting the audit log, deleting or archiving entries, external log shipping.
```

---

## 7. hours-summary (prefix REPORT)

```text
Create requirements for the feature "Weekly Hours and Compliance Summary" in spec folder
.kiro/specs/hours-summary/ with requirement prefix REPORT.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules and
#security-policies. Reference them instead of redefining them, and do not contradict them. Use the
glossary terms from #product. Use HTTP status codes and the error format from the API Error
Conventions in #structure. Only write requirements.md.

Scope:
- For a selected week, per Employee: total assigned hours (counted in the week each shift starts,
  as in R4_WEEKLY_CAP), the configured weekly cap, hours remaining or exceeded, the number of
  holiday shifts, and whether any of the hours were approved through an Emergency Override.
- Visibility from #security-policies: an Employee sees only their own summary; Shift Manager and
  HR Admin see all Employees.
- The summary is read-only and calculated from current data.

Must cover: midnight-crossing shift that ends in the next week, a week with no assignments (zero
hours, not an error), an Employee requesting another Employee's summary (404 or 403 per the API
Error Conventions), hours exactly at the cap.

Open decisions (settle before running):
- Recommended: only schedules in PUBLISHED, LOCKED or COMPLETED count; DRAFT and
  OPEN_FOR_AVAILABILITY do not.
- Recommended: the summary compares against the current policy cap; showing the cap that was in
  force when the week was planned is out of scope.

Out of scope: payroll, overtime pay calculation, exporting reports, multi-week trends.
```

---

## 8. public-holidays (prefix HOL)

```text
Create requirements for the feature "Public Holidays via shift-holiday-ops-mcp" in spec folder
.kiro/specs/public-holidays/ with requirement prefix HOL.

Follow #spec-conventions exactly: requirement IDs REQ-<PREFIX>-NN with acceptance criteria
REQ-<PREFIX>-NN.M, EARS wording with "THE ShiftFlow System SHALL", a priority (Must/Should) on
every parent requirement, and an "Out of Scope" section. Start the file with "Version: 1.0" and a
change log table (Date | Change | Reason).
Take every domain rule, state, rule code and permission from #business-rules,
#security-policies and #mcp-integration. Reference them instead of redefining them, and do not
contradict them. Use the glossary terms from #product. Use HTTP status codes and the error format
from the API Error Conventions in #structure. Only write requirements.md.

Scope:
A. Runtime holiday flow (backend as MCP client):
- The backend retrieves public holiday dates through the shift-holiday-ops-mcp server (never
  directly from the provider), stores them in PostgreSQL, and flags each Shift Slot whose start date
  (business timezone) is a public holiday.
- If the MCP server or the provider is unavailable, use the stored holidays and show a non-blocking
  staleness indicator to the Shift Manager; never block scheduling.
- Outbound requests carry only date ranges and country/region parameters, never employee data.
B. MCP server tools (all read-only, token-authenticated, input-validated):
- Public holiday lookup (used by the backend and by Kiro).
- Staffing-gap check for a Weekly Schedule (used by Kiro during development and testing).
- Rule-violation check for a Weekly Schedule, reusing the domain rule engine (used by Kiro).
- Diagnostic tools return employee IDs only.
- Invalid input returns a structured error; provider responses are validated before use; tool
  output is treated as untrusted data.

Must cover: provider timeout, provider returns malformed data, request without a valid token,
invalid year or date range, a week that crosses two calendar years, no holidays stored and provider
down.

Open decisions (settle before running):
- Recommended: holidays are fetched for the schedule's year when a Weekly Schedule is created, and
  the Shift Manager can trigger a manual refresh.
- Recommended: "stale" means the last successful fetch for that year failed or is older than 30 days.
- Recommended: provider timeout 5 seconds, no retries inside a single tool call.

Out of scope: write operations through MCP, holiday-based pay rules, holidays for other countries.
```

---

## 9. platform (prefix NFR-*)

```text
Create requirements for the cross-cutting non-functional requirements of ShiftFlow in spec folder
.kiro/specs/platform/, using only the NFR prefixes from #spec-conventions: NFR-SEC, NFR-PRIV,
NFR-CONC, NFR-REL, NFR-AUD.

Follow #spec-conventions exactly: IDs NFR-<CATEGORY>-NN with acceptance criteria
NFR-<CATEGORY>-NN.M, EARS wording with "THE ShiftFlow System SHALL" where suitable, a priority
(Must/Should) on every parent requirement, and an "Out of Scope" section. Start the file with
"Version: 1.0" and a change log table (Date | Change | Reason).
Take every rule from #security-policies, #business-rules, #tech and #mcp-integration. Reference
them instead of redefining them. Every NFR must be measurable or objectively testable. Do not
repeat feature behaviour already specified in the feature specs (rule-engine, weekly-schedule,
auth-and-roles, shift-handoffs, emergency-override, audit-log, hours-summary, public-holidays).
Only write requirements.md.

Cover:
- NFR-SEC: password hashing, cookie flags, CSRF, CORS limited to configured origins, no secrets in
  the repository, no stack traces or SQL in responses, dependency audits before milestones.
- NFR-PRIV: data minimisation, IDs only in audit entries and logs, synthetic data only, Employee
  privacy boundaries.
- NFR-CONC: database-enforced atomic handoff claims, no in-memory locks.
- NFR-REL: external holiday provider timeout and fallback, deterministic time handling through the
  injectable clock, the whole system starts with one Docker Compose command from a fresh clone.
- NFR-AUD: audit completeness and immutability, audit entry in the same transaction as the change.

Open decisions (settle before running):
- Recommended performance target: validating a Weekly Schedule of up to 200 Shift Slots and 30
  Employees returns within 2 seconds on a developer laptop. (Adding a performance NFR needs an
  NFR-PERF prefix: add it to #spec-conventions first, or drop this item.)
- Recommended accessibility target: all forms usable by keyboard only and every input has a label.
  (Same note: needs an NFR-ACC prefix in #spec-conventions.)

Out of scope: high availability, horizontal scaling, production deployment, penetration testing.
```
