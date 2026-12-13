---
inclusion: auto
name: security-policies
description: Authentication, RBAC authorization, CSRF/CORS, employee privacy, untrusted input validation, and legal boundaries for ShiftFlow. Use when creating or modifying auth flows, API endpoints, database queries, schemas, logging, audit visibility, or external integrations.
---

# Security, Privacy & Compliance Policies - ShiftFlow

## Business Context
ShiftFlow manages weekly schedules, shift handoffs, and audit records for a single business location. Strict access control and employee privacy by design are core product values: Employees must never view coworkers' personal contact details or working-hour histories, and all operational actions must remain accountable without leaking PII or secrets.

## Authentication, Sessions & Transport Security
- **Account Provisioning Scope:** No self-registration or self-service password reset. Accounts are provisioned via synthetic seed data (`backend/seeds/`). *(If HR Admin user management is later enabled, it is limited to account creation and soft deactivation—no self-service password reset.)*
- **Password Hashing:** Hash all passwords with `argon2-cffi` (Argon2id defaults). Never store plaintext passwords, and never log or return passwords or password hashes.
- **Session Transport:** Issue signed JWTs via `PyJWT` (environment-provided secret, **60-minute default expiry**, configurable via env—single source of truth) stored in cookies with `HttpOnly`, `SameSite=Lax`, and `Secure` (enabled over HTTPS; configurable via env for local HTTP development). Session expiry is fixed from login (no sliding renewal); a token is expired from its expiry time onward.
- **Account State per Request:** The session token identifies the User only. On every authenticated request the backend reads the User's current `is_active` flag and System Role: a deactivated User gets `401`, and a System Role change applies to the next request.
- **CSRF Protection:** Generate a cryptographically random CSRF token on login and validate the `X-CSRF-Token` header server-side against the expected session-bound/cookie token on all state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **CORS:** Allow cross-origin requests strictly from the configured frontend origin(s) in environment settings; never use wildcard `*` with credentials.
- **Brute-Force Lockout:** Lock an account for **15 minutes** after **5 failed login attempts within 15 minutes**, evaluated using the injectable clock from `core/`. The 15-minute window is sliding (only failures in the last 15 minutes count). Login attempts made while the account is locked do not count as failures and do not extend the lock. A successful login resets the failure count.
- **Generic Auth Errors:** Return generic failure messages (e.g., `"Invalid credentials"`) without revealing whether an account exists or is locked.

## Authorization (RBAC) & Visibility Matrix
Every backend endpoint (except login and health check) must enforce authentication and System Role checks via FastAPI dependencies in `backend/app/core/`. Never rely on frontend guards alone. Every human user holds **exactly one System Role**.

| Resource / Action | Employee | Shift Manager | HR Admin |
| --- | --- | --- | --- |
| View `DRAFT` schedules | Forbidden | Allowed | Read-only |
| Submit availability (`OPEN_FOR_AVAILABILITY`) | Own only | Forbidden | Forbidden |
| View Availability Submissions | Own marks only | All team members | Read-only (all team members) |
| View Staffing Gaps & validation findings | Forbidden | Allowed | Read-only |
| Refresh public holidays & see holiday staleness warnings | Forbidden (sees holiday flags only) | Allowed | Read-only (sees warnings, no refresh) |
| View assigned shifts & weekly hours | **Own only** | All team members | All team members |
| View own Job Roles (Qualifications) | **Own only** | All team members | All team members |
| Create/publish schedules & manage assignments | Forbidden | Allowed | Forbidden |
| Offer own future shift / cancel before approval | **Own assigned shift only** | Forbidden | Forbidden |
| View & claim `OPEN` handoff offers | **Matching Job Role only** (never own offer) | View all (no claiming) | Read-only |
| Approve / reject handoffs & Emergency Overrides | **Forbidden** (never self-approve) | Allowed | Forbidden |
| Manage Job Roles & Scheduling Policy | Forbidden | Read-only (Job Role catalogue and Scheduling Policy) | Allowed |
| View Audit Log & compliance summaries | Forbidden | Operational scope: all entries except scheduling policy updates | Full read-only |

- **Object-Level Authorization:** Always scope queries to the authenticated user's `id`, `system_role`, and qualified `job_roles` on the backend. Never trust client-supplied user IDs or roles.
- **MCP Database Boundary:** `shift-holiday-ops-mcp` connects to PostgreSQL via a dedicated **read-only database user** (`SELECT`-only on non-PII scheduling tables)—never the read/write app user and never password hashes.

## Validation, Untrusted Data & Secure Coding
- **Strict Boundary Validation:** Validate all API payloads, query/path parameters, and responses using strict Pydantic v2 DTOs. Never return raw SQLAlchemy ORM models.
- **Untrusted External & MCP Output:** Treat all data returned from `shift-holiday-ops-mcp` and the external public holiday provider as **untrusted input**; validate types, date formats, and bounds via Pydantic schemas before persistence or display.
- **Injection & Error Safety:** Use parameterized SQLAlchemy 2.x ORM queries exclusively (no string-interpolated SQL). Never expose stack traces, SQL errors, or internal paths in HTTP responses.
- **Secrets Hygiene:** Never commit `.env`, signing keys, credentials, or real tokens into source code, steering files, or `.kiro/settings/`. Document placeholders in `.env.example` only.
- **Human Review for AI-Generated Code:** All AI-generated code must be reviewed by a team member before merge, with mandatory security verification for changes touching authentication, RBAC, CSRF/CORS, or database queries (full workflow in `ai-review-checklist.md`).

### Example: Preferred Pattern vs. Anti-Pattern

**Preferred** — enforce role via dependency, scope query to authenticated user, return minimal DTO:
```python
@router.get("/handoff-offers/open", response_model=list[OpenHandoffOfferRead])
def list_open_handoffs(
    actor: User = Depends(require_role(SystemRole.EMPLOYEE)),
    service: HandoffService = Depends(get_handoff_service),
) -> list[OpenHandoffOfferRead]:
    return service.list_eligible_open_offers(employee_id=actor.id)
```

**Avoid** — trusting client-supplied IDs or returning raw ORM models that leak coworker PII:
```python
@router.get("/handoff-offers/open")
def list_open_handoffs(employee_id: UUID, db: Session = Depends(get_db)):
    return db.query(HandoffOffer).all()
```

## Privacy, Data Retention & Legal Boundaries
- **Data Minimization:** Store only fields required for scheduling and auth (name, work email/identifier, password hash, System Role, Job Roles). Do not store payroll/bank details, national IDs, personal phone numbers, or GPS data.
- **PII Boundaries:**
  - Store **user IDs only** (never names or email addresses) in Audit Log entries. Audit views may resolve IDs to display names at read time for Shift Managers and HR Admins only. Free text that a Shift Manager types (a handoff rejection reason, an override justification) is stored as typed; the UI shows the hint "Do not write names or contact details." under these inputs.
  - Open Handoff Offers shown to coworkers carry Shift Slot details only, never the offering Employee's identity. Once an offer is claimed, the offering Employee and the Claimant see each other's display name; Shift Managers and HR Admins see both.
  - Never write passwords, JWTs, or personal contact details to application logs, error messages, or outbound external requests.
  - Outbound holiday requests send date ranges and country/region parameters only—zero employee data leaves ShiftFlow.
- **Synthetic Data Only:** Use synthetic seed and test data exclusively across development, testing, and live demonstrations.
- **In-App Privacy Notice:** Display a clear notice in the UI informing Employees what operational data Shift Managers and HR Admins can view and which actions are recorded in the immutable Audit Log.
- **Data Retention & Soft Deactivation:** `COMPLETED` schedules and immutable Audit Log entries are retained per the business's internal retention policy. Never physically delete user records referenced by historical schedules or Audit Log entries; use soft deactivation (`is_active = false`) so `user_id` remains resolvable.
- **Audit Log Database Protection:** The application's database user has no `UPDATE` or `DELETE` privilege on the Audit Log table, so entries stay immutable even if application code is wrong.
- **Explicit Non-Legal Compliance Boundary:** ShiftFlow is an academic prototype implementing internal business scheduling policies and privacy-by-design practices. It does **not** constitute legal advice and does **not** guarantee statutory compliance with the **Israeli Hours of Work and Rest Law**, the **Israeli Privacy Protection Law**, GDPR, or any other labor or privacy statute.