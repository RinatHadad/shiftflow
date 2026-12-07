# ShiftFlow

ShiftFlow is a single-tenant, web-based weekly shift scheduling and controlled one-way shift handoff system for small operational businesses (such as cafés, retail stores, and service desks). It enforces configurable scheduling policies, protects employee privacy, and maintains an append-only audit log for operational accountability.

**Course:** Spec-Driven Development in the AI Era  
**Team:** Rinat Hadad, Daniela Grouz, Shay Shalom

## Project Status
Currently at the **Steering & Architecture** milestone: Kiro steering documents and UML diagrams are finalized. Feature specifications (EARS), implementation, and local runtime setup will be added in upcoming milestones.

## Key Documentation & Diagrams
- **Steering Suite Overview:** [`docs/steering-overview.md`](docs/steering-overview.md) — inclusion-mode mapping and rationale for all 8 steering files in [`.kiro/steering/`](.kiro/steering/).
- **Foundation Context:** [`product.md`](.kiro/steering/product.md), [`tech.md`](.kiro/steering/tech.md), and [`structure.md`](.kiro/steering/structure.md).
- **Domain & Business Rules:** [`business-rules.md`](.kiro/steering/business-rules.md) — single source of truth for timezone/work-week boundaries, schedule lifecycle, canonical rules (`R1`–`R4`), one-way handoffs, and emergency overrides.
- **Specification Conventions:** [`spec-conventions.md`](.kiro/steering/spec-conventions.md) — standards for feature specifications, including EARS requirements, requirement IDs, acceptance criteria, and traceability across requirements, design, tasks, and tests.
- **Original Project Proposal:** [Project Proposal](docs/project/project-proposal.md)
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