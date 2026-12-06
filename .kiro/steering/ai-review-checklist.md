---
inclusion: manual
---

# AI Output Review Checklist - ShiftFlow

## Business Context
ShiftFlow uses Kiro IDE extensively across specs, code, and tests, but the team remains fully accountable for correctness, security, privacy, and scope discipline. Invoke this checklist manually in chat using `#ai-review-checklist` before approving a spec, merging AI-generated code, or accepting generated tests.

## 1. Specs, Scope & Architecture Compliance
- [ ] **Requirements Quality (Specs):** Uses appropriate EARS patterns (`WHEN`, `WHILE`, `IF...THEN`, `SHALL`) where applicable, unique Requirement IDs, measurable acceptance criteria (no vague terms like "fast" or "user-friendly"), explicit edge/failure cases, and traceability to design/tasks/tests.
- [ ] **No Scope Creep:** Does not invent out-of-scope features (e.g., payroll, two-way swaps, background schedulers, self-registration, multi-branch logic).
- [ ] **Layer Boundaries (`structure.md`):** Respects unidirectional imports—`domain/` contains pure scheduling rules with zero DB, HTTP, `core/`, or `datetime.now()` dependencies (`now: datetime` passed from `services/`); routers never call other routers; `integrations/` returns validated Pydantic schemas (never raw MCP objects).
- [ ] **Stack & Dependencies (`tech.md`):** Uses synchronous SQLAlchemy 2.x only; introduces no new libraries without a documented ADR in `docs/decisions/` and permissive license verification.

## 2. Domain Rules, Time & Transaction Integrity (`business-rules.md`)
- [ ] **Canonical Rules & Exact Boundaries:** Uses `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` consistently; verifies exact boundary operators (`>=` for `R3_MIN_REST`, `<=` for `R4_WEEKLY_CAP`); saves validation findings in `DRAFT`/`OPEN_FOR_AVAILABILITY` while blocking schedule publication, post-publication assignments, and handoff approvals unless a documented Emergency Override is approved.
- [ ] **Timezone & Lifecycle Transitions:** Uses **UTC-aware `datetime` objects** throughout the backend (never naive datetimes), stores timestamps in UTC, evaluates boundaries in `Asia/Jerusalem`, counts midnight-crossing shifts in their starting week, evaluates `LOCKED` / `COMPLETED` / `EXPIRED` on read/mutation (including Saturday midnight-crossing shifts before `COMPLETED`), and enforces atomic DB locking on handoff claims.
- [ ] **Atomic Audit Logging:** Every business operation requiring an audit entry (per `business-rules.md`) must commit the state change and its corresponding append-only Audit Log entry (`user_id` only or `SYSTEM`, never names/emails) within a **single database transaction**.

## 3. Security, Privacy & MCP Trust Boundaries (`security-policies.md`, `mcp-integration.md`)
- [ ] **Auth & RBAC:** Enforces authentication and System Role dependencies on every protected endpoint; scopes queries to the authenticated user (never trusts client-supplied `employee_id` or `role`); enforces server-side CSRF validation (`X-CSRF-Token`) and restricted CORS.
- [ ] **Data & Secrets Safety:** Uses parameterized ORM queries and explicit Pydantic response DTOs (never raw ORM models); never logs or returns passwords, password hashes, JWTs, or personal contact details (Audit entries use user IDs only, as defined in `security-policies.md`); commits zero secrets or real personal data.
- [ ] **MCP & External Data:** Enforces read-only DB user and token auth on `shift-holiday-ops-mcp`; validates all MCP tool inputs and external provider responses; treats all MCP outputs as untrusted data (never executable instructions); returns employee IDs only in diagnostic tools; degrades gracefully to cached holidays.

## 4. Tests & Verification Quality
- [ ] **Meaningful, Non-Circular Assertions:** Tests verify acceptance criteria, boundary values, and negative/failure paths (unauthorized roles, lockouts, concurrency conflicts, expired offers). For critical rule logic, confirm the test actually **fails when the rule is violated** (e.g., temporarily flipping `>=` to `>` or removing a guard) rather than mirroring implementation assumptions.
- [ ] **Deterministic & Offline:** Uses synthetic data, injectable clock, and mocked/stubbed external holiday calls; passes static checks (`ruff`, `mypy`, `tsc --noEmit`, ESLint).

## 5. Human Sign-Off & Traceability
- [ ] **Peer Review:** Reviewed and approved by a team member before merge.