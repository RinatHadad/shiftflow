# Requirements Overview - ShiftFlow

Index of the feature specifications, first written for the Requirements milestone (tag `m-requirements`) and extended with designs and tasks for the Design milestone (tag `m-design`). Each spec lives in `.kiro/specs/<name>/requirements.md`, follows `.kiro/steering/spec-conventions.md` (EARS, `REQ-<PREFIX>-NN.M` IDs, priorities, acceptance criteria, boundary tables, Out of Scope, versioning) and references steering instead of restating it.

## Specifications

| # | Spec | Prefix | Version | Requirements | Acceptance criteria | Review log |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [rule-engine](../.kiro/specs/rule-engine/requirements.md) | `RULE` | 1.4 | 12 | 84 | #13, #14, #27 |
| 2 | [weekly-schedule](../.kiro/specs/weekly-schedule/requirements.md) | `SCHED` | 1.3 | 17 | 137 | #15 |
| 3 | [auth-and-roles](../.kiro/specs/auth-and-roles/requirements.md) | `AUTH` | 1.1 | 13 | 89 | #16 |
| 4 | [shift-handoffs](../.kiro/specs/shift-handoffs/requirements.md) | `HANDOFF` | 1.3 | 22 | 120 | #17 |
| 5 | [emergency-override](../.kiro/specs/emergency-override/requirements.md) | `OVER` | 1.3 | 14 | 87 | #18, #26 |
| 6 | [audit-log](../.kiro/specs/audit-log/requirements.md) | `AUDIT` | 1.2 | 12 | 91 | #19, #21, #33 |
| 7 | [public-holidays](../.kiro/specs/public-holidays/requirements.md) | `HOL` | 1.2 | 14 | 117 | #20 |
| 8 | [hours-summary](../.kiro/specs/hours-summary/requirements.md) | `REPORT` | 1.2 | 11 | 70 | #22 |
| 9 | [platform](../.kiro/specs/platform/requirements.md) (non-functional) | `NFR-SEC`, `NFR-PRIV`, `NFR-CONC`, `NFR-REL`, `NFR-AUD`, `NFR-PERF`, `NFR-ACC` | 1.1 | 23 | 89 | #23 |
| | **Total** | | | **138** | **884** | |

"Review log" points to rows of [`ai-review-log.md`](ai-review-log.md). The prompts that produced and corrected each spec are in [`prompts/requirements-prompts.md`](prompts/requirements-prompts.md).

## How the specs fit together

- **One rule, one place.** A rule is specified once and referenced elsewhere by ID. Rule validation (R1-R4, violation format) is owned by `rule-engine`; every other spec cites `REQ-RULE-*`. Cross-cutting decisions (error codes, check order, audit atomicity, visibility matrix) live in steering, not in a spec.
- **Order of writing.** rule-engine, weekly-schedule, auth-and-roles, shift-handoffs, emergency-override, audit-log, public-holidays, hours-summary, platform. Each spec references only specs written before it; weekly-schedule and shift-handoffs were updated to v1.2 once emergency-override existed.
- **Non-functional requirements.** Each `NFR-*` lists the `REQ-*` IDs that implement it ("Implemented by") and how it is verified (automated test, audit tool run, or a Verification Record in `docs/verification/`).
- **Open questions.** The [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md) covers R2 and R3. Each feature lists any boundary cases that still need review.

## Designs (Design milestone and local Beta)

See the [Beta verification record](verification/m-beta.md) for the current test coverage, remaining work and pending reviews. The Design tag is unchanged.

Every spec has a `design.md` next to its `requirements.md`. `platform/design.md` is the architecture baseline; each feature design cites it by section number and does not repeat it. All nine were cross-checked together on 13 Dec 2026 (ai-review-log #36): every requirement has a design section, every hook called by one design is defined with the same signature in the design that owns it, and no open question is left undecided (only items deferred to the Skill milestone, the MCP spike R-03 and the first recorded Hebcal response). Architecture decisions are in [`decisions/`](decisions/) (ADR-001 to ADR-009), diagrams in [`diagrams/`](diagrams/), and the prompts in [`prompts/design-prompts.md`](prompts/design-prompts.md).

| Spec | Design version | Lines | Review log |
| --- | --- | --- | --- |
| [platform](../.kiro/specs/platform/design.md) | 1.13 | 1,497 | #25, #27 to #37 |
| [rule-engine](../.kiro/specs/rule-engine/design.md) | 1.4 | 551 | #27, #38 |
| [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) | 1.2 | 512 | #28, #39 |
| [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) | 1.9 | 666 | #29, #40, #41, #49 |
| [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) | 1.7 | 662 | #30, #31, #40, #41 |
| [emergency-override](../.kiro/specs/emergency-override/design.md) | 1.5 | 552 | #32, #48 |
| [audit-log](../.kiro/specs/audit-log/design.md) | 1.2 | 534 | #33 |
| [public-holidays](../.kiro/specs/public-holidays/design.md) | 1.4 | 614 | #34 |
| [hours-summary](../.kiro/specs/hours-summary/design.md) | 1.2 | 524 | #35 |

## Tasks (Design milestone and local Beta)

Every spec has a `tasks.md` (Kiro Spec mode, prompt 10 in [`prompts/design-prompts.md`](prompts/design-prompts.md)). Each sub-task has a stable ID `T-<PREFIX>-NN` (the key of its Jira ticket), the design section it implements, its dependencies, the tests that finish it (named with the REQ IDs they verify) and a `_Requirements_` tag. A script checked that every active acceptance criterion of the nine `requirements.md` files is in at least one tag (ai-review-log #46; the superseded REQ-AUTH-01.3 has no task). The order across specs, the 24 waves and the critical path are in [`task-plan.md`](task-plan.md).

| Spec | Tasks version | Sub-tasks | IDs | Review log |
| --- | --- | --- | --- | --- |
| [platform](../.kiro/specs/platform/tasks.md) | 1.6 | 54 | `T-PLAT-01` to `T-PLAT-54` | #37 |
| [rule-engine](../.kiro/specs/rule-engine/tasks.md) | 1.3 | 42 | `T-RULE-01` to `T-RULE-42` | #38 |
| [auth-and-roles](../.kiro/specs/auth-and-roles/tasks.md) | 1.1 | 33 | `T-AUTH-01` to `T-AUTH-33` | #39 |
| [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md) | 1.7 | 57 | `T-SCHED-01` to `T-SCHED-57` | #40, #41, #44, #46, #47, #49 |
| [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md) | 1.5 | 45 | `T-HANDOFF-01` to `T-HANDOFF-45` | #41, #44, #46, #47 |
| [emergency-override](../.kiro/specs/emergency-override/tasks.md) | 1.3 | 37 | `T-OVER-01` to `T-OVER-37` | #42, #46, #47 |
| [audit-log](../.kiro/specs/audit-log/tasks.md) | 1.0 | 39 | `T-AUDIT-01` to `T-AUDIT-39` | #43 |
| [public-holidays](../.kiro/specs/public-holidays/tasks.md) | 1.2 | 39 | `T-HOL-01` to `T-HOL-39` | #44 |
| [hours-summary](../.kiro/specs/hours-summary/tasks.md) | 1.2 | 29 | `T-REPORT-01` to `T-REPORT-29` | #45 |
| **Total** | | **375** | | |

## Traceability

These 17 groups link the design, task counts and tests for the Beta. Each test link identifies a verified example. Coverage is partial across the 375-task plan. Each spec’s tasks file lists individual criteria, and the [verification record](verification/m-beta.md) describes what ran and what remains.

| Requirement group | Key IDs | Design | Tasks | Tests |
| --- | --- | --- | --- | --- |
| Scheduling rules R1-R4 | REQ-RULE-01 to REQ-RULE-06 | [rule-engine](../.kiro/specs/rule-engine/design.md) 3.1 to 3.6, Validation Scopes | 15 sub-tasks in [rule-engine](../.kiro/specs/rule-engine/tasks.md) | [R1–R4 boundaries](../backend/tests/unit/test_acceptance.py) and [seconds before rounding](../backend/tests/unit/test_rules.py) |
| Job Roles and Scheduling Policy | REQ-RULE-07 to REQ-RULE-12 | [rule-engine](../.kiro/specs/rule-engine/design.md) Scheduling Policy, 6.1 to 6.3, 7, 9.1 to 9.4 | 31 sub-tasks in [rule-engine](../.kiro/specs/rule-engine/tasks.md) | [Policy bounds](../backend/tests/unit/test_acceptance.py), [HR edit and restore](../frontend/e2e/keyboard.spec.ts), [role edits and read-only access](../frontend/e2e/roles.spec.ts) and [future-shift guard](../frontend/tests/screens.test.tsx). |
| Schedule lifecycle and slots | REQ-SCHED-01 to REQ-SCHED-06 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 3, 4, 11.2 | 38 sub-tasks in [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md) | [Create, open and publish](../backend/tests/integration/test_beta.py), [Saturday and year rollover](../frontend/tests/demo-week.test.ts) |
| Availability | REQ-SCHED-07, REQ-SCHED-08, REQ-SCHED-12, REQ-SCHED-17 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 5.3, 7, 10 | 20 sub-tasks in [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md) | [Current qualifications, inactive users and missing responses](../backend/tests/integration/test_schedule_review.py), [employee submission](../frontend/e2e/beta.spec.ts), [draft, closed window and inactive accounts](../frontend/tests/screens.test.tsx) |
| Assignments and publication | REQ-SCHED-09 to REQ-SCHED-11 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 5, 6 | 32 sub-tasks in [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md) | [Block, correct and publish](../backend/tests/integration/test_beta.py), [publication under load](../backend/tests/perf/test_reference_http.py) |
| Staffing gaps, visibility, audit, errors | REQ-SCHED-13 to REQ-SCHED-16 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 8, 9, 6.2, 10, 11 | 29 sub-tasks in [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md) | [Gap eligibility across lifecycle states](../backend/tests/integration/test_schedule_review.py), [draft denial](../backend/tests/integration/test_beta.py) |
| Authentication, sessions, CSRF | REQ-AUTH-01 to REQ-AUTH-10 | [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) 2 to 6, 7.1; platform 3.4 | 30 sub-tasks in [auth-and-roles](../.kiro/specs/auth-and-roles/tasks.md) | [Anonymous, login, CSRF and logout](../backend/tests/integration/test_beta.py). Full expiry and lockout tests remain open. |
| Role-based access and check order | REQ-AUTH-11, REQ-AUTH-12 | [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) 2.7, 5; platform 3.1, 3.2, 6.5 | 8 sub-tasks in [auth-and-roles](../.kiro/specs/auth-and-roles/tasks.md) | [Employee denials](../backend/tests/integration/test_beta.py), [read-only HR view](../frontend/e2e/beta.spec.ts). [Audit check order](../backend/tests/integration/test_audit_entry.py) covers U2–U5. The full matrix remains open. |
| Handoff offers and claims | REQ-HANDOFF-01 to REQ-HANDOFF-06 | [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) 4, 8, 9 | 23 sub-tasks in [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md) | [Offer privacy, duplicate prevention and competing claims](../backend/tests/integration/test_beta.py), [open offers and conflict refresh](../frontend/tests/screens.test.tsx) |
| Handoff approval, rejection, endings | REQ-HANDOFF-07 to REQ-HANDOFF-22 | [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) 3, 5 to 7, 10, 11 | 43 sub-tasks in [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md) | [Approval, ownership transfer and repeat approval](../backend/tests/integration/test_beta.py). Rejection and expiry coverage pending. |
| Emergency Override | REQ-OVER-01 to REQ-OVER-14 | [emergency-override](../.kiro/specs/emergency-override/design.md) 3 to 6, 8 | 37 sub-tasks in [emergency-override](../.kiro/specs/emergency-override/tasks.md) | [Assignment, publication, handoff and denial](../backend/tests/integration/test_schedule_review.py), [keyboard confirmation](../frontend/e2e/keyboard.spec.ts) |
| Audit Log | REQ-AUDIT-01 to REQ-AUDIT-12 | [audit-log](../.kiro/specs/audit-log/design.md) 3 to 6, 8 | 39 sub-tasks in [audit-log](../.kiro/specs/audit-log/tasks.md) | [Participant IDs and event fields](../backend/tests/integration/test_schedule_review.py), [role denial and update grant](../backend/tests/integration/test_beta.py), [route inventory, authentication, CSRF and unchanged entries](../backend/tests/integration/test_audit_entry.py) |
| Public holidays and MCP tools | REQ-HOL-01 to REQ-HOL-14 | [public-holidays](../.kiro/specs/public-holidays/design.md) 3 to 7, 10 | 39 sub-tasks in [public-holidays](../.kiro/specs/public-holidays/tasks.md) | [Live diagnostic and calendar probe](../scripts/check-mcp.py). Provider failure cases remain open. |
| Hours and compliance summary | REQ-REPORT-01 to REQ-REPORT-11 | [hours-summary](../.kiro/specs/hours-summary/design.md) 3 to 7, 9 | 29 sub-tasks in [hours-summary](../.kiro/specs/hours-summary/tasks.md) | [Hours after handoff](../frontend/e2e/beta.spec.ts) and [override flag](../frontend/e2e/keyboard.spec.ts). Wider historical cases pending. |
| Security and privacy | NFR-SEC-01 to NFR-SEC-04, NFR-PRIV-01 to NFR-PRIV-06 | [platform](../.kiro/specs/platform/design.md) 10.1 (3.4 to 3.8, 5.5, 5.6, 5.7) | 70 sub-tasks in [platform](../.kiro/specs/platform/tasks.md), [rule-engine](../.kiro/specs/rule-engine/tasks.md), [auth-and-roles](../.kiro/specs/auth-and-roles/tasks.md), [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md), [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md), [emergency-override](../.kiro/specs/emergency-override/tasks.md), [audit-log](../.kiro/specs/audit-log/tasks.md), [public-holidays](../.kiro/specs/public-holidays/tasks.md), [hours-summary](../.kiro/specs/hours-summary/tasks.md) | [Privacy notice](../frontend/e2e/beta.spec.ts), [access restrictions](../backend/tests/integration/test_beta.py), [seed checks](../backend/tests/unit/test_reference_dataset.py) and [scans](verification/m-beta.md) |
| Concurrency and reliability | NFR-CONC-01, NFR-CONC-02, NFR-REL-01 to NFR-REL-04 | [platform](../.kiro/specs/platform/design.md) 10.1 (4.1 to 4.5, 7.4, 9, 13.3) | 57 sub-tasks in [platform](../.kiro/specs/platform/tasks.md), [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md), [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md), [emergency-override](../.kiro/specs/emergency-override/tasks.md), [public-holidays](../.kiro/specs/public-holidays/tasks.md), [hours-summary](../.kiro/specs/hours-summary/tasks.md) | [Two claimants, one winner](../backend/tests/integration/test_beta.py), [startup record](verification/m-beta.md). Four-worker and offline gates pending. |
| Audit, performance, accessibility | NFR-AUD-01 to NFR-AUD-03, NFR-PERF-01, NFR-ACC-01 to NFR-ACC-03 | [platform](../.kiro/specs/platform/design.md) 10.1 (4.1, 6.4, 8.6, 10.2) | 72 sub-tasks in [platform](../.kiro/specs/platform/tasks.md), [rule-engine](../.kiro/specs/rule-engine/tasks.md), [weekly-schedule](../.kiro/specs/weekly-schedule/tasks.md), [shift-handoffs](../.kiro/specs/shift-handoffs/tasks.md), [emergency-override](../.kiro/specs/emergency-override/tasks.md), [audit-log](../.kiro/specs/audit-log/tasks.md), [public-holidays](../.kiro/specs/public-holidays/tasks.md), [hours-summary](../.kiro/specs/hours-summary/tasks.md) | [Override audit](../backend/tests/integration/test_schedule_review.py), [HTTP timings](../backend/tests/perf/test_reference_http.py), [keyboard, labels and outlines](../frontend/e2e/keyboard.spec.ts). Manual checks pending. |
