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
- **Upcoming Kiro Artifacts:** Subsequent milestones will populate `.kiro/specs/` (EARS requirements, designs, tasks), `.kiro/skills/shift-rule-boundary-builder/`, `.kiro/hooks/`, `docs/decisions/` (ADRs & licensing), and `docs/ai-review-log.md`.