Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-12 | REQ-OVER-12.6 no longer lists an invalid Rule Code as a `422` failure that loses to `409`; new REQ-OVER-12.8 checks the Named Rule Code Set before the set comparison; two check-order cases added. | Platform design review (Q-03): an unknown Rule Code always makes the sets differ, so under the old 12.6 the `422` of REQ-OVER-06.10 and boundary rows "Unknown value" could never be returned. |
| 2026-12-11 | Resolved open questions with team decisions | Team review of v1.0 |
| 2026-12-11 | Initial version of the Emergency Override requirements. | First requirements draft for the `OVER` domain. |

# Requirements Document

## Introduction

This specification covers the `OVER` domain defined in `spec-conventions.md`: Emergency Overrides that a Shift Manager uses to bypass a scheduling rule violation or to make an urgent assignment change after the lock. It defines who may override, what an override request must carry, how the request is checked, and what is recorded, for each of the four uses that other specifications point to.

Domain rules are defined in `business-rules.md` ("Emergency Overrides", "Audit Log Invariants", "Canonical Scheduling Rules (R1–R4)", "Controlled Shift Handoffs"). The visibility matrix, the user-ID-only audit rule and the authentication rules are defined in `security-policies.md`. HTTP status codes, "Common error codes", "Check order" and "Rule violation details" are defined in `structure.md`. This document references them and does not redefine them.

Other specifications are referenced and not restated:

- `weekly-schedule` (`.kiro/specs/weekly-schedule/requirements.md`): publication with an override (REQ-SCHED-10.3), assignment in `PUBLISHED` with an override (REQ-SCHED-09.6), assignment change in `LOCKED` with an override (REQ-SCHED-06.2), the response `409` `OVERRIDE_MISMATCH` (REQ-SCHED-16.5), no override on `COMPLETED` (REQ-SCHED-06.5), the response to a blocked request (REQ-SCHED-16.1), the rejection of a change without an override in `LOCKED` (REQ-SCHED-06.1) and concurrent assignment changes (REQ-SCHED-09.13).
- `shift-handoffs` (`.kiro/specs/shift-handoffs/requirements.md`): handoff approval with an override (REQ-HANDOFF-09), validation of the Claimant (REQ-HANDOFF-07), automatic cancellation of an active Handoff Offer after an override assignment change (REQ-HANDOFF-14.2, REQ-HANDOFF-14.6), the approval Audit Log Entry (REQ-HANDOFF-20.1) and concurrent actions on one Handoff Offer (REQ-HANDOFF-22).
- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): the validation scopes (REQ-RULE-05) and the Violation fields and format (REQ-RULE-06).
- `auth-and-roles` (`.kiro/specs/auth-and-roles/requirements.md`): authentication (REQ-AUTH-10), CSRF (REQ-AUTH-05), role-based access control (REQ-AUTH-11) and the order of failing checks (REQ-AUTH-12).

The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) uses the same Rule, Case, Input and Expected columns as these tables. Review proposed cases against the approved criteria.

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, as seen by the web frontend and other API clients.
- **User**, **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Handoff Offer**, **Audit Log Entry**, **Job Role**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Lifecycle State**: One of `DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`, as defined in `business-rules.md`.
- **Handoff State**: One of `OPEN`, `CLAIMED`, `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`, as defined in `business-rules.md`.
- **Active Handoff Offer**: A Handoff Offer in the `OPEN` or `CLAIMED` Handoff State.
- **Rule Code**: One of `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST`, `R4_WEEKLY_CAP`, as defined in `business-rules.md`.
- **Violation**: One finding of a Rule Code being broken, as defined in the glossary of `rule-engine`.
- **Rule Engine**: The part of the ShiftFlow System that evaluates `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, as specified in `rule-engine`.
- **Emergency Override**: As defined in `business-rules.md` ("Emergency Overrides").
- **Covered Action**: One of the four actions that an Emergency Override may accompany: the Publish Action, a Shift Assignment in a Weekly Schedule in the `PUBLISHED` state, an assignment change in a Weekly Schedule in the `LOCKED` state, and the approval of a Handoff Offer in the `CLAIMED` Handoff State.
- **Publish Action**: The Shift Manager action that moves a Weekly Schedule from `OPEN_FOR_AVAILABILITY` to `PUBLISHED`, as defined in `weekly-schedule`.
- **Urgent Assignment Change**: An assignment, unassignment or reassignment of an Employee on a Shift Slot of a Weekly Schedule in the `LOCKED` state, as described in `business-rules.md`.
- **Override Field**: One of the three items that make up override data: a Confirmation, a Justification and a Named Rule Code Set.
- **Override Request**: A request that carries at least one Override Field, whatever action or endpoint it is sent to.
- **Confirmation**: The explicit statement in an Override Request that the Shift Manager confirms the Emergency Override.
- **Justification**: The operational justification text of an Override Request.
- **Named Rule Code Set**: The set of Rule Codes that an Override Request names as overridden. The set may be empty. A Rule Code that is named more than once counts once.
- **Current Violation Code Set**: The set of distinct Rule Codes of the Violations that the Rule Engine returns when the ShiftFlow System validates the Covered Action of an Override Request at the time it processes the request.
- **Future Shift Slot**: A Shift Slot whose start time is later than the current time. A Shift Slot whose start time equals the current time is not a Future Shift Slot.
- **Past Shift Slot**: A Shift Slot whose start time is not later than the current time.
- **SYSTEM Actor**: The value `actor: SYSTEM` recorded for a change that the ShiftFlow System makes without a human User, as defined in `business-rules.md`.
- **Check Order**: The order of failing checks defined in "Check order" in `structure.md`.

## Requirements

### REQ-OVER-01: Only a Shift Manager May Override
**Priority:** Must
**User Story:** As a Shift Manager, I want only Shift Managers to be able to approve an Emergency Override, so that no other System Role can bypass a scheduling rule.

#### Acceptance Criteria
- **REQ-OVER-01.1 (Unwanted):** IF an Employee submits an Override Request, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and the error code `FORBIDDEN`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged, and create no Audit Log Entry.
- **REQ-OVER-01.2 (Unwanted):** IF an HR Admin submits an Override Request, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and the error code `FORBIDDEN`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged, and create no Audit Log Entry.
- **REQ-OVER-01.3 (Unwanted):** IF an Employee or an HR Admin submits an Override Request that would also fail a later check in the Check Order (for example `OVERRIDE_MISMATCH`, a Past Shift Slot, or an invalid Justification), THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-OVER-01.4 (Event-Driven):** WHEN a Shift Manager submits an Override Request, THE ShiftFlow System SHALL continue with the remaining checks of this specification.
- **REQ-OVER-01.5 (Ubiquitous):** THE ShiftFlow System SHALL identify the approving Shift Manager only from the session of the request, as specified in REQ-AUTH-11.5 and REQ-AUTH-11.6 of `auth-and-roles`, and SHALL NOT accept an approver identifier from the request.

### REQ-OVER-02: Actions That May Be Overridden
**Priority:** Must
**User Story:** As a Shift Manager, I want the Emergency Override limited to defined actions, so that an override cannot be used for anything else.

#### Acceptance Criteria
- **REQ-OVER-02.1 (Event-Driven):** WHEN a Shift Manager submits the Publish Action with an Override Request, THE ShiftFlow System SHALL process the Override Request as specified in this document, as referenced by REQ-SCHED-10.3 of `weekly-schedule`.
- **REQ-OVER-02.2 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` state, WHEN a Shift Manager submits a Shift Assignment with an Override Request, THE ShiftFlow System SHALL process the Override Request as specified in this document, as referenced by REQ-SCHED-09.6 of `weekly-schedule`.
- **REQ-OVER-02.3 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` state, WHEN a Shift Manager submits an Urgent Assignment Change with an Override Request, THE ShiftFlow System SHALL process the Override Request as specified in this document, as referenced by REQ-SCHED-06.2 of `weekly-schedule`.
- **REQ-OVER-02.4 (Event-Driven):** WHEN a Shift Manager submits the approval of a Handoff Offer in the `CLAIMED` Handoff State with an Override Request, THE ShiftFlow System SHALL process the Override Request as specified in this document, as referenced by REQ-HANDOFF-09.1 of `shift-handoffs`.
- **REQ-OVER-02.5 (Ubiquitous):** THE ShiftFlow System SHALL accept an Urgent Assignment Change only on a Future Shift Slot.
- **REQ-OVER-02.6 (Unwanted):** IF a Shift Manager sends an Override Request to an endpoint that is not a Covered Action, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-02.7 (Unwanted):** IF a Shift Manager submits a Shift Assignment with an Override Request while the Weekly Schedule is in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `CONFLICT`, keep the Shift Assignment unchanged and create no Audit Log Entry.

### REQ-OVER-03: No Override for Past Shifts or COMPLETED Schedules
**Priority:** Must
**User Story:** As a Shift Manager, I want overrides refused for shifts that have started and for finished weeks, so that history cannot be changed by an override.

#### Acceptance Criteria
- **REQ-OVER-03.1 (Unwanted):** IF a Shift Manager submits an Override Request for an assignment change on a Past Shift Slot of a Weekly Schedule in the `PUBLISHED` or `LOCKED` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `CONFLICT`, keep the Shift Assignment unchanged and create no Audit Log Entry.
- **REQ-OVER-03.2 (Unwanted):** IF a Shift Manager submits the approval of a Handoff Offer with an Override Request and the Shift Slot of the Handoff Offer is a Past Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `CONFLICT`, keep the Handoff Offer in its Handoff State, keep the Shift Assignment unchanged and create no Audit Log Entry, as specified in REQ-HANDOFF-09.4 of `shift-handoffs`.
- **REQ-OVER-03.3 (Unwanted):** IF a Shift Manager submits an Override Request for a Weekly Schedule in the `COMPLETED` state, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `CONFLICT`, keep the Weekly Schedule unchanged and create no Audit Log Entry, as specified in REQ-SCHED-06.5 of `weekly-schedule`.
- **REQ-OVER-03.4 (Unwanted):** IF the Override Request of REQ-OVER-03.1, REQ-OVER-03.2 or REQ-OVER-03.3 names a Named Rule Code Set that equals the Current Violation Code Set, THEN THE ShiftFlow System SHALL still reject the request as stated in that criterion.
- **REQ-OVER-03.5 (Event-Driven):** WHEN a Shift Manager submits an Override Request for an assignment change on a Future Shift Slot and all other checks pass, THE ShiftFlow System SHALL NOT reject the request because of the start time of the Shift Slot.
- **REQ-OVER-03.6 (Ubiquitous):** THE ShiftFlow System SHALL run the Past Shift Slot checks of REQ-OVER-03.1 and REQ-OVER-03.2 and the `COMPLETED` check of REQ-OVER-03.3 before it validates the Covered Action with the Rule Engine, so that the error code `CONFLICT` takes precedence over `OVERRIDE_MISMATCH`.
- **REQ-OVER-03.7 (Unwanted):** IF a Shift Manager submits the Publish Action with an Override Request and any Violation returned by the validation involves a Past Shift Slot in its `shift_slot_ids`, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `CONFLICT`, keep the Weekly Schedule in the `OPEN_FOR_AVAILABILITY` state, store no cap snapshot and create no Audit Log Entry.
- **REQ-OVER-03.8 (Ubiquitous):** THE ShiftFlow System SHALL apply the check of REQ-OVER-03.7 to the Violations of the validation before it compares the Named Rule Code Set with the Current Violation Code Set, so that the error code `CONFLICT` takes precedence over `OVERRIDE_MISMATCH`.

**Boundary cases (Shift Slot start time S, current time T, Weekly Schedule in the `PUBLISHED` or `LOCKED` state, all other checks pass):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Past shift | One minute before start | S = T + 1 minute | Override Request accepted |
| Past shift | Exactly at start | S = T | HTTP `409` `CONFLICT`, nothing changes |
| Past shift | One minute after start | S = T − 1 minute | HTTP `409` `CONFLICT`, nothing changes |
| Past shift | Past shift and mismatch | S = T − 1 minute, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `409` `CONFLICT`, nothing changes |
| Completed schedule | Matching Named Rule Code Set | Weekly Schedule in `COMPLETED`, Named Rule Code Set equals Current Violation Code Set | HTTP `409` `CONFLICT`, nothing changes |
| Completed schedule | Mismatch | Weekly Schedule in `COMPLETED`, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `409` `CONFLICT`, nothing changes |
| Publish Action | Overridden Violation involves a Past Shift Slot | Publish Action, a Violation lists a Shift Slot with S = T − 1 minute | HTTP `409` `CONFLICT`, nothing changes |
| Publish Action | Overridden Violations involve only Future Shift Slots | Publish Action, all Violations list Shift Slots with S = T + 1 minute | Override Request accepted |

### REQ-OVER-04: Explicit Confirmation
**Priority:** Must
**User Story:** As a Shift Manager, I want an override to need my explicit confirmation, so that I never bypass a rule by accident.

#### Acceptance Criteria
- **REQ-OVER-04.1 (Ubiquitous):** THE ShiftFlow System SHALL require a Confirmation in every Override Request.
- **REQ-OVER-04.2 (Unwanted):** IF an Override Request has no Confirmation, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-04.3 (Unwanted):** IF the Confirmation of an Override Request does not state an affirmative value, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-04.4 (Event-Driven):** WHEN an Override Request has no Confirmation and the Named Rule Code Set equals the Current Violation Code Set, THE ShiftFlow System SHALL still reject the request as stated in REQ-OVER-04.2.

### REQ-OVER-05: Mandatory Justification
**Priority:** Must
**User Story:** As a Shift Manager, I want every override to carry a written justification, so that the reason for each exception is recorded.

#### Acceptance Criteria
- **REQ-OVER-05.1 (Ubiquitous):** THE ShiftFlow System SHALL require a Justification in every Override Request.
- **REQ-OVER-05.2 (Unwanted):** IF the Justification of an Override Request is missing, empty, or consists only of whitespace characters after trimming, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-05.3 (Event-Driven):** WHEN the Justification of an Override Request has between 1 and 500 characters (inclusive) after trimming whitespace, THE ShiftFlow System SHALL NOT reject the request because of the Justification.
- **REQ-OVER-05.4 (Unwanted):** IF the Justification of an Override Request has more than 500 characters after trimming whitespace, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-05.5 (Ubiquitous):** THE ShiftFlow System SHALL apply the limit of 500 characters to the Justification after trimming whitespace at its start and end, and SHALL NOT count the trimmed whitespace.
- **REQ-OVER-05.6 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override, THE ShiftFlow System SHALL store the trimmed text of the Justification and SHALL NOT store the whitespace at its start and end.

**Boundary cases (all other checks pass):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Justification | Empty | `""` | HTTP `422`, nothing changes |
| Justification | Missing | No Justification in the request | HTTP `422`, nothing changes |
| Justification | Spaces only | `"   "` | HTTP `422`, nothing changes |
| Justification | Tabs and line breaks only | `"\t\n  "` | HTTP `422`, nothing changes |
| Justification | One character | `"x"` | Accepted |
| Justification | Maximum length | 500 characters | Accepted |
| Justification | One over maximum | 501 characters | HTTP `422`, nothing changes |
| Justification | Maximum length with surrounding whitespace | 500 characters with 3 spaces at the start and 3 at the end | Accepted, the stored text has 500 characters |
| Justification | One over maximum with surrounding whitespace | 501 characters with 3 spaces at the start and 3 at the end | HTTP `422`, nothing changes |

### REQ-OVER-06: Named Rule Codes and Re-validation
**Priority:** Must
**User Story:** As a Shift Manager, I want an override to be accepted only for the violations that I have seen, so that I never bypass a rule problem that appeared after I looked.

#### Acceptance Criteria
- **REQ-OVER-06.1 (Ubiquitous):** THE ShiftFlow System SHALL require a Named Rule Code Set in every Override Request.
- **REQ-OVER-06.2 (Event-Driven):** WHEN an Override Request passes the checks that precede the validation in the Check Order, THE ShiftFlow System SHALL validate the Covered Action with the Rule Engine at that moment, as specified in REQ-RULE-05.1 for an assignment, REQ-RULE-05.2 for the Publish Action and REQ-RULE-05.3 for the approval of a Handoff Offer.
- **REQ-OVER-06.3 (Ubiquitous):** THE ShiftFlow System SHALL compare the Named Rule Code Set with the Current Violation Code Set as sets of Rule Codes, regardless of order and regardless of how many Violations carry the same Rule Code.
- **REQ-OVER-06.4 (Event-Driven):** WHEN the Named Rule Code Set is not empty and equals the Current Violation Code Set, THE ShiftFlow System SHALL accept the Emergency Override, provided that all other checks of this specification pass.
- **REQ-OVER-06.5 (Unwanted):** IF the Named Rule Code Set differs from the Current Violation Code Set, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `OVERRIDE_MISMATCH`, return all current Violations in `detail.violations` in the format defined in "Rule violation details" in `structure.md`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-06.6 (Event-Driven):** WHEN a Shift Manager submits an Urgent Assignment Change with an Override Request and the validation returns no Violation, THE ShiftFlow System SHALL accept the Emergency Override if the Named Rule Code Set is empty.
- **REQ-OVER-06.7 (Unwanted):** IF the Named Rule Code Set is not empty and the validation returns no Violation, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and the error code `OVERRIDE_MISMATCH` and return an empty `detail.violations` list.
- **REQ-OVER-06.8 (Ubiquitous):** THE ShiftFlow System SHALL apply REQ-OVER-06.5 to all four Covered Actions, as referenced by REQ-SCHED-16.5 of `weekly-schedule`.
- **REQ-OVER-06.9 (Ubiquitous):** THE ShiftFlow System SHALL use the Scheduling Policy values and the Shift Assignments in force when the validation of REQ-OVER-06.2 starts, as specified in REQ-RULE-05.9 of `rule-engine`.
- **REQ-OVER-06.10 (Unwanted):** IF the Named Rule Code Set contains a value that is not one of `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` or `R4_WEEKLY_CAP`, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-06.11 (Ubiquitous):** THE ShiftFlow System SHALL treat a Rule Code that the Named Rule Code Set names more than once as one Rule Code.
- **REQ-OVER-06.12 (Event-Driven):** WHEN a Shift Manager submits the Publish Action, a Shift Assignment in a Weekly Schedule in the `PUBLISHED` state or the approval of a Handoff Offer with an Override Request, the validation returns no Violation and the Named Rule Code Set is empty, THE ShiftFlow System SHALL carry out the action as a normal action without an Emergency Override and SHALL NOT create an Audit Log Entry with the action `EMERGENCY_OVERRIDE`, provided that all other checks of this specification pass.

**Boundary cases (Rule Engine returns the Current Violation Code Set; all other checks pass):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Named set | Equal single code | Named `{R3_MIN_REST}`, current `{R3_MIN_REST}` | Accepted |
| Named set | Different single code | Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `409` `OVERRIDE_MISMATCH`, `detail.violations` lists the `R4_WEEKLY_CAP` Violation, nothing changes |
| Named set | Equal two codes, other order | Named `{R4_WEEKLY_CAP, R3_MIN_REST}`, current `{R3_MIN_REST, R4_WEEKLY_CAP}` | Accepted |
| Named set | Named is a subset | Named `{R3_MIN_REST}`, current `{R3_MIN_REST, R4_WEEKLY_CAP}` | HTTP `409` `OVERRIDE_MISMATCH`, `detail.violations` lists both Violations |
| Named set | Named is a superset | Named `{R3_MIN_REST, R4_WEEKLY_CAP}`, current `{R3_MIN_REST}` | HTTP `409` `OVERRIDE_MISMATCH`, `detail.violations` lists the `R3_MIN_REST` Violation |
| Named set | Empty named, Violations exist | Named `{}`, current `{R1_ROLE_MATCH}` | HTTP `409` `OVERRIDE_MISMATCH` |
| Named set | Empty named, no Violation, Urgent Assignment Change | Named `{}`, current `{}` | Accepted, Audit Log Entry `EMERGENCY_OVERRIDE` created |
| Named set | Empty named, no Violation, Publish Action | Named `{}`, current `{}` | Carried out as a normal action, no `EMERGENCY_OVERRIDE` entry |
| Named set | Empty named, no Violation, Shift Assignment in `PUBLISHED` | Named `{}`, current `{}` | Carried out as a normal action, no `EMERGENCY_OVERRIDE` entry |
| Named set | Empty named, no Violation, Handoff Offer approval | Named `{}`, current `{}` | Carried out as a normal action, no `EMERGENCY_OVERRIDE` entry |
| Named set | Non-empty named, no Violation | Named `{R2_NO_OVERLAP}`, current `{}` | HTTP `409` `OVERRIDE_MISMATCH`, empty `detail.violations` |
| Named set | Several Violations with one code | Named `{R4_WEEKLY_CAP}`, current two Violations with `R4_WEEKLY_CAP` | Accepted |
| Named set | Code named twice | Named `{R3_MIN_REST, R3_MIN_REST}`, current `{R3_MIN_REST}` | Accepted, `R3_MIN_REST` counts once |
| Named set | Unknown value | Named `{R9_UNKNOWN}` | HTTP `422` `VALIDATION_ERROR`, nothing changes |
| Named set | Known and unknown value | Named `{R3_MIN_REST, R9_UNKNOWN}`, current `{R3_MIN_REST}` | HTTP `422` `VALIDATION_ERROR`, nothing changes |
| Named set | Violation appears after the Shift Manager looked | Named `{R3_MIN_REST}`, a second Violation `R4_WEEKLY_CAP` exists when the request is processed | HTTP `409` `OVERRIDE_MISMATCH`, nothing changes |

### REQ-OVER-07: Blocked Action Without an Override
**Priority:** Must
**User Story:** As a Shift Manager, I want a blocked action to show me every violation, so that I can decide whether an override is justified.

#### Acceptance Criteria
- **REQ-OVER-07.1 (Event-Driven):** WHEN a Publish Action, a Shift Assignment in a Weekly Schedule in the `PUBLISHED` state, or the approval of a Handoff Offer carries no override data and the validation returns Violations, THE ShiftFlow System SHALL respond with HTTP `422`, the error code `RULE_VIOLATION` and all Violations in `detail.violations`, as specified in REQ-SCHED-16.1, REQ-SCHED-09.5, REQ-SCHED-10.2 and REQ-HANDOFF-07.3.
- **REQ-OVER-07.2 (Event-Driven):** WHEN a request for a Covered Action is blocked with `RULE_VIOLATION`, THE ShiftFlow System SHALL keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry for an Emergency Override.
- **REQ-OVER-07.3 (Unwanted):** IF a Shift Manager requests an Urgent Assignment Change in the `LOCKED` state without override data, THEN THE ShiftFlow System SHALL reject the request with HTTP `409`, as specified in REQ-SCHED-06.1 of `weekly-schedule`.

### REQ-OVER-08: Accepted Override Applies the Change
**Priority:** Must
**User Story:** As a Shift Manager, I want an accepted override to carry out my urgent change, so that coverage is fixed in the same step.

#### Acceptance Criteria
- **REQ-OVER-08.1 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for the Publish Action, THE ShiftFlow System SHALL publish the Weekly Schedule even if the validation returns Violations, as specified in REQ-SCHED-10.3 of `weekly-schedule`.
- **REQ-OVER-08.2 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for a Shift Assignment in the `PUBLISHED` state, THE ShiftFlow System SHALL save the Shift Assignment even if the validation returns Violations, as specified in REQ-SCHED-09.6 of `weekly-schedule`.
- **REQ-OVER-08.3 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for an Urgent Assignment Change in the `LOCKED` state, THE ShiftFlow System SHALL save the assignment, unassignment or reassignment, as specified in REQ-SCHED-06.2 of `weekly-schedule`.
- **REQ-OVER-08.4 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for the approval of a Handoff Offer, THE ShiftFlow System SHALL approve the Handoff Offer even if the validation returns Violations, as specified in REQ-HANDOFF-09.2 of `shift-handoffs`.
- **REQ-OVER-08.5 (Unwanted):** IF the ShiftFlow System does not accept an Emergency Override for any reason, THEN THE ShiftFlow System SHALL keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged.

### REQ-OVER-09: Audit Log Entry for Each Override
**Priority:** Must
**User Story:** As an HR Admin, I want every accepted override recorded with who, when, what and why, so that exceptions are accountable.

#### Acceptance Criteria
- **REQ-OVER-09.1 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override, THE ShiftFlow System SHALL create one Audit Log Entry for that Emergency Override.
- **REQ-OVER-09.2 (Ubiquitous):** THE ShiftFlow System SHALL record in the Audit Log Entry of an Emergency Override the `actor` as the user ID of the approving Shift Manager and `timestamp_utc` as the time of the acceptance in UTC.
- **REQ-OVER-09.3 (Ubiquitous):** THE ShiftFlow System SHALL record in `details` of the Audit Log Entry of an Emergency Override the target Shift Slot and Employee, where the Covered Action has a target Shift Slot and Employee.
- **REQ-OVER-09.4 (Ubiquitous):** THE ShiftFlow System SHALL record the overridden Rule Codes in `details` of the Audit Log Entry, and SHALL record an empty list of Rule Codes when the Named Rule Code Set is empty.
- **REQ-OVER-09.5 (Ubiquitous):** THE ShiftFlow System SHALL record the trimmed Justification, as stated in REQ-OVER-05.6, in `details` of the Audit Log Entry.
- **REQ-OVER-09.6 (Ubiquitous):** THE ShiftFlow System SHALL record only user IDs, and SHALL NOT record names or email addresses, in the Audit Log Entry of an Emergency Override, according to `security-policies.md`.
- **REQ-OVER-09.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT edit or delete an Audit Log Entry of an Emergency Override through application workflows.
- **REQ-OVER-09.8 (Event-Driven):** WHEN the ShiftFlow System rejects an Override Request for any reason, THE ShiftFlow System SHALL NOT write any Audit Log Entry for that request, including an entry with the action `EMERGENCY_OVERRIDE`.
- **REQ-OVER-09.9 (Ubiquitous):** THE ShiftFlow System SHALL record the Audit Log Entry of an Emergency Override with the `action` `EMERGENCY_OVERRIDE`.
- **REQ-OVER-09.10 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for the Publish Action or for the approval of a Handoff Offer, THE ShiftFlow System SHALL create the `EMERGENCY_OVERRIDE` entry as a separate Audit Log Entry from the `SCHEDULE_PUBLISHED` entry (REQ-SCHED-15.6) or the `HANDOFF_APPROVED` entry (REQ-HANDOFF-20.1), and SHALL save the entries together.
- **REQ-OVER-09.11 (Ubiquitous):** THE ShiftFlow System SHALL record as the `entity` of the `EMERGENCY_OVERRIDE` entry the Weekly Schedule for the Publish Action, the Shift Slot for a Shift Assignment or an Urgent Assignment Change, and the Handoff Offer for the approval of a Handoff Offer.
- **REQ-OVER-09.12 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for an unassignment or a reassignment, THE ShiftFlow System SHALL record in `details` the user ID of the previous Employee and the user ID of the new Employee, and SHALL record the new Employee as none for an unassignment.

### REQ-OVER-10: Audit Log Entry and Change Saved Together
**Priority:** Must
**User Story:** As an HR Admin, I want the audit entry and the overridden change to exist together or not at all, so that no override happens without a record and no record exists for a change that did not happen.

#### Acceptance Criteria
- **REQ-OVER-10.1 (Ubiquitous):** THE ShiftFlow System SHALL save the Audit Log Entry of an Emergency Override together with the overridden change, or save neither of them.
- **REQ-OVER-10.2 (Unwanted):** IF the ShiftFlow System cannot save the Audit Log Entry of an Emergency Override, THEN THE ShiftFlow System SHALL NOT save the overridden change, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and respond with HTTP `500` and the error code `INTERNAL_ERROR`.
- **REQ-OVER-10.3 (Unwanted):** IF the ShiftFlow System cannot save the overridden change, THEN THE ShiftFlow System SHALL NOT save the Audit Log Entry of the Emergency Override, save nothing for the request and respond with HTTP `500` and the error code `INTERNAL_ERROR`.
- **REQ-OVER-10.4 (Ubiquitous):** THE ShiftFlow System SHALL save the cancellation of an Active Handoff Offer of REQ-OVER-11.1 together with the Audit Log Entry and the overridden change, or save none of them, as specified in REQ-HANDOFF-14.6 of `shift-handoffs`.
- **REQ-OVER-10.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT include stack traces, SQL errors or internal paths in the `INTERNAL_ERROR` response of REQ-OVER-10.2 and REQ-OVER-10.3, according to `security-policies.md`.

### REQ-OVER-11: Handoff Offer Cancellation After an Override Assignment Change
**Priority:** Must
**User Story:** As an Employee who offered or claimed a shift, I want the offer to end when a Shift Manager changes who works that shift by an override, so that no stale offer can transfer the shift.

#### Acceptance Criteria
- **REQ-OVER-11.1 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` or `LOCKED` state, WHEN the ShiftFlow System accepts an Emergency Override that assigns, unassigns or reassigns an Employee on a Shift Slot that has an Active Handoff Offer, THE ShiftFlow System SHALL set that Handoff Offer to `CANCELLED` with the SYSTEM Actor, as specified in REQ-HANDOFF-14.2 of `shift-handoffs`.
- **REQ-OVER-11.2 (Event-Driven):** WHEN a Handoff Offer is set to `CANCELLED` under REQ-OVER-11.1, THE ShiftFlow System SHALL keep the assignment that the Shift Manager set, as specified in REQ-HANDOFF-14.5 of `shift-handoffs`.
- **REQ-OVER-11.3 (Unwanted):** IF the ShiftFlow System does not accept an Emergency Override, THEN THE ShiftFlow System SHALL keep every Handoff Offer of the Shift Slot in its Handoff State, as specified in REQ-HANDOFF-14.3 of `shift-handoffs`.
- **REQ-OVER-11.4 (Event-Driven):** WHEN the ShiftFlow System accepts an Emergency Override for the approval of a Handoff Offer, THE ShiftFlow System SHALL NOT treat the transfer of the Shift Assignment as an assignment change under REQ-OVER-11.1, as specified in REQ-HANDOFF-14.4 of `shift-handoffs`.

### REQ-OVER-12: Authentication, CSRF and Order of Checks
**Priority:** Must
**User Story:** As an API client developer, I want an Override Request that fails several checks to give one predictable response, so that clients and tests can rely on it.

#### Acceptance Criteria
- **REQ-OVER-12.1 (Ubiquitous):** THE ShiftFlow System SHALL apply REQ-AUTH-10 (authentication), REQ-AUTH-05 (CSRF) and REQ-AUTH-11 (role-based access control) of `auth-and-roles` to every Override Request.
- **REQ-OVER-12.2 (Unwanted):** IF an Override Request has a missing, invalid or expired session, THEN THE ShiftFlow System SHALL respond with HTTP `401` and the error code `UNAUTHENTICATED`.
- **REQ-OVER-12.3 (Unwanted):** IF an Override Request has a missing or invalid `X-CSRF-Token` header, THEN THE ShiftFlow System SHALL respond with HTTP `403` and the error code `CSRF_FAILED`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-12.4 (Unwanted):** IF an Override Request fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the Check Order.
- **REQ-OVER-12.5 (Unwanted):** IF the Shift Slot, Weekly Schedule or Handoff Offer of an Override Request does not exist, THEN THE ShiftFlow System SHALL respond with HTTP `404` and the error code `NOT_FOUND`, keep the data unchanged and create no Audit Log Entry.
- **REQ-OVER-12.6 (Unwanted):** IF an Override Request from a Shift Manager fails a `409` check of this specification (Past Shift Slot, `COMPLETED` Weekly Schedule, a Weekly Schedule in the `DRAFT` or `OPEN_FOR_AVAILABILITY` state, or `OVERRIDE_MISMATCH`) and also has a `422` failure (an invalid Justification, or a missing or non-affirmative Confirmation), THEN THE ShiftFlow System SHALL respond with HTTP `409`, because `409` precedes `422` in the Check Order.
- **REQ-OVER-12.7 (Unwanted):** IF an Override Request from a Shift Manager fails both the Past Shift Slot check or the `COMPLETED` check of REQ-OVER-03 and the `OVERRIDE_MISMATCH` check, THEN THE ShiftFlow System SHALL respond with HTTP `409` and the error code `CONFLICT`.
- **REQ-OVER-12.8 (Ubiquitous):** THE ShiftFlow System SHALL check that every value of the Named Rule Code Set is a known Rule Code (REQ-OVER-06.10) before it compares the Named Rule Code Set with the Current Violation Code Set (REQ-OVER-06.5), so that a request with an unknown Rule Code receives HTTP `422` and the error code `VALIDATION_ERROR` instead of `OVERRIDE_MISMATCH`; the checks of REQ-OVER-12.6 that end in `409` `CONFLICT` (Past Shift Slot, `COMPLETED`, `DRAFT` or `OPEN_FOR_AVAILABILITY` Weekly Schedule) still take precedence over this `422`.

**Check-order cases (each Override Request fails the listed checks only):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Check order | Employee with mismatch | Employee, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `403` |
| Check order | HR Admin with empty Justification | HR Admin, Justification `""` | HTTP `403` |
| Check order | Missing CSRF token with valid Shift Manager session | Shift Manager, no `X-CSRF-Token`, empty Justification | HTTP `403`, `CSRF_FAILED` |
| Check order | No session with mismatch | No session cookie, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `401` |
| Check order | Past shift with empty Justification | Shift Manager, Past Shift Slot, Justification `""` | HTTP `409` `CONFLICT` |
| Check order | Past shift with mismatch | Shift Manager, Past Shift Slot, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `409` `CONFLICT` |
| Check order | `COMPLETED` schedule with mismatch | Shift Manager, `COMPLETED` Weekly Schedule, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}` | HTTP `409` `CONFLICT` |
| Check order | Mismatch with 501-character Justification | Shift Manager, Future Shift Slot, Named `{R3_MIN_REST}`, current `{R4_WEEKLY_CAP}`, Justification of 501 characters | HTTP `409` `OVERRIDE_MISMATCH` |
| Check order | `DRAFT` assignment with missing Confirmation | Shift Manager, Weekly Schedule in `DRAFT`, no Confirmation | HTTP `409` `CONFLICT` |
| Check order | Unknown Shift Slot with empty Justification | Shift Manager, Shift Slot does not exist, Justification `""` | HTTP `404` |
| Check order | Unknown Rule Code next to a mismatch | Shift Manager, Future Shift Slot, Named `{R9_UNKNOWN}`, current `{R4_WEEKLY_CAP}` | HTTP `422` `VALIDATION_ERROR` |
| Check order | Past shift with unknown Rule Code | Shift Manager, Past Shift Slot, Named `{R9_UNKNOWN}` | HTTP `409` `CONFLICT` |

### REQ-OVER-13: Recognition and Completeness of an Override Request
**Priority:** Must
**User Story:** As a Shift Manager, I want a request with any override field to be treated as a full override request, so that a half-filled override can never pass as a normal action.

#### Acceptance Criteria
- **REQ-OVER-13.1 (Ubiquitous):** THE ShiftFlow System SHALL treat a request that carries at least one Override Field as an Override Request.
- **REQ-OVER-13.2 (Unwanted):** IF an Override Request is missing the Confirmation, the Justification or the Named Rule Code Set, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR`, keep the Lifecycle State, the Shift Assignments and the Handoff Offers unchanged and create no Audit Log Entry.
- **REQ-OVER-13.3 (Unwanted):** IF a request carries only a Justification, THEN THE ShiftFlow System SHALL reject the request as stated in REQ-OVER-13.2 and SHALL NOT handle it as a request without an override.
- **REQ-OVER-13.4 (Unwanted):** IF a request carries only a Named Rule Code Set, THEN THE ShiftFlow System SHALL reject the request as stated in REQ-OVER-13.2 and SHALL NOT handle it as a request without an override.
- **REQ-OVER-13.5 (Event-Driven):** WHEN a request carries no Override Field, THE ShiftFlow System SHALL handle it as a request without an override, as specified in REQ-OVER-07.

### REQ-OVER-14: Concurrent Change Between Re-validation and Save
**Priority:** Must
**User Story:** As a Shift Manager, I want an override to fail cleanly when someone else changes the same shift or offer at the same time, so that an override never replaces a change that it did not validate.

#### Acceptance Criteria
- **REQ-OVER-14.1 (Unwanted):** IF another change to the same Shift Slot is saved between the re-validation of REQ-OVER-06.2 and the save of an Override Request, THEN THE ShiftFlow System SHALL reject the Override Request with HTTP `409` and the error code `CONFLICT`, keep the change that was saved first and create no Audit Log Entry for the Override Request.
- **REQ-OVER-14.2 (Unwanted):** IF another change to the same Handoff Offer is saved between the re-validation of REQ-OVER-06.2 and the save of an Override Request, THEN THE ShiftFlow System SHALL reject the Override Request with HTTP `409` and the error code `CONFLICT`, keep the change that was saved first and create no Audit Log Entry for the Override Request.
- **REQ-OVER-14.3 (Ubiquitous):** THE ShiftFlow System SHALL commit exactly one of two concurrent changes to the same Shift Slot or the same Handoff Offer, as specified in REQ-SCHED-09.13 of `weekly-schedule` and REQ-HANDOFF-22 of `shift-handoffs`.

## Out of Scope

- Emergency Overrides by Employees or HR Admins. Both System Roles are rejected with HTTP `403`.
- Bulk overrides (one Override Request for several Shift Slots, Weekly Schedules or Handoff Offers).
- Undoing, revoking or editing an Emergency Override after it is accepted.
- Evaluation of `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` and the Violation format (`RULE` spec, `rule-engine`).
- Schedule lifecycle transitions, publication, assignments and the `409` for `LOCKED` and `COMPLETED` schedules (`SCHED` spec, `weekly-schedule`).
- Handoff Offer creation, claiming, approval, rejection, cancellation and expiry (`HANDOFF` spec, `shift-handoffs`).
- Audit Log querying, visibility and filtering (`AUDIT` spec).
- Login, sessions, CSRF validation and role guards (`AUTH` spec).
- Payroll, GPS attendance, external SMS or WhatsApp messaging, multi-branch management, two-way swaps, automatic schedule generation and background schedulers, as listed in `product.md`.

## Open Questions

These points are not defined in steering or in the request. They are listed here and not decided. Questions 1–13 of version 1.0 were resolved by team decisions and are recorded in the requirements above.

14. **Deferred to design.md. Success responses, endpoints and request shape:** URLs, field names and success responses for the Override Request on each Covered Action are not defined and belong to `design.md`.
15. **Boundary review.** The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) is available. Review the shift start, schedule state and requested override action against these criteria using the [review procedure](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md). This feature review remains open.
