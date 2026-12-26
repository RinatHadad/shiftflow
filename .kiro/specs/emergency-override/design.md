Version: 1.5

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-14 | 5.4 example: the Justification names a Job Role of the seed (`Barista`) instead of `Cook`. | Mockup review: Job Roles in examples match the seeded Job Roles (auth-and-roles design 6). |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; Open Question 5 closed, because audit-log design registers `EmergencyOverrideDetails`. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | 8: hint under the Justification. | audit-log requirements v1.2 (REQ-AUDIT-06.4). |
| 2026-12-13 | Baselines are now platform design v1.6, weekly-schedule design v1.3 and shift-handoffs design v1.2. 2.1, 2.2, 3.2, 3.6, 5 and 7: `OverrideOutcome` is a frozen dataclass (`kind`, trimmed `justification`, `rule_codes`); `decide` returns it and `apply` reads the Justification from it, so the per-request instance state is removed. 3.1: the `422` of D5 and D7 inside the stage-5 step is allowed by platform 3.1. 3.3, 4.4 and Property 10: `assigned_via_override` is true only for `ACCEPTED` with a non-null new Employee; an unassignment in `LOCKED` sets it to false. 6: cites platform 6.2 for `overridden_rule_codes`. Open Questions 1, 2, 3, 4 and 6 removed (decided by the team); 5 is marked as passed to the audit-log design. | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of Emergency Overrides: decision function, check order inside stage 5, writes, concurrency, success responses, override dialog, properties, tests (requirements v1.2, platform design v1.5, weekly-schedule design v1.2, shift-handoffs design v1.1 and rule-engine design v1.2 as baseline). Closes requirements open question 14 (field-level success responses; the request shape was closed by platform 6.3). | Design milestone for the `emergency-override` specification. |

# Design Document: Emergency Override

## Overview

### 1.1 What this spec owns and what the callers own

This design implements `.kiro/specs/emergency-override/requirements.md` v1.2 (`REQ-OVER-01` to `REQ-OVER-14`). Layers, check stages, locks, tables, routes and error classes come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 4.2", not repeated. The callers are weekly-schedule design v1.5 and shift-handoffs design v1.4. This design adds no table, column, route, role, environment variable, dependency or error code. It owns no route: the `override` object is part of the bodies of S7, S9 and H8 (platform 6.3, 6.4).

| Item | Owner | Where |
| --- | --- | --- |
| The decision: is an Override Request accepted, a normal action, or refused (and with which error) | `emergency-override` | 3 |
| The `EMERGENCY_OVERRIDE` Audit Log Entry and its `details` content | `emergency-override` writes, `audit-log` stores | 4.2 |
| Table `publication_override_employees` (written for S9) | `emergency-override` | 4.3 |
| The value of `shift_slots.assigned_via_override` | rule: `emergency-override`; the write: `weekly-schedule` | 4.4 |
| Request shape `OverrideRequest` and the result fields | `emergency-override` (platform 6.3) | 2.4, 6 |
| The override dialog | `emergency-override` | 8 |
| Engine call (`validate_assignment`, `validate_schedule`, `validate_claimant`), locks, state checks, writing the change, `assignment_service.transfer_by_handoff`, offer cancellation, `SCHEDULE_PUBLISHED`, `HANDOFF_APPROVED` | callers (`weekly-schedule`, `shift-handoffs`) | weekly-schedule 5.2, 6.1; shift-handoffs 5.2 |
| Violation format, rule evaluation | `rule-engine` | rule-engine 2.1 |

### 1.2 Requirement coverage

Section numbers: Overview, Architecture, Components and Interfaces and Data Models are sections 1 and 2 (subsections 1.x and 2.x); sections 3 to 8 are numbered; Correctness Properties is 9, Testing Strategy 10 and Open Questions 11. Error Handling is unnumbered.

| Requirement | Designed in |
| --- | --- |
| REQ-OVER-01 Only a Shift Manager | 3.1 (D0), platform 3.1 stage 2 and the `roles` of S7, S9, H8 |
| REQ-OVER-02 Covered Actions | 3.2 to 3.5 |
| REQ-OVER-03 Past shift, `COMPLETED` | 3.1 (D2 to D4), 3.3 to 3.5, 9 (P1) |
| REQ-OVER-04 Confirmation | 2.4, 3.1 (D7) |
| REQ-OVER-05 Justification | 2.4, 3.1 (D7), 4.2 |
| REQ-OVER-06 Named codes and re-validation | 3.1 (D5, D6, D8), 3.2 |
| REQ-OVER-07 Blocked without override | 3.1 (D1), callers' steps (3.6) |
| REQ-OVER-08 Accepted override applies the change | 4.1, 4.4 |
| REQ-OVER-09 Audit Log Entry | 4.2 |
| REQ-OVER-10 Saved together | 4.1, 4.6 |
| REQ-OVER-11 Offer cancellation | 4.5 |
| REQ-OVER-12 Check order | 3.1, 3.2, 10.1 |
| REQ-OVER-13 Recognition, completeness | 3.1 (D1, D5, D7) |
| REQ-OVER-14 Concurrent change | 5 |

Closed here: requirements open question 14 (section 6). Question 15 tracks the remaining boundary review.

## Architecture

### 1.3 Architecture

```mermaid
flowchart LR
    S7[assignment_service.change S7] --> OS
    S9[lifecycle_service.publish S9] --> OS
    H8[handoff_service.approve H8] --> OS
    OS[services/override_service decide and apply] --> DOM[domain/override.py evaluate]
    OS --> AW[AuditWriter.record]
    OS --> PR[repositories/publication_override_repository]
    PR --> T[(publication_override_employees)]
    AW --> A[(audit_log_entries)]
```

Layer rules are those of platform 2.2. `domain/override.py` imports `domain/enums.py` and `domain/violations.py` only. `override_service` is created per request by a FastAPI dependency, like the other services (platform 4.4), and calls no other feature service.

## Components and Interfaces

### 2.1 `domain/override.py` (pure, standard library and `domain/` only)

Implements REQ-OVER-02 to 06, 12, 13. It never reads a clock; `now` is an argument (platform 4.4).

```python
class CoveredAction(StrEnum): PUBLISH; ASSIGN; APPROVE_HANDOFF   # ASSIGN covers PUBLISHED and LOCKED, told apart by schedule_status
class OutcomeKind(StrEnum): NOT_REQUESTED; NORMAL_ACTION; ACCEPTED
class Verdict(StrEnum): NOT_REQUESTED; CONFLICT_STATE; CONFLICT_PAST_SLOT; INVALID_INPUT; MISMATCH; NORMAL_ACTION; ACCEPTED

class SlotFacts(Protocol):          # satisfied by SlotRef of weekly-schedule 2.5a
    id: UUID; weekly_schedule_id: UUID; start_time: datetime; assigned_employee_id: UUID | None

@dataclass(frozen=True, slots=True)
class OverrideTarget:               # H8 builds OverrideTarget(slot, claimant, offer) as in shift-handoffs 5.2
    slot: SlotFacts | None          # None for PUBLISH
    employee_id: UUID | None        # new Employee: assignee (S7), Claimant (H8); None for unassign and PUBLISH
    offer_id: UUID | None = None
    weekly_schedule_id: UUID | None = None                  # PUBLISH only (otherwise slot.weekly_schedule_id)
    slot_starts: Mapping[UUID, datetime] = field(default_factory=dict)   # PUBLISH only: start of every slot named in a Violation

@dataclass(frozen=True, slots=True)
class FieldFault: field: str; message: str                  # e.g. "override.justification"

@dataclass(frozen=True, slots=True)
class OverrideOutcome:              # what decide returns and apply reads (weekly-schedule 2.5, shift-handoffs 5.4)
    kind: OutcomeKind
    justification: str | None = None                # trimmed; set only when kind is ACCEPTED
    rule_codes: frozenset[RuleCode] = frozenset()   # the named set; set only when kind is ACCEPTED

@dataclass(frozen=True, slots=True)
class Evaluation: verdict: Verdict; faults: tuple[FieldFault, ...] = (); outcome: OverrideOutcome | None = None   # outcome only for the three outcome verdicts

def evaluate(*, action: CoveredAction, schedule_status: ScheduleStatus, raw_override: object | None,
             violations: Sequence[Violation], target: OverrideTarget, now: datetime) -> Evaluation
def current_codes(violations: Iterable[Violation]) -> frozenset[RuleCode]      # the Current Violation Code Set
def assigned_via_override(outcome: OverrideOutcome, new_employee_id: UUID | None) -> bool
def entity_type_for(action: CoveredAction) -> AuditEntityType     # PUBLISH WEEKLY_SCHEDULE, ASSIGN SHIFT_SLOT, APPROVE_HANDOFF HANDOFF_OFFER
```

`raw_override` is the value of `body.peek("override")`: `None` for absence or JSON `null`, otherwise whatever the client sent (dict, list, string). `evaluate` checks the raw value itself, because the order of REQ-OVER-12 needs the shape checks split around the `409` checks. Every check of 3.1 is one small function; `evaluate` runs them in the fixed order. `assigned_via_override` returns `outcome.kind is ACCEPTED and new_employee_id is not None`. In this document "the outcome is `ACCEPTED`" means `outcome.kind is ACCEPTED`. The three kinds map to the verdicts of the same name; `NOT_REQUESTED` and `NORMAL_ACTION` carry no Justification (nothing is stored for them).

### 2.2 `services/override_service.py`

Signatures are those of weekly-schedule design 2.5 and shift-handoffs 5.2 and 5.4, unchanged. `Actor` is that of auth-and-roles 2.1.

```python
class OverrideService:
    def __init__(self, audit: AuditWriter, publication_repo: PublicationOverrideRepository) -> None
    def decide(self, *, actor: Actor, action: CoveredAction, schedule_status: ScheduleStatus,
               body: DeferredBody[Any], violations: tuple[Violation, ...],
               target: OverrideTarget, now: datetime) -> OverrideOutcome
    def apply(self, session: Session, *, actor: Actor, outcome: OverrideOutcome, action: CoveredAction,
              target: OverrideTarget, violations: tuple[Violation, ...], now: datetime) -> None
```

- The service holds no state between `decide` and `apply`: the outcome is a value that the caller passes from one to the other.
- `decide` takes no session and writes nothing. It raises `ForbiddenError` (D0), calls `domain.override.evaluate(raw_override=body.peek("override"), ...)`, maps the `Evaluation` (3.2) and returns `evaluation.outcome` for the three outcome verdicts.
- `apply` does nothing unless `outcome.kind is ACCEPTED`. For `ACCEPTED` it writes as in 4, taking the Justification and rule codes from `outcome`. It raises `AssertionError` (mapped to `500`) if `outcome.justification` is `None` or if `current_codes(violations)` differs from `outcome.rule_codes`.
- The service never logs `body` or the Justification (platform 3.8; free text may contain personal data, NFR-PRIV-02).

### 2.3 `repositories/publication_override_repository.py`

`add_employees(session, *, weekly_schedule_id: UUID, employee_ids: Iterable[UUID]) -> None`: `INSERT ... ON CONFLICT DO NOTHING` into `publication_override_employees` (platform 5.3; grant `S, I`, platform 5.6). No commit. The model `models/publication_override_employee.py` is that of platform 5.3, unchanged. Implements REQ-OVER-08.1.

### 2.4 `schemas/override.py`

| DTO | Content | Implements |
| --- | --- | --- |
| `OverrideRequest` (request, platform 6.3) | `confirmed: Literal[True]` (strict: `true` only), `justification: str` (strict, `strip_whitespace`, 1 to 500 characters after trimming), `rule_codes: list[RuleCode]`; all three required; `extra="forbid"` | REQ-OVER-04, 05, 06.1, 06.10, 13.2 |
| `OverrideResultFields` | `override_applied: bool`, `overridden_rule_codes: list[RuleCode]` (always present, sorted R1 to R4) | 6 |
| `EmergencyOverrideDetails` | The `details` of the audit entry (4.2); `extra="forbid"`, user IDs only | REQ-OVER-09.3 to 09.6, 09.12 |

The callers use `OverrideRequest | None` as the type of the `override` field in `AssignmentRequest`, `PublishRequest` and `ApproveRequest`, so their `body.parse()` (stage 6) checks the same shape again. A parity test proves that `evaluate` and `OverrideRequest` accept and refuse the same inputs (10.1).

## Data Models

### 2.5 Tables used

No table or column is added (platform 5.3). Written: `audit_log_entries` (insert only, platform 5.6), `publication_override_employees` (insert only). Read by the callers' writes, set by this spec's rule: `shift_slots.assigned_via_override` (4.4). Constraints relied on: the primary key `(weekly_schedule_id, employee_id)` of `publication_override_employees`, the `CHECK` on `assigned_via_override`, and the `CHECK` on `audit_log_entries.actor_type` and `actor_user_id`. The entry `details` is a `jsonb` document validated by `EmergencyOverrideDetails` (4.2). Implements REQ-OVER-08.1, 09, 10.

## 3. Decision Algorithm

### 3.1 Order of checks inside `decide` (stage 5 and its `422`)

The callers register `decide` as one stage 5 step after the engine call and after their own `409` checks (weekly-schedule 5.2 step 7, 6.1 step 5; shift-handoffs 5.2 step 8). The first failing check ends the request; nothing is written. Platform 3.1 (v1.6) allows this step to raise the `422 VALIDATION_ERROR` of D5 before the set comparison and the `422` of D7 after it, because `CheckPipeline` accepts a step that raises an error of its own stage or a later one.

| Step | Check | Result | Implements |
| --- | --- | --- | --- |
| D0 | `actor.system_role` is not `SHIFT_MANAGER` (defence in depth; the routes already refuse at stage 2) | `ForbiddenError`, `403 FORBIDDEN` | REQ-OVER-01.1 to 01.3, 01.5 |
| D1 | `raw_override` is `None` | `NOT_REQUESTED` (callers continue as without override, REQ-OVER-07) | REQ-OVER-13.1, 13.5 |
| D2 | `schedule_status` is `COMPLETED` | `CONFLICT_STATE` | REQ-OVER-03.3, 03.4 |
| D3 | Status not allowed for the action: `ASSIGN` in `DRAFT` or `OPEN_FOR_AVAILABILITY`; `PUBLISH` not in `OPEN_FOR_AVAILABILITY`; `APPROVE_HANDOFF` not in `PUBLISHED` or `LOCKED` | `CONFLICT_STATE` | REQ-OVER-02.7, 12.6 |
| D4 | Past slot, `start_time <= now`: the slot of `target` (`ASSIGN`, `APPROVE_HANDOFF`), or any slot named in `violations` (`PUBLISH`, start from `target.slot_starts`) | `CONFLICT_PAST_SLOT` | REQ-OVER-03.1, 03.2, 03.6 to 03.8, 12.7 |
| D5 | `rule_codes` missing, not a list, or any element not one of the four Rule Codes (the override object is also checked for this step only; faults of all fields are collected) | `INVALID_INPUT` | REQ-OVER-06.10, 12.8, 13.2, 13.4 |
| D6 | `set(rule_codes) != current_codes(violations)` | `MISMATCH` | REQ-OVER-06.3, 06.5, 06.7, 06.8, 06.11, 12.6 |
| D7 | `confirmed` missing or not `true`; `justification` missing, not a string, empty after `strip()`, or over 500 characters after `strip()`; unknown key in the override object | `INVALID_INPUT` | REQ-OVER-04.2 to 04.4, 05.2 to 05.5, 13.2, 13.3 |
| D8 | Set equal. Outcome by the table in 3.2 | `ACCEPTED` or `NORMAL_ACTION` | REQ-OVER-06.4, 06.6, 06.12 |

D2 to D4 come before the engine result is compared (REQ-OVER-03.6, 03.8), D5 before D6 (REQ-OVER-12.8, decision on platform Q-03), D6 before D7 (REQ-OVER-12.6: a `409` beats a bad Justification or Confirmation). D4 equality means past: a slot that starts at `now` is refused. The justification is trimmed with `str.strip()` and counted in characters.

### 3.2 Verdict to response, and the outcome table of D8

| Verdict | Raised or returned by `decide` | Response |
| --- | --- | --- |
| `NOT_REQUESTED` | returns `OverrideOutcome(kind=NOT_REQUESTED)` | none |
| `CONFLICT_STATE`, `CONFLICT_PAST_SLOT` | `ConflictError` | `409 CONFLICT` |
| `INVALID_INPUT` | `ValidationFailedError(fields=faults)` | `422 VALIDATION_ERROR`, `fields` such as `override.confirmed`, `override.justification`, `override.rule_codes` |
| `MISMATCH` | `OverrideMismatchError(violations=all current Violations)` | `409 OVERRIDE_MISMATCH`, `detail.violations` (empty list when there is none, REQ-OVER-06.7) |
| `NORMAL_ACTION` | returns `OverrideOutcome(kind=NORMAL_ACTION)` | action runs as without override |
| `ACCEPTED` | returns `OverrideOutcome(kind=ACCEPTED, justification=<trimmed>, rule_codes=<named set>)` | action runs, `apply` writes |

D8, when the named set equals the current set:

| Action and status | Current set | Outcome | Implements |
| --- | --- | --- | --- |
| `ASSIGN` in `PUBLISHED` | not empty | `ACCEPTED` | REQ-OVER-02.2, 06.4 |
| `ASSIGN` in `PUBLISHED` | empty | `NORMAL_ACTION` | REQ-OVER-06.12 |
| `ASSIGN` in `LOCKED` (assign, unassign, reassign) | not empty | `ACCEPTED` | REQ-OVER-02.3, 06.4 |
| `ASSIGN` in `LOCKED` | empty | `ACCEPTED`, rule codes `[]` (the override is what permits the change) | REQ-OVER-06.6, 09.4 |
| `PUBLISH` | not empty | `ACCEPTED` | REQ-OVER-02.1, 06.4 |
| `PUBLISH` | empty | `NORMAL_ACTION` | REQ-OVER-06.12 |
| `APPROVE_HANDOFF` in `PUBLISHED` or `LOCKED` | not empty | `ACCEPTED` | REQ-OVER-02.4, 06.4 |
| `APPROVE_HANDOFF` in `PUBLISHED` or `LOCKED` | empty | `NORMAL_ACTION` | REQ-OVER-06.12 |

Unassigning has no validation (rule-engine "Validation Scopes and Queries"), so `violations` is `()` and the named set must be empty (REQ-OVER-06.7 gives `409` otherwise).

### 3.3 S7 assignment (`ASSIGN`), per schedule state

"Shape ok" means D5 and D7 pass. Rows are in the order the checks run.

| # | Schedule state | Condition | Verdict | Response | Writes |
| --- | --- | --- | --- | --- | --- |
| 1 | `DRAFT`, `OPEN_FOR_AVAILABILITY` | any override | `CONFLICT_STATE` (D3) | `409 CONFLICT` | none |
| 2 | `COMPLETED` | any override, any sets | `CONFLICT_STATE` (D2) | `409 CONFLICT` | none |
| 3 | `PUBLISHED`, `LOCKED` | slot `start_time <= now`, any sets, any shape | `CONFLICT_PAST_SLOT` (D4) | `409 CONFLICT` | none |
| 4 | `PUBLISHED`, `LOCKED` | future slot, `rule_codes` missing or has an unknown value | `INVALID_INPUT` (D5) | `422 VALIDATION_ERROR` | none |
| 5 | `PUBLISHED`, `LOCKED` | future slot, sets differ | `MISMATCH` (D6) | `409 OVERRIDE_MISMATCH` | none |
| 6 | `PUBLISHED`, `LOCKED` | future slot, sets equal, Confirmation or Justification invalid | `INVALID_INPUT` (D7) | `422 VALIDATION_ERROR` | none |
| 7 | `PUBLISHED` | sets equal, not empty, shape ok | `ACCEPTED` | `200`, `override_applied: true` | assignment, entry, flag |
| 8 | `PUBLISHED` | sets equal, empty, shape ok | `NORMAL_ACTION` | `200`, `override_applied: false` | assignment, flag false |
| 9 | `LOCKED` | assign or reassign, sets equal (empty or not), shape ok | `ACCEPTED` | `200`, `override_applied: true` | assignment, entry, flag true |
| 10 | `LOCKED` | unassign (`employee_id` is null), named set empty (no Violation exists), shape ok | `ACCEPTED` | `200`, `override_applied: true`, `overridden_rule_codes: []` | unassignment, entry, flag false |

A `LOCKED` request without `override` is refused by `weekly-schedule` before `decide` (REQ-OVER-07.3, weekly-schedule 5.2 step 5); a `PUBLISHED` request without `override` and with Violations is `422 RULE_VIOLATION` (REQ-OVER-07.1).

### 3.4 S9 publication (`PUBLISH`), schedule in `OPEN_FOR_AVAILABILITY`

| # | Condition | Verdict | Response | Writes |
| --- | --- | --- | --- | --- |
| 1 | State is not `OPEN_FOR_AVAILABILITY` (`COMPLETED` included; the caller refuses first) | `CONFLICT_STATE` (D2, D3) | `409 CONFLICT` | none |
| 2 | Any Violation lists a slot with `start_time <= now` | `CONFLICT_PAST_SLOT` (D4) | `409 CONFLICT`, state and snapshot unchanged | none |
| 3 | `rule_codes` missing or unknown value | `INVALID_INPUT` (D5) | `422 VALIDATION_ERROR` | none |
| 4 | Sets differ | `MISMATCH` (D6) | `409 OVERRIDE_MISMATCH` with all current Violations | none |
| 5 | Sets equal, Confirmation or Justification invalid | `INVALID_INPUT` (D7) | `422 VALIDATION_ERROR` | none |
| 6 | Sets equal, not empty, shape ok | `ACCEPTED` | `200 PublishResult`, `override_applied: true` | publication, `SCHEDULE_PUBLISHED`, entry, rows |
| 7 | Sets equal, both empty, shape ok | `NORMAL_ACTION` | `200`, `override_applied: false` | publication, `SCHEDULE_PUBLISHED` |

Violations that involve only future slots do not block the override (REQ-OVER-03.7 boundary table).

### 3.5 H8 approval (`APPROVE_HANDOFF`), offer `CLAIMED`

The caller has already refused an inactive Claimant, a started slot and a broken I1 (shift-handoffs 5.2 step 6), so rows 2 and 3 repeat its `409` as a second guard.

| # | Schedule state | Condition | Verdict | Response | Writes |
| --- | --- | --- | --- | --- | --- |
| 1 | `COMPLETED` | any | `CONFLICT_STATE` (D2) | `409 CONFLICT` | none |
| 2 | `DRAFT`, `OPEN_FOR_AVAILABILITY` | not reachable (an offer needs `PUBLISHED` or `LOCKED`) | `CONFLICT_STATE` (D3) | `409 CONFLICT` | none |
| 3 | `PUBLISHED`, `LOCKED` | slot `start_time <= now` | `CONFLICT_PAST_SLOT` (D4) | `409 CONFLICT`, offer stays `CLAIMED` | none |
| 4 | `PUBLISHED`, `LOCKED` | future slot, bad or unknown `rule_codes` | `INVALID_INPUT` (D5) | `422` | none |
| 5 | `PUBLISHED`, `LOCKED` | sets differ | `MISMATCH` (D6) | `409 OVERRIDE_MISMATCH` | none |
| 6 | `PUBLISHED`, `LOCKED` | sets equal, Confirmation or Justification invalid | `INVALID_INPUT` (D7) | `422` | none |
| 7 | `PUBLISHED`, `LOCKED` | sets equal, not empty, shape ok | `ACCEPTED` | `200 ApproveResult`, `override_applied: true` | transfer (flag true), `APPROVED`, `HANDOFF_APPROVED`, entry |
| 8 | `PUBLISHED`, `LOCKED` | sets equal, both empty, shape ok | `NORMAL_ACTION` | `200`, `override_applied: false` | transfer (flag false), `APPROVED`, `HANDOFF_APPROVED` |

### 3.6 What the callers do with the outcome

| `outcome.kind` | Caller behavior | Implements |
| --- | --- | --- |
| `NOT_REQUESTED` | Violations present: `RuleViolationError` (`422 RULE_VIOLATION`, all Violations). None: normal action. | REQ-OVER-07.1, 07.2, 13.5 |
| `NORMAL_ACTION` | Write the change as a normal action; `apply` does nothing. | REQ-OVER-06.12 |
| `ACCEPTED` | Write the change, then call `apply(..., outcome=outcome, ...)` in the same transaction. `apply` takes the Justification and rule codes from `outcome`. | REQ-OVER-08 |
| error | The transaction rolls back; nothing was written. | REQ-OVER-08.5, 09.8 |

## 4. Writes on `ACCEPTED`

### 4.1 One transaction

All writes happen in the caller's main transaction under the caller's locks (platform 4.1 rule 1). `apply` runs after the caller's own writes, so the order of `seq` is: caller's entries (`HANDOFF_CANCELLED`, `SCHEDULE_PUBLISHED`, `HANDOFF_APPROVED`), then `EMERGENCY_OVERRIDE`. The three entries of REQ-OVER-09.10 are separate rows with the same `timestamp_utc = now`.

| Covered Action | Written by the caller | Written by `apply` | Implements |
| --- | --- | --- | --- |
| `ASSIGN` | `set_assignment(..., via_override=assigned_via_override(outcome, employee_id))`; `cancel_for_assignment_change` when the Employee changes (4.5) | `EMERGENCY_OVERRIDE` (entity `SHIFT_SLOT`) | REQ-OVER-08.2, 08.3, 09.1 |
| `PUBLISH` | `mark_published` (state, `published_at`, cap snapshot), `SCHEDULE_PUBLISHED` | `EMERGENCY_OVERRIDE` (entity `WEEKLY_SCHEDULE`), rows of 4.3 | REQ-OVER-08.1, 09.10 |
| `APPROVE_HANDOFF` | `transfer_by_handoff(..., via_override=True)`, `mark_resolved(APPROVED)`, `HANDOFF_APPROVED` | `EMERGENCY_OVERRIDE` (entity `HANDOFF_OFFER`) | REQ-OVER-08.4, 09.10, 11.4 |

### 4.2 The `EMERGENCY_OVERRIDE` entry

`AuditWriter.record(session, actor=actor, action=AuditAction.EMERGENCY_OVERRIDE, entity_type=entity_type_for(action), entity_id=<schedule, slot or offer id>, details=EmergencyOverrideDetails(...), timestamp=now)`. `actor_type` is `USER` and `actor_user_id` is `actor.id`, taken from the session only (REQ-OVER-01.5, 09.2). `timestamp_utc` is `now` of the request (REQ-OVER-09.2). Exactly one entry per `ACCEPTED` outcome (REQ-OVER-09.1) and none for any other outcome (REQ-OVER-09.8).

`EmergencyOverrideDetails` (`schemas/override.py`, registered by `audit-log` for the action, Open Question 5):

| Field | Type | Content | Implements |
| --- | --- | --- | --- |
| `covered_action` | `"PUBLISH" \| "ASSIGN" \| "APPROVE_HANDOFF"` | The action | REQ-OVER-09.3 |
| `schedule_status` | `ScheduleStatus` | `OPEN_FOR_AVAILABILITY`, `PUBLISHED` or `LOCKED` at the decision | REQ-OVER-09.3 |
| `weekly_schedule_id` | UUID | Schedule of the action | REQ-OVER-09.3 |
| `shift_slot_id` | UUID or null | Target slot; null for `PUBLISH` | REQ-OVER-09.3 |
| `employee_id` | UUID or null | New Employee: assignee, Claimant; null for unassign and `PUBLISH` | REQ-OVER-09.3, 09.12 |
| `previous_employee_id` | UUID or null | `slot.assigned_employee_id` read after the lock (the Offering Employee for `APPROVE_HANDOFF`); null when the slot was unassigned and for `PUBLISH` | REQ-OVER-09.12 |
| `handoff_offer_id` | UUID or null | Offer for `APPROVE_HANDOFF` | REQ-OVER-09.11 |
| `rule_codes` | list of `RuleCode` | Overridden codes, sorted R1 to R4, `[]` when the named set is empty | REQ-OVER-09.4 |
| `justification` | string | Trimmed text, 1 to 500 characters | REQ-OVER-05.6, 09.5 |

The model has no name or email field and `extra="forbid"`, so only user IDs can be stored (REQ-OVER-09.6, NFR-PRIV-01). Example, `LOCKED` reassignment:

```json
{"covered_action": "ASSIGN", "schedule_status": "LOCKED", "weekly_schedule_id": "<uuid>", "shift_slot_id": "<uuid>",
 "employee_id": "<uuid>", "previous_employee_id": "<uuid>", "handoff_offer_id": null,
 "rule_codes": ["R3_MIN_REST"], "justification": "The scheduled barista is ill, shift must be covered"}
```

### 4.3 `publication_override_employees` (S9 only)

`apply` calls `add_employees(session, weekly_schedule_id=..., employee_ids={v.employee_id for v in violations})`, one row per distinct Employee named in a Violation that the override overrode. It writes nothing for `NORMAL_ACTION`, `NOT_REQUESTED` or any refusal, and nothing for S7 and H8. Rows are never updated or deleted by this spec; `hours-summary` reads them and decides whether the Employee still holds a Counted Shift Slot (REQ-REPORT-06.7, 06.8). Implements REQ-OVER-08.1.

### 4.4 `assigned_via_override`

The value is `assigned_via_override(outcome, new_employee_id)`: `true` only when `outcome.kind` is `ACCEPTED` and the new Employee is not null (weekly-schedule 5.1); `false` for `NORMAL_ACTION`, `NOT_REQUESTED`, and for an unassignment, also an `ACCEPTED` one in `LOCKED` (3.3 row 10), because the `CHECK` of platform 5.3 requires an Employee when the flag is true. The `EMERGENCY_OVERRIDE` entry is still written for that unassignment. The caller writes it with every assignment save, so a later save without override sets it back to `false` (REQ-REPORT-06.4). For H8 the caller passes `via_override=True` only on `ACCEPTED` (shift-handoffs 5.3), so the Claimant, not the Offering Employee, shows the Override Indicator (REQ-REPORT-06.3).

### 4.5 Offer cancellation after an override assignment change (REQ-OVER-11)

`override_service` does not call `handoff_service`. `assignment_service.change` already locks the active offer (`lock_active_offer_for_slot`, L05) and calls `cancel_for_assignment_change` when the previous Employee is not null and differs from the new one, in `PUBLISHED` and `LOCKED`, before `apply` (weekly-schedule 5.2 steps 4 and 10). The offer becomes `CANCELLED`, `cancellation_source = SYSTEM`, with a `HANDOFF_CANCELLED` entry, in the transaction of the override (REQ-OVER-11.1, 11.2, 10.4). A refused override rolls back before any cancellation (REQ-OVER-11.3). H8 never cancels (REQ-OVER-11.4). The same Employee kept by an override keeps the offer (REQ-HANDOFF-14.7).

### 4.6 Failure

If the audit insert or any other write raises, `UnitOfWork` rolls everything back (platform 4.1 rule 4): no change, no entry, no cancellation, no `publication_override_employees` row. The client gets `500 INTERNAL_ERROR` with the generic body (REQ-OVER-10.1 to 10.3, 10.5, NFR-AUD-02).

## 5. Concurrency (REQ-OVER-14)

`decide` and `apply` run only inside the caller's main transaction after its locks. The engine call, `decide` and the writes therefore see the same rows.

| Route | Locks held when `decide` runs (platform 4.2) | What validation and `decide` read that cannot change before the commit |
| --- | --- | --- |
| S7 (L05) | schedule `GUARD_SHARE`; previous and new Employee `GUARD_EXCLUSIVE`; slot `CONTESTED`; active offer `CONTESTED` | slot, schedule status, all assigned spans of the Employee (any change to them needs the Employee lock), the Employee's qualifications (L15 needs the Employee lock) |
| S9 (L06) | schedule `GUARD_EXCLUSIVE`; every assigned Employee `GUARD_EXCLUSIVE`; `scheduling_policy` `GUARD_SHARE` | all slots and assignments of the schedule, the cap that validation and the snapshot both use |
| H8 (L09) | schedule `GUARD_SHARE`; offering Employee and Claimant `GUARD_EXCLUSIVE`; slot `CONTESTED`; offer `CONTESTED` | slot, offer, the Claimant's spans and qualifications |

- **Another change to the same slot or offer** (REQ-OVER-14.1, 14.2): the contested row is taken with `NOWAIT`. The request that does not get it fails at the lock step with `55P03`, mapped to `409 CONFLICT`, before `decide` runs. The winner's change stays; the loser writes no entry (REQ-OVER-14.3). A request that arrives after the winner's commit finds the new state: a started slot or a non-`CLAIMED` offer gives `409 CONFLICT` from the caller, and a changed Violation set gives `409 OVERRIDE_MISMATCH` (REQ-OVER-06.5), both without any write.
- **Violations change between re-validation and save**: not possible for the rows in the table, because they are locked until the commit. A guard lock that is not free within `lock_timeout` gives `409 CONFLICT` (platform 4.2).
- **Not locked on S7 and H8: the Scheduling Policy.** The engine reads it once at the start (REQ-OVER-06.9, REQ-RULE-05.9); a policy update that commits later applies to later validations (business rules, "Policy Updates"). S9 holds the policy row, so its snapshot and validation agree.
- Nothing depends on process memory (NFR-CONC-02): `OverrideService` keeps no state, and the Justification travels from `decide` to `apply` inside the `OverrideOutcome` value.

Implements REQ-OVER-14.1 to 14.3, NFR-CONC-01.1 to 01.5.

## 6. Success Responses (closes requirements open question 14)

Platform 6.2 defines `override_applied` and `overridden_rule_codes` in the results of S7, S9 and H8; `overridden_rule_codes` is empty unless `override_applied` is `true`. This design fills them from the outcome. The three success bodies carry the two fields of `OverrideResultFields` next to their own fields (platform 6.3; fields always present, platform 6.1):

| Route | Success body | `override_applied` | `overridden_rule_codes` |
| --- | --- | --- | --- |
| S7 | `AssignmentResult`: `shift_slot`, `validation_findings`, `availability_warnings`, plus the two fields | `true` only when `outcome.kind` is `ACCEPTED` | `outcome.rule_codes` sorted R1 to R4; `[]` for `NORMAL_ACTION`, `NOT_REQUESTED`, and `ACCEPTED` in `LOCKED` with an empty set |
| S9 | `PublishResult`: `weekly_schedule`, plus the two fields | same | same |
| H8 | `ApproveResult`: `handoff_offer`, plus the two fields | same | same |

`override_applied` is `true` exactly when an `EMERGENCY_OVERRIDE` entry was written (platform 6.3). A normal action under REQ-OVER-06.12 returns `false` and `[]`. The Justification is not returned (REQ-OVER-09.5 stores it; the response needs no copy). Error bodies are those of platform 3.6: `OVERRIDE_MISMATCH` carries `violations`, `VALIDATION_ERROR` carries `fields`.

## Error Handling

All errors use the classes and body of platform 3.6; the mapping of each verdict is in 3.2 and the per-case tables are 3.3 to 3.5.

| Failure | Result | Implements |
| --- | --- | --- |
| Employee or HR Admin sends an override | `403 FORBIDDEN` at stage 2; `decide` repeats it as a guard | REQ-OVER-01 |
| Closed state, past slot | `409 CONFLICT`, nothing saved | REQ-OVER-03, 02.7 |
| Named set differs | `409 OVERRIDE_MISMATCH` with `violations` | REQ-OVER-06.5, 06.7 |
| Missing field, unknown code, bad Confirmation or Justification | `422 VALIDATION_ERROR` with `fields` | REQ-OVER-04, 05, 06.10, 13 |
| Lock lost | `409 CONFLICT`, no entry | REQ-OVER-14 |
| Audit insert or change fails | `500 INTERNAL_ERROR`, everything rolled back | REQ-OVER-10 |

## 7. Sequence Diagrams

### 7.1 (a) S7 in `LOCKED`, override accepted

```mermaid
sequenceDiagram
    autonumber
    actor SM as Shift Manager
    participant API as S7 route
    participant AS as assignment_service
    participant OS as override_service
    participant HS as handoff_service
    participant DB as PostgreSQL
    SM->>API: PUT assignment with override
    API->>AS: change with DeferredBody
    AS->>DB: settle, BEGIN, locks of L05 in order
    AS->>AS: step 5 slot start is later than now, LOCKED has override
    AS->>DB: validate_assignment, read violations
    AS->>OS: decide ASSIGN LOCKED violations target now
    OS->>OS: D0 to D8, sets equal
    OS-->>AS: OverrideOutcome kind ACCEPTED with justification and rule_codes
    AS->>DB: set_assignment with flag true
    AS->>HS: cancel_for_assignment_change when Employee changes
    HS->>DB: offer CANCELLED SYSTEM, HANDOFF_CANCELLED entry
    AS->>OS: apply with the outcome
    OS->>DB: INSERT EMERGENCY_OVERRIDE entry, entity SHIFT_SLOT
    AS->>DB: COMMIT
    AS-->>SM: 200 AssignmentResult, override_applied true
```

### 7.2 (b) S9 with a named set that does not match

```mermaid
sequenceDiagram
    autonumber
    actor SM as Shift Manager
    participant LS as lifecycle_service
    participant OS as override_service
    participant DB as PostgreSQL
    SM->>LS: POST publish, override rule_codes R3_MIN_REST
    LS->>DB: BEGIN, schedule and Employees exclusive, policy share
    LS->>DB: validate_schedule returns R3_MIN_REST and R4_WEEKLY_CAP
    LS->>OS: decide PUBLISH OPEN_FOR_AVAILABILITY violations target now
    OS->>OS: D2 to D4 pass, D5 codes known, D6 sets differ
    OS-->>LS: raises OverrideMismatchError with both Violations
    LS->>DB: ROLLBACK
    LS-->>SM: 409 OVERRIDE_MISMATCH, detail.violations lists both
    Note over SM,DB: State stays OPEN_FOR_AVAILABILITY, no snapshot, no audit entry
```

### 7.3 (c) H8 with an accepted override

```mermaid
sequenceDiagram
    autonumber
    actor SM as Shift Manager
    participant HS as handoff_service
    participant AS as assignment_service
    participant OS as override_service
    participant DB as PostgreSQL
    SM->>HS: POST approve with override
    HS->>DB: settle, BEGIN, locks of L09, offer still CLAIMED
    HS->>DB: validate_claimant returns Violations
    HS->>OS: decide APPROVE_HANDOFF status violations OverrideTarget slot claimant offer
    OS-->>HS: OverrideOutcome kind ACCEPTED with justification and rule_codes
    HS->>AS: transfer_by_handoff via_override true
    HS->>DB: offer APPROVED, HANDOFF_APPROVED entry
    HS->>OS: apply with the outcome
    OS->>DB: INSERT EMERGENCY_OVERRIDE entry, entity HANDOFF_OFFER
    HS->>DB: COMMIT
    HS-->>SM: 200 ApproveResult, override_applied true
```

## 8. Screens

Platform 8.1, 8.5 and 8.8 apply. `OverrideDialog` is one presentational component used on SCR-21 (S7 and S9) and SCR-23 (H8). The UI helps only; the server decides (tech.md, "Client Validation Boundary"). Implements REQ-OVER-02, 04 to 06, 12, NFR-ACC-01 to 03.

| Item | Decision |
| --- | --- |
| When it opens | After `422 RULE_VIOLATION` from S7, S9 or H8, when the Shift Manager activates "Apply Emergency Override" in `ViolationList` (platform 8.5). On SCR-21 in `LOCKED` the Employee picker opens it first, with an empty rule list (weekly-schedule 13.2). The HR Admin and Employees never see the button. |
| Rule Codes | Pre-filled from `detail.violations`: distinct `rule_code` values sorted R1 to R4, shown as a read-only list "Rules to override" with the Violation rows below it. They are sent as `rule_codes`. In `LOCKED` with no Violation the list reads "No rule is broken" and `rule_codes` is `[]`. |
| Confirmation | Native checkbox "I confirm this Emergency Override. It is recorded in the audit log with my justification." Required. |
| Justification | Labelled textarea with the hint "Do not write names or contact details." (REQ-AUDIT-06.4). A counter in an element linked with `aria-describedby` shows "n / 500" for the trimmed length. The submit button is disabled until the box is checked and the trimmed length is 1 to 500. |
| Container | Native `<dialog>` opened with `showModal()`: focus moves to the first field, Escape closes, focus returns to the button that opened it. |
| Submit | Repeats the same request with the `override` object of platform 6.3. |
| `OVERRIDE_MISMATCH` | The dialog replaces its list with the new `detail.violations`, re-fills `rule_codes`, unchecks the Confirmation, keeps the Justification text, and shows "The violations changed. Review them and confirm again." in `ErrorSummary` (platform 8.5). |
| `VALIDATION_ERROR` | `fields` (`override.confirmed`, `override.justification`, `override.rule_codes`) are shown under their controls; the first invalid control gets focus. |
| `409 CONFLICT`, `403`, `404` | Server message in `ErrorSummary`; the dialog closes and the page data is refetched. `500` shows the generic text and the request ID. |
| Success | Dialog closes; a `role="status"` message "Emergency Override recorded." when `override_applied` is `true`, otherwise the normal success message. |

Query keys to invalidate after a successful override request (factories of platform 8.3; the key lists extend those of weekly-schedule 13 and shift-handoffs 13):

| Request | Keys |
| --- | --- |
| S7 | `['weekly-schedules','detail',id]`, `['weekly-schedules','validation',id]`, `['weekly-schedules','staffing-gaps',id]`, `['handoff-offers']`, `['hours-summaries']`, `['audit-log-entries']` |
| S9 | `['weekly-schedules','list']`, `['weekly-schedules','detail',id]`, `['weekly-schedules','validation',id]`, `['weekly-schedules','staffing-gaps',id]`, `['hours-summaries']`, `['audit-log-entries']` |
| H8 | `['handoff-offers']`, `['weekly-schedules','detail',scheduleId]`, `['weekly-schedules','validation',scheduleId]`, `['hours-summaries']`, `['audit-log-entries']` |

After `409` or `OVERRIDE_MISMATCH` the dialog only refetches the object it concerns; state in the UI is never the source of a rule result.

## Correctness Properties

Verified with parametrized `pytest` over the full input grids of 10.1 (no property-based testing library is added). "Grid" means every combination of the listed values.

### Property 1: Past slots and COMPLETED schedules are never overridden
For every action, status and slot start offset in {−1 s, 0, +1 s} relative to `now`, any named set, any current set, any shape: if the status is `COMPLETED` or the slot (any slot in a Violation for `PUBLISH`) starts at or before `now`, the verdict is `CONFLICT_STATE` or `CONFLICT_PAST_SLOT`, never `ACCEPTED` and never `INVALID_INPUT` or `MISMATCH`.

**Validates: Requirements REQ-OVER-03.1, REQ-OVER-03.2, REQ-OVER-03.3, REQ-OVER-03.4, REQ-OVER-03.7, REQ-OVER-12.7.**

### Property 2: ACCEPTED needs every condition
`ACCEPTED` implies all of: allowed status for the action, future slot, named set equals current set, Confirmation `true`, trimmed Justification of 1 to 500 characters, no unknown key. `evaluate` returns exactly one verdict for every input and the same one on repeat.

**Validates: Requirements REQ-OVER-04.2, REQ-OVER-05.2, REQ-OVER-05.4, REQ-OVER-06.4, REQ-OVER-13.2.**

### Property 3: Set comparison ignores order and duplicates
The comparison ignores order, duplicates in `rule_codes`, and the number of Violations per code: `evaluate` on any permutation or duplication of the named list gives the same verdict.

**Validates: Requirements REQ-OVER-06.3, REQ-OVER-06.11.**

### Property 4: The first failing check decides
Check precedence: for every grid input that fails several checks, the verdict equals that of the first failing check in the order D2, D3, D4, D5, D6, D7, computed by a reference list of predicates written in the test.

**Validates: Requirements REQ-OVER-12.4, REQ-OVER-12.6, REQ-OVER-12.7, REQ-OVER-12.8.**

### Property 5: Empty set with no Violation
An empty named set with no Violation gives `NORMAL_ACTION` for `PUBLISH`, `ASSIGN` in `PUBLISHED` and `APPROVE_HANDOFF`, and `ACCEPTED` for `ASSIGN` in `LOCKED`. A non-empty named set with no Violation always gives `MISMATCH`.

**Validates: Requirements REQ-OVER-06.6, REQ-OVER-06.7, REQ-OVER-06.12.**

### Property 6: One EMERGENCY_OVERRIDE entry per accepted override
Through S7, S9 and H8, every `ACCEPTED` request writes exactly one `EMERGENCY_OVERRIDE` entry, and every other outcome writes none (the `HANDOFF_APPROVED`, `SCHEDULE_PUBLISHED` and `HANDOFF_CANCELLED` entries are counted separately).

**Validates: Requirements REQ-OVER-09.1, REQ-OVER-09.8, REQ-OVER-09.10.**

### Property 7: A refused override changes nothing
A refused override changes nothing: a snapshot of `weekly_schedules`, `shift_slots`, `handoff_offers`, `publication_override_employees` and `audit_log_entries` is equal before and after, for every non-`ACCEPTED`, non-`NORMAL_ACTION` verdict and every route.

**Validates: Requirements REQ-OVER-08.5, REQ-OVER-09.8, REQ-OVER-11.3, REQ-OVER-14.1.**

### Property 8: Atomicity of change, cancellation and entry
If the audit insert fails after the change and the offer cancellation were written, no row of those tables differs from the snapshot and the response is `500 INTERNAL_ERROR`.

**Validates: Requirements REQ-OVER-10.1, REQ-OVER-10.2, REQ-OVER-10.3, REQ-OVER-10.4, REQ-OVER-10.5.**

### Property 9: Stored Justification and details are trimmed and user-ID only
The stored `justification` equals `strip()` of the sent text and has 1 to 500 characters; `details` has only the fields of 4.2 and no field that holds a name or email.

**Validates: Requirements REQ-OVER-05.6, REQ-OVER-09.5, REQ-OVER-09.6.**

### Property 10: Publication rows and the assignment flag follow the outcome
`publication_override_employees` holds exactly the distinct Employee IDs of the Violations when an `S9` override is `ACCEPTED`, and no row for the schedule otherwise. `assigned_via_override` is `true` only when `outcome.kind` is `ACCEPTED` and the new Employee is not null; it is `false` for every unassignment, also an `ACCEPTED` one in `LOCKED`, and for `NORMAL_ACTION` and `NOT_REQUESTED`.

**Validates: Requirements REQ-OVER-08.1, REQ-OVER-08.2, REQ-OVER-08.3, REQ-OVER-08.4.**


## Testing Strategy

Test names start with the lower-case requirement ID (platform 13.5), for example `test_req_over_03_2_started_slot_is_refused_with_matching_set`. The first docstring line lists the exact IDs. Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) to review proposed examples in §10.1.

### 10.1 Unit tests (`backend/tests/unit/domain/test_override.py`)

| Test group | Cases | Implements |
| --- | --- | --- |
| One test per row of the tables in 3.1, 3.2, 3.3, 3.4 and 3.5 | Every row, with the boundary tables of REQ-OVER-03, 05, 06 and 12 as parametrized data (all rows of the check-order table of REQ-OVER-12, including the unknown-code rows) | REQ-OVER-01 to 06, 12, 13 |
| Justification boundaries | `""`, spaces, tabs and line breaks, 1 character, 500, 501, 500 with 3 spaces on each side, 501 with 3 spaces on each side | REQ-OVER-05 |
| Recognition | `None`, `{}`, `{"justification": "x"}`, `{"rule_codes": []}`, a list, a string | REQ-OVER-13 |
| Properties P1 to P5 | Grids as defined in 9 | 9 |
| Parity with `OverrideRequest` | For every grid input where D5 and D7 give no fault, `OverrideRequest.model_validate(raw, strict=True)` succeeds, and for every input with a fault it raises; `assigned_via_override` truth table | REQ-OVER-04 to 06 |
| Service mapping | `decide` with a fake body: each verdict gives the error class, code and `fields` or `violations` of 3.2; D0 gives `ForbiddenError` for Employee and HR Admin | REQ-OVER-01, 06.5, 06.7 |
| Static | `domain/override.py` imports only `domain/` and the standard library; no clock call | platform 2.2, NFR-REL-03.1 |

### 10.2 Integration tests (`backend/tests/integration/test_override_*.py`)

Application user connection, `FakeClock`, synthetic data (platform 13.2, 13.3).

| Test group | Cases | Implements |
| --- | --- | --- |
| Time boundary per route | Slot start `S`; clock at `S − 1 s` (accepted), at `S` (`409 CONFLICT`), at `S + 1 s` (`409 CONFLICT`), with equal sets and with a mismatch (`CONFLICT` wins). For S9, the Violation lists a slot with start `S`. | REQ-OVER-03.1 to 03.8, 12.7 |
| States | S7 in `DRAFT` and `OPEN_FOR_AVAILABILITY` with an override (`409`); `COMPLETED` on all three routes; `LOCKED` S7 with empty and non-empty sets; H8 in `LOCKED` | REQ-OVER-02, 06.6 |
| Roles and order | Employee and HR Admin with every bad input give `403`; no CSRF gives `403 CSRF_FAILED`; no session gives `401`; unknown slot with bad Justification gives `404` | REQ-OVER-01, 12 |
| Writes | P6, P7, P8, P9, P10 through the three routes; details content of 4.2; `HANDOFF_CANCELLED` and `EMERGENCY_OVERRIDE` after an override reassignment; the offer stays when the same Employee is kept; H8 does not cancel | REQ-OVER-08 to 11 |
| Override sent but not needed | Empty set and no Violation on S9, S7 in `PUBLISHED` and H8: `override_applied: false`, no `EMERGENCY_OVERRIDE` entry | REQ-OVER-06.12 |
| Concurrency (platform 13.4, 10 requests, 20 repetitions, `after_lock` probe) | S7 override against a plain S7 on the same slot; S7 override against S7 override on the same slot; S9 override against S7 on the same schedule; H8 override against H9 and H10 on the same offer. Assertions: exactly one `2xx`, all others `409 CONFLICT`, no `5xx`, final state equals the winner alone, one `EMERGENCY_OVERRIDE` entry at most. A spy on `decide` proves it runs after the lock calls. | REQ-OVER-14, NFR-CONC-01 |
| Mismatch after commit | A second Violation appears (another assignment of the Employee committed before the request): `409 OVERRIDE_MISMATCH` with all current Violations, nothing changes | REQ-OVER-06.5 |

### 10.3 End-to-end (Playwright, keyboard only, one journey per Covered Action)

| Journey | Steps | Implements |
| --- | --- | --- |
| Assignment | On SCR-21 assign an Employee in `PUBLISHED` that breaks `R3_MIN_REST`; `ViolationList` appears; open the dialog, confirm, enter a Justification, submit; the shift shows the Employee and the Employee's own view lists it | REQ-OVER-02.2, 08.2 |
| Publication | On SCR-21 publish with Violations; blocked; override dialog; schedule shows `PUBLISHED`; SCR-24 shows the Override Indicator | REQ-OVER-02.1, 08.1 |
| Approval | On SCR-23 approve a `CLAIMED` offer whose Claimant breaks `R4_WEEKLY_CAP`; blocked; dialog; the shift moves to the Claimant | REQ-OVER-02.4, 08.4 |

## Open Questions

Question numbers are kept stable. Questions 1, 2, 3, 4 and 6 of v1.0 were decided by the team in v1.1 and are written into this design and into weekly-schedule design v1.3, shift-handoffs design v1.2 and platform design v1.6; they are removed.

5. **Closed (cross-check, 2026-12-13).** audit-log design registers `EmergencyOverrideDetails` for `EMERGENCY_OVERRIDE` (its 3) and shows it with Display Names resolved at read time (its 5).

7. **Boundary review (requirements question 15).** Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) with §10.1 to check the shift start, schedule state and requested override action. Keep the approved tables until the review is complete.
