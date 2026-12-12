# ADR-002: Concurrency with row locks and partial unique indexes

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 4)

## Context

Several operations can be submitted at the same time for the same row: claims on one Handoff Offer, assignment changes on one Shift Slot, an Emergency Override and another change, two creations of the same Work Week. Exactly one request must win and every other must get HTTP `409` with the code `CONFLICT`, never `500` (NFR-CONC-01.1, NFR-CONC-01.5). The result must hold with more than one backend Worker Process (NFR-CONC-02.1). `tech.md` requires database-enforced concurrency and forbids in-memory locks.

## Decision

1. **Row locks.** Every operation that changes a contested row first locks it inside its transaction. The Shift Slot or Handoff Offer that the request wants to change is locked with `SELECT ... FOR UPDATE NOWAIT`: if another transaction holds it, the request fails at once with `409 CONFLICT` instead of waiting and then running after the winner. Guard rows use waiting locks (`FOR UPDATE` on `weekly_schedules`, `FOR NO KEY UPDATE` on `users` and `job_roles`, `FOR SHARE` for the `weekly_schedules` row of operations that must not overlap a lifecycle change). After taking the lock the service re-reads the row and checks its state again ("lock, then verify"). The full table of lock modes is in platform design section 4.2.
2. **Lock hierarchy.** Locks are always taken in this order: `weekly_schedules`, `job_roles`, `users`, `shift_slots`, `handoff_offers`; rows of one table in ascending `id` order. `scheduling_policy` and `holiday_retrievals` are leaf locks. This prevents deadlocks.
3. **Partial unique indexes** state the "at most one" rules in the schema: one Weekly Schedule per Work Week, at most one active Handoff Offer per Shift Slot, one Availability Submission per Employee and Shift Slot. A unique violation is mapped to `409 CONFLICT` by constraint name.
4. **Safety net.** `lock_timeout` is set per transaction. A lock timeout (`55P03`), a deadlock (`40P01`) or a serialization failure (`40001`) is mapped to `409 CONFLICT`.
5. No optimistic version columns and no in-memory locks, sets or counters. A static test checks `api/`, `services/` and `repositories/` for standard-library lock objects (NFR-CONC-02.3).

## Alternatives considered

1. **Optimistic version columns** (compare-and-swap on a `version` field). No waiting, simple to reason about per row. Rejected by the team: losers must be detected after doing the validation work, an override must re-validate and save as one step (REQ-OVER-14), and every table would need a version column and retry code.
2. **`SERIALIZABLE` isolation with automatic retry.** Correct without explicit locks. Rejected: retry loops make response times unpredictable under the 9-second limit of NFR-REL-01.2, serialization failures would surface for unrelated requests, and the lock order is hidden from reviewers.
3. **In-process locks or a single worker.** Easy. Forbidden by `tech.md` and NFR-CONC-02.3, and wrong with more than one Worker Process.
4. **PostgreSQL advisory locks.** Flexible and not tied to a row. Rejected: the contested object is always a row, so a row lock expresses the same thing and is visible in the schema and in `pg_locks` without a second naming scheme.

## Consequences

- A second request for the same contested row gets `409` at once (`NOWAIT`). Requests that meet on a guard row wait for at most the lock timeout; the later one then reads the committed state and fails its state check with `409`.
- A double click or two managers acting on the same row in the same moment get a `409`; the UI disables a button while its request is pending (platform design, risk R-01).
- Every new operation must state its locks in its feature design and follow the hierarchy.
- Integration tests start 10 requests from a barrier, 20 repetitions, against a real PostgreSQL database (NFR-CONC-01).

## Requirements involved

REQ-HANDOFF-03.2, REQ-HANDOFF-05.2, REQ-HANDOFF-22, REQ-SCHED-01.3, REQ-SCHED-09.13, REQ-SCHED-05.8, REQ-OVER-14, REQ-AUDIT-03.3, NFR-CONC-01, NFR-CONC-02.
