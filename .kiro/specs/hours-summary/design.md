Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-13 | Baselines are now platform design v1.9 and public-holidays design v1.2. 1.2 (D7) and 6.1: platform 3.2 item 4 now names T1 to T3 as routes that parse their query before the settle step. 6.3 and Testing Strategy: the timing test is a design target, not an NFR; a slower result is reported in the Verification Record and does not fail the build. 9.3: Manual Refresh (P1) is added to the mutations that invalidate `['hours-summaries']` (public-holidays design 6.3). Open Questions 2 and 3 removed; 1 keeps its number. | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of the Weekly Hours and Compliance Summary: calculation, views and privacy, queries, API of T1 to T3, screens SCR-14 and SCR-24, correctness properties and tests. Baselines: requirements v1.1, platform design v1.8, weekly-schedule design v1.4, rule-engine design v1.2, emergency-override design v1.2, shift-handoffs design v1.3, public-holidays design v1.1. Closes requirements open question 11. | Design milestone for the `hours-summary` specification. |

# Design Document: Weekly Hours and Compliance Summary

## Overview

### 1.1 What this spec owns and what it reads

This design implements `.kiro/specs/hours-summary/requirements.md` v1.1 (`REQ-REPORT-01` to `REQ-REPORT-11`). Layers, check stages, locks, the clock, tables, routes and error classes come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 4.2", not repeated. This design adds no table, column, route, role, environment variable, dependency or error code. Open Questions lists what it cannot decide.

The spec is read-only (REQ-REPORT-11). It writes nothing except the settle step that platform 4.5 assigns to T1 to T3, and that step is executed by `weekly-schedule`.

| Data or function | Owner | How this spec uses it |
| --- | --- | --- |
| Routes T1, T2, T3, the Employee Row and Compliance Summary, calculation, SCR-14, SCR-24 | `hours-summary` | Designed here. |
| `weekly_schedules` (`status`, `weekly_hour_cap_at_publish`), `shift_slots` (`assigned_employee_id`, `assigned_via_override`, times) | `weekly-schedule` | Read in `hours_repository` (platform 2.2). Assignments after a handoff approval are written by `assignment_service.transfer_by_handoff` (shift-handoffs 5.3). |
| `publication_override_employees` | `emergency-override` | Read only (emergency-override 4.3). |
| `users` (`full_name`, `is_active`, `system_role`) | `auth-and-roles` | Read only, Employees only. |
| `lifecycle_service.settle_schedule` | `weekly-schedule` | Called first (platform 4.5). |
| `holiday_service.holiday_dates`, `domain.holiday.covered_years`, `is_holiday_shift` | `public-holidays` | Holiday Shift count (public-holidays 2.2, 5). |
| `round_hours`, `domain.rules.check_weekly_cap` | `rule-engine` | Same rounding and the reference for the total (rule-engine 2.1, 3.5). |
| Locks, `UnitOfWork`, `CheckPipeline`, error classes | `platform` | Used as is. This spec takes no lock (L18). The settle step takes L11 in its own transaction. |

### 1.2 Decisions made here

| ID | Decision | Closes |
| --- | --- | --- |
| D1 | `week_start` is a required query parameter in the format `YYYY-MM-DD` (four, two, two digits), a real calendar date, and a Sunday. The API has no default week. | Requirements open question 11 (date format), REQ-REPORT-01.2, 01.3 |
| D2 | Each audience has its own response DTO. Only the staff DTOs carry `schedule_status`, so an Employee cannot tell a `DRAFT` week from a week with no schedule. | REQ-REPORT-02.4 |
| D3 | Every value is computed from exact seconds. Rounding to 2 decimals (half up, `round_hours`) happens once, when the DTO is built. | REQ-REPORT-04.9 |
| D4 | The row has the derived flag `exceeds_cap` (exact total greater than the Stored Weekly Cap). A total a few seconds above the cap shows `hours_exceeded` `0.0`, and the flag keeps the badge truthful. | REQ-REPORT-04.4, 04.9 |
| D5 | One function `build_summary` creates every Employee Row for T1, T2 and T3, so the same Employee has the same row on every route. | REQ-REPORT-08.5 |
| D6 | The Employee list is sorted in Python by `(display_name.casefold(), display_name, user_id)`, not by the database collation. | REQ-REPORT-08.8 |
| D7 | The query is parsed completely before the settle step. A parse error is kept and raised at stage 6. A request with an invalid query never triggers a settle. | Platform design v1.9, 3.2 item 4 (T1 to T3 next to U1); same rule as audit-log design D4 |
| D8 | The Compliance Summary is not paged: its size is bounded by the team size (platform 6.1). | Requirements open question 11 |
| D9 | The screens preselect the Work Week of the browser's current local date. The server validates every request, so a wrong preselection only needs a click on the week picker. | Requirements open question 11 (screens) |
| D10 | Holiday dates are read for `covered_years(week_start)`. Every counted slot starts inside the week, so no other year matters. | REQ-REPORT-05.3 |

### 1.3 Requirement coverage

| Requirement | Designed in |
| --- | --- |
| REQ-REPORT-01 Work Week selection | 3.1, 7.1, 7.4 |
| REQ-REPORT-02 Schedules that count | 3.2, 3.3, 8.2 |
| REQ-REPORT-03 Total Assigned Hours | 4.1, 4.6 |
| REQ-REPORT-04 Cap, remaining, exceeded | 4.2, 4.6 |
| REQ-REPORT-05 Holiday Shift count | 4.3 |
| REQ-REPORT-06 Override Indicator | 4.4 |
| REQ-REPORT-07 Employee sees own row | 5.1, 5.2, 7.3 |
| REQ-REPORT-08 Compliance Summary | 5.3, 7.3 |
| REQ-REPORT-09 Access control and errors | 5.4, 7.4 |
| REQ-REPORT-10 Handoff moves hours | 4.5, 4.6 |
| REQ-REPORT-11 Read-only | 6.1, 6.2, 2.3 |
| NFR-PRIV-05, NFR-SEC-01, NFR-SEC-03 | 5.1, 5.4, 7.4 |
| NFR-REL-03 | 4.1, Testing Strategy (fake clock for the settle step) |
| NFR-ACC-01, NFR-ACC-02 | 9 |
| NFR-PERF-01 (design target, not an NFR, see 6.3) | 6.3, Testing Strategy |

## Architecture

### 2.1 Module view

```mermaid
flowchart LR
    SPA[SCR-14 and SCR-24] --> API[api/hours_summaries.py T1 T2 T3]
    API --> SVC[services/hours_summary_service.py]
    SVC --> SET[lifecycle_service.settle_schedule]
    SVC --> HOL[holiday_service.holiday_dates]
    SVC --> REPO[repositories/hours_repository.py]
    SVC --> DOM[domain/hours.py]
    DOM --> RV[domain/violations.round_hours]
    DOM --> TR[domain/time_rules and domain/holiday]
    REPO --> DB[(PostgreSQL, application user, read only here)]
```

Layer imports follow platform 2.2. `domain/hours.py` imports other `domain/` modules and the standard library only. `hours_summary_service` reaches other features only through `lifecycle_service` and `holiday_service`. It never imports `audit_service` or `handoff_service`.

## Components and Interfaces

### 2.2 `domain/hours.py` (pure; REQ-REPORT-01 to 06, 08, 10)

```python
COUNTED_STATES: Final = frozenset({ScheduleStatus.PUBLISHED, ScheduleStatus.LOCKED, ScheduleStatus.COMPLETED})
class WeekStartFault(StrEnum): NOT_A_DATE = "NOT_A_DATE"; NOT_A_SUNDAY = "NOT_A_SUNDAY"
class WeekStartError(ValueError): fault: WeekStartFault

@dataclass(frozen=True, slots=True)
class AssignedShift:  slot_id: UUID; employee_id: UUID; start: datetime; end: datetime; assigned_via_override: bool   # aware UTC
@dataclass(frozen=True, slots=True)
class EmployeeIdentity:  user_id: UUID; display_name: str; is_active: bool
@dataclass(frozen=True, slots=True)
class WeekContext:                      # everything the calculation needs besides the Employees and shifts
    week_start: date; status: ScheduleStatus | None; stored_cap: int | None    # None, None: no Weekly Schedule
    override_named: frozenset[UUID]; holiday_dates: frozenset[date]; tz: ZoneInfo
@dataclass(frozen=True, slots=True)
class HoursRow:
    user_id: UUID; display_name: str; is_deactivated: bool
    total_assigned: timedelta           # exact, used by tests and by the DTO mapper
    total_assigned_hours: Decimal; stored_weekly_cap: int | None
    hours_remaining: Decimal | None; hours_exceeded: Decimal | None; exceeds_cap: bool
    holiday_shift_count: int; override_indicator: bool

def parse_week_start(text: str) -> date            # regex ^\d{4}-\d{2}-\d{2}$, then date.fromisoformat, then is_sunday; raises WeekStartError
def is_counted(status: ScheduleStatus | None) -> bool
def build_row(identity: EmployeeIdentity, shifts: Sequence[AssignedShift], ctx: WeekContext) -> HoursRow
def build_summary(identities: Iterable[EmployeeIdentity], shifts: Iterable[AssignedShift], ctx: WeekContext) -> tuple[HoursRow, ...]
def sort_rows(rows: Iterable[HoursRow]) -> tuple[HoursRow, ...]       # key (display_name.casefold(), display_name, user_id)
```

`build_summary` groups the shifts by Employee, applies the inclusion rule (every active Employee, plus every deactivated Employee with at least one counted shift; REQ-REPORT-08.1) and returns the sorted rows. `build_row` is used for T1 and T3 with that Employee's shifts, so the numbers are the same function everywhere (D5). The regex comes first because `date.fromisoformat` also accepts other ISO forms such as `20261213`. Nothing in this module reads a clock (platform 2.2, 4.4); the settle step is the only time-dependent part and lives in `weekly-schedule`.

### 2.3 Service, repository, API and schemas (module map, platform 2.4)

| Module | Public functions (typed) | Implements |
| --- | --- | --- |
| `services/hours_summary_service.py` | `class HoursSummaryService(uow: UnitOfWork, repo: HoursRepository, settler: ScheduleSettler, holidays: HolidayDatesPort, tz: ZoneInfo)`; `own_row(*, actor: Actor, query: DeferredQuery[HoursWeekQuery]) -> OwnHoursSummaryRead`; `compliance_summary(*, actor: Actor, query: DeferredQuery[HoursWeekQuery]) -> ComplianceSummaryRead`; `employee_row(*, actor: Actor, user_id: str, query: DeferredQuery[HoursWeekQuery]) -> EmployeeHoursStaffRead`. Protocols: `ScheduleSettler.settle_schedule(schedule_id: UUID) -> ScheduleStatus`, `HolidayDatesPort.holiday_dates(session, years: set[int]) -> frozenset[date]`. | REQ-REPORT-01 to 11 |
| `repositories/hours_repository.py` | `find_schedule(session, week_start: date) -> ScheduleRow \| None`; `list_counted_shifts(session, schedule_id: UUID, *, employee_id: UUID \| None = None) -> list[ShiftRow]`; `list_override_employee_ids(session, schedule_id: UUID, *, employee_id: UUID \| None = None) -> frozenset[UUID]`; `list_employees(session) -> list[EmployeeRow]`; `get_employee(session, user_id: UUID) -> EmployeeRow \| None`. Row types are `NamedTuple`s of this module (`status` is a `str`; the service maps them to `domain/` types, because repositories do not import `domain/`, platform 2.2). Only `SELECT`; no commit; no lock clause. | REQ-REPORT-11, 07.3 |
| `api/hours_summaries.py` | `own_hours` (T1, `roles={EMPLOYEE}`), `compliance` (T2, `roles={SHIFT_MANAGER, HR_ADMIN}`), `employee_hours` (T3, same roles). Each builds `DeferredQuery(request, HoursWeekQuery)` and makes one service call (platform 3.2). | REQ-REPORT-07, 08, 09 |
| `schemas/hours.py` | `HoursWeekQuery`, `EmployeeHoursRowRead`, `OwnHoursSummaryRead`, `ComplianceSummaryRead`, `EmployeeHoursStaffRead` (7.1, 7.2). `extra="forbid"`, strict. | REQ-REPORT-07.3, 08.6 |

`get_employee` and `list_employees` return only users whose `system_role` is `EMPLOYEE`. Both read `users.full_name` at request time, so a Display Name is never stored by this spec (REQ-REPORT-08.6). No model, table or audit read exists in `hours_repository`: it does not touch `handoff_offers` or `audit_log_entries`, so a Handoff Offer in any state cannot change a total (REQ-REPORT-03.6) and no Justification or Rule Code can reach a row (REQ-REPORT-06.5).

## 3. Week Selection and Counted Schedules

### 3.1 The `week_start` parameter (REQ-REPORT-01; closes requirements open question 11, date part)

| Input | Result | Requirement |
| --- | --- | --- |
| `2026-12-13` (Sunday) | Work Week `2026-12-13` to `2026-12-19`, also for a past or far future Sunday | 01.1, 01.4 |
| `2026-12-12`, `2026-12-14` (Saturday, Monday) | `422 VALIDATION_ERROR`, field `week_start`, message "week_start must be a Sunday" | 01.2 |
| `2026-02-30`, `13/12/2026`, `20261213`, `2026-1-3` | `422`, message "week_start must be a date in the format YYYY-MM-DD" | 01.3 |
| missing, or empty | `422`, message "week_start is required" | 01.3 |
| any other query parameter | `422` (`extra="forbid"`, platform 6.1) | platform 6.1 |

Weekday is a property of the calendar date, so the Sunday check does not depend on the time zone. The business time zone enters only when the week is converted to instants (4.1). The API has no default week: a missing value is an error (REQ-REPORT-01.3). The default week is a decision of the screens (9.1, D9).

### 3.2 Which schedules count (REQ-REPORT-02.1, 02.2, 02.3, 02.5)

`find_schedule(week_start)` uses `uq_weekly_schedules_week_start_date`. `is_counted(status)` is true for `PUBLISHED`, `LOCKED` and `COMPLETED`, which are treated alike (02.1). It is false for `DRAFT`, `OPEN_FOR_AVAILABILITY` and for no schedule. When it is false the service reads no Shift Slot (6.2), `WeekContext.stored_cap` is `None`, and every row is the zero row: total `0`, cap, remaining and exceeded `null`, `exceeds_cap` false, holiday count `0`, override indicator false (02.2, 02.3, 04.6, 06.6). The request after publication sees the new state because it reads the stored rows at the time of the request (02.5, 11.1).

### 3.3 Why `DRAFT` and `OPEN_FOR_AVAILABILITY` look like no schedule (REQ-REPORT-02.4)

S3 answers `403` for an Employee on a `DRAFT` schedule (weekly-schedule 9), which would show that the schedule exists. T1 therefore answers `200` with the zero row for `DRAFT`, `OPEN_FOR_AVAILABILITY` and no schedule. The three cases take the same branch (`is_counted` false), build the same `WeekContext` for the Employee path and return the same DTO. `OwnHoursSummaryRead` has no `schedule_status` field (D2). A test compares the response bodies byte for byte (Property 3). Staff may see `DRAFT`, so `ComplianceSummaryRead` and `EmployeeHoursStaffRead` carry `schedule_status` (`null` when no schedule exists). It lets the screen explain why every row is zero.

## 4. Calculation

All steps use aware UTC instants and exact `timedelta` values (platform 4.4). `tz` is the business time zone from settings, passed in as an argument.

### 4.1 Total Assigned Hours (REQ-REPORT-03; same counting as `R4_WEEKLY_CAP`)

- **Which slots.** The Counted Shift Slots: `shift_slots` of the Counted Schedule with `assigned_employee_id IS NOT NULL`. A slot without an Employee is in no total (03.5). A deactivated Employee is not filtered out.
- **Which week.** A shift counts in `build_row` only when `work_week_start(local_date_of(start, tz)) == week_start`, the same call as rule-engine 3.5. The slot's schedule already has this week (REQ-SCHED-03.8), so the check changes nothing for valid data. It guarantees that a shift is never added to two weeks and that the total equals the R4 sum.
- **Duration.** `end - start` of the UTC instants, counted fully in the week in which the shift starts. A shift Saturday 22:00 to Sunday 06:00 adds 8 h to the starting week and nothing to the next week (03.2).
- **Daylight saving.** Elapsed time counts (REQ-RULE-05.11). Thursday 2026-03-26 22:00 to Friday 06:00 local crosses the spring change and is 7 h, in the week of `2026-03-22`. Saturday 2026-10-24 22:00 to Sunday 06:00 crosses the autumn change and is 9 h, in the week of `2026-10-18` and 0 h in the week of `2026-10-25`. Weeks of 167 and 169 hours need no special code, because only the start date picks the week.
- **Rounding.** `total_assigned_hours = round_hours(total_assigned)` (2 decimals, half up, 03.3). `total_assigned` stays exact. An Employee with no counted slot has `timedelta(0)` and total `0.0` (03.4).

### 4.2 Stored Weekly Cap, Hours Remaining and Hours Exceeded (REQ-REPORT-04)

`stored_cap` is `weekly_hour_cap_at_publish` of the Counted Schedule (04.1). The current Scheduling Policy is never read, so a later policy change has no effect (04.2). Let `cap = timedelta(hours=stored_cap)`.

| Value | Formula in exact time | Rounded for display |
| --- | --- | --- |
| `hours_remaining` | `max(cap - total, 0)` | `round_hours` |
| `hours_exceeded` | `max(total - cap, 0)` | `round_hours` |
| `exceeds_cap` | `total > cap` (no rounding) | boolean |

At `total == cap` both values are `0` and `exceeds_cap` is false (04.5, same equality as REQ-RULE-04.4). Remaining and exceeded are computed from the exact difference, not from the two rounded numbers, so 41:59 gives `41.98` and `0.02` (04.9). They are `null` without a Counted Schedule (04.6). `exceeds_cap` is not a Violation: it blocks nothing, changes no assignment and writes no entry (04.8).

### 4.3 Holiday Shift count (REQ-REPORT-05)

The service calls `holiday_service.holiday_dates(session, covered_years(week_start))` in the read snapshot. The count is `sum(is_holiday_shift(s.start, ctx.holiday_dates, tz) for s in counted shifts of the Employee)` (05.1). Only the local start date decides (05.2), so a shift starting D `22:00` counts for D and one starting D-1 `22:00` and ending D `06:00` does not. The stored dates at request time are used and no retrieval is started (05.3, REQ-HOL-05.10). With no stored data the set is empty and the count is `0` without an error (05.4, 05.6). The count has no input to any hours value (05.5).

### 4.4 Override Indicator (REQ-REPORT-06)

`override_indicator` is true when, for the Employee's counted shifts `S` (not empty), one of these holds:

1. any shift in `S` has `assigned_via_override = true` (06.1). The flag belongs to the current assignment only. Every later save without an accepted override sets it to `false` (emergency-override 4.4), so a replaced assignment gives `false` for the new Employee (06.4). Approval of a handoff under an accepted override sets it for the Claimant's slot only (shift-handoffs 5.3), so the offering Employee gets nothing from it (06.3).
2. the Employee is in `publication_override_employees` of the Counted Schedule (06.7).

`S` empty gives `false`, even when the Employee is named, because a removed or moved assignment no longer counts (06.8). Without a Counted Schedule the indicator is `false` (06.6). The indicator is the only override information in a row. The justification and the rule codes live in `audit_log_entries`, which this spec never reads (06.5). The same field is in the Employee's own row (06.9).

### 4.5 Handoff approval (REQ-REPORT-10)

No code of this spec knows about handoffs. An approval changes `shift_slots.assigned_employee_id` in the approval transaction (`transfer_by_handoff`). The next summary request reads the new assignment, so the full duration, the holiday flag and the override flag move to the Claimant (10.1, 10.2). Both Employees are compared with the same Stored Weekly Cap (10.3). A slot of another Work Week is not in the query of this week (10.4). Offers in the states `OPEN`, `CLAIMED`, `REJECTED`, `CANCELLED` and `EXPIRED` leave `shift_slots` unchanged, so no total changes (03.6).

### 4.6 Worked examples (cap 42, week `2026-12-13`, Counted Schedule, unless the Week column says otherwise)

| Employee | Week | Case | Total | Cap | Remaining | Exceeded | Over cap | Holiday | Override |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dana | 12-13 | Five shifts of 8 h | 40.0 | 42 | 2.0 | 0.0 | no | 0 | no |
| Avi | 12-13 | 34 h plus Saturday 12-19 22:00 to Sunday 06:00 (8 h) | 42.0 | 42 | 0.0 | 0.0 | no | 0 | no |
| Avi | 12-20 | Same shift, no other shift | 0.0 | 42 | 42.0 | 0.0 | no | 0 | no |
| Chen | 12-13 | 42 h 00 min 10 s | 42.0 | 42 | 0.0 | 0.0 | yes | 0 | no |
| Eli | 12-13 | 41 h 59 min | 41.98 | 42 | 0.02 | 0.0 | no | 0 | no |
| Gal | 12-13 | 36 h, then an 8 h shift moved by an approved handoff | 44.0 | 42 | 0.0 | 2.0 | yes | 0 | no |
| Hila | 12-13 | 40 h, offering Employee of that handoff | 32.0 | 42 | 10.0 | 0.0 | no | 0 | no |
| Ina | 12-13 | No shift (active) | 0.0 | 42 | 42.0 | 0.0 | no | 0 | no |
| Kai | 12-13 | Three shifts; stored holiday D, two start on D, one starts D-1 22:00 and ends D 06:00 | by shifts | 42 | by total | 0.0 | no | 2 | no |
| Lea | 12-13 | Three shifts, one saved through an accepted override | by shifts | 42 | by total | 0.0 | no | 0 | yes |
| Mor | 12-13 | Named by a publication override, still holds one shift | by shift | 42 | by total | 0.0 | no | 0 | yes |
| Nir | 12-13 | Named by a publication override, all shifts removed | 0.0 | 42 | 42.0 | 0.0 | no | 0 | no |
| Omer | 12-13 | Deactivated, one 8 h shift (listed, marked); with no shift he is not listed in T2 | 8.0 | 42 | 34.0 | 0.0 | no | 0 | no |
| Pia | 12-27 | `DRAFT` schedule, 8 h assigned | 0.0 | null | null | null | no | 0 | no |
| Qi | 03-22 | Thursday 03-26 22:00 to Friday 06:00 (spring change) | 7.0 | 42 | 35.0 | 0.0 | no | 0 | no |
| Ron | 10-18 | Saturday 10-24 22:00 to Sunday 06:00 (autumn change) | 9.0 | 42 | 33.0 | 0.0 | no | 0 | no |

For Chen the unrounded total is above the cap, so `exceeds_cap` is true and the screen shows the badge, while remaining and exceeded show `0.0` (REQ-REPORT-04.9 boundary table).

## 5. Views and Privacy

### 5.1 What each audience sees (REQ-REPORT-07, 08; visibility matrix of `security-policies.md`)

| Audience | Route | Rows | In the response | Never in the response |
| --- | --- | --- | --- | --- |
| Employee | T1 | The caller's own row | `week_start`, one `row` | Any other Employee's id, name or hours; `schedule_status`; holiday status; Justification; Rule Codes |
| Shift Manager, HR Admin | T2 | Every active Employee, deactivated Employees with a counted shift | `week_start`, `schedule_status`, `items` | Justification, Rule Codes, email, Job Roles |
| Shift Manager, HR Admin | T3 | One Employee | `week_start`, `schedule_status`, one `row` | Same |

The Employee sees the Stored Weekly Cap, remaining and exceeded hours of their own row, because REQ-REPORT-04.1 and 08.5 give every row the same content. These are the Employee's own figures. HR Admin has the same read-only content as Shift Manager (08.2). The audience is chosen from `actor.system_role` taken from the session (REQ-REPORT-09.7).

### 5.2 Own Row Request (T1; REQ-REPORT-07)

T1 has no user parameter (07.4, 07.5). `own_row` uses `actor.id`. Privacy is built into the queries: `list_counted_shifts(..., employee_id=actor.id)` and `get_employee(actor.id)` filter in SQL, so no other Employee's shift or name is loaded into memory, and `list_override_employee_ids(..., employee_id=actor.id)` returns at most one id. An Employee with no counted shift gets the zero row (07.2). The own row has `is_deactivated: false` because a deactivated User cannot authenticate (platform 3.1 stage 1).

### 5.3 Compliance Summary and Employee Row by ID (T2, T3; REQ-REPORT-08)

T2 loads all Employees (`list_employees`, bounded by the team size), all counted shifts of the schedule and the named Employees, then `build_summary`. The inclusion rule is in the domain function (08.1): active Employees with zero hours are listed, a deactivated Employee is listed only with at least one counted shift, and the list is empty only when neither case exists (08.4). Rows are sorted by D6 (08.8). Each row has `user_id` and `display_name` (08.6) and `is_deactivated` (08.7). T3 uses `get_employee` and returns a row for any existing Employee, with zero hours when none, deactivated or not (08.3).

### 5.4 Check order and error cases (REQ-REPORT-09; platform 3.1)

| Stage | Check | Raised by | Response |
| --- | --- | --- | --- |
| 1 | Session missing, invalid, expired, inactive User | `ShiftFlowRoute` | `401 UNAUTHENTICATED` (09.3) |
| 2 | Role: T1 only Employee, T2 and T3 only Shift Manager or HR Admin | `ShiftFlowRoute` | `403 FORBIDDEN` (09.1, 09.2, 09.9) |
| 3 | T3: `user_id` malformed, unknown, or not an Employee | service, `get_employee` returns `None` | `404 NOT_FOUND` (09.4, 09.8) |
| 4 | Visibility scope | none: T1 is own data by construction, T2 and T3 are staff only | - |
| 5 | State | none: no state of a schedule blocks a read | - |
| 6 | `week_start` invalid | service, kept parse error (D7) | `422 VALIDATION_ERROR` with `fields` (01.2, 01.3) |

Stage 2 runs before any parsing, so an Employee on T2 or T3, or a Shift Manager on T1, gets `403` also with a Monday date (09.2, 09.9), and an unknown user with an Employee session gets `403`, not `404`. A malformed or unknown `user_id` gives `404` before a bad `week_start` gives `422` (09.5). An unknown user and a user who is not an Employee give the same `404` body, so the response does not reveal which. Every error uses the body of platform 3.6, with no internal text (09.6).

## 6. Queries and Performance

### 6.1 Flow and transaction (REQ-REPORT-11)

1. `parse = try query.parse()`. On failure keep the error (D7; platform 3.2 item 4 names T1 to T3 as routes that parse before the settle step).
2. If parsed: `find_schedule(week_start)` outside a transaction block of its own (one short read), then `settler.settle_schedule(id)` when a schedule exists (platform 4.5, row "T1 to T3"). It runs in its own transactions and may write `SCHEDULE_LOCKED` or `SCHEDULE_COMPLETED` (REQ-REPORT-11.4). The numbers are the same in `PUBLISHED`, `LOCKED` and `COMPLETED`, so the settle only keeps the status and the audit trail correct.
3. Open `uow.transaction(read_only=True)`: `REPEATABLE READ`, one snapshot (platform 4.1 rule 2).
4. Register the steps in `CheckPipeline`: stage 3 (T3 only) `get_employee`, stage 6 raise the kept parse error. Run them.
5. Read the schedule row again (status and cap after the settle), the counted shifts, the named Employees, the holiday dates and the Employees. Call `build_summary` or `build_row`. Map to the DTO. Rollback is a no-op.

The service never calls `AuditWriter`, never takes a lock and never writes, so a summary request creates no Audit Log Entry for itself (11.3, 11.5). A rejected request keeps a committed settle (platform 4.5), which is allowed by 11.4.

### 6.2 Queries per request

| # | Query | Index used | When |
| --- | --- | --- | --- |
| 1 | `weekly_schedules` by `week_start_date` (before the settle) | `uq_weekly_schedules_week_start_date` | Query parsed |
| 2 | Same row again inside the snapshot (`id`, `status`, `weekly_hour_cap_at_publish`) | same | Always |
| 3 | `shift_slots` where `weekly_schedule_id = :id` and `assigned_employee_id IS NOT NULL` (T1 and T3 also `= :employee`) | `ix_shift_slots_weekly_schedule_id_start_time`; the filtered form uses `ix_shift_slots_assigned_employee_id_start_time` | Counted Schedule only |
| 4 | `publication_override_employees` where `weekly_schedule_id = :id` | primary key `(weekly_schedule_id, employee_id)` | Counted Schedule only |
| 5 | Holiday dates of `covered_years(week_start)` (inside `holiday_service`) | `uq_public_holidays_date` | Counted Schedule only |
| 6 | `users` with `system_role = 'EMPLOYEE'` (T2), or one user by primary key (T1, T3) | primary key; T2 scans at most the team size | Always |

A request makes at most 6 queries, whatever the number of Employees or slots. There is no query per row. For an unpublished week queries 3 to 5 are skipped. `shift_slots` has no `WHERE` on Employee ids in T2, so the 200-slot Reference Dataset is read once and grouped in memory by `build_summary` in O(n).

### 6.3 Performance

No requirement sets a response-time target for the summary (platform out-of-scope list). This design uses the limit of NFR-PERF-01 as a design target: T2 on the Reference Dataset (30 Employees, 200 Shift Slots, published) answers in 2.0 seconds or less for each of 25 measured requests. This is a design target, not an NFR. A slower result is reported in the Verification Record and does not fail the build.

## 7. API Details

All paths start with `/api/v1`. Responses carry `Cache-Control: no-store`, field names are `snake_case`, dates are `YYYY-MM-DD`, UUIDs are lower-case text (platform 6.1). CSRF is not checked on `GET`. Success is `200` for all three routes.

### 7.1 Request DTO

`HoursWeekQuery`: one field `week_start: str`, required, validated by `parse_week_start` (3.1), `extra="forbid"`. Errors are `fields: [{"field": "week_start", "message": "..."}]` (platform 3.6).

### 7.2 Response DTOs

`EmployeeHoursRowRead` (the same class on all three routes, D5):

| Field | Type | Meaning | Requirement |
| --- | --- | --- | --- |
| `user_id` | UUID | Employee | 08.6 |
| `display_name` | string | `users.full_name` at request time | 08.6 |
| `is_deactivated` | boolean | `not is_active` | 08.7 |
| `total_assigned_hours` | number | Hours, exact seconds rounded to 2 decimals; `0` when none | 03.1 to 03.4 |
| `stored_weekly_cap` | integer or `null` | Whole hours | 04.1, 04.6 |
| `hours_remaining` | number or `null` | Hours, 2 decimals | 04.3, 04.5 |
| `hours_exceeded` | number or `null` | Hours, 2 decimals | 04.4, 04.5 |
| `exceeds_cap` | boolean | Exact total above the cap (D4) | 04.9 |
| `holiday_shift_count` | integer, 0 or more | Holiday Shifts | 05.1, 05.6 |
| `override_indicator` | boolean | 4.4 | 06.1 to 06.9 |

Hours fields use the `Hours` type of `schemas/common.py`: a `Decimal` quantized to 2 decimals and serialized as a JSON number, so `0` is written `0.0` (platform 6.1). Every field is always present (platform 6.1).

| DTO | Fields | Used by |
| --- | --- | --- |
| `OwnHoursSummaryRead` | `week_start: date`, `row: EmployeeHoursRowRead` | T1 |
| `ComplianceSummaryRead` | `week_start: date`, `schedule_status: ScheduleStatus \| null`, `items: list[EmployeeHoursRowRead]` | T2 |
| `EmployeeHoursStaffRead` | `week_start: date`, `schedule_status: ScheduleStatus \| null`, `row: EmployeeHoursRowRead` | T3 |

Example of T2 (cap 42, Dana and Chen of 4.6):

```json
{"week_start": "2026-12-13", "schedule_status": "LOCKED", "items": [
  {"user_id": "…", "display_name": "Chen", "is_deactivated": false, "total_assigned_hours": 42.0, "stored_weekly_cap": 42,
   "hours_remaining": 0.0, "hours_exceeded": 0.0, "exceeds_cap": true, "holiday_shift_count": 0, "override_indicator": false},
  {"user_id": "…", "display_name": "Dana", "is_deactivated": false, "total_assigned_hours": 40.0, "stored_weekly_cap": 42,
   "hours_remaining": 2.0, "hours_exceeded": 0.0, "exceeds_cap": false, "holiday_shift_count": 0, "override_indicator": false}]}
```

### 7.3 Routes (platform 6.4)

| ID | Method and path | Roles | Query | Response | Implements |
| --- | --- | --- | --- | --- | --- |
| T1 | `GET /hours-summaries/me` | Employee | `week_start` | `OwnHoursSummaryRead` | REQ-REPORT-07.1 to 07.5 |
| T2 | `GET /hours-summaries` | Shift Manager, HR Admin | `week_start` | `ComplianceSummaryRead` | REQ-REPORT-08.1, 08.2, 08.4 to 08.8 |
| T3 | `GET /hours-summaries/employees/{user_id}` | Shift Manager, HR Admin | `week_start` | `EmployeeHoursStaffRead` | REQ-REPORT-08.3, 08.5 to 08.7 |

`me` and `employees/...` do not clash with `GET /hours-summaries`. The routes are in the route table of platform 6.5 with `audit: n/a`.

### 7.4 Errors in the platform check order (closes requirements open question 11, error part)

| Situation | Status and code | Stage | Requirement |
| --- | --- | --- | --- |
| No valid session | `401 UNAUTHENTICATED` | 1 | 09.3 |
| Employee on T2 or T3 (any user id, any date) | `403 FORBIDDEN` | 2 | 09.1, 09.2 |
| Shift Manager or HR Admin on T1 (any date) | `403 FORBIDDEN` | 2 | 09.9 |
| T3, `user_id` malformed, unknown, or a user who is not an Employee | `404 NOT_FOUND` | 3 | 09.4, 09.8 |
| `week_start` missing, not a date, or not a Sunday | `422 VALIDATION_ERROR` with `fields` | 6 | 01.2, 01.3 |
| Unexpected failure | `500 INTERNAL_ERROR`, fixed body | - | 09.6 |

There is no `409`. A week with no schedule, an unpublished week and an empty team are `200` (02.3, 08.4).

## 8. Sequence Diagrams

### 8.1 T2 for a week that settles to `LOCKED` first

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager
    participant R as ShiftFlowRoute
    participant S as HoursSummaryService
    participant L as lifecycle_service
    participant H as holiday_service
    participant DB as PostgreSQL
    SM->>R: GET /hours-summaries?week_start=2026-12-13
    R->>DB: load User, stage 1 and stage 2 (role ok)
    R->>S: compliance_summary(actor, query)
    S->>S: parse week_start, valid Sunday
    S->>DB: find schedule by week (status PUBLISHED)
    S->>L: settle_schedule(id)
    L->>DB: own transaction, lock row, lock deadline reached
    L->>DB: set LOCKED, SCHEDULE_LOCKED entry (SYSTEM), commit
    S->>DB: BEGIN read only, REPEATABLE READ
    S->>DB: schedule row (LOCKED, cap 42), counted shifts, named Employees
    S->>H: holiday_dates(session, years)
    H->>DB: stored Holiday Dates (no retrieval)
    S->>DB: Employees (role EMPLOYEE)
    S->>S: build_summary, sort rows
    S-->>SM: 200 ComplianceSummaryRead, schedule_status LOCKED
```

### 8.2 T1 for a `DRAFT` week

```mermaid
sequenceDiagram
    autonumber
    participant E as Employee
    participant R as ShiftFlowRoute
    participant S as HoursSummaryService
    participant L as lifecycle_service
    participant DB as PostgreSQL
    E->>R: GET /hours-summaries/me?week_start=2026-12-27
    R->>R: stage 1 and stage 2 (role Employee ok)
    R->>S: own_row(actor, query)
    S->>DB: find schedule by week (status DRAFT)
    S->>L: settle_schedule(id), nothing due, no write
    S->>DB: BEGIN read only
    S->>DB: schedule row (DRAFT), own user row
    Note over S,DB: Not counted: no shift, override or holiday query
    S->>S: build_row with zero context
    S-->>E: 200 zero row, no cap, no schedule_status
    Note over E,S: Same body as for a week with no schedule
```

## 9. Screens

Screens follow platform 8 (thin client, `apiRequest`, `ErrorSummary`, `Field`, native elements). Client checks are a convenience only (`tech.md`).

### 9.1 SCR-14 `/employee/hours` (T1; REQ-REPORT-07, 02.4)

- **Week picker.** Group "Week" with buttons "Previous week", "This week", "Next week" and a `Field` "Week starting (Sunday)" with a date input. A chosen date is moved to the Sunday of its week before the request. The week is in the URL (`?week_start=…`). Default: the Work Week of the browser's current date (D9). Below the picker the range is shown, for example "Sunday 13 Dec 2026 to Saturday 19 Dec 2026".
- **Content.** A table with a `caption`, one row, columns: Total hours, Weekly cap, Hours remaining, Hours exceeded, Holiday shifts. Hours are written with two decimals and the unit, for example `41.98 h`; `null` is shown as "Not available". The badge "Over cap" (text, not colour only) appears when `exceeds_cap` is true. The badge "Includes an override" appears when `override_indicator` is true, with no further detail (REQ-REPORT-06.9).
- **Footnote.** "Hours are rounded to two decimals. A total a few seconds above the cap shows 0.00 h exceeded and the Over cap badge."
- **Empty state.** When `stored_weekly_cap` is `null`: "No hours to show for this week." in an element with `role="status"`. The text is the same for a `DRAFT` week, an open week and a week with no schedule (REQ-REPORT-02.4). A row with a cap and total `0.00 h` is shown as a table row.
- **Errors.** `ErrorSummary` (`role="alert"`) for `403`, `422` and `500` (with request ID). `401` goes to login (platform 8.4).

### 9.2 SCR-24 `/staff/hours` (T2, T3; REQ-REPORT-08, 06)

- **Week picker.** Same component as SCR-14. Week in `?week_start=…`.
- **Status notice.** `role="status"` text from `schedule_status`: `null`: "No schedule exists for this week."; `DRAFT` or `OPEN_FOR_AVAILABILITY`: "The schedule is not published yet. Hours are counted only for published, locked or completed schedules." Otherwise no notice.
- **Table.** `caption` "Weekly hours, Sunday 13 Dec 2026 to Saturday 19 Dec 2026". Columns: Employee (a button that opens the detail; "Deactivated" badge when `is_deactivated`), Total hours, Weekly cap, Hours remaining, Hours exceeded, Holiday shifts, Flags ("Over cap" and "Override" badges as text). Rows are in the server order (D6), no client sorting. Hours as in 9.1. The footnote of 9.1 is shown under the table.
- **Empty state.** `items: []`: "There are no Employees to show for this week." (`role="status"`).
- **Detail.** Selecting an Employee sets `?employee=<id>` and shows a `<dl>` with the same fields from T3 below the table, with a "Close" button; focus returns to the Employee button. A `404` is shown with `ErrorSummary` ("The Employee was not found").
- **Roles.** Shift Manager and HR Admin see the same content; there is no edit control on this screen (REQ-REPORT-08.2).
- **Errors.** As in 9.1; a failed T3 does not hide the table.

### 9.3 Query keys and invalidation (platform 8.3)

| Query | Key |
| --- | --- |
| T1 | `['hours-summaries', 'own', weekStart]` |
| T2 | `['hours-summaries', 'compliance', weekStart]` |
| T3 | `['hours-summaries', 'employee', userId, weekStart]` |

The prefix `['hours-summaries']` is invalidated by the mutations that change a counted assignment, as their own designs state: assignment S7 and publication S9 (weekly-schedule 13, emergency-override 8) and approval H8 (shift-handoffs 13). The Manual Refresh of holiday data (P1) also invalidates it, because it changes the Holiday Shift count (public-holidays design 6.3, "After P1", REQ-REPORT-05.3). Other mutations leave it alone: reject and cancel change no assignment, and a policy update never changes a Stored Weekly Cap. There is no polling (platform 8.3).

## Error Handling

Summary of how each failure ends. Details are in the sections named in the last column; the classes and the body are those of platform 3.6.

| Failure | Detected by | Handling | What the client sees | Section |
| --- | --- | --- | --- | --- |
| No session, wrong System Role | `ShiftFlowRoute` stages 1 and 2 | Nothing is read or changed | `401`, `403` | 5.4 |
| T3 user unknown, malformed or not an Employee | service, stage 3 | Nothing is changed; the same body for all three | `404 NOT_FOUND` | 5.4 |
| `week_start` invalid | `HoursWeekQuery`, kept and raised at stage 6 | No settle step ran (D7) | `422 VALIDATION_ERROR` with `fields` | 3.1, 7.4 |
| Week with no schedule, unpublished week, empty team | `is_counted`, `build_summary` | Zero rows or an empty list | `200` | 3.2, 5.3 |
| No Holiday Data for a year | `holiday_dates` returns an empty set | Count `0`, no retrieval | `200` | 4.3 |
| Settle step fails (database error) | `settle_schedule` | Its own transaction rolls back; the request ends | `500 INTERNAL_ERROR` | 6.1 |
| Settle waits longer than `lock_timeout` for the schedule row | `map_db_error` (platform 3.6) | Nothing is read or changed | `409 CONFLICT` | 6.1 |
| Read fails | generic handler | Read-only transaction rolls back; nothing was written | `500 INTERNAL_ERROR`, fixed body | 6.1 |

## Data Models

No table, column or index is added. Tables read (platform 5.3): `weekly_schedules` (`id`, `week_start_date`, `status`, `weekly_hour_cap_at_publish`), `shift_slots` (`weekly_schedule_id`, `assigned_employee_id`, `start_time`, `end_time`, `assigned_via_override`), `publication_override_employees`, `users` (`id`, `full_name`, `is_active`, `system_role`) and, through `holiday_service`, `public_holidays`. The application user holds `SELECT` on all of them (platform 5.6). Constraints and indexes relied on: `uq_weekly_schedules_week_start_date`, `ix_shift_slots_weekly_schedule_id_start_time`, `ix_shift_slots_assigned_employee_id_start_time`, the primary key of `publication_override_employees`, `uq_public_holidays_date`, and the `CHECK` that ties `assigned_via_override` to an assigned Employee. The row types of 2.3 and the DTOs of 7.2 are the only new data shapes. Implements REQ-REPORT-11.1, 11.3.

## Correctness Properties

No property-based testing library is added (`tech.md`, platform "Correctness Properties"). Each property is checked by a parametrized `pytest` test over at least 200 cases that a fixed-seed `random.Random` generates, plus the boundary rows of the requirements.

### Property 1: Total equals the R4 sum
For every set of assigned shifts and every Work Week, `total_assigned` of an Employee equals the sum that `check_weekly_cap` counts for that Employee and week (compared through `measured_hours` with a cap that the sum exceeds), and `total_assigned_hours` equals `round_hours` of it.

**Validates: Requirements REQ-REPORT-03.1, REQ-REPORT-03.2, REQ-REPORT-03.3**

### Property 2: Remaining and exceeded
For every total and Stored Weekly Cap in exact seconds, `exceeds_cap` is true iff `total > cap`; `hours_remaining` and `hours_exceeded` are both `0` iff `total == cap`; otherwise exactly one is above zero, and its value is `round_hours` of the exact difference.

**Validates: Requirements REQ-REPORT-04.3, REQ-REPORT-04.4, REQ-REPORT-04.5, REQ-REPORT-04.7, REQ-REPORT-04.9**

### Property 3: Unpublished weeks look like no schedule
For every set of assignments and for the states `DRAFT` and `OPEN_FOR_AVAILABILITY`, the T1 response body of an Employee equals the T1 body for a week with no schedule, and every row of T2 is the zero row.

**Validates: Requirements REQ-REPORT-02.2, REQ-REPORT-02.3, REQ-REPORT-02.4, REQ-REPORT-04.6, REQ-REPORT-06.6**

### Property 4: Conservation and unassigned slots
For every set of slots, the sum of `total_assigned` over all rows of `build_summary` equals the sum of the durations of the assigned slots that start in the week. A slot without an Employee adds to no row. A shift that starts in week `W` adds to week `W` and to no other week.

**Validates: Requirements REQ-REPORT-03.2, REQ-REPORT-03.4, REQ-REPORT-03.5**

### Property 5: Own row only
For every pair of Employees A and B with assigned shifts, the T1 response for A contains no id, name, hours or override flag of B, and T1 has no parameter that selects another Employee.

**Validates: Requirements REQ-REPORT-07.3, REQ-REPORT-07.4, REQ-REPORT-07.5**

### Property 6: One row everywhere
For every Employee and week, the row in T2 equals the row in T3 for that Employee, and for an Employee session the row in T1.

**Validates: Requirements REQ-REPORT-08.5, REQ-REPORT-07.1**

### Property 7: Which rows are listed, and their order
For every set of Employees (active or deactivated) and shifts, `build_summary` lists every active Employee and exactly the deactivated Employees with a counted shift, and the result is sorted by `(display_name.casefold(), display_name, user_id)` for every input permutation.

**Validates: Requirements REQ-REPORT-08.1, REQ-REPORT-08.4, REQ-REPORT-08.7, REQ-REPORT-08.8**

### Property 8: Holiday count
For every set of shifts and Holiday Dates, `holiday_shift_count` equals the number of the Employee's counted shifts whose local start date is in the set, and the hours values are the same with and without Holiday Dates.

**Validates: Requirements REQ-REPORT-05.1, REQ-REPORT-05.2, REQ-REPORT-05.4, REQ-REPORT-05.5, REQ-REPORT-05.6**

### Property 9: Override Indicator follows current assignments
For every set of shifts, flags and named Employees, `override_indicator` is true iff the Employee holds at least one counted shift and (one of them has the flag or the Employee is named). With no counted shift it is false.

**Validates: Requirements REQ-REPORT-06.1, REQ-REPORT-06.2, REQ-REPORT-06.4, REQ-REPORT-06.7, REQ-REPORT-06.8**

### Property 10: A handoff moves the shift
For every shift moved from Employee A to Employee B, the total of A falls and the total of B rises by exactly its duration, the sum of the two is unchanged, a holiday flag moves with it, and every other row is unchanged.

**Validates: Requirements REQ-REPORT-10.1, REQ-REPORT-10.2, REQ-REPORT-10.3**

### Property 11: Read-only
For every call of T1, T2 and T3, no row of any table changes except the SYSTEM entries and status changes of the settle step, and no Audit Log Entry is created for the request.

**Validates: Requirements REQ-REPORT-11.1, REQ-REPORT-11.3, REQ-REPORT-11.4, REQ-REPORT-11.5, REQ-REPORT-04.8**

## Testing Strategy

Test names start with the requirement ID, for example `test_req_report_04_5_total_equal_to_cap_gives_zero_remaining_and_exceeded`, and the docstring lists the IDs (platform 13.5). Data comes from factories only (`@example.com`), and no test reaches the network (platform 13.3).

| Level | Cases | Where |
| --- | --- | --- |
| Unit, `domain/hours.py` | Parametrized tables from the requirements: cap at 41:59, 42:00, 42:01, 42:00:10 (REQ-REPORT-04); midnight crossing into the next week, 34 h plus 8 h, 8 h 20 min gives `8.33` (REQ-REPORT-03); spring and autumn daylight-saving shifts of 4.1; holiday on D (starts D, ends after D, starts D-1); override table of REQ-REPORT-06; ordering and same-name tie; every format of `week_start` of 3.1. Properties 1, 2, 4, 7, 8, 9, 10. The domain has no clock, so these tests need none. | `backend/tests/unit/domain/test_hours.py` |
| Unit, service with fake repositories and `FakeClock` | `FakeClock` set 1 second before, at and 1 second after the lock deadline: T2 shows the settled status and calls `settle_schedule` once, before the read; settle is skipped when the query is invalid (D7); check order table of 5.4 with `CheckPipeline`; T1 loads only the caller's shifts. | `backend/tests/unit/services/test_hours_summary_service.py` |
| Integration (PostgreSQL, ASGI app) | Every row of the boundary tables of REQ-REPORT-01, 02, 09 for T1, T2, T3 through the API with the three System Roles; publish, then read (02.5); assignment change, then read (11.2); handoff approval before and after (10.1 to 10.4) including the override case (06.3); override publication, named Employee removed (06.7, 06.8); deactivated Employee with and without shifts; policy changed after publication (04.2); no Holiday Data (05.4); empty team (08.4); table snapshot before and after equals except settle entries (Property 11); every `401`, `403`, `404`, `422` body has the platform format (09.6). Properties 3, 6, 11. | `backend/tests/integration/test_hours_summaries.py` |
| Privacy | Two Employees with marker names and hours: T1 of each contains nothing of the other (Property 5); T1 as Shift Manager and T2 as Employee give `403`; no response and no captured log contains a Justification marker or a rule code string; no email or password hash field exists in any DTO. | `backend/tests/integration/test_hours_privacy.py` |
| Static (platform 13.1) | `hours_repository.py` and `hours_summary_service.py` contain no `INSERT`, `UPDATE`, `DELETE` or `with_for_update`, import no `audit_service`, `AuditWriter` or `handoff_service`, and `hours_repository` does not name `handoff_offers` or `audit_log_entries`; `domain/hours.py` imports only `domain/` and the standard library; T1 to T3 are in the route table. | `backend/tests/unit/static/` |
| Performance (`perf`, not in the default run) | `test_nfr_perf_01_hours_summary_reference_dataset_within_2s`: T2 on the Reference Dataset published through S9, 30 requests, 5 discarded, each of the 25 measured answers in 2.0 seconds or less; the query count of 6.2 is asserted with a statement counter. Design target, not an NFR: a slower result is reported in the Verification Record and does not fail the build (6.3). | `backend/tests/perf/` |
| Frontend unit (`vitest`) | `snapToSunday`, `formatHours` (`null`, `0`, `41.98`), badge text, empty-state texts, week from the URL. | `frontend/tests/` |
| End to end (Playwright, Chromium) | SCR-14: an Employee logs in, opens `/employee/hours`, reaches a published week with the keyboard only, sees only the own row and the Over cap badge, then an unpublished week shows "No hours to show for this week." SCR-24: a Shift Manager sees all Employees sorted, the Override and Over cap badges and a Deactivated badge, opens one Employee, and an HR Admin sees the same content with no edit control. Data is created through the API for weeks at least two weeks ahead (platform 9.5). Labels and focus follow the walkers of platform 8.6. | `frontend/e2e/hours.spec.ts` |

## Open Questions

1. **Boundary review (requirements question 12).** Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) with §4.6 to check elapsed hours, daylight saving transitions and the published cap. Keep the approved tables until the review is complete.

