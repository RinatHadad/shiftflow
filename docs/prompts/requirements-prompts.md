# Kiro Prompts: Requirements Phase (Milestone 14 Dec 2026)

Version: 2.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-08 | 1.0: first draft with open decisions | Prepare inputs for Kiro spec creation |
| 2026-12-09 | 2.0: all open decisions settled by the team; steering updated so prompts and steering agree | Requirements must not contradict steering |
| 2026-12-11 | 2.1: prompts 2-4 replaced with the exact text that was run (references to earlier specs, observable-behaviour rule, check order); review fix prompts added | Keep the prompts file identical to what Kiro received |
| 2026-12-11 | 2.2: prompts 5 and 6 replaced with the exact text that was run (references to existing spec IDs and action names) | Keep the prompts file identical to what Kiro received |

This file holds the exact prompts used to create the requirement specs in Kiro. Keep it in the
repository (`docs/prompts/requirements-prompts.md`) as reproducible evidence of key prompts.

## Before running any prompt
Commit the steering updates from 2026-12-09 first (`business-rules.md`, `structure.md`,
`security-policies.md`, `spec-conventions.md`, `mcp-integration.md`, `domain-class.puml`).
The prompts below rely on them. Kiro reads steering from the repository, so an old copy would make
it write requirements that contradict these decisions.

## How to use
1. In Kiro: **Specs → `+` → Feature → paste the prompt → Requirements-First**.
2. When Kiro finishes `requirements.md`, **stop**. Do not continue to Design until the reviewer (A)
   has gone through it with `#ai-review-checklist` and the Review button, and fixes are applied.
3. Check especially that Kiro did not invent rules: every rule must come from steering or from this
   prompt.
4. Log every real error Kiro made in `docs/ai-review-log.md` (date, what Kiro proposed, what was
   wrong, what you changed).
5. Order (later specs reference earlier ones):
   1 rule-engine → 2 weekly-schedule → 3 auth-and-roles → 4 shift-handoffs → 5 emergency-override
   → 6 audit-log → 7 hours-summary → 8 public-holidays → 9 platform.
   Run order actually used: 8 public-holidays before 7 hours-summary, so the summary can
   reference the HOL requirement IDs for holiday shifts.

## Team decisions (2026-12-09)
Decisions that steering did not settle. Items marked "steering updated" were also written into
steering, so the two never disagree.

| # | Area | Decision | Steering |
| --- | --- | --- | --- |
| D1 | RULE | Validation returns all violations, never only the first. | - |
| D2 | RULE | A Job Role can be deactivated only if no future Shift Slot requires it. | domain-class: `JobRole.is_active` |
| D3 | RULE | Policy values are whole hours only. | business-rules updated |
| D4 | SCHED | Shift Slots are added, edited or deleted only in `DRAFT`. | - (consistent with DRAFT meaning) |
| D5 | SCHED | The availability window closes when the schedule is published. | - (consistent) |
| D6 | SCHED | A schedule with zero Shift Slots cannot be opened or published. | - |
| D7 | All | A resource outside the user's ownership or visibility returns 403; 404 only for resources that do not exist. | structure.md updated |
| D8 | API | Rule-violation errors carry a `violations` list. | structure.md updated |
| D9 | HANDOFF | An Emergency Override that changes a slot's assignment cancels its active offer (actor SYSTEM). | business-rules updated |
| D10 | HANDOFF | Rejection reason optional, at most 500 characters. | - |
| D11 | AUTH | A successful login resets the failed-attempt counter. | - |
| D12 | AUTH | Logout clears the session cookie only (no server-side revocation list). | - |
| D13 | OVER | Justification must be non-empty after trimming, at most 500 characters. | - (consistent with "non-empty") |
| D14 | OVER | The override request names the rule codes it overrides; if current violations differ, 409 `OVERRIDE_MISMATCH` with the current list. | structure.md updated |
| D15 | AUDIT | Shift Manager sees all entries except scheduling policy updates; HR Admin sees all. | security-policies updated |
| D16 | AUDIT | Audit views show names resolved from user IDs at read time (Manager and HR only); entries store IDs only. | security-policies updated |
| D17 | REPORT | Only `PUBLISHED`, `LOCKED` and `COMPLETED` schedules count. | - |
| D18 | REPORT | The summary compares against the cap stored at publication. | business-rules + domain-class updated |
| D19 | HOL | Holidays are retrieved when a Weekly Schedule is created (if no fresh cache) and on manual refresh. | business-rules updated |
| D20 | HOL | Cached holidays are stale when the last attempt failed or the last success is over 30 days old. | business-rules updated |
| D21 | HOL | Provider timeout 5 seconds, no retries inside one tool call. | mcp-integration updated |
| D22 | NFR | Add NFR-PERF and NFR-ACC requirements. | spec-conventions updated (prefixes) |
| D23 | SCHED | Employees submit availability only for Shift Slots whose required Job Role they hold. | - (follows from R1_ROLE_MATCH) |

---

## Common header (included at the top of every prompt below)
```text
Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them (for example R3_MIN_REST, LOCKED, Shift Manager)
instead of redefining them. Do not add any rule that is not in steering or in this prompt; if
something is missing, list it under "Open Questions" at the end instead of deciding it.
Use the glossary terms from #product. Only write requirements.md. Do not write design or tasks.
```

---

## 1. rule-engine (prefix RULE)

```text
Create requirements for the feature "Scheduling Rule Engine, Policy and Job Roles" in spec folder
.kiro/specs/rule-engine/ with requirement prefix RULE.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md.

Scope:
- Validation of an assignment, a whole Weekly Schedule, and a handoff claimant against
  R1_ROLE_MATCH, R2_NO_OVERLAP, R3_MIN_REST and R4_WEEKLY_CAP as defined in #business-rules.
- Validation returns ALL violations found, never only the first. Each violation carries the
  fields of the "Rule violation details" format in #structure (rule_code, employee_id,
  shift_slot_ids, and measured_hours / limit_hours for R3 and R4).
- Scheduling Policy: HR Admin edits min rest hours, weekly hour cap and lock offset hours, with
  the defaults and allowed ranges in #business-rules. Values are whole hours only; any other value
  is rejected with 422. Access for other roles follows the visibility matrix in #security-policies.
- A policy change applies only to validations made after it is saved (#business-rules).
- Job Role catalogue and employee qualifications (input for R1_ROLE_MATCH), managed by HR Admin
  per #security-policies. A Job Role can be deactivated only if no future Shift Slot requires it;
  otherwise the request is rejected with 409.

Must cover in acceptance criteria:
- Boundaries with default policy: R3 gap 7:59 violates, 8:00 allowed, 8:01 allowed; R4 total
  41:59 allowed, 42:00 allowed, 42:01 violates; R2 back-to-back shifts (A.end == B.start) do not
  overlap. Use the shift-rule-boundary-builder format if it exists.
- Midnight-crossing shifts, and R2/R3 across adjacent week boundaries (#business-rules).
- R3 compares each assigned shift with the same Employee's nearest earlier and nearest later
  assigned shift, in any week.
- Policy values outside the allowed range or not whole hours (422); Employee or Shift Manager
  trying to edit the policy (403).

Out of scope: automatic schedule generation, overtime pay, statutory legal compliance.
```

---

## 2. weekly-schedule (prefix SCHED)

```text
Create requirements for the feature "Weekly Schedule, Shift Slots and Availability" in spec
folder .kiro/specs/weekly-schedule/ with requirement prefix SCHED.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md.

NEW: Rules about Job Roles (including deactivated Job Roles on Shift Slots) and the rule engine
itself (R1-R4 evaluation, violation format) are defined in
.kiro/specs/rule-engine/requirements.md (for example REQ-RULE-11.5). Reference those
requirement IDs; do not restate them.

Scope:
- The Shift Manager creates one Weekly Schedule per week (week runs as defined in #business-rules).
  A second schedule for the same week is rejected with 409.
- Shift Slots are added, edited or deleted only while the schedule is DRAFT, and must satisfy the
  Shift Slot invariants in #business-rules (otherwise 422).
- Lifecycle and the allowed actions per state exactly as in #business-rules. A schedule with zero
  Shift Slots cannot be opened for availability or published (422). LOCKED and COMPLETED are
  evaluated on read or mutation and recorded as SYSTEM transitions. A schedule published after its
  lock deadline is LOCKED on the next read or mutation.
- Availability: while OPEN_FOR_AVAILABILITY, an Employee sees the Shift Slots whose required Job
  Role they hold (times and Job Role only, no other Employee's assignments) and marks each one
  AVAILABLE or UNAVAILABLE. The window closes when the schedule is published.
- Assignments by the Shift Manager in DRAFT, OPEN_FOR_AVAILABILITY and PUBLISHED, validated by the
  rule engine (spec rule-engine) with the enforcement per lifecycle stage in #business-rules:
  findings in DRAFT/OPEN_FOR_AVAILABILITY; blocking for publication and post-publication
  assignments unless an Emergency Override is used (spec emergency-override).
- Assigning an Employee who marked the slot UNAVAILABLE shows the non-blocking warning from
  #business-rules.
- Staffing Gaps view for the Shift Manager (#business-rules definition).
- Visibility per the matrix in #security-policies: Employees never see DRAFT schedules and see
  only their own assignments from PUBLISHED onward.
- Publication stores the current weekly hour cap on the schedule (#business-rules, cap snapshot).

Must cover: actions in the wrong lifecycle state (409), direct assignment changes
while LOCKED without an override (409), any change to a COMPLETED schedule (409), Employee access to
a DRAFT schedule (403), availability for a slot whose Job Role the Employee does not hold (403),
midnight-crossing slot belonging to the start day, rule-violation response format (422 with
violations list).

Out of scope: automatic schedule generation, recurring templates, copying previous weeks,
notifications outside the app.
```

---

## 3. auth-and-roles (prefix AUTH)

```text
Create requirements for the feature "Authentication and Role-Based Access" in spec folder
.kiro/specs/auth-and-roles/ with requirement prefix AUTH.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md. Describe observable behaviour only; do not name internal modules, layers or
libraries in acceptance criteria.

Scope (all from #security-policies unless stated):
- Login with seeded accounts, logout, current-user endpoint.
- Session cookie, JWT expiry, CSRF token and header, CORS, password hashing, lockout rule and
  generic error message exactly as in #security-policies.
- A successful login resets the failed-attempt counter.
- Logout clears the session cookie; there is no server-side revocation list.
- Soft-deactivated users (is_active = false) cannot log in and get the same generic error.
- RBAC: every endpoint except login and health requires authentication and a System Role check,
  per the visibility matrix in #security-policies. Never trust client-supplied user IDs or roles.
  When a request fails several checks, follow "Check order" in #structure.
- In-app privacy notice for Employees (#security-policies).

Must cover: lockout boundary (4th failure not locked, 5th failure locks, login allowed again
exactly 15 minutes later, measured against the current time), locked account gets the same
generic 401 as wrong password, expired or missing session (401), missing or wrong CSRF token
(403), wrong System Role (403), password and password hash never returned or logged.

Out of scope: self-registration, password reset, user management screens, single sign-on,
multi-factor authentication, server-side session revocation.
```

---

## 4. shift-handoffs (prefix HANDOFF)

```text
Create requirements for the feature "Controlled One-Way Shift Handoffs" in spec folder
.kiro/specs/shift-handoffs/ with requirement prefix HANDOFF.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md. Describe observable behaviour only; do not name internal modules, layers,
libraries or database mechanisms in acceptance criteria.

Existing specs: rule validation (R1-R4, violation format) is in
.kiro/specs/rule-engine/requirements.md (for example REQ-RULE-05.1, REQ-RULE-06), and the
schedule lifecycle, visibility and the SYSTEM cancellation on a manager's assignment change are
in .kiro/specs/weekly-schedule/requirements.md (for example REQ-SCHED-09.16). Authentication,
CSRF, error codes and the check order are in .kiro/specs/auth-and-roles/requirements.md and
#structure ("Common error codes", "Check order"). Reference those IDs; do not restate them.

Scope: the Controlled Shift Handoffs section and state machine of #business-rules, including:
- Offer eligibility (only the assigned Employee, only a future Shift Slot of a PUBLISHED or LOCKED
  schedule), at most one active offer per Shift Slot, visibility only to coworkers holding the
  slot's Job Role.
- Atomic claim: when several Employees claim the same OPEN offer, exactly one claim succeeds and
  every other claim gets 409.
- Shift Manager approval re-validates R1_ROLE_MATCH to R4_WEEKLY_CAP for the claimant at approval
  time; violations block approval (422 with violations list) unless an Emergency Override is used
  (spec emergency-override). On approval, the assignment moves to the claimant and the offer
  becomes APPROVED together, or neither happens.
- Rejection by the Shift Manager with an optional reason of at most 500 characters.
- Cancellation by the offering Employee while OPEN or CLAIMED.
- Automatic cancellation (actor SYSTEM) when a Shift Manager changes the slot's assignment,
  directly while PUBLISHED or through an Emergency Override, while the offer is OPEN or CLAIMED
  (#business-rules; reference REQ-SCHED-09.16 for the direct case).
- Expiry at shift start, evaluated on read or mutation, actor SYSTEM; schedule locking alone does
  not expire offers.
- There is no transition from CLAIMED back to OPEN: a claimant cannot withdraw a claim.
- Employees see the status of their own offers and claims inside the app only.
- Audit Log Entries for approvals, rejections, HANDOFF_CANCELLED and HANDOFF_EXPIRED as listed in
  #business-rules (user IDs only, #security-policies).

Must cover: two simultaneous claims (exactly one succeeds), approval after the claimant's
schedule changed since the claim, offer on a past shift (409), offer on a shift not assigned to the
requester (403), second active offer on the same slot (409), offering Employee claiming own offer
(403), Employee without the slot's Job Role viewing or claiming the offer (403), Employee trying to
approve (403), any action on a terminal state (409), boundary at shift start (offer still active
one second before start, EXPIRED at start).

Out of scope: two-way (1-for-1) swaps, claim withdrawal, notifications outside the app.
```

---

## 5. emergency-override (prefix OVER)

```text
Create requirements for the feature "Emergency Override" in spec folder
.kiro/specs/emergency-override/ with requirement prefix OVER.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md. Describe observable behaviour only; do not name internal modules, layers,
libraries or database mechanisms in acceptance criteria.

Existing specs that already point to this one (reference their IDs; do not restate them):
- .kiro/specs/weekly-schedule/requirements.md: publication with an override (REQ-SCHED-10.3),
  assignment in PUBLISHED with an override (REQ-SCHED-09.6), assignment change in LOCKED with an
  override (REQ-SCHED-06.2), 409 OVERRIDE_MISMATCH (REQ-SCHED-16.5), no override on COMPLETED
  (REQ-SCHED-06.5).
- .kiro/specs/shift-handoffs/requirements.md: handoff approval with an override (REQ-HANDOFF-09),
  SYSTEM cancellation of an active offer after an override assignment change (REQ-HANDOFF-14.2,
  14.6).
- .kiro/specs/rule-engine/requirements.md: validation and the violation format (REQ-RULE-05,
  REQ-RULE-06).
- .kiro/specs/auth-and-roles/requirements.md and #structure: authentication, CSRF, "Common error
  codes" and "Check order".
This spec defines the override itself: who may use it, what it must carry, how it is checked and
what is recorded, for each of the four uses above.

Scope: the Emergency Overrides section of #business-rules, including:
- Only a Shift Manager may override; the actions that may be overridden; never for past shifts or
  COMPLETED schedules; explicit confirmation; the immutable Audit Log Entry and its contents.
- The justification must be non-empty after trimming whitespace and at most 500 characters.
- The override request names the rule codes it overrides. The system re-validates at that moment:
  if the set of current violation rule codes differs from the named set, the request is rejected
  with 409 OVERRIDE_MISMATCH and the current violations list (#structure), and nothing changes.
  An urgent assignment change in LOCKED with no violations names an empty set.
- Without an override, a blocked action returns 422 RULE_VIOLATION with the violations list.
- The Audit Log Entry and the overridden change are saved together, or nothing is saved
  (#business-rules, "Audit Log Invariants").
- An override that changes a slot's assignment cancels that slot's active handoff offer
  (#business-rules, actor SYSTEM; see REQ-HANDOFF-14.2).

Must cover: Employee or HR Admin attempting an override (403), empty or whitespace-only
justification (422), justification of 500 characters (accepted) and 501 characters (422), override
on a past shift or COMPLETED schedule (409), override named for R3 when the current violation is
R4 (409 OVERRIDE_MISMATCH), override without explicit confirmation (rejected, nothing changes).

Out of scope: overrides by Employees or HR Admin, bulk overrides, undoing an override.
```

---

## 6. audit-log (prefix AUDIT)

```text
Create requirements for the feature "Append-Only Audit Log" in spec folder
.kiro/specs/audit-log/ with requirement prefix AUDIT.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md. Describe observable behaviour only; do not name internal modules, layers,
libraries or database mechanisms in acceptance criteria.

Existing specs already define which events write an entry and what goes in it. This spec owns
the common rules for all entries and the audit view; reference these IDs, do not restate them:
- SCHEDULE_PUBLISHED, SCHEDULE_LOCKED, SCHEDULE_COMPLETED: REQ-SCHED-15 in
  .kiro/specs/weekly-schedule/requirements.md.
- HANDOFF_APPROVED, HANDOFF_REJECTED, HANDOFF_CANCELLED, HANDOFF_EXPIRED: REQ-HANDOFF-20 in
  .kiro/specs/shift-handoffs/requirements.md.
- EMERGENCY_OVERRIDE: REQ-OVER-09 and REQ-OVER-10 in
  .kiro/specs/emergency-override/requirements.md.
- Scheduling policy update: REQ-RULE-07.7 and REQ-RULE-07.10 in
  .kiro/specs/rule-engine/requirements.md. Its action name is SCHEDULING_POLICY_UPDATED.
- Login events are not audited: REQ-AUTH-01.8 in .kiro/specs/auth-and-roles/requirements.md.
Error codes and the check order come from #structure.

Scope: the Audit Log Invariants of #business-rules and the audit rules of #security-policies:
- Every minimum event listed in #business-rules produces an entry with the required fields
  (timestamp_utc, actor, action, entity, details); the full list of action names above.
- An entry and the change it records are saved together, or nothing is saved (#business-rules).
- Append-only: no API, screen or workflow edits or deletes an entry; requests that try get a
  rejection and the entry stays unchanged.
- Entries store user IDs only. The audit view resolves IDs to display names at read time, for
  Shift Manager and HR Admin only; a deactivated User's ID still resolves (#security-policies).
- Viewing with filters (date range, action, entity type) and pagination: page size 50 by default,
  at most 200, newest first.
- Visibility: HR Admin sees all entries; Shift Manager sees all entries except
  SCHEDULING_POLICY_UPDATED; Employees have no access (403).

Must cover: an entry for each action name above, a failed change that leaves no entry, Shift
Manager filtering for SCHEDULING_POLICY_UPDATED gets an empty result (not an error), Employee
access (403), page size 200 (accepted) and 201 (422), page size 0 or negative (422), a date range
whose start is after its end (422), an attempt to edit or delete an entry (rejected, entry
unchanged).

Out of scope: exporting the audit log, deleting or archiving entries, external log shipping.
```

---

## 7. hours-summary (prefix REPORT)

```text
Create requirements for the feature "Weekly Hours and Compliance Summary" in spec folder
.kiro/specs/hours-summary/ with requirement prefix REPORT.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies and #structure. Reference them instead of redefining them. Do not add any rule
that is not in steering or in this prompt; if something is missing, list it under "Open
Questions" at the end instead of deciding it. Use the glossary terms from #product. Only write
requirements.md. Describe observable behaviour only; do not name internal modules, layers,
libraries or database mechanisms in acceptance criteria.

Existing specs (reference their IDs; do not restate them):
- .kiro/specs/weekly-schedule/requirements.md: the Work Week is identified by its Sunday start
  date (REQ-SCHED-01.6); the cap snapshot weekly_hour_cap_at_publish (REQ-SCHED-11); visibility
  of schedules and assignments (REQ-SCHED-14).
- .kiro/specs/rule-engine/requirements.md: how hours count toward R4_WEEKLY_CAP (week of the
  shift start, elapsed UTC time, 2-decimal rounding) and REQ-RULE-06.
- .kiro/specs/public-holidays/requirements.md: Holiday Shift flagging (REQ-HOL-04).
- .kiro/specs/emergency-override/requirements.md: accepted Emergency Overrides (REQ-OVER-08,
  REQ-OVER-09).
- .kiro/specs/auth-and-roles/requirements.md and #structure: authentication, "Common error codes"
  and "Check order".

Scope:
- For a selected Work Week, per Employee: total assigned hours (counted as for R4_WEEKLY_CAP), the
  weekly hour cap stored on the schedule at publication (REQ-SCHED-11), hours remaining or
  exceeded, the number of Holiday Shifts (REQ-HOL-04), and whether any of that Employee's Shift
  Assignments in the week was saved through an accepted Emergency Override (REQ-OVER-08).
- Only a Weekly Schedule in PUBLISHED, LOCKED or COMPLETED counts; DRAFT and OPEN_FOR_AVAILABILITY
  do not.
- Visibility per #security-policies: an Employee sees only their own row (matrix row "View
  assigned shifts & weekly hours: Own only"); the summary of all Employees is the "compliance
  summary" of the matrix, for Shift Manager and HR Admin only.
- Read-only, calculated from the Shift Assignments stored at the time of the request.

Must cover: midnight-crossing shift that ends in the next week (counted in its start week), a week
with no Weekly Schedule or no assignments (zero hours, not an error), hours exactly at the stored
cap, cap changed after publication (summary still uses the stored cap), Employee requesting another
Employee's row or the full summary (403), a week whose schedule is still DRAFT (no hours counted),
a start date that is not a Sunday (422), a handoff approved after publication (hours move to the
claimant).

Out of scope: payroll, overtime pay calculation, exporting reports, multi-week trends.
```

---

## 8. public-holidays (prefix HOL)

```text
Create requirements for the feature "Public Holidays via shift-holiday-ops-mcp" in spec folder
.kiro/specs/public-holidays/ with requirement prefix HOL.

Follow #spec-conventions exactly: requirement IDs, EARS wording with "THE ShiftFlow System
SHALL", a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every domain rule, state, rule code, permission and status code from #business-rules,
#security-policies, #structure and #mcp-integration. Reference them instead of redefining them. Do
not add any rule that is not in steering or in this prompt; if something is missing, list it under
"Open Questions" at the end instead of deciding it. Use the glossary terms from #product. Only
write requirements.md. Describe observable behaviour only; do not name internal modules, layers,
libraries or database mechanisms in acceptance criteria (the MCP tools are an interface and may
be named).

Existing specs (reference their IDs; do not restate them):
- .kiro/specs/weekly-schedule/requirements.md: schedule creation succeeds even when holiday
  retrieval fails (REQ-SCHED-01.9); Staffing Gap definition and view (REQ-SCHED-13); visibility
  of schedules (REQ-SCHED-14).
- .kiro/specs/rule-engine/requirements.md: whole-schedule validation and the violation format
  (REQ-RULE-05.2, REQ-RULE-06).
- .kiro/specs/auth-and-roles/requirements.md and #structure: authentication, CSRF, "Common error
  codes" and "Check order" for the backend API.

Scope:
A. Runtime holiday flow (backend as MCP client), per the Public Holiday section of #business-rules:
- Retrieval through shift-holiday-ops-mcp only (never directly from the provider), when a Weekly
  Schedule is created (for the calendar year(s) the week covers, unless a fresh cache exists) and
  when the Shift Manager triggers a manual refresh.
- Holiday dates are stored locally; each Shift Slot whose start date in the business timezone is
  a public holiday is flagged as a holiday shift wherever the Shift Slot is shown.
- Fallback to stored data with the non-blocking staleness indicator; "stale" exactly as defined in
  #business-rules (last attempt failed, or last success older than 30 days). Scheduling is never
  blocked.
- Outbound requests carry only date ranges and country/region parameters.
B. MCP server tools, per #mcp-integration (read-only, token-authenticated, input-validated,
   untrusted output, employee IDs only):
- Public holiday lookup (used by the backend and by Kiro), provider timeout 5 seconds, no retries.
- Staffing-gap check for a Weekly Schedule (used by Kiro), same result as REQ-SCHED-13.
- Rule-violation check for a Weekly Schedule, same result as REQ-RULE-05.2 (used by Kiro).

Must cover: provider timeout, provider returns malformed data (rejected, stored data kept), request
without a valid token, invalid year or date range, a week that spans two calendar years, no stored
data and provider down (warning, scheduling continues), staleness boundary (last success exactly
30 days ago versus 30 days and one second), diagnostic output containing no names or emails, an
attempt to change data through an MCP tool (rejected, nothing changes).

Out of scope: write operations through MCP, holiday-based pay rules, holidays for other countries.
```

---

## 9. platform (prefixes NFR-*)

```text
Create the cross-cutting non-functional requirements of ShiftFlow in spec folder
.kiro/specs/platform/, using only the NFR prefixes in #spec-conventions: NFR-SEC, NFR-PRIV,
NFR-CONC, NFR-REL, NFR-AUD, NFR-PERF, NFR-ACC.

Follow #spec-conventions exactly: IDs, EARS wording with "THE ShiftFlow System SHALL" where
suitable, a priority (Must/Should) on every parent requirement, an "Out of Scope" section, and the
Versioning rule (start with "Version: 1.0" and a change log table).
Take every rule from #security-policies, #business-rules, #tech, #structure and #mcp-integration.
Reference them instead of redefining them. Every NFR must be measurable or objectively testable,
and each NFR says how it is verified (automated test, audit tool run, or manual check with a
written result). An NFR may name a technical constraint only when steering requires it.
Only write requirements.md. If something is missing, list it under "Open Questions".

The eight feature specs already specify most behaviour. Do not repeat it: an NFR states the
system-wide quality and lists the REQ IDs that implement it. Main references:
- Security: REQ-AUTH-03 (lockout), 04 (session cookie), 05 (CSRF), 06 (CORS), 09 (password
  protection), 10, 11, 12; REQ-HOL-08, REQ-HOL-09 (MCP token and read-only).
- Privacy: REQ-AUTH-13 (privacy notice), REQ-AUDIT-06 (user IDs only), REQ-HOL-07 and REQ-HOL-14
  (no employee data outbound or in diagnostics), REQ-HANDOFF-18 (names on offers).
- Concurrency: REQ-HANDOFF-05 and REQ-HANDOFF-22, REQ-SCHED-09.13, REQ-OVER-14.
- Reliability: REQ-HOL-05, REQ-HOL-06, REQ-HOL-10 (timeouts and fallback).
- Audit: REQ-AUDIT-01 to REQ-AUDIT-05.
- Performance: REQ-RULE-05.2 (whole-schedule validation).

Cover:
- NFR-SEC: the security controls above apply to every endpoint; no secrets in the repository
  (only .env.example and mcp.json.example are committed); no stack traces, SQL errors or internal
  paths in any response (INTERNAL_ERROR, #structure); pip-audit and npm audit run with no
  unresolved high or critical findings before each milestone tag.
- NFR-PRIV: data minimisation; user IDs only in audit entries and application logs; passwords,
  tokens and personal contact details never logged; synthetic seed data only; Employee privacy
  boundaries of the visibility matrix.
- NFR-CONC: every concurrent conflicting change has exactly one winner and the others get 409,
  also when the backend runs more than one worker process (no locks held only in memory).
- NFR-REL: holiday provider and MCP failures never block scheduling; time-dependent behaviour is
  testable with a controllable clock; the whole system starts with one Docker Compose command from
  a fresh clone plus a copied .env.example.
- NFR-AUD: audit completeness and immutability across all specs; an entry is saved together with
  the change it records (#business-rules).
- NFR-PERF: validating a Weekly Schedule of up to 200 Shift Slots and 30 Employees returns within
  2 seconds on a developer laptop running the Docker Compose setup (state how it is measured).
- NFR-ACC: every form and action is usable with the keyboard only, every input has a visible
  label, and focus is visible.

Out of scope: high availability, horizontal scaling, production deployment, penetration testing.
```

---

## Review fix prompts

After each spec was reviewed (see `docs/ai-review-log.md`), the team's decisions were sent to Kiro
in the same session with these prompts.

### weekly-schedule v1.1 (ai-review-log #15)

```text
Update .kiro/specs/weekly-schedule/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions; added Shift Manager availability view;
removed implementation details | Team review of v1.0). Keep all existing requirement IDs; never
renumber. Steering was updated: re-read #business-rules and #structure (handoff auto-cancel on
manager reassignment, lock offset evaluation, error check order).

Changes:
1. NEW requirement REQ-SCHED-17 (Must): Shift Manager views Availability Submissions per Shift
   Slot (each Employee's AVAILABLE / UNAVAILABLE / no mark) in OPEN_FOR_AVAILABILITY and later
   states; HR Admin read-only; Employee 403.
2. Remove implementation details, keep observable behaviour:
   - REQ-SCHED-05.1: replace "the injectable clock in core/" with "the current time".
   - REQ-SCHED-05.6: reword as "SHALL evaluate LOCKED and COMPLETED on read or mutation"
     without restating the scheduler constraint from tech.md.
   - REQ-SCHED-15.3: delete the "same transaction" wording; mark it as superseded by 10.6 and
     15.5 (keep the ID, text: "Superseded by REQ-SCHED-10.6 and REQ-SCHED-15.5 in v1.1.").
3. Priorities: REQ-SCHED-12 and REQ-SCHED-13 are Must.
4. Glossary: define "Held Job Role" as a Job Role linked to the Employee by a Qualification
   (term "Qualification" from rule-engine).
5. Reword REQ-SCHED-03.6: a Shift Slot that starts on Saturday and ends after Saturday 23:59
   belongs to the Weekly Schedule of its start day.
6. Add a boundary row to the REQ-SCHED-03 table: a Shift Slot of 08:00 to 08:00 next day on a
   daylight-saving change day is measured as elapsed UTC time (#business-rules); it is 23 or 25
   hours, so 25 hours is rejected with 422.
7. Add acceptance criteria for these team decisions:
   - Creation: the Work Week is identified by its start date, which must be a Sunday; a date
     that is not a Sunday, or a Work Week that has already started, is rejected with 422.
   - A Shift Slot whose start time is outside its Weekly Schedule's Work Week is rejected with 422.
   - Deleting a Shift Slot in DRAFT also deletes its Shift Assignment and Availability Submissions.
   - Assigning an Employee to a Shift Slot that already has one replaces the assignment (same
     validation). Two concurrent assignment changes to the same Shift Slot: one succeeds, the
     other gets 409.
   - While OPEN_FOR_AVAILABILITY, an Employee may change an Availability Mark; the last mark
     counts, and the availability view shows the Employee's own current mark.
   - HR Admin has read-only access to Staffing Gaps, Validation Findings and Availability
     Submissions.
   - Assigning a soft-deactivated Employee (is_active = false) is rejected with 409. Assignment
     changes only apply to Shift Slots whose start time is in the future; otherwise 409.
   - When a Shift Manager changes or removes the assignment of a Shift Slot in PUBLISHED that has
     an OPEN or CLAIMED Handoff Offer, the offer becomes CANCELLED with actor SYSTEM
     (#business-rules); reference the HANDOFF spec by name.
   - The Lock Deadline uses the lock offset in force when the transition is evaluated
     (#business-rules).
   - Weekly Schedule creation succeeds even when public holiday retrieval fails (#business-rules
     fallback); details belong to the HOL spec.
   - Audit actions: SCHEDULE_PUBLISHED (details include weekly_hour_cap_at_publish),
     SCHEDULE_LOCKED and SCHEDULE_COMPLETED (details: previous and new state).
   - When a request fails several checks, the response follows the check order in #structure.
8. Open Questions: remove 1-10, 12 and 13 (now decided). Keep 11 (emergency-override), 14 and 15
   (design.md) and 16 (skill), marked "Deferred".

Do not change anything else. Only write requirements.md.
```

### auth-and-roles v1.1 (ai-review-log #16)

```text
Update .kiro/specs/auth-and-roles/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions; removed untestable and internal
criteria | Team review of v1.0). Keep all existing requirement IDs; never renumber. Steering was
updated: re-read #security-policies (lockout window, account state per request, fixed expiry) and
#structure ("Common error codes").

Changes:
1. REQ-AUTH-01.3: mark as superseded ("Superseded in v1.1: not testable; covered by REQ-AUTH-01.4
   and REQ-AUTH-01.5.").
2. REQ-AUTH-04.5: replace with: WHEN the configured Session Expiry is changed, THE ShiftFlow System
   SHALL issue new session tokens with the new expiry.
3. Add acceptance criteria for these team decisions (reference steering, do not restate it):
   - Error codes from "Common error codes" in #structure: the Generic Login Error uses
     INVALID_CREDENTIALS; missing, invalid or expired session uses UNAUTHENTICATED; CSRF failure
     uses CSRF_FAILED; wrong System Role or visibility scope uses FORBIDDEN.
   - Lockout: the 15-minute window is sliding; attempts while the account is locked neither count
     as failures nor extend the lock (#security-policies). Add boundary rows: failures at 10:00,
     10:05, 10:10, 10:14 and 10:16 do not lock (the 10:00 failure is outside the window);
     a failed attempt at T + 5 minutes during a lock does not move the unlock time from T + 15.
   - Failed attempts are tracked per existing account only; a Login Identifier that matches no
     account is not tracked, and attempts against a Deactivated User do not count.
   - The Login Identifier is compared case-insensitively after trimming leading and trailing
     whitespace.
   - Session Expiry is fixed from login with no renewal; a token is expired from its expiry time
     onward (add a boundary row: request at expiry - 1 second accepted, at expiry 401).
   - On every Authenticated Request, the current account state and System Role are used: a User
     deactivated during a valid session gets 401 UNAUTHENTICATED on the next request; a System
     Role change applies from the next request.
   - The login request does not require a CSRF Token; logout does. Requests with GET are not
     CSRF-checked and any X-CSRF-Token header on them is ignored.
   - A cross-origin request from a non-listed origin receives no CORS allow headers.
   - Login, failed login and lockout are not written to the Audit Log.
   - The Privacy Notice is reachable from every screen for all System Roles; REQ-AUTH-13 stays Must.
4. Open Questions: remove 1, 4-11, 13, 15 and 16 (now decided). Keep 2, 3 and 12 marked
   "Deferred to design.md", and 14 reduced to "exact wording and layout, deferred to design.md".

Do not change anything else. Only write requirements.md.
```

### shift-handoffs v1.1 (ai-review-log #17)

```text
Update .kiro/specs/shift-handoffs/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions | Team review of v1.0). Keep all
existing requirement IDs; never renumber. Steering was updated: re-read #business-rules ("Audit
Log Invariants": an entry is saved together with the change it records) and #security-policies
("PII Boundaries": names on Handoff Offers).

Add acceptance criteria for these team decisions (reference steering, do not restate it):
1. Offer on a Shift Slot of a Weekly Schedule in DRAFT: 403 (an Employee cannot see DRAFT
   schedules, REQ-SCHED-14.1). In OPEN_FOR_AVAILABILITY or COMPLETED: 409.
2. Audit actions: HANDOFF_APPROVED and HANDOFF_REJECTED (REQ-HANDOFF-20.1, 20.2); the rejection
   reason, when given, is stored in the details of HANDOFF_REJECTED. Offer creation and claims
   are not written to the Audit Log.
3. HANDOFF_EXPIRED uses the time of evaluation as its timestamp and stores the shift start time
   in details.
4. Every Audit Log Entry of this spec, and the automatic cancellation of REQ-HANDOFF-14, is saved
   together with the change it records, or nothing is saved (#business-rules).
5. Names: the list of open Handoff Offers and an OPEN offer shown to an Eligible Coworker carry
   no identity of the Offering Employee. Once CLAIMED, the Offering Employee sees the Claimant's
   display name and the Claimant sees the Offering Employee's display name. Both see the
   rejection reason and whether a cancellation was made by SYSTEM.
6. A claim checks the Job Role only; R1_ROLE_MATCH to R4_WEEKLY_CAP run at approval.
7. If the Claimant has been soft-deactivated (is_active = false) before approval, the approval is
   rejected with 409 and the offer stays CLAIMED.
8. Any two concurrent state-changing actions on the same Handoff Offer (claim, approval,
   rejection, cancellation, SYSTEM cancellation): exactly one succeeds, the others get 409.
9. A Shift Manager change that keeps the same assigned Employee does not cancel the offer.
10. A rejection reason that is empty after trimming whitespace is treated as no reason.

Open Questions: remove 2-11 (now decided). Keep 1 (emergency-override), 12 (design.md) and 13
(skill), marked "Deferred".

Do not change anything else. Only write requirements.md.
```

### emergency-override v1.1 (ai-review-log #18)

```text
Update .kiro/specs/emergency-override/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions | Team review of v1.0). Keep all
existing requirement IDs; never renumber. Steering was updated: re-read #structure ("Common error
codes" now includes INTERNAL_ERROR).

Add acceptance criteria for these team decisions (reference steering, do not restate it):
1. A missing or non-affirmative Confirmation is rejected with 422 VALIDATION_ERROR (REQ-OVER-04).
2. Override data on an assignment in DRAFT or OPEN_FOR_AVAILABILITY: 409 CONFLICT. Override data
   sent to an endpoint that is not a Covered Action: 422 VALIDATION_ERROR (REQ-OVER-02.6).
3. A request that carries any override field is an Override Request; if the Confirmation, the
   Justification or the Named Rule Code Set is missing, it is rejected with 422 VALIDATION_ERROR.
4. The 500-character limit applies to the Justification after trimming whitespace, and the
   trimmed text is stored.
5. A value in the Named Rule Code Set that is not one of R1_ROLE_MATCH to R4_WEEKLY_CAP: 422
   VALIDATION_ERROR. A code named twice counts once (it is a set).
6. For the Publish Action, a Shift Assignment in PUBLISHED and a Handoff Offer approval: when the
   validation returns no Violation and the Named Rule Code Set is empty, the action is carried out
   as a normal action and no EMERGENCY_OVERRIDE Audit Log Entry is created. A non-empty set with
   no Violation stays 409 OVERRIDE_MISMATCH (REQ-OVER-06.7).
7. Override on the Publish Action: if any overridden Violation involves a Past Shift Slot, the
   request is rejected with 409 CONFLICT and nothing changes.
8. Order of the two 409 checks: the Past Shift Slot and COMPLETED checks (CONFLICT) run before the
   validation, so they win over OVERRIDE_MISMATCH. Update the related check-order rows.
9. Audit: the action is EMERGENCY_OVERRIDE. It is a separate entry from SCHEDULE_PUBLISHED and
   HANDOFF_APPROVED, saved together with them. The entity is the Weekly Schedule for the Publish
   Action, the Shift Slot for an assignment, and the Handoff Offer for an approval.
10. For an unassignment or reassignment, details record both the previous and the new Employee
    (user IDs).
11. Rejected Override Requests are not written to the Audit Log.
12. If the Audit Log Entry or the change cannot be saved: HTTP 500 with INTERNAL_ERROR (#structure),
    no internal details, nothing saved.
13. A concurrent change to the same Shift Slot or Handoff Offer between re-validation and save:
    the override gets 409 CONFLICT and nothing changes (as in REQ-SCHED-09.13 and REQ-HANDOFF-22).

Open Questions: remove 1-13 (now decided). Keep 14 (design.md) and 15 (skill), marked "Deferred".

Do not change anything else. Only write requirements.md.
```

### audit-log v1.1 (ai-review-log #19)

```text
Update .kiro/specs/audit-log/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions | Team review of v1.0). Keep all
existing requirement IDs; never renumber. Steering was updated: re-read #structure ("Common error
codes" now includes METHOD_NOT_ALLOWED).

Add acceptance criteria for these team decisions (reference steering, do not restate it):
1. The API offers no edit or delete operation on Audit Log Entries; a PUT, PATCH or DELETE request
   to an entry gets HTTP 405 METHOD_NOT_ALLOWED and the entry is unchanged (REQ-AUDIT-05.3, 05.4).
2. Entity Type values: WEEKLY_SCHEDULE, SHIFT_SLOT, HANDOFF_OFFER, SCHEDULING_POLICY (the last one
   for SCHEDULING_POLICY_UPDATED). The Entity Type filter accepts only these values.
3. Date Range: two calendar dates read in the business timezone (#business-rules), both
   inclusive; start equal to end is valid and means one day.
4. An Action Name or Entity Type filter that is not a known value gets 422 VALIDATION_ERROR.
5. Pagination: pages are numbered from 1; the response carries the total number of entries the
   User may see after filters (for a Shift Manager, hidden SCHEDULING_POLICY_UPDATED entries are
   not counted); a page beyond the last page returns 200 with an empty list; a page number below
   1 gets 422. Parameter names belong to design.md.
6. Entries with the same timestamp_utc are ordered by entry ID, newest first, so the order is
   stable between pages.
7. User IDs inside details are also returned with their Display Name, for Shift Managers and HR
   Admins only, resolved at read time; nothing is written back into the entry.
8. The Audit View is a list only; there is no request for a single entry in this version.
9. Reading the Audit View is not written to the Audit Log.
10. Only the nine Action Names of REQ-AUDIT-02 are audited in this version.

Open Questions: remove 1-10 (now decided). Keep 11 (design.md), marked "Deferred".

Do not change anything else. Only write requirements.md.
```

### audit-log v1.1 follow-up (ai-review-log #19)

```text
Small follow-up to .kiro/specs/audit-log/requirements.md, still Version 1.1 (extend the existing
1.1 change log row with "; edit/delete and single-entry responses settled"). Keep all IDs.

1. REQ-AUDIT-05.5: every System Role, including Employee, gets HTTP 405 METHOD_NOT_ALLOWED for an
   edit or delete attempt, because the operation does not exist for anyone; only the 401 and CSRF
   403 of REQ-AUDIT-05.8 come before it.
2. Add a criterion under REQ-AUDIT-07: a GET request for a single Audit Log Entry gets HTTP 405
   METHOD_NOT_ALLOWED (after the 401 and CSRF checks), and no entry data is returned.
3. Add both cases to the boundary table.

Do not change anything else. Only write requirements.md.
```

### public-holidays v1.1 (ai-review-log #20)

```text
Update .kiro/specs/public-holidays/requirements.md to Version 1.1. Add a change log row
(2026-12-11 | Resolved open questions with team decisions | Team review of v1.0). Keep all
existing requirement IDs; never renumber. Steering was updated: re-read #mcp-integration ("Runtime
Rules") and #security-policies (matrix row for holiday refresh and staleness warnings).

Changes:
1. Priorities: REQ-HOL-12 and REQ-HOL-13 are Must.
2. Add acceptance criteria for these team decisions (reference steering, do not restate it):
   - Fresh Holiday Data means at least one successful retrieval and not Stale; a year never
     retrieved is not fresh. A result rejected by validation is a Failed Retrieval Attempt.
     Remove the "See Open Question" notes from the glossary.
   - Valid calendar years are 2000 to 2100. A date range is at most 366 days; start equal to end
     is valid; start after end is invalid. Israel only, no region parameter.
   - The Holiday Lookup Tool returns each holiday's date and English name.
   - MCP errors as in #mcp-integration: a missing or wrong MCP Token gets HTTP 401 before any tool
     runs; tool errors use VALIDATION_ERROR, NOT_FOUND or PROVIDER_ERROR.
   - A provider response that has not arrived before 5 seconds counts as a timeout. The backend's
     call to the MCP Server times out after 8 seconds and counts as a Failed Retrieval Attempt.
   - A Manual Refresh whose Retrieval Attempt fails returns 200 with a failed outcome (the
     request itself is valid; scheduling is never blocked).
   - Only a Shift Manager may trigger a Manual Refresh. Shift Managers and HR Admins see the
     Staleness Indicator and the No-Data Warning; Employees see only the Holiday Shift flag.
   - A Manual Refresh is not written to the Audit Log.
   - A successful retrieval replaces all stored Holiday Dates of that calendar year.
   - The Staffing Gap Check Tool and the Rule Violation Check Tool use the Lifecycle State that is
     due at the time of the call, without saving it (REQ-HOL-09.6); the Rule Violation Check Tool
     accepts a Weekly Schedule in any Lifecycle State.
   - Two Retrieval Attempts for the same calendar year may run at the same time; the one that
     finishes last decides the stored data, and neither returns an error to the user.
3. Open Questions: remove 1-13 (now decided). Keep 14 (design.md) and 15 (skill), marked
   "Deferred".

Do not change anything else. Only write requirements.md.
```

### hours-summary v1.1 (ai-review-log #22)

```text
Update .kiro/specs/hours-summary/requirements.md to Version 1.1. Add a change log row
(2026-12-12 | Resolved open questions with team decisions | Team review of v1.0). Keep all
existing requirement IDs; never renumber.

Changes:
1. REQ-REPORT-08.1: the Compliance Summary lists every active Employee (with zero hours when the
   Employee has no Counted Shift Slot) and every soft-deactivated Employee (is_active = false) who
   has at least one Counted Shift Slot in the Work Week. A soft-deactivated Employee's row is
   marked as deactivated. Update REQ-REPORT-08.4 to match (an empty list only when there are no
   such Employees).
2. Add acceptance criteria for these team decisions:
   - Each Employee Row carries the user ID and the Display Name, resolved at read time.
   - The request for an Employee Row by user ID is a Shift Manager and HR Admin operation. An
     Employee gets their own row through a separate "own row" request. An Employee who uses the
     by-ID request gets 403 FORBIDDEN (System Role check, before 404 in the Check Order), whether
     or not the requested user exists. Update REQ-REPORT-07 and REQ-REPORT-09.2 to match.
   - A Shift Manager or HR Admin who requests the row of an existing user whose System Role is not
     Employee gets 404 NOT_FOUND.
   - Hours Remaining and Hours Exceeded compare the unrounded Total Assigned Hours with the Stored
     Weekly Cap, as R4_WEEKLY_CAP does (REQ-RULE-04.3, 04.4); only the shown values are rounded.
     Add a boundary row: 42:00:10 against a cap of 42 is exceeded, shown as 0.00 exceeded hours
     rounded.
   - Publication with an accepted Emergency Override (REQ-OVER-08.1): every Employee named in an
     overridden Violation gets the Override Indicator yes for that Work Week.
   - The Override Indicator follows the current Shift Assignments only (keep REQ-REPORT-06.4).
   - An Employee sees the Override Indicator in their own row (never the Justification or rule
     codes, REQ-REPORT-06.5).
   - Rows of the Compliance Summary are ordered by Display Name, A to Z.
3. Open Questions: remove 1-10 (now decided). Keep 11 (design.md) and 12 (skill), marked
   "Deferred".

Do not change anything else. Only write requirements.md.
```

### hours-summary v1.1 follow-up (ai-review-log #22)

```text
Small follow-up to .kiro/specs/hours-summary/requirements.md, still Version 1.1 (extend the
existing 1.1 change log row with "; tie order and own-row access settled"). Keep all IDs.

1. Confirmed: REQ-REPORT-06.7 shows the indicator only while the named Employee still holds at
   least one Counted Shift Slot in that Work Week. No change needed.
2. Rows with the same Display Name are ordered by user ID, ascending (add to REQ-REPORT-08.8).
3. The own-row request is an Employee operation: a Shift Manager or HR Admin who sends it gets
   403 FORBIDDEN (System Role check). Add a criterion under REQ-REPORT-09 and a boundary row.

Do not change anything else. Only write requirements.md.
```

### platform v1.1 (ai-review-log #23)

```text
Update .kiro/specs/platform/requirements.md to Version 1.1. Add a change log row
(2026-12-12 | Resolved open questions with team decisions; four NFRs lowered to Should | Team
review of v1.0). Keep all existing IDs; never renumber. Steering was updated: re-read #structure
(docs/verification/) and #security-policies ("Audit Log Database Protection").

Changes:
1. Priorities: NFR-CONC-02, NFR-PRIV-01, NFR-REL-02 and NFR-ACC-03 are Should. All others stay Must.
2. Team decisions (add or adjust criteria, reference steering, do not restate it):
   - Verification Records are stored in docs/verification/, one file per Milestone Tag (for
     example docs/verification/m-beta.md), using the content defined in the Glossary.
   - NFR-PERF-01 records the actual laptop configuration; no minimum configuration is required.
   - NFR-REL-04.2: 300 seconds with images already built; build time is not counted.
   - NFR-SEC-04: a high or critical finding without an available fix may be accepted only with an
     ADR in docs/decisions/ that names the finding and the reason.
   - NFR-SEC-02.4: the secret scan uses gitleaks run through Docker (an ADR records this choice).
   - NFR-CONC-02: 4 Worker Processes is a test value, not a deployment default.
   - NFR-PRIV-04.1: synthetic emails use the reserved domain example.com.
   - NFR-AUD-03: add a criterion that the application's database user has no UPDATE or DELETE
     privilege on the Audit Log table (#security-policies), verified by an automated test.
   - NFR-REL-01.2: the 1-second processing margin is accepted.
   - NFR-REL-04: seed data loads automatically on first start when the database is empty, so the
     one-command start gives a usable demo.
   - End-to-end tests run in Chromium only. The contrast check of NFR-ACC-03.2 is manual with the
     browser developer tools; no accessibility library is added.
3. Open Questions: remove 1-6, 8, 11-13 and 14-15 (now decided; 15 has no further targets).
   Keep 7, 9 and 10, marked "Deferred to design.md".

Do not change anything else. Only write requirements.md.
```
