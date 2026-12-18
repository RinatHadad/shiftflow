# ShiftFlow Beta verification

**4 January 2027 milestone · Local run on 18 December 2026 · Ready for review**

Codex ran the automated checks on the Mac using [Beta code 35f1d31](https://github.com/RinatHadad/shiftflow/commit/35f1d3127959ae781f37e23a99c9d5d1fa823a19). The following documentation commit records the results. See [setup](../../README.md#setup--running-locally), the [test map](../requirements-overview.md#traceability) and [remaining work](#current-tasks). The [guided Kiro IDE run](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/kiro-rest-review.md) covers the custom Skill. Codex implemented the Beta changes. Team review and milestone acceptance remain open.

| Check | Result on the tested revision |
| --- | --- |
| [Backend](../../backend/tests/) | 102 passed, three performance cases run separately. Ruff, formatting and strict mypy passed. Starlette emitted one deprecation warning about TestClient and httpx. |
| [Frontend](../../frontend/tests/) | 15 passed. TypeScript, ESLint, Prettier and production build passed. |
| [Browser](../../frontend/e2e/) | Six passed in Playwright Chromium. Manager, two employees and HR used separate sessions. |
| [Startup](#reproduce-the-run) | Four services healthy. HTTP health returned 200 and `{"status":"ok"}`. Seeded browser login succeeded. |
| [Reference schedule](#reference-schedule) | Three tests passed. Each of the 75 measured responses was complete and within two seconds. |
| [MCP](../../scripts/check-mcp.py) | No bearer token returned 401. Both diagnostic tools matched the application read for a published week. The public calendar returned nine entries for 2027. |
| [Audits](#dependency-and-secret-checks) | Both dependency audits and both Gitleaks scans passed on the reviewed code. |

[Manager before handoff](beta/schedule.png) · [HR after approval on mobile](beta/mobile-schedule.png) · [Login](beta/login.png)

## Design coverage

The [platform design](../../.kiro/specs/platform/design.md) sections 6.5 and 8.8 define the route inventory and screens. The [inventory test](../../backend/tests/integration/test_audit_entry.py) compares all 48 method and path pairs to FastAPI's generated OpenAPI document in both directions. The inventory covers 44 ordinary operations and four explicit rejections. Individual contracts still require their own tests.

| Task and design | Implemented behavior | Checked with |
| --- | --- | --- |
| T-AUDIT-29, U2–U5, [audit §6.1](../../.kiro/specs/audit-log/design.md) | GET, PUT, PATCH and DELETE on one entry authenticate first. Writes also require CSRF validation. After those checks, every role receives the same 405 and no entry data. | [Eight cases](../../backend/tests/integration/test_audit_entry.py) failed before the change and passed afterwards. They use real, unknown and malformed IDs, malformed JSON, anonymous access, missing and invalid tokens, a query observer, a settle spy and full entry snapshots. |
| T-SCHED-46–49, 57, SCR-20 and SCR-21, [schedule §13](../../.kiro/specs/weekly-schedule/design.md) | The paged staff list opens a specific week. Creating a week opens its editor. HR sees the schedule read-only. The calendar choice survives a trip to Responses. | [Role-specific list data](../../backend/tests/integration/test_schedule_review.py), [links and reloads](../../frontend/e2e/beta.spec.ts) and [direct access outside the first page](../../frontend/tests/screens.test.tsx). |
| T-SCHED-50–52, SCR-22 and SCR-11 | Employees submit their own marks using native radio buttons. Staff see the qualified roster, unanswered rows and deactivated accounts. | [Closure, draft and wrong-slot cases](../../frontend/tests/screens.test.tsx) and [keyboard navigation](../../frontend/e2e/keyboard.spec.ts). |
| T-HANDOFF-37, SCR-12, [handoffs §13](../../.kiro/specs/shift-handoffs/design.md) | Open offers omit the owner. Claiming a shift refreshes the table and links to the employee's own claims. | [Four-account transfer](../../frontend/e2e/beta.spec.ts) and [competing claim refresh](../../frontend/tests/screens.test.tsx). |
| T-RULE-35, SCR-27, [rules §9.3](../../.kiro/specs/rule-engine/design.md) | HR can create, rename and change status. Managers see no editing controls. A blocked deactivation reports the future slot count. | [Sign-in links and catalogue changes](../../frontend/e2e/roles.spec.ts), [guard count](../../backend/tests/integration/test_schedule_review.py) and [inline failure](../../frontend/tests/screens.test.tsx). |

These checks demonstrate the linked behavior. The Beta uses shared components and a shorter dependency chain than the full implementation plans. Open items include the locked-week override dialog order, the complete validation and error matrix, and human accessibility review.

## What changed after review

The [13 original database cases](../../backend/tests/integration/test_schedule_review.py) produced 12 failures and one pass on `c6961fd`. All 13 passed after the corrections. The suite uses transaction rollback and synthetic records.

| Finding | Correction and evidence |
| --- | --- |
| Missing emergency audit data | Assignment, publication and handoff now record the action, status, IDs, affected employee before and after where applicable, rule codes and justification. A denied override writes no emergency event. The keyboard test confirmed the saved reason and eight-hour override in the report. |
| Empty test map | All 17 groups in the [requirements index](../requirements-overview.md#traceability) link to checks or observed runs. Uncovered cases remain visible. |
| Staffing gaps in the wrong states | Of draft, open, published, locked and completed, only published and locked return unassigned slots. The application and MCP share the filter. |
| Missing nonresponders | The response list uses current qualifications. A missing mark is null and displays as “No answer”. A former role holder's old mark stays out. |
| Demo inside the lock window | [Saturday and rollover tests](../../frontend/tests/demo-week.test.ts) exercise a later unused Sunday. The browser used the week of 3 January 2027 for the first handoff. |

[The competing-claim test](../../backend/tests/integration/test_beta.py) also checks anonymous access, CSRF, draft and offer privacy, rejection of an unqualified publication and repeat approval. Two employees race to claim the same offer. One succeeds and the other receives 409. Approval moves the eight hours exactly once. The application role lacks UPDATE on the audit log.

The [Skill review](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/skill-overlap-review.md) added [three UTC overlap cases](../../backend/tests/unit/test_acceptance.py) around the end of a long shift. The [minimum-rest tests](../../backend/tests/unit/test_rules.py) check exact seconds before display rounding. These were executed by Codex.

## Reproduce the run

The host was an Apple M4 Pro with 48 GiB RAM running macOS 26.7.1. Docker 29.5.2 reported aarch64, two CPUs and 2,053,652,480 bytes of memory. Compose 5.8.1, Python 3.12.16, uv 0.13.17, Node 26.14.0 and npm 11.21.3 were used. The full Chromium channel was Playwright build 1259, version 160.0.8195.19.

**NFR-REL-04.1–04.3.** To protect local demo data, the rerun used a separate Compose project, a fresh database volume and an external [port override](beta/isolated.compose.yaml). The first start migrated and seeded PostgreSQL. The frontend returned the same HTML at the root and staff deep link. Login opened the manager schedule, employee schedule and HR policy screens. This is a local startup rehearsal. A person still needs to repeat the standard-port README procedure on the release candidate.

Run the following in a clean clone. The port override is included with this record. For the exact code revision, save the override alongside the clone first. Keep the default stack running for the separate `shiftflow_test` database on port 5432 used by the verification script.

```sh
bash scripts/verify-beta.sh
cp .env.example .env
(
  export COMPOSE_FILE=docker-compose.yml:docs/verification/beta/isolated.compose.yaml
  docker-compose --env-file .env.example -p shiftflow_review_final build
  start=$(date +%s)
  docker-compose --env-file .env.example -p shiftflow_review_final up --build -d --wait
  curl -fsS http://localhost:18080/api/v1/health
  echo " elapsed=$(($(date +%s)-start))"
)
(
  set -a
  source .env.example
  set +a
  cd frontend
  npx playwright install chromium --no-shell
  PLAYWRIGHT_CHANNEL=chromium SHIFTFLOW_WEB_PORT=15173 SHIFTFLOW_DEMO=1 SHIFTFLOW_KEYBOARD_DEMO=1 npm run e2e
)
docker-compose --env-file .env.example -p shiftflow_review_final -f docker-compose.yml -f docs/verification/beta/isolated.compose.yaml exec -T backend python - < scripts/check-mcp.py
```

The opt-in journeys create synthetic records, temporarily change and restore the rest policy and leave one new inactive Job Role. Use a disposable stack. The MCP calendar check needs internet access. The browser initially timed out on screenshots and click stability with the standalone headless shell. The full Chromium channel passed both here and on the previous run. An earlier run also exposed a missing outline on native date controls, now fixed with `:focus-within`.

## Keyboard, focus and synthetic data

The [keyboard checks](../../frontend/e2e/keyboard.spec.ts) used Tab, reverse Tab, text entry, arrows, Space and Enter. They exercised login, availability, assignment, publication, offer, claim, approval, an emergency override with a justification, audit details and a policy edit followed by restoration. They verified nonempty accessible names, associated visible labels, Tab reachability and arrow keys within the radio group and visible outlines of at least two CSS pixels in the states below.

| Route | Named Tab stops reached | Lowest estimated ratio |
| --- | ---: | ---: |
| `/login` | 5 | 9.97 |
| `/privacy` | 2 | 10.25 |
| `/missing-route` | 2 | 10.25 |
| `/staff/schedules` | 14 | 9.60 |
| `/staff/schedules/:scheduleId` | 20 | 9.17 |
| `/employee/availability/:scheduleId` | 8 | 8.82 |
| `/staff/schedules/:scheduleId/slots/:slotId/availability` | 10 | 9.60 |
| `/employee/handoffs/open` | 8 | 8.82 |
| `/staff/handoffs` | 11 | 9.60 |
| `/employee/hours` | 7 | 8.82 |
| `/staff/audit` | 15 | 9.60 |
| `/staff/hours` | 10 | 9.60 |
| `/staff/policy` | 13 | 9.60 |
| `/staff/job-roles` | 17 | 9.60 |
| `/staff/employees` | 33 | 9.60 |

The contrast estimate compares each offset outline with the nearest opaque ancestor. The lowest estimate was 8.82 to 1. **Human review remains open** for NFR-ACC-01.3, 01.4 and 03.2. Use Chromium DevTools to check adjacent colours, clipping and contrast of at least 3 to 1, confirm accessible names and exit every form, expandable section and native prompt with the keyboard. The automated walk covers representative states and does not establish every role and dialog combination.

For NFR-PRIV-04.3, Codex inspected the [11 initial accounts](../../backend/seeds/run.py), [30 generated identities](../../backend/seeds/reference_dataset.py), test inputs, README walkthrough and screenshots. The examples use invented names or numbered samples, addresses at `example.com` and no phone numbers. A human must still confirm the synthetic-data review.

## Reference schedule

Run `bash scripts/verify-perf.sh` after the backend setup. The [factory](../../backend/seeds/reference_dataset.py) builds a separate 200-slot week for each variant, with assignments to 30 employees. The [HTTP test](../../backend/tests/perf/test_reference_http.py) authenticates a manager on loopback and times request through full response body, one at a time. Each scenario drops five warm-ups and retains 25 measurements. The [independent calculation](../../backend/tests/perf/support.py) compares complete findings, IDs and hour fields and rejects duplicates. The week stayed open after the 422 response.

| Scenario | HTTP | Findings | Maximum (ms) | Under 2,000 ms |
| --- | ---: | --- | ---: | ---: |
| Validate clean | 200 | None | 42.94 | 25/25 |
| Validate with violations | 200 | One each of R1, R2, R3 and R4 | 10.85 | 25/25 |
| Publish with violations | 422 | Same four violations | 54.98 | 25/25 |

<details>
<summary>All retained times in milliseconds, in request order</summary>

```text
clean/validation findings=0 milliseconds=10.09,10.00,9.58,8.71,8.83,8.59,8.93,9.19,8.71,9.49,8.29,9.40,8.96,9.11,42.94,8.94,9.08,8.97,9.76,9.84,10.11,9.63,10.07,9.56,8.58
violations/validation findings=4 milliseconds=10.26,9.66,9.73,9.51,9.30,8.64,8.98,8.65,8.63,9.79,9.81,9.72,9.54,9.35,9.08,9.36,8.69,9.70,10.34,10.21,10.56,10.29,10.85,10.07,10.10
violations/publish findings=4 milliseconds=12.88,12.71,12.53,12.79,54.98,12.46,12.45,12.18,12.13,12.03,11.97,11.08,12.01,12.29,11.63,12.80,13.04,12.16,11.85,12.78,12.66,12.64,13.04,12.64,11.54
```

</details>

## Dependency and secret checks

Codex ran the following against the same revision. The backend environment was installed with frozen uv dependencies and the frontend with `npm ci`. All four commands exited 0. No unresolved dependency findings needed an exception. The [Gitleaks decision](../decisions/ADR-008-secret-scanning-gitleaks-docker.md) describes the offline Docker scan. Repeat the checks on the eventual tagged revision.

```sh
(cd backend && .venv/bin/pip-audit --progress-spinner off)
(cd frontend && npm audit --audit-level=high)
export_dir=$(mktemp -d)
git archive HEAD | tar -x -C "$export_dir"
docker run --rm --network none -v "$PWD/.git:/repo/.git:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 git /repo --log-opts=HEAD --redact
docker run --rm --network none -v "$export_dir:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 dir /repo --redact
```

| Tool | Recorded output |
| --- | --- |
| pip-audit | `No known vulnerabilities found` |
| npm audit | `found 0 vulnerabilities` |
| Gitleaks history | `48 commits scanned.` and `no leaks found` |
| Gitleaks tracked files | `no leaks found` |

## Current tasks

Ten leaf tasks in the [375-task plan](../task-plan.md) have local completion evidence. These are T-PLAT-01, T-PLAT-10, T-PLAT-33, T-PLAT-52 and T-RULE-03 through T-RULE-08. The other tasks include partial implementations. Their acceptance checks and team review remain open. Each row below describes what can be tried today.

| Spec | Available to try | Remaining work |
| --- | --- | --- |
| Platform | Compose, migration, seeds, time rules, cookie API, responsive browser shell | CI, route inventory, four-worker tests, enforced offline tests, human accessibility and privacy checks |
| Auth and roles | Session expiry, credentials, failure counter, role checks, privacy notice | Full login lockout, expiry, deactivation, query invalidation and error precedence tests |
| Rule engine | R1–R4, HR role editor, manager catalogue, qualifications, policy, application and MCP evaluation | All scope, lock and qualification regression cases, policy change races |
| Weekly schedule | Draft, slot editor, seven-day calendar, availability, assignment, publish and lazy transitions | Finish locked-week override sequencing, read consistency and transition races |
| Handoffs | Offer, claim, cancel, review, reject, transfer, expiry | Additional races, eligibility changes and stale offer state in the browser |
| Emergency override | Review findings, submit a confirmed reason and record an event | Wider HTTP error, stale finding and transaction rollback matrix across all three actions |
| Public holidays | Live MCP lookup, annual cache, manual refresh and fallback | Deterministic stub journeys, retry and failure tests, move provider work outside the creation transaction |
| Hours | Personal and team totals, cap at publication, holiday counts | Detail screen and wider DST, override and historical cases |
| Audit | Append-only application grants, staff event view and four guarded single-entry rejections | Server-side filters, pagination, visibility, redaction and remaining event schemas |

## Known issues and next review

1. Schedules page through 50 weeks at a time. The hours selector covers the first 50 weeks. The audit filter covers the latest 100 visible events. The browser rejects ambiguous repeated clock times. It cannot select a particular occurrence.
2. Holiday retrieval can delay week creation. If offline, the application shows the cache status and permits scheduling. An unavailable feed cannot prove there are no holidays.
3. Offering a shift disables the button in the current view. A reload can show the offer action again. The database rejects a duplicate active offer with 409. A participant should check Handoffs for status.
4. Example credentials and signing keys are public development values. Use only synthetic data on loopback. Replace secrets and review the authorization, logging and privacy requirements before any broader use.
5. Browser tests leave synthetic weeks in their demo database. Use an unused Sunday at least two weeks away. The Playwright journey assumes unchanged demo names, qualifications and policy.
6. Review the recorded Kiro output, then ask a teammate to replay the scenario and the competing-claim test. Record reviewer, date, revision, discrepancy, resolution and rerun. Check the final revision against the course brief before submitting.
