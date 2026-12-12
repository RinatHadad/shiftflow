# ADR-009: Time zone database through the `tzdata` package

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, sections 4.4 and 12, risk R-09); required by the change control of `tech.md` ("Dependency & Licensing Policy")

## Context

All business times are evaluated in the Business Time Zone `Asia/Jerusalem` (`BUSINESS_TIMEZONE`): the lock deadline, the end of a Work Week, past Shift Slots, the minimum rest of R3 and the weekly cap of R4. The backend and the MCP server use the standard library `zoneinfo`. `zoneinfo` reads the time zone database of the operating system. Windows has no such database, and minimal container images may not have one either. Without it `ZoneInfo("Asia/Jerusalem")` raises `ZoneInfoNotFoundError`, so unit tests run with `pytest` on the team's Windows laptops would fail, and a container built from a smaller base image could fail at the first time calculation (platform design, risk R-09). `tech.md` allows a new dependency only after a team decision recorded in `docs/decisions/`.

## Decision

1. Add the Python package `tzdata` (the IANA time zone database published by the Python core developers, license Apache-2.0) as a runtime dependency of the backend and of `shift-holiday-ops-mcp`, through `uv` and the committed `uv.lock`.
2. `zoneinfo` uses the system database when there is one and falls back to `tzdata` otherwise, so code does not change: every time zone is still created with `ZoneInfo(settings.BUSINESS_TIMEZONE)`.
3. At startup the backend and the MCP server load the Business Time Zone once. If it cannot be loaded, the start stops with a clear message (no silent fallback to UTC).
4. `tzdata` is listed in `THIRD_PARTY_NOTICES.md`.

## Alternatives considered

1. **Run tests only inside Docker.** No new dependency, because the Linux image has a system database. Rejected: every team member would need Docker for each `pytest` run, which slows the test cycle, and the code would still fail outside the image.
2. **`pytz` or `dateutil.tz`.** Older time zone libraries. Rejected: they are a larger change than `tzdata`, `pytz` uses a different API (`localize`) that is easy to misuse, and `zoneinfo` is the standard library choice for Python 3.12.
3. **Fixed UTC offset (+02:00 or +03:00).** No dependency. Rejected: Israel has daylight saving time, so a fixed offset gives wrong lock deadlines, rest periods and week ends for half the year.
4. **Install the database in the operating system** (for example `apt install tzdata` in the Dockerfile). Works in containers. Rejected as the only measure: it does not help Windows laptops; it may still be done in the Dockerfile.

## Consequences

- Time calculations give the same result on Windows, macOS, Linux and in Docker, so unit tests are deterministic on every team laptop (NFR-REL-02).
- One more pinned package; `pip-audit` covers it before each milestone.
- When Israel changes its daylight saving rules, `tzdata` must be updated (a version bump in `uv.lock`).

## Requirements involved

NFR-REL-02 (tests pass offline on any team machine), NFR-REL-04 (one-command start), and every requirement that evaluates time in the Business Time Zone, for example REQ-SCHED-05 (lock and completion), REQ-HANDOFF-15 (expiry) and the rules R3 and R4 of `rule-engine`.
