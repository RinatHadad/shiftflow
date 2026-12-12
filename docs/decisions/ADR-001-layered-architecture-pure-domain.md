# ADR-001: Layered architecture with a pure domain layer

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 2)

## Context

Four scheduling rules (`R1_ROLE_MATCH` to `R4_WEEKLY_CAP`) must give identical results whether they run in the web API or in the `shift-holiday-ops-mcp` diagnostic tools (REQ-RULE-05.8, REQ-HOL-13.4). The rules depend on time arithmetic (midnight crossing, week boundaries, exact boundary values) that must be tested at the second (NFR-REL-03.3). A whole-schedule validation of 200 Shift Slots must finish in 2.0 seconds (NFR-PERF-01.1). `structure.md` already fixes the folder layout and the import direction.

## Decision

Use the layers of `structure.md` with these rules:

- `domain/` holds all scheduling rules, the lifecycle and handoff state logic, override comparison, holiday and hours arithmetic. It imports only the standard library and other `domain/` modules. It receives `now`, the business time zone, the Scheduling Policy and all shifts as plain arguments (frozen dataclasses). It never reads a clock, a database or a setting.
- `services/` loads data through `repositories/`, calls `domain/`, owns transactions and writes audit entries.
- `mcp_server/` calls the same `domain/` functions with data read through read-only repositories.
- Import direction is checked by an automated test that parses the imports of every module in `backend/app/` with the standard `ast` module.

## Alternatives considered

1. **Rules inside services (transaction scripts).** Fewer files and no mapping between ORM objects and domain values. Rejected: the MCP server would need a copy of the rules or would have to import services that write to the database, and unit tests would need a database session.
2. **Rules as PostgreSQL constraints, triggers or functions.** Strong guarantee for every writer. Rejected: rule violations must be reported as a complete list with measured values (REQ-RULE-05.4, REQ-RULE-06), not as the first failed constraint. Rules in the database are also harder to test at exact boundaries and break the team decision that policy is read per validation (REQ-RULE-05.9).
3. **Full ports-and-adapters for every dependency.** Maximum isolation. Rejected as more interfaces than a single-location application with one database needs. Only the two real seams are explicit: the clock protocol in `core/` and the holiday client in `integrations/`.

## Consequences

- Positive: one rule implementation; fast unit tests with no I/O; the MCP server and the API cannot diverge.
- Negative: services map ORM rows to domain dataclasses and back (a small, mechanical cost).
- A change to a rule is made in `domain/` only, and its tests are boundary tests built with the `shift-rule-boundary-builder` skill.

## Requirements involved

REQ-RULE-01 to REQ-RULE-06, REQ-HOL-12, REQ-HOL-13, REQ-SCHED-05, REQ-HANDOFF-15, NFR-REL-03.1, NFR-REL-03.2, NFR-PERF-01.
