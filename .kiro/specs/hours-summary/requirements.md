Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-12 | Resolved open questions with team decisions; tie order and own-row access settled | Team review of v1.0 |
| 2026-12-12 | Initial version of the Weekly Hours and Compliance Summary requirements. | First requirements draft for the `REPORT` domain. |

# Requirements Document

## Introduction

This specification covers the `REPORT` domain defined in `spec-conventions.md`: the Weekly Hours and Compliance Summary. For one selected Work Week it shows, for each Employee, the total assigned hours, the weekly hour cap stored at publication, the hours remaining or exceeded, the number of Holiday Shifts, and whether any of the Employee's Shift Assignments in that week was saved through an accepted Emergency Override. The summary is read-only and is calculated from the Shift Assignments stored when the request is made.

Domain rules are defined in `business-rules.md` ("Timezone, Work Week & Shift Boundaries", "Schedule Lifecycle & Staffing Gaps", "Canonical Scheduling Rules (R1–R4)", "Emergency Overrides", "Controlled Shift Handoffs", "Audit Log Invariants"). The visibility matrix (rows "View assigned shifts & weekly hours" and "View Audit Log & compliance summaries") is defined in `security-policies.md`. HTTP status codes, "Common error codes" and "Check order" are defined in `structure.md`. This document references them and does not redefine them.

Other specifications are referenced and not restated:

- `weekly-schedule` (`.kiro/specs/weekly-schedule/requirements.md`): the Work Week is identified by its Sunday start date (REQ-SCHED-01.6), Shift Slots belong to the Work Week in which they start (REQ-SCHED-03.5, REQ-SCHED-03.8), lifecycle transitions evaluated on read (REQ-SCHED-05), the cap snapshot `weekly_hour_cap_at_publish` (REQ-SCHED-11), and visibility of schedules and assignments (REQ-SCHED-14).
- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): how hours count toward `R4_WEEKLY_CAP` (REQ-RULE-04.1, REQ-RULE-04.2, REQ-RULE-04.3, REQ-RULE-04.4), elapsed UTC time (REQ-RULE-05.11) and 2-decimal rounding (REQ-RULE-06.5).
- `public-holidays` (`.kiro/specs/public-holidays/requirements.md`): Holiday Shift flagging (REQ-HOL-04).
- `emergency-override` (`.kiro/specs/emergency-override/requirements.md`): accepted Emergency Overrides that save a change (REQ-OVER-08).
- `shift-handoffs` (`.kiro/specs/shift-handoffs/requirements.md`): approval of a Handoff Offer transfers the Shift Assignment (REQ-HANDOFF-08).
- `auth-and-roles` (`.kiro/specs/auth-and-roles/requirements.md`) and `structure.md`: authentication (REQ-AUTH-10), role-based access control (REQ-AUTH-11), the order of failing checks (REQ-AUTH-12), "Common error codes" and "Check order".

The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) uses the same Rule, Case, Input and Expected columns as these tables. Review proposed cases against the approved criteria.

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, as seen by the web frontend and other API clients.
- **User**, **Job Role**, **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Handoff Offer**, **Scheduling Policy**, **Public Holiday**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Lifecycle State**: One of `DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`, as defined in `business-rules.md`.
- **Handoff State**: One of `OPEN`, `CLAIMED`, `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`, as defined in `business-rules.md`.
- **Work Week**: Sunday `00:00` through Saturday `23:59` in the business timezone, as defined in `business-rules.md` and identified by its Sunday start date (REQ-SCHED-01.6).
- **Emergency Override**: As defined in `business-rules.md` and specified in `emergency-override`.
- **Holiday Shift**: A Shift Slot flagged under REQ-HOL-04.
- **Counted Schedule**: The Weekly Schedule of the requested Work Week when its Lifecycle State is `PUBLISHED`, `LOCKED` or `COMPLETED`.
- **Counted Shift Slot**: A Shift Slot of a Counted Schedule that has an assigned Employee.
- **Total Assigned Hours**: The sum of the full durations of the Counted Shift Slots assigned to one Employee, counted as for `R4_WEEKLY_CAP` under REQ-RULE-04.1 and REQ-RULE-04.2.
- **Stored Weekly Cap**: The value `weekly_hour_cap_at_publish` stored on the Counted Schedule (REQ-SCHED-11).
- **Hours Remaining**: The hours left under the Stored Weekly Cap, as defined in REQ-REPORT-04.
- **Hours Exceeded**: The hours above the Stored Weekly Cap, as defined in REQ-REPORT-04.
- **Override Indicator**: The yes/no value of an Employee Row that states whether the Employee has an assignment or a publication covered by an accepted Emergency Override in the Work Week, as defined in REQ-REPORT-06.
- **Display Name**: The full name of a User, resolved at read time and never stored in an Audit Log Entry, according to `security-policies.md`.
- **Deactivated Employee**: An Employee who is soft-deactivated (`is_active = false`), as described under "Data Retention & Soft Deactivation" in `security-policies.md`.
- **Active Employee**: An Employee whose `is_active` value is `true`.
- **Employee Row**: The summary of one Employee for one Work Week, containing the user ID, the Display Name, Total Assigned Hours, the Stored Weekly Cap, Hours Remaining, Hours Exceeded, the number of Holiday Shifts, the Override Indicator and, for a Deactivated Employee, the deactivated marking.
- **Compliance Summary**: The list of Employee Rows for one Work Week, as defined in REQ-REPORT-08.1 (the "compliance summary" of the visibility matrix in `security-policies.md`).
- **Own Row Request**: The request of an Employee for their own Employee Row. It carries no Employee identifier.
- **By-ID Request**: The request for the Employee Row of one Employee identified by user ID. It is an operation of the Shift Manager and the HR Admin.
- **Check Order**: The "Check order" sequence in `structure.md`: `401` → `403` (System Role or CSRF) → `404` → `403` (visibility scope) → `409` → `422`.

## Requirements

### REQ-REPORT-01: Work Week Selection
**Priority:** Must
**User Story:** As a Shift Manager, I want to select a Work Week by its Sunday start date, so that the summary covers exactly one week.

#### Acceptance Criteria
- **REQ-REPORT-01.1 (Event-Driven):** WHEN an authorized user requests an Employee Row or the Compliance Summary for a start date that is a Sunday in the business timezone, THE ShiftFlow System SHALL return the result for the Work Week that starts on that date, as identified under REQ-SCHED-01.6.
- **REQ-REPORT-01.2 (Unwanted):** IF the start date of a summary request is not a Sunday in the business timezone, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR` and return no hours data.
- **REQ-REPORT-01.3 (Unwanted):** IF the start date of a summary request is missing or is not a valid calendar date, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR` and return no hours data.
- **REQ-REPORT-01.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT reject a summary request because the Sunday start date lies in the past or in the future.

**Boundary cases (business timezone `Asia/Jerusalem`):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Start date | Sunday | `2026-12-13` | Summary of the Work Week `2026-12-13` to `2026-12-19` |
| Start date | Saturday before | `2026-12-12` | HTTP `422` `VALIDATION_ERROR` |
| Start date | Monday after | `2026-12-14` | HTTP `422` `VALIDATION_ERROR` |
| Start date | Not a calendar date | `2026-02-30` | HTTP `422` `VALIDATION_ERROR` |
| Start date | Wrong format | `13/12/2026` | HTTP `422` `VALIDATION_ERROR` |
| Start date | Missing | No start date | HTTP `422` `VALIDATION_ERROR` |
| Start date | Sunday far in the future | A Sunday with no Weekly Schedule | HTTP `200`, zero hours (REQ-REPORT-02.3) |

### REQ-REPORT-02: Weekly Schedules That Count
**Priority:** Must
**User Story:** As an HR Admin, I want only published weeks to count, so that unfinished drafts never appear as worked or planned hours.

#### Acceptance Criteria
- **REQ-REPORT-02.1 (Complex):** WHILE the Weekly Schedule of the requested Work Week is in the `PUBLISHED`, `LOCKED` or `COMPLETED` state, WHEN a summary is requested, THE ShiftFlow System SHALL count the Shift Assignments of its Shift Slots, treating the three states alike.
- **REQ-REPORT-02.2 (Complex):** WHILE the Weekly Schedule of the requested Work Week is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, WHEN a summary is requested, THE ShiftFlow System SHALL count none of its Shift Assignments, so that every Employee Row shows zero Total Assigned Hours, zero Holiday Shifts, no Stored Weekly Cap and an Override Indicator of no.
- **REQ-REPORT-02.3 (Unwanted):** IF no Weekly Schedule exists for the requested Work Week, THEN THE ShiftFlow System SHALL respond with HTTP `200` and zero hours as in REQ-REPORT-02.2, and SHALL NOT respond with an error.
- **REQ-REPORT-02.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT let the response of an Employee for a Work Week whose Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state differ from the response for a Work Week with no Weekly Schedule, according to REQ-SCHED-14.1 and the visibility matrix in `security-policies.md`.
- **REQ-REPORT-02.5 (Event-Driven):** WHEN a Weekly Schedule changes to `PUBLISHED`, THE ShiftFlow System SHALL count its Shift Assignments in every summary request made after the change.

**Boundary cases:**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Counted state | `DRAFT` | Employee assigned 8 h in a `DRAFT` schedule | Total 0, no Stored Weekly Cap |
| Counted state | `OPEN_FOR_AVAILABILITY` | Employee assigned 8 h | Total 0, no Stored Weekly Cap |
| Counted state | `PUBLISHED` | Employee assigned 8 h | Total 8 |
| Counted state | `LOCKED` | Employee assigned 8 h | Total 8 |
| Counted state | `COMPLETED` | Employee assigned 8 h | Total 8 |
| Counted state | No Weekly Schedule | Valid Sunday, no schedule | HTTP `200`, zero hours |

### REQ-REPORT-03: Total Assigned Hours
**Priority:** Must
**User Story:** As a Shift Manager, I want each Employee's total assigned hours for the week, so that I can see the workload at a glance.

#### Acceptance Criteria
- **REQ-REPORT-03.1 (Ubiquitous):** THE ShiftFlow System SHALL calculate the Total Assigned Hours of an Employee as the sum of the full durations of the Counted Shift Slots assigned to that Employee, as counted for `R4_WEEKLY_CAP` under REQ-RULE-04.1.
- **REQ-REPORT-03.2 (Ubiquitous):** THE ShiftFlow System SHALL count the full duration of a Shift Slot that crosses midnight into the following Work Week in the Work Week in which it starts, and SHALL count none of its duration in the following Work Week, as specified in REQ-RULE-04.2.
- **REQ-REPORT-03.3 (Ubiquitous):** THE ShiftFlow System SHALL measure durations as elapsed time between UTC timestamps, as specified in REQ-RULE-05.11, and SHALL round Total Assigned Hours to 2 decimal places, as specified in REQ-RULE-06.5.
- **REQ-REPORT-03.4 (Event-Driven):** WHEN an Employee has no Counted Shift Slot in the Work Week, THE ShiftFlow System SHALL show Total Assigned Hours of `0` and SHALL NOT respond with an error.
- **REQ-REPORT-03.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT add the duration of a Shift Slot that has no assigned Employee to the Total Assigned Hours of any Employee.
- **REQ-REPORT-03.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT change the Total Assigned Hours of an Employee because of a Handoff Offer in the `OPEN`, `CLAIMED`, `REJECTED`, `CANCELLED` or `EXPIRED` Handoff State.

**Boundary cases (Counted Schedule; the Work Week starts Sunday `2026-12-13`; business timezone `Asia/Jerusalem`):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Midnight crossing | Ends in the next week | Saturday `2026-12-19` `22:00` to Sunday `2026-12-20` `06:00` (8 h) | 8 h in the Work Week of `2026-12-13`, 0 h in the Work Week of `2026-12-20` |
| Midnight crossing | Starts in the previous week | Same Shift Slot, Employee has no other shift | Row for the Work Week of `2026-12-20` shows `0` |
| Midnight crossing | Added to other hours | 34 h in the week plus the 8 h shift above | Total 42 in the Work Week of `2026-12-13` |
| Rounding | Fraction of an hour | One shift of 8 h 20 min | Total 8.33 |
| No assignment | Employee without shifts | Employee holds no Counted Shift Slot | Total 0 |
| Unassigned slot | Slot without Employee | 8 h Shift Slot, no assigned Employee | Counted for no Employee |

### REQ-REPORT-04: Stored Weekly Cap, Hours Remaining and Hours Exceeded
**Priority:** Must
**User Story:** As an HR Admin, I want each Employee's hours compared with the cap that was in force at publication, so that later policy changes do not rewrite the history of a week.

#### Acceptance Criteria
- **REQ-REPORT-04.1 (Ubiquitous):** THE ShiftFlow System SHALL show in every Employee Row of a Counted Schedule the Stored Weekly Cap, as returned under REQ-SCHED-11.4.
- **REQ-REPORT-04.2 (Event-Driven):** WHEN the Scheduling Policy weekly hour cap has been changed after the Counted Schedule was published, THE ShiftFlow System SHALL still compare Total Assigned Hours with the Stored Weekly Cap and SHALL NOT use the current Scheduling Policy value, as specified in REQ-SCHED-11.2.
- **REQ-REPORT-04.3 (Event-Driven):** WHEN the Total Assigned Hours of an Employee are less than or equal to the Stored Weekly Cap, THE ShiftFlow System SHALL show Hours Remaining as the Stored Weekly Cap minus the Total Assigned Hours and Hours Exceeded as `0`.
- **REQ-REPORT-04.4 (Event-Driven):** WHEN the Total Assigned Hours of an Employee are greater than the Stored Weekly Cap, THE ShiftFlow System SHALL show Hours Exceeded as the Total Assigned Hours minus the Stored Weekly Cap and Hours Remaining as `0`.
- **REQ-REPORT-04.5 (Event-Driven):** WHEN the Total Assigned Hours of an Employee equal the Stored Weekly Cap, THE ShiftFlow System SHALL show Hours Remaining as `0` and Hours Exceeded as `0`, consistent with REQ-RULE-04.4.
- **REQ-REPORT-04.6 (Unwanted):** IF the Work Week has no Counted Schedule, THEN THE ShiftFlow System SHALL show no Stored Weekly Cap, no Hours Remaining and no Hours Exceeded, and SHALL NOT respond with an error.
- **REQ-REPORT-04.7 (Ubiquitous):** THE ShiftFlow System SHALL round the Hours Remaining and the Hours Exceeded to 2 decimal places.
- **REQ-REPORT-04.8 (Ubiquitous):** THE ShiftFlow System SHALL NOT treat Hours Exceeded as a Violation, SHALL NOT block any request because of it, and SHALL NOT change any Shift Assignment because of it.
- **REQ-REPORT-04.9 (Ubiquitous):** THE ShiftFlow System SHALL compare the unrounded Total Assigned Hours with the Stored Weekly Cap, as `R4_WEEKLY_CAP` does under REQ-RULE-04.3 and REQ-RULE-04.4, and SHALL round only the values it shows.

**Boundary cases (Stored Weekly Cap 42, Counted Schedule):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Cap | Just below | Total 41:59 | Total 41.98, Hours Remaining 0.02, Hours Exceeded 0 |
| Cap | Exactly at cap | Total 42:00 | Hours Remaining 0, Hours Exceeded 0 |
| Cap | Just above | Total 42:01 | Total 42.02, Hours Remaining 0, Hours Exceeded 0.02 |
| Cap | Above by seconds | Total 42:00:10 (unrounded 42.0028) | Total shown 42.00, Hours Remaining 0, exceeded (unrounded total is above the cap), Hours Exceeded shown as 0.00 |
| Cap | Zero hours | Employee without shifts | Total 0, Hours Remaining 42, Hours Exceeded 0 |
| Cap changed | Policy lowered after publication | Published with 42, policy now 30, Employee has 40 h | Stored Weekly Cap 42, Hours Remaining 2, Hours Exceeded 0 |
| Cap changed | Policy raised after publication | Published with 30, policy now 42, Employee has 35 h | Stored Weekly Cap 30, Hours Remaining 0, Hours Exceeded 5 |
| No Counted Schedule | `DRAFT` or no Weekly Schedule | Any Employee | No Stored Weekly Cap, no Hours Remaining, no Hours Exceeded |

### REQ-REPORT-05: Holiday Shift Count
**Priority:** Must
**User Story:** As a Shift Manager, I want to see how many holiday shifts each Employee works in the week, so that holiday work is shared in view of everyone.

#### Acceptance Criteria
- **REQ-REPORT-05.1 (Ubiquitous):** THE ShiftFlow System SHALL show in every Employee Row the number of the Employee's Counted Shift Slots that are Holiday Shifts under REQ-HOL-04.1.
- **REQ-REPORT-05.2 (Ubiquitous):** THE ShiftFlow System SHALL decide whether a Counted Shift Slot is a Holiday Shift by its start date in the business timezone, as specified in REQ-HOL-04.2 and REQ-HOL-04.3.
- **REQ-REPORT-05.3 (Ubiquitous):** THE ShiftFlow System SHALL decide the Holiday Shift count with the Holiday Dates stored when the request is made, as specified in REQ-HOL-04.6.
- **REQ-REPORT-05.4 (Unwanted):** IF no Holiday Data is stored for the calendar year of a Counted Shift Slot, THEN THE ShiftFlow System SHALL count that Shift Slot as not a Holiday Shift and SHALL NOT respond with an error, as specified in REQ-HOL-04.7.
- **REQ-REPORT-05.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT change Total Assigned Hours, the Stored Weekly Cap, Hours Remaining or Hours Exceeded because a Shift Slot is a Holiday Shift.
- **REQ-REPORT-05.6 (Event-Driven):** WHEN an Employee has no Counted Shift Slot that is a Holiday Shift, THE ShiftFlow System SHALL show a Holiday Shift count of `0`.

**Boundary cases (business timezone `Asia/Jerusalem`, holiday on date D inside the Work Week, Counted Schedule):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Holiday count | Starts on D | Shift starts D `08:00` | Counted as 1 |
| Holiday count | Crosses midnight out of D | Starts D `22:00`, ends D+1 `06:00` | Counted as 1 |
| Holiday count | Crosses midnight into D | Starts D-1 `22:00`, ends D `06:00` | Counted as 0 |
| Holiday count | Two holiday shifts | Two Counted Shift Slots start on D | Counted as 2 |
| Holiday count | No Holiday Data | No Holiday Data for the year | 0, no error |

### REQ-REPORT-06: Emergency Override Indicator
**Priority:** Should
**User Story:** As an HR Admin, I want to see which Employees have a shift in the week that was saved through an Emergency Override, so that exceptions are visible next to the hours.

#### Acceptance Criteria
- **REQ-REPORT-06.1 (Ubiquitous):** THE ShiftFlow System SHALL show the Override Indicator as yes in an Employee Row when at least one of the Employee's Counted Shift Slot assignments was saved through an accepted Emergency Override under REQ-OVER-08.2, REQ-OVER-08.3 or REQ-OVER-08.4.
- **REQ-REPORT-06.2 (Ubiquitous):** THE ShiftFlow System SHALL show the Override Indicator as no in an Employee Row when none of the Employee's Counted Shift Slot assignments was saved through an accepted Emergency Override and REQ-REPORT-06.7 does not apply to the Employee.
- **REQ-REPORT-06.3 (Event-Driven):** WHEN a Handoff Offer is approved with an accepted Emergency Override under REQ-OVER-08.4, THE ShiftFlow System SHALL show the Override Indicator as yes for the Claimant and SHALL NOT show it as yes for the offering Employee because of that approval.
- **REQ-REPORT-06.4 (Event-Driven):** WHEN a Counted Shift Slot assignment saved through an accepted Emergency Override is later replaced by an assignment saved without an Emergency Override, THE ShiftFlow System SHALL NOT show the Override Indicator as yes for the new assignment.
- **REQ-REPORT-06.5 (Ubiquitous):** THE ShiftFlow System SHALL show only the Override Indicator and SHALL NOT include the Justification or the overridden Rule Codes in an Employee Row.
- **REQ-REPORT-06.6 (Ubiquitous):** THE ShiftFlow System SHALL show the Override Indicator as no in every Employee Row of a Work Week that has no Counted Schedule.
- **REQ-REPORT-06.7 (Event-Driven):** WHEN a Weekly Schedule was published with an accepted Emergency Override under REQ-OVER-08.1, THE ShiftFlow System SHALL show the Override Indicator as yes for that Work Week in the Employee Row of every Employee named in a Violation that the Emergency Override overrode, provided the Employee holds at least one Counted Shift Slot in that Work Week when the request is made.
- **REQ-REPORT-06.8 (Ubiquitous):** THE ShiftFlow System SHALL base the Override Indicator on the current Shift Assignments of the Work Week only, and SHALL NOT keep an Override Indicator of yes for an assignment that was removed or moved to another Employee.
- **REQ-REPORT-06.9 (Event-Driven):** WHEN an Employee makes an Own Row Request, THE ShiftFlow System SHALL show the Override Indicator in that Employee Row, and SHALL NOT show the Justification or the overridden Rule Codes, as specified in REQ-REPORT-06.5.

**Boundary cases (Counted Schedule):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Override Indicator | No override | All assignments saved normally | No |
| Override Indicator | One of several | Employee has five assignments, one saved through an accepted Emergency Override | Yes |
| Override Indicator | Rejected override | Override Request rejected, assignment not saved | No |
| Override Indicator | Handoff approved with override | Claimant, approval under REQ-OVER-08.4 | Yes for the Claimant, unchanged for the offering Employee |
| Override Indicator | Replaced normally | Override-saved assignment replaced by a normal assignment to another Employee | No for the new Employee |
| Override Indicator | Publication with override | Publication under REQ-OVER-08.1 overrode Violations naming Employees A and B; C is not named | Yes for A and B, no for C |
| Override Indicator | Named Employee lost all shifts | Employee A named in an overridden Violation, all of A's assignments in the week later removed | No for A (REQ-REPORT-06.8) |
| Override Indicator | Own row | Employee with an override-saved assignment makes an Own Row Request | Yes, no Justification and no Rule Codes |

### REQ-REPORT-07: Employee Sees Only Their Own Row
**Priority:** Must
**User Story:** As an Employee, I want to see my own weekly hours, so that I know my workload without seeing my coworkers' hours.

#### Acceptance Criteria
- **REQ-REPORT-07.1 (Event-Driven):** WHEN an Employee makes an Own Row Request for a valid Work Week, THE ShiftFlow System SHALL return the Employee Row of that Employee.
- **REQ-REPORT-07.2 (Event-Driven):** WHEN an Employee makes an Own Row Request and has no Counted Shift Slot in the Work Week, THE ShiftFlow System SHALL return an Employee Row with Total Assigned Hours of `0` and a Holiday Shift count of `0`.
- **REQ-REPORT-07.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include in the response to an Employee any hours, Shift Assignment or other data of another Employee, according to REQ-SCHED-14.6 and the visibility matrix row "View assigned shifts & weekly hours" in `security-policies.md`.
- **REQ-REPORT-07.4 (Ubiquitous):** THE ShiftFlow System SHALL identify the Employee of an Own Row Request only from the authenticated User of the session, as specified in REQ-AUTH-11.5 and REQ-AUTH-11.6, and SHALL NOT accept an Employee identifier in an Own Row Request.
- **REQ-REPORT-07.5 (Ubiquitous):** THE ShiftFlow System SHALL give an Employee no By-ID Request, so that an Employee gets their own Employee Row only through the Own Row Request.

### REQ-REPORT-08: Compliance Summary for Shift Manager and HR Admin
**Priority:** Must
**User Story:** As an HR Admin, I want the summary of all Employees for a week, so that I can review workload and exceptions in one place.

#### Acceptance Criteria
- **REQ-REPORT-08.1 (Event-Driven):** WHEN a Shift Manager requests the Compliance Summary for a valid Work Week, THE ShiftFlow System SHALL return one Employee Row for every Active Employee, with Total Assigned Hours of `0` for an Active Employee who has no Counted Shift Slot in the Work Week, and one Employee Row for every Deactivated Employee who has at least one Counted Shift Slot in the Work Week.
- **REQ-REPORT-08.2 (Event-Driven):** WHEN an HR Admin requests the Compliance Summary for a valid Work Week, THE ShiftFlow System SHALL return the same content as for a Shift Manager, as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-REPORT-08.3 (Event-Driven):** WHEN a Shift Manager or an HR Admin makes a By-ID Request for an existing user whose System Role is Employee and for a valid Work Week, THE ShiftFlow System SHALL return the Employee Row of that Employee, including a row of zero hours for an Employee who has no Counted Shift Slot.
- **REQ-REPORT-08.4 (Event-Driven):** WHEN there is no Active Employee and no Deactivated Employee with a Counted Shift Slot in the Work Week, THE ShiftFlow System SHALL return an empty list of Employee Rows with HTTP `200`, and SHALL NOT return an empty list in any other case.
- **REQ-REPORT-08.5 (Ubiquitous):** THE ShiftFlow System SHALL give every Employee Row in the Compliance Summary the same content and the same calculation as the Employee Row returned for that Employee under REQ-REPORT-07.1 and REQ-REPORT-08.3.
- **REQ-REPORT-08.6 (Ubiquitous):** THE ShiftFlow System SHALL give every Employee Row, in every response, the user ID and the Display Name of the Employee, with the Display Name resolved at read time.
- **REQ-REPORT-08.7 (Ubiquitous):** THE ShiftFlow System SHALL mark the Employee Row of a Deactivated Employee as deactivated, in the Compliance Summary and in a By-ID Request, and SHALL NOT mark the Employee Row of an Active Employee.
- **REQ-REPORT-08.8 (Ubiquitous):** THE ShiftFlow System SHALL order the Employee Rows of the Compliance Summary by Display Name, A to Z, and SHALL order Employee Rows with the same Display Name by user ID, ascending.

**Boundary cases (Compliance Summary):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Rows listed | Active Employee, no shifts | Active Employee, no Counted Shift Slot | Row listed with Total `0` |
| Rows listed | Deactivated Employee with shifts | `is_active = false`, one Counted Shift Slot | Row listed, marked deactivated |
| Rows listed | Deactivated Employee, no shifts | `is_active = false`, no Counted Shift Slot | Not listed |
| Rows listed | No Employees at all | No Active Employee, no qualifying Deactivated Employee | HTTP `200`, empty list |
| Rows listed | `DRAFT` week | Valid Sunday, Weekly Schedule in `DRAFT` | Every Active Employee listed with zero hours |
| Order | Display Names | `Dana`, `Avi`, `Chen` | `Avi`, `Chen`, `Dana` |
| Order | Same Display Name | Two Employees named `Avi`, user IDs `2` and `1` | User ID `1` first, then user ID `2` |

### REQ-REPORT-09: Access Control and Error Responses
**Priority:** Must
**User Story:** As an Employee, I want other people's hours to stay private, so that my coworkers and I are protected from unwanted exposure.

#### Acceptance Criteria
- **REQ-REPORT-09.1 (Unwanted):** IF an Employee requests the Compliance Summary, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and the error code `FORBIDDEN` and return no hours data.
- **REQ-REPORT-09.2 (Unwanted):** IF an Employee makes a By-ID Request, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and the error code `FORBIDDEN` and return no data of the requested user, whether or not the requested user exists, because the System Role check precedes `404` in the Check Order.
- **REQ-REPORT-09.3 (Unwanted):** IF a summary request has no valid authentication session, THEN THE ShiftFlow System SHALL reject it with HTTP `401` and the error code `UNAUTHENTICATED`.
- **REQ-REPORT-09.4 (Unwanted):** IF a Shift Manager or an HR Admin makes a By-ID Request for a user who does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404` and the error code `NOT_FOUND`.
- **REQ-REPORT-09.5 (Unwanted):** IF a summary request fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the Check Order, as specified in REQ-AUTH-12.1.
- **REQ-REPORT-09.6 (Ubiquitous):** THE ShiftFlow System SHALL return every `401`, `403`, `404` and `422` response of this specification in the `{"detail": {"code", "message"}}` payload format of `structure.md`, without stack traces, SQL errors or internal paths.
- **REQ-REPORT-09.7 (Ubiquitous):** THE ShiftFlow System SHALL decide the acting User and System Role only from the session of the request, as specified in REQ-AUTH-11.5 and REQ-AUTH-11.6.
- **REQ-REPORT-09.8 (Unwanted):** IF a Shift Manager or an HR Admin makes a By-ID Request for an existing user whose System Role is not Employee, THEN THE ShiftFlow System SHALL reject the request with HTTP `404` and the error code `NOT_FOUND`.
- **REQ-REPORT-09.9 (Unwanted):** IF a Shift Manager or an HR Admin makes an Own Row Request, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and the error code `FORBIDDEN` and return no hours data, because the Own Row Request is an Employee operation and the System Role check precedes `404` and `422` in the Check Order.

**Boundary cases:**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Access | Employee, Own Row Request | Valid Sunday | HTTP `200`, own row only |
| Access | Employee, By-ID Request, existing coworker | Valid Sunday | HTTP `403` `FORBIDDEN` |
| Access | Employee, By-ID Request, own user ID | Valid Sunday | HTTP `403` `FORBIDDEN` |
| Access | Employee, By-ID Request, unknown user | Valid Sunday, user ID that does not exist | HTTP `403` `FORBIDDEN` (not `404`) |
| Access | Employee, Compliance Summary | Valid Sunday | HTTP `403` `FORBIDDEN` |
| Access | Employee, By-ID Request and a Monday date | Existing coworker, start date is a Monday | HTTP `403` `FORBIDDEN` (the `403` precedes the `422` in the Check Order) |
| Access | Employee, Compliance Summary and a Monday date | Start date is a Monday | HTTP `403` `FORBIDDEN` |
| Access | Shift Manager, Compliance Summary | Valid Sunday | HTTP `200` |
| Access | HR Admin, Compliance Summary | Valid Sunday | HTTP `200`, read-only |
| Access | Shift Manager, unknown user | By-ID Request, user ID that does not exist | HTTP `404` `NOT_FOUND` |
| Access | HR Admin, user who is not an Employee | By-ID Request, user ID of a Shift Manager | HTTP `404` `NOT_FOUND` |
| Access | Shift Manager, By-ID Request | Existing Employee, valid Sunday | HTTP `200`, Employee Row |
| Access | Shift Manager, Own Row Request | Valid Sunday | HTTP `403` `FORBIDDEN` |
| Access | HR Admin, Own Row Request and a Monday date | Start date is a Monday | HTTP `403` `FORBIDDEN` (the `403` precedes the `422`) |
| Access | Shift Manager, Monday date | Start date is a Monday | HTTP `422` `VALIDATION_ERROR` |
| Access | No session | Expired or missing session | HTTP `401` `UNAUTHENTICATED` |

### REQ-REPORT-10: Handoff Approval Moves Hours to the Claimant
**Priority:** Must
**User Story:** As a Shift Manager, I want the summary to follow approved handoffs, so that hours are shown for the Employee who now works the shift.

#### Acceptance Criteria
- **REQ-REPORT-10.1 (Event-Driven):** WHEN a Handoff Offer for a Counted Shift Slot is approved, THE ShiftFlow System SHALL count the full duration of that Shift Slot for the Claimant and SHALL NOT count it for the offering Employee in every summary request made after the approval.
- **REQ-REPORT-10.2 (Event-Driven):** WHEN a Handoff Offer for a Counted Shift Slot that is a Holiday Shift is approved, THE ShiftFlow System SHALL count that Holiday Shift for the Claimant and SHALL NOT count it for the offering Employee in every summary request made after the approval.
- **REQ-REPORT-10.3 (Event-Driven):** WHEN a Handoff Offer for a Counted Shift Slot is approved, THE ShiftFlow System SHALL recalculate Hours Remaining and Hours Exceeded of both Employees against the same Stored Weekly Cap.
- **REQ-REPORT-10.4 (Event-Driven):** WHEN the Shift Slot of an approved Handoff Offer starts in a Work Week other than the requested one, THE ShiftFlow System SHALL NOT change the Employee Rows of the requested Work Week.

**Boundary cases (Counted Schedule, Stored Weekly Cap 42):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Handoff | Before approval | Offer `CLAIMED`; offering Employee 40 h, Claimant 36 h | Rows unchanged: 40 and 36 |
| Handoff | After approval of an 8 h shift | Same offer approved | Offering Employee 32 h, Claimant 44 h, Hours Exceeded 2 |
| Handoff | Rejected | Offer `REJECTED` | Rows unchanged |
| Handoff | Approved with override | Approval under REQ-OVER-08.4 | Claimant's Override Indicator is yes |

### REQ-REPORT-11: Read-Only Calculation at Request Time
**Priority:** Must
**User Story:** As an HR Admin, I want the summary always to reflect the stored assignments and never change them, so that I can trust the numbers and the data.

#### Acceptance Criteria
- **REQ-REPORT-11.1 (Event-Driven):** WHEN a summary is requested, THE ShiftFlow System SHALL calculate every value of the response from the Shift Assignments, the Stored Weekly Cap and the Holiday Dates stored at the time of the request.
- **REQ-REPORT-11.2 (Event-Driven):** WHEN a Shift Assignment is saved, replaced or removed, THE ShiftFlow System SHALL show the new state in every summary request made after the change.
- **REQ-REPORT-11.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT change any Shift Assignment, the Scheduling Policy, the Stored Weekly Cap or stored Holiday Data because of a summary request.
- **REQ-REPORT-11.4 (Ubiquitous):** THE ShiftFlow System SHALL change a Lifecycle State because of a summary request only as a SYSTEM Transition under REQ-SCHED-05.
- **REQ-REPORT-11.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT create an Audit Log Entry for the summary request itself, whatever its outcome.

## Out of Scope

- Payroll, salary and tax calculations, and overtime pay calculation.
- Exporting reports (for example CSV, PDF or spreadsheet files).
- Multi-week trends, month totals, year totals and any view that covers more than one Work Week.
- Totals across all Employees (for example a sum of hours of the whole team).
- Evaluation of `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` and Violations (`RULE` spec); this summary only compares hours with the Stored Weekly Cap.
- Changing the Scheduling Policy, the Stored Weekly Cap or any Shift Assignment from the summary (`RULE`, `SCHED` specs).
- Handoff Offer creation, claiming, approval and expiry (`HANDOFF` spec) and Emergency Override approval (`OVER` spec).
- Public holiday retrieval, caching and staleness indication (`HOL` spec).
- Audit Log querying and visibility (`AUDIT` spec).
- Statutory legal compliance (for example the Israeli Hours of Work and Rest Law); the summary reflects internal operational policy only, as stated in `business-rules.md`.
- Two-way swaps, GPS or biometric attendance, external SMS or WhatsApp messaging, multi-branch management, automatic schedule generation and background schedulers, as listed in `product.md`.

## Open Questions

These points are not defined in steering or in the request. They are listed here and not decided. Questions 1-10 of version 1.0 were resolved by team decision and are now covered by the requirements above. Numbers 11 and 12 are kept stable.

11. **Deferred. Response shape, endpoints and DTOs:** URLs, request and response shapes, the date format accepted for the start date, and the display format of hours are not defined and belong to `design.md`.
12. **Boundary review.** The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) is available. Review elapsed hours, daylight saving transitions and the published cap against these criteria using the [review procedure](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md). This feature review remains open.

