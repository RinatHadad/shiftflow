Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-11 | Resolved open questions with team decisions | Team review of v1.0 |
| 2026-12-11 | Initial version of the Public Holidays via `shift-holiday-ops-mcp` requirements. | First requirements draft for the `HOL` domain. |

# Requirements Document

## Introduction

This specification covers the `HOL` domain defined in `spec-conventions.md`: retrieving public holiday dates through the MCP Server `shift-holiday-ops-mcp`, storing them locally, flagging holiday shifts, the fallback to stored data with a non-blocking staleness indicator, and the three read-only MCP tools (public holiday lookup, Staffing Gap check, rule-violation check).

The domain rules are defined in `business-rules.md` ("Public Holiday Tagging & Fallback", "Timezone, Work Week & Shift Boundaries", "Schedule Lifecycle & Staffing Gaps", "Canonical Scheduling Rules (R1–R4)"). Authentication, privacy, untrusted-data and read-only rules are defined in `security-policies.md` and `mcp-integration.md`. HTTP status codes, "Common error codes" and "Check order" are defined in `structure.md`. This document references them and does not redefine them.

Three other specifications are referenced and not restated:

- `weekly-schedule` (`.kiro/specs/weekly-schedule/requirements.md`): schedule creation succeeds when holiday retrieval fails (REQ-SCHED-01.9), the Staffing Gaps view (REQ-SCHED-13) and schedule visibility (REQ-SCHED-14).
- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): whole-schedule validation (REQ-RULE-05.2) and the Violation format (REQ-RULE-06).
- `auth-and-roles` (`.kiro/specs/auth-and-roles/requirements.md`): authentication, CSRF and role guards for the backend API (REQ-AUTH-10, REQ-AUTH-11, REQ-AUTH-12).

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, together with the MCP Server, as seen by the web frontend, the backend itself acting as MCP client, and Kiro.
- **MCP Server**: The standalone service `shift-holiday-ops-mcp` described in `mcp-integration.md`.
- **MCP Tool**: One of the three tools of the MCP Server: the Holiday Lookup Tool, the Staffing Gap Check Tool, the Rule Violation Check Tool.
- **Holiday Lookup Tool**: The MCP Tool that returns the public holidays of Israel, each with its date and English name, for a date range. It is used by the backend and by Kiro.
- **Staffing Gap Check Tool**: The MCP Tool that returns the Staffing Gaps of a Weekly Schedule. It is used by Kiro.
- **Rule Violation Check Tool**: The MCP Tool that returns the Violations of a Weekly Schedule. It is used by Kiro.
- **MCP Token**: The environment-configured authentication token that every MCP request must carry, as defined in `mcp-integration.md`.
- **Holiday Provider**: The Public Holiday Service defined in `product.md`, the external source of public holiday dates.
- **Holiday Date**: A calendar date in the business timezone on which a Public Holiday falls.
- **Holiday Data**: The set of Holiday Dates stored locally for one calendar year, together with the time and outcome of the latest Retrieval Attempt for that year.
- **Retrieval Attempt**: One attempt by the backend, through the Holiday Lookup Tool, to obtain the Holiday Dates of one calendar year. A Weekly Schedule creation or a Manual Refresh starts it.
- **Failed Retrieval Attempt**: A Retrieval Attempt that does not end with validated Holiday Dates stored. Causes are: the Holiday Provider does not respond within 5 seconds, the Holiday Provider is unavailable, the returned data is rejected by validation, the MCP Server cannot be reached or rejects the MCP Token, or the backend's call to the MCP Server does not complete within 8 seconds.
- **Stale**: The state of the Holiday Data of a calendar year as defined in "Public Holiday Tagging & Fallback" in `business-rules.md`: the last Retrieval Attempt for that year failed, or the last successful retrieval for that year is more than 30 days old.
- **Fresh Holiday Data**: Holiday Data of a calendar year that has at least one successful retrieval and is not Stale.
- **Manual Refresh**: A Shift Manager action that starts a Retrieval Attempt for one calendar year regardless of whether Fresh Holiday Data exists.
- **Holiday Shift**: A Shift Slot whose start date in the business timezone is a Holiday Date.
- **Staleness Indicator**: The non-blocking indication, defined in `business-rules.md`, that Holiday Data is Stale.
- **No-Data Warning**: The non-blocking warning that no Holiday Data is stored for a calendar year.
- **Work Week**, **Lifecycle State**, **SYSTEM Transition**, **Violation**, **Validation Finding**: As defined in the glossaries of `weekly-schedule` and `rule-engine`.
- **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Staffing Gap**, **Job Role**, **Public Holiday**, **Scheduling Policy**, **Audit Log Entry**, **Employee**, **Shift Manager**, **HR Admin**: As defined in the glossary of `product.md`.

## Requirements

### REQ-HOL-01: Holiday Retrieval at Weekly Schedule Creation
**Priority:** Must
**User Story:** As a Shift Manager, I want public holidays loaded when I create a Weekly Schedule, so that holiday shifts are flagged without extra steps.

#### Acceptance Criteria
- **REQ-HOL-01.1 (Event-Driven):** WHEN a Weekly Schedule is created under REQ-SCHED-01.1, THE ShiftFlow System SHALL determine the calendar year or years covered by the Work Week from the dates Sunday through Saturday in the business timezone.
- **REQ-HOL-01.2 (Event-Driven):** WHEN a Weekly Schedule is created and a covered calendar year has no Fresh Holiday Data, THE ShiftFlow System SHALL make a Retrieval Attempt for that calendar year.
- **REQ-HOL-01.3 (Event-Driven):** WHEN a Weekly Schedule is created and a covered calendar year has Fresh Holiday Data, THE ShiftFlow System SHALL NOT make a Retrieval Attempt for that calendar year.
- **REQ-HOL-01.4 (Event-Driven):** WHEN a Weekly Schedule is created and its Work Week spans two calendar years, THE ShiftFlow System SHALL evaluate freshness and make any Retrieval Attempt separately for each of the two calendar years.
- **REQ-HOL-01.5 (Event-Driven):** WHEN a Weekly Schedule is created and the Retrieval Attempt for one of two covered calendar years fails, THE ShiftFlow System SHALL keep the outcome of the other calendar year independent, so that its validated Holiday Dates are stored and its staleness is evaluated on its own.
- **REQ-HOL-01.6 (Unwanted):** IF a Weekly Schedule creation request is rejected, THEN THE ShiftFlow System SHALL make no Retrieval Attempt for that request.
- **REQ-HOL-01.7 (Ubiquitous):** THE ShiftFlow System SHALL make every Retrieval Attempt through the Holiday Lookup Tool and SHALL NOT let the backend request holiday data directly from the Holiday Provider.
- **REQ-HOL-01.8 (Event-Driven):** WHEN a Retrieval Attempt started by a Weekly Schedule creation fails, THE ShiftFlow System SHALL complete the creation as specified in REQ-SCHED-01.9 and apply REQ-HOL-05.
- **REQ-HOL-01.9 (Ubiquitous):** THE ShiftFlow System SHALL treat the Holiday Data of a calendar year that was never successfully retrieved as not Fresh Holiday Data.
- **REQ-HOL-01.10 (Ubiquitous):** THE ShiftFlow System SHALL treat a Retrieval Attempt whose result is rejected by validation as a Failed Retrieval Attempt, as specified in REQ-HOL-03.4.

**Boundary cases (business timezone `Asia/Jerusalem`):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Covered years | Week inside one year | Work Week Sunday 2026-12-20 to Saturday 2026-12-26 | Covered year: 2026 only |
| Covered years | Week spans two years | Work Week Sunday 2026-12-27 to Saturday 2027-01-02 | Covered years: 2026 and 2027, each evaluated separately |
| Covered years | Both years Fresh | Spanning week; 2026 and 2027 both have Fresh Holiday Data | No Retrieval Attempt |
| Covered years | One year Fresh | Spanning week; 2026 Fresh, 2027 has no Holiday Data | Retrieval Attempt for 2027 only |
| Covered years | One year fails | Spanning week; 2026 retrieval succeeds, 2027 retrieval fails | 2026 stored; 2027 follows REQ-HOL-05; Weekly Schedule created |
| Freshness | Never retrieved | Covered year has no successful retrieval | Not fresh; Retrieval Attempt made |
| Freshness | Retrieved and not Stale | Covered year has a successful retrieval and is not Stale | Fresh; no Retrieval Attempt |

### REQ-HOL-02: Manual Holiday Refresh
**Priority:** Must
**User Story:** As a Shift Manager, I want to refresh the public holidays of a year on demand, so that I can update holiday data without waiting for the next Weekly Schedule creation.

#### Acceptance Criteria
- **REQ-HOL-02.1 (Event-Driven):** WHEN a Shift Manager triggers a Manual Refresh for a valid calendar year, THE ShiftFlow System SHALL make a Retrieval Attempt for that calendar year, whether or not Fresh Holiday Data exists.
- **REQ-HOL-02.2 (Event-Driven):** WHEN a Manual Refresh ends with validated Holiday Dates, THE ShiftFlow System SHALL store them as specified in REQ-HOL-03 and tell the Shift Manager that the refresh succeeded.
- **REQ-HOL-02.3 (Unwanted):** IF the Retrieval Attempt of a Manual Refresh fails, THEN THE ShiftFlow System SHALL respond with HTTP `200` and a failed outcome, keep the stored Holiday Data unchanged, and apply REQ-HOL-05, because the request itself is valid and scheduling is never blocked.
- **REQ-HOL-02.4 (Unwanted):** IF the calendar year of a Manual Refresh request is missing or invalid, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and error code `VALIDATION_ERROR`, make no Retrieval Attempt and keep the stored Holiday Data unchanged.
- **REQ-HOL-02.5 (Unwanted):** IF an Employee or an HR Admin triggers a Manual Refresh, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and error code `FORBIDDEN`, and make no Retrieval Attempt, according to the visibility matrix in `security-policies.md`.
- **REQ-HOL-02.6 (Unwanted):** IF a Manual Refresh request has no valid authentication session, THEN THE ShiftFlow System SHALL reject it with HTTP `401` and error code `UNAUTHENTICATED`, and make no Retrieval Attempt.
- **REQ-HOL-02.7 (Unwanted):** IF a Manual Refresh request has a missing or invalid `X-CSRF-Token`, THEN THE ShiftFlow System SHALL reject it with HTTP `403` and error code `CSRF_FAILED`, and make no Retrieval Attempt.
- **REQ-HOL-02.8 (Unwanted):** IF a Manual Refresh request fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the order defined in "Check order" in `structure.md`.
- **REQ-HOL-02.9 (Ubiquitous):** THE ShiftFlow System SHALL accept a Manual Refresh regardless of the Lifecycle State of any Weekly Schedule.
- **REQ-HOL-02.10 (Ubiquitous):** THE ShiftFlow System SHALL accept as a valid calendar year of a Manual Refresh only a whole year from 2000 to 2100 inclusive.
- **REQ-HOL-02.11 (Ubiquitous):** THE ShiftFlow System SHALL NOT write an Audit Log Entry for a Manual Refresh, whatever its outcome.

**Boundary cases (calendar year of a Manual Refresh):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Calendar year | Below the range | `1999` | `422` `VALIDATION_ERROR`; no Retrieval Attempt |
| Calendar year | Lowest valid | `2000` | Retrieval Attempt made |
| Calendar year | Highest valid | `2100` | Retrieval Attempt made |
| Calendar year | Above the range | `2101` | `422` `VALIDATION_ERROR`; no Retrieval Attempt |
| Manual Refresh | Provider failure | Valid year, Retrieval Attempt fails | `200` with failed outcome; stored data unchanged |

### REQ-HOL-03: Storage and Validation of Retrieved Holiday Data
**Priority:** Must
**User Story:** As a Shift Manager, I want only valid holiday data stored, so that a faulty provider response never corrupts the holiday flags.

#### Acceptance Criteria
- **REQ-HOL-03.1 (Event-Driven):** WHEN the backend receives a result from the Holiday Lookup Tool, THE ShiftFlow System SHALL validate the types, date formats and bounds of the result before storing or displaying any part of it.
- **REQ-HOL-03.2 (Event-Driven):** WHEN a result passes validation, THE ShiftFlow System SHALL store its Holiday Dates as the Holiday Data of the requested calendar year and record the time of this successful retrieval.
- **REQ-HOL-03.3 (Unwanted):** IF a result contains a value that is not a valid date, a value of the wrong type, a missing required field, or a Holiday Date outside the requested calendar year, THEN THE ShiftFlow System SHALL reject the whole result, store nothing from it and keep the stored Holiday Data unchanged.
- **REQ-HOL-03.4 (Unwanted):** IF a result is rejected by validation, THEN THE ShiftFlow System SHALL treat the Retrieval Attempt as a Failed Retrieval Attempt and apply REQ-HOL-05.
- **REQ-HOL-03.5 (Ubiquitous):** THE ShiftFlow System SHALL store each Holiday Date at most once.
- **REQ-HOL-03.6 (Event-Driven):** WHEN a validated result contains no Holiday Dates, THE ShiftFlow System SHALL store it as a successful retrieval with no Holiday Dates for that calendar year.
- **REQ-HOL-03.7 (Ubiquitous):** THE ShiftFlow System SHALL treat every value received from the Holiday Lookup Tool as untrusted data, according to `security-policies.md`.
- **REQ-HOL-03.8 (Event-Driven):** WHEN a Retrieval Attempt for a calendar year succeeds, THE ShiftFlow System SHALL replace all stored Holiday Dates of that calendar year with the Holiday Dates of the validated result, so that a Holiday Date missing from the result is no longer stored.
- **REQ-HOL-03.9 (Event-Driven):** WHEN two Retrieval Attempts for the same calendar year run at the same time, THE ShiftFlow System SHALL let both run to completion and SHALL store the data of the one that finishes last.
- **REQ-HOL-03.10 (Event-Driven):** WHEN two Retrieval Attempts for the same calendar year run at the same time, THE ShiftFlow System SHALL return no error to the user of either request because of the other Retrieval Attempt.

### REQ-HOL-04: Holiday Shift Flagging
**Priority:** Must
**User Story:** As a Shift Manager, I want Shift Slots on public holidays flagged, so that I can plan around holidays.

#### Acceptance Criteria
- **REQ-HOL-04.1 (Ubiquitous):** THE ShiftFlow System SHALL flag a Shift Slot as a Holiday Shift when its start date in the business timezone is a stored Holiday Date.
- **REQ-HOL-04.2 (Ubiquitous):** THE ShiftFlow System SHALL use the start date of a Shift Slot, so that a Shift Slot that starts on a Holiday Date and ends after midnight is a Holiday Shift.
- **REQ-HOL-04.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT flag a Shift Slot that starts before a Holiday Date and ends on that Holiday Date.
- **REQ-HOL-04.4 (Ubiquitous):** THE ShiftFlow System SHALL show the Holiday Shift flag wherever a Shift Slot is shown.
- **REQ-HOL-04.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT change through the Holiday Shift flag which Shift Slots or which fields a user may see under REQ-SCHED-14 and `security-policies.md`.
- **REQ-HOL-04.6 (Event-Driven):** WHEN stored Holiday Dates change, THE ShiftFlow System SHALL apply the changed Holiday Dates to the next display of every Shift Slot, without changing the Lifecycle State, the Shift Slots or the Shift Assignments of any Weekly Schedule.
- **REQ-HOL-04.7 (Unwanted):** IF no Holiday Data is stored for the calendar year of a Shift Slot's start date, THEN THE ShiftFlow System SHALL show the Shift Slot without the Holiday Shift flag and without an error.
- **REQ-HOL-04.8 (Ubiquitous):** THE ShiftFlow System SHALL determine the start date by converting the UTC start time of the Shift Slot to the business timezone.

**Boundary cases (business timezone `Asia/Jerusalem`, holiday on date D):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Flagging | Starts on D | Shift Slot starts D `08:00` local | Holiday Shift |
| Flagging | Last minute before D | Shift Slot starts D-1 `23:59` local | Not a Holiday Shift |
| Flagging | First minute of D | Shift Slot starts D `00:00` local | Holiday Shift |
| Flagging | Crosses midnight out of D | Starts D `22:00`, ends D+1 `06:00` | Holiday Shift |
| Flagging | Crosses midnight into D | Starts D-1 `22:00`, ends D `06:00` | Not a Holiday Shift |
| Flagging | UTC date differs from local date | Start D-1 `21:30` UTC, local time D `00:30` (UTC+3) | Holiday Shift (local start date is D) |
| Flagging | No Holiday Data | No Holiday Data stored for the year of the start date | Not flagged, no error |

### REQ-HOL-05: Fallback to Stored Data and Staleness Indicator
**Priority:** Must
**User Story:** As a Shift Manager, I want to keep planning with stored holiday data when the provider is unavailable, so that holiday outages never stop my work.

#### Acceptance Criteria
- **REQ-HOL-05.1 (Ubiquitous):** THE ShiftFlow System SHALL evaluate Stale for each calendar year separately, exactly as defined in "Public Holiday Tagging & Fallback" in `business-rules.md`.
- **REQ-HOL-05.2 (Event-Driven):** WHEN a Failed Retrieval Attempt occurs for a calendar year that has stored Holiday Data, THE ShiftFlow System SHALL keep using the stored Holiday Dates for flagging.
- **REQ-HOL-05.3 (Complex):** WHILE the Holiday Data of a calendar year is Stale, WHEN a Shift Manager or an HR Admin views a Weekly Schedule whose Work Week covers that calendar year, THE ShiftFlow System SHALL show the Staleness Indicator naming that calendar year.
- **REQ-HOL-05.4 (Complex):** WHILE the Holiday Data of every calendar year covered by a Weekly Schedule is not Stale, WHEN a Shift Manager or an HR Admin views that Weekly Schedule, THE ShiftFlow System SHALL NOT show the Staleness Indicator.
- **REQ-HOL-05.5 (Event-Driven):** WHEN the last Retrieval Attempt for a calendar year failed, THE ShiftFlow System SHALL treat the Holiday Data of that year as Stale however recent the last successful retrieval is.
- **REQ-HOL-05.6 (Event-Driven):** WHEN the last Retrieval Attempt for a calendar year succeeded and the last successful retrieval is exactly 30 days old or less, THE ShiftFlow System SHALL treat the Holiday Data of that year as not Stale.
- **REQ-HOL-05.7 (Event-Driven):** WHEN the last Retrieval Attempt for a calendar year succeeded and the last successful retrieval is more than 30 days old, THE ShiftFlow System SHALL treat the Holiday Data of that year as Stale.
- **REQ-HOL-05.8 (Event-Driven):** WHEN a later Retrieval Attempt for a calendar year succeeds, THE ShiftFlow System SHALL stop treating the Holiday Data of that year as Stale and stop showing the Staleness Indicator and the No-Data Warning for that year.
- **REQ-HOL-05.9 (Unwanted):** IF a Retrieval Attempt for a calendar year fails and no Holiday Data is stored for that year, THEN THE ShiftFlow System SHALL show the No-Data Warning naming that calendar year to a Shift Manager or an HR Admin, show Shift Slots without Holiday Shift flags for that year, and continue the requested action.
- **REQ-HOL-05.10 (Ubiquitous):** THE ShiftFlow System SHALL evaluate Stale on read, using the current time, and SHALL NOT use a background scheduler or polling to retrieve or refresh Holiday Data.
- **REQ-HOL-05.11 (Ubiquitous):** THE ShiftFlow System SHALL show the Staleness Indicator and the No-Data Warning as non-blocking, so that every action available without them remains available with them.
- **REQ-HOL-05.12 (Ubiquitous):** THE ShiftFlow System SHALL NOT show the Staleness Indicator or the No-Data Warning to an Employee, and SHALL show the Employee the Holiday Shift flag only, according to the visibility matrix in `security-policies.md`.
- **REQ-HOL-05.13 (Ubiquitous):** THE ShiftFlow System SHALL show the Staleness Indicator and the No-Data Warning to an HR Admin as read-only, without any option to refresh.

**Boundary cases (staleness, per calendar year, current time N):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Stale | Exactly 30 days | Last attempt succeeded at N minus 30 days 0 seconds | Not Stale |
| Stale | 30 days and one second | Last attempt succeeded at N minus 30 days 1 second | Stale |
| Stale | One second under 30 days | Last attempt succeeded at N minus 29 days 23 hours 59 minutes 59 seconds | Not Stale |
| Stale | Last attempt failed, recent success | Success 1 day ago, later attempt failed | Stale |
| Stale | Failure then success | Attempt failed, next attempt succeeded just now | Not Stale |
| Stale | Two years, one Stale | Spanning week; 2026 Stale, 2027 not Stale | Indicator names 2026 only |
| No data | Provider down, nothing stored | Failed Retrieval Attempt, no Holiday Data for the year | No-Data Warning; creation succeeds; no Holiday Shift flags |

### REQ-HOL-06: Scheduling Is Never Blocked by Holiday State
**Priority:** Must
**User Story:** As a Shift Manager, I want scheduling to continue whatever the holiday service does, so that an outage never stops me from publishing a schedule.

#### Acceptance Criteria
- **REQ-HOL-06.1 (Unwanted):** IF a Retrieval Attempt started by a Weekly Schedule creation fails, THEN THE ShiftFlow System SHALL create the Weekly Schedule with the same result as REQ-SCHED-01.1.
- **REQ-HOL-06.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT reject or delay a scheduling request because Holiday Data is Stale, missing or being retrieved.
- **REQ-HOL-06.3 (Ubiquitous):** THE ShiftFlow System SHALL return the same Violations for a Weekly Schedule whatever its Holiday Data, because a Holiday Shift has no effect on `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`.
- **REQ-HOL-06.4 (Unwanted):** IF the MCP Server cannot be reached or rejects the MCP Token sent by the backend, THEN THE ShiftFlow System SHALL treat the Retrieval Attempt as a Failed Retrieval Attempt and continue the requested action.
- **REQ-HOL-06.5 (Unwanted):** IF no response of the Holiday Provider has arrived before 5 seconds have elapsed, THEN THE ShiftFlow System SHALL treat the Retrieval Attempt as a Failed Retrieval Attempt and continue the requested action.
- **REQ-HOL-06.6 (Ubiquitous):** THE ShiftFlow System SHALL keep every Lifecycle State transition independent of Holiday Data.
- **REQ-HOL-06.7 (Unwanted):** IF the backend's call to the MCP Server does not complete within 8 seconds, THEN THE ShiftFlow System SHALL end the call, treat the Retrieval Attempt as a Failed Retrieval Attempt and continue the requested action.

### REQ-HOL-07: Outbound Request Data Minimization
**Priority:** Must
**User Story:** As an Employee, I want no personal data sent to outside services, so that my privacy is protected when holidays are retrieved.

#### Acceptance Criteria
- **REQ-HOL-07.1 (Ubiquitous):** THE ShiftFlow System SHALL send from the backend to the MCP Server only a date range, country/region parameters and the MCP Token.
- **REQ-HOL-07.2 (Ubiquitous):** THE ShiftFlow System SHALL send from the MCP Server to the Holiday Provider only a date range and country/region parameters.
- **REQ-HOL-07.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include in any outbound holiday request an Employee name, email address, user identifier, Shift Slot, Shift Assignment or Weekly Schedule detail.
- **REQ-HOL-07.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT include the MCP Token in any request to the Holiday Provider.

### REQ-HOL-08: MCP Server Authentication
**Priority:** Must
**User Story:** As an HR Admin, I want every MCP request authenticated, so that only the backend and Kiro can read schedule data through the MCP Server.

#### Acceptance Criteria
- **REQ-HOL-08.1 (Event-Driven):** WHEN a request to any MCP Tool carries a valid MCP Token, THE ShiftFlow System SHALL process the request.
- **REQ-HOL-08.2 (Unwanted):** IF a request to any MCP Tool carries no MCP Token, THEN THE ShiftFlow System SHALL reject the request with HTTP `401` before any MCP Tool runs, and return no Holiday Data and no schedule data.
- **REQ-HOL-08.3 (Unwanted):** IF a request to any MCP Tool carries an empty or incorrect MCP Token, THEN THE ShiftFlow System SHALL reject the request with HTTP `401` before any MCP Tool runs, and return no Holiday Data and no schedule data.
- **REQ-HOL-08.4 (Unwanted):** IF a request is rejected for its MCP Token, THEN THE ShiftFlow System SHALL send no request to the Holiday Provider for it.
- **REQ-HOL-08.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT include stack traces, SQL errors or internal paths in a rejection for the MCP Token.
- **REQ-HOL-08.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT make the MCP Server reachable from the public internet, and SHALL limit its reachability to the backend and to Kiro development tools.

**Boundary cases:**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| MCP Token | Missing | No token | HTTP `401`; no tool executed |
| MCP Token | Empty | Empty token value | HTTP `401`; no tool executed |
| MCP Token | Wrong | Value differs from the configured token | HTTP `401`; no tool executed |
| MCP Token | Valid | Configured token | Processed |

### REQ-HOL-09: MCP Read-Only Enforcement
**Priority:** Must
**User Story:** As a Shift Manager, I want the MCP Server to be unable to change data, so that diagnostics and holiday lookups can never alter a schedule.

#### Acceptance Criteria
- **REQ-HOL-09.1 (Ubiquitous):** THE ShiftFlow System SHALL expose only the Holiday Lookup Tool, the Staffing Gap Check Tool and the Rule Violation Check Tool through the MCP Server, and none of them SHALL change data.
- **REQ-HOL-09.2 (Unwanted):** IF a request attempts to change data through the MCP Server, including a call to a tool that does not exist or input meant to modify data, THEN THE ShiftFlow System SHALL reject the request and leave all stored data unchanged.
- **REQ-HOL-09.3 (Event-Driven):** WHEN any MCP Tool is called, THE ShiftFlow System SHALL leave Weekly Schedules, Lifecycle States, Shift Slots, Shift Assignments, the Scheduling Policy, stored Holiday Data and Audit Log Entries unchanged.
- **REQ-HOL-09.4 (Event-Driven):** WHEN the Holiday Lookup Tool returns holiday dates, THE ShiftFlow System SHALL leave storing them to the backend and SHALL NOT store them in the MCP Server.
- **REQ-HOL-09.5 (Ubiquitous):** THE ShiftFlow System SHALL enforce the read-only boundary for the MCP Server independently of the code of the MCP Tools, as required by `security-policies.md`, so that a defect in an MCP Tool cannot change data.
- **REQ-HOL-09.6 (Event-Driven):** WHEN an MCP Tool is called for a Weekly Schedule whose SYSTEM Transition is due, THE ShiftFlow System SHALL NOT save the SYSTEM Transition and SHALL NOT write an Audit Log Entry.

### REQ-HOL-10: Public Holiday Lookup Tool
**Priority:** Must
**User Story:** As a Shift Manager, I want the lookup tool to return public holiday dates reliably, so that the backend and Kiro receive the same trusted result.

#### Acceptance Criteria
- **REQ-HOL-10.1 (Event-Driven):** WHEN the Holiday Lookup Tool is called with a valid date range, THE ShiftFlow System SHALL return the Holiday Dates within that date range, retrieved from the Holiday Provider.
- **REQ-HOL-10.2 (Event-Driven):** WHEN the Holiday Provider returns no holiday within the date range, THE ShiftFlow System SHALL return an empty list of Holiday Dates and no error.
- **REQ-HOL-10.3 (Event-Driven):** WHEN the date range of a call spans two calendar years, THE ShiftFlow System SHALL return the Holiday Dates of both calendar years within the date range.
- **REQ-HOL-10.4 (Unwanted):** IF no response of the Holiday Provider has arrived before 5 seconds have elapsed, THEN THE ShiftFlow System SHALL end the provider call and return an error result with the code `PROVIDER_ERROR` and no Holiday Dates.
- **REQ-HOL-10.5 (Unwanted):** IF the Holiday Provider is unavailable or answers with an error, THEN THE ShiftFlow System SHALL return an error result with the code `PROVIDER_ERROR` and no Holiday Dates.
- **REQ-HOL-10.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT retry a request to the Holiday Provider within a single call of the Holiday Lookup Tool.
- **REQ-HOL-10.7 (Unwanted):** IF the Holiday Provider returns data that fails validation, THEN THE ShiftFlow System SHALL return an error result with the code `PROVIDER_ERROR` and none of the received data.
- **REQ-HOL-10.8 (Unwanted):** IF the year or the date range of a call is invalid, THEN THE ShiftFlow System SHALL reject the call with an error result with the code `VALIDATION_ERROR` and send no request to the Holiday Provider.
- **REQ-HOL-10.9 (Ubiquitous):** THE ShiftFlow System SHALL return the same result for the same input to the backend and to Kiro.
- **REQ-HOL-10.10 (Ubiquitous):** THE ShiftFlow System SHALL return for each holiday its date and its English name.
- **REQ-HOL-10.11 (Ubiquitous):** THE ShiftFlow System SHALL return Holiday Dates for Israel only and SHALL NOT use a region parameter.
- **REQ-HOL-10.12 (Ubiquitous):** THE ShiftFlow System SHALL accept as valid calendar years of a date range only years from 2000 to 2100 inclusive.
- **REQ-HOL-10.13 (Ubiquitous):** THE ShiftFlow System SHALL accept a date range of at most 366 days, counting the start date and the end date, and SHALL accept a date range whose start date equals its end date.
- **REQ-HOL-10.14 (Unwanted):** IF the start date of a date range is later than its end date, THEN THE ShiftFlow System SHALL reject the call as specified in REQ-HOL-10.8.

**Boundary cases (inputs of the Holiday Lookup Tool):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Date range | Not a date | Start `2026-13-40` | Validation error; no provider request |
| Date range | Wrong format | Start `11/12/2026` | Validation error; no provider request |
| Date range | End before start | Start `2026-12-31`, end `2026-12-01` | Validation error; no provider request |
| Date range | Two years | Start `2026-12-27`, end `2027-01-02` | Holiday Dates of 2026 and 2027 within the range |
| Date range | Start equals end | Start `2026-12-01`, end `2026-12-01` | Valid; holidays of that day |
| Date range | Longest valid | Start `2028-01-01`, end `2028-12-31` (366 days, leap year) | Valid |
| Date range | Too long | Start `2028-01-01`, end `2029-01-01` (367 days) | `VALIDATION_ERROR`; no provider request |
| Year | Below the range | Start `1999-12-31` | `VALIDATION_ERROR`; no provider request |
| Year | Lowest valid | Start `2000-01-01` | Valid |
| Year | Highest valid | End `2100-12-31` | Valid |
| Year | Above the range | End `2101-01-01` | `VALIDATION_ERROR`; no provider request |
| Year | Invalid | Year `0000` or non-numeric | `VALIDATION_ERROR`; no provider request |
| Provider | Response before the limit | Response arrives at 4.999 seconds | Processed |
| Provider | Timeout | Response not arrived before 5 seconds, including at exactly 5.000 seconds | `PROVIDER_ERROR`; one provider request only |
| Provider | Malformed | Provider returns a value that is not a date | `PROVIDER_ERROR`; none of the data returned |
| Result | Fields | Valid call | Each holiday has a date and an English name |

### REQ-HOL-11: MCP Input Validation and Untrusted Output
**Priority:** Must
**User Story:** As a developer using Kiro, I want tool input validated and tool output handled as data, so that a bad input or a hostile text cannot cause harm.

#### Acceptance Criteria
- **REQ-HOL-11.1 (Ubiquitous):** THE ShiftFlow System SHALL validate the types, formats and bounds of every MCP Tool input before accessing any stored data or calling the Holiday Provider.
- **REQ-HOL-11.2 (Unwanted):** IF an input of an MCP Tool is missing or invalid, THEN THE ShiftFlow System SHALL return an error result with the code `VALIDATION_ERROR` and access no stored data and no Holiday Provider.
- **REQ-HOL-11.3 (Ubiquitous):** THE ShiftFlow System SHALL treat every value received from the Holiday Provider as untrusted data and validate its types, date formats and bounds before returning it from an MCP Tool.
- **REQ-HOL-11.4 (Ubiquitous):** THE ShiftFlow System SHALL return in an MCP Tool result only the fields defined for that tool and SHALL discard any other content received from the Holiday Provider.
- **REQ-HOL-11.5 (Ubiquitous):** THE ShiftFlow System SHALL return MCP Tool results as data, containing no instruction text added by ShiftFlow.
- **REQ-HOL-11.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT include stack traces, SQL errors or internal paths in an MCP Tool error result.
- **REQ-HOL-11.7 (Ubiquitous):** THE ShiftFlow System SHALL use for every MCP Tool error result one of the codes `VALIDATION_ERROR`, `NOT_FOUND` or `PROVIDER_ERROR`, and no internal details.

### REQ-HOL-12: Staffing Gap Check Tool
**Priority:** Must
**User Story:** As a developer using Kiro, I want to check the Staffing Gaps of a Weekly Schedule, so that I can verify schedules while developing and testing.

#### Acceptance Criteria
- **REQ-HOL-12.1 (Event-Driven):** WHEN the Staffing Gap Check Tool is called with the identifier of an existing Weekly Schedule, THE ShiftFlow System SHALL return the same Staffing Gaps as REQ-SCHED-13.1 to REQ-SCHED-13.4 for that Weekly Schedule.
- **REQ-HOL-12.2 (Event-Driven):** WHEN every Shift Slot of the Weekly Schedule in the `PUBLISHED` or `LOCKED` state has an assigned Employee, THE ShiftFlow System SHALL return an empty list of Staffing Gaps.
- **REQ-HOL-12.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT report a Shift Slot of a Weekly Schedule in the `DRAFT`, `OPEN_FOR_AVAILABILITY` or `COMPLETED` state as a Staffing Gap.
- **REQ-HOL-12.4 (Unwanted):** IF the Weekly Schedule identified in the call does not exist, THEN THE ShiftFlow System SHALL return an error result with the code `NOT_FOUND` and no schedule data.
- **REQ-HOL-12.5 (Unwanted):** IF the Weekly Schedule identifier of the call is missing or not a valid identifier, THEN THE ShiftFlow System SHALL return a validation error as specified in REQ-HOL-11.2.
- **REQ-HOL-12.6 (Event-Driven):** WHEN a Shift Assignment has changed before a call, THE ShiftFlow System SHALL base the result on the Shift Assignments stored at the time of the call.
- **REQ-HOL-12.7 (Event-Driven):** WHEN the Staffing Gap Check Tool is called, THE ShiftFlow System SHALL evaluate the Lifecycle State that is due at the time of the call, without saving it as specified in REQ-HOL-09.6.

### REQ-HOL-13: Rule Violation Check Tool
**Priority:** Must
**User Story:** As a developer using Kiro, I want to check the rule violations of a Weekly Schedule, so that I can verify scheduling rules while developing and testing.

#### Acceptance Criteria
- **REQ-HOL-13.1 (Event-Driven):** WHEN the Rule Violation Check Tool is called with the identifier of an existing Weekly Schedule, THE ShiftFlow System SHALL return every Violation of the whole-schedule validation specified in REQ-RULE-05.2.
- **REQ-HOL-13.2 (Ubiquitous):** THE ShiftFlow System SHALL give each returned Violation the fields and rounding specified in REQ-RULE-06.
- **REQ-HOL-13.3 (Event-Driven):** WHEN the validation finds no Violation, THE ShiftFlow System SHALL return an empty list of Violations.
- **REQ-HOL-13.4 (Ubiquitous):** THE ShiftFlow System SHALL return the same Violations for the same inputs as the backend API, as specified in REQ-RULE-05.8, using the Scheduling Policy values in force when the call starts, as specified in REQ-RULE-05.9.
- **REQ-HOL-13.5 (Unwanted):** IF the Weekly Schedule identified in the call does not exist, THEN THE ShiftFlow System SHALL return an error result with the code `NOT_FOUND` and no schedule data.
- **REQ-HOL-13.6 (Unwanted):** IF the Weekly Schedule identifier of the call is missing or not a valid identifier, THEN THE ShiftFlow System SHALL return a validation error as specified in REQ-HOL-11.2.
- **REQ-HOL-13.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT save Validation Findings, change a Shift Assignment or block any request as a result of a call to the Rule Violation Check Tool.
- **REQ-HOL-13.8 (Event-Driven):** WHEN the Rule Violation Check Tool is called with the identifier of an existing Weekly Schedule in any Lifecycle State, THE ShiftFlow System SHALL return its Violations.
- **REQ-HOL-13.9 (Event-Driven):** WHEN the Rule Violation Check Tool is called, THE ShiftFlow System SHALL evaluate the Lifecycle State that is due at the time of the call, without saving it as specified in REQ-HOL-09.6.

### REQ-HOL-14: Diagnostic Output Privacy
**Priority:** Must
**User Story:** As an Employee, I want diagnostic output to identify me by identifier only, so that my name and contact details never reach development tools or logs.

#### Acceptance Criteria
- **REQ-HOL-14.1 (Ubiquitous):** THE ShiftFlow System SHALL identify every Employee in the result of the Staffing Gap Check Tool and the Rule Violation Check Tool by employee ID only.
- **REQ-HOL-14.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT include an Employee name, email address or other personal contact detail in the result of any MCP Tool.
- **REQ-HOL-14.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT include an Employee name, email address or other personal contact detail in an error result of any MCP Tool.
- **REQ-HOL-14.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT write an Employee name, email address or other personal contact detail to the log output of the MCP Server.
- **REQ-HOL-14.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT include a password hash in a result, an error result or the log output of the MCP Server.

## Out of Scope

- Write operations through the MCP Server (all MCP Tools are read-only).
- Holiday-based pay rules, premium pay, payroll, salary and tax calculations.
- Public holidays of other countries.
- Weekly working-hours and compliance summaries, including holiday-tagged shift totals (`REPORT` spec).
- Weekly Schedule creation, Staffing Gaps view and schedule visibility themselves (`SCHED` spec, `weekly-schedule`).
- Evaluation of `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` and the Violation format (`RULE` spec, `rule-engine`).
- Login, sessions, CSRF validation and role guards themselves (`AUTH` spec).
- Automatic or scheduled holiday refresh by a background scheduler or polling.
- Payroll, GPS or biometric attendance, external SMS or WhatsApp messaging, multi-branch management, two-way swaps and automatic schedule generation, as listed in `product.md`.

## Open Questions

Questions 1 to 13 were resolved with team decisions in v1.1 and are now acceptance criteria. Question numbers are kept stable. Question 14 concerns the design. Question 15 tracks boundary review.

14. **Deferred to design.md. Endpoints, DTOs and storage:** URLs, request and response shapes, tool names and input/output fields, the payloads for the No-Data Warning, the Staleness Indicator and the failed outcome of a Manual Refresh, and the data model for Holiday Data are not defined and belong to `design.md`.
15. **Boundary review.** The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) is available. Review local start dates, cache age and failed retrievals against these criteria using the [review procedure](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md). This feature review remains open.