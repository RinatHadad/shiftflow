# ADR-005: Holiday retrieval through MCP with a backend-owned cache

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 7); feature detail in `public-holidays`

## Context

Public holiday dates come from the Hebcal REST API (`i=on`). Scheduling must continue when the provider, the MCP server or the network fails (NFR-REL-01). The MCP server connects to PostgreSQL with a read-only user and must never change data (REQ-HOL-09). Provider data is untrusted (REQ-HOL-03.7). A provider call is limited to 5 seconds and the backend call to the MCP server to 8 seconds (`mcp-integration.md`).

## Decision

- `shift-holiday-ops-mcp` exposes the tool `get_public_holidays(start_date, end_date)`. It calls Hebcal with `httpx` (5-second limit, no retry) and returns the validated holidays. It does not write to the database.
- The backend client in `integrations/` calls the tool (8-second limit) and returns a validated Pydantic object to `services/`. `services/` stores the holidays and the retrieval outcome per calendar year in `public_holidays` and `holiday_retrievals` with the application database user.
- A retrieval attempt never runs inside a database transaction that holds locks. It runs after the schedule creation transaction has committed. A spanning week makes two attempts in parallel (one per calendar year), so that the response time stays below 9 seconds.
- Staleness (last attempt failed, or last success older than 30 days) is computed on read from `holiday_retrievals`. When no data exists for a year, the user sees a no-data warning.
- Only a date range and the fixed country setting leave the system.

## Alternatives considered

1. **Backend calls Hebcal directly.** One hop less. Rejected: `product.md` and `mcp-integration.md` make the MCP server the single holiday gateway, and the MCP tool also serves Kiro during development with identical results (REQ-HOL-10.9).
2. **MCP server writes the cache.** No data crosses back to the backend. Rejected: the MCP database user is read-only by team decision and by `security-policies.md`, so a defect in a tool could not change data.
3. **Browser fetches holidays.** No backend work. Rejected: holiday flags must exist for all roles, the cache must survive provider outages, and employee browsers would call an external service directly.
4. **Static holiday file in the repository.** Fully deterministic and offline. Rejected: it does not satisfy the requirement to retrieve and refresh from the provider, and it needs manual yearly updates.

## Consequences

- A failed retrieval keeps the old dates and marks the year stale; scheduling is never blocked.
- Tests stub both the MCP client and the Hebcal HTTP layer, so the suite runs offline (NFR-REL-02).
- Two tools in the same server (staffing gaps, rule violations) share the token and the read-only database boundary.
- Attribution of Hebcal data (CC BY 4.0) goes into `THIRD_PARTY_NOTICES.md`.

## Requirements involved

REQ-HOL-01 to REQ-HOL-11, REQ-SCHED-01.9, NFR-REL-01, NFR-REL-02, NFR-SEC-01.7, NFR-SEC-01.8, NFR-PRIV-03.4.
