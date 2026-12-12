# ADR-006: Audit immutability through same-transaction writes and database privileges

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, sections 4 and 5.6); feature detail in `audit-log`

## Context

An Audit Log Entry must exist if and only if the change it records exists (REQ-AUDIT-03, REQ-AUDIT-04, NFR-AUD-02). Entries must never be changed or deleted, even if application code is wrong (`security-policies.md`, "Audit Log Database Protection", NFR-AUD-03.4).

## Decision

- The service layer writes the entry with the same SQLAlchemy session and transaction as the change. If the insert fails, the whole transaction rolls back and the client gets `500 INTERNAL_ERROR`. If the change fails, no entry exists.
- Three database roles exist: an owner role that runs migrations, the application role, and the read-only MCP role. The application role gets `SELECT` and `INSERT` on `audit_log_entries` and no `UPDATE`, `DELETE` or `TRUNCATE`. The application role is not a superuser and does not own the table. The MCP role gets no privilege on the table.
- `repositories/` has no update or delete method for the audit table, and the API offers no route for it besides a `405` stub (REQ-AUDIT-05).
- Entry details contain user IDs only, validated by a Pydantic model per action (no free-form dictionary from callers).

## Alternatives considered

1. **Database triggers that raise on `UPDATE` and `DELETE`.** Works for any writer. Rejected as the main control: the table owner or a superuser can drop or disable a trigger, while a missing privilege cannot be bypassed by the application role. A trigger can be added later as defense in depth.
2. **Outbox or asynchronous audit writer.** Decouples the request from the audit write. Rejected: the entry and the change could diverge after a crash, which breaks "saved together".
3. **Hash-chained or externally signed log.** Detects tampering by the table owner. Rejected: not required by any requirement and out of proportion for a single-location prototype.
4. **Application-level convention only (no revoke).** Rejected: explicitly forbidden by `security-policies.md`.

## Consequences

- The database must be bootstrapped with a separate owner role, so the Docker `POSTGRES_USER` is not the application user. This needs the variables listed in section 9 of the design (missing in the current `.env.example`).
- Every audited use case is covered by a fault-injection test that makes the audit insert fail and a second one that makes the change fail (NFR-AUD-02).
- A test connects as the application role and checks that `UPDATE` and `DELETE` on an existing entry fail with a permission error (NFR-AUD-03.4).
- Audit rows reference users with a foreign key; users are never deleted (soft deactivation only).

## Requirements involved

REQ-AUDIT-03, REQ-AUDIT-04, REQ-AUDIT-05, REQ-AUDIT-06, REQ-SCHED-10.6, REQ-SCHED-15.5, REQ-HANDOFF-20.12, REQ-OVER-10, NFR-AUD-01 to NFR-AUD-03.
