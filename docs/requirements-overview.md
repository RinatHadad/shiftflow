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

## Traceability

The table below is the traceability backbone. The Design, Tasks and Tests columns are filled in the Design (21 Dec 2026) and Beta (4 Jan 2027) milestones; `spec-conventions.md` requires every component, task and test to name the IDs it covers.

| Requirement group | Key IDs | Design | Tasks | Tests |
| --- | --- | --- | --- | --- |
| Scheduling rules R1-R4 | REQ-RULE-01 to REQ-RULE-06 | | | |
| Job Roles and Scheduling Policy | REQ-RULE-07 to REQ-RULE-12 | | | |
| Schedule lifecycle and slots | REQ-SCHED-01 to REQ-SCHED-06 | | | |
| Availability | REQ-SCHED-07, REQ-SCHED-08, REQ-SCHED-12, REQ-SCHED-17 | | | |
| Assignments and publication | REQ-SCHED-09 to REQ-SCHED-11 | | | |
| Staffing gaps, visibility, audit, errors | REQ-SCHED-13 to REQ-SCHED-16 | | | |
| Authentication, sessions, CSRF | REQ-AUTH-01 to REQ-AUTH-10 | | | |
| Role-based access and check order | REQ-AUTH-11, REQ-AUTH-12 | | | |
| Handoff offers and claims | REQ-HANDOFF-01 to REQ-HANDOFF-06 | | | |
| Handoff approval, rejection, endings | REQ-HANDOFF-07 to REQ-HANDOFF-22 | | | |
| Emergency Override | REQ-OVER-01 to REQ-OVER-14 | | | |
| Audit Log | REQ-AUDIT-01 to REQ-AUDIT-12 | | | |
| Public holidays and MCP tools | REQ-HOL-01 to REQ-HOL-14 | | | |
| Hours and compliance summary | REQ-REPORT-01 to REQ-REPORT-11 | | | |
| Security and privacy | NFR-SEC-01 to NFR-SEC-04, NFR-PRIV-01 to NFR-PRIV-06 | | | |
| Concurrency and reliability | NFR-CONC-01, NFR-CONC-02, NFR-REL-01 to NFR-REL-04 | | | |
| Audit, performance, accessibility | NFR-AUD-01 to NFR-AUD-03, NFR-PERF-01, NFR-ACC-01 to NFR-ACC-03 | | | |
