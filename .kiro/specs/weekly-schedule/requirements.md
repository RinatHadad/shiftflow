Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-11 | Linked the Emergency Override references to REQ-OVER IDs; resolved Open Question 11 | The `emergency-override` spec now exists |
| 2026-12-11 | Resolved open questions with team decisions; added Shift Manager availability view; removed implementation details | Team review of v1.0 |
| 2026-12-11 | Initial version of the Weekly Schedule, Shift Slots and Availability requirements. | First requirements draft for the `SCHED` domain. |

# Requirements Document

## Introduction

This specification covers the `SCHED` domain defined in `spec-conventions.md`: creating Weekly Schedules, managing Shift Slots, the schedule lifecycle (`DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`), Employee availability, Shift Assignments by the Shift Manager, the Availability Warning, the Staffing Gaps view, schedule visibility per System Role, and the cap snapshot stored at publication.

Domain rules (work week, timezone, midnight-crossing shifts, Shift Slot invariants, lifecycle states, lock deadline, Staffing Gap definition, Availability Warning, enforcement per lifecycle stage, cap snapshot) are defined in `business-rules.md`. The visibility matrix is defined in `security-policies.md`. HTTP status codes and the "Rule violation details" format are defined in `structure.md`. This document references them and does not redefine them.

Two other specifications are referenced and not restated:

- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): evaluation of `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, the Violation fields and format, and the rules for Job Roles on Shift Slots (for example REQ-RULE-11.5 for deactivated Job Roles).
- `emergency-override` (`.kiro/specs/emergency-override/requirements.md`): approval, confirmation, justification, re-validation and audit of Emergency Overrides (REQ-OVER-01 to REQ-OVER-14).

The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) uses the same Rule, Case, Input and Expected columns as these tables. Review proposed cases against the approved criteria.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend.
- **Rule Engine**: The part of the ShiftFlow System that evaluates `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, as specified in `rule-engine`.
- **User**, **Job Role**, **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Staffing Gap**, **Availability Submission**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Lifecycle State**: One of `DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`, as defined in `business-rules.md`.
- **Work Week**: Sunday `00:00` through Saturday `23:59` in the business timezone, as defined in `business-rules.md`.
- **Lock Deadline**: The time defined in `business-rules.md` as the lock deadline of a Weekly Schedule (the lock offset hours of the Scheduling Policy before the Work Week starts).
- **Open Window Action**: The Shift Manager action that moves a Weekly Schedule from `DRAFT` to `OPEN_FOR_AVAILABILITY`.
- **Publish Action**: The Shift Manager action that moves a Weekly Schedule from `OPEN_FOR_AVAILABILITY` to `PUBLISHED`.
- **SYSTEM Transition**: A Lifecycle State change to `LOCKED` or `COMPLETED` that the ShiftFlow System evaluates on read or mutation and records with `actor: SYSTEM`, as defined in `business-rules.md`.
- **Availability Mark**: The value `AVAILABLE` or `UNAVAILABLE` that an Employee records for one Shift Slot.
- **Violation**: A finding of a rule code being broken, as defined in the glossary of `rule-engine`.
- **Validation Finding**: A Violation returned for a Shift Assignment saved in `DRAFT` or `OPEN_FOR_AVAILABILITY`, as defined in `business-rules.md` ("Enforcement by Lifecycle Stage").
- **Availability Warning**: The non-blocking warning defined in `business-rules.md` ("Availability Warning"), distinct from a Validation Finding.
- **Emergency Override**: As defined in `business-rules.md` and specified in `emergency-override`.
- **Qualification**: The association between an Employee and a Job Role the Employee holds, as defined in the glossary of `rule-engine`.
- **Held Job Role**: A Job Role linked to the Employee by a Qualification.

## Requirements

### REQ-SCHED-01: Weekly Schedule Creation
**Priority:** Must
**User Story:** As a Shift Manager, I want to create one Weekly Schedule per Work Week, so that I can plan the shifts of that week.

#### Acceptance Criteria
- **REQ-SCHED-01.1 (Event-Driven):** WHEN a Shift Manager submits a valid Work Week for which no Weekly Schedule exists, THE ShiftFlow System SHALL create a Weekly Schedule for that Work Week in the `DRAFT` state with zero Shift Slots.
- **REQ-SCHED-01.2 (Unwanted):** IF a Weekly Schedule already exists for the submitted Work Week in any Lifecycle State, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the existing Weekly Schedule unchanged.
- **REQ-SCHED-01.3 (Unwanted):** IF two Shift Managers submit creation requests for the same Work Week concurrently, THEN THE ShiftFlow System SHALL create exactly one Weekly Schedule and reject the other request with HTTP `409`.
- **REQ-SCHED-01.4 (Unwanted):** IF the Work Week in a creation request is missing or invalid, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and create no Weekly Schedule.
- **REQ-SCHED-01.5 (Unwanted):** IF an Employee or an HR Admin attempts to create a Weekly Schedule, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-01.6 (Ubiquitous):** THE ShiftFlow System SHALL identify the Work Week of a creation request by its start date, which must be a Sunday in the business timezone.
- **REQ-SCHED-01.7 (Unwanted):** IF the start date in a creation request is not a Sunday in the business timezone, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and create no Weekly Schedule.
- **REQ-SCHED-01.8 (Unwanted):** IF the Work Week in a creation request has already started, meaning its start (Sunday `00:00` in the business timezone) is not later than the current time, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and create no Weekly Schedule.
- **REQ-SCHED-01.9 (Event-Driven):** WHEN a Shift Manager submits a valid creation request and public holiday retrieval fails, THE ShiftFlow System SHALL create the Weekly Schedule as in REQ-SCHED-01.1, using the fallback defined in "Public Holiday Tagging & Fallback" in `business-rules.md`. Retrieval details belong to the `HOL` spec.

### REQ-SCHED-02: Shift Slot Management in DRAFT
**Priority:** Must
**User Story:** As a Shift Manager, I want to add, edit and delete Shift Slots while the schedule is a draft, so that I can define the shifts of the week.

#### Acceptance Criteria
- **REQ-SCHED-02.1 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` state, WHEN a Shift Manager adds a Shift Slot with a start time, an end time and a required Job Role that satisfy the Shift Slot invariants, THE ShiftFlow System SHALL save the Shift Slot in that Weekly Schedule.
- **REQ-SCHED-02.2 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` state, WHEN a Shift Manager edits a Shift Slot of that Weekly Schedule and the edited values satisfy the Shift Slot invariants, THE ShiftFlow System SHALL save the edited values.
- **REQ-SCHED-02.3 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` state, WHEN a Shift Manager deletes a Shift Slot of that Weekly Schedule, THE ShiftFlow System SHALL delete the Shift Slot.
- **REQ-SCHED-02.4 (Unwanted):** IF a Shift Manager adds, edits or deletes a Shift Slot of a Weekly Schedule that is not in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Slots of that Weekly Schedule unchanged.
- **REQ-SCHED-02.5 (Unwanted):** IF a request to add or edit a Shift Slot is missing the start time, the end time or the required Job Role, or contains an invalid value for one of them, THEN THE ShiftFlow System SHALL reject the request with HTTP `422`.
- **REQ-SCHED-02.6 (Unwanted):** IF a Shift Slot is added or edited to require a deactivated Job Role, THEN THE ShiftFlow System SHALL apply REQ-RULE-11.5 of `rule-engine` and reject the request with HTTP `409`.
- **REQ-SCHED-02.7 (Unwanted):** IF the target Weekly Schedule or Shift Slot of a Shift Slot request does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-02.8 (Unwanted):** IF an Employee or an HR Admin attempts to add, edit or delete a Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-02.9 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` state, WHEN a Shift Manager deletes a Shift Slot, THE ShiftFlow System SHALL also delete the Shift Assignment and the Availability Submissions of that Shift Slot.

### REQ-SCHED-03: Shift Slot Invariants and Week Membership
**Priority:** Must
**User Story:** As a Shift Manager, I want invalid Shift Slots rejected and midnight-crossing Shift Slots placed in the week where they start, so that hours and rules are counted in the right week.

#### Acceptance Criteria
- **REQ-SCHED-03.1 (Unwanted):** IF the end time of a Shift Slot is earlier than or equal to its start time, THEN THE ShiftFlow System SHALL reject the add or edit request with HTTP `422` and keep the Shift Slot unchanged.
- **REQ-SCHED-03.2 (Unwanted):** IF the duration of a Shift Slot is greater than 24 hours, THEN THE ShiftFlow System SHALL reject the add or edit request with HTTP `422` and keep the Shift Slot unchanged.
- **REQ-SCHED-03.3 (Event-Driven):** WHEN a Shift Slot has a duration of exactly 24 hours and its end time is later than its start time, THE ShiftFlow System SHALL accept it.
- **REQ-SCHED-03.4 (Ubiquitous):** THE ShiftFlow System SHALL keep at most one assigned Employee per Shift Slot.
- **REQ-SCHED-03.5 (Ubiquitous):** THE ShiftFlow System SHALL assign a Shift Slot that crosses midnight to the calendar day and the Weekly Schedule in which it starts, determined in the business timezone from `business-rules.md`.
- **REQ-SCHED-03.6 (Event-Driven):** WHEN a Shift Slot starts on Saturday and ends after Saturday `23:59`, THE ShiftFlow System SHALL keep it in the Weekly Schedule of its start day and show it on its start day.
- **REQ-SCHED-03.7 (Ubiquitous):** THE ShiftFlow System SHALL store Shift Slot start and end times in UTC.
- **REQ-SCHED-03.8 (Unwanted):** IF the start time of a Shift Slot is outside the Work Week of its Weekly Schedule, THEN THE ShiftFlow System SHALL reject the add or edit request with HTTP `422` and keep the Shift Slot unchanged.

**Boundary cases (business timezone `Asia/Jerusalem`):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Shift Slot invariant | End equals start | 08:00–08:00 | `422` |
| Shift Slot invariant | End before start | 08:00–07:59 same day | `422` |
| Shift Slot invariant | One minute | 08:00–08:01 | Accepted |
| Shift Slot invariant | Exactly 24 hours | 08:00 to 08:00 next day | Accepted |
| Shift Slot invariant | Just over 24 hours | 08:00 to 08:01 next day | `422` |
| Shift Slot invariant | Daylight-saving change day | 08:00 to 08:00 next day, where the day has a daylight-saving change; duration is measured as elapsed UTC time (`business-rules.md`), so it is 23 hours or 25 hours | 23 hours accepted; 25 hours `422` |
| Midnight crossing | Within a week | Tuesday 22:00 to Wednesday 06:00 | Belongs to Tuesday of that Weekly Schedule |
| Midnight crossing | Across the week boundary | Saturday 22:00 to Sunday 06:00 | Belongs to Saturday of the starting Weekly Schedule, not to the following Weekly Schedule |

### REQ-SCHED-04: Opening Availability and Publishing
**Priority:** Must
**User Story:** As a Shift Manager, I want to open the availability window and publish the schedule, so that Employees can submit availability and then see their shifts.

#### Acceptance Criteria
- **REQ-SCHED-04.1 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` state and has at least one Shift Slot, WHEN a Shift Manager performs the Open Window Action, THE ShiftFlow System SHALL change the Lifecycle State to `OPEN_FOR_AVAILABILITY`.
- **REQ-SCHED-04.2 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY` state and has at least one Shift Slot, WHEN a Shift Manager performs the Publish Action and the publication is not blocked under REQ-SCHED-10, THE ShiftFlow System SHALL change the Lifecycle State to `PUBLISHED`.
- **REQ-SCHED-04.3 (Unwanted):** IF a Shift Manager performs the Open Window Action on a Weekly Schedule with zero Shift Slots, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and keep the Lifecycle State unchanged.
- **REQ-SCHED-04.4 (Unwanted):** IF a Shift Manager performs the Publish Action on a Weekly Schedule with zero Shift Slots, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and keep the Lifecycle State unchanged.
- **REQ-SCHED-04.5 (Unwanted):** IF a Shift Manager performs the Open Window Action on a Weekly Schedule that is not in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Lifecycle State unchanged.
- **REQ-SCHED-04.6 (Unwanted):** IF a Shift Manager performs the Publish Action on a Weekly Schedule that is not in the `OPEN_FOR_AVAILABILITY` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Lifecycle State unchanged.
- **REQ-SCHED-04.7 (Unwanted):** IF an Employee or an HR Admin performs the Open Window Action or the Publish Action, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-04.8 (Ubiquitous):** THE ShiftFlow System SHALL change the Lifecycle State of a Weekly Schedule only along the transitions of the state diagram in `business-rules.md`.

### REQ-SCHED-05: Time-Based Transitions (LOCKED and COMPLETED)
**Priority:** Must
**User Story:** As a Shift Manager, I want schedules to lock and complete on time without a background job, so that late changes are controlled and finished weeks become read-only.

#### Acceptance Criteria
- **REQ-SCHED-05.1 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, WHEN the Weekly Schedule is read or mutated and the current time has reached the Lock Deadline, THE ShiftFlow System SHALL change the Lifecycle State to `LOCKED` as a SYSTEM Transition before processing the read or mutation.
- **REQ-SCHED-05.2 (Event-Driven):** WHEN a Weekly Schedule is published after its Lock Deadline, THE ShiftFlow System SHALL complete the publication in the `PUBLISHED` state and apply REQ-SCHED-05.1 at the next read or mutation of that Weekly Schedule.
- **REQ-SCHED-05.3 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` state, WHEN the Weekly Schedule is read or mutated, the current time is later than the end of the Work Week and the end time of every Shift Slot of the Weekly Schedule has passed, THE ShiftFlow System SHALL change the Lifecycle State to `COMPLETED` as a SYSTEM Transition before processing the read or mutation.
- **REQ-SCHED-05.4 (Event-Driven):** WHEN a Weekly Schedule in the `PUBLISHED` state is read or mutated and the conditions of both REQ-SCHED-05.1 and REQ-SCHED-05.3 hold, THE ShiftFlow System SHALL record the change to `LOCKED` and then the change to `COMPLETED` as two separate SYSTEM Transitions.
- **REQ-SCHED-05.5 (Unwanted):** IF a Weekly Schedule has a Shift Slot that crosses midnight at the end of the Work Week and that Shift Slot has not yet ended, THEN THE ShiftFlow System SHALL keep the Weekly Schedule in the `LOCKED` state.
- **REQ-SCHED-05.6 (Ubiquitous):** THE ShiftFlow System SHALL evaluate `LOCKED` and `COMPLETED` on read or mutation.
- **REQ-SCHED-05.7 (Event-Driven):** WHEN a mutation request reaches a Weekly Schedule whose SYSTEM Transition is due, THE ShiftFlow System SHALL apply the SYSTEM Transition first and then evaluate the mutation against the new Lifecycle State.
- **REQ-SCHED-05.8 (Event-Driven):** WHEN two requests read the same Weekly Schedule concurrently while the same SYSTEM Transition is due, THE ShiftFlow System SHALL record that SYSTEM Transition once.
- **REQ-SCHED-05.9 (Event-Driven):** WHEN a SYSTEM Transition to `LOCKED` is evaluated, THE ShiftFlow System SHALL compute the Lock Deadline from the lock offset in force at that moment and SHALL NOT use a Lock Deadline stored at publication.

**Boundary cases (default lock offset 24 hours, Work Week starts Sunday `00:00`):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Lock Deadline | One minute before | Lock Deadline is Saturday `00:00` before the Work Week; read at Friday `23:59` | Stays `PUBLISHED` |
| Lock Deadline | At the deadline | Read at Saturday `00:00` before the Work Week | Becomes `LOCKED` |
| Published late | Published after the Lock Deadline | Published Sunday `09:00` of the Work Week | Publication succeeds as `PUBLISHED`; next read returns `LOCKED` |
| COMPLETED | Last slot still running | Work Week ended, last Shift Slot ends Sunday `06:00` of the next week, read Sunday `05:00` | Stays `LOCKED` |
| COMPLETED | All slots ended | Work Week ended, last Shift Slot ended Sunday `06:00`, read Sunday `06:01` | Becomes `COMPLETED` |

### REQ-SCHED-06: Restrictions in LOCKED and COMPLETED
**Priority:** Must
**User Story:** As a Shift Manager, I want locked and completed schedules protected from regular edits, so that last-minute changes need an Emergency Override and finished weeks stay unchanged.

#### Acceptance Criteria
- **REQ-SCHED-06.1 (Unwanted):** IF a Shift Manager requests a direct assignment change on a Shift Slot of a Weekly Schedule in the `LOCKED` state without an Emergency Override, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Assignment unchanged.
- **REQ-SCHED-06.2 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` state, WHERE a Shift Manager submits an assignment change with an Emergency Override, THE ShiftFlow System SHALL process the assignment change as specified in `emergency-override` (REQ-OVER-02.3, REQ-OVER-08.3).
- **REQ-SCHED-06.3 (Unwanted):** IF a Shift Manager adds, edits or deletes a Shift Slot, performs the Open Window Action or performs the Publish Action on a Weekly Schedule in the `LOCKED` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.
- **REQ-SCHED-06.4 (Event-Driven):** WHEN a Shift Assignment of a Weekly Schedule in the `LOCKED` state is changed by an approved Handoff Offer, THE ShiftFlow System SHALL NOT reject that change under REQ-SCHED-06.1, because handoffs are specified in the `HANDOFF` domain.
- **REQ-SCHED-06.5 (Unwanted):** IF any user requests a change to a Weekly Schedule in the `COMPLETED` state, including Shift Slot changes, assignment changes, availability submissions, lifecycle actions, and assignment changes with an Emergency Override, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Weekly Schedule unchanged.
- **REQ-SCHED-06.6 (Event-Driven):** WHEN an authorized user reads a Weekly Schedule in the `COMPLETED` state, THE ShiftFlow System SHALL return it as read-only, according to REQ-SCHED-14.

### REQ-SCHED-07: Employee Availability View
**Priority:** Must
**User Story:** As an Employee, I want to see the Shift Slots that I am qualified for while the window is open, so that I can tell the Shift Manager when I can work.

#### Acceptance Criteria
- **REQ-SCHED-07.1 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY` state, WHEN an Employee requests the availability view of that Weekly Schedule, THE ShiftFlow System SHALL return every Shift Slot of the Weekly Schedule whose required Job Role is a Held Job Role of that Employee.
- **REQ-SCHED-07.2 (Ubiquitous):** THE ShiftFlow System SHALL return for each Shift Slot in the availability view only the start time, the end time and the required Job Role, the identifier needed to submit the Availability Mark and, as required by REQ-SCHED-07.9, the Employee's own current Availability Mark.
- **REQ-SCHED-07.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include in the availability view any Shift Slot whose required Job Role is not a Held Job Role of the requesting Employee.
- **REQ-SCHED-07.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT include in the availability view the Shift Assignment, the identity or the Availability Mark of any other Employee.
- **REQ-SCHED-07.5 (Unwanted):** IF an Employee requests the availability view of a Weekly Schedule in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-SCHED-07.6 (Unwanted):** IF an Employee requests the availability view of a Weekly Schedule that is in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.
- **REQ-SCHED-07.7 (Unwanted):** IF a Shift Manager or an HR Admin requests the availability view, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-07.8 (Unwanted):** IF the requested Weekly Schedule does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-07.9 (Event-Driven):** WHEN an Employee requests the availability view, THE ShiftFlow System SHALL show for each returned Shift Slot the Employee's own current Availability Mark, or no mark if the Employee has not submitted one.

### REQ-SCHED-08: Availability Submission
**Priority:** Must
**User Story:** As an Employee, I want to mark each Shift Slot I am qualified for as available or unavailable, so that the Shift Manager can take my availability into account.

#### Acceptance Criteria
- **REQ-SCHED-08.1 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY` state, WHEN an Employee submits `AVAILABLE` or `UNAVAILABLE` for a Shift Slot of that Weekly Schedule whose required Job Role is a Held Job Role of that Employee, THE ShiftFlow System SHALL record the Availability Mark for that Employee and that Shift Slot.
- **REQ-SCHED-08.2 (Unwanted):** IF an Employee submits an Availability Mark for a Shift Slot whose required Job Role is not a Held Job Role of that Employee, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and record nothing.
- **REQ-SCHED-08.3 (Unwanted):** IF an Availability Mark is not `AVAILABLE` or `UNAVAILABLE`, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and record nothing.
- **REQ-SCHED-08.4 (Unwanted):** IF an Employee submits an Availability Mark for a Weekly Schedule in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and record nothing.
- **REQ-SCHED-08.5 (Unwanted):** IF an Employee submits an Availability Mark for a Weekly Schedule in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and record nothing.
- **REQ-SCHED-08.6 (Event-Driven):** WHEN a Weekly Schedule is published, THE ShiftFlow System SHALL close the availability window so that no Availability Mark submitted after the publication is recorded.
- **REQ-SCHED-08.7 (Unwanted):** IF a Shift Manager or an HR Admin submits an Availability Mark, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-08.8 (Ubiquitous):** THE ShiftFlow System SHALL record each Availability Mark for the Employee identified by the authenticated session and SHALL NOT accept an Employee identifier from the request.
- **REQ-SCHED-08.9 (Unwanted):** IF the Weekly Schedule or the Shift Slot of an Availability Mark request does not exist, or the Shift Slot does not belong to the Weekly Schedule, THEN THE ShiftFlow System SHALL reject the request with HTTP `404` and record nothing.
- **REQ-SCHED-08.10 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY` state, WHEN an Employee submits an Availability Mark for a Shift Slot for which the Employee already has an Availability Mark, THE ShiftFlow System SHALL replace the earlier Availability Mark so that the last submitted mark counts.

### REQ-SCHED-09: Shift Assignments and Validation by Lifecycle Stage
**Priority:** Must
**User Story:** As a Shift Manager, I want to assign Employees to Shift Slots with every rule problem shown, so that I can build a schedule that passes validation.

#### Acceptance Criteria
- **REQ-SCHED-09.1 (Complex):** WHILE a Weekly Schedule is in the `DRAFT`, `OPEN_FOR_AVAILABILITY` or `PUBLISHED` state, WHEN a Shift Manager assigns an Employee to a Shift Slot, THE ShiftFlow System SHALL validate the assignment with the Rule Engine as specified in REQ-RULE-05.1 of `rule-engine`.
- **REQ-SCHED-09.2 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, WHEN the validation of an assignment returns Violations, THE ShiftFlow System SHALL save the assignment and return the Violations as Validation Findings.
- **REQ-SCHED-09.3 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, WHEN the validation of an assignment returns no Violation, THE ShiftFlow System SHALL save the assignment and return an empty list of Validation Findings.
- **REQ-SCHED-09.4 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, WHEN a Shift Manager requests the Validation Findings of the Weekly Schedule, THE ShiftFlow System SHALL return the Violations of the whole-schedule validation specified in REQ-RULE-05.2 of `rule-engine`.
- **REQ-SCHED-09.5 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, IF the validation of an assignment returns Violations and the request has no Emergency Override, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` as described in REQ-SCHED-16 and keep the Shift Assignment unchanged.
- **REQ-SCHED-09.6 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, WHERE a Shift Manager submits an assignment with an Emergency Override, THE ShiftFlow System SHALL process the assignment as specified in `emergency-override` (REQ-OVER-02.2, REQ-OVER-08.2).
- **REQ-SCHED-09.7 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, WHEN the validation of an assignment returns no Violation, THE ShiftFlow System SHALL save the assignment.
- **REQ-SCHED-09.8 (Complex):** WHILE a Weekly Schedule is in the `DRAFT`, `OPEN_FOR_AVAILABILITY` or `PUBLISHED` state, WHEN a Shift Manager removes the Employee assigned to a Shift Slot, THE ShiftFlow System SHALL leave that Shift Slot without an assigned Employee.
- **REQ-SCHED-09.9 (Unwanted):** IF an Employee or an HR Admin attempts to change a Shift Assignment, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-09.10 (Unwanted):** IF the Shift Slot or the Employee of an assignment request does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-09.11 (Ubiquitous):** THE ShiftFlow System SHALL keep Validation Findings separate from Availability Warnings in every response.
- **REQ-SCHED-09.12 (Complex):** WHILE a Weekly Schedule is in the `DRAFT`, `OPEN_FOR_AVAILABILITY` or `PUBLISHED` state, WHEN a Shift Manager assigns an Employee to a Shift Slot that already has an assigned Employee, THE ShiftFlow System SHALL replace the Shift Assignment and apply the same validation as for a new assignment under REQ-SCHED-09.1 to REQ-SCHED-09.7.
- **REQ-SCHED-09.13 (Unwanted):** IF two assignment changes to the same Shift Slot are submitted concurrently, THEN THE ShiftFlow System SHALL commit exactly one of them and reject the other with HTTP `409`.
- **REQ-SCHED-09.14 (Unwanted):** IF a Shift Manager assigns a soft-deactivated Employee (`is_active = false`) to a Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Assignment unchanged.
- **REQ-SCHED-09.15 (Unwanted):** IF a Shift Manager requests an assignment change on a Shift Slot whose start time is not later than the current time, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Assignment unchanged.
- **REQ-SCHED-09.16 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, WHEN a Shift Manager changes or removes the Shift Assignment of a Shift Slot that has a Handoff Offer in the `OPEN` or `CLAIMED` state, THE ShiftFlow System SHALL set that Handoff Offer to `CANCELLED` with `actor: SYSTEM`, as defined in `business-rules.md` and specified in the `HANDOFF` spec.
- **REQ-SCHED-09.17 (Complex):** WHILE a Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, WHEN an HR Admin requests the Validation Findings of the Weekly Schedule, THE ShiftFlow System SHALL return them as read-only.

### REQ-SCHED-10: Publication Validation
**Priority:** Must
**User Story:** As a Shift Manager, I want publication blocked while rule violations remain, so that Employees never receive an invalid schedule.

#### Acceptance Criteria
- **REQ-SCHED-10.1 (Event-Driven):** WHEN a Shift Manager performs the Publish Action, THE ShiftFlow System SHALL validate the whole Weekly Schedule with the Rule Engine as specified in REQ-RULE-05.2 of `rule-engine`.
- **REQ-SCHED-10.2 (Unwanted):** IF the validation at publication returns Violations and the request has no Emergency Override, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` as described in REQ-SCHED-16, keep the Weekly Schedule in the `OPEN_FOR_AVAILABILITY` state and store no cap snapshot.
- **REQ-SCHED-10.3 (Optional):** WHERE a Shift Manager submits the Publish Action with an Emergency Override, THE ShiftFlow System SHALL decide on the publication as specified in `emergency-override` (REQ-OVER-02.1, REQ-OVER-08.1).
- **REQ-SCHED-10.4 (Event-Driven):** WHEN a Shift Manager performs the Publish Action on a Weekly Schedule with Shift Slots that have no assigned Employee and the validation returns no Violation, THE ShiftFlow System SHALL publish the Weekly Schedule and show those Shift Slots as Staffing Gaps.
- **REQ-SCHED-10.5 (Event-Driven):** WHEN a Shift Manager performs the Publish Action on a Weekly Schedule that contains assignments for which an Availability Warning exists and the validation returns no Violation, THE ShiftFlow System SHALL publish the Weekly Schedule.
- **REQ-SCHED-10.6 (Ubiquitous):** THE ShiftFlow System SHALL commit the Lifecycle State change, the cap snapshot of REQ-SCHED-11 and the Audit Log Entry of REQ-SCHED-15.1 together, or none of them.

### REQ-SCHED-11: Cap Snapshot at Publication
**Priority:** Must
**User Story:** As an HR Admin, I want the weekly hour cap in force at publication stored on the schedule, so that hours summaries compare against the cap the schedule was published with.

#### Acceptance Criteria
- **REQ-SCHED-11.1 (Event-Driven):** WHEN a Weekly Schedule is published, THE ShiftFlow System SHALL store the weekly hour cap of the Scheduling Policy in force at that moment as `weekly_hour_cap_at_publish` on the Weekly Schedule.
- **REQ-SCHED-11.2 (Event-Driven):** WHEN the Scheduling Policy is updated after a Weekly Schedule was published, THE ShiftFlow System SHALL keep the stored `weekly_hour_cap_at_publish` unchanged.
- **REQ-SCHED-11.3 (Ubiquitous):** THE ShiftFlow System SHALL leave `weekly_hour_cap_at_publish` empty on a Weekly Schedule that has not been published.
- **REQ-SCHED-11.4 (Event-Driven):** WHEN a Shift Manager or an HR Admin reads a Weekly Schedule in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, THE ShiftFlow System SHALL return `weekly_hour_cap_at_publish`.
- **REQ-SCHED-11.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT use `weekly_hour_cap_at_publish` for validations, which use the Scheduling Policy values as specified in REQ-RULE-05.9 and REQ-RULE-09.4 of `rule-engine`.

### REQ-SCHED-12: Availability Warning on Assignment
**Priority:** Must
**User Story:** As a Shift Manager, I want a warning when I assign an Employee who marked a slot as unavailable, so that I can decide knowingly.

#### Acceptance Criteria
- **REQ-SCHED-12.1 (Event-Driven):** WHEN a Shift Manager assigns an Employee who marked the Shift Slot `UNAVAILABLE` and the assignment is otherwise accepted, THE ShiftFlow System SHALL save the assignment and return an Availability Warning to the Shift Manager.
- **REQ-SCHED-12.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT reject, block or delay an assignment because of an Availability Warning.
- **REQ-SCHED-12.3 (Event-Driven):** WHEN a Shift Manager assigns an Employee who marked the Shift Slot `AVAILABLE` or has no Availability Mark for it, THE ShiftFlow System SHALL return no Availability Warning.
- **REQ-SCHED-12.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT report an Availability Warning as a Violation or as a Validation Finding.
- **REQ-SCHED-12.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT return an Availability Warning to an Employee or an HR Admin.

### REQ-SCHED-13: Staffing Gaps View
**Priority:** Must
**User Story:** As a Shift Manager, I want to see which published Shift Slots have no assigned Employee, so that I can fill them.

#### Acceptance Criteria
- **REQ-SCHED-13.1 (Event-Driven):** WHEN a Shift Manager requests the Staffing Gaps of a Weekly Schedule in the `PUBLISHED` or `LOCKED` state, THE ShiftFlow System SHALL return every Shift Slot of that Weekly Schedule that has no assigned Employee, with its start time, end time and required Job Role.
- **REQ-SCHED-13.2 (Event-Driven):** WHEN every Shift Slot of a Weekly Schedule in the `PUBLISHED` or `LOCKED` state has an assigned Employee, THE ShiftFlow System SHALL return an empty list of Staffing Gaps.
- **REQ-SCHED-13.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT report a Shift Slot of a Weekly Schedule in the `DRAFT`, `OPEN_FOR_AVAILABILITY` or `COMPLETED` state as a Staffing Gap.
- **REQ-SCHED-13.4 (Event-Driven):** WHEN the assignment of a Shift Slot in a Weekly Schedule in the `PUBLISHED` or `LOCKED` state is removed, THE ShiftFlow System SHALL include that Shift Slot in the next Staffing Gaps response.
- **REQ-SCHED-13.5 (Unwanted):** IF an Employee requests the Staffing Gaps of a Weekly Schedule, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-SCHED-13.6 (Unwanted):** IF the requested Weekly Schedule does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-13.7 (Event-Driven):** WHEN an HR Admin requests the Staffing Gaps of a Weekly Schedule, THE ShiftFlow System SHALL return them as read-only, with the same content and rules as for a Shift Manager under REQ-SCHED-13.1 to REQ-SCHED-13.4.

### REQ-SCHED-14: Schedule Visibility and Access Control
**Priority:** Must
**User Story:** As an Employee, I want to see only what concerns me, so that my privacy and my coworkers' privacy are protected.

#### Acceptance Criteria
- **REQ-SCHED-14.1 (Unwanted):** IF an Employee requests a Weekly Schedule in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-SCHED-14.2 (Event-Driven):** WHEN a Shift Manager requests a Weekly Schedule in any Lifecycle State, THE ShiftFlow System SHALL return its Shift Slots and Shift Assignments.
- **REQ-SCHED-14.3 (Event-Driven):** WHEN an HR Admin requests a Weekly Schedule in any Lifecycle State, including `DRAFT`, THE ShiftFlow System SHALL return it as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-14.4 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, WHEN an Employee requests it, THE ShiftFlow System SHALL return only the Shift Assignments of that Employee.
- **REQ-SCHED-14.5 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, WHEN an Employee who has no Shift Assignment in it requests it, THE ShiftFlow System SHALL return an empty list of Shift Assignments.
- **REQ-SCHED-14.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT return to an Employee the assigned Employee, the Availability Mark or the weekly hours of any other Employee.
- **REQ-SCHED-14.7 (Ubiquitous):** THE ShiftFlow System SHALL identify the requesting user from the authenticated session and SHALL NOT trust a user identifier, System Role or Job Role supplied in the request.
- **REQ-SCHED-14.8 (Unwanted):** IF a request to a Weekly Schedule endpoint has no valid authentication session, THEN THE ShiftFlow System SHALL reject it with HTTP `401`.
- **REQ-SCHED-14.9 (Unwanted):** IF an HR Admin attempts to create, change or publish a Weekly Schedule, a Shift Slot or a Shift Assignment, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-SCHED-14.10 (Unwanted):** IF the requested Weekly Schedule does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-14.11 (Unwanted):** IF a request of this specification fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the order defined in "Check order" in `structure.md`.

### REQ-SCHED-15: Audit of Publication and SYSTEM Transitions
**Priority:** Must
**User Story:** As a Shift Manager, I want publications and automatic state changes recorded, so that the history of each schedule is accountable.

#### Acceptance Criteria
- **REQ-SCHED-15.1 (Event-Driven):** WHEN a Weekly Schedule is published, THE ShiftFlow System SHALL create an Audit Log Entry with the publishing Shift Manager as `actor`, the UTC timestamp, the Weekly Schedule as `entity` and structured `details`, as required by `business-rules.md`.
- **REQ-SCHED-15.2 (Event-Driven):** WHEN a SYSTEM Transition to `LOCKED` or `COMPLETED` is performed, THE ShiftFlow System SHALL create an Audit Log Entry with `actor: SYSTEM`, the UTC timestamp, the Weekly Schedule as `entity` and the previous and new Lifecycle State in `details`.
- **REQ-SCHED-15.3 (Superseded):** Superseded by REQ-SCHED-10.6 and REQ-SCHED-15.5 in v1.1.
- **REQ-SCHED-15.4 (Ubiquitous):** THE ShiftFlow System SHALL store user IDs only, and never names or email addresses, in these Audit Log Entries, according to `security-policies.md`.
- **REQ-SCHED-15.5 (Unwanted):** IF the Audit Log Entry of a publication or SYSTEM Transition cannot be written, THEN THE ShiftFlow System SHALL NOT commit the Lifecycle State change.
- **REQ-SCHED-15.6 (Event-Driven):** WHEN a Weekly Schedule is published, THE ShiftFlow System SHALL record the Audit Log Entry with `action` `SCHEDULE_PUBLISHED` and `weekly_hour_cap_at_publish` in `details`.
- **REQ-SCHED-15.7 (Event-Driven):** WHEN a SYSTEM Transition is performed, THE ShiftFlow System SHALL record the Audit Log Entry with `action` `SCHEDULE_LOCKED` for the change to `LOCKED` and `SCHEDULE_COMPLETED` for the change to `COMPLETED`, with the previous and new Lifecycle State in `details`.

### REQ-SCHED-16: Rule Violation Response Format
**Priority:** Must
**User Story:** As a Shift Manager, I want a blocked request to list every violation, so that I can fix them in one pass.

#### Acceptance Criteria
- **REQ-SCHED-16.1 (Event-Driven):** WHEN a request of this specification is blocked by Violations, THE ShiftFlow System SHALL respond with HTTP `422`, `detail.code` `RULE_VIOLATION` and a `detail.violations` list, in the format defined in "Rule violation details" in `structure.md`.
- **REQ-SCHED-16.2 (Ubiquitous):** THE ShiftFlow System SHALL list in `detail.violations` every Violation found by the validation, with the fields defined in REQ-RULE-06 of `rule-engine`.
- **REQ-SCHED-16.3 (Event-Driven):** WHEN a request is blocked with `RULE_VIOLATION`, THE ShiftFlow System SHALL keep the Lifecycle State and the Shift Assignments of the Weekly Schedule unchanged.
- **REQ-SCHED-16.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT include stack traces, SQL errors or internal paths in the response, according to `security-policies.md`.
- **REQ-SCHED-16.5 (Event-Driven):** WHEN a request carries an Emergency Override that no longer matches the current Violations, THE ShiftFlow System SHALL respond as specified in `emergency-override` (REQ-OVER-06.5; `structure.md`: HTTP `409`, code `OVERRIDE_MISMATCH`).

### REQ-SCHED-17: Availability Submissions View for Shift Manager and HR Admin
**Priority:** Must
**User Story:** As a Shift Manager, I want to see which Employees marked each Shift Slot as available or unavailable, so that I can assign Employees who can work.

#### Acceptance Criteria
- **REQ-SCHED-17.1 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED` or `COMPLETED` state, WHEN a Shift Manager requests the Availability Submissions of a Shift Slot, THE ShiftFlow System SHALL return, for each Employee who holds the Shift Slot's required Job Role, the Availability Mark `AVAILABLE`, the Availability Mark `UNAVAILABLE`, or no mark if the Employee has not submitted one.
- **REQ-SCHED-17.2 (Complex):** WHILE a Weekly Schedule is in the `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED` or `COMPLETED` state, WHEN an HR Admin requests the Availability Submissions of a Shift Slot, THE ShiftFlow System SHALL return the same content as for a Shift Manager as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-SCHED-17.3 (Unwanted):** IF an Employee requests the Availability Submissions of a Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-SCHED-17.4 (Unwanted):** IF a Shift Manager or an HR Admin requests the Availability Submissions of a Shift Slot of a Weekly Schedule in the `DRAFT` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.
- **REQ-SCHED-17.5 (Unwanted):** IF the Weekly Schedule or the Shift Slot of an Availability Submissions request does not exist, or the Shift Slot does not belong to the Weekly Schedule, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-SCHED-17.6 (Unwanted):** IF an HR Admin attempts to record or change an Availability Mark, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.

## Out of Scope

- Automatic schedule generation or optimization.
- Recurring schedule templates.
- Copying previous weeks.
- Notifications outside the app, including external SMS or WhatsApp messaging.
- Evaluation of `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, Scheduling Policy editing, the Job Role catalogue and Qualifications (`RULE` spec, `rule-engine`).
- Emergency Override approval, confirmation, justification and audit (`OVER` spec, `emergency-override`).
- Handoff Offer creation, claiming, approval, cancellation and expiry (`HANDOFF` spec).
- Public holiday retrieval, caching, staleness and tagging of Shift Slots (`HOL` spec).
- Weekly working-hours and compliance summaries (`REPORT` spec).
- Audit Log querying and visibility (`AUDIT` spec).
- Login, sessions, CSRF validation and role guards (`AUTH` spec).
- Two-way swaps, payroll, GPS attendance, multi-branch management and background schedulers.

## Open Questions

These points are not defined in steering or in the request. They are listed here and not decided. Question numbers are kept stable; question 11 was resolved in v1.2 by the `emergency-override` spec.

14. **Deferred to design.md. Findings response shape:** `structure.md` defines the format for blocked requests (`422`). The response shape for Validation Findings and Availability Warnings on successful saves is not defined and belongs to `design.md`.
15. **Deferred to design.md. Endpoints and DTOs:** URLs, request and response shapes for all requirements above are not defined and belong to `design.md`.
16. **Boundary review.** The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) is available. Review the availability deadline, last shift end and 24-hour slot limit against these criteria using the [review procedure](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md). This feature review remains open.