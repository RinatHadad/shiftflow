Version: 1.9

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-15 | 13.2: SCR-21 gets a second view, "Week calendar", next to the table view. Same S3 data, same controls, no new route, query key or permission. | Team decision in the mockup review: Shift Managers and the HR Admin plan a week more easily on a calendar. |
| 2026-12-14 | 2.5a: `lock_slot_for_handoff` is also called by shift-handoffs H1 (L07). | shift-handoffs design v1.6. |
| 2026-12-14 | 2.5: `handoff_service.settle_offers` is called only in step 1 of S7 (by `assignment_service`), as 5.2 and 6.1 already say. | weekly-schedule tasks review: a schedule in `OPEN_FOR_AVAILABILITY` has no offers, so S9 never calls it. |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; Open Question 1 closed, because shift-handoffs, emergency-override and public-holidays designs adopted the hooks of 2.5. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | 2.5: the `years` of the three `holiday_service` hooks come from `domain.holiday.covered_years`. | public-holidays design review (its open question 1). |
| 2026-12-13 | 2.5: `OverrideOutcome` is a dataclass and `OverrideTarget` carries `slot_starts` for S9. 5.1: `assigned_via_override` is `false` on an unassignment. 6.1 step 5: the caller fills `slot_starts`. 10 and 11.1: `overridden_rule_codes`. | emergency-override design review (its open questions 1 to 4); platform design v1.6. |
| 2026-12-13 | 2.3 and new 2.5a: `assignment_service.lock_slot_for_handoff` and `transfer_by_handoff`, provided to shift-handoffs (H8). | shift-handoffs design review: H8 must change the assignment through this spec's service, not its repository (platform 2.2). |
| 2026-12-13 | Baselines are now platform design v1.4 and rule-engine design v1.2. 6.1, 6.2 and 6.3: L06 also takes the `scheduling_policy` row `GUARD_SHARE` (last), so validation and the cap snapshot read the same cap; the sentence about a change between the two reads is replaced; a concurrency test is added in the Testing Strategy. 2.5 and 7.3: the `qualification_repository` hook is replaced by `qualification_service.employees_holding` (platform 2.2). Open Question 1: the rule-engine part is closed; the rest is passed to the shift-handoffs, emergency-override and public-holidays designs. | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of Weekly Schedules, Shift Slots, lifecycle, assignments, availability and visibility (requirements v1.2, platform design v1.3 and rule-engine design v1.1 as baseline). Closes platform Q-04 and requirements open questions 14 and 15. | Design milestone for the `weekly-schedule` specification. |

# Design Document: Weekly Schedule, Shift Slots and Availability

## Overview

### 1.1 What this spec owns and what it delegates

This design implements `.kiro/specs/weekly-schedule/requirements.md` v1.2 (`REQ-SCHED-01` to `REQ-SCHED-17`). Architecture, check stages, locks, tables, routes and error classes come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 4.2", not repeated. This design adds no table, column, route, role, environment variable, dependency or error code.

| Topic | Owner | What `weekly-schedule` does |
| --- | --- | --- |
| Schedule creation, Shift Slots, lifecycle (manual and SYSTEM), assignments, availability, Staffing Gaps, visibility, cap snapshot | `weekly-schedule` | Designed here. |
| Evaluation of R1 to R4, scopes, `Violation` | `rule-engine` | Calls `validation_service` (rule-engine 2.4) and maps the result. No rule logic here. |
| Override rules (confirmation, justification, rule-code comparison, past-shift check, `EMERGENCY_OVERRIDE` entry, `publication_override_employees`) | `emergency-override` | Only the hook in 2.5: what goes in, what comes back. |
| Cancellation of an active Handoff Offer after a manager's assignment change; offer expiry | `shift-handoffs` | Only the hook in 2.5. |
| Audit entries `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED` | `weekly-schedule` writes, `audit-log` stores | Calls `AuditWriter.record` in the same transaction (platform 4.1); `details` fixed in 3.4 and 6.2. |
| Holiday retrieval, flags and `holiday_status` | `public-holidays` | Calls it after the S2 commit and for reads (2.5). |
| Cap snapshot use in summaries | `hours-summary` | Stores `weekly_hour_cap_at_publish` only. |

### 1.2 Requirement coverage

Section numbers: the headings Overview, Architecture, Components and Interfaces and Data Models are sections 1 and 2 (subsections 1.x and 2.x); sections 3 to 13 are numbered; Correctness Properties is 14, Testing Strategy 15 and Open Questions 16.

| Requirement | Designed in |
| --- | --- |
| REQ-SCHED-01 Creation | 11.2 (S2), 4.3 (L01), 2.5 |
| REQ-SCHED-02 Slots in DRAFT | 4.1, 4.3, 11.2 (S4 to S6) |
| REQ-SCHED-03 Invariants, week membership | 4.2, 3.3 |
| REQ-SCHED-04 Open window, publish | 3.1, 3.5, 6.1, 11.2 (S8, S9) |
| REQ-SCHED-05 Time-based transitions | 3.2 to 3.4, 12 (c) |
| REQ-SCHED-06 LOCKED and COMPLETED | 3.5, 5.1 |
| REQ-SCHED-07 Employee availability view | 7.1, 9 |
| REQ-SCHED-08 Availability submission | 7.2 |
| REQ-SCHED-09 Assignments | 5 |
| REQ-SCHED-10 Publication validation | 6 |
| REQ-SCHED-11 Cap snapshot | 6.2, 9 |
| REQ-SCHED-12 Availability Warning | 5.3, 10 |
| REQ-SCHED-13 Staffing Gaps | 8 |
| REQ-SCHED-14 Visibility | 9 |
| REQ-SCHED-15 Audit | 3.4, 6.2 |
| REQ-SCHED-16 Violation response | 10, 11.2 |
| REQ-SCHED-17 Submissions view | 7.3 |
| NFR-CONC-01, NFR-AUD-01, NFR-AUD-02, NFR-REL-03, NFR-PRIV-05, NFR-PERF-01, NFR-SEC-01, NFR-ACC | 4.3, 5.4, 6.3, 3.4, 9, 6.3, 11, 13 |

Closed here: platform Q-04 (3.3), requirements open question 14 (section 10) and 15 (section 11). Question 16 tracks the remaining boundary review.

## Architecture

### 2.1 Architecture

```mermaid
flowchart LR
    SPA[SPA SCR-10, 11, 20, 21, 22] --> API[api/weekly_schedules.py, shift_slots.py, availability.py]
    API --> SS[schedule_service]
    API --> SLS[shift_slot_service]
    API --> AS[assignment_service]
    API --> AV[availability_service]
    API --> LS[lifecycle_service]
    SS --> LS
    AS --> LS
    LS --> DOM[domain/lifecycle.py, shift_slot.py, time_rules.py]
    SLS --> DOM
    AS --> VS[rule-engine validation_service]
    LS --> VS
    AS --> HOOKS[override_service, handoff_service]
    LS --> HOOKS
    SS --> HOL[holiday_service]
    SS & SLS & AS & AV & LS --> REPO[schedule, shift_slot, availability repositories]
    LS --> AUD[AuditWriter]
    REPO --> DB[(weekly_schedules, shift_slots, availability_submissions)]
```

Layer rules are those of platform 2.2. Every service method reads `clock.now()` once at its start (platform 4.4) and passes `now`, the business time zone `tz: ZoneInfo` and the policy values to `domain/`.

## Components and Interfaces

### 2.2 Domain modules (pure, standard library only)

`domain/time_rules.py` (platform 2.3) is used for Work Week arithmetic. This design needs three functions from it; if the platform names differ, only the call sites change.

```python
def work_week_bounds(week_start: date, tz: ZoneInfo) -> tuple[datetime, datetime]   # [local Sunday 00:00, next Sunday 00:00) as UTC
def local_date_of(instant: datetime, tz: ZoneInfo) -> date
def is_sunday(day: date) -> bool
```

`domain/lifecycle.py` (REQ-SCHED-04, 05, 06):

```python
ALLOWED_TRANSITIONS: Final[frozenset[tuple[ScheduleStatus, ScheduleStatus]]]   # the 4 edges of business-rules.md
class ScheduleAction(StrEnum): EDIT_SLOTS; OPEN_WINDOW; PUBLISH; CHANGE_ASSIGNMENT; SUBMIT_AVAILABILITY
class AssignmentMode(StrEnum): FINDINGS; BLOCKING; OVERRIDE_ONLY; REFUSED   # DRAFT/OPEN, PUBLISHED, LOCKED, COMPLETED

def lock_deadline(week_start: date, lock_offset_hours: int, tz: ZoneInfo) -> datetime
def work_week_end(week_start: date, tz: ZoneInfo) -> datetime                 # exclusive end, see 3.3
def due_transitions(status: ScheduleStatus, *, week_start: date, lock_offset_hours: int,
                    last_slot_end: datetime | None, now: datetime, tz: ZoneInfo) -> tuple[ScheduleStatus, ...]
def is_allowed(action: ScheduleAction, status: ScheduleStatus) -> bool       # the table in 3.5
def manual_target(action: ScheduleAction) -> ScheduleStatus                   # OPEN_WINDOW -> OPEN_FOR_AVAILABILITY, PUBLISH -> PUBLISHED
def assignment_mode(status: ScheduleStatus) -> AssignmentMode
```

`due_transitions` returns the target states in order, for example `(LOCKED, COMPLETED)`; an empty tuple means nothing is due. It never reads a clock.

`domain/shift_slot.py` (REQ-SCHED-03):

```python
MAX_SLOT_DURATION: Final = timedelta(hours=24)
class SlotFault(StrEnum): NOT_AWARE; END_NOT_AFTER_START; TOO_LONG; START_OUTSIDE_WEEK
def check_slot_times(start: datetime, end: datetime, week_start: date, tz: ZoneInfo) -> tuple[SlotFault, ...]
def start_date(start: datetime, tz: ZoneInfo) -> date          # the day the slot belongs to and is shown on
```

### 2.3 Services (module map, platform 2.4)

All take `actor: Actor` (auth-and-roles 2.1) from the session. `DeferredBody[T]` is the raw body of platform 3.2. ID parameters from the path are `str` and parsed in the service (malformed means `404`).

| Service | Public functions | Implements |
| --- | --- | --- |
| `schedule_service` | `create(*, actor, body: DeferredBody[ScheduleCreate]) -> ScheduleStaffRead`; `list(*, actor, query: DeferredQuery[PageQuery]) -> Page[ScheduleSummaryStaffRead] \| Page[ScheduleSummaryEmployeeRead]`; `detail(*, actor, schedule_id: str) -> ScheduleStaffRead \| ScheduleEmployeeRead`; `staffing_gaps(*, actor, schedule_id: str) -> StaffingGapsRead`; `validation(*, actor, schedule_id: str) -> ValidationRead` | REQ-SCHED-01, 09.4, 09.17, 13, 14 |
| `shift_slot_service` | `add(*, actor, schedule_id: str, body: DeferredBody[SlotCreate]) -> ShiftSlotStaffRead`; `edit(*, actor, schedule_id: str, slot_id: str, body: DeferredBody[SlotUpdate]) -> ShiftSlotStaffRead`; `delete(*, actor, schedule_id: str, slot_id: str) -> None` | REQ-SCHED-02, 03 |
| `assignment_service` | `change(*, actor, schedule_id: str, slot_id: str, body: DeferredBody[AssignmentRequest]) -> AssignmentResult`; `lock_slot_for_handoff(session, slot_id: UUID) -> SlotRef`; `transfer_by_handoff(session, *, slot_id: UUID, claimant_id: UUID, via_override: bool) -> None` (both 2.5a) | REQ-SCHED-06, 09, 12, 16, 06.4 |
| `availability_service` | `employee_view(*, actor, schedule_id: str) -> AvailabilityViewRead`; `submit(*, actor, schedule_id: str, slot_id: str, body: DeferredBody[AvailabilityMarkRequest]) -> AvailabilityMarkRead`; `submissions(*, actor, schedule_id: str, slot_id: str) -> AvailabilitySubmissionsRead` | REQ-SCHED-07, 08, 17 |
| `lifecycle_service` | `settle_schedule(schedule_id: UUID) -> ScheduleStatus`; `settle_due_schedules() -> None`; `open_availability(*, actor, schedule_id: str, body: DeferredBody[EmptyBody]) -> ScheduleStaffRead`; `publish(*, actor, schedule_id: str, body: DeferredBody[PublishRequest]) -> PublishResult` | REQ-SCHED-04, 05, 10, 11, 15 |

### 2.4 Repositories, API modules and schemas

| Module | Content |
| --- | --- |
| `repositories/schedule_repository.py` | `get`, `exists_for_week`, `insert`, `list_page(exclude_draft)`, `list_settle_candidates` (one query: id, status, week start, `max(end_time)` of `PUBLISHED` and `LOCKED` schedules), `set_status`, `mark_published(session, id, now) -> int` (one `UPDATE` with `weekly_hour_cap_at_publish = (SELECT weekly_hour_cap FROM scheduling_policy)` and `RETURNING` the cap). Lock helpers come from `repositories/base.py`. |
| `repositories/shift_slot_repository.py` | `get`, `list_for_schedule` (joined with the Job Role), `count_for_schedule`, `max_end_time`, `insert`, `update`, `delete`, `set_assignment(session, slot_id, employee_id \| None, via_override)`, `list_unassigned`, `list_assigned_to`. Also the read methods that `validation_service` and the MCP tools use (rule-engine 2.4). |
| `repositories/availability_repository.py` | `upsert` (`INSERT ... ON CONFLICT (employee_id, shift_slot_id) DO UPDATE`), `mark_for`, `marks_of_employee(schedule_id, employee_id)`, `marks_for_slot`. |
| `api/weekly_schedules.py`, `shift_slots.py`, `availability.py` | Routes S1 to S14 with the `roles` of platform 6.5; one service call per route (platform 3.2). S1 and S3 serve three audiences: they declare no `response_model`, return the audience DTO as `JSONResponse` and list both schemas in `responses=`, so no DTO is a union (platform 3.7). |
| `schemas/schedule.py`, `shift_slot.py`, `availability.py` | The DTOs of 11.1. `extra="forbid"`, strict (platform 6.1). |

### 2.5 Hooks to other specs (caller side)

The callee designs (`emergency-override`, `shift-handoffs`, `public-holidays`) adopt or amend these signatures (Open Question 1); rule-engine design v1.2 has adopted its row, emergency-override design v1.1 its two rows. All run in the caller's main transaction unless noted. `OverrideOutcome` is a frozen dataclass with `kind` (`NOT_REQUESTED`, `NORMAL_ACTION`, `ACCEPTED`), the trimmed `justification` and the named `rule_codes` (emergency-override design 2.1, team decision on its open question 1); in this document "outcome is `ACCEPTED`" means `outcome.kind is ACCEPTED`, and `apply` takes the Justification from the outcome. For S9, `OverrideTarget` also carries `slot_starts` (the start time of every slot named in a Violation), filled by `lifecycle_service.publish` from the slots it has loaded.

| Callee | Function | Called by | When | Gets back |
| --- | --- | --- | --- | --- |
| `override_service` | `decide(*, actor, action: CoveredAction, schedule_status, body: DeferredBody, violations: tuple[Violation, ...], target: OverrideTarget, now) -> OverrideOutcome` | `assignment_service`, `lifecycle_service.publish` | After the engine call, before any write | `NOT_REQUESTED` (no `override` in body), `NORMAL_ACTION` (override sent, no Violation, empty rule codes: REQ-OVER-06.12), `ACCEPTED`; or raises `ForbiddenError`, `ConflictError`, `OverrideMismatchError`, `ValidationFailedError` |
| `override_service` | `apply(session, *, actor, outcome, action, target, violations, now) -> None` | same | After the change is written; does nothing unless `ACCEPTED` | Writes the `EMERGENCY_OVERRIDE` entry and, for publication, `publication_override_employees` |
| `handoff_service` | `lock_active_offer_for_slot(session, slot_id) -> UUID \| None` | `assignment_service` | In the L05 lock sequence, after the slot lock | Id of the `OPEN` or `CLAIMED` offer, locked `CONTESTED` |
| `handoff_service` | `cancel_for_assignment_change(session, *, offer_id, now) -> None` | `assignment_service` | When the Employee changes in `PUBLISHED` or `LOCKED` (REQ-SCHED-09.16) | Offer `CANCELLED`, `cancellation_source` `SYSTEM`, `HANDOFF_CANCELLED` entry |
| `handoff_service` | `settle_offers(*, slot_id: UUID) -> None` | `assignment_service` | Step 1 of S7 (platform 4.5); not called in S9, because a schedule in `OPEN_FOR_AVAILABILITY` has no offers | Due offer set to `EXPIRED` |
| `holiday_service` | `ensure_years(years: set[int]) -> list[HolidayStatusRead]`; `years = domain.holiday.covered_years(week_start_date)` (public-holidays design 2.2; the same set is passed to `holiday_dates` and `status_for_years` on reads) | `schedule_service.create` | After the S2 commit, outside any transaction (platform 4.1 rule 5, 7.4) | Status per year; never raises (REQ-SCHED-01.9) |
| `holiday_service` | `holiday_dates(session, years: set[int]) -> frozenset[date]`; `status_for_years(session, years: set[int], now) -> list[HolidayStatusRead]` | all reads that build slot DTOs | Read-only | Flag `is_holiday_shift = start_date(slot) in dates` (REQ-HOL-04.1, 04.8) |
| `qualification_service` | `employees_holding(session, job_role_id: UUID) -> list[EmployeeBrief]` (`id`, `full_name`, `is_active`; rule-engine design v1.2, 2.4) | `availability_service.submissions` | Read-only, in the caller's transaction (platform 2.2: another feature only through its services) | Employees for S14 |
| `AuditWriter` | `record(session, *, actor, action, entity_type, entity_id, details, timestamp)` | `lifecycle_service` | Same transaction as the state change | One entry |

### 2.5a Functions provided to other specs (callee side)

`shift_slots` belongs to this spec, so other specs change an assignment only through these functions (platform 2.2). Both run in the caller's main transaction and take no other lock.

| Function | Caller | Behavior | Implements |
| --- | --- | --- | --- |
| `assignment_service.lock_slot_for_handoff(session, slot_id) -> SlotRef` | shift-handoffs H1 (slot step of L07) and H8 (slot step of L09) (platform 4.2) | Locks the slot `CONTESTED` (`NOWAIT`, `409` when taken) and returns `SlotRef` (`id`, `weekly_schedule_id`, `start_time`, `end_time`, `required_job_role_id`, `assigned_employee_id`) read after the lock | REQ-HANDOFF-08, 22 |
| `assignment_service.transfer_by_handoff(session, *, slot_id, claimant_id, via_override) -> None` | shift-handoffs H8, after validation and the override decision | Sets `assigned_employee_id = claimant_id` and `assigned_via_override = via_override` on the locked slot. It does not call `cancel_for_assignment_change` (the offer being approved is resolved by the caller), and it is allowed in `PUBLISHED` and `LOCKED` (REQ-SCHED-06.4); the caller has already checked the state, the start time and the rules | REQ-SCHED-06.4, REQ-HANDOFF-08.1 |

## Data Models

### 2.6 Tables used

`weekly_schedules`, `shift_slots`, `availability_submissions` (written, platform 5.3); `scheduling_policy`, `job_roles`, `user_job_roles`, `users`, `public_holidays` (read). Constraints relied on: `uq_weekly_schedules_week_start_date`, the status and snapshot `CHECK` of `weekly_schedules`, the `CHECK` of `shift_slots` (`end_time > start_time`, 24 hours), `uq_availability_submissions_employee_slot`, `ON DELETE CASCADE` of availability rows, `ix_shift_slots_weekly_schedule_id_start_time`. Implements REQ-SCHED-02.9, 03.1 to 03.4, 03.7, 11.3.

## 3. Lifecycle

### 3.1 State diagram

```mermaid
stateDiagram-v2
    [*] --> DRAFT : Shift Manager creates (S2), week not started
    DRAFT --> OPEN_FOR_AVAILABILITY : Shift Manager S8, at least 1 slot
    OPEN_FOR_AVAILABILITY --> PUBLISHED : Shift Manager S9, at least 1 slot, no blocking Violation or accepted override
    PUBLISHED --> LOCKED : SYSTEM on read or mutation, now >= lock deadline
    LOCKED --> COMPLETED : SYSTEM on read or mutation, now > week end and now > end of every slot
    COMPLETED --> [*]
```

There is no other edge. `ALLOWED_TRANSITIONS` holds exactly these four and every state change goes through `lifecycle_service`, which asserts membership before writing (REQ-SCHED-04.8, Property 1).

### 3.2 Transitions

| Transition | Actor | Guard (equality case) | Audit entry | Implements |
| --- | --- | --- | --- | --- |
| `DRAFT` to `OPEN_FOR_AVAILABILITY` | Shift Manager (S8) | State is `DRAFT` (else `409`); slot count `>= 1` (else `422`) | none (platform 6.5) | REQ-SCHED-04.1, 04.3, 04.5 |
| `OPEN_FOR_AVAILABILITY` to `PUBLISHED` | Shift Manager (S9) | State is `OPEN` (else `409`); slot count `>= 1` (else `422`); validation result per section 6. No check against the lock deadline (REQ-SCHED-05.2) | `SCHEDULE_PUBLISHED` | REQ-SCHED-04.2, 04.4, 04.6, 05.2, 15.1 |
| `PUBLISHED` to `LOCKED` | SYSTEM | `now >= lock_deadline` (reached counts) | `SCHEDULE_LOCKED` | REQ-SCHED-05.1, 15.2, 15.7 |
| `LOCKED` to `COMPLETED` | SYSTEM | `now > work_week_end` and `now > max(end_time)` (later than, has passed) | `SCHEDULE_COMPLETED` | REQ-SCHED-05.3, 05.5, 15.2, 15.7 |

When a `PUBLISHED` schedule satisfies both SYSTEM guards, `due_transitions` returns `(LOCKED, COMPLETED)`. They are two updates and two entries with the same `timestamp_utc`; `seq` keeps `LOCKED` first (REQ-SCHED-05.4).

### 3.3 Time arithmetic (closes platform Q-04)

- **Week bounds.** `work_week_bounds(week_start, tz)` returns local Sunday `00:00` of `week_start` and local Sunday `00:00` of the next week, both converted to UTC. The bounds are half-open: `[start, end)`. A week is not always 168 hours: with `Asia/Jerusalem` the week of Sunday 2026-03-22 has 167 hours (spring change Friday 2026-03-27 `02:00`) and the week of Sunday 2026-10-25 has 169 hours (autumn change that Sunday `02:00`). No code uses `7 * 24 hours`.
- **End of a Work Week.** `work_week_end` is the start of the next Work Week (next Sunday `00:00` local). This reads "through Saturday 23:59" of `business-rules.md` as the whole minute `23:59`, so Saturday `23:59:59` is still inside the week and no instant is left over. `COMPLETED` needs `now > work_week_end` (REQ-SCHED-05.3, "later than"): at exactly Sunday `00:00:00` the schedule is not completed, one second later it can be. This is the decision for platform Q-04, including the "exactly at" case.
- **Lock deadline.** `week_start_utc - timedelta(hours=lock_offset_hours)`, elapsed hours (platform 4.4). The offset is read from `scheduling_policy` inside the settle transaction (REQ-SCHED-05.9); nothing is stored at publication. For offset 24 and the week of Sunday 2026-12-20 the deadline is Saturday 2026-12-19 `00:00` local.
- **Last slot.** `last_slot_end = max(end_time)` over all slots of the schedule, including slots that end in the next week (REQ-SCHED-05.5). Equality: a slot that ends exactly at `now` has not "passed".

| Case (offset 24, week of Sunday 2026-12-20) | `now` (local) | Result |
| --- | --- | --- |
| Before deadline | Friday 2026-12-18 `23:59:59` | `PUBLISHED` stays |
| At deadline | Saturday 2026-12-19 `00:00:00` | `LOCKED` |
| Last slot ends Sunday 2026-12-27 `06:00` | Sunday `06:00:00` | `LOCKED` stays |
| Same | Sunday `06:00:01` | `COMPLETED` |
| Last slot ends Saturday 2026-12-26 `22:00` | Sunday 2026-12-27 `00:00:00` | `LOCKED` stays |
| Same | Sunday 2026-12-27 `00:00:01` | `COMPLETED` |

### 3.4 The settle step

Implements platform 4.5 for schedules (L11). `settle_schedule(schedule_id)` runs before stage 3 completes (platform 3.1), in its own transactions, and returns the status after settling:

1. `now = clock.now()`. Read the schedule, `max(end_time)` and the policy without a lock. `due_transitions(...)` empty: return the status. (No transaction was opened.)
2. Open a transaction, lock the schedule row `SETTLE` (`FOR UPDATE`, blocking), re-read, take a new `now`, evaluate again.
3. For each due target state, in order: `set_status`, then `AuditWriter.record(actor=SYSTEM, action=SCHEDULE_LOCKED | SCHEDULE_COMPLETED, entity=WEEKLY_SCHEDULE, details={"previous_state": ..., "new_state": ...})`. Commit. If the entry cannot be written, the whole transaction rolls back and the request ends with `500` (REQ-SCHED-15.5, platform 4.1).
4. A violation of `uq_audit_once_per_entity` is caught and treated as "already settled" (REQ-SCHED-05.8).

The request then loads the schedule again in its main transaction and judges the mutation against the new state (REQ-SCHED-05.7). The settle commits before the main transaction, so a request that is rejected afterwards keeps the transition (platform 4.1 rule 3). S1 calls `settle_due_schedules()`: it reads `list_settle_candidates` once and calls `settle_schedule` for every due row. S9 does not settle after its own commit, so a schedule published after its deadline answers `PUBLISHED` and becomes `LOCKED` at the next request (REQ-SCHED-05.2).

### 3.5 What is allowed in each state

`is_allowed` and the services implement this table; every refusal is `409 CONFLICT` unless another code is shown. Requests are judged at their own `now`.

| Action | `DRAFT` | `OPEN_FOR_AVAILABILITY` | `PUBLISHED` | `LOCKED` | `COMPLETED` |
| --- | --- | --- | --- | --- | --- |
| Add, edit, delete Shift Slot (S4 to S6) | allowed | `409` | `409` | `409` (REQ-SCHED-06.3) | `409` |
| Open Window Action (S8) | allowed | `409` | `409` | `409` | `409` |
| Publish Action (S9) | `409` | allowed | `409` | `409` | `409` |
| Assignment change (S7), no override | allowed, findings | allowed, findings | allowed, blocked by Violations (`422`) | `409` | `409` |
| Assignment change with override | `409` (hook) | `409` (hook) | hook decides | hook decides, future slot only | `409` |
| Submit availability (S13) | `403` | allowed | `409` | `409` | `409` |
| Read detail (S3) | SM, HR only (Employee `403`) | all roles | all roles | all roles | all roles, `is_read_only` |

## 4. Shift Slots

### 4.1 Operations

Implements REQ-SCHED-02. All three require state `DRAFT` (3.5) and the Shift Manager role.

| Operation | Behavior |
| --- | --- |
| Add (S4) | Parse `SlotCreate`; `check_slot_times`; `JobRoleService.lock_active_for_slot` (`404` unknown, `409` deactivated, REQ-SCHED-02.6); insert unassigned (`assigned_via_override = false`). |
| Edit (S5) | `SlotUpdate` has the three fields optional, at least one present. The service merges them with the stored values and checks the merged slot. A changed time or Job Role never changes the assignment; a new rule problem appears as a finding in S10. |
| Delete (S6) | Delete the row. The assignment disappears with it and availability rows are removed by `ON DELETE CASCADE` (REQ-SCHED-02.9). No offer can exist in `DRAFT`. |

### 4.2 Invariants and week membership

`check_slot_times` returns every fault found, all reported together as `422 VALIDATION_ERROR` with `fields` (platform 3.6). Datetimes without an offset are `NOT_AWARE` (platform 6.1). The duration is the exact UTC difference.

| Case (`Asia/Jerusalem`) | Result | Requirement |
| --- | --- | --- |
| `end == start`; `end < start` | `END_NOT_AFTER_START` | 03.1 |
| 08:00 to 08:01 | accepted | 03.1 |
| Exactly 24:00:00 elapsed | accepted | 03.3 |
| 24:00:01 elapsed | `TOO_LONG` | 03.2 |
| Thursday 2026-03-26 08:00 to Friday 2026-03-27 08:00 (spring change inside, 23 h) | accepted | 03.2 |
| Saturday 2026-10-24 08:00 to Sunday 2026-10-25 08:00 (autumn change inside, 25 h) | `TOO_LONG` | 03.2 |
| Tuesday 22:00 to Wednesday 06:00 | belongs to Tuesday, `start_date` Tuesday | 03.5 |
| Saturday 22:00 to Sunday 06:00 | stays in the schedule of Saturday, shown on Saturday | 03.5, 03.6 |
| `start == week_start_utc` | accepted | 03.8 |
| `start == week_end_utc` (next Sunday `00:00`) | `START_OUTSIDE_WEEK`; belongs to the next week | 03.8 |
| `start` one second before `week_start_utc` | `START_OUTSIDE_WEEK` | 03.8 |

Membership depends on `start` only; `end` may lie in the next week. `start_date` is `local_date_of(start, tz)` and is sent in every slot DTO so the SPA groups slots by their start day. Storage is UTC (REQ-SCHED-03.7). The structural limit of one Employee per slot is the column `assigned_employee_id` (REQ-SCHED-03.4); the `CHECK` constraints repeat the time invariants (platform 4.3).

### 4.3 Locks

L01 (create): no row lock; the unique index decides and its violation is `409`. L02 (S4 to S6, platform 4.2): schedule `GUARD_SHARE`, Job Role `GUARD_SHARE` when the request names one, slot `CONTESTED` (S5, S6). After the locks the service re-reads the status; if it is no longer `DRAFT` the answer is `409`. `GUARD_EXCLUSIVE` of S8 and S9 conflicts with these shared locks, so a slot change and a lifecycle change cannot interleave.

## 5. Assignments

### 5.1 Mode per state

`assignment_mode(status)` and the engine result decide. The scope is the assignment scope of REQ-RULE-05.1 (`validate_assignment`); unassigning needs no validation.

| State | Mode | Violations returned | Employee gets |
| --- | --- | --- | --- |
| `DRAFT`, `OPEN_FOR_AVAILABILITY` | `FINDINGS` | Saved; returned as `validation_findings` (REQ-SCHED-09.2, 09.3) | `200` |
| `PUBLISHED`, no override | `BLOCKING` | `422 RULE_VIOLATION`, nothing saved (09.5, 16.1) | - |
| `PUBLISHED`, override | `BLOCKING` | `decide` returns `ACCEPTED` (saved, flag set), `NORMAL_ACTION` (saved) or raises (09.6) | - |
| `LOCKED`, no override | `OVERRIDE_ONLY` | `409` before validation (06.1) | - |
| `LOCKED`, override | `OVERRIDE_ONLY` | `decide` as above (06.2); a handoff approval is not this route (06.4) | - |
| `COMPLETED` | `REFUSED` | `409`, also with override (06.5) | - |

With a request in `PUBLISHED` and no Violation, the assignment is saved (09.7). Replacing an Employee is the same operation with a previous Employee (09.12); `employee_id: null` removes the Employee (09.8). `assigned_via_override` is set to `true` only when the outcome is `ACCEPTED` and the new Employee is not null; an unassignment and every other save set it to `false` (the platform `CHECK` allows the flag only on an assigned slot).

### 5.2 Steps in one request

Steps run through `CheckPipeline` (platform 3.2) in stage order. Locks are taken in step 4 in the hierarchy of platform 4.2, because stage 5 checks read the locked state.

| # | Step | Stage | Failure |
| --- | --- | --- | --- |
| 1 | `settle_schedule`, `handoff_service.settle_offers` for the slot (own transactions) | 3 | none |
| 2 | Load schedule (`404`), slot of that schedule (`404`); `peek("employee_id")` and load that user (`404`) | 3 | `404` |
| 3 | No visibility scope for the Shift Manager | 4 | - |
| 4 | Main transaction. L05: schedule `GUARD_SHARE`; previous and new Employee `GUARD_EXCLUSIVE` (ascending id; previous read unlocked, verified after the slot lock); slot `CONTESTED`; `lock_active_offer_for_slot`. Re-read schedule status and slot | 5 | `409` lock lost or previous Employee changed |
| 5 | `assignment_mode`: `COMPLETED` `409`; `LOCKED` without `override` in the body `409`; slot `start_time <= now` `409` (09.15); new Employee `is_active = false` `409` (09.14) | 5 | `409` |
| 6 | `validate_assignment(session, slot_id, employee_id)` unless unassigning or `employee_id` is not a valid UUID | 7 input | - |
| 7 | `override_service.decide(...)` when the body has an `override` (its own stage 5 and `422` checks, platform 3.1 notes) | 5 | `409`, `409 OVERRIDE_MISMATCH`, `422`, `403` |
| 8 | `body.parse()` into `AssignmentRequest`; the target must have System Role `EMPLOYEE` (else `422`, field `employee_id`) | 6 | `422 VALIDATION_ERROR` |
| 9 | Violations present, mode `BLOCKING`, outcome `NOT_REQUESTED`: raise `RuleViolationError` | 7 | `422 RULE_VIOLATION` |
| 10 | Write: `set_assignment`; if previous Employee is not null and differs from the new one, `cancel_for_assignment_change` for the locked offer (09.16, REQ-HANDOFF-14.6); `override_service.apply` | - | - |
| 11 | Read the Availability Mark (5.3); commit; build `AssignmentResult` (10) | - | - |

Steps 6 and 7 come before step 8 only for the input they need through `peek`; a malformed `employee_id` skips them and step 8 answers `422`. In `DRAFT` and `OPEN_FOR_AVAILABILITY` an `override` makes step 7 raise `409` (REQ-OVER-02.7) before anything is written. Keeping the same Employee keeps the offer (REQ-HANDOFF-14.7).

### 5.3 Availability Warning

After a saved change to a non-null Employee, `availability_repository.mark_for(slot_id, employee_id)` is read. A mark `UNAVAILABLE` adds one `{"code": "EMPLOYEE_MARKED_UNAVAILABLE", "employee_id", "shift_slot_id"}` to `availability_warnings` (REQ-SCHED-12.1). `AVAILABLE`, no mark, unassign and every rejected request give none (12.3). A warning never rejects or delays a change (12.2) and is never in `validation_findings` (12.4, 09.11). The route is Shift Manager only, so Employees and HR Admins never receive a warning (12.5).

### 5.4 Locks and concurrency

L05 gives one writer per slot and per Employee (REQ-SCHED-09.13). Two changes to one slot: the second finds the slot locked (`NOWAIT`) and gets `409` with no audit entry and no cancellation (NFR-CONC-01.1, 01.4). The offer cancellation, the assignment, the override entry and the `assigned_via_override` flag commit together or not at all (platform 4.1 rule 1).

## 6. Publication

### 6.1 Steps (S9)

| # | Step | Stage | Failure |
| --- | --- | --- | --- |
| 1 | `settle_schedule` (no-op for `OPEN`); load schedule | 3 | `404` |
| 2 | Main transaction. L06: schedule `GUARD_EXCLUSIVE`; then every assigned Employee `GUARD_EXCLUSIVE` in ascending id (the slot set cannot change after the schedule lock, because S7 needs `GUARD_SHARE`); then the `scheduling_policy` row `GUARD_SHARE` (last, leaf) | 5 | `409` lock lost |
| 3 | State must be `OPEN_FOR_AVAILABILITY` | 5 | `409` |
| 4 | `validate_schedule(session, schedule_id)` (one engine call, platform 10.2) | 7 input | - |
| 5 | `override_service.decide(action=PUBLISH, target=OverrideTarget(slot_starts=...), ...)` when the body has an `override` (REQ-OVER-03.7 past-slot `409`, mismatch `409`) | 5 | as hook |
| 6 | `body.parse()`; slot count `>= 1` | 6 | `422 VALIDATION_ERROR`, field `shift_slots` |
| 7 | Violations present and outcome `NOT_REQUESTED`: raise `RuleViolationError` with all Violations; state and snapshot unchanged (REQ-SCHED-10.2, 16.3) | 7 | `422 RULE_VIOLATION` |
| 8 | `mark_published`, `AuditWriter.record(SCHEDULE_PUBLISHED)`, `override_service.apply` | - | - |
| 9 | Commit; response `PublishResult` | - | - |

Staffing Gaps and Availability Warnings do not block (REQ-SCHED-10.4, 10.5). An `override` with no Violation and empty `rule_codes` publishes as a normal action (`override_applied: false`, REQ-OVER-06.12).

### 6.2 Snapshot and audit entry

- **Snapshot.** `mark_published` sets `status`, `published_at = now` and `weekly_hour_cap_at_publish` in one `UPDATE` that selects the cap from `scheduling_policy` in the same statement, so the stored value is the cap in force at that statement (REQ-SCHED-11.1). The engine reads the policy at its own start (rule-engine section "Validation Scopes and Queries"). Both reads see the same cap, because step 2 holds the `scheduling_policy` row `GUARD_SHARE` until the commit and a policy update (L13, `FOR UPDATE`) waits for the publication to commit (platform 4.2). The snapshot is never updated again (11.2) and stays null before publication (11.3, the table `CHECK`). It is never read by validation (11.5).
- **Audit entry.** `action SCHEDULE_PUBLISHED`, `entity_type WEEKLY_SCHEDULE`, `entity_id` the schedule, actor `USER` (the Shift Manager from the session), `timestamp_utc = now`, `details = {"weekly_hour_cap_at_publish": <int>}` (REQ-SCHED-15.1, 15.4, 15.6). The value comes from `RETURNING`. No names or emails.
- **Atomicity.** State, snapshot, `SCHEDULE_PUBLISHED` and the override entry are in one transaction (REQ-SCHED-10.6). A failing audit insert rolls back all of it and answers `500 INTERNAL_ERROR` (15.5).

### 6.3 Locks and performance

L06 serializes publication against assignment changes, slot changes and availability submissions of the schedule, and against changes of the assigned Employees' other schedules (platform 4.2). It also holds the `scheduling_policy` row `GUARD_SHARE` (taken last), so a policy update waits until the publication commits and validation and snapshot use the same cap; an update that waits longer than the lock timeout answers 409 (platform 4.2). The `422` path (NFR-PERF-01.2) uses the same four validation queries as S10 and writes nothing.

## 7. Availability

### 7.1 Employee view (S12)

`availability_service.employee_view` runs after `settle_schedule`. Check order: `401`, `403` (role: Shift Manager and HR Admin, REQ-SCHED-07.7), `404` (07.8), `403` visibility (`DRAFT`, 07.5), `409` (`PUBLISHED`, `LOCKED`, `COMPLETED`, 07.6). It returns the slots whose `required_job_role_id` is in the Employee's held Job Roles (`user_job_roles`, no `is_active` filter, rule-engine 6.3), ordered by `start_time, id`, each with the Employee's own mark or `null` (07.1 to 07.4, 07.9). No assignment, no other Employee, no hours.

### 7.2 Submit or replace a mark (S13), lock L04

Check order: `401`; `403` CSRF or role (Employee only, 08.7, 17.6); `404` schedule, or slot not in the schedule (08.9); `403` visibility: `DRAFT` (08.5) then Job Role not held (08.2); `409` state not `OPEN_FOR_AVAILABILITY` (08.4); `422` `mark` not `AVAILABLE` or `UNAVAILABLE` (08.3). The service takes the schedule `GUARD_SHARE`, re-reads the status, then upserts for `employee_id = actor.id`; the body has no Employee field (08.8). A second mark replaces the first and updates `submitted_at` (08.10). Publication needs `GUARD_EXCLUSIVE`: a submission that starts after it sees `PUBLISHED` and gets `409` (08.6). Nothing is audited (platform 6.5).

### 7.3 Submissions view (S14)

Shift Manager and HR Admin only (17.1 to 17.3, `403` Employee). `404` for unknown schedule or slot not in the schedule (17.5), `409` for `DRAFT` (17.4). One item per Employee in `qualification_service.employees_holding(session, required_job_role_id)`, with `full_name`, `is_active` and the mark or `null`, ordered by `lower(full_name), id`. Names are resolved at read time for staff only (platform 3.7). HR Admin gets the same body; the route has no write.

## 8. Staffing Gaps

S11 returns the slots with `assigned_employee_id IS NULL`, ordered by `start_time, id`, when the status is `PUBLISHED` or `LOCKED`; in every other state it returns `200` with `items: []` (REQ-SCHED-13.1 to 13.3). The list is computed on every read, so an unassignment appears in the next response (13.4). `403` for Employee (13.5), `404` for an unknown schedule (13.6), identical content for HR Admin (13.7). The settle step runs first, so a schedule that just became `LOCKED` or `COMPLETED` is classified correctly.

## 9. Visibility

Implements REQ-SCHED-14 and NFR-PRIV-05. One DTO class per audience (platform 3.7); the audience is chosen from `actor.system_role` taken from the session (REQ-SCHED-14.7). A request without a session gets `401` (14.8).

| Response | Employee | Shift Manager and HR Admin |
| --- | --- | --- |
| S1 list | `ScheduleSummaryEmployeeRead` (`id`, `week_start_date`, `status`); `DRAFT` rows are left out | `ScheduleSummaryStaffRead` (adds `published_at`, `weekly_hour_cap_at_publish`, `shift_slot_count`); all states |
| S3 in `DRAFT` | `403` (14.1) | Full slots and assignments; HR Admin `is_read_only: true` (14.2, 14.3) |
| S3 in `OPEN_FOR_AVAILABILITY` | Header and `shift_slots: []` (draft assignments are not visible; the slots are in S12) | Full |
| S3 in `PUBLISHED`, `LOCKED`, `COMPLETED` | Only slots assigned to the Employee; `[]` if none (14.4, 14.5) | Full, with `weekly_hour_cap_at_publish` (11.4) |
| Slot fields | `id`, times, `start_date`, `required_job_role`, `is_holiday_shift` | Adds `assigned_employee` (`id`, `full_name`), `assigned_via_override` |
| Never to an Employee | Another Employee's identity, mark, weekly hours (14.6), `holiday_status`, the cap snapshot | - |

`is_read_only` is `true` for `COMPLETED`, for every Employee and for every HR Admin (REQ-SCHED-06.6, 14.3). The COMPLETED schedule is returned like any other, with the same filtering. `business_timezone` (the IANA name from settings) is a field of the detail DTOs and of S12, so the SPA formats times in the business time zone without a new environment variable. Responses carry `Cache-Control: no-store` (platform 6.1).

## 10. Findings on successful saves (closes requirements open question 14)

The shape is that of platform 6.2; this section fixes the field types. `ViolationRead` is the DTO of rule-engine 7.3.

```json
{"shift_slot": {"...": "ShiftSlotStaffRead"},
 "validation_findings": [{"rule_code": "R3_MIN_REST", "employee_id": "<uuid>", "shift_slot_ids": ["<uuid>", "<uuid>"], "measured_hours": 7.5, "limit_hours": 8}],
 "availability_warnings": [{"code": "EMPLOYEE_MARKED_UNAVAILABLE", "employee_id": "<uuid>", "shift_slot_id": "<uuid>"}],
 "override_applied": false,
 "overridden_rule_codes": []}
```

| Rule | Decision | Implements |
| --- | --- | --- |
| Separate lists | The two lists are different fields with different item types; a warning is never a `ViolationRead` | REQ-SCHED-09.11, 12.4 |
| `validation_findings` | Filled only in `DRAFT` and `OPEN_FOR_AVAILABILITY` (REQ-SCHED-09.2). Empty list, never `null`, when there is no Violation (09.3) and after a successful `PUBLISHED` or `LOCKED` change | 09.2, 09.3 |
| `availability_warnings` | At most one item (one Employee per request); empty otherwise | 12.1, 12.3 |
| Blocked request | `422 RULE_VIOLATION`, `detail.violations` lists every Violation, no warnings; or `409 OVERRIDE_MISMATCH` with the current Violations (hook). State unchanged | 16.1 to 16.3, 16.5 |
| Whole schedule | S10 returns `{"weekly_schedule_id", "validation_findings": [ViolationRead]}` | 09.4, 09.17 |
| No internals | Handlers of platform 3.6 | 16.4 |

## 11. API details (closes requirements open question 15)

All paths start with `/api/v1`. Inputs are deferred and strict (platform 3.2, 6.1). Unknown fields and unknown query parameters give `422`. A missing body on S8 and S9 is read as `{}`. Every route answers `401` and `403` (CSRF or role) first, as in platform 3.1; the "Errors" column starts after them and is in check order. "Settle" means the step of 3.4 runs before stage 3.

### 11.1 DTOs (`UUID`, `datetime` in UTC with `Z`, `date` as `YYYY-MM-DD`; every response field is always present)

| DTO | Fields |
| --- | --- |
| `ScheduleCreate` (request) | `week_start_date: date` |
| `PageQuery` | `page: int`, `page_size: int` (platform 6.1) |
| `ScheduleSummaryEmployeeRead` | `id`, `week_start_date: date`, `status: ScheduleStatus` |
| `ScheduleSummaryStaffRead` | the three above, `published_at: datetime \| null`, `weekly_hour_cap_at_publish: int \| null`, `shift_slot_count: int` |
| `ShiftSlotStaffRead` | `id`, `start_time`, `end_time`, `start_date: date`, `required_job_role: JobRoleRead` (rule-engine 7.1), `assigned_employee: {id: UUID, full_name: str} \| null`, `assigned_via_override: bool`, `is_holiday_shift: bool` |
| `ShiftSlotEmployeeRead` | `id`, `start_time`, `end_time`, `start_date`, `required_job_role`, `is_holiday_shift` |
| `ScheduleStaffRead` | `id`, `week_start_date`, `status`, `published_at`, `weekly_hour_cap_at_publish`, `is_read_only: bool`, `business_timezone: str`, `holiday_status: list[HolidayStatusRead]` (platform 6.2), `shift_slots: list[ShiftSlotStaffRead]` ordered by `start_time, id` |
| `ScheduleEmployeeRead` | `id`, `week_start_date`, `status`, `is_read_only`, `business_timezone`, `shift_slots: list[ShiftSlotEmployeeRead]` |
| `SlotCreate` (request) | `start_time: datetime`, `end_time: datetime`, `required_job_role_id: UUID` |
| `SlotUpdate` (request) | the same three fields, each optional, at least one present |
| `AssignmentRequest` (request) | `employee_id: UUID \| null` (key required), `override: OverrideRequest \| null` (`schemas/override.py`, platform 6.3) |
| `AssignmentResult` | as in section 10 |
| `PublishRequest` (request) | `override: OverrideRequest \| null`; `EmptyBody` has no field |
| `PublishResult` | `weekly_schedule: ScheduleStaffRead`, `override_applied: bool`, `overridden_rule_codes: list[str]` (empty unless applied) |
| `ValidationRead` | `weekly_schedule_id`, `validation_findings: list[ViolationRead]` |
| `StaffingGapsRead` | `weekly_schedule_id`, `status`, `items: list[{id, start_time, end_time, start_date, required_job_role, is_holiday_shift}]` |
| `AvailabilityViewRead` | `weekly_schedule_id`, `business_timezone`, `items: list[{id, start_time, end_time, start_date, required_job_role, is_holiday_shift, my_mark: "AVAILABLE" \| "UNAVAILABLE" \| null}]` |
| `AvailabilityMarkRequest` (request) | `mark: "AVAILABLE" \| "UNAVAILABLE"` |
| `AvailabilityMarkRead` | `shift_slot_id`, `mark`, `submitted_at: datetime` |
| `AvailabilitySubmissionsRead` | `weekly_schedule_id`, `shift_slot_id`, `items: list[{employee_id, full_name, is_active, mark: ... \| null}]` |

### 11.2 Routes

| ID | Method and path | Success | Errors in check order (after `401`, `403`) | Settle, locks | Implements |
| --- | --- | --- | --- | --- | --- |
| S1 | `GET /weekly-schedules?page&page_size` | `200` `Page[ScheduleSummary...]`, newest week first | `422` invalid paging | settle all due (3.4); L18 | 14.1, 14.4 |
| S2 | `POST /weekly-schedules` | `201` `ScheduleStaffRead` with `holiday_status` | `409` week exists (checked with `peek`, or unique index lost race); `422` field `week_start_date` missing, not a date, not a Sunday (01.7), or start `<= now` (01.8) | L01; holiday retrieval after commit | 01.1 to 01.9, 14.9 |
| S3 | `GET /weekly-schedules/{schedule_id}` | `200` `ScheduleStaffRead` or `ScheduleEmployeeRead` | `404`; `403` Employee and `DRAFT` | settle; L18 | 06.6, 11.4, 14 |
| S4 | `POST .../{schedule_id}/shift-slots` | `201` `ShiftSlotStaffRead` | `404` schedule or Job Role; `409` not `DRAFT`, Job Role deactivated, lock lost; `422` slot faults, missing field | settle; L02 | 02.1, 02.4 to 02.8, 03 |
| S5 | `PATCH .../shift-slots/{slot_id}` | `200` `ShiftSlotStaffRead` | `404` schedule, slot, Job Role; `409` as S4; `422` as S4 | settle; L02 | 02.2, 02.4 to 02.8, 03 |
| S6 | `DELETE .../shift-slots/{slot_id}` | `204` | `404`; `409` not `DRAFT`, lock lost | settle; L02 | 02.3, 02.4, 02.9 |
| S7 | `PUT .../shift-slots/{slot_id}/assignment` | `200` `AssignmentResult` | `404` schedule, slot, Employee; `409` `COMPLETED`, `LOCKED` without override, slot started, Employee inactive, lock lost, hook conflicts (`CONFLICT`, `OVERRIDE_MISMATCH`); `422 VALIDATION_ERROR` body, target not an Employee; `422 RULE_VIOLATION` | settle schedule and offer; L05 | 06.1 to 06.5, 09, 12, 16 |
| S8 | `POST .../{schedule_id}/open-availability` | `200` `ScheduleStaffRead` | `404`; `409` not `DRAFT`, lock lost; `422` zero slots (field `shift_slots`) or any body field | settle; L03 | 04.1, 04.3, 04.5, 06.3 |
| S9 | `POST .../{schedule_id}/publish` | `200` `PublishResult` | `404`; `409` not `OPEN`, lock lost, hook conflicts; `422 VALIDATION_ERROR` zero slots or bad override shape; `422 RULE_VIOLATION` | settle; L06 | 04.2, 04.4, 04.6, 10, 11, 15, 16 |
| S10 | `GET .../{schedule_id}/validation` | `200` `ValidationRead` | `404` | settle; L18, `REPEATABLE READ` | 09.4, 09.17, 10.1 |
| S11 | `GET .../{schedule_id}/staffing-gaps` | `200` `StaffingGapsRead` | `404` | settle; L18 | 13 |
| S12 | `GET .../{schedule_id}/availability` | `200` `AvailabilityViewRead` | `404`; `403` `DRAFT`; `409` not `OPEN` | settle; L18 | 07 |
| S13 | `PUT .../shift-slots/{slot_id}/availability` | `200` `AvailabilityMarkRead` | `404` schedule or slot not in it; `403` `DRAFT` or Job Role not held; `409` not `OPEN`, lock lost; `422` mark | settle; L04 | 08 |
| S14 | `GET .../shift-slots/{slot_id}/availability-submissions` | `200` `AvailabilitySubmissionsRead` | `404` schedule or slot not in it; `409` `DRAFT` | settle; L18 | 17 |

S10 answers in every state, because the engine has no state dependency and the result is read-only; REQ-SCHED-09.4 requires it in `DRAFT` and `OPEN_FOR_AVAILABILITY`, and the MCP tool does the same for all states. Malformed path IDs are `404` (platform 6.1). A lock timeout is `409` (platform 3.6).

## 12. Sequence diagrams

### (a) Assignment in `PUBLISHED` blocked by a violation

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager SPA
    participant API as api/shift_slots.py
    participant AS as assignment_service
    participant LS as lifecycle_service
    participant VS as validation_service
    participant DB as PostgreSQL
    SM->>API: PUT .../assignment {employee_id}
    API->>AS: change(actor, ids, body)
    AS->>LS: settle_schedule (own transaction, no-op)
    AS->>DB: BEGIN, schedule FOR SHARE, employees FOR NO KEY UPDATE, slot FOR UPDATE NOWAIT
    AS->>AS: mode BLOCKING, slot in future, Employee active
    AS->>VS: validate_assignment(slot, employee)
    VS-->>AS: R3_MIN_REST violation
    AS->>AS: no override, outcome NOT_REQUESTED
    AS-->>DB: ROLLBACK (nothing written, no audit entry)
    API-->>SM: 422 RULE_VIOLATION with detail.violations
```

### (b) Publication with validation, snapshot and audit entry

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager SPA
    participant LS as lifecycle_service
    participant VS as validation_service
    participant OV as override_service
    participant DB as PostgreSQL
    SM->>LS: POST .../publish {} (via API)
    LS->>DB: BEGIN, schedule FOR UPDATE, assigned Employees FOR NO KEY UPDATE
    LS->>LS: state is OPEN_FOR_AVAILABILITY
    LS->>VS: validate_schedule(schedule_id)
    VS-->>LS: no Violation
    LS->>OV: decide (no override in body) returns NOT_REQUESTED
    LS->>DB: UPDATE status, published_at, cap snapshot RETURNING cap
    LS->>DB: INSERT audit SCHEDULE_PUBLISHED details {cap}
    LS->>OV: apply (does nothing, not accepted)
    LS->>DB: COMMIT
    LS-->>SM: 200 PublishResult, override_applied false
```

### (c) A read that settles a due `LOCKED` transition

```mermaid
sequenceDiagram
    autonumber
    participant E as Employee or manager
    participant SS as schedule_service
    participant LS as lifecycle_service
    participant DB as PostgreSQL
    E->>SS: GET /weekly-schedules/{id} at the lock deadline
    SS->>LS: settle_schedule(id)
    LS->>DB: read status, max end_time, policy (no lock)
    LS->>LS: due_transitions returns (LOCKED)
    LS->>DB: BEGIN, schedule FOR UPDATE, re-read, evaluate again
    LS->>DB: UPDATE status LOCKED, INSERT audit SCHEDULE_LOCKED (SYSTEM), COMMIT
    LS-->>SS: LOCKED
    SS->>DB: read-only snapshot, build DTO for the audience
    SS-->>E: 200 with status LOCKED
```

A second reader that waits on the row lock re-reads `LOCKED`, finds nothing due and writes nothing (REQ-SCHED-05.8).

## 13. Screens

Platform 8.3 to 8.8 apply (query client, API client, `ErrorSummary`, `ViolationList`, `OverrideDialog`, `Field`, accessibility). Query keys: `['weekly-schedules','list',filters]`, `['weekly-schedules','detail',id]`, `['weekly-schedules','validation',id]`, `['weekly-schedules','staffing-gaps',id]`, `['weekly-schedules','availability',id]`, `['weekly-schedules','submissions',id,slotId]`, `['employees']`. Reads refetch on focus and navigation, which is what triggers settle (platform 8.3).

| Mutation | Keys to invalidate |
| --- | --- |
| Create (S2) | `list` |
| Add, edit, delete slot (S4 to S6) | `detail(id)`, `validation(id)` |
| Open window (S8) | `list`, `detail(id)`, `validation(id)` |
| Assignment (S7) | `detail(id)`, `validation(id)`, `staffing-gaps(id)`, `['handoff-offers']` (auto-cancel) |
| Publish (S9) | `list`, `detail(id)`, `validation(id)`, `staffing-gaps(id)`, `['hours-summaries']` |
| Submit mark (S13) | `availability(id)` |

### 13.1 SCR-20 `/staff/schedules` (S1, S2)

Table with caption "Weekly Schedules": week start, status, slot count, published, cap snapshot; paging controls. The Shift Manager sees a form with a labelled date field "Week start (Sunday)" and a "Create schedule" button; the HR Admin sees no form. A `422` shows the `fields` message under the field; `409` shows the server message; success opens SCR-21 of the new week. Implements REQ-SCHED-01, 14.

### 13.2 SCR-21 `/staff/schedules/:scheduleId` (S3 to S11, R8, P1)

The HR Admin sees the same screen with no controls (`is_read_only`). Slots are grouped by `start_date`, showing the holiday flag, the required Job Role and the assigned Employee (name from S3).

| Part | `DRAFT` | `OPEN` | `PUBLISHED` | `LOCKED` | `COMPLETED` |
| --- | --- | --- | --- | --- | --- |
| View switch "Table" / "Week calendar" | shown | shown | shown | shown | shown |
| Slot add, edit, delete | shown | hidden | hidden | hidden | hidden |
| Employee picker per slot (R8) | shown | shown | shown | shown, text "Emergency Override required" | hidden |
| Findings panel (S10) | shown | shown | shown (Violations in force) | shown | shown |
| Staffing Gaps panel (S11) | hidden | hidden | shown | shown | hidden |
| Lifecycle button | "Open availability window" (disabled with 0 slots) | "Publish schedule" | none | none | none |
| Banner | - | "Availability window is open" | "Published" | "Locked: changes need an Emergency Override" | "Completed (read-only)" |
| Cap snapshot | hidden | hidden | shown | shown | shown |

- **Findings and warnings.** After S7 in `DRAFT` or `OPEN`, `validation_findings` and the refetched S10 result appear in `ViolationList`, with the Employee name resolved from R8. `availability_warnings` appear in a separate `role="status"` message: "<name> marked this shift as unavailable." They are never listed with Violations (REQ-SCHED-09.11).
- **Errors.** `RULE_VIOLATION` from S7 or S9 opens `ViolationList` with "Apply Emergency Override" (platform 8.5); the dialog repeats the request with `override`. In `LOCKED`, the picker sends the override dialog first. A `409` shows the server message and refetches `detail`. Holiday `STALE` and `NO_DATA` notices come from `holiday_status` (platform 8.5), with the manual refresh button of `public-holidays`.
- **Week calendar view.** A labelled switch (two buttons with `aria-pressed`) chooses "Table" (default) or "Week calendar"; the choice is kept in the page URL (`?view=calendar`), not in browser storage. The calendar is a `<table>` with the caption "Week of <date>" and seven column headers Sunday to Saturday (date, and `HolidayFlag` when the day is a Public Holiday). Each day cell lists the slots that start on that day, ordered by start time, as cards with time range, required Job Role and assigned Employee or "Unassigned"; a slot that ends on the next day shows "ends <weekday> <time>" and stays in its start-day column (REQ-SCHED-03.6). The cards use the same Employee picker (R8), findings, override flow and read-only rules as the table, so the state table above applies to both views. The HR Admin sees the cards without controls. No new route, query key or permission is added; the view uses the S3 data already loaded.
- Implements REQ-SCHED-02 to 06, 09 to 13, 16, NFR-ACC-01 to 03.

### 13.3 SCR-22 `/staff/schedules/:scheduleId/slots/:slotId/availability` (S14)

Table with caption "Availability for <slot>": Employee, marked `Available`, `Unavailable` or "No answer", and "Deactivated" for inactive accounts. Both staff roles see it read-only; `409` for a `DRAFT` week shows "Availability is not open yet". Implements REQ-SCHED-17.

### 13.4 SCR-11 `/employee/availability/:scheduleId` (S12, S13)

One `fieldset` per slot with a legend (day, time, Job Role) and two native radio buttons `Available` and `Unavailable`; a change sends S13 at once and shows "Saved" in a `role="status"` region for that row. `409` replaces the list with "The availability window is closed." and refetches. Only the Employee's own marks are shown (REQ-SCHED-07, 08).

### 13.5 SCR-10 schedule part `/employee/schedule` (S1, S3)

A week list (no `DRAFT`, REQ-SCHED-14.1); for an `OPEN` week a link "Submit availability" to SCR-11; for `PUBLISHED`, `LOCKED` or `COMPLETED` the own shifts grouped by `start_date` with the holiday flag, or "You have no shifts in this week." Implements REQ-SCHED-14.4, 14.5. The handoff action on a shift belongs to `shift-handoffs`.

## Correctness Properties

Verified with parametrized `pytest` tests over explicit grids; no property-based testing library is added (platform, "Correctness Properties").

### Property 1: No state is skipped or reversed
For every starting state, every manual action and every `now` in the boundary grid of 3.3, each change of state is an edge of `ALLOWED_TRANSITIONS`, and no state is reached twice for one schedule.

**Validates: Requirements REQ-SCHED-04.8, REQ-SCHED-05.4.**

### Property 2: A transition happens at most once and writes exactly one entry
For every due transition, any number of sequential or concurrent reads and mutations leaves exactly one `SCHEDULE_LOCKED` and at most one `SCHEDULE_COMPLETED` entry for the schedule, each with `actor SYSTEM` and `previous_state`, `new_state`. Settling twice equals settling once.

**Validates: Requirements REQ-SCHED-05.6, REQ-SCHED-05.8, REQ-SCHED-15.2, REQ-SCHED-15.7.**

### Property 3: Due logic follows the equality cases
For the instants "1 second before, at, 1 second after" the lock deadline, the week end and the last slot end, `due_transitions` returns the results of the table in 3.3, also for the 167-hour and 169-hour weeks.

**Validates: Requirements REQ-SCHED-05.1, REQ-SCHED-05.3, REQ-SCHED-05.5, REQ-SCHED-05.9.**

### Property 4: A refused request changes nothing
For every error case of the tables in 3.5 and 11.2, the rows of `weekly_schedules`, `shift_slots`, `availability_submissions` and `audit_log_entries` are equal before and after the request, except for a settle transition that the request caused.

**Validates: Requirements REQ-SCHED-02.4, REQ-SCHED-04.3, REQ-SCHED-04.4, REQ-SCHED-04.5, REQ-SCHED-04.6, REQ-SCHED-06.1, REQ-SCHED-06.3, REQ-SCHED-06.5, REQ-SCHED-08.2, REQ-SCHED-08.3, REQ-SCHED-08.4, REQ-SCHED-08.5, REQ-SCHED-10.2, REQ-SCHED-16.3.**

### Property 5: Slot validity
A Shift Slot is accepted if and only if `end > start`, `end - start <= 24 hours` and `start` lies in `[week_start_utc, week_end_utc)`; the accepted slot belongs to the schedule and the day of its start.

**Validates: Requirements REQ-SCHED-03.1, REQ-SCHED-03.2, REQ-SCHED-03.3, REQ-SCHED-03.5, REQ-SCHED-03.6, REQ-SCHED-03.8.**

### Property 6: Assignment outcome table
For every combination of state, violation present, override outcome and employee change, the result (saved, `422`, `409`) and the flag `assigned_via_override` equal the table in 5.1.

**Validates: Requirements REQ-SCHED-06.1, REQ-SCHED-06.5, REQ-SCHED-09.2, REQ-SCHED-09.3, REQ-SCHED-09.5, REQ-SCHED-09.6, REQ-SCHED-09.7, REQ-SCHED-09.15.**

### Property 7: Findings and warnings stay separate
Every response lists Violations only in `validation_findings` or `detail.violations` and warnings only in `availability_warnings`.

**Validates: Requirements REQ-SCHED-09.11, REQ-SCHED-12.4.**

### Property 8: Employee privacy
For any two Employees and any schedule state, the responses of S1, S3, S11 to S14 to one Employee contain no identity, mark, hours or assignment of the other.

**Validates: Requirements REQ-SCHED-07.3, REQ-SCHED-07.4, REQ-SCHED-14.4, REQ-SCHED-14.5, REQ-SCHED-14.6.**

### Property 9: The cap snapshot is fixed at publication
`weekly_hour_cap_at_publish` is null before publication, equals the policy cap at publication, and is unchanged by later policy updates.

**Validates: Requirements REQ-SCHED-11.1, REQ-SCHED-11.2, REQ-SCHED-11.3.**

## Error Handling

All errors use the classes and body of platform 3.6; the per-route cases are in 11.2.

| Failure | Handling | Client sees |
| --- | --- | --- |
| Refused request (state, scope, input, rules) | Nothing is written; no audit entry (Property 4) | 403, 404, 409, 422 as in 3.5 and 11.2 |
| Lock held by another request, lock timeout, deadlock | Main transaction rolled back (platform 4.2, 3.6) | 409 CONFLICT |
| Due SYSTEM transition on a request that is then refused | The settle transaction stays committed (3.4) | The refusal status |
| Audit entry cannot be saved (publication, settle) | Whole transaction rolled back (REQ-SCHED-15.5) | 500 INTERNAL_ERROR |
| Holiday retrieval fails after the S2 commit | Schedule kept; holiday_status is STALE or NO_DATA (REQ-SCHED-01.9) | 201 |

## Testing Strategy

Names carry the ID, for example `test_req_sched_05_1_published_becomes_locked_at_deadline` (platform 13.5). Data comes from factories and `backend/seeds/`.

| Level | Content |
| --- | --- |
| Unit, `domain/lifecycle.py` with `FakeClock` instants | `due_transitions` for deadline, week end and last slot end at -1 s, 0 and +1 s; both transitions at once; lock offset 0, 24 and 168; the 167-hour and 169-hour weeks; `is_allowed` for all 5 states by 5 actions (REQ-SCHED-04, 05, 06) |
| Unit, `domain/shift_slot.py` | The table of 4.2 row by row, plus midnight, Saturday-to-Sunday and the two daylight-saving slots (REQ-SCHED-03) |
| Unit, services with fake repositories | Assignment mode table (Property 6); DTO audience tests (Property 8); the `peek` skips of 5.2 |
| Integration, every route S1 to S14 | `401`, CSRF `403`, role `403` for each role, each error of 11.2 in check order including two simultaneous failures (REQ-SCHED-14.11), each success shape of 11.1 |
| Integration, locks | L01 two creations (one `201`, one `409`); L02 slot change against open-window; L03; L04 submission against publication (`409`, REQ-SCHED-08.6); L05 two assignments to one slot, and assignment against override; L06 publish against assignment; L07 offer creation against assignment change; L08 to L18 are not owned here. Each with 10 requests, 20 repetitions, the probe of platform 13.4, 4-worker run (NFR-CONC-01, 02) |
| Integration, snapshot race | Publication holds the policy lock after validation (probe of platform 13.4); a policy update (L13) started between validation and the snapshot waits until the publication commits; the stored `weekly_hour_cap_at_publish` equals the cap that validation used, and the update then applies (REQ-SCHED-11.1, 11.2; NFR-CONC-01) |
| Integration, settle | Read at -1 s, at, +1 s of the deadline; mutation that triggers `LOCKED` then `409`; published after the deadline answers `PUBLISHED` then `LOCKED`; two concurrent reads give one entry; failing audit insert rolls back the transition (REQ-SCHED-05.7, 05.8, 15.5); `LOCKED` and `COMPLETED` in one read give two entries |
| Integration, audit atomicity | Fault injection on `SCHEDULE_PUBLISHED` insert and on the status update (NFR-AUD-02); no entry for a refused publish (REQ-SCHED-10.2, 10.6) |
| Integration, hooks | Stub `override_service` and `handoff_service`: argument checks of 2.5, cancellation in the same transaction as the assignment (REQ-SCHED-09.16), no call on a rejected request |
| Performance (`perf` marker) | S10 and the `422` path of S9 on the Reference Dataset, 25 measured requests per variant, 2.0 seconds or less (NFR-PERF-01.1, 01.2) |
| Playwright journeys | Create a week; add slots; open availability; Employee submits availability with the keyboard only; assign (with a finding and a warning shown); publish; blocked publish shows the violation list. Each title starts with the REQ ID (NFR-ACC-01.2) |

## Open Questions

1. **Closed (cross-check, 2026-12-13): coordination of hook signatures.** Every callee adopted the signatures of 2.5: shift-handoffs design v1.1 (2.5), emergency-override design v1.1 (2.1, with `OverrideOutcome` as a dataclass), public-holidays design v1.1 (2.2), rule-engine design v1.2 (`employees_holding`).
2. **Boundary review (requirements question 16).** Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) with §§3.3 and 4.2 to check the availability deadline, last shift end and 24-hour slot limit. Keep the approved tables until the review is complete.

No item needs a change of the platform design (no "Team decision needed").

