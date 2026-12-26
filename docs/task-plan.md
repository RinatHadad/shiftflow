Version: 1.5

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Synchronize task versions across the Skill and Beta branches. | All 375 task IDs, dependencies and waves remain unchanged. The ten checked items reflect the existing Beta results. |
| 2026-12-18 | Link [audit and screen evidence](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md#design-coverage) for T-AUDIT-29, T-SCHED-46–52 and 57, T-HANDOFF-37 and T-RULE-35. | The Beta implements the five screen links and four rejection handlers. Dependencies, task IDs and waves are unchanged. |
| 2026-12-17 | Update the platform task version and link [test coverage](requirements-overview.md#traceability). | T-PLAT-33 and T-PLAT-52 passed the local checks. Dependencies and wave order are unchanged. |
| 2026-12-17 | Link the [Beta status](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md) and update task file versions. | Local checks changed. Task IDs, dependencies and waves stay the same. |
| 2026-12-15 | Regenerated with `T-SCHED-57` (SCR-21 week calendar view, weekly-schedule tasks v1.6). | Team decision in the mockup review. |
| 2026-12-14 | First task plan: waves and cross-spec dependencies of all nine `tasks.md` files. | Design milestone: one plan for the whole team before implementation starts. |

# ShiftFlow Task Plan

This file orders all implementation tasks of the nine specs. It is generated from the `Depends on` lines of the `tasks.md` files, so the `tasks.md` files stay the source of truth: when a dependency changes there, this file is regenerated. Each task ID (`T-<PREFIX>-NN`) is the key of its Jira ticket.

## Beta status on 18 December 2026

The [verification record](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md#design-coverage) maps the latest work to task IDs and automated checks. The [remaining-work list](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md#current-tasks) distinguishes demonstrated flows from the wider acceptance work. Tasks stay open where prerequisite reviews, the prescribed architecture or the full set of acceptance tests remain outstanding.

## 1. Sources

| Spec | Prefix | `tasks.md` version | Sub-tasks |
| --- | --- | --- | --- |
| `platform` | `T-PLAT` | 1.6 | 54 |
| `rule-engine` | `T-RULE` | 1.3 | 42 |
| `auth-and-roles` | `T-AUTH` | 1.1 | 33 |
| `weekly-schedule` | `T-SCHED` | 1.7 | 57 |
| `shift-handoffs` | `T-HANDOFF` | 1.5 | 45 |
| `emergency-override` | `T-OVER` | 1.3 | 37 |
| `audit-log` | `T-AUDIT` | 1.0 | 39 |
| `public-holidays` | `T-HOL` | 1.2 | 39 |
| `hours-summary` | `T-REPORT` | 1.2 | 29 |
| **Total** | | | **375** |

## 2. How to read the waves

- A task is in wave *n* when the longest chain of dependencies below it has *n* − 1 tasks. Wave 1 tasks depend on nothing.
- A task can start as soon as every task it depends on is merged. Tasks in the same wave do not depend on each other and can run in parallel.
- Dependencies written by name in a `tasks.md` (on a spec whose plan did not exist yet) are resolved to task IDs in section 3 and counted as real dependencies here. Where the `tasks.md` says the caller tests against a stub (backend hooks in `backend/tests/support/`), the caller may start earlier against the stub; the stub-replacement tasks in section 3 then close the loop.
- Each task is one person, at most one working day, one pull request (`spec-conventions.md`).

## 3. Names resolved to task IDs

| Name used in a `tasks.md` | Task ID(s) | Used by |
| --- | --- | --- |
| `audit-log: AuditWriter` | T-AUDIT-15 | T-RULE-19, T-SCHED-12, T-SCHED-28, T-OVER-14 |
| `audit-log: HandoffApprovedDetails` | T-AUDIT-09 | T-HANDOFF-13 |
| `audit-log: HandoffCancelledDetails` | T-AUDIT-09 | T-HANDOFF-16, T-HANDOFF-18 |
| `audit-log: HandoffExpiredDetails` | T-AUDIT-09 | T-HANDOFF-08 |
| `audit-log: HandoffRejectedDetails` | T-AUDIT-09 | T-HANDOFF-15 |
| `audit-log: details registry for EMERGENCY_OVERRIDE` | T-AUDIT-10 | T-OVER-14 |
| `auth-and-roles: User ORM model` | T-AUTH-01 | T-RULE-01, T-RULE-14 |
| `auth-and-roles: login (A2)` | T-AUTH-17, T-AUTH-18, T-AUTH-27 | T-RULE-38, T-RULE-39, T-RULE-40 |
| `emergency-override: OverrideDialog` | T-OVER-31, T-OVER-32 | T-SCHED-48, T-SCHED-49, T-HANDOFF-40 |
| `emergency-override: OverrideOutcome` | T-OVER-01 | T-HANDOFF-14 |
| `emergency-override: OverrideRequest` | T-OVER-08 | T-SCHED-11, T-HANDOFF-40 |
| `emergency-override: override_service.apply` | T-OVER-14, T-OVER-15 | T-SCHED-21, T-SCHED-29, T-HANDOFF-14 |
| `emergency-override: override_service.decide` | T-OVER-13 | T-SCHED-21, T-SCHED-29, T-HANDOFF-14 |
| `hours-summary: SCR-24 Override Indicator` | T-REPORT-28 | T-OVER-36 |
| `public-holidays: HolidayStatusRead` | T-HOL-11 | T-SCHED-10 |
| `public-holidays: check_rule_violations tool` | T-HOL-28 | T-RULE-41 |
| `public-holidays: holiday_service.ensure_years` | T-HOL-13 | T-SCHED-15 |
| `public-holidays: holiday_service.holiday_dates` | T-HOL-12 | T-HANDOFF-07 |
| `public-holidays: holiday_service.holiday_dates and status_for_years` | T-HOL-12 | T-SCHED-16 |
| `public-holidays: manual holiday refresh (P1) component` | T-HOL-37 | T-SCHED-47 |
| `shift-handoffs: handoff_service.cancel_for_assignment_change` | T-HANDOFF-18 | T-SCHED-23 |
| `shift-handoffs: handoff_service.create_offer (H1)` | T-HANDOFF-11, T-HANDOFF-28 | T-SCHED-35 |
| `shift-handoffs: handoff_service.lock_active_offer_for_slot` | T-HANDOFF-17 | T-SCHED-23 |
| `shift-handoffs: handoff_service.settle_offers` | T-HANDOFF-08 | T-SCHED-23 |
| `weekly-schedule: S10 route` | T-SCHED-40 | T-RULE-41, T-RULE-42 |
| `weekly-schedule: ShiftSlot and WeeklySchedule ORM models and shift_slot_repository read methods` | T-SCHED-01, T-SCHED-07 | T-RULE-13, T-RULE-14, T-RULE-17 |

Stub-replacement tasks (they swap the stub for the real hook and re-run the callers' tests): `T-HANDOFF-19` (shift-handoffs hooks for weekly-schedule), `T-OVER-16` (override service), `T-AUDIT-18` and `T-AUDIT-19` (`AuditWriter`), `T-HOL-17` (`HolidayService`).

## 4. Waves

24 waves. The number is the length of the longest dependency chain (section 5), not a number of days: with parallel work, a wave holds several pull requests at once.

| Wave | Tasks | Task IDs by spec |
| --- | --- | --- |
| 1 | 5 | **PLAT** 1, 2; **RULE** 4; **AUDIT** 6; **HOL** 36 |
| 2 | 10 | **PLAT** 3, 4, 6, 7, 8, 10, 12, 13, 36, 37 |
| 3 | 20 | **PLAT** 5, 9, 11, 16, 20, 38, 39, 40, 54; **RULE** 3, 16; **AUTH** 7; **SCHED** 2, 5; **HANDOFF** 2; **OVER** 8; **AUDIT** 3, 8; **HOL** 2; **REPORT** 1 |
| 4 | 23 | **PLAT** 14, 17, 21, 22, 24; **RULE** 5, 15; **AUTH** 3, 26, 28; **SCHED** 3; **HANDOFF** 3, 4; **OVER** 1; **AUDIT** 4, 5, 9, 23; **HOL** 3, 4, 5; **REPORT** 2, 11 |
| 5 | 19 | **PLAT** 15, 18, 25, 41; **RULE** 6, 7, 8; **AUTH** 4, 5, 6, 27, 29, 30; **SCHED** 4; **OVER** 2, 3, 10; **REPORT** 3, 12 |
| 6 | 10 | **PLAT** 19, 26, 31; **RULE** 9; **AUTH** 31; **OVER** 4; **AUDIT** 10; **REPORT** 4, 5, 6 |
| 7 | 12 | **PLAT** 23, 27, 33; **RULE** 10, 11; **OVER** 5, 6, 9, 13; **AUDIT** 11, 14; **REPORT** 7 |
| 8 | 4 | **PLAT** 28, 43; **OVER** 11; **REPORT** 8 |
| 9 | 7 | **PLAT** 29, 30, 32, 34, 42; **OVER** 7; **AUDIT** 1 |
| 10 | 13 | **PLAT** 35, 44, 47, 50, 52; **RULE** 2; **AUTH** 1, 25; **OVER** 12; **AUDIT** 2, 7, 12; **HOL** 1 |
| 11 | 18 | **PLAT** 45, 46, 48, 49, 51, 53; **RULE** 1, 12; **AUTH** 2, 8; **SCHED** 1; **AUDIT** 13, 15, 32; **HOL** 6, 8, 11, 24 |
| 12 | 15 | **RULE** 19; **AUTH** 9; **SCHED** 6, 7, 9, 10; **HANDOFF** 1; **OVER** 14; **AUDIT** 16, 17; **HOL** 7, 9, 10, 12; **REPORT** 9 |
| 13 | 14 | **RULE** 13, 14, 25, 28; **AUTH** 10; **SCHED** 8, 11, 12, 30; **HANDOFF** 5; **OVER** 15; **HOL** 13, 25; **REPORT** 10 |
| 14 | 18 | **RULE** 17, 21, 23, 34; **AUTH** 11, 12, 13, 14; **SCHED** 13, 15, 27, 31, 45; **HANDOFF** 6, 7; **HOL** 14, 26; **REPORT** 13 |
| 15 | 26 | **RULE** 18, 22, 24, 29, 31; **AUTH** 15, 16; **SCHED** 14, 16, 20, 24, 26, 46, 50, 51; **HANDOFF** 8, 17, 18, 36; **HOL** 15, 27, 35; **REPORT** 14, 15, 16, 17 |
| 16 | 27 | **RULE** 20, 26, 27, 30, 32, 37; **AUTH** 17; **SCHED** 17, 18, 21, 25, 28, 36; **HANDOFF** 9, 10, 11, 37, 38, 39; **HOL** 16, 18, 28, 37; **REPORT** 18, 22, 23, 24 |
| 17 | 30 | **RULE** 33, 35; **AUTH** 18, 19, 21; **SCHED** 19, 22, 23, 29, 32, 34, 40, 41, 52; **HANDOFF** 12, 13, 15, 16, 20, 21, 41; **AUDIT** 18, 24; **HOL** 19, 29, 30, 31, 32; **REPORT** 25, 27 |
| 18 | 28 | **RULE** 36, 38, 39, 41, 42; **AUTH** 20, 22, 23, 24, 32, 33; **SCHED** 33, 37, 39, 42, 47, 54; **HANDOFF** 14, 22, 25, 26, 28, 42; **AUDIT** 19, 25; **HOL** 20; **REPORT** 26, 28 |
| 19 | 18 | **RULE** 40; **SCHED** 35, 38, 55, 56; **HANDOFF** 23, 27, 29, 31, 32, 33; **AUDIT** 26, 27, 34; **HOL** 34, 38; **REPORT** 19, 29 |
| 20 | 11 | **SCHED** 43; **HANDOFF** 19, 30, 44; **OVER** 16, 31; **AUDIT** 28, 35; **HOL** 39; **REPORT** 20, 21 |
| 21 | 19 | **SCHED** 44; **HANDOFF** 24, 34, 35, 43; **OVER** 17, 18, 19, 20, 21, 23, 24, 26, 32; **AUDIT** 20, 29, 36, 38; **HOL** 17 |
| 22 | 18 | **SCHED** 48; **HANDOFF** 40; **OVER** 22, 25, 27, 28, 29, 33; **AUDIT** 21, 22, 30, 31, 33, 37; **HOL** 21, 22, 23, 33 |
| 23 | 7 | **SCHED** 49, 57; **HANDOFF** 45; **OVER** 30, 35, 37; **AUDIT** 39 |
| 24 | 3 | **SCHED** 53; **OVER** 34, 36 |

In the table a number stands for the task of that prefix, for example **SCHED** 1, 2 = `T-SCHED-01`, `T-SCHED-02`.

## 5. Critical path

The longest chain has 24 tasks. A delay on any of them delays the last wave.

| Wave | Task | Title |
| --- | --- | --- |
| 1 | `T-PLAT-01` | Backend project skeleton with uv |
| 2 | `T-PLAT-03` | Repository hygiene for secrets |
| 3 | `T-PLAT-11` | Settings with startup guards |
| 4 | `T-PLAT-24` | Alembic setup, declarative base and grant helper |
| 5 | `T-PLAT-25` | Migration: identity and rule tables |
| 6 | `T-PLAT-26` | Migration: schedule tables |
| 7 | `T-PLAT-27` | Migration: handoff offers and publication override employees |
| 8 | `T-PLAT-28` | Migration: holiday and audit tables |
| 9 | `T-PLAT-42` | Integration database fixture and test factories |
| 10 | `T-AUTH-01` | User ORM model |
| 11 | `T-SCHED-01` | ORM models `WeeklySchedule`, `ShiftSlot` and `AvailabilitySubmission` |
| 12 | `T-SCHED-07` | `shift_slot_repository` read methods |
| 13 | `T-RULE-13` | `job_role_repository` |
| 14 | `T-RULE-21` | `job_role_service`: list, create, rename, reactivate |
| 15 | `T-RULE-22` | `job_role_service`: deactivation guard and `lock_active_for_slot` |
| 16 | `T-RULE-30` | Routes R6 and R7: deactivate and reactivate |
| 17 | `T-RULE-35` | SCR-27 `/staff/job-roles` |
| 18 | `T-RULE-36` | SCR-28 `/staff/employees` and `QualificationDialog` |
| 19 | `T-SCHED-56` | Shared component `ViolationList` |
| 20 | `T-OVER-31` | `OverrideDialog`: structure, rule list, Confirmation and Justification |
| 21 | `T-OVER-32` | `OverrideDialog`: submit, mismatch, validation error, conflict, success |
| 22 | `T-SCHED-48` | SCR-21: Employee picker, findings panel and Availability Warnings |
| 23 | `T-SCHED-49` | SCR-21: lifecycle buttons, publication and Staffing Gaps panel |
| 24 | `T-SCHED-53` | Playwright: Shift Manager journey |

## 6. Dependencies between specs

Number of dependency links from tasks of the row spec to tasks of the column spec.

| From \ To | PLAT | RULE | AUTH | SCHED | HANDOFF | OVER | AUDIT | HOL | REPORT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **PLAT** |  |  |  |  |  |  |  |  |  |
| **RULE** | 52 |  | 11 | 8 |  |  | 1 | 1 |  |
| **AUTH** | 53 |  |  |  |  |  |  |  |  |
| **SCHED** | 57 | 16 | 7 |  | 5 | 11 | 2 | 8 |  |
| **HANDOFF** | 32 | 2 | 2 | 19 |  | 7 | 5 | 3 |  |
| **OVER** | 29 | 2 | 1 | 17 | 11 |  | 2 |  | 1 |
| **AUDIT** | 26 | 3 | 4 | 7 | 12 | 4 |  |  |  |
| **HOL** | 55 | 9 |  | 23 | 7 |  |  |  |  |
| **REPORT** | 25 | 1 | 2 | 5 | 2 | 2 |  | 2 |  |

## 7. Checks run on this plan

- Every one of the 375 task IDs appears in exactly one wave.
- Every task ID named in a `Depends on` line exists.
- The graph has no cycle. The first run found one (`T-SCHED-48` ↔ `T-OVER-31` through `ViolationList` and `OverrideDialog`); it was fixed by the new task `T-SCHED-56` (weekly-schedule tasks v1.5, ai-review-log #47).
- Every active acceptance criterion of the nine `requirements.md` files is in at least one `_Requirements_` tag (ai-review-log #46). The superseded `REQ-AUTH-01.3` has no task.
- In this phase no task is started in Kiro ("Start task" is not pressed before the Design milestone is submitted).
