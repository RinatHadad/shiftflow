# ShiftFlow

[Run the Beta](#setup--running-locally) · [Verification and open issues](docs/verification/m-beta.md) · [Skill and Kiro evidence](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md)

ShiftFlow is a single-tenant, web-based weekly shift scheduling and controlled one-way shift handoff system for small operational businesses (such as cafés, retail stores, and service desks). It enforces configurable scheduling policies, protects employee privacy, and maintains an append-only audit log for operational accountability.

**Course:** Spec-Driven Development in the AI Era  
**Team:** Rinat Hadad, Daniela Grouz, Shay Shalom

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

## Setup & Running Locally

This is a **local demonstration with synthetic data**. Docker with Compose, a running container engine and free loopback ports 5173, 8000, 8001 and 5432 are required. The initial build downloads images and locked dependencies. The public example credentials are only for this isolated demo. Do not expose the stack, reuse the example secrets or enter real employee data.

Start a local Docker engine, then run these commands from the repository root. For Docker Desktop or the Compose plugin, replace `docker-compose` with `docker compose`. All commands use the same project name.

```sh
docker-compose --env-file .env.example -p shiftflow_beta up --build -d --wait
docker-compose --env-file .env.example -p shiftflow_beta ps
curl -fsS http://localhost:8000/api/v1/health
```

Open [ShiftFlow](http://localhost:5173) using the hostname **localhost** for the cookie and CORS settings. Startup migrates the database and seeds empty installations. Use the value of `SEED_ACCOUNT_PASSWORD` in [the demo configuration](.env.example). Each account uses this same demo password. Keep it out of Kiro prompts. Use different browser profiles or sign out when switching users.

| Sign in | Demonstration |
| --- | --- |
| `manager.a@example.com` | Choose an unused Sunday at least two weeks away so the lock deadline cannot interfere. Add an 08:00–16:00 Barista shift, save and open availability. |
| `employee.01@example.com` | Select the open week, follow **Submit availability**, choose **Available** and wait for **Saved**. |
| Manager | Open the week in **Schedules**. Follow **Responses**, check the mark and use **Back to schedule**. Assign Brannok Ilves and publish. For a negative test first assign Perrin Ashgrove, confirm R1 blocks publication, then correct the assignment. |
| Employee 01 | Return to **My schedule**, select the published week and offer the shift. |
| `employee.02@example.com` | Open **Handoffs** and **Open offers**, then claim the shift. The manager approves. Check that Quillon Dray has eight hours and employee 01 has zero for the new week. |
| `hr.admin@example.com` | Inspect the read-only schedule and audit event. Inspect **Job roles** and **Team**. HR can manage the catalogue. A manager has read-only access to it. |

Stop with `docker-compose --env-file .env.example -p shiftflow_beta down`. The named volume preserves data. If registry DNS fails inside Docker, check the engine's DNS and retry the build. Holiday lookup uses [Hebcal](THIRD_PARTY_NOTICES.md) through a separate MCP container. A failed lookup leaves a visible missing or stale data warning.

### Verification

For the local test script install uv, Python 3.12, Node.js 24 or later and npm. The script uses the isolated `shiftflow_test` database initialized by the default Compose stack. It creates local environments, runs lint, type checks, Python and frontend tests, then builds the web app.

```sh
bash scripts/verify-beta.sh
```

With a published week, check the MCP server and its three tools. The final holiday check needs internet access. It sends a calendar range to the provider.

```sh
docker-compose --env-file .env.example -p shiftflow_beta exec -T backend python - < scripts/check-mcp.py
```

The browser tests below create a synthetic week. Run from the repository root after the verification script. Use a fresh demo with the default example names, qualifications and policy. For the tested Chromium configuration, run `(cd frontend && npx playwright install chromium --no-shell)` once and set `PLAYWRIGHT_CHANNEL=chromium` in place of `chrome` below.

```sh
(
  set -a
  source .env.example
  set +a
  cd frontend
  PLAYWRIGHT_CHANNEL=chrome SHIFTFLOW_DEMO=1 npm run e2e
)
```

To exercise the full keyboard workflow, set `SHIFTFLOW_KEYBOARD_DEMO=1` alongside `SHIFTFLOW_DEMO=1` **only on a disposable stack**. The additional tests create a second week, confirm an override, change and restore the minimum rest policy, and leave one new synthetic job role inactive. An interrupted test can leave the changed policy in place. [The verification record](docs/verification/m-beta.md) includes the isolated port setup and the exact command.

Run `bash scripts/verify-perf.sh` after installing backend dependencies to time 200 shifts for 30 employees. This starts a separate loopback API and an in-memory PostgreSQL data directory. It needs Docker Compose with `!override` support (tested with 5.8.1) and free ports 15433 and 18083. It tears down its own containers on exit.

Before each tag, repeat dependency and secret checks on the reviewed revision in a clean checkout. The image runs without network access after download.

```sh
(cd backend && uv run --frozen pip-audit)
(cd frontend && npm audit --audit-level=high)
docker pull ghcr.io/gitleaks/gitleaks:v8.24.3
docker run --rm --network none -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 git /repo --redact
docker run --rm --network none -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 dir /repo --redact
```

See [Beta results, known issues and remaining work](docs/verification/m-beta.md), [Optional Kiro replay](docs/prompts/beta-kiro.md) and [Skill review and IDE evidence](https://github.com/RinatHadad/shiftflow/blob/433741508eb1abef3b18fde1545c4f0749e09eee/docs/verification/m-skill.md).

## Technology Stack & Architecture
- **Backend:** Python 3.12+, FastAPI, synchronous SQLAlchemy 2.x, Alembic, PostgreSQL 16
- **Frontend:** React, TypeScript (strict), Vite (English-only, LTR)
- **Kiro Integrations:** Custom read-only MCP server (`shift-holiday-ops-mcp`) and custom Skill (`shift-rule-boundary-builder`)
- **Runtime:** Docker Compose (`frontend`, `backend`, `mcp`, `db`)

See [`.kiro/steering/tech.md`](.kiro/steering/tech.md) and [`.kiro/steering/structure.md`](.kiro/steering/structure.md) for full details.

## Operational Policy Disclaimer
ShiftFlow enforces internal operational scheduling policies configured by the business. It does not constitute legal advice and does not guarantee statutory labor-law compliance.
