# ShiftFlow

ShiftFlow is a single-tenant, web-based weekly shift scheduling and controlled one-way shift handoff system for small operational businesses (such as cafés, retail stores, and service desks). It enforces configurable scheduling policies, protects employee privacy, and maintains an append-only audit log for operational accountability.

**Course:** Spec-Driven Development in the AI Era  
**Team:** Rinat Hadad, Daniela Grouz, Shay Shalom

## Project Status
- **Requirements milestone** (tag `m-requirements`): 9 versioned feature specifications with EARS requirements, acceptance criteria and non-functional requirements (138 requirements, 884 acceptance criteria) in [`.kiro/specs/`](.kiro/specs/).
- **Design milestone** (tag `m-design`): every spec has a versioned `design.md` (architecture baseline in [`platform/design.md`](.kiro/specs/platform/design.md), interfaces, data model, Mermaid sequence and state diagrams, error handling, risks and testing strategy) and a `tasks.md` (375 sub-tasks with stable IDs, dependencies and requirement tags). The cross-spec task plan with 24 waves is [`docs/task-plan.md`](docs/task-plan.md); architecture decisions and their alternatives are [`docs/decisions/`](docs/decisions/) (ADR-001 to ADR-009).
- Implementation and local runtime setup follow in the Beta milestone.

## Key Documentation & Diagrams
- **Steering Suite Overview:** [`docs/steering-overview.md`](docs/steering-overview.md) — inclusion-mode mapping and rationale for all 8 steering files in [`.kiro/steering/`](.kiro/steering/).
- **Foundation Context:** [`product.md`](.kiro/steering/product.md), [`tech.md`](.kiro/steering/tech.md), and [`structure.md`](.kiro/steering/structure.md).
- **Domain & Business Rules:** [`business-rules.md`](.kiro/steering/business-rules.md) — single source of truth for timezone/work-week boundaries, schedule lifecycle, canonical rules (`R1`–`R4`), one-way handoffs, and emergency overrides.
- **Specification Conventions:** [`spec-conventions.md`](.kiro/steering/spec-conventions.md) — standards for feature specifications, including EARS requirements, requirement IDs, acceptance criteria, and traceability across requirements, design, tasks, and tests.
- **Original Project Proposal:** [Project Proposal](docs/project/project-proposal.md)
- **Requirements Overview:** [`docs/requirements-overview.md`](docs/requirements-overview.md) — index of the 9 feature specs with their requirements, design and tasks versions, and the traceability table (requirements → design → tasks; tests at Beta).
- **Task Plan:** [`docs/task-plan.md`](docs/task-plan.md) — 375 sub-tasks in 24 waves, names resolved to task IDs, critical path and dependencies between specs.
- **Architecture Decision Records:** [`docs/decisions/`](docs/decisions/) — layered architecture, row locks, cookie session with CSRF, lazy time transitions, holidays through MCP, audit immutability, diagram formats, secret scanning, tzdata; each with the alternatives considered.
- **AI Review Log:** [`docs/ai-review-log.md`](docs/ai-review-log.md) — AI-generated proposals the team reviewed, the problems found and the decisions taken.
- **Prompts:** [`docs/prompts/requirements-prompts.md`](docs/prompts/requirements-prompts.md) and [`docs/prompts/design-prompts.md`](docs/prompts/design-prompts.md) — the exact prompts used to generate and correct each requirements, design and tasks spec in Kiro, with the outcome of each.
- **Security, MCP & AI Oversight:** [`security-policies.md`](.kiro/steering/security-policies.md), [`mcp-integration.md`](.kiro/steering/mcp-integration.md), and [`ai-review-checklist.md`](.kiro/steering/ai-review-checklist.md).
- **UML Diagrams:**
  - Use Case Diagram: [Source (`use-case.puml`)](docs/diagrams/use-case.puml) | [Rendered (`use-case.png`)](docs/diagrams/use-case.png)
  - Deployment Diagram: [Source (`deployment.puml`)](docs/diagrams/deployment.puml) | [Rendered (`deployment.png`)](docs/diagrams/deployment.png)
  - **Domain Class Diagram:** [Source (`domain-class.puml`)](docs/diagrams/domain-class.puml) | [Rendered (`domain-class.png`)](docs/diagrams/domain-class.png)
  - **Component Diagram:** [Source (`component.puml`)](docs/diagrams/component.puml) | [Rendered (`component.png`)](docs/diagrams/component.png)
  - Sequence and state diagrams (Mermaid) are inside each `design.md`.
- **Screen Mockups:** [`docs/diagrams/mockups/`](docs/diagrams/mockups/) — nine key screens (schedule editor SCR-21 as a table and as a week calendar, Emergency Override dialog, staff handoff review, hours summary, Audit View, login, Employee schedule, open handoff offers), with synthetic data only.

## Technology Stack & Architecture
- **Backend:** Python 3.12+, FastAPI, synchronous SQLAlchemy 2.x, Alembic, PostgreSQL 16
- **Frontend:** React, TypeScript (strict), Vite (English-only, LTR)
- **Kiro Integrations:** Custom read-only MCP server (`shift-holiday-ops-mcp`) and custom Skill (`shift-rule-boundary-builder`)
- **Runtime:** Docker Compose (`frontend`, `backend`, `mcp`, `db`)

See [`.kiro/steering/tech.md`](.kiro/steering/tech.md) and [`.kiro/steering/structure.md`](.kiro/steering/structure.md) for full details.

## Setup & Running Locally
Local setup instructions, `.env.example`, Docker Compose commands, and test execution steps will be added once implementation begins.

## Operational Policy Disclaimer
ShiftFlow enforces internal operational scheduling policies configured by the business. It does not constitute legal advice and does not guarantee statutory labor-law compliance.