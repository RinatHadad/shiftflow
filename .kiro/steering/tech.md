---
inclusion: always
---

# Technology Stack & Technical Constraints - ShiftFlow

## Business Context
ShiftFlow is a single-location weekly shift scheduling and handoff web application with a companion MCP server (`shift-holiday-ops-mcp`). The stack prioritizes deterministic rule evaluation, transactional concurrency safety for shift handoffs, and reproducible one-command local execution for review and live demonstration.

## Core Stack
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x (**synchronous ORM only**), Alembic (migrations), Pydantic v2.
- **Database:** PostgreSQL 16 (separate application and read-only MCP database users).
- **Frontend:** React 18+, TypeScript (`strict: true`), Vite, React Router (client-side navigation), TanStack Query (server state).
- **Authentication & Cryptography:** `argon2-cffi` for password hashing and `PyJWT` for signed JWTs stored in `httpOnly` cookies (detailed auth, RBAC, and lockout rules live in `security-policies.md`).
- **MCP Server & External HTTP:** Official MCP Python SDK (`mcp`, `FastMCP`) and `httpx` with explicit timeouts for external API requests.
- **Orchestration & Local Runtime:** Docker Compose running four services (`frontend`, `backend`, `db`, `mcp`) for reproducible one-command startup (execution commands live in `README.md`).

## Technical Constraints & Engineering Principles
- **Synchronous Backend Only:** Use synchronous SQLAlchemy sessions and FastAPI endpoints consistently. Do not mix `async` DB sessions with sync ORM calls.
- **No Background Scheduler:** Evaluate time-dependent state transitions (such as `LOCKED`, `COMPLETED`, and any other time-based transitions defined in `business-rules.md`) on read or mutation. `services/` obtains the current time from the injectable clock in `core/` and passes an explicit `now: datetime` value to `domain/`, keeping `domain/` free of `core/` or system-clock dependencies.
- **Database-Enforced Concurrency:** Prevent duplicate shift handoff claims inside PostgreSQL transactions (e.g., row-level `SELECT ... FOR UPDATE` or conditional atomic updates), never via in-memory locks.
- **Deterministic External Fallback:** `shift-holiday-ops-mcp` retrieves public holiday dates via `httpx` from the Hebcal REST API (`i=on`) and returns them to the backend; the backend validates and caches them in PostgreSQL with the application database user (the MCP server never writes). Scheduling flows must fall back cleanly to cached data when the external provider is unavailable.
- **Zero Secrets in Codebase:** Load all runtime configuration and credentials from environment variables documented in `.env.example`; never commit secrets, API keys, or real PII.

## Testing, Linting & Quality Standards
- **Backend Tests:** `pytest` for isolated unit/boundary tests (`domain/`, `services/`) and integration tests against a dedicated test PostgreSQL database.
- **Frontend Tests:** `vitest` + React Testing Library for unit/component tests; Playwright for core end-to-end user journeys.
- **Test Discipline:** Tests must be deterministic, use synthetic data from `backend/seeds/` or test factories, and mock/stub external holiday calls so the suite passes offline.
- **Static Checks & Formatting:** `ruff` and `mypy` (Python); `tsc --noEmit`, ESLint, and Prettier (TypeScript).

## UI / UX Conventions
- **Language & Direction:** English-only interface, left-to-right (LTR).
- **Clarity Over Visual Complexity:** Role-focused views (Employee, Shift Manager, HR Admin) using semantic HTML, clear validation feedback, and keyboard-accessible controls.
- **Client Validation Boundary:** Frontend form validation improves usability only; never rely on the UI for rule enforcement or access control.

## Dependency & Licensing Policy
- **Change Control:** Do not introduce new technologies or dependencies without a team decision documented in `docs/decisions/`. Prefer existing dependencies or the standard library when sufficient.
- **Reproducible Packaging:** Use `uv` with a committed `uv.lock` for Python dependencies, and `npm` with a committed `package-lock.json` for frontend dependencies.
- **Approved Licenses & Attribution:** Prefer actively maintained packages under permissive licenses (MIT, Apache-2.0, BSD, ISC); do not introduce copyleft licenses without explicit team approval. Document third-party licenses and external data attributions (including Hebcal REST API under **CC BY 4.0**) in `THIRD_PARTY_NOTICES.md`.
- **Security Audits:** Run `pip-audit` and `npm audit --audit-level=high` before major milestones.

## Kiro Integrations (Technical Overview)
- **`shift-holiday-ops-mcp`:** Standalone Python HTTP MCP service in Docker Compose exposing read-only, input-validated tools for runtime holiday lookups (backend client) and dev/test schedule checks (Kiro IDE). Detailed contracts live in `mcp-integration.md`.
- **`shift-rule-boundary-builder`:** Custom Kiro Skill under `.kiro/skills/` generating standardized boundary-value cases, negative tests, and EARS acceptance criteria for scheduling rules.