---
inclusion: fileMatch
fileMatchPattern: [".kiro/specs/**/*.md"]
---

# Specification Conventions - ShiftFlow

## Business Context
ShiftFlow relies on Spec-Driven Development to translate operational scheduling workflows—weekly schedule lifecycles, canonical rule validation (`R1_ROLE_MATCH`–`R4_WEEKLY_CAP`), one-way shift handoffs, emergency overrides, RBAC, and immutable audit logging—into deterministic, testable implementations. Standardized requirement IDs and EARS syntax ensure every feature specification traces cleanly from requirements through design, tasks, and automated tests.

## Spec Directory & Scope Rules
- **Location:** Store every feature specification under `.kiro/specs/<kebab-case-feature-name>/` with three sequential files: `requirements.md`, `design.md`, and `tasks.md`.
- **Single Source of Truth:** Do not redefine or contradict domain invariants from `business-rules.md` or security rules from `security-policies.md`. Reference canonical rule codes (`R1_ROLE_MATCH`–`R4_WEEKLY_CAP`), lifecycle states (`DRAFT`, `OPEN_FOR_AVAILABILITY`, `PUBLISHED`, `LOCKED`, `COMPLETED`), and handoff states (`OPEN`, `CLAIMED`, `APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`) directly.
- **Explicit Boundaries:** Every `requirements.md` must include an **Out of Scope** section aligned with `product.md` (e.g., no two-way swaps, payroll, GPS attendance, external SMS/WhatsApp, or background schedulers).

### What Goes Where
| Content | Location |
| --- | --- |
| Product goals, user roles, and scope boundaries | `.kiro/steering/product.md` |
| Domain rules, lifecycle states, and policy defaults | `.kiro/steering/business-rules.md` |
| Architecture, technology stack, and security policies | Relevant `.kiro/steering/*.md` files |
| Feature behavior, acceptance criteria, screens, endpoints, and data changes | `.kiro/specs/<feature>/requirements.md` & `design.md` |
| Feature-specific implementation tasks and test checklists | `.kiro/specs/<feature>/tasks.md` |

## Requirement ID Convention
Every parent requirement and acceptance criterion must carry a unique, stable identifier used consistently across `requirements.md`, `design.md`, `tasks.md`, and test docstrings:

- **Functional Requirement (Parent):** `REQ-<DOMAIN>-<NN>` (2-digit zero-padded sequence per domain prefix, e.g., `REQ-HANDOFF-01`).
- **Non-Functional Requirement (Parent):** `NFR-<CATEGORY>-<NN>` (2-digit zero-padded sequence per NFR category, e.g., `NFR-CONC-01`).
- **Acceptance Criteria (Sub-Criteria):** A parent requirement may contain multiple testable acceptance criteria, each assigned a unique sub-ID: `REQ-<DOMAIN>-<NN>.<M>` or `NFR-<CATEGORY>-<NN>.<M>` (e.g., `REQ-HANDOFF-01.1`, `REQ-HANDOFF-01.2`).
- **Project-Wide Uniqueness & Stability:** Requirement IDs must be unique across the entire project within each domain/category prefix (never duplicated across different spec folders). Never renumber or reuse existing IDs when requirements are reordered, added, or deprecated.
- **Atomic Requirements:** Each parent requirement should describe one independently testable system behavior. Split requirements that combine unrelated behaviors.
- **Priority:** Every parent requirement must declare a priority (`Must` or `Should`) to distinguish essential MVP functionality from lower-priority enhancements. Individual acceptance criteria inherit their parent requirement's priority.

### Canonical Domain & NFR Prefixes
| Prefix | Scope |
| --- | --- |
| `AUTH` | Login, session cookies, CSRF validation, RBAC role guards, login lockout |
| `SCHED` | Weekly schedule creation, shift slots, availability window, staffing gaps, lifecycle transitions |
| `RULE` | Scheduling policy configuration, Job Role catalogue and employee qualifications, and `R1_ROLE_MATCH`–`R4_WEEKLY_CAP` validation |
| `HANDOFF` | One-way shift handoff offers, atomic claiming, manager approval/rejection, cancellation, expiration |
| `OVER` | Shift Manager emergency overrides and mandatory operational justifications |
| `HOL` | Public holiday retrieval, local PostgreSQL caching, and fallback via `shift-holiday-ops-mcp` |
| `REPORT` | Weekly working-hours and compliance summaries (including holiday-tagged shift totals) |
| `AUDIT` | Append-only audit log recording, querying, and lifecycle/system event trails |
| `NFR-SEC` | Authentication, authorization, CSRF protection, and security controls |
| `NFR-PRIV` | Employee PII isolation and data minimization |
| `NFR-CONC` | Atomic operations and concurrency safety |
| `NFR-REL` | Reliability, graceful degradation, and external dependency fallback |
| `NFR-AUD` | Audit completeness, immutability, and traceability |
| `NFR-PERF` | Measurable response-time targets for validation and key screens |
| `NFR-ACC` | Accessibility of the web UI (keyboard operation, labels) |

## Versioning
- Every `requirements.md`, `design.md`, and `tasks.md` starts with `Version: x.y` and a change log table (`Date | Change | Reason`).
- Once a spec file is approved and submitted, change it only by adding a change log line and raising the version; never silently rewrite approved requirements or reuse their IDs.
- Each submitted milestone is tagged in Git (`m-requirements`, `m-design`, `m-skill`, `m-beta`, `m-final`).

## EARS Notation & Acceptance Criteria Standards
Write functional requirements and behavioral acceptance criteria using **EARS (Easy Approach to Requirements Syntax)** with `THE ShiftFlow System SHALL`, covering the five basic patterns and complex combinations:

- **Ubiquitous:** `THE ShiftFlow System SHALL <behavior>.`
- **State-Driven:** `WHILE <state>, THE ShiftFlow System SHALL <behavior>.`
- **Event-Driven:** `WHEN <trigger>, THE ShiftFlow System SHALL <behavior>.`
- **Unwanted / Conditional:** `IF <unwanted condition or error>, THEN THE ShiftFlow System SHALL <behavior>.`
- **Optional Feature:** `WHERE <optional feature or condition applies>, THE ShiftFlow System SHALL <behavior>.`
- **Complex:** `WHILE <state>, WHEN <trigger>, THE ShiftFlow System SHALL <behavior>.`

### Quality Rules for Acceptance Criteria
1. **Observable & Measurable:** Specify exact HTTP status codes according to the API error conventions (e.g., `401`, `403`, `404`, `409`, `422`), state transitions, boundary operators (`>=`, `<=`), and audit log actions. Never use vague adjectives such as *"fast"*, *"user-friendly"*, *"intuitive"*, *"seamless"*, or *"secure"* without measurable criteria.
2. **Happy Path + Relevant Failure & Edge Cases:** Each feature requirement must define its expected behavior and include relevant failure, authorization, concurrency, and boundary cases where applicable (e.g., unauthorized System Role, mismatched Job Role, locked/completed schedule, midnight-crossing shift boundary, concurrent claim conflict, or external holiday provider outage).
3. **Rule Boundary Skill:** When writing acceptance criteria or test matrices for scheduling rules `R1_ROLE_MATCH`–`R4_WEEKLY_CAP`, invoke the `shift-rule-boundary-builder` skill so boundary values and negative cases follow one uniform structure.

## Concrete Examples (Preferred vs. Anti-Pattern)

### Preferred
```markdown
### REQ-HANDOFF-01: One-Way Shift Handoff Claiming
**Priority:** Must  
**User Story:** As an Employee, I want to claim an open shift handoff matching my Job Role so that I can pick up an available shift without conflicting with another coworker's claim.

#### Acceptance Criteria
- **REQ-HANDOFF-01.1 (Complex):** WHILE a Weekly Schedule is in `PUBLISHED` or `LOCKED` state and a Handoff Offer for a future Shift Slot is in `OPEN` state, WHEN an eligible coworker holding the required Job Role submits a claim request, THE ShiftFlow System SHALL atomically transition the Handoff Offer to `CLAIMED` and record the claiming Employee's user ID.
- **REQ-HANDOFF-01.2 (Unwanted / Concurrency):** IF two Employees submit claim requests for the same `OPEN` Handoff Offer concurrently, THEN THE ShiftFlow System SHALL commit only the first valid claim and reject the second request with HTTP `409`.
- **REQ-HANDOFF-01.3 (Unwanted / Authorization):** IF the offering Employee or an Employee lacking the Shift Slot's required Job Role attempts to claim the Handoff Offer, THEN THE ShiftFlow System SHALL reject the request with HTTP `403`.
```

### Anti-Pattern (Avoid)
```markdown
### Handoff Claiming
Employees should be able to quickly and safely claim open shifts if they are allowed to work them, and the system should handle errors nicely.
```
*(Why this is rejected: missing `REQ-*` IDs, no priority, no EARS keywords, vague terms "quickly/safely/nicely", omits `PUBLISHED`/`LOCKED` precondition, and defines no HTTP status codes for concurrency or authorization failures.)*

## Design & Tasks Traceability Conventions
- **`design.md`:**
  - Map every component to the exact layer boundaries in `structure.md` (`api/`, `services/`, `domain/`, `repositories/`, `integrations/`).
  - Include a Mermaid sequence diagram for the main flow when the feature involves interactions across multiple components or actors (such as handoff claiming/approval, authentication, or MCP holiday retrieval).
  - Define request/response Pydantic DTOs, database constraints/indexes, error responses, and architectural trade-offs.
  - Explicitly list the `REQ-*` and `NFR-*` IDs satisfied by each component and API endpoint.
- **`tasks.md`:**
  - Structure implementation as numbered, discrete, independently verifiable checklist items (`- [ ] 1.1 ...`) with explicit task dependencies noted where required.
  - End every task with a traceability tag: `_Requirements: REQ-HANDOFF-01.1, REQ-HANDOFF-01.2_` (or `_Requirements: N/A (scaffolding)_` for pure setup).
  - Include explicit tasks for unit tests (pure `domain/` logic), integration tests (API + PostgreSQL + RBAC + audit transactions), and negative/boundary tests.
  - **Definition of Done:** A task is complete only when its implementation and all associated unit/integration tests pass.