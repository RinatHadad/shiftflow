# ShiftFlow

ShiftFlow is a single-tenant, web-based weekly shift scheduling and controlled one-way shift handoff system for small operational businesses (such as cafés, retail stores, and service desks). It enforces configurable scheduling policies, protects employee privacy, and maintains an append-only audit log for operational accountability.

**Course:** Spec-Driven Development in the AI Era  
**Team:** Rinat Hadad, Daniela Grouz, Shay Shalom

## Project Status
Requirements milestone (tag `m-requirements`): 9 versioned feature specifications with EARS requirements, acceptance criteria and non-functional requirements are in [`.kiro/specs/`](.kiro/specs/). Design, implementation and local runtime setup follow in the next milestones.

## Key Documentation & Diagrams
- **Steering Suite Overview:** [`docs/steering-overview.md`](docs/steering-overview.md) — inclusion-mode mapping and rationale for all 8 steering files in [`.kiro/steering/`](.kiro/steering/).
- **Foundation Context:** [`product.md`](.kiro/steering/product.md), [`tech.md`](.kiro/steering/tech.md), and [`structure.md`](.kiro/steering/structure.md).
- **Domain & Business Rules:** [`business-rules.md`](.kiro/steering/business-rules.md) — single source of truth for timezone/work-week boundaries, schedule lifecycle, canonical rules (`R1`–`R4`), one-way handoffs, and emergency overrides.
- **Specification Conventions:** [`spec-conventions.md`](.kiro/steering/spec-conventions.md) — standards for feature specifications, including EARS requirements, requirement IDs, acceptance criteria, and traceability across requirements, design, tasks, and tests.
- **Original Project Proposal:** [Project Proposal](docs/project/project-proposal.md)
- **Requirements Overview:** [`docs/requirements-overview.md`](docs/requirements-overview.md) — index of the 9 feature specs (prefixes, versions, counts) and the traceability table to be extended with design, tasks and tests.
- **AI Review Log:** [`docs/ai-review-log.md`](docs/ai-review-log.md) — AI-generated proposals the team reviewed, the problems found and the decisions taken.
- **Prompts:** [`docs/prompts/requirements-prompts.md`](docs/prompts/requirements-prompts.md) — the exact prompts used to generate and correct each requirements spec in Kiro.
- **Security, MCP & AI Oversight:** [`security-policies.md`](.kiro/steering/security-policies.md), [`mcp-integration.md`](.kiro/steering/mcp-integration.md), and [`ai-review-checklist.md`](.kiro/steering/ai-review-checklist.md).
- **UML Diagrams:**
  - Use Case Diagram: [Source (`use-case.puml`)](docs/diagrams/use-case.puml) | [Rendered (`use-case.png`)](docs/diagrams/use-case.png)
  - Deployment Diagram: [Source (`deployment.puml`)](docs/diagrams/deployment.puml) | [Rendered (`deployment.png`)](docs/diagrams/deployment.png)
  - **Domain Class Diagram:** [Source (`domain-class.puml`)](docs/diagrams/domain-class.puml) | [Rendered (`domain-class.png`)](docs/diagrams/domain-class.png)

## Planned Technology Stack & Architecture
- **Backend:** Python 3.12+, FastAPI, synchronous SQLAlchemy 2.x, Alembic, PostgreSQL 16
- **Frontend:** React, TypeScript (strict), Vite (English-only, LTR)
- **Kiro Integrations:** Custom read-only MCP server (`shift-holiday-ops-mcp`) and custom Skill (`shift-rule-boundary-builder`)
- **Runtime:** Docker Compose (`frontend`, `backend`, `mcp`, `db`)

See [`.kiro/steering/tech.md`](.kiro/steering/tech.md) and [`.kiro/steering/structure.md`](.kiro/steering/structure.md) for full details.

## Setup & Running Locally
Local setup instructions, `.env.example`, Docker Compose commands, and test execution steps will be added once implementation begins.

## Operational Policy Disclaimer
ShiftFlow enforces internal operational scheduling policies configured by the business. It does not constitute legal advice and does not guarantee statutory labor-law compliance.