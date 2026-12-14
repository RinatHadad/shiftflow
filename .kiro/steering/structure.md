---
inclusion: always
---

# Project Structure - ShiftFlow

## Business Context
ShiftFlow enforces weekly scheduling rules, one-way shift handoffs, and audit logging across two entry points: the web application and the custom MCP server (`shift-holiday-ops-mcp`). The repository isolates pure scheduling logic from HTTP, database, and UI layers so rules are implemented once, shared safely, and tested deterministically.

## Repository Layout
```text
shiftflow/
├── .kiro/
│   ├── steering/                 # Project-wide persistent context and standards
│   ├── specs/                    # Feature-specific requirements.md, design.md, tasks.md
│   ├── skills/                   # Reusable project skills (shift-rule-boundary-builder/)
│   ├── hooks/                    # Event-driven Kiro automation hooks
│   └── settings/                 # Workspace config (e.g., mcp.json.example — no secrets)
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI routers: HTTP handling and response mapping only
│   │   ├── services/             # Use-case orchestration, transactions, and audit logging
│   │   ├── domain/               # Pure scheduling rules and value objects (no I/O or clock)
│   │   ├── repositories/         # Data access and SQLAlchemy queries
│   │   ├── models/               # SQLAlchemy ORM table definitions
│   │   ├── schemas/              # Pydantic request/response DTOs
│   │   ├── integrations/         # External clients, including the runtime MCP client
│   │   ├── mcp_server/           # Custom shift-holiday-ops-mcp server (separate process)
│   │   ├── core/                 # Settings, DB session, JWT/RBAC security, injectable clock
│   │   └── main.py               # Backend entry point
│   ├── alembic/                  # Versioned database migrations
│   ├── seeds/                    # Synthetic initial and demo data
│   └── tests/
│       ├── unit/                 # Isolated domain, service, and boundary-value tests
│       └── integration/          # API, service, repository, and DB integration tests
├── frontend/
│   ├── src/
│   │   ├── pages/                # Route-level views per user role
│   │   ├── components/           # Reusable presentational UI components
│   │   ├── api/                  # Typed HTTP client functions
│   │   ├── hooks/                # Custom React hooks and data-fetching logic
│   │   ├── types/                # TypeScript types corresponding to backend API contracts
│   │   └── lib/                  # Date/time formatting and frontend utilities
│   ├── tests/                    # Frontend unit and component tests
│   └── e2e/                      # End-to-end user-journey tests
├── docs/
│   ├── steering-overview.md      # Steering map and inclusion-mode rationale
│   ├── requirements-overview.md  # Index of feature specs and requirement traceability
│   ├── prompts/                  # Key prompts used with Kiro, per milestone
│   ├── diagrams/                 # Editable UML sources (.puml/.mmd) and rendered PNG/SVG
│   ├── decisions/                # Architecture Decision Records (ADRs)
│   ├── verification/             # Verification Records per milestone tag (e.g. m-beta.md)
│   └── ai-review-log.md          # Record of reviewed AI proposals and corrections
├── .github/workflows/            # CI (GitHub Actions): lint, type checks, tests, secret scan on every pull request
├── docker-compose.yml            # Local orchestration of application services
├── .env.example                  # Required environment variable names (no real secrets)
├── .gitignore
├── THIRD_PARTY_NOTICES.md
└── README.md                     # Setup and reproducible execution instructions
```

## Architectural Decisions & Layer Boundaries

1. **Unidirectional Backend Imports & Cross-Feature Communication**
   - `api/` → `services/`, `schemas/`, `core/`
   - `services/` → `domain/`, `repositories/`, `integrations/`, `models/`, `schemas/`, `core/`
   - `repositories/` → `models/`, `core/`
   - `integrations/` → `schemas/`, `core/`
   - `mcp_server/` → `domain/`, `repositories/` (read-only), `schemas/`, `core/`
   - `domain/` → other `domain/` modules and standard library **only**
   - Routers must not call other routers directly; cross-feature operations coordinate exclusively through `services/`, while shared rules remain in `domain/`.
   - Never place scheduling rule logic in `api/`, `services/`, or `models/`.

2. **Pure Domain Layer as Single Source of Truth**
   - All rule validation (job role matching, overlaps, minimum rest, weekly hour cap) lives exclusively in `backend/app/domain/`.
   - No database, HTTP, external API, or direct `datetime.now()` calls inside `domain/`; pass an explicit `now: datetime` value (or a clock protocol defined in `domain/`) from `services/`, backed by the injectable clock in `core/`.
   - Both `services/` and `mcp_server/` invoke the same domain engine without duplicating rules.

3. **MCP Client vs. Server Separation**
   - `integrations/` holds the backend's runtime MCP client (public holiday retrieval) as a thin adapter returning validated Pydantic schemas (never raw MCP objects) to `services/`.
   - `mcp_server/` runs as an isolated process exposing read-only, input-validated tools; its read-only database access is enforced at the database user and connection level, not solely by code convention.

4. **Thin Frontend Client**
   - `frontend/` handles rendering and UI state only.
   - The backend is authoritative for authentication, RBAC, rule enforcement, handoff concurrency locking, and audit logging.

5. **Steering vs. Specs Separation**
   - `.kiro/steering/` holds cross-cutting, persistent standards only; never include feature user stories or task lists here.
   - `.kiro/specs/<feature-name>/` holds feature-specific `requirements.md`, `design.md`, and `tasks.md`.

## API Error Conventions
All REST API endpoints normalize errors (via centralized FastAPI exception handlers for both `HTTPException` and `RequestValidationError`) into a consistent JSON payload (`{"detail": {"code": "<ERROR_CODE>", "message": "<human-readable message>"}}`) using standard HTTP status codes:
- `401 Unauthorized`: Missing, invalid, or expired authentication session cookie.
- `403 Forbidden`: Authenticated user lacks the required System Role or resource ownership, the resource lies outside the user's visibility scope (for example a handoff offer for a Job Role the Employee does not hold), or the request has a missing or invalid `X-CSRF-Token`.
- `404 Not Found`: Target resource does not exist.
- `409 Conflict`: Resource state or concurrency conflict (e.g., editing a `LOCKED`/`COMPLETED` schedule, claiming an already-claimed handoff offer, or duplicate unique key).
- `422 Unprocessable Entity`: Request schema validation failure or scheduling rule violation (`R1_ROLE_MATCH`–`R4_WEEKLY_CAP`) without an approved Emergency Override.

**Common error codes:** `INVALID_CREDENTIALS` (failed login, `401`), `UNAUTHENTICATED` (missing, invalid or expired session, `401`), `CSRF_FAILED` (missing or invalid `X-CSRF-Token`, `403`), `FORBIDDEN` (System Role or visibility scope, `403`), `NOT_FOUND` (`404`), `METHOD_NOT_ALLOWED` (operation not offered on that resource, `405`), `CONFLICT` (state or concurrency, `409`), `VALIDATION_ERROR` (request schema, `422`), `INTERNAL_ERROR` (unexpected server failure, `500`, no internal details), `RULE_VIOLATION` and `OVERRIDE_MISMATCH` (below).

**Check order:** When a request fails more than one check, the first failing check in this order sets the response: `401` → `403` (System Role or CSRF) → `404` → `403` (visibility scope) → `409` → `422`.

**Rule violation details:** When a request is blocked by scheduling rules (`422`, code `RULE_VIOLATION`), or an Emergency Override no longer matches the current violations (`409`, code `OVERRIDE_MISMATCH`), `detail` also carries a `violations` list so the UI can show each problem:
```json
{"detail": {"code": "RULE_VIOLATION", "message": "Publishing breaks 1 scheduling rule.",
  "violations": [{"rule_code": "R3_MIN_REST", "employee_id": "<uuid>", "shift_slot_ids": ["<uuid>", "<uuid>"],
                  "measured_hours": 7.5, "limit_hours": 8}]}}
```
`measured_hours` and `limit_hours` are present for `R3_MIN_REST` and `R4_WEEKLY_CAP` only. Values are rounded to 2 decimal places. For `R4_WEEKLY_CAP`, `shift_slot_ids` lists all of the Employee's Shift Slots counted in that Weekly Schedule.

## Naming Conventions

| Artifact | Convention | Example |
| --- | --- | --- |
| Python modules, functions, variables | `snake_case` | `rule_validator.py`, `check_min_rest()` |
| Python classes, Enums & Pydantic DTOs | `PascalCase` | `SystemRole`, `HandoffOfferCreate` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_MIN_REST_HOURS` |
| Enum members | `UPPER_SNAKE_CASE` | `OPEN_FOR_AVAILABILITY` |
| Rule codes | Defined in `business-rules.md` | `R3_MIN_REST` |
| Database tables | Plural `snake_case` | `shift_slots`, `handoff_offers` |
| API paths | Plural nouns, `kebab-case` | `/api/v1/weekly-schedules/{id}` |
| React components & files | `PascalCase.tsx` | `ShiftCard.tsx` |
| React hooks | `use` prefix + `camelCase` | `useWeeklySchedule()` |
| TypeScript utilities | `camelCase.ts` | `formatShiftTime.ts` |
| Steering & docs files | `kebab-case.md` | `business-rules.md` |
| Feature spec directories | `kebab-case` | `.kiro/specs/shift-handoffs/` |
| UML diagram sources | `kebab-case.puml` or `.mmd` | `use-case.puml` |


## Deployment Diagram

Source: #[[file:docs/diagrams/deployment.puml]]

![deployment Diagram](../../docs/diagrams/deployment.png)

