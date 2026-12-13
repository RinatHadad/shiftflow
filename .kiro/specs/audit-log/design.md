Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; no content change. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | Baselines are now requirements v1.2, platform design v1.7, shift-handoffs design v1.3 and emergency-override design v1.2. D2, D4 and 5.1 cite platform 4.5 and 3.2 item 4 (U1 row and parse-first rule). 1.2, 3.3, 4.5 and Property 8: REQ-AUDIT-06.1 covers the fields the System fills; new REQ-AUDIT-06.4 (hint "Do not write names or contact details.") is shown on SCR-23 and in the override dialog (shift-handoffs 13.3, emergency-override 8). Open Questions 1 to 3 removed. | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of the Audit Log: `AuditWriter` and the action registry, the Audit View (U1) with settle-first, the append-only protection (U2 to U5, grants), SCR-25, properties and tests. Baseline: requirements v1.1, platform design v1.6, rule-engine design v1.2, weekly-schedule design v1.3, shift-handoffs design v1.2, emergency-override design v1.1, auth-and-roles design v1.1. Closes requirements open question 11. | Design milestone for the `audit-log` specification. |

# Design Document: Audit Log

## Overview

### 1.1 What this spec owns and what the writers own

This design implements `.kiro/specs/audit-log/requirements.md` v1.2 (`REQ-AUDIT-01` to `REQ-AUDIT-12`). Layers, check stages, transactions, the table `audit_log_entries`, its indexes and constraint, the database grants, the routes U1 to U5 and the shared response shapes come from `.kiro/specs/platform/design.md` v1.9. They are cited as "platform 4.1" and are not repeated. This design adds no table, column, route, role, environment variable, dependency or error code.

| Item | Owner | Where |
| --- | --- | --- |
| `AuditWriter.record`: checks and the insert | `audit-log` | 2.2, 4 |
| Action catalogue and details registry (the nine Action Names) | `audit-log` | 3 |
| Details models `SchedulePublishedDetails` to `PolicyUpdatedDetails` (the shapes are defined by the writers) | `audit-log` stores the models | 3.3 |
| Audit View U1, the settle-first rule, visibility, filters, paging, Display Names | `audit-log` | 5 |
| Routes U2 to U5, append-only protection, screen SCR-25 | `audit-log` | 6, 8 |
| When an entry is written and what `details` contains | the writer: `rule-engine` (R2), `weekly-schedule` (S9, settle), `shift-handoffs` (H8 to H10, hook, settle), `emergency-override` (S7, S9, H8) | 3.1 |
| `settle_due_schedules`, `settle_all_due_offers` | `weekly-schedule`, `shift-handoffs` | 5.1 |

### 1.2 Requirement coverage

| Requirement | Designed in |
| --- | --- |
| REQ-AUDIT-01 Required fields | 2.2, 3.1 to 3.4, 4.1, 4.5 |
| REQ-AUDIT-02 An entry for each audited action | 3.1, 4.4, Testing Strategy (audit matrix), P1, P2 |
| REQ-AUDIT-03 No entry for an unsaved change | 4.2, 4.4, P2 |
| REQ-AUDIT-04 Entry and change saved together | 4.2, 4.3, 7.1, P3 |
| REQ-AUDIT-05 Append-only | 2.3, Append-Only Protection (6.1, 6.2), P7 |
| REQ-AUDIT-06 User IDs only | 3.3, 4.5, 5.6, P8; REQ-AUDIT-06.4 (hint) in shift-handoffs design v1.3 13.3 (SCR-23) and emergency-override design v1.2 8 (override dialog) |
| REQ-AUDIT-07 Access by System Role | 5.1, 5.5, 6.1 |
| REQ-AUDIT-08 Visibility by System Role | 5.2 |
| REQ-AUDIT-09 Display Names at read time | 5.6 |
| REQ-AUDIT-10 Filters | 5.3 |
| REQ-AUDIT-11 Paging and order | 5.3 |
| REQ-AUDIT-12 Error format and check order | 5.1, 5.5 |
| NFR-AUD-01, NFR-AUD-02, NFR-AUD-03 | 4.2, 4.3, 6.2, P1, P3, P7 |
| NFR-PRIV-02, NFR-PRIV-05, NFR-ACC-01, NFR-ACC-02 | 3.3, 5.6, Screen SCR-25 |

### 1.3 Decisions made here

| ID | Decision | Closes or reason |
| --- | --- | --- |
| D1 | The Audit View is `GET /api/v1/audit-log-entries` (U1) with the query and response of 5.3 and 5.4. | Requirements open question 11 (platform 6.2 gave the outline). |
| D2 | U1 settles every due SYSTEM transition before it reads (5.1). | Team decision on shift-handoffs open question 4; platform 4.5 lists the U1 row. |
| D3 | `from` and `to` may be used alone. A missing end is open. The requirements name only the range with both ends. | Requirements silent (REQ-AUDIT-10.1). |
| D4 | U1 parses its query before it settles. U1 has no check at stages 3 to 5, so the response order is the same as with stage 6 last. | Keeps REQ-AUDIT-03.3 true (a `422` never follows a settle). Written into platform 3.2 item 4. |
| D5 | Display Names are returned beside `details`, never inside it. | REQ-AUDIT-05.6 (same stored values) with REQ-AUDIT-09.5. |
| D6 | A details model only grows: a new field needs a default, a stored field is never removed or retyped. | Rows are immutable (REQ-AUDIT-05). |
| D7 | U2 to U5 answer `405` for any `entry_id`, existing or not, and never read the body. | REQ-AUDIT-05.5, 07.8 (no existence oracle). |
| D8 | Paging uses `LIMIT` and `OFFSET` after a `COUNT`; no `OFFSET` is sent when it is not below the count. | Page after the last (REQ-AUDIT-11.12), huge page numbers. |

## Architecture

```mermaid
flowchart LR
    W["Writers: policy_service, lifecycle_service, handoff_service, override_service"] -->|record| AW[AuditWriter]
    AW --> CAT["ACTION_CATALOGUE (domain/audit.py)"]
    AW --> REG["DETAILS_REGISTRY (schemas/audit_details.py)"]
    AW --> REPO[audit_repository]
    API["api/audit_log_entries.py U1 to U5"] --> AV[AuditViewService]
    AV --> ST["settle_due_schedules, settle_all_due_offers"]
    AV --> UD["UserDirectory.display_names (platform 3.7)"]
    AV --> REPO
    REPO --> DB[("audit_log_entries")]
```

Module map of platform 2.4: `api/audit_log_entries.py`, `services/audit_service.py`, `domain/audit.py`, `repositories/audit_repository.py`, `models/audit_log_entry.py`, `schemas/audit.py`, `schemas/audit_details.py`. `AuditWriter` imports no user repository, so a name cannot reach an entry (REQ-AUDIT-06.1). Static import test: platform 2.2.

## Components and Interfaces

### 2.1 `domain/audit.py` (pure; implements REQ-AUDIT-01, 02.12, 08, 10.12, 10.13)

```python
class ActorType(StrEnum): USER = "USER"; SYSTEM = "SYSTEM"
@dataclass(frozen=True, slots=True)
class SystemActor: ...                                  # no fields; the value `SYSTEM` is the only instance
SYSTEM: Final = SystemActor()                           # writers pass actor=SYSTEM (weekly-schedule 3.4, shift-handoffs 7.2)

@dataclass(frozen=True, slots=True)
class ActionSpec:
    action: AuditAction
    actor_types: frozenset[ActorType]
    user_roles: frozenset[SystemRole]                   # roles allowed when actor_type is USER
    entity_types: frozenset[AuditEntityType]
    visible_to: frozenset[SystemRole]                   # roles that may see the entry in the Audit View
    once_per_entity: bool                               # mirrors the predicate of uq_audit_once_per_entity

ACTION_CATALOGUE: Final[Mapping[AuditAction, ActionSpec]]        # exactly the nine rows of 3.1
class AuditContractError(ValueError): ...                        # a writer bug; becomes 500 INTERNAL_ERROR (platform 3.6)

def visible_actions(role: SystemRole) -> frozenset[AuditAction]  # HR_ADMIN all nine; SHIFT_MANAGER all but SCHEDULING_POLICY_UPDATED; EMPLOYEE empty
def effective_actions(role: SystemRole, action_filter: AuditAction | None) -> frozenset[AuditAction]  # visible, intersected with the filter
def check_contract(spec: ActionSpec, *, actor_type: ActorType, user_role: SystemRole | None,
                   entity_type: AuditEntityType) -> str | None   # None when allowed, else the reason
def day_range_to_utc(start: date | None, end: date | None, tz: ZoneInfo) -> tuple[datetime | None, datetime | None]
    # [local 00:00 of start, local 00:00 of the day after end) as UTC; both ends inclusive days (REQ-AUDIT-10.13, 10.14)
```

The day after `end` is `end + 1 day` at local midnight (not `+24 hours`), so a daylight-saving day keeps its own length.

### 2.2 `services/audit_service.py` (REQ-AUDIT-01 to 04, 06 to 11)

```python
class AuditWriter:                                       # stateless; no clock, no user lookup
    def record(self, session: Session, *, actor: Actor | SystemActor, action: AuditAction,
               entity_type: AuditEntityType, entity_id: UUID,
               details: BaseModel | Mapping[str, Any], timestamp: datetime) -> UUID   # returns the Entry ID

class AuditViewService:
    def __init__(self, uow: UnitOfWork, lifecycle: ScheduleSettler, handoffs: OfferSettler,
                 users: UserDirectoryPort, tz: ZoneInfo) -> None
    def list_entries(self, *, actor: Actor, query: DeferredQuery[AuditViewQuery]) -> Page[AuditEntryRead]

class ScheduleSettler(Protocol):  def settle_due_schedules(self) -> None
class OfferSettler(Protocol):     def settle_all_due_offers(self) -> None
class UserDirectoryPort(Protocol): def display_names(self, ids: Collection[UUID]) -> Mapping[UUID, str]
```

`record` has the signature the writers already call (weekly-schedule 2.5, shift-handoffs 2, emergency-override 4.2). `Actor` is the value of auth-and-roles 2.1. `details` is a model (emergency-override) or a mapping (rule-engine, weekly-schedule); both are accepted and checked the same way (3.4). The settlers are the two functions named in the task; `main.py` binds them to `lifecycle_service` and `handoff_service`.

### 2.3 `repositories/audit_repository.py` (insert and read only; no commit)

```python
def add(session: Session, *, entry_id: UUID, timestamp_utc: datetime, actor_type: ActorType, actor_user_id: UUID | None,
        action: AuditAction, entity_type: AuditEntityType, entity_id: UUID, details: dict[str, Any]) -> int  # returns seq
def count(session: Session, *, actions: frozenset[AuditAction], entity_type: AuditEntityType | None,
          start_utc: datetime | None, end_utc: datetime | None) -> int
def page(session: Session, *, actions: frozenset[AuditAction], entity_type: AuditEntityType | None,
         start_utc: datetime | None, end_utc: datetime | None, limit: int, offset: int) -> Sequence[AuditLogEntry]
```

The repository has no function that updates or deletes (NFR-AUD-03.3). `models/audit_log_entry.py` also registers SQLAlchemy `before_update` and `before_delete` listeners on `AuditLogEntry` that raise `AuditImmutableError`, so an ORM mistake stops before it reaches the database.

### 2.4 `schemas/audit.py` and `schemas/audit_details.py`

| Class | Content | Implements |
| --- | --- | --- |
| `AuditViewQuery` | Query of U1 (5.3). `extra="forbid"`. | REQ-AUDIT-10, 11 |
| `AuditActorRead` | `type: "USER" \| "SYSTEM"`, `user_id: UUID \| None`, `display_name: str \| None` (both `None` for `SYSTEM`) | REQ-AUDIT-09.1, 09.3 |
| `AuditEntityRead` | `type: AuditEntityType`, `id: UUID` | REQ-AUDIT-01.4 |
| `DetailsUserRead` | `field: str`, `user_id: UUID`, `display_name: str` | REQ-AUDIT-09.5, 09.6 |
| `AuditEntryRead` | `id`, `timestamp_utc`, `actor`, `action`, `entity`, `details: dict[str, JsonValue]`, `details_users: list[DetailsUserRead]` | REQ-AUDIT-05.6, 09 |
| `AuditPage` | `Page[AuditEntryRead]` of platform 6.1 (`items`, `page`, `page_size`, `total_count`) | REQ-AUDIT-11.10 |
| Details models and `DETAILS_REGISTRY` | 3.2, 3.3 | REQ-AUDIT-01.6, 06.1 |

All classes have `extra="forbid"` (platform 3.7). Every field is always present.

### 2.5 `api/audit_log_entries.py` (platform 3.2 pattern; implements REQ-AUDIT-05, 07)

```python
@router.get("/audit-log-entries", roles={SHIFT_MANAGER, HR_ADMIN})                       # U1
def list_audit_entries(request: Request, svc: AuditViewService = Depends(get_audit_view_service)) -> AuditPage:
    return svc.list_entries(actor=request.state.actor, query=DeferredQuery(request, AuditViewQuery))

for method in ("GET", "PUT", "PATCH", "DELETE"):                                          # U2, U3, U4, U5
    router.add_api_route("/audit-log-entries/{entry_id}", entry_not_offered, methods=[method],
                         roles={EMPLOYEE, SHIFT_MANAGER, HR_ADMIN})
def entry_not_offered(entry_id: str) -> NoReturn:        # no service, no database, no body parse
    raise MethodNotAllowedError("This operation is not offered for audit log entries.")
```

## Data Models

No table, column or index is added. Entries use `audit_log_entries` of platform 5.3 with `details` as `jsonb`. This section defines what a row holds: the action catalogue, the details registry and the details models.

### 3.1 Nine actions (REQ-AUDIT-02, 01.7, 01.8)

`actor_type` is `USER` for a human and `SYSTEM` for `actor=SYSTEM`. Entity type and ID follow `business-rules.md` and the writer designs.

| Action | Writer (design section) | Actor type, role | `entity_type`, `entity_id` | Details model | Once per entity |
| --- | --- | --- | --- | --- | --- |
| `SCHEDULE_PUBLISHED` | weekly-schedule 6.2 (S9) | USER, Shift Manager | `WEEKLY_SCHEDULE`, schedule | `SchedulePublishedDetails` | yes |
| `SCHEDULE_LOCKED` | weekly-schedule 3.4 (settle) | SYSTEM | `WEEKLY_SCHEDULE`, schedule | `ScheduleLockedDetails` | yes |
| `SCHEDULE_COMPLETED` | weekly-schedule 3.4 (settle) | SYSTEM | `WEEKLY_SCHEDULE`, schedule | `ScheduleCompletedDetails` | yes |
| `HANDOFF_APPROVED` | shift-handoffs 5.3, 10 (H8) | USER, Shift Manager | `HANDOFF_OFFER`, offer | `HandoffApprovedDetails` | no |
| `HANDOFF_REJECTED` | shift-handoffs 10 (H9) | USER, Shift Manager | `HANDOFF_OFFER`, offer | `HandoffRejectedDetails` | no |
| `HANDOFF_CANCELLED` | shift-handoffs 10 (H10; hook `cancel_for_assignment_change` from S7) | USER, Employee, or SYSTEM | `HANDOFF_OFFER`, offer | `HandoffCancelledDetails` | no |
| `HANDOFF_EXPIRED` | shift-handoffs 7.2 (settle) | SYSTEM | `HANDOFF_OFFER`, offer | `HandoffExpiredDetails` | yes |
| `EMERGENCY_OVERRIDE` | emergency-override 4.2 (S7, S9, H8) | USER, Shift Manager | `WEEKLY_SCHEDULE` (`PUBLISH`), `SHIFT_SLOT` (`ASSIGN`), `HANDOFF_OFFER` (`APPROVE_HANDOFF`) | `EmergencyOverrideDetails` (emergency-override 4.2) | no |
| `SCHEDULING_POLICY_UPDATED` | rule-engine 5 (R2) | USER, HR Admin | `SCHEDULING_POLICY`, policy row | `PolicyUpdatedDetails` | no |

`visible_to`: HR Admin for all rows; Shift Manager for all rows except `SCHEDULING_POLICY_UPDATED`; Employee for none (REQ-AUDIT-08). `once_per_entity` equals the `WHERE` list of `uq_audit_once_per_entity` (platform 4.3). A test compares the two (Testing Strategy).

### 3.2 The registry

```python
@dataclass(frozen=True, slots=True)
class DetailsSpec:
    model: type[BaseModel]                      # extra="forbid"
    user_id_fields: tuple[str, ...]             # fields that hold a user ID, shown with a Display Name (5.6)
    object_id_fields: tuple[str, ...]           # other UUID fields (slot, offer, schedule)
    check: Callable[[BaseModel, ActorType, AuditEntityType, UUID], str | None] | None = None

DETAILS_REGISTRY: Final[Mapping[AuditAction, DetailsSpec]]   # one entry per AuditAction
```

`check` ties values together. For `HandoffCancelledDetails`, `cancellation_source == "SYSTEM"` must match `ActorType.SYSTEM`. For `EmergencyOverrideDetails`, `covered_action` fixes the entity: `PUBLISH` to `WEEKLY_SCHEDULE` with `entity_id == weekly_schedule_id`, `ASSIGN` to `SHIFT_SLOT` with `shift_slot_id`, `APPROVE_HANDOFF` to `HANDOFF_OFFER` with `handoff_offer_id`.

### 3.3 Details models (the shapes are those of the writer designs; user IDs only)

| Model | Fields | User-ID fields | Writer definition |
| --- | --- | --- | --- |
| `SchedulePublishedDetails` | `weekly_hour_cap_at_publish: int` (1 to 80) | none | weekly-schedule 6.2 |
| `ScheduleLockedDetails` | `previous_state: "PUBLISHED"`, `new_state: "LOCKED"` | none | weekly-schedule 3.4 |
| `ScheduleCompletedDetails` | `previous_state: "LOCKED"`, `new_state: "COMPLETED"` | none | weekly-schedule 3.4 |
| `HandoffApprovedDetails` | `shift_slot_id`, `offering_employee_id`, `claimant_id` | `offering_employee_id`, `claimant_id` | shift-handoffs 10 |
| `HandoffRejectedDetails` | the three ids, `rejection_reason: str \| None` | same two | shift-handoffs 10 |
| `HandoffCancelledDetails` | the three ids (`claimant_id` may be `None`), `previous_status: "OPEN" \| "CLAIMED"`, `cancellation_source: "EMPLOYEE" \| "SYSTEM"` | same two | shift-handoffs 10 |
| `HandoffExpiredDetails` | the three ids (`claimant_id` may be `None`), `previous_status`, `shift_start_time: datetime` (UTC) | same two | shift-handoffs 10 |
| `EmergencyOverrideDetails` | as emergency-override 4.2 (`covered_action`, `schedule_status`, `weekly_schedule_id`, `shift_slot_id`, `employee_id`, `previous_employee_id`, `handoff_offer_id`, `rule_codes`, `justification`) | `employee_id`, `previous_employee_id` | emergency-override 4.2 |
| `PolicyUpdatedDetails` | `old: PolicyValues`, `new: PolicyValues`; `PolicyValues` has `min_rest_hours` (0 to 24), `weekly_hour_cap` (1 to 80), `lock_offset_hours` (0 to 168), whole numbers | none | rule-engine 5 |

`EmergencyOverrideDetails` stays in `schemas/override.py` and is only registered here (emergency-override open question 5). No model has a field for a name or an email. The only free-text fields are `rejection_reason` and `justification`: the Shift Manager types them and `record` stores them as typed (REQ-AUDIT-06.1 covers only the fields the System fills). The hint "Do not write names or contact details." under both inputs is REQ-AUDIT-06.4, built in shift-handoffs design 13.3 (SCR-23) and emergency-override design 8 (override dialog). All details models are in the registry, and the Testing Strategy test fails for a `UUID` field that is in neither tuple. No change to a writer design is needed.

### 3.4 What `record` rejects at write time (REQ-AUDIT-01, 02.12)

In this order, each failure raises `AuditContractError` before any SQL (platform 3.6 answers `500 INTERNAL_ERROR`, nothing else is saved):

1. `action` is not a key of `ACTION_CATALOGUE` (also covers a string such as `LOGIN`; REQ-AUDIT-02.10, 02.12).
2. `actor` type or role is not allowed by `check_contract`; `entity_type` is not in the action's `entity_types`.
3. `timestamp` is naive or not UTC (`utcoffset() != timedelta(0)`).
4. `details` fails `model_validate` (a mapping) or is not an instance of the registered model (a model): wrong or missing field, extra field, wrong type, value out of range.
5. `DetailsSpec.check` returns a reason.

## Writing the Entries (REQ-AUDIT-01, 03, 04, 06)

### 4.1 Steps of `record`

After 3.4: `entry_id = uuid4()`; `actor_type`, `actor_user_id` from `actor` (`None` for `SYSTEM`; the CHECK of platform 5.3 repeats this); `details = model.model_dump(mode="json")`; `audit_repository.add(...)` and `session.flush()`. The flush sends the `INSERT` at once, so a database failure raises inside `record` and not at commit. `seq` comes from the identity column and is never set by code (platform 5.3). `record` does not commit and does not catch.

### 4.2 Same transaction (REQ-AUDIT-04.1, 04.4, 03.2)

Writers call `record(session, ...)` with the session of the main transaction (platform 4.1 rule 1), after every check has passed and after the change itself is written. Settle steps call it in their own settle transaction (platform 4.5). Nothing else writes an entry, and `AuditViewService` never calls `record` (REQ-AUDIT-02.11).

### 4.3 Failure (REQ-AUDIT-04.2, 04.3, 03.2)

| Failure | Result | Implements |
| --- | --- | --- |
| `INSERT` raises (not a named unique violation) | `UnitOfWork` rolls back the change and the entry; `map_db_error` gives `InternalError`; `500 INTERNAL_ERROR`, generic body (platform 3.6) | REQ-AUDIT-04.2, 04.3 |
| The change raises after `record` | Rollback removes the entry | REQ-AUDIT-03.2, NFR-AUD-02.2 |
| `record` raises `AuditContractError` | Same rollback, `500 INTERNAL_ERROR`; the error is logged with the action name and no details (platform 3.8) | REQ-AUDIT-04.3 |
| Settle step: `INSERT` raises | The settle transaction rolls back (state change too); the request ends `500` | REQ-AUDIT-04.4, NFR-AUD-02.3 |

### 4.4 Refused requests and time-based entries (REQ-AUDIT-03.1, 03.3, 02.1 to 02.9)

A refused request raises before `record`, so no row is written. A settle step that ran first may have saved a SYSTEM entry (platform 4.1 rule 3); it records a transition that was already due, not the refused request. `timestamp_utc` is the `timestamp` the writer passes, from the injected clock (platform 4.4); a SYSTEM entry carries the time of its own settle evaluation.

### 4.5 Once per entity, user IDs only

- `uq_audit_once_per_entity` (platform 4.3) allows one `SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED` and `HANDOFF_EXPIRED` per entity. `record` lets the `IntegrityError` pass. Settle steps catch it by constraint name and treat the step as already done (platform 4.5). For S9 it cannot happen, because the schedule lock and the state check come first.
- `actor` and every `details` field that the System fills hold only user IDs (REQ-AUDIT-06.1). The text of `rejection_reason` and `justification` is the Shift Manager's own input; the hint of REQ-AUDIT-06.4 is the control, and `record` does not inspect the text. The models have no name or email field, `extra="forbid"` refuses others, and `record` has no access to `users`. Deactivating a User changes no audit row, and no code path touches the table (REQ-AUDIT-06.2).

## Reading: the Audit View U1 (REQ-AUDIT-07 to 12)

### 5.1 Order of work in `list_entries`

| Step | Work | Response on failure | Implements |
| --- | --- | --- | --- |
| 1 | Stage 1: session and account state read on every request (auth-and-roles 5). | `401 UNAUTHENTICATED` | REQ-AUDIT-07.4, 07.6, 12.2 |
| 2 | Stage 2: `actor.system_role` in `{SHIFT_MANAGER, HR_ADMIN}`. A `GET` has no CSRF check. | `403 FORBIDDEN` | REQ-AUDIT-07.3, 07.5, 12.1 |
| 3 | Parse the query (D4). Stages 3 to 5 have nothing to check for U1 (no target, no state). | `422 VALIDATION_ERROR` | REQ-AUDIT-10.6, 10.7, 10.10, 10.11, 11.3 to 11.6, 11.13 |
| 4 | Settle first (D2): `lifecycle.settle_due_schedules()`, then `handoffs.settle_all_due_offers()`. Each opens its own short transactions and writes the SYSTEM entries (`SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED`, `HANDOFF_EXPIRED`) that are due (platform 4.5). | `500` if an entry cannot be saved | REQ-AUDIT-04.4, NFR-AUD-02.3 |
| 5 | Open a read-only `REPEATABLE READ` transaction (platform 4.1 rule 2); `effective_actions`; `count`; `page`. | `500` | REQ-AUDIT-11.10 |
| 6 | Resolve Display Names with one `display_names` call for all IDs of the page (5.6). | `500` | REQ-AUDIT-09 |
| 7 | Build `AuditPage`, `200`. | - | REQ-AUDIT-07.1, 07.2 |

The read transaction starts after both settle calls have committed, so every transition that is due at the start of the request is in the result. A transition that becomes due during the request appears in the next request. Platform 4.5 has the U1 row, and platform 3.2 item 4 names U1 as the route that parses before the settle step (D4). The settle functions are idempotent, so two parallel views write each SYSTEM entry once (`uq_audit_once_per_entity`, lock `SETTLE`, platform L11, L12).

### 5.2 Visibility (REQ-AUDIT-07, 08, 11.11)

`effective_actions(role, action_filter)` returns `visible_actions(role)` intersected with the filter. The repository always receives this set and filters with `action IN (...)` in both `count` and `page`. Consequences:

- HR Admin: all nine actions; with `action=SCHEDULING_POLICY_UPDATED` the policy entries (REQ-AUDIT-08.1, 08.5).
- Shift Manager: eight actions. Pages are filled only from visible rows and `total_count` excludes policy entries (REQ-AUDIT-08.2, 08.4, 11.11). With `action=SCHEDULING_POLICY_UPDATED` the set is empty: no query, `200`, `items: []`, `total_count: 0` (REQ-AUDIT-08.3, 10.8).
- Employee: stopped at step 2; `visible_actions(EMPLOYEE)` is empty as a second guard.

### 5.3 Query, filters, paging, order

| Parameter | Rule | Default | Implements |
| --- | --- | --- | --- |
| `from`, `to` | `YYYY-MM-DD`, a real calendar date, in the Business Timezone (platform 6.1). Either may be used alone (D3). `from` after `to` is invalid; equal dates are valid. | none | REQ-AUDIT-10.1, 10.6, 10.7, 10.12 to 10.14 |
| `action` | One of the nine Action Names | none | REQ-AUDIT-10.2, 10.10 |
| `entity_type` | `WEEKLY_SCHEDULE`, `SHIFT_SLOT`, `HANDOFF_OFFER` or `SCHEDULING_POLICY` | none | REQ-AUDIT-10.3, 10.9, 10.11 |
| `page` | Whole number, 1 or more | 1 | REQ-AUDIT-11.9, 11.13 |
| `page_size` | Whole number, 1 to 200 | 50 | REQ-AUDIT-11.1 to 11.6 |

`AuditViewQuery` fields: `from_date` (alias `from`), `to_date` (alias `to`), `action`, `entity_type`, `page`, `page_size`. A `before` validator accepts a string only if it matches `-?[0-9]+` for numbers (so `10.5`, `1e1` and ` 1` are refused) and `[0-9]{4}-[0-9]{2}-[0-9]{2}` for dates. A model validator reports `from > to` on the field `from` with the message "The start date must not be after the end date." Unknown parameters and all invalid fields are reported together (platform 6.1, 3.6).

- Conditions combine with AND (REQ-AUDIT-10.4); no filter returns every visible entry (10.5). `day_range_to_utc` gives `timestamp_utc >= start_utc AND timestamp_utc < end_utc`, so both days are inclusive.
- Order: `ORDER BY timestamp_utc DESC, seq DESC` (REQ-AUDIT-11.7, 11.14; platform 5.3 reads "Entry ID newest first" as `seq`). Entries with the same time keep write order reversed: for an override approval, `EMERGENCY_OVERRIDE` is listed above `HANDOFF_APPROVED`. Index: `ix_audit_log_entries_timestamp_utc_seq`.
- `count` runs first. When `offset = (page - 1) * page_size` is not below the count, `items` is `[]` and no `OFFSET` is sent (D8; REQ-AUDIT-11.12). `total_count` is unchanged by `page` and `page_size`.
- Offset paging lets a new entry shift later pages by one between two requests. The screen refetches on focus (platform 8.3). The snapshot of one response is consistent.

### 5.4 Response (`200`)

```json
{"items": [{"id": "6f1c...", "timestamp_utc": "2026-12-13T09:15:02Z",
  "actor": {"type": "USER", "user_id": "a1...", "display_name": "Dana Levi"},
  "action": "HANDOFF_APPROVED", "entity": {"type": "HANDOFF_OFFER", "id": "9c..."},
  "details": {"shift_slot_id": "31...", "offering_employee_id": "b2...", "claimant_id": "c3..."},
  "details_users": [{"field": "offering_employee_id", "user_id": "b2...", "display_name": "Noam Katz"},
                    {"field": "claimant_id", "user_id": "c3...", "display_name": "Yael Bar"}]}],
 "page": 1, "page_size": 50, "total_count": 1}
```

A `SYSTEM` entry has `"actor": {"type": "SYSTEM", "user_id": null, "display_name": null}` (REQ-AUDIT-09.3). Responses carry `Cache-Control: no-store` (platform 6.1).

### 5.5 Errors in the platform check order (REQ-AUDIT-12)

| Stage | Condition | Status, code | Implements |
| --- | --- | --- | --- |
| 1 | No, invalid or expired session; inactive User | `401 UNAUTHENTICATED` | REQ-AUDIT-07.4, 12.2 |
| 2 | Employee, with any query | `403 FORBIDDEN` | REQ-AUDIT-07.3, 07.5, 12.1 |
| 3 to 5 | None for U1 | - | - |
| 6 | Invalid query (list in 5.3): body has `fields` with API names `from`, `to`, `action`, `entity_type`, `page`, `page_size` | `422 VALIDATION_ERROR` | REQ-AUDIT-10.6, 10.7, 10.10, 10.11, 11.3 to 11.6, 11.13 |
| 7 | None for U1 | - | - |
| - | Unexpected failure, including a failed settle insert | `500 INTERNAL_ERROR` | REQ-AUDIT-04.3 |

Every error uses `{"detail": {"code", "message"}}` of platform 3.6 (REQ-AUDIT-12.3). `404` and `409` do not occur.

### 5.6 Display Names and how each details model is shown (REQ-AUDIT-06.3, 09)

- The service collects the `actor_user_id` of the page and every user-ID field named in `DETAILS_REGISTRY[action].user_id_fields` (skipping `None`) and calls `display_names` once. The lookup has no `is_active` filter, so a deactivated User keeps the name (REQ-AUDIT-09.2, 09.6, security-policies "Soft Deactivation"). An ID with no name cannot occur (foreign key, no physical delete) and would be an internal error.
- `details` is returned exactly as stored (D5). `details_users` lists, in the order of `user_id_fields`, the field name, the ID and the name. Names exist only in the response (REQ-AUDIT-06.3, 09.7). Only Shift Manager and HR Admin reach this code (REQ-AUDIT-09.4).
- Screen text per action is in 8.2. The server sends data, not sentences.

## Append-Only Protection (REQ-AUDIT-05, NFR-AUD-03)

### 6.1 The four `405` routes (platform 6.4, 6.5)

Routes U2 `GET`, U3 `PUT`, U4 `PATCH` and U5 `DELETE` on `/audit-log-entries/{entry_id}` allow all three roles (REQ-AUDIT-05.3 to 05.5, 07.7, 07.8). They run stage 1, then the CSRF check for U3 to U5, then answer `405 METHOD_NOT_ALLOWED`.

Because every role passes stage 2, the answer is `405` for the Employee and the HR Admin alike. A missing session gives `401`; a missing or wrong CSRF token on U3 to U5 gives `403 CSRF_FAILED` (REQ-AUDIT-05.8, platform 3.1). The handler reads no body, no entry and no database row, so a missing, malformed or existing `entry_id` gives the same `405` (D7). The message is fixed and carries no entry data.

### 6.2 Layers of protection

| Layer | Protection | Verified by |
| --- | --- | --- |
| API | No route changes or deletes an entry; U2 to U5 are `always_405` in the route table | Route Inventory test (platform 6.5) |
| Code | `audit_repository` has `add`, `count`, `page` only; no `UPDATE` or `DELETE` on the table in `api/`, `services/`, `repositories/`; ORM listeners raise on update and delete | Static scan (platform 2.2); unit test of the listeners |
| Database | Application user has `SELECT` and `INSERT` only on `audit_log_entries`; no `UPDATE`, `DELETE`, `TRUNCATE` (platform 5.6, ADR-006) | Grants test; permission test below |

Permission test (NFR-AUD-03.4): connect as the application user, insert one entry, then run `UPDATE audit_log_entries SET details = '{}'`, `DELETE FROM audit_log_entries` and `TRUNCATE audit_log_entries`. Each must fail with SQLSTATE `42501` (insufficient privilege), and a read afterwards shows the row unchanged. The same test shows that the `INSERT` works without a separate grant on the identity sequence (platform 5.6 note). Implements REQ-AUDIT-05.1, 05.2, 05.7, NFR-AUD-03.2 to 03.4.

## Sequence Diagrams

### 7.1 An audited change and its entry in one transaction (REQ-AUDIT-03, 04)

The example is H9 (reject an offer). Every audited route has the same shape.

```mermaid
sequenceDiagram
    participant C as Shift Manager
    participant R as ShiftFlowRoute
    participant S as handoff_service
    participant W as AuditWriter
    participant DB as PostgreSQL
    C->>R: POST /handoff-offers/{id}/reject
    R->>R: stages 1 and 2 (session, CSRF, role)
    R->>S: reject(actor, id, body)
    S->>DB: BEGIN, lock offer NOWAIT, state and input checks
    S->>DB: UPDATE offer REJECTED
    S->>W: record(session, HANDOFF_REJECTED, details, timestamp=now)
    W->>W: registry checks (3.4)
    W->>DB: INSERT audit_log_entries, flush
    alt insert succeeds
        S->>DB: COMMIT (offer and entry together)
        S-->>C: 200 offer
    else insert raises
        W-->>S: exception
        S->>DB: ROLLBACK (offer stays CLAIMED, no entry)
        S-->>C: 500 INTERNAL_ERROR, generic body
    end
```

### 7.2 U1 settles a due offer, then lists it (REQ-AUDIT-07, 10, 11, D2)

```mermaid
sequenceDiagram
    participant C as HR Admin
    participant R as ShiftFlowRoute
    participant V as AuditViewService
    participant L as lifecycle_service
    participant H as handoff_service
    participant DB as PostgreSQL
    C->>R: GET /audit-log-entries?action=HANDOFF_EXPIRED
    R->>R: stage 1 (session), stage 2 (role)
    R->>V: list_entries(actor, query)
    V->>V: parse query (422 on error)
    V->>L: settle_due_schedules()
    L->>DB: own transactions, nothing due
    V->>H: settle_all_due_offers()
    H->>DB: BEGIN, offer FOR UPDATE, still due
    H->>DB: UPDATE EXPIRED, INSERT HANDOFF_EXPIRED (SYSTEM), COMMIT
    V->>DB: BEGIN read-only REPEATABLE READ
    V->>DB: COUNT, SELECT page ORDER BY timestamp_utc DESC, seq DESC
    V->>DB: display_names(actor and details user IDs)
    V->>DB: COMMIT
    V-->>C: 200 items include the new SYSTEM entry
```

## Screen SCR-25 `/staff/audit` (platform 8.8; REQ-AUDIT-07 to 12, NFR-ACC-01, NFR-ACC-02)

Route `/staff/audit`, roles Shift Manager and HR Admin, endpoint U1. Files: `pages/audit/AuditPage.tsx`, `components/AuditDetailsCell.tsx`, `api/audit.ts`, `hooks/useAuditLog.ts`, `types/audit.ts`. Query key `['audit-log-entries', 'list', filters]`, refetched on focus (platform 8.3). The screen has no mutation.

### 8.1 Filters and table

A `<form>` with `Field` controls and visible labels: **From** and **To** (`type="date"`), **Action** and **Entity type** (selects, "All" first), **Page size** (10, 25, 50, 100, 200; default 50), buttons **Apply filters** and **Reset**. For a Shift Manager the action list omits `SCHEDULING_POLICY_UPDATED`; this mirrors the server rule for convenience only. Filters and page live in the URL search parameters (Back works, links can be shared); applying filters sets `page=1`. A convenience check blocks "From after To"; the server decides.

The table has a `<caption>` "Audit Log entries" and `th scope="col"`. It is read-only: no edit, delete or row-action control. Columns: **Time** (`<time datetime>` in the Business Timezone, `lib/` formatter), **Actor** (Display Name, or "System"; user ID in `<code>`), **Action**, **Entity** (type and ID in `<code>`), **Details** (8.2).

### 8.2 Details display per action

`AuditDetailsCell` builds a sentence from `details` and takes names from `details_users` by `field`. A missing optional value reads "none". No raw JSON is shown.

| Action | Text |
| --- | --- |
| `SCHEDULE_PUBLISHED` | "Published. Weekly hour cap at publication: {n} hours." |
| `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED` | "Status changed from {previous_state} to {new_state}." |
| `HANDOFF_APPROVED` | "Shift {shift_slot_id} moved from {offering name} to {claimant name}." |
| `HANDOFF_REJECTED` | "Offer by {offering name}, claimed by {claimant name}, rejected. Reason: {text or "No reason given"}." |
| `HANDOFF_CANCELLED` | "Cancelled by {Employee or System} while {OPEN or CLAIMED}. Offered by {name}; claimed by {name or "no one"}." |
| `HANDOFF_EXPIRED` | "Expired when the shift started ({shift_start_time} local). Offered by {name}; claimed by {name or "no one"}." |
| `EMERGENCY_OVERRIDE` | "{covered_action} while {schedule_status}. Overridden rules: {codes or "none"}. From {previous name or "none"} to {name or "none"}. Justification: {text}." |
| `SCHEDULING_POLICY_UPDATED` | One row per setting: "Minimum rest hours: 8 → 10"; an unchanged setting reads "unchanged". |

### 8.3 Paging, states and errors

- Paging: **Previous** and **Next** (disabled at the ends), "Page {p} of {n}" with `n = max(1, ceil(total_count / page_size))`, and a `role="status"` line "Showing {a} to {b} of {total}". Loading shows "Loading audit entries." in that line.
- Empty state: "No audit entries match the selected filters." with Reset. A page after the last with `total_count > 0` shows "This page has no entries." and a button to page 1.
- Errors: `ErrorSummary` with `role="alert"` (platform 8.5). A `422` marks `from`, `to`, `action`, `entity_type` or `page_size` under its control. `403` and `500` show the server message, `500` with the request ID. `401` goes to `/login` (platform 8.4). An Employee cannot open the route (`RequireRole`, platform 8.2), and the server answers `403` anyway.
## Error Handling

| Failure | Handling | Section |
| --- | --- | --- |
| Entry cannot be saved, or `record` refuses a writer's input | Rollback of change and entry; `500 INTERNAL_ERROR`, generic body | 4.3 |
| Audit View: no session, Employee, invalid query | `401`, `403`, `422` in platform check order | 5.5 |
| Edit, delete or single read of an entry | `405 METHOD_NOT_ALLOWED` for every role, after the `401` and CSRF checks | 6.1 |
| Browser | `ErrorSummary`, field messages, request ID for `500` | 8.3 |

## Correctness Properties

Verified with parametrized pytest tests over explicit grids and a reference model; no property-based library is added. "P1" in other sections means Property 1.

### Property 1: One entry per saved audited change
For every row of the audit matrix (Testing Strategy) and every success scenario, the entries added by the request are exactly the listed actions, in `seq` order, each with the right actor type, entity and details.

**Validates: Requirements REQ-AUDIT-01.1, REQ-AUDIT-01.3, REQ-AUDIT-01.4, REQ-AUDIT-01.5, REQ-AUDIT-02.1, REQ-AUDIT-02.2, REQ-AUDIT-02.3, REQ-AUDIT-02.4, REQ-AUDIT-02.5, REQ-AUDIT-02.6, REQ-AUDIT-02.7, REQ-AUDIT-02.8, REQ-AUDIT-02.9, REQ-AUDIT-04.4.**

### Property 2: A refused request writes no entry
For every state-changing route and every refusal (`401`, `403` CSRF, `403` role, `404`, `409`, `422`) with nothing due, the number of entries is unchanged. Not-audited routes add none on success either.

**Validates: Requirements REQ-AUDIT-02.10, REQ-AUDIT-02.11, REQ-AUDIT-02.12, REQ-AUDIT-03.1, REQ-AUDIT-03.3.**

### Property 3: Change and entry exist together or not at all
For every Action Name, a failing audit insert leaves the change unsaved and answers `500 INTERNAL_ERROR`, and a failing change after `record` leaves no entry. This includes settle steps.

**Validates: Requirements REQ-AUDIT-03.2, REQ-AUDIT-04.1, REQ-AUDIT-04.2, REQ-AUDIT-04.3.**

### Property 4: A Shift Manager never receives a policy entry
For every combination of filters and pages, a Shift Manager response contains no `SCHEDULING_POLICY_UPDATED`, its `total_count` counts none, and the filter value `SCHEDULING_POLICY_UPDATED` gives `200` with an empty list. An Employee always gets `403`.

**Validates: Requirements REQ-AUDIT-07.3, REQ-AUDIT-07.5, REQ-AUDIT-08.2, REQ-AUDIT-08.3, REQ-AUDIT-08.4, REQ-AUDIT-11.11.**

### Property 5: Filters equal the reference model
For every combination of `from`, `to`, `action`, `entity_type` over a fixed fixture, the returned set equals a plain Python filter of the same rows (AND of all conditions, both days inclusive, Business Timezone).

**Validates: Requirements REQ-AUDIT-10.1, REQ-AUDIT-10.2, REQ-AUDIT-10.3, REQ-AUDIT-10.4, REQ-AUDIT-10.5, REQ-AUDIT-10.8, REQ-AUDIT-10.13, REQ-AUDIT-10.14.**

### Property 6: Pages partition the result in a stable order
For every `page_size` in the grid, pages `1..n` joined equal the unpaged list with no repeat and no gap, the order is non-increasing by `(timestamp_utc, seq)`, `total_count` is the same on every page, and a page after the last is `200` with `[]`.

**Validates: Requirements REQ-AUDIT-11.2, REQ-AUDIT-11.7, REQ-AUDIT-11.8, REQ-AUDIT-11.10, REQ-AUDIT-11.12, REQ-AUDIT-11.14.**

### Property 7: Stored entries never change
After any mix of requests (all routes, `405` calls by every role, views, user rename and deactivation), every field of every earlier entry equals its snapshot, and the application database user cannot `UPDATE` or `DELETE`.

**Validates: Requirements REQ-AUDIT-05.3, REQ-AUDIT-05.4, REQ-AUDIT-05.5, REQ-AUDIT-05.6, REQ-AUDIT-05.7, REQ-AUDIT-06.2.**

### Property 8: Names stay out of entries and appear only in the view
With marker names and emails on all users, no stored `actor_user_id` and no `details` field that the System fills contains a marker (the free text of `rejection_reason` and `justification` is excluded and stored as typed), and the markers occur in a response only in `display_name`.

**Validates: Requirements REQ-AUDIT-06.1, REQ-AUDIT-06.3, REQ-AUDIT-09.4, REQ-AUDIT-09.7.**

### Property 9: The registry is total and strict
Every `AuditAction` has exactly one catalogue row and one details model; every unknown action, wrong actor, wrong entity or wrong details is refused before SQL.

**Validates: Requirements REQ-AUDIT-01.5, REQ-AUDIT-01.7, REQ-AUDIT-01.8, REQ-AUDIT-02.12.**

### Property 10: Settle-first is complete and idempotent
With the fake clock at 1 second before, at and 1 second after each deadline, U1 returns the due SYSTEM entries, and any number of repeated or parallel views leaves one entry per entity and action for the four once-per-entity actions.

**Validates: Requirements REQ-AUDIT-02.2, REQ-AUDIT-02.3, REQ-AUDIT-02.7, REQ-AUDIT-04.4.**

## Testing Strategy

Test names carry the ID, for example `test_req_audit_08_2_shift_manager_never_sees_policy_entries`, and the docstring repeats it. Data comes from the fixture (platform 13); no test needs the network.

| Test | Level | Method | Covers |
| --- | --- | --- | --- |
| Audit matrix | Integration | Table-driven over `route_table` of platform 6.5. `audited` rows: R2 `[SCHEDULING_POLICY_UPDATED]`; S9 `[SCHEDULE_PUBLISHED]` and with override `[SCHEDULE_PUBLISHED, EMERGENCY_OVERRIDE]`; H8 `[HANDOFF_APPROVED]` and with override `[HANDOFF_APPROVED, EMERGENCY_OVERRIDE]`; H9 `[HANDOFF_REJECTED]`; H10 `[HANDOFF_CANCELLED]`. `conditional` S7: no override and no offer `[]`; override `[EMERGENCY_OVERRIDE]`; active offer `[HANDOFF_CANCELLED (SYSTEM)]`; both `[HANDOFF_CANCELLED, EMERGENCY_OVERRIDE]`. `not_audited` and `n/a`: `[]`. A route with no row fails the test. SYSTEM cases: due lock, due lock and completion (`LOCKED` first), due expiry. | P1; REQ-AUDIT-01, 02, 04.4; NFR-AUD-01 |
| Refusals | Integration | Same table, every refusal of the check order with nothing due: entry count and rows unchanged | P2; REQ-AUDIT-03.1, 03.3 |
| Fault injection | Integration | Per Action Name: `audit_repository.add` raises; and the change raises after `record`. Check state, entries, `500 INTERNAL_ERROR`, body free of SQL and paths. Settle steps included. | P3; REQ-AUDIT-03.2, 04; NFR-AUD-02 |
| Details models | Unit | Parametrized per model: valid sample, missing field, extra field, name or email field, wrong type, range limits (`weekly_hour_cap` 0, 1, 80, 81; `min_rest_hours` -1, 0, 24, 25; `lock_offset_hours` 168, 169), naive `shift_start_time`; round trip `record` to view equals input. A `UUID` field in neither id tuple fails. A `str` field outside `rejection_reason` and `justification` fails. | REQ-AUDIT-01.6, 06.1 |
| Registry and writer | Unit | Unknown action (`LOGIN`), wrong actor type or role, wrong entity (`EMERGENCY_OVERRIDE` with mismatched `covered_action`), naive timestamp, non-UTC offset; catalogue keys equal `AuditAction`, the `CHECK` lists of the migrated database and `once_per_entity` equals the `uq_audit_once_per_entity` predicate read from `pg_indexes` | P9; REQ-AUDIT-01.1 to 01.9, 02.12 |
| Visibility | Integration | Role by action matrix; Employee with invalid filter `403`; Shift Manager with 60 entries of which 15 are policy entries pages by 10 without gaps | P4; REQ-AUDIT-07, 08, 11.11 |
| Filters | Integration | Grid against the reference model; boundary entries at local 00:00, 23:59:59 and next 00:00; `from = to`; one-sided range; `from > to`, `2026-02-30`, `LOGIN`, `USER` give `422` | P5; REQ-AUDIT-10 |
| Paging and order | Integration | `page_size` 0, 1, 50, 200, 201, -1, `10.5`; `page` 0, 1, after last, huge; equal `timestamp_utc` with fake clock; two entries of one request | P6; REQ-AUDIT-11 |
| Check order | Integration | Table: invalid query without session `401`; Employee with invalid query `403`; Employee `403`; valid query `200`; unknown parameter `422`; no settle row is written for a `422` | REQ-AUDIT-07.4, 07.5, 12.1 to 12.3 |
| Display Names | Integration | Rename and deactivate users after the entry: view shows the current name and the stored row is unchanged; `SYSTEM` has no name; name only in `display_name`; markers in logs absent | P8; REQ-AUDIT-06, 09 |
| Settle-first | Integration | Fake clock 1 s before, at, after the lock deadline, the Work Week end and the shift start; U1 returns the entry; parallel views write one | P10; REQ-AUDIT-02.2, 02.3, 02.7 |
| Append-only | Integration and DB | `GET` single, `PUT`, `PATCH`, `DELETE` for each role with a real, an unknown and a malformed `entry_id` and a malformed body: `405`; no session `401`; no CSRF on `PUT`, `PATCH`, `DELETE` `403 CSRF_FAILED`; snapshot of all entries before and after the whole integration run; grants matrix in both directions; permission test of 6.2; static scan; ORM listener unit test | P7; REQ-AUDIT-05, 07.7, 07.8; NFR-AUD-03 |
| Components | Vitest | `AuditDetailsCell` text for all nine actions; filter form (Shift Manager list has no policy option; from after to message); empty, page-after-last and error states; no button in the table body | REQ-AUDIT-08, 10, 11 (display) |
| Journey | Playwright | One journey (below) | REQ-AUDIT-07 to 11, NFR-ACC-01 |

Playwright journey for SCR-25 (Chromium, seeded accounts, real clock):

1. Test setup through the API: the HR Admin updates the Scheduling Policy; the Shift Manager creates a future week with two slots, assigns, opens availability and publishes; an Employee offers a slot and a coworker claims it; the Shift Manager rejects it.
2. The Shift Manager opens `/staff/audit`: sees `SCHEDULE_PUBLISHED` and `HANDOFF_REJECTED` with Display Names, newest first; no policy entry; the Action list has no policy option.
3. With `page_size=1` in the URL, the keyboard moves to page 2; the filter `action=HANDOFF_REJECTED` shows one row.
4. The HR Admin logs in, sees `SCHEDULING_POLICY_UPDATED` with old and new values and filters by it.
5. A `From` date in the future shows the empty state; Reset restores the list.
6. The table body contains no button or link that edits or deletes. An Employee opening `/staff/audit` is sent to the Employee home route.

## Open Questions

None.
