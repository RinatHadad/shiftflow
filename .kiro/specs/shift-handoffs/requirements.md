Version: 1.3

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-11 | Linked the Emergency Override references to REQ-OVER IDs; resolved Open Question 1 | The `emergency-override` spec now exists |
| 2026-12-11 | Resolved open questions with team decisions | Team review of v1.0 |
| 2026-12-11 | Initial version of the Controlled One-Way Shift Handoffs requirements. | First requirements draft for the `HANDOFF` domain. |

# Requirements Document

## Introduction

This specification covers the `HANDOFF` domain defined in `spec-conventions.md`: one-way shift handoff offers, atomic claiming, Shift Manager approval and rejection, cancellation by the offering Employee, automatic cancellation after a Shift Manager changes the assignment, expiry at shift start, in-app status visibility for Employees, and the related Audit Log Entries.

The Handoff Offer states (`OPEN`, `CLAIMED`, `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`), the state machine, eligibility and limits, and the concurrency and approval rules are defined in "Controlled Shift Handoffs (One-Way)" in `business-rules.md`. Rule codes `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, Emergency Override principles and Audit Log invariants are defined in `business-rules.md`. The visibility matrix and the user-ID-only audit rule are defined in `security-policies.md`. HTTP status codes, error codes, the "Check order" and the "Rule violation details" format are defined in `structure.md`. This document references them and does not redefine them.

Other specifications are referenced and not restated:

- `rule-engine` (`.kiro/specs/rule-engine/requirements.md`): validation of a Claimant (REQ-RULE-05.3), complete reporting of Violations (REQ-RULE-05.4), use of the Scheduling Policy in force (REQ-RULE-05.9) and the Violation fields (REQ-RULE-06).
- `weekly-schedule` (`.kiro/specs/weekly-schedule/requirements.md`): the Lifecycle States, the SYSTEM Transition to `LOCKED` (REQ-SCHED-15.2), handoff approvals in a `LOCKED` schedule (REQ-SCHED-06.4), the cancellation of a Handoff Offer after a direct assignment change in a `PUBLISHED` schedule (REQ-SCHED-09.16), and what an Employee sees of a Weekly Schedule (REQ-SCHED-14).
- `auth-and-roles` (`.kiro/specs/auth-and-roles/requirements.md`): authentication (REQ-AUTH-10), CSRF (REQ-AUTH-05), role-based access control (REQ-AUTH-11) and the order of failing checks (REQ-AUTH-12).
- `emergency-override` (`.kiro/specs/emergency-override/requirements.md`): approval, confirmation, justification, re-validation and audit of Emergency Overrides (REQ-OVER-01 to REQ-OVER-14).

The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) uses the same Rule, Case, Input and Expected columns as these tables. Review proposed cases against the approved criteria.

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, as seen by the web frontend and other API clients.
- **User**, **Job Role**, **Weekly Schedule**, **Shift Slot**, **Shift Assignment**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Lifecycle State**: One of `DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`, as defined in `business-rules.md`.
- **Handoff State**: One of `OPEN`, `CLAIMED`, `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`, as defined in `business-rules.md`.
- **Active Handoff Offer**: A Handoff Offer in the `OPEN` or `CLAIMED` Handoff State.
- **Terminal State**: One of the Handoff States `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`.
- **Offering Employee**: The Employee who created a Handoff Offer for a Shift Slot assigned to that Employee.
- **Claimant**: The Employee who claimed a Handoff Offer, as defined in the glossary of `rule-engine`.
- **Eligible Coworker**: An Employee who holds the Job Role that the Shift Slot of a Handoff Offer requires and who is not the Offering Employee.
- **Future Shift Slot**: A Shift Slot whose start time is later than the current time. A Shift Slot whose start time equals the current time is not a Future Shift Slot.
- **Violation**: One finding of a Rule Code being broken, as defined in the glossary of `rule-engine`.
- **Emergency Override**: As defined in `business-rules.md` and specified in `emergency-override`.
- **Check Order**: The order of failing checks defined in "Check order" in `structure.md`.
- **Display Name**: The name of a User that the application shows to other Users, as described under "PII Boundaries" in `security-policies.md`.
- **SYSTEM Actor**: The value `actor: SYSTEM` recorded for a change that the ShiftFlow System makes without a human User, as defined in `business-rules.md`.

## Requirements

### REQ-HANDOFF-01: Creating a Handoff Offer
**Priority:** Must
**User Story:** As an Employee, I want to offer a future shift that is assigned to me, so that a qualified coworker can take it over.

#### Acceptance Criteria
- **REQ-HANDOFF-01.1 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` or `LOCKED` Lifecycle State, WHEN the Employee assigned to a Future Shift Slot of that Weekly Schedule requests a Handoff Offer for that Shift Slot, THE ShiftFlow System SHALL create a Handoff Offer in the `OPEN` Handoff State that records the Shift Slot and the Offering Employee.
- **REQ-HANDOFF-01.2 (Event-Driven):** WHEN a Handoff Offer is created, THE ShiftFlow System SHALL keep the Offering Employee as the assigned Employee of the Shift Slot.
- **REQ-HANDOFF-01.3 (Unwanted):** IF a Shift Manager or an HR Admin requests the creation of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and create no Handoff Offer.

### REQ-HANDOFF-02: Offer Eligibility Failures
**Priority:** Must
**User Story:** As an Employee, I want an offer for a shift I cannot offer to be refused with a clear status, so that I know why it failed.

#### Acceptance Criteria
- **REQ-HANDOFF-02.1 (Unwanted):** IF an Employee requests a Handoff Offer for a Shift Slot that has a different assigned Employee or no assigned Employee, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and create no Handoff Offer.
- **REQ-HANDOFF-02.2 (Unwanted):** IF the Employee assigned to a Shift Slot requests a Handoff Offer for that Shift Slot and its start time is not later than the current time, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and create no Handoff Offer.
- **REQ-HANDOFF-02.3 (Unwanted):** IF an Employee requests a Handoff Offer for a Shift Slot that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-HANDOFF-02.4 (Unwanted):** IF an Employee who is not assigned to a Shift Slot requests a Handoff Offer for that Shift Slot and its start time is not later than the current time, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`, according to the Check Order.
- **REQ-HANDOFF-02.5 (Unwanted):** IF the Employee assigned to a Shift Slot of a Weekly Schedule in the `DRAFT` Lifecycle State requests a Handoff Offer for that Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and create no Handoff Offer, because an Employee cannot see a `DRAFT` Weekly Schedule (REQ-SCHED-14.1 of `weekly-schedule`).
- **REQ-HANDOFF-02.6 (Unwanted):** IF the Employee assigned to a Shift Slot of a Weekly Schedule in the `OPEN_FOR_AVAILABILITY` or `COMPLETED` Lifecycle State requests a Handoff Offer for that Shift Slot, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and create no Handoff Offer.

### REQ-HANDOFF-03: One Active Handoff Offer per Shift Slot
**Priority:** Must
**User Story:** As a Shift Manager, I want at most one active offer per shift, so that I never decide between competing offers for the same shift.

#### Acceptance Criteria
- **REQ-HANDOFF-03.1 (Unwanted):** IF an Employee requests a Handoff Offer for a Shift Slot that already has an Active Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the existing Handoff Offer unchanged.
- **REQ-HANDOFF-03.2 (Unwanted):** IF two requests to create a Handoff Offer for the same Shift Slot are submitted concurrently, THEN THE ShiftFlow System SHALL commit exactly one of them and reject the other with HTTP `409`.
- **REQ-HANDOFF-03.3 (Event-Driven):** WHEN the Handoff Offer of a Shift Slot is in a Terminal State and the Shift Slot is still a Future Shift Slot assigned to the requesting Employee, THE ShiftFlow System SHALL accept a new request for a Handoff Offer for that Shift Slot under REQ-HANDOFF-01.1.
- **REQ-HANDOFF-03.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT count a Handoff Offer in a Terminal State as an Active Handoff Offer.

### REQ-HANDOFF-04: Visibility of Open Offers by Job Role
**Priority:** Must
**User Story:** As an Employee, I want to see the open offers I am qualified to take, so that I can pick up a shift, and nobody else sees offers I cannot take.

#### Acceptance Criteria
- **REQ-HANDOFF-04.1 (Event-Driven):** WHEN an Employee requests the list of open Handoff Offers, THE ShiftFlow System SHALL return only Handoff Offers in the `OPEN` Handoff State whose Shift Slot requires a Job Role that the Employee holds and whose Offering Employee is another Employee.
- **REQ-HANDOFF-04.2 (Event-Driven):** WHEN an Eligible Coworker requests one Handoff Offer in the `OPEN` Handoff State, THE ShiftFlow System SHALL return its Shift Slot start time, end time, required Job Role and Handoff State.
- **REQ-HANDOFF-04.3 (Unwanted):** IF an Employee who is neither the Offering Employee nor the Claimant requests one Handoff Offer and does not hold the Job Role that its Shift Slot requires, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and return no data of the Handoff Offer.
- **REQ-HANDOFF-04.4 (Unwanted):** IF an Employee who is neither the Offering Employee nor the Claimant requests one Handoff Offer that is not in the `OPEN` Handoff State, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and return no data of the Handoff Offer.
- **REQ-HANDOFF-04.5 (Unwanted):** IF an Employee requests a Handoff Offer that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-HANDOFF-04.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT return personal contact details or working-hour histories of any other Employee in a response to an Employee request about Handoff Offers.
- **REQ-HANDOFF-04.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT include any identity of the Offering Employee, including the user ID and the Display Name, in the list of open Handoff Offers or in an `OPEN` Handoff Offer shown to an Eligible Coworker.

### REQ-HANDOFF-05: Atomic Claim
**Priority:** Must
**User Story:** As an Employee, I want to claim an open offer without a conflicting claim from a coworker, so that exactly one of us gets to be considered for the shift.

#### Acceptance Criteria
- **REQ-HANDOFF-05.1 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` or `LOCKED` Lifecycle State, WHEN an Eligible Coworker claims a Handoff Offer in the `OPEN` Handoff State for a Future Shift Slot, THE ShiftFlow System SHALL set the Handoff Offer to `CLAIMED` and record the user ID of the Claimant.
- **REQ-HANDOFF-05.2 (Unwanted):** IF two or more Eligible Coworkers claim the same Handoff Offer in the `OPEN` Handoff State concurrently, THEN THE ShiftFlow System SHALL commit exactly one claim and reject every other claim with HTTP `409` and the error code `CONFLICT`.
- **REQ-HANDOFF-05.3 (Event-Driven):** WHEN concurrent claims on one Handoff Offer have been processed, THE ShiftFlow System SHALL record as Claimant the Employee whose claim succeeded and no other Employee.
- **REQ-HANDOFF-05.4 (Unwanted):** IF an Eligible Coworker claims a Handoff Offer that is already in the `CLAIMED` Handoff State, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the existing Claimant.
- **REQ-HANDOFF-05.5 (Ubiquitous):** THE ShiftFlow System SHALL record at most one Claimant per Handoff Offer.
- **REQ-HANDOFF-05.6 (Event-Driven):** WHEN a claim succeeds, THE ShiftFlow System SHALL keep the Offering Employee as the assigned Employee of the Shift Slot until the Handoff Offer is approved.

### REQ-HANDOFF-06: Claim Authorization
**Priority:** Must
**User Story:** As an Employee, I want only qualified coworkers to be able to claim my offer, so that I do not hand a shift to someone who cannot work it.

#### Acceptance Criteria
- **REQ-HANDOFF-06.1 (Unwanted):** IF the Offering Employee claims their own Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-06.2 (Unwanted):** IF an Employee who does not hold the Job Role that the Shift Slot requires claims a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-06.3 (Unwanted):** IF a Shift Manager or an HR Admin claims a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-06.4 (Unwanted):** IF an Employee claims a Handoff Offer that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.
- **REQ-HANDOFF-06.5 (Event-Driven):** WHEN an Employee claims a Handoff Offer, THE ShiftFlow System SHALL check the Job Role of the Employee only and SHALL NOT evaluate `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` or `R4_WEEKLY_CAP` at the time of the claim.
- **REQ-HANDOFF-06.6 (Ubiquitous):** THE ShiftFlow System SHALL evaluate `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP` for a Claimant at approval, as specified in REQ-HANDOFF-07.

### REQ-HANDOFF-07: Rule Re-Validation at Approval
**Priority:** Must
**User Story:** As a Shift Manager, I want the claimant checked against the scheduling rules when I approve, so that a handoff never creates a rule violation by accident.

#### Acceptance Criteria
- **REQ-HANDOFF-07.1 (Event-Driven):** WHEN a Shift Manager approves a Handoff Offer in the `CLAIMED` Handoff State without an Emergency Override, THE ShiftFlow System SHALL validate the Claimant for `R1_ROLE_MATCH`, `R2_NO_OVERLAP`, `R3_MIN_REST` and `R4_WEEKLY_CAP` as specified in REQ-RULE-05.3 of `rule-engine`.
- **REQ-HANDOFF-07.2 (Event-Driven):** WHEN the validation of REQ-HANDOFF-07.1 runs, THE ShiftFlow System SHALL use the Claimant's Shift Assignments, Job Roles and the Scheduling Policy as they are at the time of the approval request and not as they were at the time of the claim.
- **REQ-HANDOFF-07.3 (Unwanted):** IF the validation of REQ-HANDOFF-07.1 returns one or more Violations, THEN THE ShiftFlow System SHALL reject the approval with HTTP `422` and the error code `RULE_VIOLATION`, return all Violations in the `violations` list defined in "Rule violation details" in `structure.md`, keep the Handoff Offer in the `CLAIMED` Handoff State and keep the Shift Assignment unchanged.
- **REQ-HANDOFF-07.4 (Event-Driven):** WHEN the validation of REQ-HANDOFF-07.1 returns no Violation, THE ShiftFlow System SHALL approve the Handoff Offer as specified in REQ-HANDOFF-08.
- **REQ-HANDOFF-07.5 (Event-Driven):** WHEN the Claimant's Shift Assignments changed between the claim and the approval request and the validation returns a Violation caused by that change, THE ShiftFlow System SHALL reject the approval as specified in REQ-HANDOFF-07.3.
- **REQ-HANDOFF-07.6 (Event-Driven):** WHEN the Claimant's Shift Assignments changed between the claim and the approval request and the validation returns no Violation, THE ShiftFlow System SHALL approve the Handoff Offer as specified in REQ-HANDOFF-08.
- **REQ-HANDOFF-07.7 (Unwanted):** IF the Claimant has been soft-deactivated (`is_active = false`) before a Shift Manager requests the approval of a Handoff Offer, with or without an Emergency Override, THEN THE ShiftFlow System SHALL reject the approval with HTTP `409`, keep the Handoff Offer in the `CLAIMED` Handoff State and keep the Shift Assignment unchanged.

### REQ-HANDOFF-08: Approval Transfers the Assignment
**Priority:** Must
**User Story:** As a Shift Manager, I want an approved handoff to move the shift to the claimant in one step, so that the schedule never shows a half-finished handoff.

#### Acceptance Criteria
- **REQ-HANDOFF-08.1 (Event-Driven):** WHEN a Shift Manager approves a Handoff Offer in the `CLAIMED` Handoff State and no Violation blocks the approval, THE ShiftFlow System SHALL set the Handoff Offer to `APPROVED` and assign the Shift Slot to the Claimant in place of the Offering Employee.
- **REQ-HANDOFF-08.2 (Ubiquitous):** THE ShiftFlow System SHALL commit the change to the `APPROVED` Handoff State and the change of the Shift Assignment together, or neither of them.
- **REQ-HANDOFF-08.3 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` Lifecycle State, WHEN a Shift Manager approves a Handoff Offer for a Shift Slot of that Weekly Schedule and no Violation blocks the approval, THE ShiftFlow System SHALL approve the Handoff Offer without requiring an Emergency Override, as stated in REQ-SCHED-06.4 of `weekly-schedule`.
- **REQ-HANDOFF-08.4 (Event-Driven):** WHEN a Handoff Offer is approved and the Claimant requests the Weekly Schedule, THE ShiftFlow System SHALL include the Shift Slot among the Claimant's Shift Assignments, as specified in REQ-SCHED-14.4 of `weekly-schedule`.
- **REQ-HANDOFF-08.5 (Event-Driven):** WHEN a Handoff Offer is approved and the Offering Employee requests the Weekly Schedule, THE ShiftFlow System SHALL NOT include the Shift Slot among the Offering Employee's Shift Assignments.

### REQ-HANDOFF-09: Approval with an Emergency Override
**Priority:** Must
**User Story:** As a Shift Manager, I want to approve a handoff that breaks a scheduling rule when there is an operational emergency, so that urgent coverage is possible and documented.

#### Acceptance Criteria
- **REQ-HANDOFF-09.1 (Optional):** WHERE a Shift Manager submits the approval of a Handoff Offer in the `CLAIMED` Handoff State with an Emergency Override, THE ShiftFlow System SHALL decide on the Emergency Override as specified in `emergency-override` (REQ-OVER-02.4, REQ-OVER-08.4).
- **REQ-HANDOFF-09.2 (Optional):** WHERE an Emergency Override is accepted for the approval of a Handoff Offer, THE ShiftFlow System SHALL approve the Handoff Offer as specified in REQ-HANDOFF-08.1 and REQ-HANDOFF-08.2 even if the validation of REQ-HANDOFF-07.1 returns Violations.
- **REQ-HANDOFF-09.3 (Optional):** WHERE an Emergency Override is not accepted for the approval of a Handoff Offer, THE ShiftFlow System SHALL keep the Handoff Offer in the `CLAIMED` Handoff State and keep the Shift Assignment unchanged.
- **REQ-HANDOFF-09.4 (Unwanted):** IF a Shift Manager submits the approval of a Handoff Offer with an Emergency Override and the start time of its Shift Slot is not later than the current time, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Assignment unchanged.

### REQ-HANDOFF-10: Approval Authorization and State
**Priority:** Must
**User Story:** As a Shift Manager, I want only me to be able to approve a handoff and only when a claim exists, so that Employees cannot approve their own handoffs.

#### Acceptance Criteria
- **REQ-HANDOFF-10.1 (Unwanted):** IF an Employee, including the Offering Employee and the Claimant, requests the approval of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer and the Shift Assignment unchanged.
- **REQ-HANDOFF-10.2 (Unwanted):** IF an HR Admin requests the approval of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer and the Shift Assignment unchanged.
- **REQ-HANDOFF-10.3 (Unwanted):** IF a Shift Manager requests the approval of a Handoff Offer in the `OPEN` Handoff State, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-10.4 (Unwanted):** IF a Shift Manager requests the approval of a Handoff Offer that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.

### REQ-HANDOFF-11: Rejection by the Shift Manager
**Priority:** Must
**User Story:** As a Shift Manager, I want to reject a claimed handoff, so that the shift stays with the original Employee when the handoff is not acceptable.

#### Acceptance Criteria
- **REQ-HANDOFF-11.1 (Event-Driven):** WHEN a Shift Manager rejects a Handoff Offer in the `CLAIMED` Handoff State, THE ShiftFlow System SHALL set the Handoff Offer to `REJECTED` and keep the Offering Employee as the assigned Employee of the Shift Slot.
- **REQ-HANDOFF-11.2 (Unwanted):** IF an Employee or an HR Admin requests the rejection of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-11.3 (Unwanted):** IF a Shift Manager requests the rejection of a Handoff Offer in the `OPEN` Handoff State, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-11.4 (Unwanted):** IF a Shift Manager requests the rejection of a Handoff Offer that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.

### REQ-HANDOFF-12: Rejection Reason
**Priority:** Should
**User Story:** As a Shift Manager, I want to add a short reason when I reject a handoff, so that the decision is documented.

#### Acceptance Criteria
- **REQ-HANDOFF-12.1 (Optional):** WHERE a Shift Manager supplies a reason of at most 500 characters when rejecting a Handoff Offer, THE ShiftFlow System SHALL store the reason with the Handoff Offer.
- **REQ-HANDOFF-12.2 (Event-Driven):** WHEN a Shift Manager rejects a Handoff Offer without a reason, THE ShiftFlow System SHALL reject the Handoff Offer as specified in REQ-HANDOFF-11.1.
- **REQ-HANDOFF-12.3 (Unwanted):** IF a Shift Manager supplies a reason of more than 500 characters when rejecting a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `422` and the error code `VALIDATION_ERROR` and keep the Handoff Offer in the `CLAIMED` Handoff State.
- **REQ-HANDOFF-12.4 (Event-Driven):** WHEN a Shift Manager supplies a reason that is empty after trimming whitespace, THE ShiftFlow System SHALL treat the request as a rejection without a reason.

### REQ-HANDOFF-13: Cancellation by the Offering Employee
**Priority:** Must
**User Story:** As an Employee, I want to cancel my own offer before a manager approves it, so that I can keep my shift when my plans change.

#### Acceptance Criteria
- **REQ-HANDOFF-13.1 (Event-Driven):** WHEN the Offering Employee cancels a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State, THE ShiftFlow System SHALL set the Handoff Offer to `CANCELLED` and keep the Offering Employee as the assigned Employee of the Shift Slot.
- **REQ-HANDOFF-13.2 (Unwanted):** IF an Employee other than the Offering Employee, including the Claimant, requests the cancellation of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-13.3 (Unwanted):** IF a Shift Manager or an HR Admin requests the cancellation of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.
- **REQ-HANDOFF-13.4 (Unwanted):** IF an Employee requests the cancellation of a Handoff Offer that does not exist, THEN THE ShiftFlow System SHALL reject the request with HTTP `404`.

### REQ-HANDOFF-14: Automatic Cancellation After a Shift Manager Assignment Change
**Priority:** Must
**User Story:** As an Employee who offered or claimed a shift, I want the offer to end when a manager changes who works that shift, so that no stale offer can transfer a shift that the manager has already reassigned.

#### Acceptance Criteria
- **REQ-HANDOFF-14.1 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` Lifecycle State, WHEN a Shift Manager changes or removes the Shift Assignment of a Shift Slot that has a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State, THE ShiftFlow System SHALL set that Handoff Offer to `CANCELLED` with the SYSTEM Actor, as stated in REQ-SCHED-09.16 of `weekly-schedule`.
- **REQ-HANDOFF-14.2 (Complex):** WHILE a Weekly Schedule is in the `PUBLISHED` or `LOCKED` Lifecycle State, WHEN a Shift Manager assigns, unassigns or reassigns an Employee on a Shift Slot through an accepted Emergency Override and the Shift Slot has a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State, THE ShiftFlow System SHALL set that Handoff Offer to `CANCELLED` with the SYSTEM Actor, as specified in REQ-OVER-11.1 of `emergency-override`.
- **REQ-HANDOFF-14.3 (Unwanted):** IF a Shift Manager's assignment change is rejected, THEN THE ShiftFlow System SHALL keep the Handoff Offer of that Shift Slot in its Handoff State.
- **REQ-HANDOFF-14.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT treat the transfer of a Shift Assignment by an approved Handoff Offer as a Shift Manager assignment change under REQ-HANDOFF-14.1 or REQ-HANDOFF-14.2.
- **REQ-HANDOFF-14.5 (Event-Driven):** WHEN a Handoff Offer is set to `CANCELLED` under REQ-HANDOFF-14.1 or REQ-HANDOFF-14.2, THE ShiftFlow System SHALL keep the assignment that the Shift Manager set.
- **REQ-HANDOFF-14.6 (Ubiquitous):** THE ShiftFlow System SHALL save the automatic cancellation of REQ-HANDOFF-14.1 and REQ-HANDOFF-14.2 together with the Shift Manager's assignment change, or save neither of them.
- **REQ-HANDOFF-14.7 (Event-Driven):** WHEN a Shift Manager's assignment change keeps the same Employee assigned to the Shift Slot, THE ShiftFlow System SHALL keep the Handoff Offer of that Shift Slot in its Handoff State.

### REQ-HANDOFF-15: Expiry at Shift Start
**Priority:** Must
**User Story:** As a Shift Manager, I want offers to end when the shift starts, so that nobody can transfer a shift that has already begun.

#### Acceptance Criteria
- **REQ-HANDOFF-15.1 (Event-Driven):** WHEN a request reads or changes a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State and the start time of its Shift Slot is not later than the current time, THE ShiftFlow System SHALL set the Handoff Offer to `EXPIRED` with the SYSTEM Actor before it processes the request.
- **REQ-HANDOFF-15.2 (State-Driven):** WHILE the current time is earlier than the start time of the Shift Slot of a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State, THE ShiftFlow System SHALL keep that Handoff Offer in its Handoff State.
- **REQ-HANDOFF-15.3 (Event-Driven):** WHEN a request lists Handoff Offers, THE ShiftFlow System SHALL apply REQ-HANDOFF-15.1 to every Handoff Offer in the list before returning it.
- **REQ-HANDOFF-15.4 (Unwanted):** IF a user requests a claim, an approval, a rejection or a cancellation of a Handoff Offer that REQ-HANDOFF-15.1 sets to `EXPIRED`, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Shift Assignment unchanged.
- **REQ-HANDOFF-15.5 (Event-Driven):** WHEN a Handoff Offer is set to `EXPIRED`, THE ShiftFlow System SHALL keep the Offering Employee as the assigned Employee of the Shift Slot.
- **REQ-HANDOFF-15.6 (Ubiquitous):** THE ShiftFlow System SHALL set a Handoff Offer to `EXPIRED` at most once.
- **REQ-HANDOFF-15.7 (Ubiquitous):** THE ShiftFlow System SHALL apply expiry to Handoff Offers in the `OPEN` and in the `CLAIMED` Handoff State alike, without a background process.

**Boundary cases (shift start time S, Shift Slot in a `PUBLISHED` or `LOCKED` Weekly Schedule):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Offer creation | One second before start | Assigned Employee requests an offer at S minus 1 second | Offer created in `OPEN` |
| Offer creation | At start | Assigned Employee requests an offer at S | HTTP `409`, no offer |
| Expiry | One second before start | `OPEN` offer is read at S minus 1 second | Still `OPEN` |
| Expiry | One second before start, claim | Eligible Coworker claims `OPEN` offer at S minus 1 second | Offer `CLAIMED` |
| Expiry | At start | `OPEN` offer is read at S | `EXPIRED`, `actor: SYSTEM` |
| Expiry | At start, `CLAIMED` | `CLAIMED` offer is read at S | `EXPIRED`, `actor: SYSTEM` |
| Expiry | At start, claim | Eligible Coworker claims the offer at S | HTTP `409`, offer `EXPIRED` |
| Expiry | After start, approval | Shift Manager approves `CLAIMED` offer at S plus 1 second | HTTP `409`, offer `EXPIRED`, assignment unchanged |
| Expiry | Read twice | `OPEN` offer is read at S and again at S plus 1 minute | One `HANDOFF_EXPIRED` entry |
| Message length | Reason at limit | Rejection reason of 500 characters | Rejected, reason stored |
| Message length | Reason above limit | Rejection reason of 501 characters | HTTP `422`, offer stays `CLAIMED` |

### REQ-HANDOFF-16: Schedule Locking Does Not Expire Offers
**Priority:** Must
**User Story:** As an Employee, I want my offer to stay valid when the schedule locks, so that I can still hand off my shift after the lock deadline.

#### Acceptance Criteria
- **REQ-HANDOFF-16.1 (Event-Driven):** WHEN a Weekly Schedule changes from `PUBLISHED` to `LOCKED` through a SYSTEM Transition, THE ShiftFlow System SHALL keep every Handoff Offer of that Weekly Schedule in its Handoff State.
- **REQ-HANDOFF-16.2 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` Lifecycle State, WHEN an Eligible Coworker claims a Handoff Offer in the `OPEN` Handoff State for a Future Shift Slot of that Weekly Schedule, THE ShiftFlow System SHALL set the Handoff Offer to `CLAIMED`.
- **REQ-HANDOFF-16.3 (Complex):** WHILE a Weekly Schedule is in the `LOCKED` Lifecycle State, WHEN the Offering Employee cancels a Handoff Offer in the `OPEN` or `CLAIMED` Handoff State, THE ShiftFlow System SHALL set the Handoff Offer to `CANCELLED`.

### REQ-HANDOFF-17: Terminal States and No Return to OPEN
**Priority:** Must
**User Story:** As a Shift Manager, I want finished offers to stay finished and claims to be final, so that the handoff history is clear and the decision flow is predictable.

#### Acceptance Criteria
- **REQ-HANDOFF-17.1 (Unwanted):** IF an authorized user requests a claim, an approval, a rejection or a cancellation of a Handoff Offer in a Terminal State, THEN THE ShiftFlow System SHALL reject the request with HTTP `409` and keep the Handoff Offer and the Shift Assignment unchanged.
- **REQ-HANDOFF-17.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT change the Handoff State of a Handoff Offer in a Terminal State.
- **REQ-HANDOFF-17.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT set a Handoff Offer from the `CLAIMED` Handoff State to `OPEN`.
- **REQ-HANDOFF-17.4 (Ubiquitous):** THE ShiftFlow System SHALL provide no action by which a Claimant withdraws a claim, and a Claimant's cancellation request SHALL be handled under REQ-HANDOFF-13.2.
- **REQ-HANDOFF-17.5 (Ubiquitous):** THE ShiftFlow System SHALL set a Handoff Offer to the `OPEN` Handoff State only when it is created.

### REQ-HANDOFF-18: Employee View of Own Offers and Claims
**Priority:** Must
**User Story:** As an Employee, I want to see the status of the offers I made and the claims I made inside the application, so that I know what happened without asking my manager.

#### Acceptance Criteria
- **REQ-HANDOFF-18.1 (Event-Driven):** WHEN an Employee requests their own Handoff Offers, THE ShiftFlow System SHALL return every Handoff Offer whose Offering Employee is that Employee, with its Handoff State and its Shift Slot start time, end time and required Job Role.
- **REQ-HANDOFF-18.2 (Event-Driven):** WHEN an Employee requests their own claims, THE ShiftFlow System SHALL return every Handoff Offer whose Claimant is that Employee, with its Handoff State and its Shift Slot start time, end time and required Job Role.
- **REQ-HANDOFF-18.3 (Event-Driven):** WHEN the Handoff State of a Handoff Offer changes, THE ShiftFlow System SHALL return the new Handoff State in the next response to the Offering Employee and to the Claimant.
- **REQ-HANDOFF-18.4 (Ubiquitous):** THE ShiftFlow System SHALL return Handoff Offers in every Handoff State, including `REJECTED`, `CANCELLED` and `EXPIRED`, in the responses of REQ-HANDOFF-18.1 and REQ-HANDOFF-18.2.
- **REQ-HANDOFF-18.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT return to an Employee a Handoff Offer of another Employee, except an `OPEN` Handoff Offer that REQ-HANDOFF-04.1 allows.
- **REQ-HANDOFF-18.6 (Ubiquitous):** THE ShiftFlow System SHALL make the status of Handoff Offers and claims available to Employees inside the application only and SHALL NOT send messages outside the application, as stated in `product.md`.
- **REQ-HANDOFF-18.7 (Event-Driven):** WHEN a Handoff Offer has a Claimant and the Offering Employee requests it, THE ShiftFlow System SHALL return the Display Name of the Claimant.
- **REQ-HANDOFF-18.8 (Event-Driven):** WHEN a Handoff Offer has a Claimant and the Claimant requests it, THE ShiftFlow System SHALL return the Display Name of the Offering Employee.
- **REQ-HANDOFF-18.9 (Event-Driven):** WHEN the Offering Employee or the Claimant requests a Handoff Offer in the `REJECTED` Handoff State that has a rejection reason, THE ShiftFlow System SHALL return the rejection reason.
- **REQ-HANDOFF-18.10 (Event-Driven):** WHEN the Offering Employee or the Claimant requests a Handoff Offer in the `CANCELLED` Handoff State, THE ShiftFlow System SHALL return whether the cancellation was made by the Offering Employee or by the SYSTEM Actor.

### REQ-HANDOFF-19: Shift Manager and HR Admin View of Handoff Offers
**Priority:** Must
**User Story:** As a Shift Manager, I want to see all handoff offers and their claimants, so that I can approve or reject them.

#### Acceptance Criteria
- **REQ-HANDOFF-19.1 (Event-Driven):** WHEN a Shift Manager requests Handoff Offers, THE ShiftFlow System SHALL return Handoff Offers in every Handoff State with the Shift Slot, the Handoff State, the user ID of the Offering Employee and the user ID of the Claimant if one exists.
- **REQ-HANDOFF-19.2 (Event-Driven):** WHEN an HR Admin requests Handoff Offers, THE ShiftFlow System SHALL return the same content as for a Shift Manager as read-only, according to the visibility matrix in `security-policies.md`.
- **REQ-HANDOFF-19.3 (Unwanted):** IF an HR Admin requests an offer, claim, approval, rejection or cancellation of a Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403` and keep the Handoff Offer unchanged.

### REQ-HANDOFF-20: Audit Log Entries for Handoff Decisions and Endings
**Priority:** Must
**User Story:** As an HR Admin, I want approvals, rejections, cancellations and expiries recorded, so that every handoff outcome is accountable.

#### Acceptance Criteria
- **REQ-HANDOFF-20.1 (Event-Driven):** WHEN a Handoff Offer is approved, THE ShiftFlow System SHALL create an Audit Log Entry with the action `HANDOFF_APPROVED`, the approving Shift Manager as `actor`, the UTC timestamp, the Handoff Offer as `entity`, and the Shift Slot, the Offering Employee and the Claimant in `details`.
- **REQ-HANDOFF-20.2 (Event-Driven):** WHEN a Handoff Offer is rejected, THE ShiftFlow System SHALL create an Audit Log Entry with the action `HANDOFF_REJECTED`, the rejecting Shift Manager as `actor`, the UTC timestamp, the Handoff Offer as `entity`, and the Shift Slot, the Offering Employee and the Claimant in `details`.
- **REQ-HANDOFF-20.3 (Event-Driven):** WHEN the Offering Employee cancels a Handoff Offer, THE ShiftFlow System SHALL create an Audit Log Entry with the action `HANDOFF_CANCELLED`, the Offering Employee as `actor`, the UTC timestamp and the Handoff Offer as `entity`.
- **REQ-HANDOFF-20.4 (Event-Driven):** WHEN a Handoff Offer is set to `CANCELLED` under REQ-HANDOFF-14.1 or REQ-HANDOFF-14.2, THE ShiftFlow System SHALL create an Audit Log Entry with the action `HANDOFF_CANCELLED`, `actor: SYSTEM`, the UTC timestamp and the Handoff Offer as `entity`.
- **REQ-HANDOFF-20.5 (Event-Driven):** WHEN a Handoff Offer is set to `EXPIRED`, THE ShiftFlow System SHALL create an Audit Log Entry with the action `HANDOFF_EXPIRED`, `actor: SYSTEM`, the UTC timestamp and the Handoff Offer as `entity`.
- **REQ-HANDOFF-20.6 (Ubiquitous):** THE ShiftFlow System SHALL store user IDs only, and never names or email addresses, in the Audit Log Entries of this specification, according to `security-policies.md`.
- **REQ-HANDOFF-20.7 (Unwanted):** IF a request to approve, reject or cancel a Handoff Offer is rejected, THEN THE ShiftFlow System SHALL NOT create an approval, rejection or `HANDOFF_CANCELLED` Audit Log Entry for that request.
- **REQ-HANDOFF-20.8 (Ubiquitous):** THE ShiftFlow System SHALL create at most one `HANDOFF_EXPIRED` Audit Log Entry per Handoff Offer.
- **REQ-HANDOFF-20.9 (Optional):** WHERE a Shift Manager gave a rejection reason, THE ShiftFlow System SHALL store the reason in the `details` of the `HANDOFF_REJECTED` Audit Log Entry.
- **REQ-HANDOFF-20.10 (Ubiquitous):** THE ShiftFlow System SHALL NOT write the creation of a Handoff Offer or a claim to the Audit Log.
- **REQ-HANDOFF-20.11 (Event-Driven):** WHEN a `HANDOFF_EXPIRED` Audit Log Entry is created, THE ShiftFlow System SHALL set its timestamp to the time at which the expiry was evaluated and SHALL store the start time of the Shift Slot in its `details`.
- **REQ-HANDOFF-20.12 (Ubiquitous):** THE ShiftFlow System SHALL save every Audit Log Entry of this specification together with the change it records, and if the entry cannot be saved THE ShiftFlow System SHALL NOT save the change, as stated in "Audit Log Invariants" in `business-rules.md`.

### REQ-HANDOFF-21: Authentication, Role Checks and Error Precedence
**Priority:** Must
**User Story:** As an API client developer, I want handoff endpoints to follow the common security and error rules, so that clients and tests get one predictable status code.

#### Acceptance Criteria
- **REQ-HANDOFF-21.1 (Ubiquitous):** THE ShiftFlow System SHALL apply REQ-AUTH-10 (authentication), REQ-AUTH-05 (CSRF) and REQ-AUTH-11 (role-based access control) of `auth-and-roles` to every request of this specification.
- **REQ-HANDOFF-21.2 (Ubiquitous):** THE ShiftFlow System SHALL identify the acting User from the session only and SHALL NOT trust a user ID, System Role or Job Role supplied in the request.
- **REQ-HANDOFF-21.3 (Unwanted):** IF a request of this specification fails more than one check, THEN THE ShiftFlow System SHALL respond according to the first failing check in the Check Order.
- **REQ-HANDOFF-21.4 (Unwanted):** IF an Employee requests the approval of a Handoff Offer that is in a Terminal State, THEN THE ShiftFlow System SHALL respond with HTTP `403` and not `409`, according to the Check Order.
- **REQ-HANDOFF-21.5 (Unwanted):** IF an Employee who does not hold the Job Role that the Shift Slot requires claims a Handoff Offer that is in a Terminal State, THEN THE ShiftFlow System SHALL respond with HTTP `403` and not `409`, according to the Check Order.
- **REQ-HANDOFF-21.6 (Ubiquitous):** THE ShiftFlow System SHALL return the error codes `FORBIDDEN` for HTTP `403`, `NOT_FOUND` for HTTP `404`, `CONFLICT` for HTTP `409` and `VALIDATION_ERROR` for HTTP `422` on request validation failures, as defined in "Common error codes" in `structure.md`.

### REQ-HANDOFF-22: Concurrent State-Changing Actions on One Handoff Offer
**Priority:** Must
**User Story:** As a Shift Manager, I want two simultaneous actions on the same offer to produce one clear outcome, so that an offer never ends in two conflicting states.

#### Acceptance Criteria
- **REQ-HANDOFF-22.1 (Unwanted):** IF two or more state-changing actions on the same Handoff Offer are submitted concurrently, where each action is a claim, an approval, a rejection, a cancellation by the Offering Employee or an automatic cancellation under REQ-HANDOFF-14, THEN THE ShiftFlow System SHALL commit exactly one of them and reject every other with HTTP `409` and the error code `CONFLICT`.
- **REQ-HANDOFF-22.2 (Unwanted):** IF the Shift Manager's assignment change that triggers an automatic cancellation under REQ-HANDOFF-14 loses against another concurrent state-changing action on the same Handoff Offer, THEN THE ShiftFlow System SHALL reject the assignment change with HTTP `409` and keep the Shift Assignment unchanged.
- **REQ-HANDOFF-22.3 (Event-Driven):** WHEN concurrent state-changing actions on one Handoff Offer have been processed, THE ShiftFlow System SHALL leave the Handoff Offer in the Handoff State that results from the one committed action.

## Must-Cover Scenario Index

| Scenario | Expected | Criteria |
| --- | --- | --- |
| Two simultaneous claims on one `OPEN` offer | Exactly one succeeds, the other gets `409` | REQ-HANDOFF-05.2, REQ-HANDOFF-05.3, REQ-HANDOFF-05.5 |
| Approval after the Claimant's schedule changed since the claim | Validated against the current state, `422` with `violations` if a Violation exists, otherwise approved | REQ-HANDOFF-07.2, REQ-HANDOFF-07.5, REQ-HANDOFF-07.6 |
| Offer on a past shift | `409` | REQ-HANDOFF-02.2 |
| Offer on a shift not assigned to the requester | `403` | REQ-HANDOFF-02.1 |
| Second active offer on the same Shift Slot | `409` | REQ-HANDOFF-03.1, REQ-HANDOFF-03.2 |
| Offering Employee claims own offer | `403` | REQ-HANDOFF-06.1 |
| Employee without the Job Role views or claims the offer | `403` | REQ-HANDOFF-04.3, REQ-HANDOFF-06.2 |
| Employee tries to approve | `403` | REQ-HANDOFF-10.1 |
| Any action on a Terminal State | `409` | REQ-HANDOFF-17.1, REQ-HANDOFF-15.4 |
| Boundary at shift start | Active one second before, `EXPIRED` at start | REQ-HANDOFF-15.1, REQ-HANDOFF-15.2 and the boundary table |

## Out of Scope

- Two-way (1-for-1) shift swaps. Handoffs are strictly one-way.
- Claim withdrawal by the Claimant. There is no transition from `CLAIMED` back to `OPEN`.
- Notifications outside the application (email, SMS, WhatsApp or any other external message). Status is shown inside the application only.
- Background schedulers or polling for expiry. Expiry is evaluated on read or mutation.
- Rule definitions and Violation detection (`RULE` spec, `rule-engine`).
- Approval, confirmation, justification and audit of Emergency Overrides (`OVER` spec, `emergency-override`).
- Schedule lifecycle transitions, direct assignment changes and Staffing Gaps (`SCHED` spec, `weekly-schedule`).
- Audit Log querying and role-based visibility (`AUDIT` spec).
- Login, sessions, CSRF and role guards (`AUTH` spec, `auth-and-roles`).
- Payroll, salary and tax calculations, GPS or biometric attendance tracking, multi-branch management and automatic schedule generation, as listed in `product.md`.

## Open Questions

These points are not defined in steering or in the request. They are listed here and not decided. Question numbers are kept stable; questions 2-11 of v1.0 were decided by the team and are covered by the criteria above; question 1 was resolved in v1.2 by the `emergency-override` spec.

12. **Deferred to design.md. Endpoints and DTOs:** URLs, request and response shapes, list filters and paging for all requirements above are not defined and belong to `design.md`.
13. **Boundary review.** The [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) is available. Review one second before, at and after the offered shift starts against these criteria using the [review procedure](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md). This feature review remains open.
