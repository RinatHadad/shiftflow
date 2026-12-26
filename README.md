# ShiftFlow

ShiftFlow is a single-tenant, web-based weekly shift scheduling and controlled one-way shift handoff system for small operational businesses (such as cafés, retail stores, and service desks). It enforces configurable scheduling policies, protects employee privacy, and maintains an append-only audit log for operational accountability.

**Course:** Spec-Driven Development in the AI Era  
**Team:** Rinat Hadad, Daniela Grouz, Shay Shalom

## Custom Kiro Skill · 28 December 2026

[Shift Rule Boundary Builder](.kiro/skills/shift-rule-boundary-builder/SKILL.md) turns a scheduling rule into test cases near its limits. A reviewer can compare the proposed outcomes with the approved requirements before writing tests. For example, an employee with 7:59:59 of rest falls one second short of eight hours even though the displayed value rounds to 8.00.

Start with the [rationale and verification record](docs/verification/m-skill.md). The [case template](.kiro/skills/shift-rule-boundary-builder/assets/cases.md) and [source map](.kiro/skills/shift-rule-boundary-builder/references/source-map.md) keep each case linked to its rule, requirement and task.

| Evidence | What to inspect |
| --- | --- |
| [Kiro prompt](docs/prompts/skill-prompts.md) · [session events](docs/verification/evidence/kiro-r3-events.jsonl) | In the guided R3 run, Kiro read the Skill, its assets and the rule requirements directly. The operator did not select the slash command. |
| [Original R3 output](docs/verification/kiro-rest.md) · [review and correction](docs/verification/kiro-rest-review.md) | All three verdicts matched. The review found conflicting start times in the extra overlap example. |
| [Terminal screenshot](docs/verification/evidence/check-rest-terminal.png) · [raw transcript](docs/verification/evidence/check-rest-terminal.txt) | Five Python tests and the independent verdict check both finished with exit code 0. |
| [R2 overlap review](docs/verification/skill-overlap-review.md) · [R4 weekly cap](docs/verification/evidence/r4-weekly-cap.md) | Codex applied the Skill format to two further rules and checked the results against the Beta implementation. |

### Verify the saved output

Run these commands in the extracted project root with Python 3. The checks work offline and use no Kiro credits.

```sh
python3 -m unittest discover -s .kiro/skills/shift-rule-boundary-builder/scripts -p test_check_rest.py -v
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

### Use the Skill in Kiro

Open the folder containing the hidden `.kiro` directory. In a new Kiro IDE chat, type `/`, select `shift-rule-boundary-builder` and add a [replay prompt](docs/prompts/skill-prompts.md). Use synthetic inputs and a new output filename. Keep the original evidence unchanged. A replay may use credits.

## Project Status
- **Requirements milestone** (tag `m-requirements`): 9 versioned feature specifications with EARS requirements, acceptance criteria and non-functional requirements (138 requirements, 884 acceptance criteria) in [`.kiro/specs/`](.kiro/specs/).
- **Design milestone** (tag `m-design`): every spec has a versioned `design.md` (architecture baseline in [`platform/design.md`](.kiro/specs/platform/design.md), interfaces, data model, Mermaid sequence and state diagrams, error handling, risks and testing strategy) and a `tasks.md` (375 sub-tasks with stable IDs, dependencies and requirement tags). The cross-spec task plan with 24 waves is [`docs/task-plan.md`](docs/task-plan.md); architecture decisions and their alternatives are [`docs/decisions/`](docs/decisions/) (ADR-001 to ADR-009).
- [Local Beta](https://github.com/RinatHadad/shiftflow/pull/2) · [Setup and demo](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/README.md#setup--running-locally) · [Test results and remaining work](https://github.com/RinatHadad/shiftflow/blob/d2317ec39b0752896dc541d532c4706d58e0965e/docs/verification/m-beta.md)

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

## Operational Policy Disclaimer
ShiftFlow enforces internal operational scheduling policies configured by the business. It does not constitute legal advice and does not guarantee statutory labor-law compliance.