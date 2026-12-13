# Requirements Overview - ShiftFlow

Index of the feature specifications for the Requirements milestone (tag `m-requirements`). Each spec lives in `.kiro/specs/<name>/requirements.md`, follows `.kiro/steering/spec-conventions.md` (EARS, `REQ-<PREFIX>-NN.M` IDs, priorities, acceptance criteria, boundary tables, Out of Scope, versioning) and references steering instead of restating it.

## Specifications

| # | Spec | Prefix | Version | Requirements | Acceptance criteria | Review log |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [rule-engine](../.kiro/specs/rule-engine/requirements.md) | `RULE` | 1.2 | 12 | 84 | #13, #14, #27 |
| 2 | [weekly-schedule](../.kiro/specs/weekly-schedule/requirements.md) | `SCHED` | 1.2 | 17 | 137 | #15 |
| 3 | [auth-and-roles](../.kiro/specs/auth-and-roles/requirements.md) | `AUTH` | 1.1 | 13 | 89 | #16 |
| 4 | [shift-handoffs](../.kiro/specs/shift-handoffs/requirements.md) | `HANDOFF` | 1.2 | 22 | 120 | #17 |
| 5 | [emergency-override](../.kiro/specs/emergency-override/requirements.md) | `OVER` | 1.2 | 14 | 87 | #18, #26 |
| 6 | [audit-log](../.kiro/specs/audit-log/requirements.md) | `AUDIT` | 1.2 | 12 | 91 | #19, #21, #33 |
| 7 | [public-holidays](../.kiro/specs/public-holidays/requirements.md) | `HOL` | 1.1 | 14 | 117 | #20 |
| 8 | [hours-summary](../.kiro/specs/hours-summary/requirements.md) | `REPORT` | 1.1 | 11 | 70 | #22 |
| 9 | [platform](../.kiro/specs/platform/requirements.md) (non-functional) | `NFR-SEC`, `NFR-PRIV`, `NFR-CONC`, `NFR-REL`, `NFR-AUD`, `NFR-PERF`, `NFR-ACC` | 1.1 | 23 | 89 | #23 |
| | **Total** | | | **138** | **884** | |

"Review log" points to rows of [`ai-review-log.md`](ai-review-log.md). The prompts that produced and corrected each spec are in [`prompts/requirements-prompts.md`](prompts/requirements-prompts.md).

## How the specs fit together

- **One rule, one place.** A rule is specified once and referenced elsewhere by ID. Rule validation (R1-R4, violation format) is owned by `rule-engine`; every other spec cites `REQ-RULE-*`. Cross-cutting decisions (error codes, check order, audit atomicity, visibility matrix) live in steering, not in a spec.
- **Order of writing.** rule-engine, weekly-schedule, auth-and-roles, shift-handoffs, emergency-override, audit-log, public-holidays, hours-summary, platform. Each spec references only specs written before it; weekly-schedule and shift-handoffs were updated to v1.2 once emergency-override existed.
- **Non-functional requirements.** Each `NFR-*` lists the `REQ-*` IDs that implement it ("Implemented by") and how it is verified (automated test, audit tool run, or a Verification Record in `docs/verification/`).
- **Open questions.** Every remaining open question is explicitly deferred to `design.md` or to the Skill milestone; none is undecided.

## Designs (Design milestone)

Every spec has a `design.md` next to its `requirements.md`. `platform/design.md` is the architecture baseline; each feature design cites it by section number and does not repeat it. All nine were cross-checked together on 13 Dec 2026 (ai-review-log #36): every requirement has a design section, every hook called by one design is defined with the same signature in the design that owns it, and no open question is left undecided (only items deferred to the Skill milestone, the MCP spike R-03 and the first recorded Hebcal response). Architecture decisions are in [`decisions/`](decisions/) (ADR-001 to ADR-009), diagrams in [`diagrams/`](diagrams/), and the prompts in [`prompts/design-prompts.md`](prompts/design-prompts.md).

| Spec | Design version | Lines | Review log |
| --- | --- | --- | --- |
| [platform](../.kiro/specs/platform/design.md) | 1.9 | 1,489 | #25, #27 to #36 |
| [rule-engine](../.kiro/specs/rule-engine/design.md) | 1.3 | 550 | #27 |
| [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) | 1.2 | 512 | #28 |
| [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) | 1.5 | 660 | #29 |
| [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) | 1.4 | 659 | #30, #31 |
| [emergency-override](../.kiro/specs/emergency-override/design.md) | 1.3 | 550 | #32 |
| [audit-log](../.kiro/specs/audit-log/design.md) | 1.2 | 534 | #33 |
| [public-holidays](../.kiro/specs/public-holidays/design.md) | 1.3 | 613 | #34 |
| [hours-summary](../.kiro/specs/hours-summary/design.md) | 1.1 | 523 | #35 |

## Traceability

The table below is the traceability backbone. The Design column was filled at the Design milestone (21 Dec 2026); the Tasks and Tests columns are filled at the Beta milestone (4 Jan 2027); `spec-conventions.md` requires every component, task and test to name the IDs it covers.

| Requirement group | Key IDs | Design | Tasks | Tests |
| --- | --- | --- | --- | --- |
| Scheduling rules R1-R4 | REQ-RULE-01 to REQ-RULE-06 | [rule-engine](../.kiro/specs/rule-engine/design.md) 3.1 to 3.6, Validation Scopes | | |
| Job Roles and Scheduling Policy | REQ-RULE-07 to REQ-RULE-12 | [rule-engine](../.kiro/specs/rule-engine/design.md) Scheduling Policy, 6.1 to 6.3, 7, 9.1 to 9.4 | | |
| Schedule lifecycle and slots | REQ-SCHED-01 to REQ-SCHED-06 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 3, 4, 11.2 | | |
| Availability | REQ-SCHED-07, REQ-SCHED-08, REQ-SCHED-12, REQ-SCHED-17 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 5.3, 7, 10 | | |
| Assignments and publication | REQ-SCHED-09 to REQ-SCHED-11 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 5, 6 | | |
| Staffing gaps, visibility, audit, errors | REQ-SCHED-13 to REQ-SCHED-16 | [weekly-schedule](../.kiro/specs/weekly-schedule/design.md) 8, 9, 6.2, 10, 11 | | |
| Authentication, sessions, CSRF | REQ-AUTH-01 to REQ-AUTH-10 | [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) 2 to 6, 7.1; platform 3.4 | | |
| Role-based access and check order | REQ-AUTH-11, REQ-AUTH-12 | [auth-and-roles](../.kiro/specs/auth-and-roles/design.md) 2.7, 5; platform 3.1, 3.2, 6.5 | | |
| Handoff offers and claims | REQ-HANDOFF-01 to REQ-HANDOFF-06 | [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) 4, 8, 9 | | |
| Handoff approval, rejection, endings | REQ-HANDOFF-07 to REQ-HANDOFF-22 | [shift-handoffs](../.kiro/specs/shift-handoffs/design.md) 3, 5 to 7, 10, 11 | | |
| Emergency Override | REQ-OVER-01 to REQ-OVER-14 | [emergency-override](../.kiro/specs/emergency-override/design.md) 3 to 6, 8 | | |
| Audit Log | REQ-AUDIT-01 to REQ-AUDIT-12 | [audit-log](../.kiro/specs/audit-log/design.md) 3 to 6, 8 | | |
| Public holidays and MCP tools | REQ-HOL-01 to REQ-HOL-14 | [public-holidays](../.kiro/specs/public-holidays/design.md) 3 to 7, 10 | | |
| Hours and compliance summary | REQ-REPORT-01 to REQ-REPORT-11 | [hours-summary](../.kiro/specs/hours-summary/design.md) 3 to 7, 9 | | |
| Security and privacy | NFR-SEC-01 to NFR-SEC-04, NFR-PRIV-01 to NFR-PRIV-06 | [platform](../.kiro/specs/platform/design.md) 10.1 (3.4 to 3.8, 5.5, 5.6, 5.7) | | |
| Concurrency and reliability | NFR-CONC-01, NFR-CONC-02, NFR-REL-01 to NFR-REL-04 | [platform](../.kiro/specs/platform/design.md) 10.1 (4.1 to 4.5, 7.4, 9, 13.3) | | |
| Audit, performance, accessibility | NFR-AUD-01 to NFR-AUD-03, NFR-PERF-01, NFR-ACC-01 to NFR-ACC-03 | [platform](../.kiro/specs/platform/design.md) 10.1 (4.1, 6.4, 8.6, 10.2) | | |
