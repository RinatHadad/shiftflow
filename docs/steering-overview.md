# Steering Suite Overview — ShiftFlow

## Purpose
This document maps ShiftFlow's Kiro steering architecture (`.kiro/steering/`), explains the rationale behind each file's **inclusion mode**, and documents how cross-cutting steering context remains separated from feature specifications (`.kiro/specs/`) while linking to the project's UML diagrams (`docs/diagrams/`).

## Steering Files & Inclusion Mode Rationale
ShiftFlow uses a focused **8-file steering suite** covering all four Kiro inclusion modes (`always`, `auto`, `fileMatch`, `manual`). Keeping the suite lean prevents context-window bloat, avoids contradictory or duplicated rules, and ensures Kiro receives specialized policies only when relevant.

| File (`.kiro/steering/`) | Inclusion Mode | Trigger / Scope | Primary Responsibility | Why This Inclusion Mode |
| --- | --- | --- | --- | --- |
| `product.md` | `always` | Loaded in every session | Product purpose, user roles, glossary (`System Role` vs. `Job Role`), in-scope/out-of-scope boundaries, and link to the Use Case diagram. | Every spec, endpoint, and test depends on shared product intent and scope boundaries. |
| `tech.md` | `always` | Loaded in every session | Core stack (FastAPI, sync SQLAlchemy 2.x, PostgreSQL 16, React/TS, Docker Compose), testing/linting tools, and dependency/licensing policy. | Prevents Kiro from introducing unapproved libraries, async/sync mismatches, or background schedulers. |
| `structure.md` | `always` | Loaded in every session | Repository layout, unidirectional backend layer boundaries, pure `domain/` layer rule, naming conventions, and link to the Deployment diagram. | Ensures all generated files land in the right directory and respect layer import rules from day one. |
| `business-rules.md` | `always` | Loaded in every session | Single source of truth for timezone/work-week boundaries, schedule lifecycle, canonical rule codes (`R1_ROLE_MATCH`–`R4_WEEKLY_CAP`), one-way handoffs, emergency overrides, audit invariants, and non-legal policy disclaimer. | Scheduling invariants cross-cut specs, domain logic, API validation, MCP diagnostics, and tests. |
| `security-policies.md` | `auto` | Loaded automatically when Kiro determines that the task is relevant to the security policies described in the file. | `argon2-cffi`, cookie-based JWT (60-min default), CSRF protection using a server-validated `X-CSRF-Token` header, restricted CORS, RBAC visibility matrix, untrusted input handling, user-ID-only audit privacy, soft deactivation, and Israeli labor/privacy non-legal disclaimer. | Security rules apply across both planning (specs/design) and code, but do not need to consume context during purely visual or non-security tasks. |
| `mcp-integration.md` | `fileMatch` | `backend/app/mcp_server/**/*.py`, `backend/app/integrations/**/*.py`, `.kiro/settings/mcp.json*` | `shift-holiday-ops-mcp` architecture, Hebcal caching/fallback, token auth, network isolation, read-only DB user, untrusted-data boundary (never executable instructions), and zero-PII diagnostic outputs. | Deterministic loading strictly when modifying MCP server/client code or configuration, keeping general chats uncluttered. |
| `spec-conventions.md` | `fileMatch` | `.kiro/specs/**/*.md` | Spec directory structure, project-wide `REQ-*`/`NFR-*` ID hierarchy, EARS notation standards, and traceability rules across `requirements.md`, `design.md`, and `tasks.md`. | Loaded deterministically only when authoring or reviewing feature specs, keeping general sessions uncluttered while enforcing uniform spec formatting. |
| `ai-review-checklist.md` | `manual` | Invoked explicitly via `#ai-review-checklist` | Structured human verification checklist for EARS spec quality, scope compliance, boundary operators (`>=`/`<=`), UTC-aware datetimes, atomic audit transactions, security/MCP checks, and non-circular tests. | Applied deliberately at review/merge gates rather than passively during drafting; directly supports human oversight of AI outputs. |

## Separation of Steering vs. Specs
- **`.kiro/steering/` (Persistent, Cross-Cutting Context):** Holds project-wide product goals, architecture boundaries, domain invariants, security policies, and quality standards that remain true across the entire repository.
- **`.kiro/specs/<feature-name>/` (Feature-Specific Deliverables):** Feature-specific requirements (EARS notation + Requirement IDs), designs, and implementation task lists are maintained in specs rather than steering files.

## Referenced UML & State Diagrams
Editable PlantUML sources and their rendered images are stored in `docs/diagrams/` and referenced directly from the steering foundation files:

| Diagram | Source | Rendered Artifact | Referenced From |
| --- | --- | --- | --- |
| **UML Use Case Diagram** | `docs/diagrams/use-case.puml` | `docs/diagrams/use-case.png` | `.kiro/steering/product.md` |
| **UML Deployment Diagram** | `docs/diagrams/deployment.puml` | `docs/diagrams/deployment.png` | `.kiro/steering/structure.md` |
| **UML Domain Class Diagram** | `docs/diagrams/domain-class.puml` | `docs/diagrams/domain-class.png` | `.kiro/steering/business-rules.md` |

In addition, `.kiro/steering/business-rules.md` embeds two inline Mermaid state diagrams (`stateDiagram-v2`) documenting the **Weekly Schedule Lifecycle** and the **One-Way Shift Handoff Lifecycle**.

## Planned Expansion
- **File-Scoped Implementation Standards (`fileMatch`):** As implementation progresses, detailed conventions currently summarized in `structure.md` and `tech.md` may be split into dedicated `fileMatch` files (such as `api-standards.md`, `code-conventions.md`, or `testing-approach.md`) only if recurring AI drift justifies the extra modularity.
- **Upcoming Kiro Artifacts:** Subsequent milestones will populate `.kiro/specs/` design and task files, `.kiro/skills/shift-rule-boundary-builder/`, `.kiro/hooks/` and `docs/decisions/` (ADRs & licensing). Requirements specs under `.kiro/specs/` and `docs/ai-review-log.md` were started in the Requirements milestone.

## Steering Changes Since Submission (7 Dec 2026)
The steering suite was submitted on 7 Dec 2026 as the initial version. The course guidelines allow changes to submitted material until 11 Jan 2027. Every change below came from reviewing AI output or from a team decision while writing requirements. The `Log #` column points to the matching row in `docs/ai-review-log.md`; Git history holds the exact diffs.

| Date | File | Change | Reason | Log # |
| --- | --- | --- | --- | --- |
| 2026-12-09 | `business-rules.md` | Policy Values are whole hours; cap snapshot at publication (`weekly_hour_cap_at_publish`); SYSTEM may cancel a Handoff Offer after an override reassignment; when holidays are retrieved; definition of stale holiday data (failed last attempt or older than 30 days). | Team decisions D1–D23 taken before running the requirements prompts; steering had to state them so specs would not contradict it. | 12 |
| 2026-12-09 | `structure.md` | `403` also covers "outside visibility scope", `404` only a missing resource; "Rule violation details" format with a `violations` list; `409 OVERRIDE_MISMATCH`. | Fix a `403`/`404` contradiction with `spec-conventions.md` and give all specs one violation format. | 11, 12 |
| 2026-12-09 | `security-policies.md` | Shift Manager audit scope excludes scheduling policy updates; names resolved at read time for Shift Managers and HR Admins only. | Team decisions D15–D16. | 12 |
| 2026-12-09 | `spec-conventions.md` | `RULE` scope includes Job Roles and Qualifications; `NFR-PERF` and `NFR-ACC` added; Versioning section added; handoff example uses `403`. | Team decisions D7, D22; versioning required by the Requirements milestone. | 11, 12 |
| 2026-12-09 | `mcp-integration.md` | Holiday provider timeout 5 seconds, no retries. | Team decision D21. | 12 |
| 2026-12-09 | `docs/diagrams/domain-class.puml` | Added `JobRole.is_active` and `WeeklySchedule.weekly_hour_cap_at_publish`. | Keep the class diagram in sync with the decisions above. | 12 |
| 2026-12-10 | `security-policies.md` | New matrix row "View own Job Roles (Qualifications)"; Shift Manager is read-only for the Job Role catalogue and Scheduling Policy. | Gaps raised as open questions by Kiro in the rule-engine spec. | 14 |
| 2026-12-10 | `structure.md` | Violation hours rounded to 2 decimals; for `R4_WEEKLY_CAP`, `shift_slot_ids` lists all counted Shift Slots. | Same review. | 14 |
| 2026-12-10 | `business-rules.md` | "Overlap vs. Rest" (an overlapping pair reports only `R2_NO_OVERLAP`); "Measuring Time" (elapsed UTC time). | Same review. | 14 |
| 2026-12-11 | `business-rules.md` | A Shift Manager's direct assignment change in `PUBLISHED` also cancels an active Handoff Offer (SYSTEM); lock deadline uses the lock offset in force at evaluation; removed a duplicated heading. | weekly-schedule review: an active offer could point at an Employee no longer assigned. | 15 |
| 2026-12-11 | `structure.md` | "Check order" for requests that fail several checks. | weekly-schedule review; applies to every spec. | 15 |
| 2026-12-11 | `security-policies.md` | Matrix rows for viewing Availability Submissions and for Staffing Gaps and validation findings. | weekly-schedule spec referenced the matrix for access it did not list. | 15 |
| 2026-12-11 | `security-policies.md` | Sliding lockout window (attempts while locked neither count nor extend the lock); fixed session expiry; account state and System Role read on every request. | auth-and-roles review: open questions on lockout and mid-session changes. | 16 |
| 2026-12-11 | `structure.md` | "Common error codes" (`INVALID_CREDENTIALS`, `UNAUTHENTICATED`, `CSRF_FAILED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `VALIDATION_ERROR`). | auth-and-roles review: steering gave no `detail.code` values. | 16 |
| 2026-12-11 | `business-rules.md` | An Audit Log Entry is saved together with the change it records, or neither is saved. | shift-handoffs review: atomicity of audit entries was undefined for every spec. | 17 |
| 2026-12-11 | `security-policies.md` | Open Handoff Offers hide the offering Employee's identity; after a claim the two parties see each other's display name. | shift-handoffs review: name exposure between Employees was undefined. | 17 |
| 2026-12-11 | `structure.md` | Added `INTERNAL_ERROR` (`500`) to "Common error codes". | emergency-override review: no code for a failed save of a change and its Audit Log Entry. | 18 |
| 2026-12-11 | `structure.md` | Added `METHOD_NOT_ALLOWED` (`405`) to "Common error codes". | audit-log review: no status for an edit or delete attempt on an append-only entry. | 19 |
| 2026-12-11 | `mcp-integration.md` | New "Runtime Rules": timeout boundary, 8-second backend call limit, Israel-only scope, MCP error results, diagnostics evaluate the due lifecycle state without saving it. | public-holidays review: MCP contract details were undefined. | 20 |
| 2026-12-11 | `security-policies.md` | Matrix row for refreshing public holidays and seeing staleness warnings. | public-holidays review: no row for holiday data. | 20 |
| 2026-12-12 | `structure.md` | Added `docs/verification/` for Verification Records per milestone tag. | platform review: NFR manual checks need a fixed place for written results. | 23 |
| 2026-12-12 | `security-policies.md` | "Audit Log Database Protection": no `UPDATE`/`DELETE` privilege on the Audit Log table for the application user. | platform review: immutability was enforced by application workflows only. | 23 |
| 2026-12-12 | `structure.md` | Added `docs/requirements-overview.md` and `docs/prompts/` to the repository layout. | Keep the layout consistent with the repository at the Requirements milestone. | — |
| 2026-12-12 | `tech.md`, `mcp-integration.md`, `business-rules.md` | The backend, not the MCP server, stores retrieved holiday dates. | Design kickoff: steering said the MCP server caches holidays, but its database user is read-only and REQ-HOL-03.2 has the backend store them. | 24 |
| 2026-12-13 | `security-policies.md` | "PII Boundaries": free text typed by a Shift Manager (rejection reason, override justification) is stored as typed, with a UI hint not to write names or contact details. | audit-log design review: code cannot detect a name in free text, so "user IDs only" could not hold for these two fields. | 33 |
| 2026-12-13 | `structure.md` | Added `.github/workflows/` (CI with GitHub Actions) to the repository layout. | Team decision on platform tasks: checks, tests and secret scan run on every pull request. | 37 |

New steering changes add a row here in the same commit as the change.
