---
inclusion: always
---

# Product Overview - ShiftFlow

## Purpose & Problem
ShiftFlow is a web-based weekly shift scheduling and controlled shift handoff system built for a single operational business location (single-tenant), such as a café, retail store, or service desk.

These businesses typically coordinate schedules and shift changes through informal messaging groups and static spreadsheets, resulting in overlapping assignments, insufficient rest between shifts, unauthorized last-minute handoffs, and no reliable audit trail. ShiftFlow replaces that ad-hoc workflow with rule-enforced planning, transparent one-way handoffs, and auditable operational accountability.

## Target Users & External Actors
ShiftFlow enforces strict role-based boundaries across three human roles and one external system actor. Every human user holds **exactly one System Role**:

- **Employee (Human):** Submits weekly availability during the availability window, views their own assigned shifts, offers their own shifts for one-way handoff, and claims open handoff offers from coworkers for shifts whose required Job Role they hold.
- **Shift Manager (Human):** Creates and publishes weekly schedules, verifies role coverage, approves or rejects shift handoff requests, and documents emergency overrides.
- **HR Admin (Human):** Configures business scheduling policies (such as minimum rest hours, weekly hour caps, and schedule lock deadlines) and reviews weekly working-hours and compliance summaries.
- **Public Holiday Service (External System):** Read-only source of public holiday dates retrieved via ShiftFlow's MCP server (`shift-holiday-ops-mcp`) and stored locally in ShiftFlow's database so holiday shifts remain flagged during planning even when the external service is unavailable.

## Key Features (In-Scope)
- **Schedule Lifecycle:** Shift Managers create and manage weekly schedules validated automatically across five states: `DRAFT` → `OPEN_FOR_AVAILABILITY` → `PUBLISHED` → `LOCKED` → `COMPLETED`.
- **Rule Validation Engine:** Automated validation of job role/qualification matching, overlapping shifts, minimum rest periods (default: 8 hours), and weekly hour caps (default: 42 hours), all configurable by HR Admin. Violations block publication or handoff approval unless explicitly approved as a documented emergency override.
- **Controlled Shift Handoffs:** Structured one-way handoff workflow where an Employee offers an assigned shift, an eligible coworker claims it with concurrency protection (preventing duplicate claims), and a Shift Manager approves or rejects the transfer.
- **Hours & Audit Summary:** Weekly working-hours overview, automatic public holiday tagging, and an audit log recording schedule publications, handoff decisions, and manager-approved emergency overrides.
- **Kiro Integrations:**
  - `shift-holiday-ops-mcp` (Custom MCP Server): Read-only, input-validated tools serving both the ShiftFlow backend at runtime (holiday retrieval) and Kiro during development/testing (staffing-gap and rule-violation checks).
  - `shift-rule-boundary-builder` (Custom Skill): Generates standardized boundary-value cases, negative tests, and EARS acceptance criteria for every scheduling rule.

## Core Business Objects & Glossary
Use these canonical domain terms consistently across specifications, APIs, data models, and UI copy:

| Business Object | Definition |
| --- | --- |
| **User** | An authenticated account within the single business location (single-tenant) holding **exactly one System Role** (`Employee`, `Shift Manager`, or `HR Admin`). |
| **Job Role** | An operational qualification required to work a shift (e.g., Barista, Cashier, Shift Lead). Distinct from System Role. |
| **Weekly Schedule** | A single work week spanning **Sunday 00:00 through Saturday 23:59** in the business timezone defined in `business-rules.md`, progressing through the 5-state lifecycle. |
| **Shift Slot** | A scheduled time slot within a Weekly Schedule requiring a specific Job Role, optionally tagged as a public holiday shift, with **at most one assigned Employee**. |
| **Staffing Gap** | A Shift Slot in a `PUBLISHED` or `LOCKED` Weekly Schedule that still has no assigned Employee. |
| **Availability Submission** | An Employee's declared availability for Shift Slots submitted while the schedule is `OPEN_FOR_AVAILABILITY`. |
| **Shift Assignment** | The binding of one eligible Employee to a Shift Slot. |
| **Handoff Offer** | A one-way offer by an assigned Employee to transfer a Shift Slot, claimable by one eligible coworker and requiring Shift Manager approval. |
| **Scheduling Policy** | Configurable business thresholds managed by HR Admin (minimum rest hours, weekly hour cap, schedule lock deadline). |
| **Public Holiday** | A cached, read-only public holiday date fetched via `shift-holiday-ops-mcp`. |
| **Audit Log Entry** | An immutable record of an audited operational or system event (such as schedule publications, handoff decisions/expirations, emergency overrides, and policy updates; see `business-rules.md`). |

## Guiding Principles for AI Decisions ("The Why")
When proposing designs, APIs, tests, or trade-offs, prioritize in this order:

1. **Rule Enforcement & Auditability Over Convenience:** Never bypass scheduling rule checks or audit logging to simplify a flow. Exceptions are allowed only via explicit, manager-documented emergency overrides.
2. **Employee Privacy by Design:** Employees may view only their own schedules and open handoff offers matching a Job Role they hold. Never expose coworkers' personal contact details or working-hour histories to employees.
3. **Operational Policy, Not Legal Advice:** ShiftFlow enforces internal scheduling policies configured by the business; never claim or guarantee statutory labor-law compliance.
4. **Strict Scope Discipline:** Do not introduce features outside the declared scope (for example, two-way 1-for-1 swaps, automatic schedule generation, or payroll logic).

## Out-of-Scope Boundaries
- Payroll, salary, and tax calculations.
- GPS or biometric attendance tracking.
- Automated external SMS or WhatsApp messaging.
- Multi-branch or multi-tenant management.
- Two-way (1-for-1) shift swaps (handoffs are strictly one-way).
- Automatic schedule generation or optimization (Shift Managers create and assign schedules; ShiftFlow validates rules).
- Background schedulers or cron-based polling (time-based transitions are evaluated on read/mutation).

## Related Steering Documents
- Exact domain invariants, timezone, state transitions, and override semantics live in `business-rules.md`.
- Authentication, RBAC, and privacy enforcement live in `security-policies.md`.
- Technical stack, runtime architecture, and folder conventions live in `tech.md` and `structure.md`.

## Use Case Diagram

Source: #[[file:docs/diagrams/use-case.puml]]

![Use Case Diagram](../../docs/diagrams/use-case.png)
