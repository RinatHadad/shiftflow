Version: 1.4

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; no content change (platform changes v1.3 to v1.9 checked: the policy update L13 already answers `409` on a lock timeout, which covers its wait behind a publication under L06). | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | `qualification_service.employees_holding` added for weekly-schedule S14 (REQ-SCHED-17). | weekly-schedule design review: a service may use another feature only through its services (platform 2.2), not its repositories. |
| 2026-12-12 | Updated to requirements v1.2 and platform design v1.2: `PolicyUpdate` keeps StrictInt and cites REQ-RULE-07.5 (`8.0` rejected); new 9.3 (SCR-27 Job Roles) and 9.4 ("My Job Roles" panel on SCR-10); former Open Questions 1 and 2 removed (closed by platform 2.4, 6.1 and 8.8); Open Question 3 passed to the audit-log design; 1.3 and Testing Strategy updated. | Team decisions on the review of v1.0. |
| 2026-12-12 | Initial design of the Scheduling Rule Engine, Scheduling Policy and Job Roles (requirements v1.1, platform design v1.1 as baseline). | Design milestone for the `rule-engine` specification. |

# Design Document: Rule Engine, Scheduling Policy and Job Roles

## Overview

### 1.1 What the rule engine owns

This design implements `.kiro/specs/rule-engine/requirements.md` v1.2 (`REQ-RULE-01` to `REQ-RULE-12`). Architecture, check order, locks, tables, routes, error classes and the test approach come from `.kiro/specs/platform/design.md` v1.9 and are referred to by section number ("per platform design 4.2"), not repeated.

The rule engine owns:

- **R1 to R4** as pure functions in `domain/rules.py`, and the `Violation` value and its output format in `domain/violations.py`.
- **Three validation scopes** (one assignment, one Weekly Schedule, one Claimant) that share one domain function, `evaluate_scope`.
- **Scheduling Policy** (min rest, weekly cap, lock offset): read, update, validation of values.
- **Job Role catalogue** and **Qualifications** (`job_roles`, `user_job_roles`), which feed `R1_ROLE_MATCH`.

It adds no table, column, route, role, environment variable, dependency or error code. All of them are in platform design 5.3, 6.4 and 3.6.

### 1.2 Who calls the engine

| Caller (spec) | Route (platform 6.4) | Call | Requirement |
| --- | --- | --- | --- |
| `weekly-schedule`, `assignment_service` | S7 | `validate_assignment` | REQ-RULE-05.1 |
| `weekly-schedule`, `schedule_service` | S9, S10 | `validate_schedule` | REQ-RULE-05.2 |
| `shift-handoffs`, `handoff_service` | H8 | `validate_claimant` | REQ-RULE-05.3 |
| `emergency-override`, `override_service` | S7, S9, H8 | Receives the result of the call above (one validation per request, platform 3.1 notes); derives the Current Violation Code Set itself | REQ-RULE-05.1 to 05.3 |
| `shift-holiday-ops-mcp`, `check_rule_violations` | MCP tool (platform 7.2) | Same domain function with the same read queries | REQ-RULE-05.8 |
| `hours-summary` | T1 to T3 | No validation. Reuses `round_hours` and the week attribution of R4 | REQ-RULE-04.1, 04.2, 05.11, 06.5 |
| `weekly-schedule`, `shift_slot_service` | S4, S5 | `JobRoleService.lock_active_for_slot` (REQ-RULE-11.5) | REQ-RULE-11.5 |
| `weekly-schedule`, `lifecycle_service` | settle | `PolicyService.current_values` (lock offset) | REQ-RULE-07.1, 09.1 |

### 1.3 Requirement coverage

| Requirement | Designed in |
| --- | --- |
| REQ-RULE-01 to 04 | 3.2 to 3.5 |
| REQ-RULE-05, 06 | 3.1, 3.6, Validation Scopes and Queries, 7.3 |
| REQ-RULE-07 to 09 | Scheduling Policy, 7, 8(b), 9.1 |
| REQ-RULE-10, 11 | Job Roles and Qualifications (6.1, 6.2), 7, 8(c), 9.3 |
| REQ-RULE-12 | Job Roles and Qualifications (6.3), 7, 9.2, 9.4 |

Closed here: requirements Open Question 14 (validation endpoints). Only the whole-schedule scope has a route (S10, platform 6.4); assignment and Claimant validation are service calls. Question 1 tracks the remaining boundary review.

## Architecture

Placement follows `structure.md` and platform design 2.2: pure rules in `domain/`, data loading and transactions in `services/`, SQL in `repositories/`, HTTP in `api/`. The API (through `validation_service`) and the MCP server call the same domain function, so the rules exist once (ADR-001, REQ-RULE-05.8).

```mermaid
flowchart LR
    WS[weekly-schedule: S7, S9, S10] --> VS[services/validation_service.py]
    HO[shift-handoffs: H8] --> VS
    VS -->|4 read queries| REPO[repositories]
    VS --> ENG[domain/rules.py evaluate_scope]
    MCP[mcp_server check_rule_violations] -->|same read methods| REPO
    MCP --> ENG
    ENG --> VIO[domain/violations.py]
    ENG --> POL[domain/policy.py PolicyValues]
```

## Data Models

No new table or column. Tables used (platform 5.3): `scheduling_policy`, `job_roles`, `user_job_roles` (owned, written here); `shift_slots` and `users` (read only; `shift_slots` is also counted by the two guards of 6.1 and 6.3). Constraints relied on: `uq_job_roles_name_lower`, `uq_scheduling_policy_singleton`, the `CHECK` ranges of `scheduling_policy`, `ix_shift_slots_assigned_employee_id_start_time`, `ix_shift_slots_required_job_role_id_start_time`, `ix_user_job_roles_job_role_id` (platform 4.3, 5.3). Python value types are in 2.1 to 2.3, DTOs in 7.1. Implements REQ-RULE-07.1, 10.7, 12.1.

## Components and Interfaces

Layer rules are those of platform design 2.2. `domain/` receives all data and the time zone as arguments. No R1 to R4 rule depends on the current time, so the engine functions take no `now`. The only time-dependent decisions of this spec (the two "future Shift Slot" guards) use `now` from the injectable clock in `services/` and compare in SQL (sections 6.1 and 6.3).

### 2.1 `domain/violations.py` (REQ-RULE-06, 05.7, 05.11)

```python
@dataclass(frozen=True, slots=True)
class Violation:                       # RuleCode comes from domain/enums.py (platform 2.3)
    rule_code: RuleCode
    employee_id: UUID
    shift_slot_ids: tuple[UUID, ...]   # at least one id
    measured_hours: Decimal | None = None   # set for R3_MIN_REST and R4_WEEKLY_CAP only
    limit_hours: Decimal | None = None      # same
def round_hours(duration: timedelta) -> Decimal            # 2 decimals, half up
def sort_violations(items: Iterable[Violation]) -> tuple[Violation, ...]
```

`__post_init__` raises `ValueError` unless both hours fields are set for R3 and R4 and both are `None` for R1 and R2 (REQ-RULE-06.3). `round_hours` computes `Decimal(microseconds) / 3_600_000_000` and quantizes with `ROUND_HALF_UP`. Sort key: `(rule order R1..R4, employee_id, shift_slot_ids)` (platform 10.2).

### 2.2 `domain/rules.py` (REQ-RULE-01 to 05)

```python
@dataclass(frozen=True, slots=True)
class ShiftSpan:
    slot_id: UUID; employee_id: UUID
    start: datetime; end: datetime       # aware UTC, end > start (else ValueError)
    required_job_role_id: UUID

def check_role_match(span: ShiftSpan, held: frozenset[UUID]) -> Violation | None
def find_overlaps(spans: Sequence[ShiftSpan]) -> tuple[tuple[ShiftSpan, ShiftSpan], ...]   # one Employee
def find_rest_pairs(spans: Sequence[ShiftSpan]) -> tuple[tuple[ShiftSpan, ShiftSpan], ...] # nearest neighbours
def check_min_rest(spans: Sequence[ShiftSpan], min_rest_hours: int) -> tuple[Violation, ...]
def check_weekly_cap(spans: Sequence[ShiftSpan], cap_hours: int, tz: ZoneInfo) -> tuple[Violation, ...]
def evaluate_scope(spans: Sequence[ShiftSpan], qualifications: Mapping[UUID, frozenset[UUID]],
                   policy: PolicyValues, tz: ZoneInfo, scope_slot_ids: AbstractSet[UUID]) -> tuple[Violation, ...]
```

`spans` contains the Assigned Shifts of one or more Employees (the scope slots plus their context). `scope_slot_ids` selects what is reported (section 3.6). A duplicate `slot_id` in `spans` raises `ValueError`. The week of a span is computed with the Work Week helper of `domain/time_rules.py` (platform 2.3; the call is `work_week_start(local_date_of(span.start, tz))`, and if the helper has another name the only change is this call).

### 2.3 `domain/policy.py` (REQ-RULE-07.1 to 07.3, 07.8)

```python
MIN_REST_HOURS_RANGE: Final = (0, 24); WEEKLY_HOUR_CAP_RANGE: Final = (1, 80); LOCK_OFFSET_HOURS_RANGE: Final = (0, 168)
DEFAULT_POLICY: Final = PolicyValues(8, 42, 24)
@dataclass(frozen=True, slots=True)
class PolicyValues:                    # __post_init__: each value is an int (not bool) inside its range, else ValueError
    min_rest_hours: int; weekly_hour_cap: int; lock_offset_hours: int
```

The ranges live only here. The request DTO (7.1) reads them, and the `CHECK` constraints of `scheduling_policy` (platform 5.3) are the third guard.

### 2.4 Services, repositories and API modules (module map, platform 2.4)

| Module | Responsibility | Public functions (typed) | Implements |
| --- | --- | --- | --- |
| `services/validation_service.py` | Loads data, builds `ShiftSpan`s, calls `evaluate_scope`. Takes the open `Session` of the caller. Takes no lock itself (the caller holds the locks of platform 4.2). Never filters on `is_active`. | `validate_assignment(session, *, slot_id: UUID, employee_id: UUID) -> tuple[Violation, ...]`; `validate_schedule(session, *, schedule_id: UUID) -> tuple[Violation, ...]`; `validate_claimant(session, *, slot_id: UUID, claimant_id: UUID) -> tuple[Violation, ...]` | REQ-RULE-05, 06 |
| `services/policy_service.py` | Read, update, audit entry of the policy. | `read() -> PolicyRead`; `current_values(session) -> PolicyValues`; `update(*, actor: Actor, body: DeferredBody[PolicyUpdate]) -> PolicyRead` | REQ-RULE-07, 08, 09 |
| `services/job_role_service.py` | Catalogue and the deactivation guard. | `list_all() -> list[JobRoleRead]`; `create(*, actor, body) -> JobRoleRead`; `rename(*, actor, job_role_id: str, body) -> JobRoleRead`; `deactivate(*, actor, job_role_id: str) -> JobRoleRead`; `reactivate(*, actor, job_role_id: str) -> JobRoleRead`; `lock_active_for_slot(session, job_role_id: UUID) -> None` | REQ-RULE-10, 11 |
| `services/qualification_service.py` | Employee list, Qualifications. | `list_employees() -> list[EmployeeRead]`; `list_for_user(*, actor, user_id: str) -> QualificationsRead`; `add(*, actor, user_id: str, body) -> QualificationsRead`; `remove(*, actor, user_id: str, job_role_id: str) -> None`; `employees_holding(session, job_role_id: UUID) -> list[EmployeeBrief]` (`id`, `full_name`, `is_active`; every Employee holding the Job Role, inactive ones included; read-only, runs in the caller's transaction; used by weekly-schedule S14) | REQ-RULE-12, REQ-SCHED-17 |
| `repositories/policy_repository.py` | `get(session)`, `get_for_update(session)`, `save(session, values, updated_at, updated_by)`. | | REQ-RULE-07 |
| `repositories/job_role_repository.py` | CRUD on `job_roles`; `count_future_slots_requiring(session, job_role_id, now) -> int` (reads `shift_slots`: `start_time > now`). | | REQ-RULE-10, 11 |
| `repositories/qualification_repository.py` | `for_employees(session, ids) -> dict[UUID, frozenset[UUID]]` (no join on `job_roles.is_active`), add, remove, `count_future_assigned_requiring(session, employee_id, job_role_id, now) -> int`. | | REQ-RULE-12 |
| `api/scheduling_policy.py`, `api/job_roles.py`, `api/employees.py` | Routes R1 and R2, R3 to R7, R8 to R11 with `roles` (platform 3.2). One service call per route. | | 7.1, 7.2 |
| `schemas/policy.py`, `job_role.py`, `qualification.py`, `violation.py` | DTOs of 7.1. | | NFR-PRIV-05 |

The shift reads of validation (slot, assigned shifts in a window) are read methods of `shift_slot_repository.py` (owner `weekly-schedule`). The `mcp_server` cannot import `services/` (platform 2.2), so the MCP tool calls the same read methods and `evaluate_scope` itself. Both sides build `ShiftSpan` from the same five columns. REQ-RULE-05.8 is verified by a parity test (Testing Strategy).

## Rule Algorithms

### 3.1 Common definitions

- **Instants.** Every start and end is an aware UTC `datetime`. Comparison and subtraction are exact (`timedelta`, no floating point). Nothing is rounded before a decision (REQ-RULE-05.11, platform 4.4).
- **Sort key** of a span: `(start, end, slot_id)`. Every group is sorted once by it, so the output does not depend on input order (REQ-RULE-05.7).
- **Subjects.** R1: one Shift Assignment. R2 and R3: one pair of spans. R4: one Employee in one Work Week. Each subject yields at most one Violation (REQ-RULE-05.6, 04.6).
- **Pair order.** `shift_slot_ids` of a pair is `(earlier, later)` by the sort key. For R4 it is all counted spans in sort-key order.
- **Rounding** (`round_hours`) is applied only when a `Violation` is built. A gap of 7:59:59 is a violation and is shown as `8.0` against limit `8`.

### 3.2 R1_ROLE_MATCH (REQ-RULE-01)

`held` is the set of job role ids of the Employee in `user_job_roles`. Violation iff `span.required_job_role_id not in held`. The Violation has `employee_id` of the span and `shift_slot_ids = (slot_id,)`, no hours (REQ-RULE-01.1 to 01.3). A deactivated Job Role still counts as held (REQ-RULE-12.8). An Employee with no entry in `qualifications` has an empty set. Unassigned slots are never passed in.

Example: slot requires Barista, Dana holds {Cashier}: one `R1_ROLE_MATCH`, `employee_id` Dana, `shift_slot_ids` [slot].

### 3.3 R2_NO_OVERLAP (REQ-RULE-02)

For one Employee, sorted spans `s[0..n-1]`: for each `i`, for `j > i` while `s[j].start < s[i].end`, report the pair `(s[i], s[j])`; stop at the first `j` with `s[j].start >= s[i].end`. Because starts are non-decreasing and `s[i].start <= s[j].start < s[j].end`, the condition `s[j].start < s[i].end` equals `A.start < B.end AND B.start < A.end` of `business-rules.md`. All pairs are found, including a long shift that overlaps a non-adjacent one. Equality `A.end == B.start` is no overlap (REQ-RULE-02.2). Only spans of the same Employee are compared (REQ-RULE-02.5). Spans keep actual instants, so midnight crossings and adjacent weeks work (REQ-RULE-02.3). No hours fields (REQ-RULE-02.4).

Example: A 08:00 to 16:01, B 16:00 to 22:00, same day: one `R2_NO_OVERLAP` with ids `[A, B]`. With B starting 16:01 the pair is clean (back-to-back, gap 0), and R3 may apply.

### 3.4 R3_MIN_REST (REQ-RULE-03)

Nearest neighbours are defined per span `X`, among spans that do not overlap `X`:

- `N(X)`: the span with the smallest sort key among those with `start >= X.end` (found by `bisect_left` on the starts).
- `P(X)`: the span with the largest `(end, start, slot_id)` among those with `end <= X.start` (found by `bisect_right` on the ends of a second sorted list).

The evaluated pairs are `{(X, N(X))} ∪ {(P(X), X)}` over all spans, de-duplicated (REQ-RULE-03.1). Overlapping pairs are never in this set, so R3 is not evaluated for them (REQ-RULE-03.7, `business-rules.md`). With a missing side nothing is evaluated for it (REQ-RULE-03.6). Using both `N` and `P` keeps a pair that one side alone would miss, for example `A 00:00-20:00`, `B 02:00-04:00`, `C 22:00-`: the pairs are `(A, C)` and `(B, C)`.

For a pair `(S, T)`: `gap = T.start - S.end`. Violation iff `gap < timedelta(hours=min_rest_hours)`, so a gap equal to the limit passes (REQ-RULE-03.2, 03.3). `measured_hours = round_hours(gap)`, `limit_hours = min_rest_hours` (REQ-RULE-03.4). Midnight, week boundaries and any schedule state are handled by using instants (REQ-RULE-03.5). With `min_rest_hours = 0` no pair can violate.

Example (limit 8): A ends 14:00, B starts 21:59. Gap 28 740 s `<` 28 800 s: `R3_MIN_REST`, `measured_hours` 7.98, `limit_hours` 8. B at 22:00: gap equals the limit, no violation. With shifts A, B, C in order and A to B exactly 8:00, only `(A,B)` and `(B,C)` are evaluated, never `(A,C)`.

### 3.5 R4_WEEKLY_CAP (REQ-RULE-04)

Week of a span: the Sunday-based Work Week of the **local calendar date of its start** in the Business Time Zone (`tz`). A shift that starts Saturday 23:59:30 belongs to that week, and one that starts Sunday 00:00:00 to the next, so no instant falls between weeks (REQ-RULE-04.1, 04.2). The whole duration counts in the start week, none in the following week.

For each `(employee, week)` that has an in-scope span: `total = sum(end - start)` over all spans of that employee in that week. Violation iff `total > timedelta(hours=cap)`, so equality passes (REQ-RULE-04.3, 04.4). One Violation per Employee and week (REQ-RULE-04.6), `shift_slot_ids` all counted spans (REQ-RULE-04.7), `measured_hours = round_hours(total)`, `limit_hours = cap` (REQ-RULE-04.5). Spans of adjacent weeks are context for R2 and R3 only and are never added to this week.

Example (cap 42): 34 h in the week plus Saturday 22:00 to Sunday 06:00 (8 h) gives 42:00: no violation, and the following week gets 0 h from this shift. Total 42:01 gives `measured_hours` 42.02, `limit_hours` 42.

**Daylight saving (Asia/Jerusalem).** Decisions use UTC instants, so DST never changes R2 or R3. Elapsed time is what counts for R4 (REQ-RULE-05.11). Thursday 2026-03-26 22:00 to Friday 06:00 local crosses the spring change (Friday 02:00 to 03:00) and is 7 h, in the week of Sunday 2026-03-22. Saturday 2026-10-24 22:00 to Sunday 06:00 crosses the autumn change (Sunday 02:00 to 01:00) and is 9 h, in the week of Sunday 2026-10-18. Week membership uses the local date, so the shift of the second example is not moved to the next week by the offset change.

### 3.6 Complete reporting (REQ-RULE-05.4 to 05.6)

`evaluate_scope` runs the four rules independently and has no early exit. Steps: group spans by Employee and sort; R1 for each in-scope span; R2 and R3 pairs where **at least one** slot is in `scope_slot_ids`; R4 for each `(employee, week)` that contains an in-scope span; `sort_violations`. A Shift Assignment that breaks several rules gets one Violation per rule. No violation gives `()` (REQ-RULE-05.5). The cost is O(n log n) (platform 10.2, NFR-PERF-01.3).

| Scope | `spans` | `scope_slot_ids` | Reported |
| --- | --- | --- | --- |
| Assignment | the Employee's other assigned spans in the window plus the candidate (a span with the candidate's `slot_id` is replaced) | the candidate slot | R1 of the candidate, pairs with the candidate, R4 of the candidate's week |
| Weekly Schedule | assigned spans of all Employees of the schedule in the window (platform 10.2) | all assigned slots of the schedule | every assignment of the schedule, including pairs with a neighbour in an adjacent week |
| Claimant | as Assignment, with `employee_id` = Claimant and the offered slot as candidate | the offered slot | same as Assignment (REQ-RULE-05.3) |

Pairs that do not involve the candidate are not reported by the assignment scope (REQ-RULE-05.1 says "for that assignment"). Removing an assignment is not validated: it cannot create a violation, because the gap of a new neighbour pair is at least the sum of the gaps it replaces.

## Validation Scopes and Queries

All three calls follow the four-query pattern of platform design 10.2. The policy is read **first and once**, so the validation uses the values in force when it starts (REQ-RULE-05.9, 09.3).

| Step | Assignment and Claimant | Weekly Schedule |
| --- | --- | --- |
| 1 | `SchedulingPolicy` row (`policy_repository.get`) | same |
| 2 | The candidate slot by id | Shift Slots of the schedule |
| 3 | Assigned slots of the Employee with `start_time` in the window | Assigned slots of all Employees of step 2 in the window |
| 4 | Qualifications of the Employee (`user_job_roles`, no `is_active` filter) | Qualifications of those Employees |

Window: from the UTC instant of the start of the candidate's (or schedule's) Work Week minus 48 hours, to the UTC start of the following Work Week plus 48 hours, inclusive. A neighbour outside it is more than 24 hours from every span of the week, so it can break neither R2 nor R3 (limit at most 24 h, platform 10.2). It uses `ix_shift_slots_assigned_employee_id_start_time`. Rows of soft-deactivated Employees are loaded like others (REQ-RULE-05.10). Slots of schedules in any state are loaded (REQ-RULE-03.1).

Result type: `tuple[Violation, ...]`, sorted. API mapping is `ViolationRead` (section 7.3). Callers decide what to do (block, save as finding, compare codes). Locks and snapshot are the caller's:

- S7 and H8 call after their locks (L05, L09). S9 calls after L06. The Employee rows are locked `GUARD_EXCLUSIVE`, so the loaded assignments cannot change during the call.
- S10 and the MCP tool run in a read-only `REPEATABLE READ` transaction (platform 4.1).
- `validate_claimant` does not read the offer. `handoff_service` checks the `CLAIMED` state (REQ-RULE-05.3) and passes the slot and Claimant ids.

## Scheduling Policy

Implements REQ-RULE-07, 08, 09. Lock L13 (platform 4.2).

**Read (R1).** `PolicyService.read` runs in a read-only transaction and maps the single row to `PolicyRead`. There is always one row (platform 5.7, `uq_scheduling_policy_singleton`); a missing row is an `InternalError`. Roles SM and HR only (REQ-RULE-08.3, 08.4).

**Update (R2).**

1. Stage 1 and 2 (`ShiftFlowRoute`): `401`; CSRF; only `HR_ADMIN` (`403` for Employee and Shift Manager, REQ-RULE-08.1, 08.2, 08.5).
2. Stage 6: `body.parse()` into `PolicyUpdate`. All three values are required and must be strict JSON integers inside their ranges (section 7.1). Every invalid field is reported together; nothing is saved (REQ-RULE-07.3 to 07.6, 07.9).
3. `now = clock.now()` once. Main transaction: `policy_repository.get_for_update` (`FOR UPDATE`, mode `LEAF`), read the old values, `save` the three columns in one `UPDATE` with `updated_at = now`, `updated_by = actor.id` (REQ-RULE-07.8).
4. `AuditWriter.record(session, ...)` in the same transaction: action `SCHEDULING_POLICY_UPDATED`, entity `SCHEDULING_POLICY` with the policy row id, actor USER, `details = {"old": {...}, "new": {...}}` with the three values each (REQ-RULE-07.7, 07.10). The entry is written by `policy_service`. If it fails, the update rolls back (platform 4.1, NFR-AUD-02).
5. Commit; return `PolicyRead`.

An update with the same values is still saved and audited (REQ-RULE-07.7 says "saved"). Two concurrent updates serialize on the row lock; each audit entry shows the values it replaced.

**Applicability (REQ-RULE-09).** The update touches only `scheduling_policy` and the audit table, so existing schedules and assignments are not revalidated or changed (REQ-RULE-09.2). Every validation reads the row at its own start (Validation Scopes and Queries): later ones see the new values (09.1, 09.4); one that already read the row finishes with the old values (09.3). `weekly_hour_cap_at_publish` is not touched (platform 5.3, `weekly-schedule`).

## Job Roles and Qualifications

Audit: none of these routes writes an audit entry (platform 6.4 and 6.5, `not_audited`). Locks use `lock_guard` of platform 2.3.

### 6.1 Job Role catalogue (REQ-RULE-10, 11)

| Action (route) | Locks | Behavior |
| --- | --- | --- |
| Create (R4) | none; unique index `uq_job_roles_name_lower` (platform 4.3) | Trim name, 1 to 80 characters. Insert active. A duplicate (case-insensitive) is mapped to `409` (REQ-RULE-10.1, 10.2, 10.7, 10.8). |
| Rename (R5) | none; the `UPDATE` locks the row, same unique index | Load (`404`), update the name. Renaming to its own name in another case is allowed. A deactivated Job Role may be renamed (REQ-RULE-10.6, 10.8, 10.9). |
| Deactivate (R6) | **L14**: Job Role `GUARD_EXCLUSIVE` (`FOR NO KEY UPDATE`), then the count | `count_future_slots_requiring(job_role_id, now) > 0` gives `409`. Otherwise `is_active = false` (REQ-RULE-11.1 to 11.4). |
| Reactivate (R7) | none | `is_active = true` (REQ-RULE-10.10). |
| Read (R3) | none, read-only snapshot | All Job Roles, active and inactive, ordered by `lower(name)`, `id`. |

Decisions: deactivating an inactive role and reactivating an active one return `200` with the unchanged role (idempotent, no error). "Future" means `shift_slots.start_time > now` in a schedule of any state; a slot starting exactly at `now` is not future (glossary, REQ-RULE-11.3). `now` is read once from the clock at the start of the service call (REQ-RULE-11.4). The guard serializes with Shift Slot creation, because `shift_slot_service` takes `FOR SHARE` on the Job Role through `lock_active_for_slot` (L02) and that conflicts with `FOR NO KEY UPDATE`. Whichever commits first decides: a slot added first makes the deactivation `409`; a deactivation first makes the slot request `409` (REQ-RULE-11.5).

### 6.2 `lock_active_for_slot` (REQ-RULE-11.5)

`JobRoleService.lock_active_for_slot(session, job_role_id)` takes `GUARD_SHARE` on the Job Role, raises `NotFoundError` if missing and `ConflictError` if `is_active` is false. `weekly-schedule` calls it in S4 and S5 inside its own transaction (L02).

### 6.3 Qualifications (REQ-RULE-12)

Check order inside each route follows platform 3.1: existence of the user, then the Job Role, then (for remove) the Qualification (`404`); visibility (Employee only own, `403`); state (`409`); request body (`422`). The target must have System Role `EMPLOYEE`; otherwise `422 VALIDATION_ERROR` with `fields: [{"field": "user_id", ...}]` (REQ-RULE-12.5). As a `422` check it runs after the `409` checks.

| Action (route) | Locks (**L15**) | Behavior |
| --- | --- | --- |
| Add (R10) | Job Role `GUARD_SHARE`, then Employee `GUARD_EXCLUSIVE` | `404` user or role; `409` if the Job Role is inactive (REQ-RULE-12.7) or already held (duplicate key); insert (REQ-RULE-12.1). |
| Remove (R11) | Employee `GUARD_EXCLUSIVE` | `404` if user, role or the Qualification does not exist. `409` if `count_future_assigned_requiring(employee_id, job_role_id, now) > 0` (REQ-RULE-12.6). Delete (REQ-RULE-12.2). |
| Read one (R9) | none, snapshot | Employee: own id only. SM and HR: any Employee. Includes inactive Job Roles (REQ-RULE-12.8 to 12.11). |
| Employee list (R8) | none, snapshot | Employees only, with their Job Roles, no email (platform 6.4 note). |

The Employee lock serializes these routes with assignment changes (L05) and with validation of that Employee, so an assignment is never validated against a Qualification that is being removed. Deactivating a Job Role does not touch `user_job_roles` (REQ-RULE-12.8).

## API Details (Routes R1 to R11)

All paths start with `/api/v1`. Inputs are deferred and strict (`extra="forbid"`, platform 3.2 and 6.1); a path id that is not a UUID is `404`. Status codes follow the check order of platform 3.1. `401`, CSRF `403` and role `403` come first on every route, so they are left out of the "Errors" column unless a role rule is specific. Any unknown query parameter gives `422`. These routes use their stage 3 and 4 checks as listed.

### 7.1 DTOs

| DTO | Fields (all always present) |
| --- | --- |
| `PolicyRead` | `min_rest_hours: int`, `weekly_hour_cap: int`, `lock_offset_hours: int`, `updated_at: datetime` (UTC `Z`) |
| `PolicyUpdate` (request) | `min_rest_hours: StrictInt` (0 to 24), `weekly_hour_cap: StrictInt` (1 to 80), `lock_offset_hours: StrictInt` (0 to 168). Required, bounds from `domain/policy.py`. A float (also `8.0`), string, boolean or null is rejected with `422`. REQ-RULE-07.5 (v1.2) lists `8.0` as rejected, so StrictInt is the specified behavior. |
| `JobRoleRead` | `id: UUID`, `name: str`, `is_active: bool` |
| `JobRoleCreate`, `JobRoleRename` (request) | `name: str`, trimmed, 1 to 80 characters |
| `EmployeeRead` | `id: UUID`, `full_name: str`, `is_active: bool`, `job_roles: list[JobRoleRead]` |
| `QualificationAdd` (request) | `job_role_id: UUID` |
| `QualificationsRead` | `user_id: UUID`, `job_roles: list[JobRoleRead]` (ordered by `lower(name)`, `id`) |
| `ViolationRead` | `rule_code`, `employee_id: UUID`, `shift_slot_ids: list[UUID]`, and `measured_hours: float`, `limit_hours: float` for R3 and R4 only |

Lists are `{"items": [...]}`, not paged (bounded by team size, platform 6.1). No DTO has an email, password hash or a field for another audience (platform 3.7, NFR-PRIV-05).

### 7.2 Routes

| ID | Method and path | Roles | Success | Errors in check order |
| --- | --- | --- | --- | --- |
| R1 | `GET /scheduling-policy` | SM, HR | `200 PolicyRead` | `403` Employee |
| R2 | `PUT /scheduling-policy` | HR | `200 PolicyRead` | `403` Employee and SM; `409` lock wait timed out (L13); `422` any invalid or missing value, with `fields` |
| R3 | `GET /job-roles` | SM, HR | `200 {items: JobRoleRead[]}` | `403` Employee |
| R4 | `POST /job-roles` | HR | `201 JobRoleRead` | `403` Employee and SM; `409` name exists (any case); `422` name missing, blank, over 80 characters, or an unknown field |
| R5 | `PATCH /job-roles/{job_role_id}` | HR | `200 JobRoleRead` | `403`; `404` unknown id; `409` name exists; `422` name invalid |
| R6 | `POST /job-roles/{job_role_id}/deactivate` | HR | `200 JobRoleRead` | `403`; `404`; `409` a future Shift Slot requires it, or lock wait timed out (L14); `422` if a body field is sent |
| R7 | `POST /job-roles/{job_role_id}/reactivate` | HR | `200 JobRoleRead` | `403`; `404`; `422` if a body field is sent |
| R8 | `GET /employees` | SM, HR | `200 {items: EmployeeRead[]}` | `403` Employee |
| R9 | `GET /users/{user_id}/qualifications` | E (own), SM, HR | `200 QualificationsRead` | `404` unknown user; `403` Employee asks for another user (visibility); `422` target is not an Employee |
| R10 | `POST /users/{user_id}/qualifications` | HR | `201 QualificationsRead` | `403`; `404` user or `job_role_id` unknown; `409` Job Role inactive, already held, or lock timeout (L15); `422` body invalid or target not an Employee |
| R11 | `DELETE /users/{user_id}/qualifications/{job_role_id}` | HR | `204` | `403`; `404` user, role or Qualification unknown; `409` future assignment requires the role, or lock timeout; `422` target not an Employee |

For R10 the `job_role_id` is read with `Deferred.peek` at stage 3 (platform 3.1 notes); a missing or malformed value is left to stage 6. A rule on these routes never returns `RULE_VIOLATION`. Messages are English, fixed text, with no names or emails. The `409` of R6 states the number of future Shift Slots, for example "Job Role is required by 3 future Shift Slots."

### 7.3 Violation format (REQ-RULE-06)

`ViolationRead` is built from `Violation` by an explicit mapper. Hours are `float(Decimal)` rounded to 2 decimals. A `model_serializer` omits `measured_hours` and `limit_hours` when `rule_code` is `R1_ROLE_MATCH` or `R2_NO_OVERLAP`, as `structure.md` and REQ-RULE-06.3 require. This is the one DTO that leaves out a field instead of sending `null` (platform 6.1 v1.2 lists this exception). The same DTO is used inside `violations` of `RULE_VIOLATION` and `OVERRIDE_MISMATCH` bodies (platform 3.6) and in the S10 response (platform 6.2), so API and MCP output are identical (REQ-RULE-05.8, 06.4).

## Error Handling

Only the error classes of platform 3.6 are used. Services raise them; handlers build the body.

| Situation | Class | Status | Requirement |
| --- | --- | --- | --- |
| Policy value missing, not a strict integer, or out of range | `ValidationFailedError` with `fields` | 422 | REQ-RULE-07.4, 07.5, 07.9 |
| Job Role name invalid; Qualification target not an Employee | `ValidationFailedError` | 422 | REQ-RULE-10.2, 12.5 |
| Unknown Job Role, user or Qualification | `NotFoundError` | 404 | REQ-RULE-10.6, 12.4 |
| Employee reads another user's Qualifications; Employee or SM edits | `ForbiddenError` (stage 4 or 2) | 403 | REQ-RULE-08, 10.3, 10.4, 10.11, 12.3, 12.11 |
| Duplicate name; guard hit; inactive role; already held; lock timeout | `ConflictError` | 409 | REQ-RULE-10.8, 11.2, 12.6, 12.7 |
| Audit insert or any write fails | transaction rolls back, `InternalError` | 500 | REQ-RULE-07.7 |
| Validation finds Violations | not an error of this spec; returned as data, callers raise `RuleViolationError` or `OverrideMismatchError` | 422, 409 | REQ-RULE-06.4 |

## Sequence Diagrams

### 8(a) Assignment validation called by weekly-schedule (S7, schedule `PUBLISHED`, no override)

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager
    participant API as api/weekly_schedules
    participant AS as assignment_service
    participant VS as validation_service
    participant RU as domain/rules
    participant DB as PostgreSQL
    SM->>API: PUT /weekly-schedules/{id}/shift-slots/{slot}/assignment {employee_id}
    API->>AS: assign(actor, ids, DeferredBody)
    AS->>DB: settle, then BEGIN; lock schedule SHARE, Employees FOR NO KEY UPDATE, slot NOWAIT (L05)
    AS->>VS: validate_assignment(session, slot_id, employee_id)
    VS->>DB: 1 policy, 2 slot, 3 assigned slots in window, 4 qualifications
    VS->>RU: evaluate_scope(spans, qualifications, policy, tz, {slot_id})
    RU-->>VS: sorted Violations (all rules, no early stop)
    VS-->>AS: tuple[Violation, ...]
    alt Violations and no override
        AS-->>API: RuleViolationError (stage 7)
        API-->>SM: 422 RULE_VIOLATION with violations, ROLLBACK
    else no Violation
        AS->>DB: UPDATE shift_slots.assigned_employee_id, COMMIT
        API-->>SM: 200 assignment result
    end
```

### 8(b) Scheduling Policy update with audit entry (R2)

```mermaid
sequenceDiagram
    autonumber
    participant HR as HR Admin
    participant RT as ShiftFlowRoute
    participant PS as policy_service
    participant AW as AuditWriter
    participant DB as PostgreSQL
    HR->>RT: PUT /scheduling-policy {three integers}
    RT->>RT: stage 1 session, stage 2 CSRF and role HR_ADMIN
    RT->>PS: update(actor, DeferredBody)
    PS->>PS: parse PolicyUpdate (stage 6): strict ints, ranges, all required
    PS->>DB: BEGIN; SELECT scheduling_policy FOR UPDATE (L13)
    PS->>DB: UPDATE three columns, updated_at, updated_by
    PS->>AW: record(SCHEDULING_POLICY_UPDATED, details old and new)
    AW->>DB: INSERT audit_log_entries
    alt audit insert or update fails
        DB-->>PS: error
        PS-->>HR: ROLLBACK, 500 INTERNAL_ERROR, policy unchanged
    else
        PS->>DB: COMMIT
        PS-->>HR: 200 PolicyRead
    end
```

### 8(c) Job Role deactivation rejected by the guard (R6)

```mermaid
sequenceDiagram
    autonumber
    participant HR as HR Admin
    participant JS as job_role_service
    participant DB as PostgreSQL
    HR->>JS: POST /job-roles/{id}/deactivate
    JS->>DB: stage 3: SELECT job role (404 if missing)
    JS->>DB: BEGIN; SELECT job_roles FOR NO KEY UPDATE (L14)
    Note over JS,DB: A concurrent slot creation holds FOR SHARE on this row and finishes first, or waits here
    JS->>DB: count shift_slots WHERE required_job_role_id = id AND start_time > now
    DB-->>JS: 3
    JS-->>HR: ConflictError, ROLLBACK, 409 CONFLICT, is_active stays true
```

## Screens

Screens follow platform design 8 (`Field`, `ErrorSummary`, `apiRequest` with CSRF header, native `<dialog>`, English, left to right). Role-specific controls render only for HR Admin, which mirrors the matrix in `security-policies.md`; the backend decides access (REQ-RULE-08, 10.3, 10.4, 12.3). Accessibility: NFR-ACC-01 to 03.

### 9.1 SCR-26 `/staff/policy` (R1, R2; REQ-RULE-07 to 09)

| Item | Design |
| --- | --- |
| Fields (HR Admin) | Three `Field` number inputs with visible labels: "Minimum rest hours (0 to 24)", "Weekly hour cap (1 to 80)", "Lock offset hours (0 to 168)". `inputMode="numeric"`, `step=1`, `min`, `max` as a convenience only. |
| Actions | "Save policy" submits all three values together (REQ-RULE-07.8). The button is disabled while the request is pending (platform risk R-01). |
| Shift Manager | Read-only: the three values and "Last updated" (business time zone) in a `<dl>`, no form and no disabled inputs (REQ-RULE-08.3). |
| Notice (both roles) | "Changes apply to validations made after saving. Existing schedules are not changed." (REQ-RULE-09). |
| Errors | `422` with `fields`: message under each field with `aria-describedby`, first invalid field focused, `ErrorSummary` with `role="alert"`. `409` (lock timeout): server message with a retry button. `401` goes to login (platform 8.4). The form keeps the typed values after an error. |
| Success | `role="status"` message "Policy saved." and invalidation of key `['scheduling-policy']`. |
| Code | `pages/policy/PolicyPage.tsx`, `api/policy.ts`, hooks `useSchedulingPolicy()` and `useUpdateSchedulingPolicy()`, type `SchedulingPolicy` in `types/`. |

### 9.2 SCR-28 `/staff/employees` (R8 to R11, R3; REQ-RULE-12)

| Item | Design |
| --- | --- |
| Table | Caption "Employees and Job Roles". Columns: Name, Status (Active or Deactivated), Job Roles (inactive roles marked "(inactive)"), Actions. Data from R8. |
| Shift Manager | Table only, no Actions column (read-only, REQ-RULE-12.10). |
| HR Admin actions | "Edit Job Roles" per row opens a `<dialog>` for that Employee. It lists current Job Roles, each with a "Remove" button whose `aria-label` names role and Employee. A `Field` select "Job Role to add" lists active roles from R3, with an "Add" button. |
| Errors | In the dialog `ErrorSummary` shows the server message: `409` for a deactivated role, an already held role, or a future shift still needing the role (REQ-RULE-12.6, 12.7); `404` for a stale list (the list is refetched); `422` with `fields`. Errors never show an email. |
| Success | Mutations invalidate `['employees']`; the dialog stays open and shows the new list in a `role="status"` region. Escape closes it and returns focus to the opener. |
| Code | `pages/employees/EmployeesPage.tsx`, `components/QualificationDialog.tsx`, `api/employees.ts`, hooks `useEmployees()`, `useJobRoles()`, `useAddQualification()`, `useRemoveQualification()`. |

### 9.3 SCR-27 `/staff/job-roles` (R3 to R7; REQ-RULE-10, 11)

| Item | Design |
| --- | --- |
| Table | Caption "Job Roles". Columns: Name, Status (Active or Inactive), Actions (HR Admin only). Data from R3, ordered by name. |
| Shift Manager | Table only, no Actions column and no create form (read-only, REQ-RULE-10.5). |
| HR Admin actions | A create form with `Field` "Job Role name" (1 to 80 characters) and "Create Job Role" (R4, REQ-RULE-10.1). Per row: "Rename" (inline `Field` with Save and Cancel, R5, REQ-RULE-10.9), "Deactivate" (R6) on active rows, "Reactivate" (R7) on inactive rows (REQ-RULE-10.10). Buttons are disabled while their request is pending. |
| Guard message | `409` of R6 is shown in `ErrorSummary` next to the row as sent by the server: "Job Role is required by N future Shift Slots." The role stays active in the table (REQ-RULE-11.2). |
| Errors | `409` duplicate name (any letter case): "A Job Role with this name already exists." under the name field (REQ-RULE-10.8). `422` with `fields`: message under the field with `aria-describedby`, first invalid field focused. `404` (role removed meanwhile): message and refetch. |
| Success | `role="status"` messages: "Job Role created.", "Job Role renamed.", "Job Role deactivated.", "Job Role reactivated." Mutations invalidate `['job-roles']` and `['employees']` (R8 lists Job Roles per Employee). |
| Code | `pages/job-roles/JobRolesPage.tsx`, `api/jobRoles.ts`, hooks `useJobRoles()`, `useCreateJobRole()`, `useRenameJobRole()`, `useDeactivateJobRole()`, `useReactivateJobRole()`. |

### 9.4 "My Job Roles" panel on SCR-10 `/employee/schedule` (R9, A4; REQ-RULE-12.9, 12.11)

| Item | Design |
| --- | --- |
| Data | `GET /users/{id}/qualifications` (R9) with `id` taken from the current user of `GET /auth/me` (A4), through the query `['auth', 'me']`. The id is never typed or chosen by the user (platform 3.1 stage 4 would answer `403` for any other id, REQ-RULE-12.11). |
| Display | Section "My Job Roles" with a list of role names. An inactive role is shown as "Name (inactive)" (REQ-RULE-12.8). Read-only: no buttons, no inputs (REQ-RULE-12.9). |
| States | Loading: "Loading your Job Roles." (`role="status"`). Empty: "You hold no Job Roles yet. Ask your HR Admin." Error: `ErrorSummary` for this panel only, with a "Try again" button; the rest of SCR-10 keeps working. |
| Query key | `['qualifications', userId]`. |
| Code | `components/MyJobRolesPanel.tsx`, `api/employees.ts` (`getQualifications(userId)`), hook `useMyQualifications()`. |

## Correctness Properties

No property-based testing library is added (`tech.md` change control). Each property is a universal statement, verified by parametrized `pytest` tests with exhaustive small cases (all permutations of fixtures up to 5 spans through `itertools`, boundary tables, one second before, at and after each limit).

### Property 1: Order independence and determinism

For any set of spans, `evaluate_scope` returns the same tuple for every ordering of the input and for repeated calls, sorted by rule code (R1 to R4), Employee id, slot ids.

**Validates: Requirements REQ-RULE-05.7, 05.8, 06.1, 06.2**

### Property 2: No shifts, no violations

An Employee with no spans gives `()`; a scope slot with no conflicts and a held role gives `()`.

**Validates: Requirements REQ-RULE-05.5, 03.6**

### Property 3: Completeness

The result equals the union of R1, R2, R3 and R4 results computed separately; no rule hides another.

**Validates: Requirements REQ-RULE-05.4, 05.6, NFR-PERF-01.3**

### Property 4: R2 and R3 are disjoint

No pair of slots appears in both an R2 and an R3 Violation.

**Validates: Requirements REQ-RULE-03.7, 02.1**

### Property 5: Exact limits

R2 holds iff `A.start < B.end and B.start < A.end`; R3 iff `gap < limit`; R4 iff `total > cap`, evaluated in exact time for gaps and totals one second below, at and above the limit.

**Validates: Requirements REQ-RULE-02.1, 02.2, 03.2, 03.3, 04.3, 04.4**

### Property 6: Week attribution

Each span is counted in exactly one week, the week of the local date of its start; the sum of weekly totals equals the sum of durations, also across DST dates.

**Validates: Requirements REQ-RULE-04.1, 04.2, 05.11**

### Property 7: Employee isolation

Adding spans of another Employee never changes the Violations of an Employee.

**Validates: Requirements REQ-RULE-02.5**

### Property 8: Scope restriction

Assignment scope equals the whole-Employee result filtered to Violations that contain the candidate slot id; Claimant scope equals Assignment scope for the same slot and Employee.

**Validates: Requirements REQ-RULE-05.1, 05.3**

### Property 9: Policy monotonicity

Raising `min_rest_hours` never removes an R3 Violation; raising `weekly_hour_cap` never adds an R4 Violation; R1 and R2 do not depend on the policy.

**Validates: Requirements REQ-RULE-05.9, 09.4**

### Property 10: Format

R1 and R2 Violations have no hours; R3 and R4 Violations have both, with at most 2 decimals, and `limit_hours` equals the policy value used.

**Validates: Requirements REQ-RULE-06.3, 06.5, 03.4, 04.5**

### Property 11: Qualification pass-through

A role held by the Employee never gives R1, whether or not the Job Role is active.

**Validates: Requirements REQ-RULE-01.2, 12.8**


## Testing Strategy

Names follow platform 13.5: `test_req_rule_03_2_gap_7h59_is_violation`, docstring first line lists the IDs. Data comes from factories and `backend/seeds/` (platform 13.2). Use the approved requirements tables as the baseline for any cases proposed by the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md).

**Unit (`backend/tests/unit/`)**

| Area | Cases |
| --- | --- |
| R1 | Holds role; lacks role; holds only another role; empty qualification set; role of a deactivated Job Role still held (REQ-RULE-01.1 to 01.3, 12.8). |
| R2 | The five rows of REQ-RULE-02; equal start and end; long shift overlapping a non-adjacent shift; different Employees (REQ-RULE-02.1 to 02.5). |
| R3 | The seven rows of REQ-RULE-03 with exact values 7.98 and 8; limit 0 and 24; overlapping pair skipped; the `A 00-20, B 02-04, C 22-` case; missing side (REQ-RULE-03.1 to 03.7). |
| R4 | The five rows of REQ-RULE-04; 41:59, 42:00, 42:01; start Saturday 23:59:30 and Sunday 00:00:00; the two DST examples of 3.5; one Violation per Employee and week (REQ-RULE-04.1 to 04.7). |
| Scopes and format | Assignment, schedule and Claimant over the same fixtures; replaced candidate slot; soft-deactivated Employee data; rounding (7:59:59 shown as 8.0); Properties 1 to 11 (REQ-RULE-05, 06). |
| Policy | 13 rows of the REQ-RULE-07 table, plus `8.0` (rejected, REQ-RULE-07.5 v1.2), `true`, null, missing field, two invalid fields together (REQ-RULE-07.3 to 07.9). |
| Static | `domain/rules.py`, `violations.py` and `policy.py` import only standard library and `domain/` (platform 2.2). |

**Integration (`backend/tests/integration/`, real PostgreSQL)**

- **RBAC matrix.** Every route R1 to R11 as each role and unauthenticated: `401`, `403 CSRF_FAILED`, `403 FORBIDDEN`, Employee own-only for R9 (REQ-RULE-08, 10.3, 10.4, 10.11, 12.3, 12.11), against the platform route table (platform 3.2).
- **Routes.** Success and every error of 7.2, including `404` before `422`, case-insensitive duplicate names, idempotent deactivate and reactivate, no audit row for R4 to R11 (platform 6.5).
- **Policy.** One audit row with old and new values (REQ-RULE-07.7, 07.10); fault injection on the audit insert and on the update leaves policy and audit unchanged (NFR-AUD-02); two concurrent updates through the `after_lock` probe both succeed and the later one wins with consistent old values (L13); a validation that has read the policy finishes with the old values while an update commits (REQ-RULE-09.3); the next validation uses the new values and existing schedules are unchanged (REQ-RULE-09.1, 09.2, 09.4).
- **Guards with `FakeClock`.** Deactivation with a slot starting 1 second after, exactly at, and 1 second before `now` (REQ-RULE-11.1 to 11.4); Qualification removal with the same three cases (REQ-RULE-12.6).
- **Locks (platform 13.4).** L14 against a concurrent slot add through the probe: one wins, the other gets `409`, no deactivated role is required by a future slot (REQ-RULE-11.5); L15 against an assignment change to the same Employee.
- **Parity.** The same database state through S10 and through the MCP `check_rule_violations` ASGI app gives equal Violations (REQ-RULE-05.8).
- **Privacy.** DTO responses of R8 to R11 contain no email or password hash (NFR-PRIV-05).
- **Playwright (Chromium).** `REQ-RULE-12.9, 12.11 an Employee sees own Job Roles on SCR-10 and no other Employee's` (two Employees with different roles, panel text compared; keyboard reachable). `REQ-RULE-10.5, 10.1 HR Admin creates a Job Role on SCR-27 and a Shift Manager sees the table without actions`.

**Performance (`backend/tests/perf/`, marker `perf`).** NFR-PERF-01 on the Compose stack with the Reference Dataset (30 Employees, 200 Shift Slots), both variants (no Violation, Violations of all four codes): 30 requests to S10 per variant, the first 5 discarded, each of the 25 measured at 2.0 seconds or less. A query counter asserts exactly four read statements for `validate_schedule` (no per-row queries). The machine is recorded in the Verification Record (NFR-PERF-01.1, 01.3).

## Open Questions

| ID | Question | Status |
| --- | --- | --- |
| 3 | The `details` of `SCHEDULING_POLICY_UPDATED` is `{"old": {...}, "new": {...}}` with the three values each (REQ-RULE-07.10). `audit-log` owns the Pydantic model in `schemas/audit_details.py` and must use this shape. | Passed to audit-log design (design-prompts.md, prompt 7) |
| 4 | Compare proposed cases with the original requirements tables (requirements question 1). | The [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md) documents R2 and R3. Review remaining cases before acceptance. |
