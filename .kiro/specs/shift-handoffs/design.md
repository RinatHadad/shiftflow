Version: 1.7

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-14 | 4.1 step 4 and 2.6: H1 locks the slot with `assignment_service.lock_slot_for_handoff` (weekly-schedule 2.5a), as H8 does. | shift-handoffs tasks review: one function locks a slot `CONTESTED` for this spec, so no second slot lock is added. |
| 2026-12-14 | 2 and 7.3: `settle_offers` is called only in S7 of weekly-schedule. | weekly-schedule design v1.6 (2.5). |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; Open Questions 2 and 3 closed, because emergency-override design adopted `APPROVE_HANDOFF` and `OverrideTarget` and audit-log design registered the four details models. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | 13.3: hint under the rejection reason. | audit-log requirements v1.2 (REQ-AUDIT-06.4). |
| 2026-12-13 | 5.4: `OverrideOutcome` is a dataclass (emergency-override design 2.1). 9.1: `ApproveResult` has `overridden_rule_codes`. | emergency-override design review (its open questions 1 and 4); platform design v1.6. |
| 2026-12-13 | Baseline is now weekly-schedule design v1.2. 5.2 step 5 and 5.3, 2.6 and sequence diagram (a): H8 locks the slot with `assignment_service.lock_slot_for_handoff` and writes the transfer with `assignment_service.transfer_by_handoff` (weekly-schedule 2.5a), not `shift_slot_repository`. 7.3: the Audit View settles due offers and schedules before it reads. Open Questions: 1 removed, 4 closed, 2 and 3 marked as passed to prompts 6 and 7. | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of Controlled One-Way Shift Handoffs: state machine, creation, claim, approval, rejection, cancellation, automatic cancellation, expiry, views, API details, audit details, concurrency, screens, tests (requirements v1.2, platform design v1.4, weekly-schedule design v1.1 and rule-engine design v1.2 as baseline). Closes requirements open question 12. | Design milestone for the `shift-handoffs` specification. |

# Design Document: Controlled One-Way Shift Handoffs

## Overview

### 1.1 What this spec owns and what it delegates

This design implements `.kiro/specs/shift-handoffs/requirements.md` v1.2 (`REQ-HANDOFF-01` to `REQ-HANDOFF-22`). Architecture, check stages, locks, tables, routes and error classes come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 4.2", not repeated. This design adds no table, column, route, role, environment variable, dependency or error code. The three hooks of weekly-schedule design 2.5 are adopted as written (section 2.5). Baselines: platform design v1.9, weekly-schedule design v1.5, rule-engine design v1.3, emergency-override design v1.3, audit-log design v1.2.

| Topic | Owner | What `shift-handoffs` does |
| --- | --- | --- |
| Offer state machine, creation, visibility, claim, approval transfer, rejection, cancellation, expiry, views, the four handoff audit entries | `shift-handoffs` | Designed here. |
| Evaluation of R1 to R4 for the Claimant, `Violation` | `rule-engine` | Calls `validation_service.validate_claimant` (rule-engine 2.4) and maps the result. No rule logic here. |
| Override rules on approval (confirmation, justification, rule-code comparison, `EMERGENCY_OVERRIDE` entry) | `emergency-override` | Only the hook in 5.4: what goes in, what comes back. |
| Assignment changes by a Shift Manager, schedule lifecycle and `settle_schedule` | `weekly-schedule` | Provides the three hooks of 2.5. Calls `settle_schedule` and reads the schedule status. |
| Storage and viewing of audit entries | `audit-log` | Calls `AuditWriter.record` in the same transaction. The content of `details` is fixed in section 10. |
| Holiday flag of a slot | `public-holidays` | Calls `holiday_service.holiday_dates` (read only). |
| Session, CSRF, role guard | `auth-and-roles` | Uses `Actor` and the route guard (platform 3.2). |

### 1.2 Requirement coverage

Section numbers: Overview, Architecture, Components and Interfaces and Data Models are sections 1 and 2 (subsections 1.x and 2.x); sections 3 to 13 are numbered; Correctness Properties is 14, Testing Strategy 15 and Open Questions 16. Error Handling is unnumbered.

| Requirement | Designed in |
| --- | --- |
| REQ-HANDOFF-01 Creating a Handoff Offer | 4.1, 9.2 (H1) |
| REQ-HANDOFF-02 Offer eligibility failures | 4.1, 9.2 |
| REQ-HANDOFF-03 One active offer per slot | 4.2, 11 |
| REQ-HANDOFF-04 Visibility of open offers | 4.3, 8.1, 8.2 |
| REQ-HANDOFF-05 Atomic claim | 4.4, 11 |
| REQ-HANDOFF-06 Claim authorization | 4.3, 4.4 |
| REQ-HANDOFF-07 Re-validation at approval | 5.1, 5.2 |
| REQ-HANDOFF-08 Approval transfers the assignment | 5.2, 5.3 |
| REQ-HANDOFF-09 Approval with an Emergency Override | 5.4 |
| REQ-HANDOFF-10 Approval authorization and state | 5.2, 9.2 |
| REQ-HANDOFF-11, 12 Rejection and reason | 6.1, 9.1 |
| REQ-HANDOFF-13 Cancellation by the Offering Employee | 6.2 |
| REQ-HANDOFF-14 Automatic cancellation | 6.3, 2.5 |
| REQ-HANDOFF-15 Expiry at shift start | 7.1 to 7.3 |
| REQ-HANDOFF-16 Locking does not expire offers | 7.4 |
| REQ-HANDOFF-17 Terminal states, no return to `OPEN` | 3.1 to 3.3 |
| REQ-HANDOFF-18 Employee view | 8.1, 8.2 |
| REQ-HANDOFF-19 Staff view | 8.1, 8.3 |
| REQ-HANDOFF-20 Audit entries | 10 |
| REQ-HANDOFF-21 Authentication, roles, precedence | 9.2, 4.1, 4.4, 5.2 |
| REQ-HANDOFF-22 Concurrent actions | 11 |
| NFR-CONC-01, NFR-AUD-02, NFR-PRIV-05, NFR-SEC-01, NFR-REL-03, NFR-ACC-01 to 03 | 11, 10 and 5.3, 8, 9.2, 7, 13 |

Closed here: requirements open question 12 (endpoints, DTOs, filters, paging: sections 8 and 9). Question 13 tracks the remaining boundary review.

## Architecture

### 2.1 Architecture

```mermaid
flowchart LR
    SPA[SPA SCR-10, 12, 13, 23] --> API[api/handoff_offers.py]
    API --> HS[handoff_service]
    HS --> DOM[domain/handoff.py]
    HS --> REPO[handoff_repository]
    HS --> VS[rule-engine validation_service]
    HS --> OV[override_service decide and apply]
    HS --> LS[lifecycle_service settle_schedule]
    HS --> HOL[holiday_service holiday_dates]
    HS --> AUD[AuditWriter]
    WS[weekly-schedule assignment_service and lifecycle_service] -->|three hooks| HS
    REPO --> DB[(handoff_offers)]
```

Layer rules are those of platform 2.2. Every service method reads `clock.now()` once at its start (platform 4.4) and passes `now` to `domain/`. No code in this spec sends a message outside the application (REQ-HANDOFF-18.6).

## Components and Interfaces

### 2.2 Domain module `domain/handoff.py` (pure, standard library and `domain/enums.py` only)

```python
class CancellationSource(StrEnum): EMPLOYEE; SYSTEM            # defined here: domain/enums.py (platform 2.3) has no such enum
class HandoffAction(StrEnum): CLAIM; APPROVE; REJECT; CANCEL; SYSTEM_CANCEL; EXPIRE
class ViewerRelation(StrEnum): OFFERING; CLAIMANT; ELIGIBLE_OPEN; NONE

MAX_REASON_LENGTH: Final = 500
ACTIVE_STATUSES: Final = frozenset({HandoffStatus.OPEN, HandoffStatus.CLAIMED})
TERMINAL_STATUSES: Final = frozenset({APPROVED, REJECTED, CANCELLED, EXPIRED})
TRANSITIONS: Final[Mapping[tuple[HandoffStatus, HandoffAction], HandoffStatus]]   # the nine entries of 3.2

def is_active(status: HandoffStatus) -> bool
def is_terminal(status: HandoffStatus) -> bool
def next_status(status: HandoffStatus, action: HandoffAction) -> HandoffStatus | None   # None: not allowed in that state
def can_offer(*, slot_start: datetime, now: datetime) -> bool                 # slot_start > now
def is_due_for_expiry(*, status: HandoffStatus, slot_start: datetime, now: datetime) -> bool   # active and slot_start <= now
def viewer_relation(*, viewer_id: UUID, offering_employee_id: UUID, claimant_id: UUID | None,
                    status: HandoffStatus, viewer_holds_role: bool) -> ViewerRelation
def normalize_reason(raw: str | None) -> str | None                           # trim; empty becomes None
def reason_too_long(reason: str | None) -> bool                               # more than 500 characters after trimming
```

`viewer_relation` returns `OFFERING` if the viewer is the Offering Employee, else `CLAIMANT` if the viewer is the Claimant, else `ELIGIBLE_OPEN` if the status is `OPEN` and the viewer holds the Job Role, else `NONE` (REQ-HANDOFF-04.3, 04.4). No function reads a clock. Implements REQ-HANDOFF-02.2, 12.3, 12.4, 15.1, 15.2, 17.1 to 17.5.

### 2.3 Service `services/handoff_service.py` (module map, platform 2.4)

All routes take `actor: Actor` (auth-and-roles 2.1) from the session. `DeferredBody[T]` and `DeferredQuery[T]` are the raw inputs of platform 3.2. ID parameters from the path are `str` and parsed in the service (malformed means `404`).

```python
class HandoffService:
    def create_offer(self, *, actor: Actor, body: DeferredBody[HandoffCreateRequest]) -> HandoffOfferParticipantRead        # H1
    def list_all(self, *, actor: Actor, query: DeferredQuery[OfferListQuery]) -> Page[HandoffOfferStaffRead]                 # H2
    def list_open(self, *, actor: Actor, query: DeferredQuery[EmptyQuery]) -> Items[OpenHandoffOfferRead]                   # H3
    def list_mine(self, *, actor: Actor, query: DeferredQuery[PageQuery]) -> Page[HandoffOfferParticipantRead]              # H4
    def list_claims(self, *, actor: Actor, query: DeferredQuery[PageQuery]) -> Page[HandoffOfferParticipantRead]            # H5
    def get_offer(self, *, actor: Actor, offer_id: str) -> OpenHandoffOfferRead | HandoffOfferParticipantRead | HandoffOfferStaffRead   # H6
    def claim(self, *, actor: Actor, offer_id: str, body: DeferredBody[EmptyBody]) -> HandoffOfferParticipantRead            # H7
    def approve(self, *, actor: Actor, offer_id: str, body: DeferredBody[ApproveRequest]) -> ApproveResult                   # H8
    def reject(self, *, actor: Actor, offer_id: str, body: DeferredBody[RejectRequest]) -> HandoffOfferStaffRead             # H9
    def cancel(self, *, actor: Actor, offer_id: str, body: DeferredBody[EmptyBody]) -> HandoffOfferParticipantRead           # H10
    # hooks provided to weekly-schedule: signatures of weekly-schedule design 2.5, see 2.5
    def lock_active_offer_for_slot(self, session: Session, slot_id: UUID) -> UUID | None
    def cancel_for_assignment_change(self, session: Session, *, offer_id: UUID, now: datetime) -> None
    def settle_offers(self, *, slot_id: UUID) -> None
    # settle steps used by the routes of this spec (section 7.2)
    def settle_offer(self, *, offer_id: UUID) -> None
    def settle_all_due_offers(self) -> None
```

The union return type of `get_offer` stays inside `services/`; the route declares no `response_model`, returns the audience DTO as `JSONResponse` and lists the three schemas in `responses=`, so no response model is a union (platform 3.7, as weekly-schedule 2.4 does for S1 and S3). `EmptyQuery` is a `PageQuery`-style model with no field: any query parameter on H3 gives `422` (platform 6.1).

### 2.4 Repository, API module and schemas

| Module | Content |
| --- | --- |
| `repositories/handoff_repository.py` | Every method takes the `Session` and never commits. Returns `OfferRow`, a frozen dataclass (offer columns, `weekly_schedule_id`, slot start, end, assigned Employee, required Job Role id, name and `is_active`, schedule status). `get(offer_id)`; `lock_for_update(offer_id)` (`CONTESTED`, `NOWAIT`); `lock_for_settle(offer_id)` (`SETTLE`, `FOR UPDATE`); `find_active_for_slot(slot_id)`; `lock_active_for_slot(slot_id) -> UUID \| None` (`CONTESTED`); `insert(slot_id, offering_employee_id, now)`; `mark_claimed(offer_id, claimant_id)`; `mark_resolved(offer_id, *, new_status, expected: frozenset[HandoffStatus], now, reviewed_by_id, rejection_reason, cancellation_source)`; `employee_holds_job_role(employee_id, job_role_id)`; `list_open_for(employee_id)`; `list_by_offering(employee_id, page, page_size)`; `list_by_claimant(...)`; `list_page(status, weekly_schedule_id, page, page_size) -> tuple[list[OfferRow], int]`; `due_active_ids(now)`; `due_active_for_slot(slot_id, now)`. Every `UPDATE` is conditional on the expected status (`WHERE id = :id AND status IN (...)`) and the service treats a row count of 0 as `ConflictError`. Reads of `user_job_roles` use no `is_active` filter on the Job Role (rule-engine 6.3, REQ-RULE-12.8). Lock helpers come from `repositories/base.py` (platform 2.3). |
| `api/handoff_offers.py` | Routes H1 to H10 with the `roles` of platform 6.5; one service call per route (platform 3.2). Static paths `/open`, `/mine`, `/claims` are registered before `/{offer_id}` (platform 6.4 notes). |
| `schemas/handoff.py` | The DTOs of 9.1. `extra="forbid"`, strict (platform 6.1). The shared types `Page`, `Items`, `PageQuery`, `EmptyBody`, `JobRoleRead`, `ViolationRead` and `OverrideRequest` come from their owners. |
| `models/handoff_offer.py` | The table of platform 5.3, no change. |

### 2.5 Hooks provided to weekly-schedule (signatures of weekly-schedule design 2.5, unchanged)

All three are methods of `HandoffService`. The first two run in the caller's main transaction (platform 4.1 rule 1).

| Hook | Behavior | Lock | Implements |
| --- | --- | --- | --- |
| `lock_active_offer_for_slot(session, slot_id) -> UUID \| None` | `SELECT id FROM handoff_offers WHERE shift_slot_id = :slot AND status IN ('OPEN','CLAIMED') FOR UPDATE NOWAIT` (partial unique index `uq_handoff_offers_active_slot` finds the row). Returns `None` when the slot has no active offer. A lock held by another transaction raises `55P03`, mapped to `409 CONFLICT` (platform 3.6): the assignment change is refused and nothing is saved. | `CONTESTED` (L05) | REQ-HANDOFF-14.1, 14.2, 22.2 |
| `cancel_for_assignment_change(session, *, offer_id, now) -> None` | Called by the caller only when the assigned Employee changes (REQ-HANDOFF-14.7) and the schedule is `PUBLISHED` or `LOCKED`. Sets the offer to `CANCELLED`, `cancellation_source = SYSTEM`, `resolved_at = now`, and writes `HANDOFF_CANCELLED` with `actor SYSTEM` (section 10). The assignment is not touched (REQ-HANDOFF-14.5). If the locked offer is not active, it raises `ConflictError` and the caller rolls back. | none (lock already held) | REQ-HANDOFF-14.1, 14.2, 14.5, 14.6, 20.4 |
| `settle_offers(*, slot_id) -> None` | Expires the active offer of the slot if its start time is not later than now (7.2). Own transactions; called first in S7 (platform 4.5). S9 does not call it, because a schedule in `OPEN_FOR_AVAILABILITY` has no offer (weekly-schedule design v1.6, 2.5). | `SETTLE` (L12) | REQ-HANDOFF-15.1, 15.6 |

If the team wants to change one of these signatures, it is listed under Open Questions as "Team decision needed: change to weekly-schedule design 2.5". None is changed here.

### 2.6 Calls made to other specs

| Callee | Function | Used in |
| --- | --- | --- |
| `validation_service` (rule-engine 2.4) | `validate_claimant(session, *, slot_id, claimant_id) -> tuple[Violation, ...]` | H8 |
| `override_service` (weekly-schedule 2.5) | `decide(*, actor, action, schedule_status, body, violations, target, now) -> OverrideOutcome`; `apply(session, *, actor, outcome, action, target, violations, now) -> None` | H8 |
| `lifecycle_service` | `settle_schedule(schedule_id) -> ScheduleStatus` | H1, H7 to H10 |
| `AuditWriter` (platform 2.4) | `record(session, *, actor, action, entity_type, entity_id, details, timestamp)` | H8 to H10, hooks, settle |
| `holiday_service` (weekly-schedule 2.5) | `holiday_dates(session, years) -> frozenset[date]` | Every DTO with a slot |
| `UserDirectory` (platform 3.7) | `display_names(ids)`, read at response time, staff and the two parties of a claimed offer only | H1 to H10 responses |
| `assignment_service` (weekly-schedule 2.5a) | `lock_slot_for_handoff(session, slot_id) -> SlotRef`: slot `CONTESTED` (`NOWAIT`), returns the slot read after the lock | H1 (L07), H8 (L09) |
| `assignment_service` (weekly-schedule 2.5a) | `transfer_by_handoff(session, *, slot_id, claimant_id, via_override) -> None`: sets the assignment on the locked slot, does not cancel the offer | H8 |

## Data Models

### 2.7 Tables used

`handoff_offers` (written, owner `shift-handoffs`, platform 5.3, no change). Read: `shift_slots`, `weekly_schedules`, `user_job_roles`, `users` (`is_active`, display name), `public_holidays` (through `holiday_service`). Constraints relied on: `uq_handoff_offers_active_slot`, the `CHECK` on `status`, the three `CHECK` on `claimant_id` (`<> offering_employee_id`; null in `OPEN`; not null in `CLAIMED`, `APPROVED`, `REJECTED`), `CHECK (rejection_reason IS NULL OR status = 'REJECTED')`, `CHECK ((status = 'CANCELLED') = (cancellation_source IS NOT NULL))`, indexes `ix_handoff_offers_status`, `ix_handoff_offers_offering_employee_id`, `ix_handoff_offers_claimant_id`. A cancelled or expired offer keeps its `claimant_id`, so a Claimant still sees the offer (REQ-HANDOFF-18.2, 18.4). Implements REQ-HANDOFF-03.4, 05.5, 12.1, 17.1.

## 3. Offer lifecycle

### 3.1 State diagram

```mermaid
stateDiagram-v2
    [*] --> OPEN : Offering Employee creates (H1)
    OPEN --> CLAIMED : Eligible Coworker claims (H7)
    CLAIMED --> APPROVED : Shift Manager approves (H8)
    CLAIMED --> REJECTED : Shift Manager rejects (H9)
    OPEN --> CANCELLED : Offering Employee (H10) or SYSTEM after an assignment change
    CLAIMED --> CANCELLED : Offering Employee (H10) or SYSTEM after an assignment change
    OPEN --> EXPIRED : SYSTEM, slot start not later than now
    CLAIMED --> EXPIRED : SYSTEM, slot start not later than now
    APPROVED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
    EXPIRED --> [*]
```

`TRANSITIONS` holds exactly these nine `(status, action)` entries: `(OPEN, CLAIM)`, `(CLAIMED, APPROVE)`, `(CLAIMED, REJECT)`, `(OPEN, CANCEL)`, `(CLAIMED, CANCEL)`, `(OPEN, SYSTEM_CANCEL)`, `(CLAIMED, SYSTEM_CANCEL)`, `(OPEN, EXPIRE)`, `(CLAIMED, EXPIRE)`. No entry starts in a terminal state and no entry has `OPEN` as target. `OPEN` is set only by the insert in H1 (REQ-HANDOFF-17.5). There is no action for a Claimant to withdraw a claim; a Claimant's cancel request is a `403` (REQ-HANDOFF-17.4, 13.2). Implements REQ-HANDOFF-17.2, 17.3.

### 3.2 Transitions: actor and guard

| # | Transition | Actor | Guard (all must hold) | Audit entry | Implements |
| --- | --- | --- | --- | --- | --- |
| T1 | none to `OPEN` | Offering Employee | Slot assigned to the actor; schedule `PUBLISHED` or `LOCKED`; `slot_start > now`; no active offer on the slot | none | 01.1, 02, 03 |
| T2 | `OPEN` to `CLAIMED` | Eligible Coworker | Not the Offering Employee; holds the slot's Job Role; `slot_start > now` | none | 05.1, 06 |
| T3 | `CLAIMED` to `APPROVED` | Shift Manager | Claimant `is_active`; `slot_start > now`; no Violation, or an accepted Emergency Override | `HANDOFF_APPROVED` (USER) | 07 to 10 |
| T4 | `CLAIMED` to `REJECTED` | Shift Manager | Status `CLAIMED` | `HANDOFF_REJECTED` (USER) | 11, 12 |
| T5 | `OPEN` or `CLAIMED` to `CANCELLED`, source `EMPLOYEE` | Offering Employee | The actor is the Offering Employee | `HANDOFF_CANCELLED` (USER) | 13 |
| T6 | `OPEN` or `CLAIMED` to `CANCELLED`, source `SYSTEM` | SYSTEM, inside S7 | The Shift Manager replaces or removes the assigned Employee in `PUBLISHED` or `LOCKED` (not the same Employee) | `HANDOFF_CANCELLED` (SYSTEM) | 14 |
| T7 | `OPEN` or `CLAIMED` to `EXPIRED` | SYSTEM, on read or mutation | `slot_start <= now` | `HANDOFF_EXPIRED` (SYSTEM) | 15 |

### 3.3 What each action does in each state

Order of checks inside a request: role, offer exists, visibility (403), state (409), input (422), rules (422). So a user who may not act gets `403` even on a terminal offer (REQ-HANDOFF-21.4, 21.5), and an authorized user gets `409` (REQ-HANDOFF-17.1).

| Action (route) | `OPEN` | `CLAIMED` | `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED` |
| --- | --- | --- | --- |
| Create for the same slot (H1) | `409` | `409` | Allowed if the slot is still a future slot of the requester (new row, 03.3) |
| Claim (H7) | `CLAIMED` | `409`, Claimant unchanged | `409` |
| Approve (H8) | `409` | `APPROVED`, or `422 RULE_VIOLATION` and stays `CLAIMED` | `409` |
| Reject (H9) | `409` | `REJECTED` | `409` |
| Cancel by Offering Employee (H10) | `CANCELLED` | `CANCELLED` | `409` |
| Assignment change by a Shift Manager (hook) | `CANCELLED`, SYSTEM | `CANCELLED`, SYSTEM | No active offer, nothing to do |
| Time (settle) | `EXPIRED` when due | `EXPIRED` when due | no change |

## 4. Creating and claiming

### 4.1 Create (H1, lock L07), REQ-HANDOFF-01 to 03

Steps run through `CheckPipeline` (platform 3.2). Locks are taken in step 4 in the hierarchy of platform 4.2, and the checks of steps 3 and 5 are evaluated again on the locked rows ("lock, then verify").

| # | Step | Stage | Failure |
| --- | --- | --- | --- |
| 1 | `peek("shift_slot_id")`. If it is a valid UUID: read the slot and its schedule id without a lock; `lifecycle_service.settle_schedule`; `settle_offers(slot_id)` (own transactions). A missing or malformed value skips steps 1 to 5 and step 6 answers `422`. | 3 | none |
| 2 | Well-formed id, no such slot | 3 | `404` (02.3) |
| 3 | Schedule `DRAFT`: `403` (02.5). Slot not assigned to the actor, or unassigned: `403` (02.1, 02.4). This check comes before the time check, so a started slot of a coworker gives `403` (02.4). | 4 | `403` |
| 4 | Main transaction. Schedule `GUARD_SHARE`; slot `CONTESTED` through `assignment_service.lock_slot_for_handoff(session, slot_id)` (weekly-schedule 2.5a), which returns the slot read after the lock. Re-read schedule status and slot; repeat step 3 on the locked rows. If an assignment change committed first, the requester is no longer assigned and gets `403`. | 4, 5 | `403`; `409` lock lost |
| 5 | Schedule `OPEN_FOR_AVAILABILITY` or `COMPLETED`: `409` (02.6). `not can_offer(slot_start, now)`: `409` (02.2; at `slot_start == now` too). `find_active_for_slot` finds an offer: `409` and that offer is unchanged (03.1). | 5 | `409` |
| 6 | `body.parse()` into `HandoffCreateRequest` (strict; unknown fields and `offering_employee_id` are rejected, 21.2) | 6 | `422` |
| 7 | Insert `OPEN`, `created_at = now`, `offering_employee_id = actor.id`; commit. A lost race on `uq_handoff_offers_active_slot` is `409` (03.2). No audit entry (20.10). The assignment is unchanged (01.2). | none | `409` |

### 4.2 One active offer per slot, REQ-HANDOFF-03

Three guards, each enough on its own: the pre-check of step 5, the slot lock of step 4 that serializes creation requests for one slot, and the partial unique index `uq_handoff_offers_active_slot` (platform 4.3). A terminal offer is outside the index, so a new offer is accepted while the slot is still a future slot of the requester (03.3, 03.4). Invariant I1: while an offer is active, the slot is assigned to the Offering Employee. It holds because the slot changes only through S7 (which cancels the offer in the same transaction, 6.3) or through approval (which ends the offer).

### 4.3 Visibility and eligibility, REQ-HANDOFF-04, 06

- **List (H3).** One query: offers with `status = 'OPEN'` whose slot requires a Job Role in `user_job_roles` of the actor, and `offering_employee_id <> actor.id`, ordered by `slot_start, id` (04.1). The actor id comes from the session only.
- **One offer (H6, claim, cancel).** The service reads the offer, then `employee_holds_job_role` and calls `viewer_relation`. H6 for an Employee: `OFFERING` or `CLAIMANT` returns the participant DTO in any state; `ELIGIBLE_OPEN` returns the open DTO (04.2); `NONE` returns `403` (04.3, 04.4); a missing offer is `404` before (04.5).
- **Identity.** `OpenHandoffOfferRead` has no field that can carry the Offering Employee: no user id, no name, no `created_at` (04.7). Other Employees' contact details and hours never appear in any DTO of this spec (04.6).
- **Immutable inputs.** Offering Employee, slot and required Job Role never change while an offer exists (a slot changes only in `DRAFT`), so these `403` checks need no lock. The Claimant's own qualification is read once; a concurrent removal is judged in serial order (before the claim: `403`; after: the claim stands and R1 is checked at approval, REQ-HANDOFF-07.2).

### 4.4 Claim (H7, lock L08), REQ-HANDOFF-05, 06

| # | Step | Stage | Failure |
| --- | --- | --- | --- |
| 1 | `settle_offer(offer_id)`; `settle_schedule` of the offer's schedule | 3 | none |
| 2 | Offer not found or malformed id | 3 | `404` (06.4) |
| 3 | Actor is the Offering Employee: `403` (06.1). Actor does not hold the Job Role: `403` (06.2). This comes before the state check, so a terminal offer gives `403` to such a user (21.5). | 4 | `403` |
| 4 | Main transaction: offer `CONTESTED` (`NOWAIT`). Re-read. Status not `OPEN`: `409` (05.4, 17.1, 15.4). `slot_start <= now`: `409`. Schedule not `PUBLISHED` or `LOCKED`: `409`. | 5 | `409 CONFLICT` |
| 5 | `body.parse()` of `EmptyBody` | 6 | `422` |
| 6 | `mark_claimed`: one `UPDATE ... SET status = 'CLAIMED', claimant_id = :actor WHERE id = :id AND status = 'OPEN'`; commit. No audit entry (20.10). The assignment stays with the Offering Employee (05.6). | none | `409` if 0 rows |

The claim checks the Job Role and nothing else: R1 to R4 are not evaluated (06.5, 06.6). The `NOWAIT` lock makes the second concurrent claim fail at once with `409 CONFLICT`, and a claim that arrives after the commit finds `CLAIMED` (05.2 to 05.5). The Claimant is the Employee whose `UPDATE` committed (05.3). A claim works in `LOCKED` and at `slot_start - 1 s` (16.2, boundary table of 7.1).

## 5. Approval

### 5.1 Claimant re-validation scope, REQ-HANDOFF-07

H8 calls `validation_service.validate_claimant(session, slot_id=..., claimant_id=...)` once, after taking its locks. It is the Claimant scope of rule-engine 3.6: the Claimant's other assigned spans in the window plus the offered slot as candidate, with the four rules R1 to R4 evaluated together and all Violations returned (07.1, 07.3). The offer stores no snapshot of the claim time, and the policy is read first and once by the engine, so the validation uses the Claimant's current assignments, Job Roles and policy (07.2). If the Claimant's other assignments changed after the claim, the result is a `422` with the Violations, or an approval when none remain (07.5, 07.6). `validate_claimant` does not read the offer; this service checks `CLAIMED` first (rule-engine, "Validation Scopes and Queries"). The Claimant row is locked `GUARD_EXCLUSIVE`, so the loaded data cannot change during the call.

### 5.2 Steps in one request (H8, lock L09)

| # | Step | Stage | Failure |
| --- | --- | --- | --- |
| 1 | `settle_offer(offer_id)`; `settle_schedule` | 3 | none |
| 2 | Offer not found or malformed id | 3 | `404` (10.4) |
| 3 | No visibility scope for a Shift Manager (Employee and HR Admin were refused at stage 2: `403`, 10.1, 10.2) | 4 | none |
| 4 | Unlocked read: status not `CLAIMED` (`OPEN`: 10.3; terminal: 17.1; just expired: 15.4) | 5 | `409` |
| 5 | Main transaction, L09 order of platform 4.2: schedule `GUARD_SHARE`; offering Employee and Claimant `GUARD_EXCLUSIVE` in ascending id (Claimant id read in step 4, verified after the locks); slot locked with `assignment_service.lock_slot_for_handoff(session, slot_id)` (`CONTESTED`, same position in the L09 order); offer `CONTESTED`. Re-read the offer: still `CLAIMED` with the same Claimant. | 5 | `409 CONFLICT` |
| 6 | Claimant `is_active = false`: `409`, also with an override (07.7). `slot_start <= now`: `409`, also with an override (09.4, OVER-03.2). Slot (the `SlotRef` of step 5) not assigned to the Offering Employee (I1 broken): `409`. | 5 | `409` |
| 7 | `validate_claimant(...)` (5.1) | 7 input | none |
| 8 | `override_service.decide(actor=..., action=CoveredAction.APPROVE_HANDOFF, schedule_status=..., body=body, violations=..., target=OverrideTarget(slot, claimant, offer), now=now)` (5.4) | 5 | `409`, `409 OVERRIDE_MISMATCH`, `422`, `403` |
| 9 | `body.parse()` into `ApproveRequest` | 6 | `422` |
| 10 | Violations present and outcome `NOT_REQUESTED`: `RuleViolationError` with all Violations; offer stays `CLAIMED`, assignment unchanged (07.3) | 7 | `422 RULE_VIOLATION` |
| 11 | Write (5.3), `override_service.apply(...)`, commit | none | `500` if a write or the audit insert fails |

A `LOCKED` schedule needs no override for an approval without Violations (08.3, REQ-SCHED-06.4). Steps 6 before 8 put `409 CONFLICT` ahead of `OVERRIDE_MISMATCH` (REQ-OVER-03.6). Implements REQ-HANDOFF-07 to 10, 21.1 to 21.4.

### 5.3 Transfer and audit in one transaction, REQ-HANDOFF-08, 14.4, 20.1

In the main transaction of step 11: (1) `assignment_service.transfer_by_handoff(session, slot_id=slot_id, claimant_id=claimant_id, via_override=(outcome is ACCEPTED))`; (2) `mark_resolved(APPROVED, expected={CLAIMED}, reviewed_by_id=actor.id, resolved_at=now)`; (3) `AuditWriter.record(HANDOFF_APPROVED)`; (4) `override_service.apply`, which writes `EMERGENCY_OVERRIDE` only for `ACCEPTED`. All four commit together or none (08.2, platform 4.1 rule 4). The transfer does not call `cancel_for_assignment_change`: the offer is the one being approved (14.4). `assigned_via_override` follows weekly-schedule 5.1: `true` only for `ACCEPTED`, `false` for every other save. Afterwards the Claimant's schedule includes the slot and the former Offering Employee's does not (08.4, 08.5, REQ-SCHED-14.4).

### 5.4 Override hook, REQ-HANDOFF-09

The override rules belong to `emergency-override`. This spec passes in and takes back, as weekly-schedule 5.2 does for S7:

| Item | Content |
| --- | --- |
| In | `body` (the raw `override` object, if any), the Violations of step 7, `schedule_status` (`PUBLISHED` or `LOCKED`), target (slot, Claimant, offer), `now`. |
| Out | `NOT_REQUESTED` (continue with step 10); `NORMAL_ACTION` (override sent, no Violation, empty rule codes: approve as a normal action, `override_applied: false`); `ACCEPTED` (approve despite Violations, 09.2). Or an error raised by the hook. |
| Not accepted | The hook raises and the transaction rolls back: offer `CLAIMED`, assignment unchanged (09.3). |

Implements REQ-HANDOFF-09.1 to 09.4. Open Question 2 passes the member name and target fields to the emergency-override design. `OverrideOutcome` is a frozen dataclass with `kind` (`NOT_REQUESTED`, `NORMAL_ACTION`, `ACCEPTED`), the trimmed `justification` and the named `rule_codes` (emergency-override design 2.1, team decision on its open question 1); in this document "outcome is `ACCEPTED`" means `outcome.kind is ACCEPTED`, and `apply` takes the Justification from the outcome.

## 6. Rejection, cancellation and automatic cancellation

### 6.1 Reject (H9, lock L10), REQ-HANDOFF-11, 12

Steps: `settle_offer`, `settle_schedule`; `404` (11.4); no visibility scope (Employee and HR Admin get `403` at stage 2, 11.2); main transaction with offer `CONTESTED`, re-read, status not `CLAIMED` gives `409` (11.3: `OPEN`; 17.1; 15.4); `body.parse()` into `RejectRequest`; `reason = normalize_reason(raw)`; `reason_too_long` gives `422 VALIDATION_ERROR` with field `reason` and the offer stays `CLAIMED` (12.3); `mark_resolved(REJECTED, reviewed_by_id, rejection_reason, resolved_at=now)`; `HANDOFF_REJECTED`; commit. Reason rules: trimmed first, then at most 500 characters (the 500-character limit counts trimmed text, so 500 characters with trailing spaces pass); a reason empty after trimming is stored as `NULL` (12.1, 12.2, 12.4). The Offering Employee stays assigned (11.1). The route has no `override` field, so one gives `422` (platform 6.3).

### 6.2 Cancel by the Offering Employee (H10, lock L10), REQ-HANDOFF-13

Steps: `settle_offer`, `settle_schedule`; `404` (13.4); actor is not the Offering Employee: `403` (13.2, includes the Claimant); main transaction with offer `CONTESTED`; status not `OPEN` or `CLAIMED`: `409`; `EmptyBody`; `mark_resolved(CANCELLED, cancellation_source=EMPLOYEE, resolved_at=now)`; `HANDOFF_CANCELLED` with the Offering Employee as `actor`; commit. Allowed in `LOCKED` (16.3). The assignment is unchanged (13.1). Shift Manager and HR Admin are refused at stage 2 (13.3).

### 6.3 SYSTEM cancellation called by weekly-schedule S7, REQ-HANDOFF-14

In S7 (weekly-schedule 5.2) step 4 calls `lock_active_offer_for_slot` after the slot lock, and step 10 calls `cancel_for_assignment_change` when the previous Employee is not null and differs from the new one. The offer, the assignment, the override entry and `assigned_via_override` commit together (14.6, REQ-OVER-10.4). A rejected S7 (`422`, `409`, rollback) leaves the offer as it was (14.3). The same Employee keeps the offer (14.7). Both a direct change in `PUBLISHED` (14.1) and an accepted override in `PUBLISHED` or `LOCKED` (14.2) use the same two hooks. The Shift Manager's new assignment stays (14.5). If the offer is locked by a claim, approval, rejection or cancellation, S7 gets `409` and saves nothing (22.2, section 11).

## 7. Expiry

### 7.1 The exact instant, REQ-HANDOFF-15

Let S be `slot_start`. An offer is due when it is active and `S <= now` (`is_due_for_expiry`); an offer may be created only when `S > now` (`can_offer`). Both use the same two instants as the requirements: equality means started. The grid below is the unit test of `domain/handoff.py` with `FakeClock` (platform 13.3).

| Instant | Create | Read `OPEN` or `CLAIMED` | Claim | Approve, reject, cancel |
| --- | --- | --- | --- | --- |
| S minus 1 second | `201` | active | `CLAIMED` | allowed |
| S | `409` | `EXPIRED`, `HANDOFF_EXPIRED` | `409`, offer `EXPIRED` | `409`, offer `EXPIRED` |
| S plus 1 second | `409` | `EXPIRED` | `409` | `409` |

A second read at S plus 1 minute finds the offer terminal and writes nothing (15.6, 20.8). Expiry never changes the assignment (15.5).

### 7.2 The settle step of offers (L12)

Implements platform 4.5 for offers. Three entry points share one private step `_settle_one(offer_id)`: `settle_offers(slot_id)` (hook), `settle_offer(offer_id)` and `settle_all_due_offers()`.

1. `now = clock.now()`. Read the offer and slot start without a lock. `is_due_for_expiry` false: return (no transaction opened).
2. Open a transaction; `lock_for_settle` (`FOR UPDATE`, blocking); re-read; take a new `now`; evaluate again.
3. Still due: `mark_resolved(EXPIRED, expected={OPEN, CLAIMED}, resolved_at=now)` (`cancellation_source` stays `NULL`), then `AuditWriter.record(actor SYSTEM, HANDOFF_EXPIRED, timestamp=now)`. Commit. A failed audit insert rolls back the whole step and the request ends with `500` (20.12).
4. A violation of `uq_audit_once_per_entity` is caught and treated as "already settled" (15.6, 20.8).

The timestamp of the entry and `resolved_at` are the time at which the expiry was evaluated, and `details` carries the slot start time (20.11).

### 7.3 When it runs

| Routes | Offer settle (before stage 3 completes) | Schedule settle |
| --- | --- | --- |
| H1 | `settle_offers(slot_id)` | `settle_schedule` |
| H2 to H5 | `settle_all_due_offers()`: every active offer with `slot_start <= now`, not only the page, so filters and `total_count` are correct (15.3) | none (platform 4.5) |
| H6 | `settle_offer(offer_id)` | none |
| H7 to H10 | `settle_offer(offer_id)` | `settle_schedule` |
| S7 (weekly-schedule) | `settle_offers(slot_id)` | by weekly-schedule |

A request that is refused after it caused an expiry keeps the expiry, because the settle commits first (platform 4.1 rule 3, 15.4). No background process runs (15.7). The Audit View (route U1) settles first: before it reads, the audit-log design calls `settle_all_due_offers()` and `settle_due_schedules()`, so a due `HANDOFF_EXPIRED` entry is never missing from an audit read (Open Question 4, closed).

### 7.4 Locking a schedule does not expire offers, REQ-HANDOFF-16

`settle_schedule` changes only `weekly_schedules`; it never calls this service. The due test has no schedule input, only status, `slot_start` and `now`. Claim, cancel, approval and rejection accept schedule `PUBLISHED` and `LOCKED` alike. A `COMPLETED` schedule needs every slot ended, so each of its offers is due and is expired by the next offer read. Tests: an offer `OPEN` and one `CLAIMED` survive the `PUBLISHED` to `LOCKED` transition unchanged (16.1) and can be claimed (16.2), cancelled (16.3) and approved (08.3) in `LOCKED`.

## 8. Views

### 8.1 One DTO per audience (platform 3.7), REQ-HANDOFF-18, 19

The audience is chosen from `actor.system_role` and the relation of 4.3, never from the request.

| DTO | Audience | Routes | Content |
| --- | --- | --- | --- |
| `OpenHandoffOfferRead` | Eligible Coworker, offer `OPEN` | H3, H6 | `id`, `status`, slot start, end, required Job Role, holiday flag. Nothing about the Offering Employee. |
| `HandoffOfferParticipantRead` | Offering Employee or Claimant | H1, H4, H5, H6, H7, H10 | Offer, slot, `my_role`, Display Name of the other party (once a Claimant exists), `rejection_reason`, `cancellation_source`, times. |
| `HandoffOfferStaffRead` | Shift Manager, HR Admin | H2, H6, H8, H9 | Offer, slot, user ids and Display Names of both parties, `reviewed_by_id`, reason, source, times. |

Display Names are read at response time by `UserDirectory.display_names` and never stored (platform 3.7). Responses carry `Cache-Control: no-store` (platform 6.1), and every read goes to the database, so the next response shows the new state (18.3).

### 8.2 What an Employee sees before and after a claim

| Viewer | Offer `OPEN` | Offer `CLAIMED` | After `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED` |
| --- | --- | --- | --- |
| Offering Employee | Participant DTO, `other_party_display_name: null` (18.1) | Participant DTO with the Claimant's name (18.7) | Same offer with its state; `rejection_reason` when `REJECTED` (18.9); `cancellation_source` when `CANCELLED` (18.10); the Claimant's name if the offer had one |
| Eligible coworker | In H3 and H6 as open DTO, no identity (04.2, 04.7) | `403` in H6, absent from H3 (04.4) | `403` in H6, absent from H3 (04.4, 18.5) |
| Claimant | Not yet a Claimant | Participant DTO in H5 and H6 with the Offering Employee's name (18.2, 18.8) | Same offer in H5 with its state, reason and source |
| Employee without the Job Role, other Employee | `403` | `403` | `403` |

### 8.3 Staff lists, filters and paging (closes requirements open question 12)

- **H2** `GET /handoff-offers?status&weekly_schedule_id&page&page_size`. `status` is one `HandoffStatus` value (an unknown value is `422`); `weekly_schedule_id` is a UUID (malformed is `422`; an unknown id returns an empty page). Both filters combine with AND. Order: `created_at` descending, then `id`. Paging is that of platform 6.1 (default 50, maximum 200). Same content for Shift Manager and HR Admin (19.1, 19.2). Employees get `403` at stage 2.
- **H4, H5** `GET /handoff-offers/mine`, `/claims?page&page_size`: paged, same order, every state (18.1, 18.2, 18.4), because the history of one Employee is not bounded by team size.
- **H3** is not paged: the active offers a person can claim are bounded by the future slots of the open weeks. Order: `slot_start`, then `id`.

## 9. API details (closes requirements open question 12)

All paths start with `/api/v1`. Inputs are deferred and strict (platform 3.2, 6.1); unknown fields and unknown query parameters give `422`. A missing body on H7 and H10 is read as `{}`. Every route answers `401` and `403` (CSRF or role) first (platform 3.1); the "Errors" column starts after them and is in check order. Identity comes from the session only (21.2).

### 9.1 DTOs (`UUID`; `datetime` in UTC with `Z`; every response field is always present, an absent value is `null`)

| DTO | Fields |
| --- | --- |
| `HandoffCreateRequest` (request) | `shift_slot_id: UUID` |
| `ApproveRequest` (request) | `override: OverrideRequest \| null` (platform 6.3) |
| `RejectRequest` (request) | `reason: str \| null`, optional key; trimmed, at most 500 characters after trimming (`MAX_REASON_LENGTH`) |
| `OfferListQuery` (H2) | `status: HandoffStatus \| null`, `weekly_schedule_id: UUID \| null`, `page: int`, `page_size: int` |
| `HandoffSlotRead` | `start_time`, `end_time`, `start_date: date`, `required_job_role: JobRoleRead`, `is_holiday_shift: bool` |
| `UserRefRead` | `id: UUID`, `display_name: str` |
| `OpenHandoffOfferRead` | `id`, `status`, `shift_slot: HandoffSlotRead` |
| `HandoffOfferParticipantRead` | `id`, `status`, `my_role: "OFFERING" \| "CLAIMANT"`, `shift_slot: HandoffSlotRead`, `other_party_display_name: str \| null`, `rejection_reason: str \| null`, `cancellation_source: "EMPLOYEE" \| "SYSTEM" \| null`, `created_at`, `resolved_at: datetime \| null` |
| `HandoffOfferStaffRead` | `id`, `status`, `shift_slot_id: UUID`, `weekly_schedule_id: UUID`, `shift_slot: HandoffSlotRead`, `offering_employee: UserRefRead`, `claimant: UserRefRead \| null`, `reviewed_by_id: UUID \| null`, `rejection_reason`, `cancellation_source`, `created_at`, `resolved_at` |
| `ApproveResult` | `handoff_offer: HandoffOfferStaffRead`, `override_applied: bool`, `overridden_rule_codes: list[str]` (empty unless applied; platform 6.2) |

### 9.2 Routes

| ID | Method and path | Success | Errors in check order (after `401`, `403`) | Settle, locks | Implements |
| --- | --- | --- | --- | --- | --- |
| H1 | `POST /handoff-offers` | `201` `HandoffOfferParticipantRead` | `404` unknown slot; `403` `DRAFT` schedule or slot not assigned to the actor; `409` schedule `OPEN_FOR_AVAILABILITY` or `COMPLETED`, slot start `<= now`, active offer exists, lock lost; `422` missing or malformed `shift_slot_id`, unknown field | settle schedule and offers of the slot; L07 | 01, 02, 03, 21 |
| H2 | `GET /handoff-offers` | `200` `Page[HandoffOfferStaffRead]` | `422` invalid paging, status or schedule id | `settle_all_due_offers`; L18 | 19, 15.3 |
| H3 | `GET /handoff-offers/open` | `200` `Items[OpenHandoffOfferRead]` | `422` any query parameter | `settle_all_due_offers`; L18 | 04.1, 04.7, 15.3 |
| H4 | `GET /handoff-offers/mine` | `200` `Page[HandoffOfferParticipantRead]` | `422` paging | same; L18 | 18.1, 18.4 |
| H5 | `GET /handoff-offers/claims` | `200` `Page[HandoffOfferParticipantRead]` | `422` paging | same; L18 | 18.2, 18.4 |
| H6 | `GET /handoff-offers/{offer_id}` | `200` open, participant or staff DTO | `404`; `403` Employee who is neither participant nor eligible on an `OPEN` offer | `settle_offer`; L18 | 04.2 to 04.5, 18, 19 |
| H7 | `POST /handoff-offers/{offer_id}/claim` | `200` `HandoffOfferParticipantRead` | `404`; `403` own offer or Job Role not held; `409` not `OPEN`, started, lock lost; `422` body field | settle offer and schedule; L08 | 05, 06, 15.4, 17.1 |
| H8 | `POST /handoff-offers/{offer_id}/approve` | `200` `ApproveResult` | `404`; `409` not `CLAIMED`, Claimant inactive, started, lock lost, hook `CONFLICT` or `OVERRIDE_MISMATCH`; `422 VALIDATION_ERROR` bad override shape or unknown field; `422 RULE_VIOLATION` with `violations` | settle offer and schedule; L09 | 07, 08, 09, 10 |
| H9 | `POST /handoff-offers/{offer_id}/reject` | `200` `HandoffOfferStaffRead` | `404`; `409` not `CLAIMED`, lock lost; `422` reason over 500, unknown field | settle offer and schedule; L10 | 11, 12 |
| H10 | `POST /handoff-offers/{offer_id}/cancel` | `200` `HandoffOfferParticipantRead` | `404`; `403` not the Offering Employee; `409` not active, lock lost; `422` body field | settle offer and schedule; L10 | 13 |

A malformed path id is `404` (platform 6.1). A lock timeout is `409` (platform 3.6). Every `403`, `404`, `409` and `422` leaves offers, assignments and audit entries unchanged (20.7), except an expiry the request itself caused (7.3). Violations in the `422 RULE_VIOLATION` body have the format of `structure.md` ("Rule violation details").

## 10. Audit entries (REQ-HANDOFF-20)

Every entry is written with `AuditWriter.record(session, ...)` in the main transaction of the change it records, or in the settle transaction for `HANDOFF_EXPIRED`; if the insert fails, the change is not saved (20.12, platform 4.1 rule 4). `entity_type` is `HANDOFF_OFFER` and `entity_id` the offer. `details` holds user ids and slot ids only, never names or emails (20.6). The Pydantic models of `details` are added to `schemas/audit_details.py` (owner `audit-log`, Open Question 3).

| Action | Written by | `actor` | `timestamp_utc` | `details` |
| --- | --- | --- | --- | --- |
| `HANDOFF_APPROVED` | H8 | approving Shift Manager (`USER`) | `now` | `shift_slot_id`, `offering_employee_id`, `claimant_id` (20.1) |
| `HANDOFF_REJECTED` | H9 | rejecting Shift Manager | `now` | the three ids and `rejection_reason: str \| null` (20.2, 20.9) |
| `HANDOFF_CANCELLED` by Employee | H10 | Offering Employee | `now` | the three ids (`claimant_id` may be null), `previous_status`, `cancellation_source: "EMPLOYEE"` (20.3) |
| `HANDOFF_CANCELLED` by SYSTEM | hook `cancel_for_assignment_change` | `SYSTEM` | `now` of S7 | same, `cancellation_source: "SYSTEM"` (20.4) |
| `HANDOFF_EXPIRED` | settle step | `SYSTEM` | evaluation time (20.11) | the three ids, `previous_status`, `shift_start_time` (UTC) |

No entry for creation or claim (20.10) and none for a refused request (20.7). An accepted override adds one separate `EMERGENCY_OVERRIDE` entry through `override_service.apply` (REQ-OVER-09). `uq_audit_once_per_entity` allows one `HANDOFF_EXPIRED` per offer (20.8).

## 11. Concurrency (REQ-HANDOFF-22, NFR-CONC-01)

The loser gets `409 CONFLICT`: by `NOWAIT` on a lock the winner holds (`55P03`, platform 3.6), or by the state check after the winner committed. "Concurrent" and "judged at its own `now`" are defined in platform 4.2 and 4.4.

| Pair on one offer or slot | Mechanism | Winner | Loser | Implements |
| --- | --- | --- | --- | --- |
| Claim vs claim | Offer `CONTESTED` (L08) and `WHERE status = 'OPEN'` | First lock holder; it becomes the Claimant | `409`; Claimant unchanged | 05.2 to 05.5, 22.1, 22.3 |
| Claim vs cancel | Offer lock (L08, L10) | First lock holder | `409` (cancel sees `CLAIMED` only after the claim commits; a claim after the cancel sees `CANCELLED`) | 22.1 |
| Approve vs reject | Offer lock (L09, L10) | First lock holder | `409` | 22.1 |
| Approve vs expiry | Settle waits on the offer row (`FOR UPDATE`); approve uses `NOWAIT`. Approve at `now >= S` expires the offer in its own step 1 and gets `409` | Approve if it judged `now < S` and holds the lock first; otherwise the expiry | `409` (approve) or a no-op settle that finds `APPROVED` | 15.4, 22.1 |
| Claim vs expiry, cancel vs expiry | Same as the previous row | Same | Same | 15.4, 22.1 |
| Cancel vs assignment change (T6) | S7 holds the slot lock, then `lock_active_offer_for_slot` takes the offer lock `NOWAIT` | First lock holder | If cancel holds the offer: S7 gets `409`, assignment unchanged (22.2). If S7 holds both: cancel gets `409` | 14.6, 22.1, 22.2 |
| Claim, reject or approve vs assignment change | Same as the previous row (approve also needs the slot lock) | First lock holder | The other one: `409` | 22.1, 22.2 |
| Create vs create | Slot `CONTESTED` and `uq_handoff_offers_active_slot` | One insert | `409` | 03.2 |
| Create vs assignment change | Both need the slot lock | First lock holder. After S7 commits, create re-verifies and gets `403`; after create commits, S7 cancels the new offer | `409` or `403` | 22.1, I1 |
| Claim vs approve | Cannot overlap: claim needs `OPEN`, approve needs `CLAIMED` | by state | `409` | 17.1 |

Deadlocks cannot occur: claim, reject and cancel hold only the offer lock; H1, H8 and S7 take schedule, users, slot and offer in the hierarchy of platform 4.2, and the `NOWAIT` locks never wait. The tests of 15 create each overlap with `core.probes.after_lock` (platform 13.4).

## 12. Sequence diagrams

### (a) Claim and approval with re-validation

```mermaid
sequenceDiagram
    autonumber
    participant C as Eligible coworker SPA
    participant SM as Shift Manager SPA
    participant HS as handoff_service
    participant AS as assignment_service
    participant VS as validation_service
    participant DB as PostgreSQL
    C->>HS: POST /handoff-offers/{id}/claim
    HS->>DB: settle offer and schedule (own transactions, nothing due)
    HS->>DB: BEGIN, offer FOR UPDATE NOWAIT
    HS->>HS: status OPEN, not the offerer, holds the Job Role
    HS->>DB: UPDATE status CLAIMED, claimant_id, COMMIT
    HS-->>C: 200 participant DTO with the offerer name
    SM->>HS: POST /handoff-offers/{id}/approve
    HS->>DB: settle, BEGIN, schedule FOR SHARE, both users FOR NO KEY UPDATE
    HS->>AS: lock_slot_for_handoff(session, slot_id)
    AS->>DB: slot FOR UPDATE NOWAIT
    AS-->>HS: SlotRef
    HS->>DB: offer FOR UPDATE NOWAIT
    HS->>HS: status CLAIMED, Claimant active, slot start later than now
    HS->>VS: validate_claimant(slot, claimant)
    VS-->>HS: no Violation
    HS->>AS: transfer_by_handoff(session, slot_id, claimant_id, via_override false)
    AS->>DB: UPDATE slot assigned employee to Claimant
    HS->>DB: UPDATE status APPROVED, INSERT audit HANDOFF_APPROVED
    HS->>DB: COMMIT
    HS-->>SM: 200 ApproveResult, override_applied false
```

### (b) Approval blocked by a violation

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager SPA
    participant HS as handoff_service
    participant VS as validation_service
    participant OV as override_service
    participant DB as PostgreSQL
    SM->>HS: POST /handoff-offers/{id}/approve {}
    HS->>DB: settle, BEGIN, take locks, status CLAIMED
    HS->>VS: validate_claimant(slot, claimant)
    VS-->>HS: R3_MIN_REST violation
    HS->>OV: decide(APPROVE_HANDOFF, body without override, violations)
    OV-->>HS: NOT_REQUESTED
    HS-->>DB: ROLLBACK (offer stays CLAIMED, assignment and audit unchanged)
    HS-->>SM: 422 RULE_VIOLATION with detail.violations
    Note over SM,HS: The SPA offers Apply Emergency Override and repeats the request with the override object (platform 8.5)
```

### (c) SYSTEM cancellation during a Shift Manager assignment change

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager SPA
    participant AS as assignment_service
    participant HS as handoff_service
    participant DB as PostgreSQL
    SM->>AS: PUT .../assignment {employee_id}
    AS->>HS: settle_offers(slot_id) (own transaction)
    AS->>DB: BEGIN, schedule FOR SHARE, Employees FOR NO KEY UPDATE, slot FOR UPDATE NOWAIT
    AS->>HS: lock_active_offer_for_slot(session, slot_id)
    HS->>DB: SELECT offer FOR UPDATE NOWAIT
    HS-->>AS: offer id
    AS->>AS: validation, override decision, set assignment
    AS->>HS: cancel_for_assignment_change(session, offer_id, now)
    HS->>DB: UPDATE status CANCELLED, source SYSTEM, INSERT audit HANDOFF_CANCELLED (SYSTEM)
    AS->>DB: COMMIT (assignment, cancellation and audit together)
    AS-->>SM: 200 AssignmentResult
```

### (d) Expiry settled on read

```mermaid
sequenceDiagram
    autonumber
    participant E as Eligible coworker SPA
    participant HS as handoff_service
    participant DB as PostgreSQL
    E->>HS: GET /handoff-offers/open at the shift start time S
    HS->>DB: read due active offers (no lock), slot start not later than now
    HS->>DB: BEGIN, offer FOR UPDATE, re-read, evaluate again
    HS->>DB: UPDATE status EXPIRED, INSERT audit HANDOFF_EXPIRED (SYSTEM), COMMIT
    HS->>DB: read-only snapshot, query open offers for the Job Roles of the actor
    HS-->>E: 200 list without the expired offer
```

A second reader that waits on the row lock re-reads `EXPIRED`, finds nothing due and writes nothing (15.6).

## 13. Screens

Platform 8.3 to 8.8 apply (query client, API client, `ErrorSummary`, `ViolationList`, `OverrideDialog`, `Field`, accessibility). Query keys: `['handoff-offers','open']`, `['handoff-offers','mine',page]`, `['handoff-offers','claims',page]`, `['handoff-offers','staff',filters]`, `['handoff-offers','detail',id]`. Reads refetch on focus and navigation, which triggers settle (platform 8.3). Native controls only, labels from `Field`, text in English (NFR-ACC-01 to 03).

| Mutation | Keys to invalidate |
| --- | --- |
| Offer (H1) or cancel (H10) | `['handoff-offers']`, `['weekly-schedules','detail',scheduleId]` |
| Claim (H7) | `['handoff-offers']` |
| Reject (H9) | `['handoff-offers']` |
| Approve (H8) | `['handoff-offers']`, `['weekly-schedules','detail',scheduleId]`, `['weekly-schedules','validation',scheduleId]`, `['hours-summaries']` |

### 13.1 SCR-12 `/employee/handoffs/open` (H3, H7)

Table with caption "Open shift offers": date and time in the business time zone, Job Role, holiday flag and a "Claim" button per row whose `aria-label` names the shift. No column can show the Offering Employee. A short note says that the manager checks the scheduling rules at approval (06.5). After a claim the row disappears on refetch and a `role="status"` message shows "You claimed this shift. A Shift Manager decides next." with a link to SCR-13. Errors: `409` shows the server message and refetches; `403` and `404` show the message in `ErrorSummary`. Implements REQ-HANDOFF-04, 05, 06.

### 13.2 SCR-13 `/employee/handoffs` (H4, H5, H6, H10)

Two tables, "Offers I made" and "Offers I claimed", with paging. Columns: shift, status, other person (name once claimed), and a "Details" cell: rejection reason for `REJECTED`; "Cancelled by you" or "Cancelled automatically after a manager changed the assignment" for `CANCELLED`; "Expired at shift start" for `EXPIRED`. Offers I made with status `OPEN` or `CLAIMED` have a "Cancel offer" button (H10). After a `409` or `404` on cancel the row is refreshed with H6 (`detail(id)`). Implements REQ-HANDOFF-13, 18.

### 13.3 SCR-23 `/staff/handoffs` (H2, H6, H8, H9)

Table "Handoff offers" with a status filter (labelled `select`) and paging; a `weekly_schedule_id` in the page URL is applied and shown as a removable filter (the screen map gives SCR-23 no schedule picker). Columns: shift, status, offering Employee, Claimant, decided by, reason. The Shift Manager has "Approve" and "Reject" buttons on `CLAIMED` rows; the HR Admin sees the same table with no buttons. Approve sends H8 without override. A `422 RULE_VIOLATION` opens `ViolationList` with the Claimant's name from the row and the button "Apply Emergency Override"; `OverrideDialog` repeats H8 with the `override` object and shows the new list on `OVERRIDE_MISMATCH` (platform 8.5). "Reject" opens a native `<dialog>` with an optional textarea "Reason", the hint "Do not write names or contact details." linked with `aria-describedby` (REQ-AUDIT-06.4) and a 500-character counter; `VALIDATION_ERROR` shows the message under the field. A `409` shows the server message and refreshes the row with H6. Implements REQ-HANDOFF-07 to 12, 19.

### 13.4 Offer button on SCR-10

The per-shift button "Offer this shift" for own future shifts of `PUBLISHED` and `LOCKED` weeks (weekly-schedule 13.5 leaves the action to this spec) calls H1 and invalidates the keys above. `409` shows the server message. Implements REQ-HANDOFF-01, 02.

## Correctness Properties

Verified with parametrized `pytest` tests over explicit grids; no property-based testing library is added (platform, "Correctness Properties").

### Property 1: At most one active offer per slot
For any sequence of create, claim, approve, reject, cancel, expiry and assignment change on one Shift Slot, and for 10 concurrent creations, the slot has at most one offer in `OPEN` or `CLAIMED` after every step, and a terminal offer never counts.

**Validates: Requirements REQ-HANDOFF-03.1, REQ-HANDOFF-03.2, REQ-HANDOFF-03.3, REQ-HANDOFF-03.4.**

### Property 2: An offer never returns to OPEN
For every `(status, action)` pair, `next_status` never returns `OPEN`, returns `None` for every terminal status, and no state-changing request on a terminal offer changes it.

**Validates: Requirements REQ-HANDOFF-17.1, REQ-HANDOFF-17.2, REQ-HANDOFF-17.3, REQ-HANDOFF-17.5.**

### Property 3: Every terminal transition writes exactly one audit entry
For each of T3 to T7, the transition writes exactly one entry with the action of section 10, and creation, claim and every refused request write none; settling twice writes one `HANDOFF_EXPIRED`.

**Validates: Requirements REQ-HANDOFF-15.6, REQ-HANDOFF-20.1, REQ-HANDOFF-20.2, REQ-HANDOFF-20.3, REQ-HANDOFF-20.4, REQ-HANDOFF-20.5, REQ-HANDOFF-20.7, REQ-HANDOFF-20.8, REQ-HANDOFF-20.10.**

### Property 4: Change and entry together
For each of the four audit actions and each injected failure of the audit insert or of the change, either both exist or neither exists.

**Validates: Requirements REQ-HANDOFF-08.2, REQ-HANDOFF-14.6, REQ-HANDOFF-20.12.**

### Property 5: Expiry follows the equality case
For `slot_start` and `now` offsets of -1 second, 0 and +1 second, `is_due_for_expiry` is true if and only if the offer is active and `slot_start <= now`, and `can_offer` is true if and only if `slot_start > now`.

**Validates: Requirements REQ-HANDOFF-02.2, REQ-HANDOFF-15.1, REQ-HANDOFF-15.2.**

### Property 6: The assignment follows the offer
After every action sequence, an active offer implies that the slot is assigned to its Offering Employee (I1); after `APPROVED` the slot is assigned to the Claimant; after any other outcome it is assigned as before, except by a Shift Manager change.

**Validates: Requirements REQ-HANDOFF-01.2, REQ-HANDOFF-05.6, REQ-HANDOFF-08.1, REQ-HANDOFF-11.1, REQ-HANDOFF-13.1, REQ-HANDOFF-14.5, REQ-HANDOFF-15.5.**

### Property 7: Open offers never reveal the Offering Employee
For every H3 and H6 response to an Eligible Coworker and for every offer state, the serialized body contains neither the Offering Employee's id nor name, and no Employee receives an offer of another Employee outside 4.3.

**Validates: Requirements REQ-HANDOFF-04.1, REQ-HANDOFF-04.3, REQ-HANDOFF-04.4, REQ-HANDOFF-04.7, REQ-HANDOFF-18.5.**

### Property 8: One winner
For each pair of actions in section 11, with 10 overlapping requests, exactly one succeeds, the others get `409 CONFLICT`, and offer, assignment and audit rows equal those of the winner alone.

**Validates: Requirements REQ-HANDOFF-05.2, REQ-HANDOFF-05.3, REQ-HANDOFF-22.1, REQ-HANDOFF-22.2, REQ-HANDOFF-22.3, NFR-CONC-01.**

## Error Handling

All errors use the classes and body of platform 3.6; per-route cases are in 9.2.

| Failure | Handling | Client sees |
| --- | --- | --- |
| Refused request (scope, state, input, rules) | Nothing written, no audit entry; a due expiry the request caused stays (7.3) | `403`, `404`, `409`, `422` |
| Claimant breaks R1 to R4 without accepted override | Offer stays `CLAIMED`, assignment unchanged | `422 RULE_VIOLATION` with `violations` |
| Lock held, lock timeout, deadlock, lost unique index | Main transaction rolled back (platform 4.2, 3.6) | `409 CONFLICT` |
| Audit entry cannot be saved (any of the four actions, settle) | Whole transaction rolled back (20.12) | `500 INTERNAL_ERROR` |
| Override hook refuses | As the hook (5.4); nothing saved | `409`, `409 OVERRIDE_MISMATCH`, `422`, `403` |

## Testing Strategy

Names carry the ID, for example `test_req_handoff_05_2_second_claim_gets_409` (platform 13.5). Data comes from factories and `backend/seeds/`; the clock is `FakeClock`; no test reaches the network.

| Level | Content |
| --- | --- |
| Unit, `domain/handoff.py` with `FakeClock` instants | Grid of 7.1 at S minus 1 second, S and S plus 1 second for `can_offer` and `is_due_for_expiry`; all 36 `(status, action)` pairs against `TRANSITIONS`; `viewer_relation` for every combination; `normalize_reason` and `reason_too_long` at 0, 500 and 501 characters, whitespace only, 500 plus trailing spaces (REQ-HANDOFF-02.2, 12, 15, 17) |
| Unit, service with fake repositories | Audience DTO per relation and state (Property 7, 18); step order of 4.1, 4.4, 5.2 with two simultaneous failures (21.3), terminal offer with unauthorized user gives `403` (21.4, 21.5); a Claimant who would break R3 can still claim (06.5) |
| Integration, every route H1 to H10 | `401`, CSRF `403`, role `403` for each role, every error of 9.2 in check order, each success shape of 9.1, the boundary table of the requirements (S minus 1 s, S, S plus 1 s; reason 500 and 501) |
| Integration, approval | Claimant assignments changed after the claim: `422` with Violations, or approved (07.5, 07.6); policy and qualification changed after the claim (07.2); inactive Claimant with and without override (07.7); `LOCKED` approval without override (08.3); override hook stub `ACCEPTED`, `NORMAL_ACTION`, `NOT_REQUESTED`, raising (09); transfer visible in the schedules of both Employees (08.4, 08.5); no `cancel_for_assignment_change` on approval (14.4) |
| Integration, locks | L07 two creations; L08 ten claims, one `200`, nine `409`, Claimant equals the winner; L09 approval against reject, cancel, expiry and assignment change; L10 reject against cancel and claim; L12 two concurrent reads give one `HANDOFF_EXPIRED`; each with 10 requests, 20 repetitions, the probe of platform 13.4 and the 4-worker run (NFR-CONC-01, 02) |
| Integration, hooks called by weekly-schedule | Through S7: `lock_active_offer_for_slot` after the slot lock; `cancel_for_assignment_change` in the same transaction in `PUBLISHED` and with an override in `LOCKED`; same Employee keeps the offer (14.7); rejected S7 keeps the offer (14.3); S7 against a held offer lock gives `409` (22.2). Through S7 and S9: `settle_offers` runs first |
| Integration, expiry and lock | Offers survive the `PUBLISHED` to `LOCKED` transition (16.1); claim and cancel in `LOCKED` (16.2, 16.3); expiry on read of H2 to H6 for both states; the refused request that caused an expiry keeps it (15.4) |
| Integration, audit | Each action writes the fields of section 10 with user ids only (20.6); fault injection on the audit insert and on the change for the four actions (Property 4); no entry for create, claim and refused requests |
| Integration, privacy | Scan of H3 and H6 bodies for the Offering Employee's id and name; Employee without the Job Role, other Employees and HR Admin cases (04.3, 04.4, 18.5); no outbound message code (18.6) |
| Playwright journeys | Offer a shift from SCR-10; claim it from SCR-12 as a second Employee; approve it from SCR-23 and see the shift move; reject a claim with a reason and see it in SCR-13; cancel an offer; approval blocked by a violation then Emergency Override. Keyboard only. Each title starts with the REQ ID |

## Open Questions

Question numbers are kept stable; question 1 (calling `shift_slot_repository`) was decided by the team in v1.1 and removed (5.2, 5.3, 2.6).

2. **Closed (cross-check, 2026-12-13).** emergency-override design adopted `CoveredAction.APPROVE_HANDOFF` and `OverrideTarget(slot, claimant, offer)` (its 2.1).
3. **Closed (cross-check, 2026-12-13).** audit-log design registers `HandoffApprovedDetails`, `HandoffRejectedDetails`, `HandoffCancelledDetails` and `HandoffExpiredDetails` (its 3).
4. **Closed: Audit View settles first (audit-log design, prompt 7).** `HANDOFF_EXPIRED` is written when an offer is read or changed (REQ-HANDOFF-15.1); the Audit View calls `settle_all_due_offers` and `settle_due_schedules` before it reads, so no due entry is missing (see 7.3).
5. **Boundary review (requirements question 13).** Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) with §7.1 to check one second before, at and after the offered shift starts. Keep the approved tables until the review is complete.
