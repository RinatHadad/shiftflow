# ShiftFlow Beta verification

**17 December 2026 · Beta candidate for 4 January 2027**

Tested locally against base `2d219c9196cd9372ee4dda454cfdbf9bbec279d5` with the Beta changes applied. Release tagging, course submission and teammate sign-off remain pending. Codex prepared this code and ran these checks on the Mac. Kiro implementation evidence and human review remain open. See [setup](../../README.md#setup--running-locally) and the [Kiro evidence plan](../prompts/beta-kiro.md).

## Results

| Check | Observed result | Reproduce |
| --- | --- | --- |
| Database | PostgreSQL 16 healthy. Alembic upgraded the test database. Running the seed loader twice preserved the accounts. | `bash scripts/verify-beta.sh` with the demo stack up |
| Backend | **66 passed** including the PostgreSQL workflow. One Starlette TestClient deprecation warning about httpx. Ruff checks, formatting and strict mypy passed. | [Backend tests](../../backend/tests/) |
| Frontend | **6 passed**. TypeScript, ESLint, Prettier and production build passed. | [Tests](../../frontend/tests/) |
| Browser | **2 passed** in headless Chrome. The manager, two employees and HR each used a separate browser context. Login, availability, publication, offer, claim, approval, hours, audit, HR read-only view, logout, privacy and mobile width were exercised. | [Playwright](../../frontend/e2e/beta.spec.ts) |
| Fresh source | The script ran in a separate source copy with fresh Python and npm environments, cached downloads and the existing local test database. | [Script](../../scripts/verify-beta.sh) |
| Compose | Four services started. The API returned a healthy status. nginx served matching HTML at the root and staff deep link. | `docker-compose --env-file .env.example -p shiftflow_beta ps` |
| MCP | An unauthenticated call returned 401. Both diagnostics agreed with the application read for a published week. The live 2027 calendar returned nine entries. No Kiro client was involved. | [Probe](../../scripts/check-mcp.py) |
| Dependency review | `pip-audit` in the backend environment and `npm audit --audit-level=high` in the frontend both exited 0. Both reported zero known issues on this run. | Repeat before tagging. |
| History | `ghcr.io/gitleaks/gitleaks:v8.24.3 git /repo --redact` exited 0. 41 commits scanned, no findings. | See [ADR-008](../decisions/ADR-008-secret-scanning-gitleaks-docker.md) and the README. |
| Working files | `ghcr.io/gitleaks/gitleaks:v8.24.3 dir /repo --redact` exited 0 on the source export, including the new files. No findings. | Repeat both scans on the reviewed revision before tagging. |

[Manager before the handoff](beta/schedule.png) · [HR after approval on mobile](beta/mobile-schedule.png) · [Login](beta/login.png)

### What failed along the way

- The browser stayed on the login form after a successful response. Clearing the whole query cache detached the session observer. Keeping the session query and removing the other cached queries fixed the redirect. The repeated Chrome journey reached logout.
- Two test selectors were wrong. The job selector now uses the combobox role and the audit assertion targets the visible summary. Both failed before the correction. The successful run repeated the entire flow.
- Docker initially failed to resolve package registries. A temporary build override used the Mac's DNS answers for the two public package hosts. The final Compose run used the standard file and cached dependency layers. No fixed public IPs are saved in the project. A fully cold build on a second machine still needs a teammate.

### What the checks demonstrate

[The integration test](../../backend/tests/integration/test_beta.py) checks anonymous and role denial, the CSRF header, draft privacy, one week per Sunday, qualification filtering, blocked publication, assignment correction and handoff privacy. Two separate employees race to claim the same offer. One succeeds and one receives 409. The claimant has no assigned shift before approval. Approval transfers eight hours and produces exactly one approval event even after a duplicate attempt. The application role lacks UPDATE on the audit log.

The [rule cases](../../backend/tests/unit/test_acceptance.py) include a non-adjacent overlap that the platform summary missed. Platform §10.2 was updated locally to agree with REQ-RULE-02.1 and rule-engine §3.3. The [additional tests](../../backend/tests/unit/test_rules.py) check exact R3 seconds before display rounding. These tests were derived from the existing design independently of a Kiro run.

## Current tasks

The [375-task plan](../task-plan.md) remains the complete scope. Eight leaf checkboxes record the local implementation and test results for T-PLAT-01, T-PLAT-10 and T-RULE-03 through T-RULE-08. Each remaining task needs its own acceptance checks. The following feature areas have partial implementations which can already be exercised together. This is a local integration candidate. The team still needs to review and separate changes according to its PR plan.

| Spec | Available to try | Remaining work |
| --- | --- | --- |
| Platform | Compose, migration, seeds, time rules, cookie API, responsive browser shell | CI, route inventory, leak and privacy harnesses, accessibility and performance baselines |
| Auth and roles | Session expiry, credentials, failure counter, role checks, privacy notice | Full login lockout, expiry, deactivation, query invalidation and error precedence tests |
| Rule engine | R1–R4, qualification catalogue, policy, application and MCP evaluation | All scope, lock and qualification regression cases, policy change races |
| Weekly schedule | Draft, slot editor, seven-day calendar, availability, assignment, publish and lazy transitions | Complete screen routes, paging, read consistency and all transition races |
| Handoffs | Offer, claim, cancel, review, reject, transfer, expiry | Additional races, eligibility changes and stale offer state in the browser |
| Emergency override | Review findings, submit a confirmed reason and record an event | Verify exact response shapes, locked edits and transaction rollback across all three actions |
| Public holidays | Live MCP lookup, annual cache, manual refresh and fallback | Deterministic stub journeys, retry and failure tests, move provider work outside the creation transaction |
| Hours | Personal and team totals, cap at publication, holiday counts | Detail screen and wider DST, override and historical cases |
| Audit | Append-only application grants and staff event view | Server-side filters, pagination, visibility and redaction matrix, exact detail schema |

## Known issues and next review

1. The schedule selector shows the first 50 weeks and the audit filter covers the latest 100 visible events. Some related screens share a route. The browser rejects ambiguous repeated clock times. It cannot select a particular occurrence.
2. Holiday retrieval can delay week creation. If offline, the application shows the cache status and permits scheduling. An unavailable feed cannot prove there are no holidays.
3. Offering a shift disables the button in the current view. A reload can show the offer action again. The database rejects a duplicate active offer with 409. A participant should check Handoffs for status.
4. Example credentials and signing keys are public development values. Use only synthetic data on loopback. Replace secrets and review the authorization, logging and privacy requirements before any broader use.
5. The tests leave synthetic weeks in the local database. The current demo includes an earlier draft and published rehearsals. Use a fresh future Sunday for a new run. The Playwright journey assumes unchanged demo names, qualifications and policy.
6. Record the actual Kiro invocation, review its saved output, then ask a teammate to replay the scenario and the competing-claim test. Record reviewer, date, revision, discrepancy, resolution and rerun. Check the final revision against the course brief before submitting.
