# Verification record for [milestone]

| Field | Record before running |
| --- | --- |
| Intended tag, branch and commit | Use `git rev-parse HEAD` and `git status --short`. List local changes. |
| Run date and tester | Identify the human tester and any automation separately. |
| Machine | CPU, RAM, OS, Docker engine and resources, Compose, Python, Node and browser versions |
| Scope | State which components exist at this revision. Explain every skipped check. |

For each check retain the exact command or steps, expected outcome, actual result, pass or fail and redacted evidence. For a failure, link its disposition and the revision and result of any rerun. Leave unperformed checks open.

| Check | Required evidence | Outcome |
| --- | --- | --- |
| NFR-SEC-02.4 and 02.5 | Gitleaks version, tracked files and reachable history, exit codes, [ADR-008](../decisions/ADR-008-secret-scanning-gitleaks-docker.md) | Pending |
| NFR-SEC-04.1–04.4 | Locked Python and npm audit commands, outputs, unresolved high and critical findings, fixes or applicable no-fix ADR | Pending |
| NFR-REL-04.1–04.3 | Clean clone, `.env.example` copy, README start, four services, health within 300 seconds excluding builds, migrated and seeded database, browser login and landing screen | Pending |
| NFR-PRIV-04.3 | Beta and Final human review of seeds, factories and demo for real names, addresses and phone numbers | Pending |
| NFR-ACC-01.3 and 01.4 | Beta and Final Chromium route list per role, Tab and reverse Tab, exits from every dialog, accessible names including icons | Pending |
| NFR-ACC-03.2 | Chromium DevTools manual result per route, adjacent colours and focus contrast of at least 3:1, including keyboard-opened forms | Pending |
| NFR-PERF-01.1–01.3 | Beta and Final reference data, machine and Docker configuration, warm-up, all 25 retained timings per scenario, complete violations and 422 result | Pending |
| Application tests | Backend and frontend results, route inventory, privacy and multi-worker concurrency coverage, skipped checks and limitations | Pending |
| Kiro and review | Actual prompt and response, relevant change, independent check, disposition and reviewer | Pending |

Attach evidence without session credentials or personal data. List remaining work, its impact on the demo, and the checks that still require a human decision.
