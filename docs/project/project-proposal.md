# Project Proposal - ShiftFlow

**Team Members:** Rinat Hadad, Daniela Grouz, Shay Shalom

## 1. Problem Statement
Small operational businesses (such as cafés, retail stores, and service desks) commonly coordinate weekly shift schedules and shift swaps through informal messaging groups and static spreadsheets. This fragmented workflow leads to recurring operational errors: overlapping shift assignments, violations of minimum rest periods between shifts, unauthorized last-minute handoffs, and no reliable audit trail when coverage gaps occur. Managers spend significant time manually verifying availability and resolving conflicts instead of focusing on daily operations.

## 2. Target Users and System Actors
ShiftFlow defines clear role-based boundaries across three human roles and one external system actor:

- **Employee (Human):** Submits weekly availability during the availability window, views assigned shifts, offers their own shifts for handoff, and claims open handoff offers from coworkers.
- **Shift Manager (Human):** Creates and publishes weekly schedules, verifies role coverage, approves or rejects shift handoff requests, and documents emergency overrides.
- **HR Admin (Human):** Configures business scheduling policies (such as minimum rest hours, weekly hour caps, and schedule lock deadlines) and reviews weekly hour and compliance summaries.
- **Public Holiday Service (External System):** Provides read-only public holiday dates. ShiftFlow retrieves them through its MCP server and stores them in its own database, ensuring holiday shifts are automatically identified and flagged during schedule planning even when the external service is unavailable.

## 3. Expected Value
- **Automated Scheduling Rule Enforcement:** Prevents the publication of schedules and approval of shift handoffs that violate configured rules, including overlapping shifts, role/qualification mismatches, insufficient rest periods, and weekly hour limits, unless explicitly approved as a documented emergency override.
- **Controlled, Transparent Shift Handoffs:** Replaces messaging with a structured one-way handoff workflow featuring concurrency protection (preventing duplicate claims) and mandatory manager approval.
- **Accountability and Auditability:** Maintains an audit log of schedule publications, handoff decisions, and manager-approved emergency overrides.
- **Employee Privacy by Design:** Employees see only their own schedules and open handoff offers for shifts whose required role they hold, without access to coworkers' personal contact details or hour histories.

## 4. Proposed Scope

### In-Scope (Core Features)
- **Schedule Lifecycle:** Creation and management of weekly schedules by the Shift Manager, automatically validated by the system against configured rules across defined states:
  1. `DRAFT`: shift slots are created and edited.
  2. `OPEN_FOR_AVAILABILITY`: employees can submit their availability.
  3. `PUBLISHED`: the schedule is published and visible to employees.
  4. `LOCKED`: regular changes to the schedule are no longer allowed.
  5. `COMPLETED`: the work week has ended and the schedule is closed.
- **Rule Validation Engine:** Automated validation of role/qualification matching, overlapping shifts, minimum rest periods, and weekly hour limits. The system will initially use default values of 8 hours of rest and a 42-hour weekly cap, configurable by an HR Admin.
- **Controlled Shift Handoffs:** A structured one-way handoff workflow that allows employees to offer an assigned shift and eligible coworkers to claim it, with concurrency protection and mandatory Shift Manager approval.
- **Hours and Audit Summary:** Weekly working-hours overview, public holiday tagging, and an audit log documenting approvals and emergency overrides.
- **Kiro Integrations:**
  - **Custom MCP Server (`shift-holiday-ops-mcp`):** Serves two consumers. At runtime, the ShiftFlow backend calls it as an MCP client to retrieve public holidays and flag holiday shifts during schedule planning. During development and testing, Kiro uses the same server for staffing-gap checks and rule-violation checks on a given schedule. All tools are read-only, validate their inputs, and return validated data only. Any provider credentials stay on the MCP server.
  - **Custom Skill (`shift-rule-boundary-builder`):** Generates boundary-value validations and negative tests for scheduling rules. It takes a scheduling rule (for example, "minimum rest between shifts = 8 hours") and generates its boundary-value cases, negative tests, and EARS acceptance criteria in the project's format. We apply it to every scheduling rule, so all rules are tested in the same way instead of writing a new prompt each time.

### Out-of-Scope
- Payroll, salary, and tax calculations.
- GPS or biometric attendance tracking.
- Automated external SMS or WhatsApp messaging (notifications will remain in-app only).
- Multi-branch or multi-tenant management (the system is scoped to a single business location).