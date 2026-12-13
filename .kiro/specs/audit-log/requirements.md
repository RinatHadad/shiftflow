Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-13 | REQ-AUDIT-06.1 covers the `actor` and every `details` field that the System fills; new REQ-AUDIT-06.4: a hint under the two free-text inputs that end up in `details`. | audit-log design review (its open question 3): a program cannot detect a name typed into a rejection reason or a Justification, so the old wording could not be verified. |
| 2026-12-11 | Resolved open questions with team decisions; edit/delete and single-entry responses settled | Team review of v1.0 |
| 2026-12-11 | Initial version of the Append-Only Audit Log requirements. | First requirements draft for the `AUDIT` domain. |

# Requirements Document

## Introduction

This specification covers the `AUDIT` domain defined in `spec-conventions.md`: the common rules for every Audit Log Entry (required fields, user IDs only, saved together with the change, append-only) and the Audit View that HR Admins and Shift Managers use to read the Audit Log (role-based visibility, display names resolved at read time, filters, pagination and ordering).

The Audit Log invariants (append-only and immutable entries, the required fields `timestamp_utc`, `actor`, `action`, `entity` and `details`, the minimum recorded events, and the rule that an entry is saved together with the change it records) are defined in "Audit Log Invariants" in `business-rules.md`. The visibility matrix row "View Audit Log & compliance summaries", the user-ID-only audit rule and the soft-deactivation rule are defined in `security-policies.md`. HTTP status codes, "Common error codes" and the "Check order" are defined in `structure.md`. The glossary term **Audit Log Entry** is defined in `product.md`. This document references them and does not redefine them.

Other specifications already define which event writes an Audit Log Entry and what it contains. They are referenced and not restated:

- `weekly-schedule` (`.kiro/specs/weekly-schedule/requirements.md`): the entries `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED` and `SCHEDULE_COMPLETED` (REQ-SCHED-15).
- `shift-handoffs` (`.kiro/specs/shift-handoffs/requirements.md`): the entries `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED` and `HANDOFF_EXPIRED` (REQ-HANDOFF-20).
- `emergency-override` (`.kiro/specs/emergency-override/requirements.md`): the entry `EMERGENCY_OVERRIDE` and its atomic save (REQ-OVER-09, REQ-OVER-10).
- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): the entry for a Scheduling Policy update, with the action `SCHEDULING_POLICY_UPDATED` (REQ-RULE-07.7, REQ-RULE-07.10).
- `auth-and-roles` (`.kiro/specs/auth-and-roles/requirements.md`): logins are not audited (REQ-AUTH-01.8), authentication (REQ-AUTH-10), role-based access control (REQ-AUTH-11), the order of failing checks (REQ-AUTH-12) and the privacy notice that tells Employees which actions are recorded (REQ-AUTH-13).

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, as seen by the web frontend and other API clients.
- **User**, **Weekly Schedule**, **Shift Slot**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Audit Log**: The set of all Audit Log Entries.
- **Audit View**: The read-only listing of Audit Log Entries that the ShiftFlow System returns to an HR Admin or a Shift Manager, with filters and pagination.
- **Action Name**: The value of the `action` field of an Audit Log Entry. The Action Names of this specification are `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED`, `HANDOFF_APPROVED`, `HANDOFF_REJECTED`, `HANDOFF_CANCELLED`, `HANDOFF_EXPIRED`, `EMERGENCY_OVERRIDE` and `SCHEDULING_POLICY_UPDATED`.
- **Entity Type**: The type part of the `entity` field of an Audit Log Entry, as described under "Audit Log Invariants" in `business-rules.md`. The Entity Types are `WEEKLY_SCHEDULE`, `SHIFT_SLOT`, `HANDOFF_OFFER` and `SCHEDULING_POLICY`.
- **Entry ID**: The unique identifier of an Audit Log Entry.
- **Business Timezone**: The configured business timezone defined in "Timezone, Work Week & Shift Boundaries" in `business-rules.md`.
- **SYSTEM Actor**: The value `actor: SYSTEM` recorded for a change that the ShiftFlow System makes without a human User, as defined in `business-rules.md`.
- **Display Name**: The name of a User that the application shows to other Users, as described under "PII Boundaries" in `security-policies.md`.
- **Date Range**: A start date and an end date that a request names to limit the Audit View by `timestamp_utc`.
- **Page Size**: The maximum number of Audit Log Entries that one response of the Audit View contains.
- **Page Number**: The position of a page in the Audit View, numbered from 1.
- **Total Count**: The number of Audit Log Entries that the User may see after the filters of the request are applied, independent of the Page Number and the Page Size.
- **Check Order**: The order of failing checks defined in "Check order" in `structure.md`.

## Requirements

### REQ-AUDIT-01: Required Fields of Every Entry
**Priority:** Must
**User Story:** As an HR Admin, I want every Audit Log Entry to say when, who, what and on which object, so that each operational action is accountable.

#### Acceptance Criteria
- **REQ-AUDIT-01.1 (Ubiquitous):** THE ShiftFlow System SHALL record in every Audit Log Entry the fields `timestamp_utc`, `actor`, `action`, `entity` and `details`, as required by "Audit Log Invariants" in `business-rules.md`.
- **REQ-AUDIT-01.2 (Ubiquitous):** THE ShiftFlow System SHALL record `timestamp_utc` of every Audit Log Entry in UTC.
- **REQ-AUDIT-01.3 (Ubiquitous):** THE ShiftFlow System SHALL record as `actor` of an Audit Log Entry the user ID of the User who performed the action, or the SYSTEM Actor for a change that no human User performed.
- **REQ-AUDIT-01.4 (Ubiquitous):** THE ShiftFlow System SHALL record as `entity` of every Audit Log Entry the Entity Type and the ID of the object that the action changed.
- **REQ-AUDIT-01.5 (Ubiquitous):** THE ShiftFlow System SHALL record as `action` of every Audit Log Entry one Action Name.
- **REQ-AUDIT-01.6 (Ubiquitous):** THE ShiftFlow System SHALL record `details` of every Audit Log Entry as structured metadata. The content of `details` for each Action Name is defined in the specification that REQ-AUDIT-02 names for that Action Name.
- **REQ-AUDIT-01.7 (Ubiquitous):** THE ShiftFlow System SHALL record as the Entity Type of every Audit Log Entry one of `WEEKLY_SCHEDULE`, `SHIFT_SLOT`, `HANDOFF_OFFER` or `SCHEDULING_POLICY`.
- **REQ-AUDIT-01.8 (Ubiquitous):** THE ShiftFlow System SHALL record the Entity Type `SCHEDULING_POLICY` in every Audit Log Entry with the Action Name `SCHEDULING_POLICY_UPDATED`.
- **REQ-AUDIT-01.9 (Ubiquitous):** THE ShiftFlow System SHALL give every Audit Log Entry a unique Entry ID that does not change.

### REQ-AUDIT-02: An Entry for Each Audited Action
**Priority:** Must
**User Story:** As an HR Admin, I want every minimum audited event to create an entry with its own Action Name, so that no publication, handoff outcome, override or policy change is missing from the Audit Log.

#### Acceptance Criteria
- **REQ-AUDIT-02.1 (Event-Driven):** WHEN a Weekly Schedule is published, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `SCHEDULE_PUBLISHED`, as specified in REQ-SCHED-15 of `weekly-schedule`.
- **REQ-AUDIT-02.2 (Event-Driven):** WHEN a SYSTEM Transition changes a Weekly Schedule to `LOCKED`, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `SCHEDULE_LOCKED`, as specified in REQ-SCHED-15 of `weekly-schedule`.
- **REQ-AUDIT-02.3 (Event-Driven):** WHEN a SYSTEM Transition changes a Weekly Schedule to `COMPLETED`, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `SCHEDULE_COMPLETED`, as specified in REQ-SCHED-15 of `weekly-schedule`.
- **REQ-AUDIT-02.4 (Event-Driven):** WHEN a Handoff Offer is approved, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `HANDOFF_APPROVED`, as specified in REQ-HANDOFF-20 of `shift-handoffs`.
- **REQ-AUDIT-02.5 (Event-Driven):** WHEN a Handoff Offer is rejected, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `HANDOFF_REJECTED`, as specified in REQ-HANDOFF-20 of `shift-handoffs`.
- **REQ-AUDIT-02.6 (Event-Driven):** WHEN a Handoff Offer is set to `CANCELLED`, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `HANDOFF_CANCELLED`, as specified in REQ-HANDOFF-20 of `shift-handoffs`.
- **REQ-AUDIT-02.7 (Event-Driven):** WHEN a Handoff Offer is set to `EXPIRED`, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `HANDOFF_EXPIRED`, as specified in REQ-HANDOFF-20 of `shift-handoffs`.
- **REQ-AUDIT-02.8 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `EMERGENCY_OVERRIDE`, as specified in REQ-OVER-09 of `emergency-override`.
- **REQ-AUDIT-02.9 (Event-Driven):** WHEN a Scheduling Policy update is saved, THE ShiftFlow System SHALL create one Audit Log Entry with the Action Name `SCHEDULING_POLICY_UPDATED`, as specified in REQ-RULE-07.7 and REQ-RULE-07.10 of `rule-engine`.
- **REQ-AUDIT-02.10 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a successful login, a failed login attempt or an account lockout to the Audit Log, as specified in REQ-AUTH-01.8 of `auth-and-roles`.
- **REQ-AUDIT-02.11 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a request for the Audit View to the Audit Log.
- **REQ-AUDIT-02.12 (Ubiquitous):** THE ShiftFlow System SHALL create Audit Log Entries only with the nine Action Names of REQ-AUDIT-02.1 to REQ-AUDIT-02.9 in this version.

### REQ-AUDIT-03: No Entry for a Change That Is Not Saved
**Priority:** Must
**User Story:** As an HR Admin, I want the Audit Log to contain only changes that really happened, so that I can trust every entry.

#### Acceptance Criteria
- **REQ-AUDIT-03.1 (Unwanted):** IF the ShiftFlow System rejects a request that would have caused an action of REQ-AUDIT-02, THEN THE ShiftFlow System SHALL NOT create an Audit Log Entry for that request.
- **REQ-AUDIT-03.2 (Unwanted):** IF the ShiftFlow System cannot save the change that an action of REQ-AUDIT-02 records, THEN THE ShiftFlow System SHALL NOT save an Audit Log Entry for that change.
- **REQ-AUDIT-03.3 (Unwanted):** IF a request fails with HTTP `409` or `422` and the change is not saved, THEN THE ShiftFlow System SHALL leave the number of Audit Log Entries unchanged.

### REQ-AUDIT-04: Entry and Change Saved Together
**Priority:** Must
**User Story:** As an HR Admin, I want an Audit Log Entry and the change it records to exist together or not at all, so that no change happens without a record.

#### Acceptance Criteria
- **REQ-AUDIT-04.1 (Ubiquitous):** THE ShiftFlow System SHALL save every Audit Log Entry together with the change it records, or save neither of them, as required by "Audit Log Invariants" in `business-rules.md`.
- **REQ-AUDIT-04.2 (Unwanted):** IF the ShiftFlow System cannot save an Audit Log Entry, THEN THE ShiftFlow System SHALL NOT save the change that the entry records.
- **REQ-AUDIT-04.3 (Unwanted):** IF the ShiftFlow System cannot save an Audit Log Entry, THEN THE ShiftFlow System SHALL respond with HTTP `500` and the error code `INTERNAL_ERROR` and SHALL NOT include stack traces, SQL errors or internal paths in the response.
- **REQ-AUDIT-04.4 (Ubiquitous):** THE ShiftFlow System SHALL apply REQ-AUDIT-04.1 to each of the Action Names in REQ-AUDIT-02, as specified in REQ-SCHED-10.6 and REQ-SCHED-15 of `weekly-schedule`, REQ-HANDOFF-20.12 of `shift-handoffs` and REQ-OVER-10 of `emergency-override`.

### REQ-AUDIT-05: Entries Are Append-Only
**Priority:** Must
**User Story:** As an HR Admin, I want no one to be able to change or remove an Audit Log Entry, so that the Audit Log stays a reliable record.

#### Acceptance Criteria
- **REQ-AUDIT-05.1 (Ubiquitous):** THE ShiftFlow System SHALL NOT provide any API operation, screen or workflow that edits an Audit Log Entry.
- **REQ-AUDIT-05.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT provide any API operation, screen or workflow that deletes an Audit Log Entry.
- **REQ-AUDIT-05.3 (Unwanted):** IF a `PUT` or `PATCH` request is sent to an Audit Log Entry, THEN THE ShiftFlow System SHALL respond with HTTP `405` and the error code `METHOD_NOT_ALLOWED` and keep every field of the entry unchanged.
- **REQ-AUDIT-05.4 (Unwanted):** IF a `DELETE` request is sent to an Audit Log Entry, THEN THE ShiftFlow System SHALL respond with HTTP `405` and the error code `METHOD_NOT_ALLOWED` and keep the entry in the Audit Log.
- **REQ-AUDIT-05.5 (Unwanted):** IF an HR Admin, a Shift Manager or an Employee attempts to edit or delete an Audit Log Entry, THEN THE ShiftFlow System SHALL respond with HTTP `405` and the error code `METHOD_NOT_ALLOWED` for every System Role, including the Employee and the HR Admin, and SHALL keep the entry unchanged, because the operation does not exist for any User. Only the failing checks of REQ-AUDIT-05.8 come before this response.
- **REQ-AUDIT-05.6 (Ubiquitous):** THE ShiftFlow System SHALL return the fields `timestamp_utc`, `actor`, `action`, `entity` and `details` of an Audit Log Entry with the same stored values in every later Audit View.
- **REQ-AUDIT-05.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT edit or delete an Audit Log Entry through any application workflow, as required by "Audit Log Invariants" in `business-rules.md`.
- **REQ-AUDIT-05.8 (Unwanted):** IF a request of REQ-AUDIT-05.3 or REQ-AUDIT-05.4 fails the authentication check or the CSRF check, THEN THE ShiftFlow System SHALL respond according to the Check Order with HTTP `401` or HTTP `403` and SHALL keep the entry unchanged.

### REQ-AUDIT-06: User IDs Only in Entries
**Priority:** Must
**User Story:** As an Employee, I want the Audit Log to store only user IDs and not names or email addresses, so that my personal details are not copied into an immutable record.

#### Acceptance Criteria
- **REQ-AUDIT-06.1 (Ubiquitous):** THE ShiftFlow System SHALL store only user IDs, and never names or email addresses, in the `actor` and in every field of `details` that the ShiftFlow System fills, of every Audit Log Entry, according to "PII Boundaries" in `security-policies.md`. The rejection reason (REQ-HANDOFF-12) and the Justification (REQ-OVER-05) are stored as the Shift Manager typed them (REQ-AUDIT-06.4).
- **REQ-AUDIT-06.2 (Event-Driven):** WHEN a User is deactivated, THE ShiftFlow System SHALL keep every Audit Log Entry that carries the user ID of that User unchanged.
- **REQ-AUDIT-06.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT write the Display Name of a User into an Audit Log Entry when it resolves user IDs for the Audit View.
- **REQ-AUDIT-06.4 (Ubiquitous):** THE ShiftFlow System SHALL show the hint "Do not write names or contact details." under the input of the rejection reason of a Handoff Offer and under the input of the Justification of an Emergency Override.

### REQ-AUDIT-07: Access to the Audit View by System Role
**Priority:** Must
**User Story:** As an HR Admin, I want only HR Admins and Shift Managers to read the Audit Log, so that Employees cannot see operational records about their coworkers.

#### Acceptance Criteria
- **REQ-AUDIT-07.1 (Event-Driven):** WHEN an HR Admin requests the Audit View, THE ShiftFlow System SHALL return the Audit Log Entries with read-only access.
- **REQ-AUDIT-07.2 (Event-Driven):** WHEN a Shift Manager requests the Audit View, THE ShiftFlow System SHALL return the Audit Log Entries that REQ-AUDIT-08 allows.
- **REQ-AUDIT-07.3 (Unwanted):** IF an Employee requests the Audit View, THEN THE ShiftFlow System SHALL respond with HTTP `403` and the error code `FORBIDDEN` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-07.4 (Unwanted):** IF a request for the Audit View has a missing, invalid or expired session, THEN THE ShiftFlow System SHALL respond with HTTP `401` and the error code `UNAUTHENTICATED` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-07.5 (Unwanted):** IF an Employee requests the Audit View with a filter or a Page Size that is invalid, THEN THE ShiftFlow System SHALL respond with HTTP `403` and the error code `FORBIDDEN`.
- **REQ-AUDIT-07.6 (Ubiquitous):** THE ShiftFlow System SHALL use the current System Role and account state of the User on every request for the Audit View, as required by `security-policies.md`.
- **REQ-AUDIT-07.7 (Ubiquitous):** THE ShiftFlow System SHALL offer the Audit View as a list only, and SHALL NOT offer a request that returns a single Audit Log Entry in this version.
- **REQ-AUDIT-07.8 (Unwanted):** IF a `GET` request asks for a single Audit Log Entry, THEN THE ShiftFlow System SHALL respond with HTTP `405` and the error code `METHOD_NOT_ALLOWED` and SHALL return no entry data. Only a failing authentication check (HTTP `401`) comes before this response, and a `GET` request has no CSRF check, as specified in REQ-AUTH-05.8 of `auth-and-roles`.

### REQ-AUDIT-08: Visibility of Entries by System Role
**Priority:** Must
**User Story:** As an HR Admin, I want Shift Managers to see operational entries but not entries about scheduling policy, so that policy changes stay visible to HR Admins only.

#### Acceptance Criteria
- **REQ-AUDIT-08.1 (Event-Driven):** WHEN an HR Admin requests the Audit View, THE ShiftFlow System SHALL include Audit Log Entries of every Action Name, including `SCHEDULING_POLICY_UPDATED`.
- **REQ-AUDIT-08.2 (Event-Driven):** WHEN a Shift Manager requests the Audit View, THE ShiftFlow System SHALL include Audit Log Entries of every Action Name except `SCHEDULING_POLICY_UPDATED`.
- **REQ-AUDIT-08.3 (Event-Driven):** WHEN a Shift Manager requests the Audit View with the action filter set to `SCHEDULING_POLICY_UPDATED`, THE ShiftFlow System SHALL respond with HTTP `200` and an empty list of entries and SHALL NOT respond with an error.
- **REQ-AUDIT-08.4 (Event-Driven):** WHEN a Shift Manager requests a page of the Audit View, THE ShiftFlow System SHALL fill the page only with entries that the Shift Manager may see, so that a hidden `SCHEDULING_POLICY_UPDATED` entry does not take a place in the page.
- **REQ-AUDIT-08.5 (Event-Driven):** WHEN an HR Admin requests the Audit View with the action filter set to `SCHEDULING_POLICY_UPDATED`, THE ShiftFlow System SHALL return the entries with that Action Name.

### REQ-AUDIT-09: Display Names Resolved at Read Time
**Priority:** Must
**User Story:** As a Shift Manager, I want to see who performed each action by name, so that I can read the Audit Log without looking up user IDs.

#### Acceptance Criteria
- **REQ-AUDIT-09.1 (Event-Driven):** WHEN an HR Admin or a Shift Manager requests the Audit View, THE ShiftFlow System SHALL return for each entry the user ID of the `actor` together with the Display Name of that User, resolved at the time of the request.
- **REQ-AUDIT-09.2 (Event-Driven):** WHEN the `actor` of an entry is the user ID of a deactivated User, THE ShiftFlow System SHALL still return the Display Name of that User, according to "Data Retention & Soft Deactivation" in `security-policies.md`.
- **REQ-AUDIT-09.3 (Event-Driven):** WHEN the `actor` of an entry is the SYSTEM Actor, THE ShiftFlow System SHALL return the SYSTEM Actor and SHALL NOT return a Display Name.
- **REQ-AUDIT-09.4 (Ubiquitous):** THE ShiftFlow System SHALL return Display Names only to an HR Admin or a Shift Manager, according to "PII Boundaries" in `security-policies.md`.
- **REQ-AUDIT-09.5 (Event-Driven):** WHEN an HR Admin or a Shift Manager requests the Audit View, THE ShiftFlow System SHALL return for each user ID inside the `details` of an entry the Display Name of that User together with the user ID, resolved at the time of the request.
- **REQ-AUDIT-09.6 (Event-Driven):** WHEN a user ID inside the `details` of an entry belongs to a deactivated User, THE ShiftFlow System SHALL still return the Display Name of that User.
- **REQ-AUDIT-09.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a Display Name resolved for the Audit View back into the Audit Log Entry, neither for the `actor` nor for a user ID inside `details`.

### REQ-AUDIT-10: Filtering the Audit View
**Priority:** Must
**User Story:** As an HR Admin, I want to filter the Audit Log by date range, action and entity type, so that I can find a specific event quickly.

#### Acceptance Criteria
- **REQ-AUDIT-10.1 (Event-Driven):** WHEN a request for the Audit View names a Date Range, THE ShiftFlow System SHALL return only entries whose `timestamp_utc` lies in that Date Range.
- **REQ-AUDIT-10.2 (Event-Driven):** WHEN a request for the Audit View names an Action Name, THE ShiftFlow System SHALL return only entries with that `action`.
- **REQ-AUDIT-10.3 (Event-Driven):** WHEN a request for the Audit View names an Entity Type, THE ShiftFlow System SHALL return only entries with that Entity Type in `entity`.
- **REQ-AUDIT-10.4 (Event-Driven):** WHEN a request for the Audit View names more than one filter, THE ShiftFlow System SHALL return only entries that meet every named filter.
- **REQ-AUDIT-10.5 (Event-Driven):** WHEN a request for the Audit View names no filter, THE ShiftFlow System SHALL return all entries that the System Role of the User may see.
- **REQ-AUDIT-10.6 (Unwanted):** IF the start of a Date Range is after its end, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-10.7 (Unwanted):** IF a filter value in a request for the Audit View is not a valid date, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-10.8 (Event-Driven):** WHEN a request for the Audit View names a filter for which no visible entry exists, THE ShiftFlow System SHALL respond with HTTP `200` and an empty list of entries.
- **REQ-AUDIT-10.9 (Ubiquitous):** THE ShiftFlow System SHALL accept only the values `WEEKLY_SCHEDULE`, `SHIFT_SLOT`, `HANDOFF_OFFER` and `SCHEDULING_POLICY` in the Entity Type filter.
- **REQ-AUDIT-10.10 (Unwanted):** IF the Action Name filter of a request for the Audit View is not one of the nine Action Names of REQ-AUDIT-02, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-10.11 (Unwanted):** IF the Entity Type filter of a request for the Audit View is not one of the values of REQ-AUDIT-10.9, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-10.12 (Ubiquitous):** THE ShiftFlow System SHALL read the start and the end of a Date Range as two calendar dates in the Business Timezone.
- **REQ-AUDIT-10.13 (Event-Driven):** WHEN a request for the Audit View names a Date Range, THE ShiftFlow System SHALL include the entries from the beginning of the start date through the end of the end date in the Business Timezone, so that both dates are inclusive.
- **REQ-AUDIT-10.14 (Event-Driven):** WHEN the start of a Date Range equals its end, THE ShiftFlow System SHALL accept the Date Range and return the entries of that one calendar day.

### REQ-AUDIT-11: Pagination and Order
**Priority:** Must
**User Story:** As an HR Admin, I want the Audit View in pages with the newest entries first, so that I see the latest events without loading the whole Audit Log.

#### Acceptance Criteria
- **REQ-AUDIT-11.1 (Event-Driven):** WHEN a request for the Audit View names no Page Size, THE ShiftFlow System SHALL use a Page Size of 50.
- **REQ-AUDIT-11.2 (Event-Driven):** WHEN a request for the Audit View names a Page Size from 1 to 200 inclusive, THE ShiftFlow System SHALL accept the request and return at most that number of entries in the response.
- **REQ-AUDIT-11.3 (Unwanted):** IF a request for the Audit View names a Page Size of more than 200, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-11.4 (Unwanted):** IF a request for the Audit View names a Page Size of 0, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-11.5 (Unwanted):** IF a request for the Audit View names a negative Page Size, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-11.6 (Unwanted):** IF a request for the Audit View names a Page Size that is not a whole number, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-11.7 (Ubiquitous):** THE ShiftFlow System SHALL return the entries of the Audit View ordered by `timestamp_utc` with the newest entry first.
- **REQ-AUDIT-11.8 (Event-Driven):** WHEN a request for the Audit View asks for a page after the first page, THE ShiftFlow System SHALL return the entries that follow the entries of the previous page in the newest-first order, after the same filters are applied.
- **REQ-AUDIT-11.9 (Ubiquitous):** THE ShiftFlow System SHALL number the pages of the Audit View from 1.
- **REQ-AUDIT-11.10 (Event-Driven):** WHEN the ShiftFlow System responds to a request for the Audit View, THE ShiftFlow System SHALL include the Total Count in the response.
- **REQ-AUDIT-11.11 (Event-Driven):** WHEN a Shift Manager requests the Audit View, THE ShiftFlow System SHALL NOT count entries with the Action Name `SCHEDULING_POLICY_UPDATED` in the Total Count.
- **REQ-AUDIT-11.12 (Event-Driven):** WHEN a request for the Audit View names a Page Number after the last page, THE ShiftFlow System SHALL respond with HTTP `200` and an empty list of entries.
- **REQ-AUDIT-11.13 (Unwanted):** IF a request for the Audit View names a Page Number below 1, THEN THE ShiftFlow System SHALL respond with HTTP `422` and the error code `VALIDATION_ERROR` and SHALL return no Audit Log Entry.
- **REQ-AUDIT-11.14 (Ubiquitous):** THE ShiftFlow System SHALL order entries that have the same `timestamp_utc` by Entry ID with the newest entry first, so that the order is the same on every page of the same request.

**Boundary cases:**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Page Size | Default | No Page Size | Page Size 50 |
| Page Size | Minimum valid | `1` | Accepted, at most 1 entry |
| Page Size | Zero | `0` | HTTP `422`, `VALIDATION_ERROR` |
| Page Size | Negative | `-1` | HTTP `422`, `VALIDATION_ERROR` |
| Page Size | At maximum | `200` | Accepted, at most 200 entries |
| Page Size | Above maximum | `201` | HTTP `422`, `VALIDATION_ERROR` |
| Page Size | Not a whole number | `10.5` | HTTP `422`, `VALIDATION_ERROR` |
| Date Range | Start after end | Start later than end | HTTP `422`, `VALIDATION_ERROR` |
| Visibility | Shift Manager filters `SCHEDULING_POLICY_UPDATED` | Action filter `SCHEDULING_POLICY_UPDATED` | HTTP `200`, empty list |
| Visibility | Employee | Any request | HTTP `403`, `FORBIDDEN` |
| Visibility | Employee, Page Size `201` | Page Size `201` | HTTP `403`, `FORBIDDEN` |
| Append-only | Edit attempt | `PUT` or `PATCH` to an entry | HTTP `405`, `METHOD_NOT_ALLOWED`, entry unchanged |
| Append-only | Delete attempt | `DELETE` to an entry | HTTP `405`, `METHOD_NOT_ALLOWED`, entry still present |
| Append-only | Edit or delete attempt by an Employee | `PUT`, `PATCH` or `DELETE` to an entry, System Role Employee | HTTP `405`, `METHOD_NOT_ALLOWED`, entry unchanged |
| Single entry | Read one entry | `GET` for a single entry | HTTP `405`, `METHOD_NOT_ALLOWED`, no entry data |
| Date Range | Start equals end | Same date for start and end | Accepted, entries of that one day |
| Date Range | Inclusive ends | Entry on the start date and entry on the end date | Both returned |
| Entity Type | Known value | `SCHEDULING_POLICY` | Accepted |
| Entity Type | Unknown value | `USER` | HTTP `422`, `VALIDATION_ERROR` |
| Action Name | Unknown value | `LOGIN` | HTTP `422`, `VALIDATION_ERROR` |
| Page Number | First page | `1` | Accepted |
| Page Number | Below 1 | `0` | HTTP `422`, `VALIDATION_ERROR` |
| Page Number | After the last page | Page Number greater than the last page | HTTP `200`, empty list, Total Count unchanged |
| Order | Same `timestamp_utc` | Two entries with equal `timestamp_utc` | Newest Entry ID first on every page |

### REQ-AUDIT-12: Error Format and Order of Failing Checks
**Priority:** Must
**User Story:** As an API client developer, I want a predictable error when a request for the Audit View fails several checks, so that clients and tests can rely on one status code.

#### Acceptance Criteria
- **REQ-AUDIT-12.1 (Unwanted):** IF a request for the Audit View fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the Check Order.
- **REQ-AUDIT-12.2 (Unwanted):** IF a request for the Audit View has an invalid filter or Page Size and no valid session, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUDIT-12.3 (Ubiquitous):** THE ShiftFlow System SHALL return every error of this specification in the format `{"detail": {"code": "<ERROR_CODE>", "message": "<human-readable message>"}}`, as defined in "API Error Conventions" in `structure.md`.

## Out of Scope

- Exporting the Audit Log.
- Deleting or archiving Audit Log Entries.
- External log shipping.
- Which event writes an entry and what the `details` of each Action Name contain (`SCHED` spec `weekly-schedule`, `HANDOFF` spec `shift-handoffs`, `OVER` spec `emergency-override`, `RULE` spec `rule-engine`).
- Login, sessions, CSRF validation and role guards (`AUTH` spec), including that logins are not audited.
- Weekly working-hours and compliance summaries (`REPORT` spec).
- Payroll, GPS attendance, external SMS or WhatsApp messaging, multi-branch management, two-way swaps, automatic schedule generation and background schedulers, as listed in `product.md`.

## Open Questions


Questions 1–10 of version 1.0 were resolved by team decisions and are recorded in the requirements above. The number 11 is kept and is not renumbered.

11. **Deferred to design.md. Endpoints, parameter names and response shape:** URLs, the names of the filter and page parameters, the field names and the success response shape of the Audit View are not defined and belong to `design.md`.

