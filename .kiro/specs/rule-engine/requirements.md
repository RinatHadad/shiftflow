Version: 1.4

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-17 | Link the workspace Skill and record the R2 review. | The original availability note predates the Skill. Criteria and IDs are unchanged. |
| 2026-12-12 | REQ-RULE-07.5: `8.0` added to the examples of a value that is rejected; a Policy Value must be a JSON integer. | rule-engine design review: `8.0` is a whole number mathematically, so the old wording left its result open. |
| 2026-12-10 | Resolved open questions 2-13 with team decisions; reworded REQ-RULE-05.8 and REQ-RULE-06.4 | Team review of v1.0 |
| 2026-12-10 | Initial version of the Scheduling Rule Engine, Policy and Job Roles requirements. | First requirements draft for the `RULE` domain. |

# Requirements Document

## Introduction

This specification covers the `RULE` domain defined in `spec-conventions.md`: validation of scheduling rules `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP`, the Scheduling Policy that configures `R3_MIN_REST` and `R4_WEEKLY_CAP` and the lock offset, and the Job Role catalogue with Employee qualifications that feed `R1_ROLE_MATCH`.

Rule definitions, defaults, allowed ranges, midnight-crossing handling and policy-update semantics are defined in `business-rules.md`. Access control follows the visibility matrix in `security-policies.md`. Error codes and the "Rule violation details" format follow `structure.md`. This document references them and does not redefine them.

How violations are used (blocking publication, handoff approval, or Emergency Override) belongs to the `SCHED`, `HANDOFF` and `OVER` specifications. This spec only defines how violations are detected and reported.

The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) uses the same four columns as the boundary tables below. Keep the approved criteria as the source for each expected outcome. See the [R2 review](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/skill-overlap-review.md) for a worked check.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend, including the shared domain rule engine in `backend/app/domain/`.
- **Rule Engine**: The part of the ShiftFlow System that evaluates `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` and returns violations.
- **User**, **Job Role**, **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Rule Code**: One of `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST`, `R4_WEEKLY_CAP` as defined in `business-rules.md`.
- **Violation**: One finding of a Rule Code being broken, carrying the fields of the "Rule violation details" format in `structure.md` (`rule_code`, `employee_id`, `shift_slot_ids`, and `measured_hours` / `limit_hours` for `R3_MIN_REST` and `R4_WEEKLY_CAP` only).
- **Claimant**: The Employee who claimed a Handoff Offer and for whom the transfer of the Shift Slot is being validated.
- **Assigned Shift**: A Shift Slot that has the Employee under evaluation as its assigned Employee.
- **Policy Value**: One of the three Scheduling Policy settings: minimum rest hours, weekly hour cap, lock offset hours.
- **Qualification**: The association between an Employee and a Job Role the Employee holds.
- **Active Job Role**: A Job Role that is not deactivated.
- **Future Shift Slot**: A Shift Slot whose start time is later than the current time from the injectable clock, in a Weekly Schedule of any state.

## Requirements

### REQ-RULE-01: Job Role Qualification Check (R1_ROLE_MATCH)
**Priority:** Must
**User Story:** As a Shift Manager, I want the system to check that an assigned Employee holds the Job Role the Shift Slot requires, so that unqualified Employees are not scheduled.

#### Acceptance Criteria
- **REQ-RULE-01.1 (Event-Driven):** WHEN the Rule Engine evaluates a Shift Assignment, THE ShiftFlow System SHALL report an `R1_ROLE_MATCH` Violation if the assigned Employee does not hold the Shift Slot's required Job Role.
- **REQ-RULE-01.2 (Event-Driven):** WHEN the Rule Engine evaluates a Shift Assignment, THE ShiftFlow System SHALL report no `R1_ROLE_MATCH` Violation if the assigned Employee holds the Shift Slot's required Job Role.
- **REQ-RULE-01.3 (Ubiquitous):** THE ShiftFlow System SHALL report an `R1_ROLE_MATCH` Violation with `employee_id` set to the evaluated Employee and `shift_slot_ids` containing the evaluated Shift Slot, without `measured_hours` and `limit_hours`.

### REQ-RULE-02: No Overlapping Shifts Check (R2_NO_OVERLAP)
**Priority:** Must
**User Story:** As a Shift Manager, I want the system to detect overlapping shifts for the same Employee, so that nobody is scheduled in two places at once.

#### Acceptance Criteria
- **REQ-RULE-02.1 (Event-Driven):** WHEN the Rule Engine evaluates two Assigned Shifts A and B of the same Employee where `A.start < B.end AND B.start < A.end`, THE ShiftFlow System SHALL report an `R2_NO_OVERLAP` Violation whose `shift_slot_ids` contains both Shift Slots.
- **REQ-RULE-02.2 (Event-Driven):** WHEN the Rule Engine evaluates two Assigned Shifts A and B of the same Employee where `A.end == B.start`, THE ShiftFlow System SHALL report no `R2_NO_OVERLAP` Violation for that pair.
- **REQ-RULE-02.3 (Event-Driven):** WHEN the Rule Engine evaluates Assigned Shifts for `R2_NO_OVERLAP`, THE ShiftFlow System SHALL compare the actual start and end timestamps, including shifts that cross midnight and shifts in adjacent Weekly Schedules.
- **REQ-RULE-02.4 (Ubiquitous):** THE ShiftFlow System SHALL report an `R2_NO_OVERLAP` Violation without `measured_hours` and `limit_hours`.
- **REQ-RULE-02.5 (Event-Driven):** WHEN the Rule Engine evaluates Shift Slots assigned to different Employees, THE ShiftFlow System SHALL NOT report an `R2_NO_OVERLAP` Violation between them.

**Boundary cases (default policy):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R2_NO_OVERLAP | Back-to-back | A 08:00–16:00, B 16:00–22:00, same day, same Employee | No R2 violation (`A.end == B.start`) |
| R2_NO_OVERLAP | One minute overlap | A 08:00–16:01, B 16:00–22:00 | R2 violation |
| R2_NO_OVERLAP | Midnight crossing | A 22:00–06:00 (next day), B 05:59–10:00 (next day) | R2 violation |
| R2_NO_OVERLAP | Week boundary | A Saturday 22:00–Sunday 06:00 (week N), B Sunday 05:59–10:00 (week N+1) | R2 violation |
| R2_NO_OVERLAP | Week boundary back-to-back | A Saturday 22:00–Sunday 06:00 (week N), B Sunday 06:00–10:00 (week N+1) | No R2 violation |

### REQ-RULE-03: Minimum Rest Check (R3_MIN_REST)
**Priority:** Must
**User Story:** As a Shift Manager, I want the system to check the rest gap between an Employee's consecutive shifts, so that Employees get the configured minimum rest.

#### Acceptance Criteria
- **REQ-RULE-03.1 (Event-Driven):** WHEN the Rule Engine evaluates an Assigned Shift for `R3_MIN_REST`, THE ShiftFlow System SHALL compare it with the same Employee's nearest earlier Assigned Shift and nearest later Assigned Shift, in any Weekly Schedule.
- **REQ-RULE-03.2 (Event-Driven):** WHEN the gap between the end of one Assigned Shift and the start of the next Assigned Shift of the same Employee is less than the configured minimum rest hours, THE ShiftFlow System SHALL report an `R3_MIN_REST` Violation whose `shift_slot_ids` contains both Shift Slots.
- **REQ-RULE-03.3 (Event-Driven):** WHEN the gap between the end of one Assigned Shift and the start of the next Assigned Shift of the same Employee is greater than or equal to the configured minimum rest hours, THE ShiftFlow System SHALL report no `R3_MIN_REST` Violation for that pair.
- **REQ-RULE-03.4 (Ubiquitous):** THE ShiftFlow System SHALL report an `R3_MIN_REST` Violation with `measured_hours` set to the measured gap in hours and `limit_hours` set to the configured minimum rest hours.
- **REQ-RULE-03.5 (Event-Driven):** WHEN the Rule Engine evaluates `R3_MIN_REST`, THE ShiftFlow System SHALL use the actual start and end timestamps, including shifts that cross midnight and shifts in adjacent Weekly Schedules.
- **REQ-RULE-03.6 (Event-Driven):** WHEN an Assigned Shift is evaluated and the Employee has no earlier or no later Assigned Shift, THE ShiftFlow System SHALL report no `R3_MIN_REST` Violation for the missing side.
- **REQ-RULE-03.7 (Event-Driven):** WHEN two Assigned Shifts of the same Employee overlap under `R2_NO_OVERLAP`, THE ShiftFlow System SHALL NOT evaluate `R3_MIN_REST` for that pair.

**Boundary cases (default policy, minimum rest 8 hours):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R3_MIN_REST | Gap just below limit | A ends 14:00, B starts 21:59 (gap 7:59) | R3 violation, `measured_hours` 7.98 (rounded), `limit_hours` 8 |
| R3_MIN_REST | Gap at limit | A ends 14:00, B starts 22:00 (gap 8:00) | No R3 violation |
| R3_MIN_REST | Gap just above limit | A ends 14:00, B starts 22:01 (gap 8:01) | No R3 violation |
| R3_MIN_REST | Midnight crossing | A 22:00–06:00 (next day), B starts 13:59 (next day) (gap 7:59) | R3 violation |
| R3_MIN_REST | Week boundary | A Saturday 22:00–Sunday 06:00 (week N), B Sunday 13:59 (week N+1) (gap 7:59) | R3 violation |
| R3_MIN_REST | Week boundary at limit | A Saturday 22:00–Sunday 06:00 (week N), B Sunday 14:00 (week N+1) (gap 8:00) | No R3 violation |
| R3_MIN_REST | Nearest neighbour only | Employee has shifts A, B, C in time order and A–B gap is 8:00 | R3 compares A–B and B–C only, never A–C |

### REQ-RULE-04: Weekly Hour Cap Check (R4_WEEKLY_CAP)
**Priority:** Must
**User Story:** As a Shift Manager, I want the system to check an Employee's total assigned hours per Weekly Schedule, so that no Employee exceeds the configured weekly cap.

#### Acceptance Criteria
- **REQ-RULE-04.1 (Event-Driven):** WHEN the Rule Engine evaluates an Employee within a Weekly Schedule, THE ShiftFlow System SHALL sum the full duration of every Assigned Shift that starts in that Weekly Schedule.
- **REQ-RULE-04.2 (Event-Driven):** WHEN an Assigned Shift crosses midnight into the following Weekly Schedule, THE ShiftFlow System SHALL count its full duration in the Weekly Schedule in which it starts.
- **REQ-RULE-04.3 (Event-Driven):** WHEN the summed hours of an Employee in a Weekly Schedule are greater than the configured weekly hour cap, THE ShiftFlow System SHALL report an `R4_WEEKLY_CAP` Violation.
- **REQ-RULE-04.4 (Event-Driven):** WHEN the summed hours of an Employee in a Weekly Schedule are less than or equal to the configured weekly hour cap, THE ShiftFlow System SHALL report no `R4_WEEKLY_CAP` Violation.
- **REQ-RULE-04.5 (Ubiquitous):** THE ShiftFlow System SHALL report an `R4_WEEKLY_CAP` Violation with `measured_hours` set to the summed hours and `limit_hours` set to the configured weekly hour cap.
- **REQ-RULE-04.6 (Ubiquitous):** THE ShiftFlow System SHALL report at most one `R4_WEEKLY_CAP` Violation per Employee per Weekly Schedule.
- **REQ-RULE-04.7 (Ubiquitous):** THE ShiftFlow System SHALL set `shift_slot_ids` of an `R4_WEEKLY_CAP` Violation to all of the Employee's Assigned Shifts counted in that Weekly Schedule.

**Boundary cases (default policy, weekly cap 42 hours):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R4_WEEKLY_CAP | Just below cap | Total 41:59 in one Weekly Schedule | No R4 violation |
| R4_WEEKLY_CAP | At cap | Total 42:00 | No R4 violation |
| R4_WEEKLY_CAP | Just above cap | Total 42:01 | R4 violation, `measured_hours` 42.02 (rounded), `limit_hours` 42 |
| R4_WEEKLY_CAP | Midnight crossing | Saturday 22:00–Sunday 06:00 (8 h) | All 8 h count toward the week of Saturday, 0 h toward the following week |
| R4_WEEKLY_CAP | Cap attributed to start week | 34:00 in week N plus the 8 h Saturday-night shift above | Week N total 42:00, no R4 violation; week N+1 total unaffected |

### REQ-RULE-05: Validation Scopes and Complete Violation Reporting
**Priority:** Must
**User Story:** As a Shift Manager, I want to validate one assignment, a whole Weekly Schedule, or a handoff claimant and see every violation at once, so that I can fix all problems in one pass.

#### Acceptance Criteria
- **REQ-RULE-05.1 (Event-Driven):** WHEN an assignment validation is requested for a Shift Slot and an Employee, THE ShiftFlow System SHALL evaluate `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP` for that assignment against the Employee's other Assigned Shifts.
- **REQ-RULE-05.2 (Event-Driven):** WHEN a Weekly Schedule validation is requested, THE ShiftFlow System SHALL evaluate `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP` for every Shift Assignment in that Weekly Schedule.
- **REQ-RULE-05.3 (Event-Driven):** WHEN a handoff claimant validation is requested for a Handoff Offer in `CLAIMED` state, THE ShiftFlow System SHALL evaluate `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP` for the Claimant as if the Claimant were assigned to the offered Shift Slot.
- **REQ-RULE-05.4 (Ubiquitous):** THE ShiftFlow System SHALL return all Violations found by a validation and SHALL NOT stop at the first Violation.
- **REQ-RULE-05.5 (Event-Driven):** WHEN a validation finds no Violation, THE ShiftFlow System SHALL return an empty list of Violations.
- **REQ-RULE-05.6 (Event-Driven):** WHEN one Shift Assignment breaks more than one Rule Code, THE ShiftFlow System SHALL return one Violation for each broken Rule Code.
- **REQ-RULE-05.7 (Ubiquitous):** THE ShiftFlow System SHALL return the same Violations for the same Shift Slots, Qualifications and Policy Values regardless of the order in which the Shift Slots are supplied.
- **REQ-RULE-05.8 (Ubiquitous):** THE ShiftFlow System SHALL produce identical Violations for identical inputs, whether validation is requested through the API or the MCP server.
- **REQ-RULE-05.9 (Event-Driven):** WHEN a validation is performed, THE ShiftFlow System SHALL use the Scheduling Policy values in force when the validation starts.
- **REQ-RULE-05.10 (Ubiquitous):** THE ShiftFlow System SHALL validate and count the existing Shift Assignments of soft-deactivated Employees (`is_active = false`) like those of active Employees.
- **REQ-RULE-05.11 (Ubiquitous):** THE ShiftFlow System SHALL measure shift durations and rest gaps as elapsed time between UTC timestamps.

### REQ-RULE-06: Violation Details Format
**Priority:** Must
**User Story:** As a Shift Manager, I want each violation to say who and which shifts are affected, so that I can see each problem in the UI.

#### Acceptance Criteria
- **REQ-RULE-06.1 (Ubiquitous):** THE ShiftFlow System SHALL give every Violation the fields `rule_code`, `employee_id` and `shift_slot_ids`.
- **REQ-RULE-06.2 (Ubiquitous):** THE ShiftFlow System SHALL set `rule_code` of every Violation to one of `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` or `R4_WEEKLY_CAP`.
- **REQ-RULE-06.3 (Ubiquitous):** THE ShiftFlow System SHALL include `measured_hours` and `limit_hours` in Violations with `rule_code` `R3_MIN_REST` or `R4_WEEKLY_CAP` and omit them in Violations of other Rule Codes.
- **REQ-RULE-06.4 (Ubiquitous):** THE ShiftFlow System SHALL return Violations in the format that other specifications use when they block a request (`structure.md`, "Rule violation details"). Blocking itself belongs to the `SCHED`, `HANDOFF` and `OVER` specifications.
- **REQ-RULE-06.5 (Ubiquitous):** THE ShiftFlow System SHALL round `measured_hours` and `limit_hours` to 2 decimal places.

### REQ-RULE-07: Scheduling Policy Editing
**Priority:** Must
**User Story:** As an HR Admin, I want to edit the minimum rest hours, weekly hour cap and lock offset hours, so that scheduling rules match my business policy.

#### Acceptance Criteria
- **REQ-RULE-07.1 (Ubiquitous):** THE ShiftFlow System SHALL store the Scheduling Policy with the Policy Values minimum rest hours, weekly hour cap and lock offset hours.
- **REQ-RULE-07.2 (Ubiquitous):** THE ShiftFlow System SHALL use the defaults from `business-rules.md` until an HR Admin changes them: minimum rest 8 hours, weekly hour cap 42 hours, lock offset 24 hours before the work week starts.
- **REQ-RULE-07.3 (Event-Driven):** WHEN an HR Admin submits Policy Values that are whole hours and within the allowed ranges, THE ShiftFlow System SHALL save them. The allowed ranges are minimum rest `0–24`, weekly hour cap `1–80`, lock offset `0–168`, as defined in `business-rules.md`.
- **REQ-RULE-07.4 (Unwanted):** IF a submitted Policy Value is outside its allowed range, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and keep the saved Scheduling Policy unchanged.
- **REQ-RULE-07.5 (Unwanted):** IF a submitted Policy Value is not a JSON integer number of hours (for example `7.5`, `8.0`, `8.0001`, a string, or null), THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and keep the saved Scheduling Policy unchanged.
- **REQ-RULE-07.6 (Unwanted):** IF any Policy Value in a request is invalid, THEN THE ShiftFlow System SHALL save none of the Policy Values in that request.
- **REQ-RULE-07.7 (Event-Driven):** WHEN a Scheduling Policy update is saved, THE ShiftFlow System SHALL create an Audit Log Entry for the policy update, as required by `business-rules.md`.
- **REQ-RULE-07.8 (Event-Driven):** WHEN an HR Admin updates the Scheduling Policy, THE ShiftFlow System SHALL set all three Policy Values together in one update.
- **REQ-RULE-07.9 (Unwanted):** IF an update request omits any of the three Policy Values, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and keep the saved Scheduling Policy unchanged.
- **REQ-RULE-07.10 (Event-Driven):** WHEN a Scheduling Policy update is saved, THE ShiftFlow System SHALL store the old and new Policy Values in the `details` of the Audit Log Entry.

**Boundary cases:**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Min rest hours | Below range | `-1` | `422` |
| Min rest hours | Lower bound | `0` | Saved |
| Min rest hours | Upper bound | `24` | Saved |
| Min rest hours | Above range | `25` | `422` |
| Weekly hour cap | Below range | `0` | `422` |
| Weekly hour cap | Lower bound | `1` | Saved |
| Weekly hour cap | Upper bound | `80` | Saved |
| Weekly hour cap | Above range | `81` | `422` |
| Lock offset hours | Below range | `-1` | `422` |
| Lock offset hours | Lower bound | `0` | Saved |
| Lock offset hours | Upper bound | `168` | Saved |
| Lock offset hours | Above range | `169` | `422` |
| Any Policy Value | Not whole hours | `7.5` | `422` |

### REQ-RULE-08: Scheduling Policy Access Control
**Priority:** Must
**User Story:** As an HR Admin, I want only HR Admins to change the Scheduling Policy, so that rules cannot be altered by the people they apply to.

#### Acceptance Criteria
- **REQ-RULE-08.1 (Unwanted):** IF an Employee attempts to edit the Scheduling Policy, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the saved Scheduling Policy unchanged.
- **REQ-RULE-08.2 (Unwanted):** IF a Shift Manager attempts to edit the Scheduling Policy, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the saved Scheduling Policy unchanged.
- **REQ-RULE-08.3 (Event-Driven):** WHEN a Shift Manager requests the Scheduling Policy, THE ShiftFlow System SHALL return it as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-RULE-08.4 (Unwanted):** IF an Employee requests the Scheduling Policy, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the visibility matrix in `security-policies.md`.
- **REQ-RULE-08.5 (Unwanted):** IF a request to read or edit the Scheduling Policy has no valid authentication session, THEN THE ShiftFlow System SHALL reject it with HTTP `401`.

### REQ-RULE-09: Policy Change Applicability
**Priority:** Must
**User Story:** As an HR Admin, I want a policy change to affect only later validations, so that existing schedules are not silently changed.

#### Acceptance Criteria
- **REQ-RULE-09.1 (Event-Driven):** WHEN a Scheduling Policy update is saved, THE ShiftFlow System SHALL apply the new Policy Values to every validation performed after the save.
- **REQ-RULE-09.2 (Event-Driven):** WHEN a Scheduling Policy update is saved, THE ShiftFlow System SHALL NOT revalidate or modify existing Weekly Schedules or Shift Assignments.
- **REQ-RULE-09.3 (Event-Driven):** WHEN a validation started before a Scheduling Policy update was saved, THE ShiftFlow System SHALL complete that validation with the Policy Values it started with.
- **REQ-RULE-09.4 (Event-Driven):** WHEN a validation is performed for an assignment change after a policy update, THE ShiftFlow System SHALL evaluate it against the updated Policy Values.

### REQ-RULE-10: Job Role Catalogue Management
**Priority:** Must
**User Story:** As an HR Admin, I want to maintain the catalogue of Job Roles, so that Shift Slots can require a defined qualification.

#### Acceptance Criteria
- **REQ-RULE-10.1 (Event-Driven):** WHEN an HR Admin creates a Job Role with a valid name, THE ShiftFlow System SHALL add it to the Job Role catalogue as an Active Job Role.
- **REQ-RULE-10.2 (Unwanted):** IF the Job Role request is missing a required field or has an invalid field, THEN THE ShiftFlow System SHALL reject it with HTTP `422`.
- **REQ-RULE-10.3 (Unwanted):** IF an Employee attempts to create, change or deactivate a Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-RULE-10.4 (Unwanted):** IF a Shift Manager attempts to create, change or deactivate a Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-RULE-10.5 (Event-Driven):** WHEN a Shift Manager requests the Job Role catalogue, THE ShiftFlow System SHALL return it as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-RULE-10.6 (Unwanted):** IF the target Job Role of a change or deactivation request does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-RULE-10.7 (Ubiquitous):** THE ShiftFlow System SHALL store a Job Role with a name only.
- **REQ-RULE-10.8 (Unwanted):** IF a Job Role is created or renamed with a name that equals an existing Job Role name when compared case-insensitively, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.
- **REQ-RULE-10.9 (Event-Driven):** WHEN an HR Admin renames a Job Role to a valid unique name, THE ShiftFlow System SHALL save the new name.
- **REQ-RULE-10.10 (Event-Driven):** WHEN an HR Admin reactivates a deactivated Job Role, THE ShiftFlow System SHALL make it an Active Job Role.
- **REQ-RULE-10.11 (Unwanted):** IF an Employee or a Shift Manager attempts to rename or reactivate a Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.

### REQ-RULE-11: Job Role Deactivation Guard
**Priority:** Must
**User Story:** As an HR Admin, I want to deactivate a Job Role only when no future shift needs it, so that no future Shift Slot requires an unavailable Job Role.

#### Acceptance Criteria
- **REQ-RULE-11.1 (Event-Driven):** WHEN an HR Admin requests deactivation of a Job Role that no Future Shift Slot requires, THE ShiftFlow System SHALL deactivate the Job Role.
- **REQ-RULE-11.2 (Unwanted):** IF an HR Admin requests deactivation of a Job Role that at least one Future Shift Slot requires, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Job Role active.
- **REQ-RULE-11.3 (Event-Driven):** WHEN a Job Role is required only by Shift Slots that have already started, THE ShiftFlow System SHALL allow its deactivation.
- **REQ-RULE-11.4 (Event-Driven):** WHEN the Job Role deactivation check runs, THE ShiftFlow System SHALL decide which Shift Slots are future using the injectable clock from `core/`.
- **REQ-RULE-11.5 (Unwanted):** IF a Shift Slot is created or edited to require a deactivated Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.

### REQ-RULE-12: Employee Qualifications
**Priority:** Must
**User Story:** As an HR Admin, I want to manage which Job Roles each Employee holds, so that `R1_ROLE_MATCH` uses correct qualification data.

#### Acceptance Criteria
- **REQ-RULE-12.1 (Event-Driven):** WHEN an HR Admin adds a Qualification for an Employee and an existing Active Job Role, THE ShiftFlow System SHALL save it so that `R1_ROLE_MATCH` treats the Employee as holding that Job Role.
- **REQ-RULE-12.2 (Event-Driven):** WHEN an HR Admin removes a Qualification from an Employee, THE ShiftFlow System SHALL save the removal so that later `R1_ROLE_MATCH` evaluations treat the Employee as not holding that Job Role.
- **REQ-RULE-12.3 (Unwanted):** IF an Employee or a Shift Manager attempts to add or remove a Qualification, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
- **REQ-RULE-12.4 (Unwanted):** IF the Employee or the Job Role in a Qualification request does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-RULE-12.5 (Unwanted):** IF a Qualification request targets a user whose System Role is not `Employee`, THEN THE ShiftFlow System SHALL reject the request with HTTP `422`.
- **REQ-RULE-12.6 (Unwanted):** IF an HR Admin removes a Qualification from an Employee who is assigned to a Future Shift Slot that requires that Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Qualification.
- **REQ-RULE-12.7 (Unwanted):** IF an HR Admin adds a Qualification for a deactivated Job Role, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`.
- **REQ-RULE-12.8 (Event-Driven):** WHEN a Job Role is deactivated, THE ShiftFlow System SHALL keep the existing Qualifications for that Job Role.
- **REQ-RULE-12.9 (Event-Driven):** WHEN an Employee requests their own Qualifications, THE ShiftFlow System SHALL return them as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-RULE-12.10 (Event-Driven):** WHEN a Shift Manager or an HR Admin requests the Qualifications of any Employee, THE ShiftFlow System SHALL return them as read-only.
- **REQ-RULE-12.11 (Unwanted):** IF an Employee requests the Qualifications of another Employee, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.

## Out of Scope

- Automatic schedule generation or optimization.
- Overtime pay and any payroll, salary or tax calculation.
- Statutory legal compliance (for example the Israeli Hours of Work and Rest Law). The rules are internal operational policy only, as stated in `business-rules.md`.
- Schedule lifecycle transitions, publication blocking and Staffing Gaps (`SCHED` spec).
- Emergency Override approval and justification (`OVER` spec).
- Handoff Offer creation, claiming, approval and expiry (`HANDOFF` spec). This spec only validates a Claimant on request.
- Audit Log querying and visibility (`AUDIT` spec).
- Availability warnings for `UNAVAILABLE` Shift Slots (`SCHED` spec).
- Weekly working-hours summaries and the stored `weekly_hour_cap_at_publish` snapshot (`REPORT` and `SCHED` specs).
- Two-way swaps, GPS attendance, external SMS/WhatsApp messaging and background schedulers.

## Open Questions

These points are not defined in steering or in the request. They are listed here and not decided.

1. **Boundary review.** The [Skill record](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md) records the R2 overlap review and the guided R3 run in Kiro. Check remaining cases against their approved criteria before changing any table.
14. **Deferred to design.md. Validation endpoints:** The URLs and request shapes for assignment, Weekly Schedule and Claimant validation are not defined and belong to `design.md`.
