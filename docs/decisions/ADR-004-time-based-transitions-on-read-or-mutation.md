# ADR-004: Time-based transitions on read or mutation

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 4.4 and 4.5)

## Context

A Weekly Schedule becomes `LOCKED` at its lock deadline and `COMPLETED` after the week and all shifts have ended. A Handoff Offer becomes `EXPIRED` when its Shift Slot starts. Each transition creates an Audit Log Entry with `actor: SYSTEM` and must be recorded once (REQ-SCHED-05.8, REQ-HANDOFF-15.6). `product.md` and `tech.md` forbid a background scheduler or polling.

## Decision

- The service layer evaluates a due transition before it processes any read or mutation that touches the affected object ("settle"). The current time comes from the injectable clock in `core/`; `domain/` receives `now` as an argument and returns which transition is due.
- Settling runs in its own short transaction that commits before the main request transaction starts. The row is locked with `FOR UPDATE` and the due check is repeated after the lock (double-checked), so concurrent readers record a transition once.
- Because settling commits separately, a transition stays recorded when the request that triggered it is then rejected (for example a claim of an offer that just expired returns `409` and the offer stays `EXPIRED`, REQ-HANDOFF-15.4).
- A partial unique index on the audit table (`SCHEDULE_PUBLISHED`, `SCHEDULE_LOCKED`, `SCHEDULE_COMPLETED`, `HANDOFF_EXPIRED` per entity) is a second guard against double recording.
- The MCP server evaluates the due state with the same `domain/` function and does not save it (REQ-HOL-09.6).

## Alternatives considered

1. **Background scheduler or `pg_cron`.** The state would always be current. Rejected: out of scope in `product.md` and `tech.md`, and a second moving part in Docker Compose.
2. **Derived state only (never stored).** Compute the state from time on every read and store nothing. Simple and no writes on `GET`. Rejected: the requirements demand a stored state change and an Audit Log Entry with `actor: SYSTEM`, and SQL queries and constraints would have to repeat the time logic.
3. **Settle inside the main request transaction.** One transaction per request. Rejected: a rejected request would roll back the transition and its audit entry, which contradicts REQ-HANDOFF-15.4 and REQ-SCHED-05.7.

## Consequences

- `GET` requests can write (a settle transaction). The application database user therefore needs write privileges for all requests, and read-only requests are not run on a read replica.
- Every endpoint that reads or changes a schedule or an offer calls the settle step first. A test iterates over the Route Inventory and checks this (NFR-REL-03.4).
- Tests use a fake clock and check the instants 1 second before, at and 1 second after each boundary (NFR-REL-03.3).

## Requirements involved

REQ-SCHED-05, REQ-SCHED-15.2, REQ-HANDOFF-15, REQ-HANDOFF-16, REQ-HANDOFF-20.5, REQ-HANDOFF-20.8, REQ-HOL-09.6, REQ-HOL-12.7, REQ-HOL-13.9, REQ-AUTH-03.6, REQ-AUTH-04.9, NFR-REL-03, NFR-AUD-02.3.
