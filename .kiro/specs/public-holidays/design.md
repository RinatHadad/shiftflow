Version: 1.4

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-26 | Update the boundary review for the available workspace Skill. | Separate verified examples from outstanding reviews. Approved criteria and IDs are unchanged. |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; no content change. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-13 | 6.3 ("After P1"): the mutation also invalidates `['hours-summaries']`. | hours-summary design review (its open question 3): an open summary showed the old Holiday Shift count until the next refetch. |
| 2026-12-13 | Baselines are now platform design v1.8 and weekly-schedule design v1.4. 3.2 and 8.2: the years come from `domain.holiday.covered_years`, called by `schedule_service.create` (weekly-schedule design v1.4, 2.5). Testing Strategy: the Playwright journey runs with the Compose override `frontend/e2e/docker-compose.e2e.yml` and its `hebcal-stub` service (platform 9.1, End-to-end override), with a recorded response for the year 2099. Open Questions 1 and 2 removed. D1 and sections 4.1 and 4.2 are confirmed unchanged (platform Q-05 is closed by them). | Team decisions on the review of v1.0. |
| 2026-12-13 | Initial design of public holiday retrieval, storage, Holiday Shift flags, fallback and staleness, Manual Refresh (P1), and the `shift-holiday-ops-mcp` server with its three tools. Baselines: requirements v1.1, platform design v1.7, weekly-schedule design v1.3, rule-engine design v1.2, audit-log design v1.1. Closes platform Q-05 and the payload and storage part of requirements open question 14. | Design milestone for the `public-holidays` specification. |

# Design Document: Public Holidays and the MCP Server

## Overview

### 1.1 What this spec owns and what it delegates

This design implements `.kiro/specs/public-holidays/requirements.md` v1.1 (`REQ-HOL-01` to `REQ-HOL-14`). Layers, check stages, locks, tables, grants, routes, error classes and the MCP outline come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 4.2", not repeated. This design adds no table, column, route, role, tool, environment variable, dependency or error code. Section 13 lists what it cannot decide.

| Topic | Owner | What this design does |
| --- | --- | --- |
| Retrieval at schedule creation, Manual Refresh (P1), the HolidayLookup protocol and MCP client | `public-holidays` | Designed in 2 and 3. |
| Storage, validation of Hebcal data, which events count, replace-by-year (L17) | `public-holidays` | 4 |
| Holiday Shift flag, `holiday_status`, Staleness Indicator, No-Data Warning, SCR-21 holiday part | `public-holidays` | 5, 6, 10 |
| MCP server: token, three tools, read-only enforcement, privacy | `public-holidays` | 7 |
| Schedule creation, slot DTOs, Staffing Gaps (S11), lifecycle | `weekly-schedule` | Calls the hooks of weekly-schedule 2.5; the MCP tool `check_staffing_gaps` returns the same gaps (7.5). |
| Rules R1 to R4, `evaluate_scope`, `Violation` | `rule-engine` | The tool `check_rule_violations` calls the same function (7.5). |
| Locks, `UnitOfWork`, clock, error classes, route guard, log | `platform` | Used as is. |
| Audit entries | `audit-log` | None written by this spec (REQ-HOL-02.11, 9.6). |

### 1.2 Decisions made here

| ID | Decision | Closes |
| --- | --- | --- |
| D1 | A Hebcal event counts as a public holiday when it is a Yom Tov day (`category` `holiday` and `yomtov` true) or Yom HaAtzma'ut. Nothing else counts (4.1). | Platform Q-05 |
| D2 | Several events on one date are stored as one row. Names are merged (4.2). | Platform Q-05, REQ-HOL-03.5 |
| D3 | A year is Stale when `now - last_success_at > 30 days` in elapsed seconds. Exactly 30 days is not Stale (6.1). | REQ-HOL-05.6, 05.7 |
| D4 | The write transaction reads the clock after it holds the year lock, so attempt times follow commit order (3.3). | REQ-HOL-03.9 |
| D5 | A lock timeout in the write phase ends the attempt as `FAILED` and never as `409` (3.3). | REQ-HOL-03.10 |
| D6 | Years outside 2000 to 2100 are never fetched and always show `NO_DATA` (3.2). | Edge of REQ-HOL-01.1 |
| D7 | The MCP server makes exactly one Hebcal request per call, with `start` and `end`. One request returns both years of a range that spans a year change (checked against the live API on 2026-12-13). | REQ-HOL-10.3, 10.6 |
| D8 | Tool functions take raw arguments and validate them with their own strict model, so every input fault is our `VALIDATION_ERROR` result and never an SDK message (7.3). | REQ-HOL-11.1, 11.2 |
| D9 | A provider name over 200 characters rejects the whole response. Control characters are removed. No name is truncated (4.3). | REQ-HOL-03.1, 11.3 |
| D10 | The diagnostic tools return no holiday flag. The MCP user has no grant on `public_holidays` (platform 5.6, 7.2). | REQ-HOL-04.4 scope |

### 1.3 Requirement coverage

| Requirement | Designed in |
| --- | --- |
| REQ-HOL-01 Retrieval at creation | 3.1 to 3.3, 8.2, 9.1 |
| REQ-HOL-02 Manual Refresh | 3.1, 8.1, 9.2, 10 |
| REQ-HOL-03 Storage and validation | 4, 3.3 |
| REQ-HOL-04 Holiday Shift flag | 5 |
| REQ-HOL-05 Fallback and staleness | 6, 10 |
| REQ-HOL-06 Scheduling never blocked | 3.4, 3.5 |
| REQ-HOL-07 Outbound minimization | 7.7 |
| REQ-HOL-08 MCP authentication | 7.1 |
| REQ-HOL-09 Read-only | 7.4 |
| REQ-HOL-10 Holiday Lookup Tool | 7.2, 7.3, 4.1, 4.3 |
| REQ-HOL-11 Input validation, untrusted output | 7.3, 7.8 |
| REQ-HOL-12 Staffing Gap Check Tool | 7.2, 7.5 |
| REQ-HOL-13 Rule Violation Check Tool | 7.2, 7.5 |
| REQ-HOL-14 Diagnostic privacy | 7.6 |
| NFR-REL-01, NFR-REL-02, NFR-SEC-01.7, 01.8, NFR-SEC-03.4, NFR-PRIV-02.3, 03.3, 03.4, NFR-ACC-01, 02 | 3.4, 12; 12; 7.1; 7.4; 7.8; 7.6; 7.6, 7.8; 7.7; 10 |

## Architecture

### 2.1 Module view

```mermaid
flowchart LR
    SPA[SPA SCR-21 and slot screens] --> API[api/public_holidays.py P1]
    SPA --> SCHED[weekly-schedule S2 S3 and other slot routes]
    API --> HS[services/holiday_service.py]
    SCHED -->|hooks of weekly-schedule 2.5| HS
    HS --> DOM[domain/holiday.py]
    HS --> REPO[repositories/holiday_repository.py]
    HS --> LOOK[HolidayLookup protocol]
    LOOK --> CL[integrations/holiday_client.py McpHolidayClient]
    CL --> SESS[integrations/mcp_session.py]
    SESS -->|Streamable HTTP, Bearer, 8 s| MCP[mcp_server/server.py]
    MCP --> AUTH[auth.py token middleware]
    MCP --> TH[tools/holidays.py]
    MCP --> TD[tools/diagnostics.py]
    TH --> PROV[provider.py httpx, 5 s]
    PROV --> HC[(Hebcal API)]
    TD --> MREPO[read methods of repositories]
    TD --> RULES[domain/rules.evaluate_scope and domain/lifecycle]
    MREPO --> DB[(PostgreSQL, MCP read-only user)]
    REPO --> DB2[(PostgreSQL, application user)]
```

## Components and Interfaces

### 2.2 Modules and public functions

Paths are under `backend/app/` (platform 2.4). Layer imports follow platform 2.2.

| Module | Public functions and types | Implements |
| --- | --- | --- |
| `domain/holiday.py` (pure) | See the code block below. | REQ-HOL-01.1, 01.4, 01.9, 04, 05.1, 05.5 to 05.7 |
| `repositories/holiday_repository.py` | `get_states(session, years: set[int]) -> dict[int, RetrievalState]`; `list_dates(session, years: set[int]) -> frozenset[date]`; `lock_year(session, year: int, now: datetime) -> RetrievalState` (insert placeholder `ON CONFLICT DO NOTHING`, then `FOR UPDATE`, mode `LEAF`); `replace_year(session, year: int, holidays: Mapping[date, str], fetched_at: datetime) -> None`; `mark_attempt(session, year: int, at: datetime, succeeded: bool) -> None`. No commit. | REQ-HOL-03, 05 |
| `integrations/holiday_client.py` | `class HolidayRetrievalFailed(Exception)` with `reason: FailureReason`; `class HolidayLookup(Protocol): def fetch_year(self, year: int) -> HolidayLookupResult`; `class McpHolidayClient` (implements it). | REQ-HOL-01.7, 03.7, 06.4, 06.5, 06.7 |
| `integrations/mcp_session.py` | `call_get_public_holidays(url: str, token: str, start: date, end: date, timeout_s: float) -> object` (one SDK session per call, runs in a worker thread, `asyncio.wait_for`). Returns the raw `structuredContent` for validation by `schemas/holiday.py`. | REQ-HOL-06.7, 07.1 |
| `services/holiday_service.py` | `class HolidayService` with the three hooks (code block) and `refresh(*, actor: Actor, body: DeferredBody[RefreshRequest]) -> RefreshRead`. | REQ-HOL-01 to 06 |
| `api/public_holidays.py` | `POST /public-holidays/refresh` (P1), `roles={SHIFT_MANAGER}`, one service call. | REQ-HOL-02 |
| `schemas/holiday.py` | `HolidayItem`, `HolidayLookupResult`, `HolidayStatusRead`, `RefreshRequest`, `RefreshRead` (8.1). | REQ-HOL-03.1, 03.7 |
| `schemas/mcp_tools.py` | Tool input and output models (7.2). | REQ-HOL-10 to 14 |
| `mcp_server/` | `server.py` (`create_app(clock, session_factory, provider) -> ASGI app`), `auth.py` (`BearerTokenMiddleware`), `tools/holidays.py`, `tools/diagnostics.py`, `provider.py` (`fetch_hebcal(start, end, base_url, timeout_s) -> list[HolidayItem]`, `parse_hebcal(payload, start, end) -> list[HolidayItem]`), `db.py`, `__main__.py`. | REQ-HOL-08 to 14 |

```python
# domain/holiday.py: standard library and domain/time_rules only
STALE_AFTER: Final = timedelta(days=30)
MIN_YEAR: Final = 2000; MAX_YEAR: Final = 2100
class HolidayStatus(StrEnum): FRESH = "FRESH"; STALE = "STALE"; NO_DATA = "NO_DATA"
@dataclass(frozen=True, slots=True)
class RetrievalState:
    calendar_year: int; last_attempt_at: datetime; last_attempt_succeeded: bool; last_success_at: datetime | None
def is_valid_year(year: int) -> bool                                  # bool is not accepted; 2000 <= year <= 2100
def covered_years(week_start: date) -> frozenset[int]                 # years of week_start .. week_start + 6 days
def status_of(state: RetrievalState | None, now: datetime) -> HolidayStatus
def needs_retrieval(state: RetrievalState | None, now: datetime) -> bool   # status_of(...) is not FRESH
def merge_holidays(items: Iterable[tuple[date, str]]) -> dict[date, str]   # one entry per date (4.2)
def is_holiday_shift(start: datetime, holiday_dates: AbstractSet[date], tz: ZoneInfo) -> bool
```

The three hooks, exactly as written in weekly-schedule design 2.5 (`HolidayStatusRead` is defined in 8.1 and matches platform 6.2):

```python
class HolidayService:
    def __init__(self, uow: UnitOfWork, repo: HolidayRepository, lookup: HolidayLookup, clock: Clock) -> None: ...
    def ensure_years(self, years: set[int]) -> list[HolidayStatusRead]                              # never raises
    def holiday_dates(self, session: Session, years: set[int]) -> frozenset[date]                   # read only
    def status_for_years(self, session: Session, years: set[int], now: datetime) -> list[HolidayStatusRead]   # read only
```

`status_for_years` returns one entry per requested year, ordered by `calendar_year`. `holiday_dates` returns the stored Holiday Dates of those years. Both run in the caller's session and take no lock (platform 4.2, L18). Implements REQ-HOL-04.1, 04.6, 05.3, 05.10.

## Retrieval Flow

### 3.1 When a Retrieval Attempt starts

| Trigger | Years | Condition | Implements |
| --- | --- | --- | --- |
| S2 after its commit, in `schedule_service.create`, outside any transaction (platform 4.1 rule 5) | `covered_years(week_start_date)` | Per year: `needs_retrieval` is true (status `NO_DATA` or `STALE`; a `FRESH` year is skipped) | REQ-HOL-01.1 to 01.4, 01.9 |
| P1 | The `calendar_year` of the body | Always (REQ-HOL-02.1) | REQ-HOL-02.1, 02.9 |
| A rejected S2 (`409`, `422`) | none | `ensure_years` is only reached after the schedule commit | REQ-HOL-01.6 |

No other trigger exists. Reads never start an attempt (REQ-HOL-05.10).

### 3.2 Which calendar years

`covered_years(week_start)` is the set `{d.year for d in week_start + 0..6 days}` on local calendar dates, so Sunday 2026-12-27 gives `{2026, 2027}` and Sunday 2026-12-20 gives `{2026}`. The two years are evaluated and fetched independently (REQ-HOL-01.4, 01.5). A year outside 2000 to 2100 is skipped (D6): no attempt, `status_for_years` shows `NO_DATA`, `last_success_at: null`, and no row is stored (the `CHECK` of `holiday_retrievals` forbids it). Each fetch asks for `YYYY-01-01` to `YYYY-12-31` of one year (platform 7.4). `schedule_service.create` calls this function (weekly-schedule design v1.4, 2.5) and the same set goes to `holiday_dates` and `status_for_years` on reads.

### 3.3 The attempt

`ensure_years(years)`:

1. `now = clock.now()`. In one short read-only transaction, read the states of the years inside 2000 to 2100. Close the transaction.
2. Years with `needs_retrieval`: run `_attempt(year)` for each in a `ThreadPoolExecutor(max_workers=2)` (platform 7.4). The pool is local to the call. No database session or lock is open while the threads wait for the MCP server.
3. In a new read-only transaction (new `now`) return `status_for_years` for all requested years, ordered by year.

`_attempt(year) -> bool` (also used by `refresh`):

1. `lookup.fetch_year(year)`. On `HolidayRetrievalFailed` log the `reason` (logger `shiftflow.integrations.mcp`, no message text) and go to step 3 with `succeeded = False`.
2. Validation of the result is part of `fetch_year` (4.3). The result is a `HolidayLookupResult` for that year or an exception.
3. Open a main transaction. `repo.lock_year(session, year, now)` inserts a placeholder row `(year, now, false, NULL)` with `ON CONFLICT DO NOTHING` and locks the row `FOR UPDATE` (L17, `LEAF`). Then take `at = clock.now()` (D4), so `last_attempt_at` never goes backwards between attempts for one year.
4. Success: `replace_year` (4.4) and `mark_attempt(at, true)` plus `last_success_at = at`. Failure: `mark_attempt(at, false)` only. Commit.
5. `ConflictError` from step 3 (lock timeout after `lock_timeout` of 3 s, platform 4.1) is caught here: the attempt ends as not stored, one log record, nothing is raised (D5, REQ-HOL-03.10). Holders keep the lock only for the short write of step 4, so this path is a safety net.

Two attempts for one year run to completion. The attempt that commits last leaves its data and its outcome (REQ-HOL-03.9). If a failure commits after a success, the year is `STALE` (the last attempt failed, REQ-HOL-05.5). `ensure_years` catches any exception of one year, logs only the exception class, and still returns the statuses read in step 3.

### 3.4 Time limits

| Limit | Value | Where it is enforced | Result when exceeded | Implements |
| --- | --- | --- | --- | --- |
| MCP server to Hebcal | 5 s, overall deadline of the whole request including the body (`asyncio.timeout(5)`; `httpx.Timeout(5.0)` as a second guard); one request, no retry | `mcp_server/provider.py` | Tool error result `PROVIDER_ERROR` | REQ-HOL-06.5, 10.4, 10.6 |
| Backend to MCP server | 8 s for the whole session (connect, initialize, call, close), `asyncio.wait_for(..., 8)` in a worker thread | `integrations/mcp_session.py` | `HolidayRetrievalFailed(CALL_TIMEOUT)`; the session is closed | REQ-HOL-06.7 |
| Spanning week | Two years in parallel, so S2 answers within 8 s plus processing, under 9 s | `ensure_years` | - | NFR-REL-01.2 |

The values are constructor arguments of `provider.fetch_hebcal` and `McpHolidayClient` (defaults 5 and 8), so tests use milliseconds (platform 13.3). A response that has not arrived when the deadline fires is a timeout, including at exactly 5.000 s.

Failure reasons of `HolidayRetrievalFailed` and their source: `CALL_TIMEOUT` (8 s), `UNREACHABLE` (connection refused, DNS, reset), `TOKEN_REJECTED` (HTTP `401` of the server), `PROVIDER_ERROR` (error result with that code), `INVALID_DATA` (any other error result, a structured result that fails validation, a year mismatch). The adapter walks the exception chain and any `ExceptionGroup` of the SDK to classify (platform R-03).

### 3.5 Why scheduling is never blocked

| Guarantee | Mechanism | Implements |
| --- | --- | --- |
| Every failure is one exception that is caught | `McpHolidayClient` converts every error to `HolidayRetrievalFailed`; `ensure_years` and `refresh` catch it | REQ-HOL-01.8, 06.1, 06.4 |
| No holiday work inside the schedule transaction | `ensure_years` runs after the S2 commit (platform 4.1 rule 5); the write phase is its own short transaction | REQ-HOL-06.2 |
| Bounded time | 8 s limit per call, two years in parallel | REQ-HOL-06.7, NFR-REL-01.2 |
| No guard reads holiday state | Static test: `domain/rules.py`, `domain/lifecycle.py` and `services/validation_service.py` import nothing from `domain/holiday.py` or `holiday_service`; the lifecycle functions take no holiday argument | REQ-HOL-06.3, 06.6 |
| Missing data degrades to "no flag" | `holiday_dates` returns an empty set when nothing is stored | REQ-HOL-04.7 |
| The app starts without the MCP server | `backend` does not depend on `mcp` (platform 9.1) | NFR-REL-01.5 |

## Data Models

Storage and validation of holiday data. Tables are those of platform 5.3 (`public_holidays`, `holiday_retrievals`; ER diagram in platform 5.1); no table or column is added.
### 4.1 Which Hebcal events count (closes platform Q-05)

Request to Hebcal (all fixed, no input is added): `v=1`, `cfg=json`, `i=on`, `maj=on`, `mod=on`, `leyning=off`, `start`, `end`. Hebcal marks the days on which work is forbidden with `yomtov: true`. `provider.parse_hebcal` keeps an item only when it is in this table:

| Item | Counts | Examples (2026, `i=on`) |
| --- | --- | --- |
| `category` `holiday` and `yomtov` is `true` | Yes | Pesach I and VII, Shavuot, Rosh Hashana and Rosh Hashana II, Yom Kippur, Sukkot I, Shmini Atzeret (with Simchat Torah in Israel) |
| `category` `holiday`, `subcat` `modern`, and the normalised title is `yom haatzma'ut` | Yes | Yom HaAtzma'ut |
| Any other `category` `holiday` item | No | Erev days, Chol HaMoed, Hoshana Raba, Purim, Chanukah, fasts, Yom HaZikaron, Herzl Day |
| Any other `category` (`candles`, `parashat`, `roshchodesh`, `havdalah`, ...) | Ignored without inspecting its other fields | - |

The title is compared after `title_orig` (when present, else `title`) has U+2019 replaced by `'` and has been case-folded. The allowed titles are the constant `MODERN_PUBLIC_HOLIDAY_TITLES` in `provider.py`. The name returned to callers is the cleaned `title` (4.3). The list is an operational choice, not legal advice (`product.md`). A recorded 2026 response is the fixture of the unit tests and shows both spellings.

### 4.2 Two events on one date

`public_holidays` has `UNIQUE (holiday_date)` and one `name varchar(200)` (platform 4.3, 5.3). The MCP tool returns one entry per kept event. The backend calls `merge_holidays`: group by date, remove equal names, sort the names by `(casefold, name)`, join with `"; "`, adding whole names while the joined text stays within 200 characters (the first name always fits). The stored date set does not depend on the merge. Implements REQ-HOL-03.5, 03.2.

### 4.3 Validation of the untrusted response

Hebcal output is untrusted (REQ-HOL-03.7, 11.3). It is validated twice: in the MCP server before it is returned, and in the backend before it is stored. Any fault rejects the whole result; nothing is stored or returned.

| Layer | Check | On fault |
| --- | --- | --- |
| `provider.py` transport | HTTP `200` only, no redirect followed (`follow_redirects=False`), `trust_env=False`, no cookies, body at most 1 MiB read as a stream | `PROVIDER_ERROR` |
| `provider.py` shape | JSON object with `items` a list of at most 2000 objects; every item has `category` of type `str` | `PROVIDER_ERROR` |
| `provider.py` kept items | `date` is a `str` matching `^\d{4}-\d{2}-\d{2}$`, parses as a calendar date, lies in `[start, end]`; `title` is a `str`; `subcat` is a `str` or absent; `yomtov` is a `bool` or absent. The response `range` field is not used. Unknown fields are dropped. | `PROVIDER_ERROR` |
| `provider.py` name | Remove characters of Unicode category `Cc`, `Cf`, `Zl`, `Zp`, collapse white space, strip; length 1 to 200 (D9) | `PROVIDER_ERROR` |
| `provider.py` size | At most 100 kept items per call | `PROVIDER_ERROR` |
| `schemas/holiday.py` result | `HolidayLookupResult` with `extra="forbid"`, strict: `holidays` list of at most 100; `HolidayItem.date` matches the same pattern and parses; its year equals the requested year; `name` is a `str` of 1 to 200 characters without `Cc`, `Cf`, `Zl`, `Zp` characters | `HolidayRetrievalFailed(INVALID_DATA)` |

The backend does not trust the MCP server more than Hebcal: it repeats the date, type and bound checks. Names are only stored and shown as text (React escapes them). The validation completes before any database write (REQ-HOL-03.1, 03.3, 03.4, 01.10).

### 4.4 Replace-by-year under L17

One transaction per year (3.3 step 3 and 4), in this order:

1. `INSERT INTO holiday_retrievals (calendar_year, last_attempt_at, last_attempt_succeeded) VALUES (:y, :now, false) ON CONFLICT DO NOTHING`.
2. `SELECT ... FROM holiday_retrievals WHERE calendar_year = :y FOR UPDATE`. A second attempt for the year waits here (REQ-HOL-03.9).
3. Success only: `DELETE FROM public_holidays WHERE holiday_date BETWEEN :jan1 AND :dec31`, then one `INSERT` per merged date with `fetched_at = at`. A date missing from the new result is gone (REQ-HOL-03.8). Other years are untouched (REQ-HOL-01.5).
4. `UPDATE holiday_retrievals SET last_attempt_at = :at, last_attempt_succeeded = :ok` and, on success, `last_success_at = :at`.

A rollback removes a placeholder, so no half-written year is visible. `uq_public_holidays_date` is the last guard against a duplicate date (platform 4.3). The application user holds `S, I, U, D` on `public_holidays` and `S, I, U` on `holiday_retrievals` (platform 5.6). A failed attempt never reaches step 3.

### 4.5 A year with no holidays

A validated result with an empty list is a success (REQ-HOL-03.6): step 3 deletes the year's rows, `last_success_at` is set, the status is `FRESH`. This differs from `NO_DATA`, where no success ever happened.

## Holiday Shift Flag

`is_holiday_shift(start, holiday_dates, tz)` returns `local_date_of(start, tz) in holiday_dates` (`domain/time_rules.local_date_of`, platform 2.3). Only the start instant is used (REQ-HOL-04.1 to 04.3, 04.8). The flag is never stored (platform 5.3); each read calls `holiday_dates(session, years)` for the years of the slots' start dates and sets the DTO field `is_holiday_shift: bool` of platform 6.2. A change of stored dates shows on the next read and changes no schedule, slot or assignment (REQ-HOL-04.6). With no stored data the set is empty and the flag is false without an error (REQ-HOL-04.7).

| Case (holiday D, `Asia/Jerusalem`) | Start instant | Flag |
| --- | --- | --- |
| Starts D 08:00 | local D 08:00 | true |
| D-1 23:59 | local D-1 23:59 | false |
| D 00:00 | local D 00:00 | true |
| D 22:00 to D+1 06:00 | local D 22:00 | true |
| D-1 22:00 to D 06:00 | local D-1 22:00 | false |
| Start D-1 21:30 UTC | local D 00:30 | true |

Consumers: every response DTO that shows a slot calls `holiday_dates` (weekly-schedule S1 to S3, S11, S12, S7 to S9 results; shift-handoffs H1 to H10, `HandoffSlotRead`; any hours-summary row that shows a slot). A static test of this spec scans the response schemas of `schemas/` (not `mcp_tools.py`) and fails when a model with the fields `start_time`, `end_time` and `required_job_role` has no `is_holiday_shift` field (REQ-HOL-04.4). Visibility is unchanged: the flag is one boolean added to DTOs that already exist for the audience (REQ-HOL-04.5, platform 3.7). The tool results of 7.2 carry no flag (D10).

## Fallback, No-Data Warning and Staleness

### 6.1 The rule (REQ-HOL-05.1, 05.5 to 05.7, 05.10)

`status_of(state, now)` is evaluated per year, on read, from the `holiday_retrievals` row:

1. `state is None` or `state.last_success_at is None`: `NO_DATA`.
2. `not state.last_attempt_succeeded`: `STALE`.
3. `now - state.last_success_at > STALE_AFTER`: `STALE`. `STALE_AFTER` is exactly `timedelta(days=30)`, elapsed UTC seconds (not calendar days, so a daylight saving change does not move it).
4. Otherwise `FRESH`.

| Case (`now` = N) | Result |
| --- | --- |
| Success at N minus 30 d 0 s, last attempt succeeded | `FRESH` (equality is not Stale) |
| Success at N minus 30 d 1 s | `STALE` |
| Success at N minus 29 d 23 h 59 m 59 s | `FRESH` |
| Success 1 day ago, later attempt failed | `STALE` |
| Failed attempt, then a success just now | `FRESH` |
| Failed attempt, nothing ever stored | `NO_DATA` |
| Success time after `now` (clock set back) | `FRESH` |

The fake clock moves the instants in tests (platform 13.3). Nothing runs in the background: staleness exists only when a read computes it (REQ-HOL-05.10).

### 6.2 Payloads (closes the payload part of requirements open question 14)

The payload is the one of platform 6.2, with no added field: `HolidayStatusRead = {"calendar_year": int, "status": "FRESH" | "STALE" | "NO_DATA", "last_success_at": datetime | null}`. `last_success_at` is non-null for `FRESH` and `STALE`, null for `NO_DATA`. The Staleness Indicator is the `STALE` entry and the No-Data Warning is the `NO_DATA` entry. The failure reason is never sent to the browser (it is in the log only). Staff DTOs (`ScheduleStaffRead`, S2 and S3) carry `holiday_status` with one entry per covered year; Employee DTOs have no such field (REQ-HOL-05.12, platform 3.7).

### 6.3 What SCR-21 shows

| Situation | Shift Manager | HR Admin | Employee |
| --- | --- | --- | --- |
| All covered years `FRESH` | Flags only | Flags only | Flags only |
| A year `STALE` | Notice for that year with the last success date, flags from stored data, refresh button | Same notice, no button | Flags only, no notice |
| A year `NO_DATA` | Warning for that year, no flags for it, refresh button | Same warning, no button | No flags for that year, no warning |
| Two years, one `STALE` | One notice for that year only | Same | - |
| Refresh succeeded | Success message, notice for that year gone | - | - |
| Refresh failed | Failure message, stored data kept, the notice or warning of the year shown | - | - |

Notices never disable a control (REQ-HOL-05.11). Texts are in section 10. Implements REQ-HOL-05.3, 05.4, 05.8, 05.9, 05.12, 05.13.

## MCP Server

### 7.1 Transport and authentication

Process, port, SDK options and the middleware are those of platform 7.1; this section adds what the tests and the code need. `mcp_server/auth.py` is a pure ASGI middleware around the whole app: it reads `Authorization`, requires the scheme `Bearer`, hashes the supplied and the configured token with SHA-256 and compares them with `hmac.compare_digest`. A missing, empty or wrong token, a wrong scheme, or more than one `Authorization` header gives `401` with `WWW-Authenticate: Bearer` and the body `{"detail": {"code": "UNAUTHENTICATED", "message": "Missing or invalid token."}}` before the SDK app is called. The rejection has no stack trace, SQL or path (REQ-HOL-08.2, 08.3, 08.5). The check runs before the MCP method is parsed, so a rejected request opens no database session and makes no provider call (REQ-HOL-08.4). The server refuses to start with an empty token (platform 7.1). The compose network placement and the loopback-only port are in platform 7.3 (REQ-HOL-08.6). Kiro uses `.kiro/settings/mcp.json.example` (URL `http://localhost:8001/mcp`, header `Authorization: Bearer replace_with_local_mcp_token`); the real file stays untracked.

### 7.2 The three tools

The tool names are fixed by platform 7.2. All tools carry `readOnlyHint=true` and `destructiveHint=false`; `openWorldHint` is true only for `get_public_holidays`. Descriptions are static text that says what the tool returns and contains no instruction to a model.

```python
# schemas/mcp_tools.py (strict, extra="forbid", frozen)
class HolidayLookupInput:   start_date: date; end_date: date            # 7.3
class HolidayItem:          date: date; name: str                       # shared with schemas/holiday.py
class HolidayLookupOutput:  holidays: list[HolidayItem]                 # sorted by (date, name), possibly empty
class ScheduleCheckInput:   weekly_schedule_id: UUID
class StaffingGapItem:      shift_slot_id: UUID; start_time: datetime; end_time: datetime
                            required_job_role_id: UUID; required_job_role_name: str
class StaffingGapsOutput:   weekly_schedule_id: UUID; lifecycle_state: ScheduleStatus; staffing_gaps: list[StaffingGapItem]
class RuleViolationsOutput: weekly_schedule_id: UUID; lifecycle_state: ScheduleStatus; violations: list[ViolationRead]
class ToolError:            code: Literal["VALIDATION_ERROR", "NOT_FOUND", "PROVIDER_ERROR"]; message: str
```

| Tool | Behavior | Errors | Implements |
| --- | --- | --- | --- |
| `get_public_holidays(start_date, end_date)` | Validate (7.3), one Hebcal request (D7, 4.1), keep and validate items (4.3), return the kept items inside the range, even from two years. Israel only, no region parameter. The same result goes to the backend and to Kiro (the tool has no caller-dependent code). | `VALIDATION_ERROR` before any provider request; `PROVIDER_ERROR` for timeout, unavailable, status other than `200`, invalid data | REQ-HOL-10.1 to 10.14 |
| `check_staffing_gaps(weekly_schedule_id)` | Read-only snapshot (7.4). `lifecycle_state` is the status due at the call: the last entry of `domain.lifecycle.due_transitions(...)` or the stored status when nothing is due. When it is `PUBLISHED` or `LOCKED`, return the slots with no assigned Employee, ordered by `start_time, id`, with the Job Role name; otherwise an empty list. | `VALIDATION_ERROR`, `NOT_FOUND` | REQ-HOL-12.1 to 12.7 |
| `check_rule_violations(weekly_schedule_id)` | Same snapshot. Reads the policy first and once, then the same four reads as `validate_schedule` (rule-engine, Validation Scopes), calls `evaluate_scope` with all assigned slots as scope, maps with `ViolationRead` (rule-engine 7.3). Any lifecycle state. Saves no Validation Finding and blocks nothing. | `VALIDATION_ERROR`, `NOT_FOUND` | REQ-HOL-13.1 to 13.9 |

Error results: `isError: true` and one text content with the JSON of `ToolError` (platform 7.2). Messages are fixed strings chosen by error kind, for example "Invalid input: start_date." They name a field and never echo an input value, so a hostile value cannot return as text (REQ-HOL-11.5 to 11.7). Any unexpected exception (database down, provider code bug) is logged by class only and returned as `PROVIDER_ERROR` with the message "The service could not complete the request." (platform 7.2).

### 7.3 Input validation

Each tool function takes raw arguments (`Any`) and, as its first statement, validates them with the models above, before any session is opened or request is sent (D8, REQ-HOL-11.1, 11.2). Dates must be strings matching `^\d{4}-\d{2}-\d{2}$` that parse as calendar dates. `HolidayLookupInput` also requires: start not after end (REQ-HOL-10.14); both years in 2000 to 2100 (10.12); `(end - start).days + 1 <= 366` (10.13, a range with equal ends is valid). `weekly_schedule_id` must be a canonical UUID string; any other type or text is `VALIDATION_ERROR`, not `NOT_FOUND`. `extra="forbid"` rejects every additional argument, so an argument meant to change data cannot pass (REQ-HOL-09.2). A missing argument is `VALIDATION_ERROR`. The advertised input schema comes from the same models when the pinned SDK allows an explicit schema; otherwise the description names the format (platform R-03, section 13).

### 7.4 Read-only enforcement

Layers that do not depend on the tool code (REQ-HOL-09.5): the MCP database role has `SELECT` only on `job_roles`, `user_job_roles`, `scheduling_policy`, `weekly_schedules`, `shift_slots` and nothing on `users`, `public_holidays`, `holiday_retrievals`, `audit_log_entries` (platform 5.6); the role and the connection default to `default_transaction_read_only = on`; the diagnostics transaction is also `READ ONLY`, `REPEATABLE READ`, so one call sees one snapshot. Code rules, checked by static tests: `mcp_server/` imports no `services/` (platform 2.2, so the settle step of platform 4.5 cannot run), calls no `commit` and no write method, and uses only read methods of `repositories/`. Exactly three tools are registered (REQ-HOL-09.1); an unknown tool name gets an SDK error and changes nothing. `get_public_holidays` stores nothing: the MCP server has no cache and no grant to read or write holiday tables (REQ-HOL-09.4). The due state is computed and returned, never saved, and no audit entry is written (REQ-HOL-09.6).

### 7.5 Parity with the backend

| Tool | Backend counterpart | How equality is kept |
| --- | --- | --- |
| `check_rule_violations` | S10 `validate_schedule` | `domain/rules.evaluate_scope` and `ViolationRead` are shared. The data is loaded by the same repository read methods in the same order (policy, slots of the schedule, assigned slots in the window, qualifications) in the same isolation level. The loading glue exists once in `mcp_server/tools/diagnostics.py` and once in `validation_service`; the parity test (12) guards the two (platform 2.4, REQ-RULE-05.8). |
| `check_staffing_gaps` | S11 | Same condition: status due now is `PUBLISHED` or `LOCKED` and `assigned_employee_id IS NULL`; same order. Fields differ by design (platform 7.2). |
| `lifecycle_state` | settle step | `due_transitions` is the pure function the settle step uses (weekly-schedule 3.2); the tool does not write the result. |

The policy values are those in force when the call starts, read once (REQ-HOL-13.4).

### 7.6 Output privacy

The output models of 7.2 contain employee IDs (`employee_id` inside `ViolationRead`) and no other person field. The MCP role cannot read `users`, so a name, an email or a password hash cannot reach a result, an error or a log (REQ-HOL-14.1 to 14.5). The Job Role name in a gap is a catalogue name, not personal data. The MCP logger (`shiftflow.mcp_server`) records tool name, outcome, error code, duration and the schedule ID; it never records provider text, argument values other than the schedule ID, or the token (platform 3.8). Tests seed marker strings in `full_name`, `email` and `password_hash` and search every result, error and captured log record.

### 7.7 Outbound data minimization

| Hop | Content sent | Not sent | Test |
| --- | --- | --- | --- |
| Backend to MCP | URL, `Authorization` bearer token, tool arguments `start_date` and `end_date` | No year-independent data, no user or schedule data, no region (Israel is fixed on the server) | ASGI stub records the request (REQ-HOL-07.1, 07.3) |
| MCP to Hebcal | The fixed query keys of 4.1 with the two dates | No `Authorization`, no cookie, no header other than `Accept` and `User-Agent`, no schedule or employee data | `httpx.MockTransport` records it (REQ-HOL-07.2 to 07.4) |

A recording test runs all Scheduling Flows and a Manual Refresh with the real `McpHolidayClient` and the real provider code, both transports recorded, and fails when a recorded request contains an Employee name, email, user ID, slot, assignment or schedule detail, or the token in the second hop (NFR-PRIV-03.4). Attribution: Hebcal data is CC BY 4.0 and is listed in `THIRD_PARTY_NOTICES.md` (`tech.md`).

### 7.8 Error codes

| Situation | HTTP or result | Code |
| --- | --- | --- |
| No, empty or wrong token, any path | HTTP `401` | `UNAUTHENTICATED` (body of 7.1) |
| Invalid, missing or extra argument | Error result | `VALIDATION_ERROR` |
| Weekly Schedule not found | Error result | `NOT_FOUND` |
| Provider timeout, unavailable, error status, invalid data, unexpected failure | Error result | `PROVIDER_ERROR` |

No other code is used (REQ-HOL-11.7, NFR-SEC-03.4). No error text contains `Traceback`, `sqlalchemy`, `psycopg`, a file path or SQL (REQ-HOL-08.5, 11.6).

## API Details

### 8.1 P1 `POST /api/v1/public-holidays/refresh`

Roles: Shift Manager (platform 6.4). Audit classification `not_audited` (REQ-HOL-02.11). The service never calls `AuditWriter`.

```python
class RefreshRequest:  calendar_year: int                    # strict int (not bool, not str), 2000 <= value <= 2100, extra="forbid"
class HolidayStatusRead: calendar_year: int; status: Literal["FRESH","STALE","NO_DATA"]; last_success_at: datetime | None
class RefreshRead:     calendar_year: int; outcome: Literal["SUCCEEDED","FAILED"]; holiday_status: HolidayStatusRead
```

| Case | Check stage (platform 3.1) | Response | Implements |
| --- | --- | --- | --- |
| No valid session | 1 | `401 UNAUTHENTICATED` | REQ-HOL-02.6 |
| Missing or invalid `X-CSRF-Token` | 2 | `403 CSRF_FAILED` | REQ-HOL-02.7 |
| Employee or HR Admin | 2 | `403 FORBIDDEN`, no attempt, even with an invalid body | REQ-HOL-02.5, 02.8 |
| Stages 3 to 5 | - | None apply: no path object, no visibility scope, no state (any Lifecycle State is accepted) | REQ-HOL-02.9 |
| Body missing, not JSON, unknown field, `calendar_year` missing, not an integer, below 2000 or above 2100 | 6 | `422 VALIDATION_ERROR` with `fields: [{"field": "calendar_year", "message": ...}]`, no attempt, data unchanged | REQ-HOL-02.4, 02.10 |
| Valid year, attempt stored data | - | `200` `RefreshRead` `outcome: "SUCCEEDED"` | REQ-HOL-02.1, 02.2 |
| Valid year, attempt failed (any Failure Mode, lock timeout of 3.3) | - | `200` `RefreshRead` `outcome: "FAILED"`, stored data unchanged | REQ-HOL-02.3, 03.10 |

The response carries `Cache-Control: no-store` (platform 6.1). A year with no row after a failed attempt is `NO_DATA`. Two refreshes at the same time both return `200` (REQ-HOL-03.10). The response `holiday_status` is read after the write, in a new read-only transaction.

### 8.2 Holiday fields in S2 and S3

| Route | Field | Content | Implements |
| --- | --- | --- | --- |
| S2 `POST /weekly-schedules` | `ScheduleStaffRead.holiday_status` | The list returned by `ensure_years(covered_years(week_start_date))`, one entry per year, ordered by year. Status code and body otherwise equal those of a creation with fresh data (`201`). | REQ-HOL-01, 06.1, REQ-SCHED-01.9 |
| S3 `GET /weekly-schedules/{id}` | `ScheduleStaffRead.holiday_status` | `status_for_years(session, covered_years(week_start), now)` for Shift Manager and HR Admin. `ScheduleEmployeeRead` has no such field. | REQ-HOL-05.3, 05.4, 05.12 |
| S1 to S3, S7 to S9, S11, S12 and handoff DTOs | `is_holiday_shift` on every slot DTO | Section 5 | REQ-HOL-04.4 |

`schedule_service.create` computes the years with `domain.holiday.covered_years` (weekly-schedule design v1.4, 2.5). It passes the result of `ensure_years` into the S2 response and does not read holiday state anywhere else.

## Sequence Diagrams

### 9.1 S2 with a successful retrieval

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager browser
    participant API as Backend S2
    participant HS as HolidayService
    participant DB as PostgreSQL app user
    participant CL as McpHolidayClient
    participant MCP as MCP server
    participant HC as Hebcal
    SM->>API: POST /weekly-schedules (week_start_date)
    API->>DB: BEGIN, insert schedule, COMMIT (L01)
    API->>HS: ensure_years({2026}) outside any transaction
    HS->>DB: read holiday_retrievals (short read-only transaction)
    HS->>CL: fetch_year(2026)
    CL->>MCP: tools/call get_public_holidays, Bearer, 8 s
    MCP->>MCP: token check, validate arguments
    MCP->>HC: GET start, end, i=on, maj=on, mod=on, 5 s
    HC-->>MCP: items
    MCP->>MCP: keep Yom Tov and Yom HaAtzma'ut, validate
    MCP-->>CL: holidays
    CL->>CL: validate again, year check
    CL-->>HS: HolidayLookupResult
    HS->>DB: BEGIN, lock year row (L17), replace dates, set times, COMMIT
    HS->>DB: read statuses (short read-only transaction)
    HS-->>API: [HolidayStatusRead FRESH]
    API-->>SM: 201 ScheduleStaffRead with holiday_status
```

### 9.2 Manual Refresh with Hebcal down

```mermaid
sequenceDiagram
    autonumber
    participant SM as Shift Manager browser
    participant API as Backend P1
    participant HS as HolidayService
    participant CL as McpHolidayClient
    participant MCP as MCP server
    participant HC as Hebcal
    participant DB as PostgreSQL app user
    SM->>API: POST /public-holidays/refresh {calendar_year: 2026}
    API->>API: stages 1 and 2, parse body (stage 6)
    API->>HS: refresh(actor, body)
    HS->>CL: fetch_year(2026)
    CL->>MCP: tools/call get_public_holidays
    MCP->>HC: GET (5 s limit)
    HC--xMCP: no answer in 5 s
    MCP-->>CL: error result PROVIDER_ERROR
    CL-->>HS: HolidayRetrievalFailed(PROVIDER_ERROR)
    HS->>DB: BEGIN, lock year row, mark attempt failed, keep dates, COMMIT
    HS->>DB: read status for 2026
    HS-->>API: RefreshRead FAILED, status STALE
    API-->>SM: 200 outcome FAILED, holiday_status STALE
    Note over SM,DB: public_holidays rows unchanged, no audit entry
```

### 9.3 Kiro calls `check_rule_violations`

```mermaid
sequenceDiagram
    autonumber
    participant K as Kiro IDE
    participant MW as BearerTokenMiddleware
    participant T as tools/diagnostics.py
    participant DB as PostgreSQL MCP read-only user
    participant D as domain rules and lifecycle
    K->>MW: tools/call check_rule_violations, Bearer token
    MW->>MW: constant-time token compare
    MW->>T: forwarded only when valid
    T->>T: validate weekly_schedule_id (strict UUID)
    T->>DB: BEGIN READ ONLY, REPEATABLE READ
    T->>DB: read policy, schedule, slots, assigned slots in window, qualifications
    T->>D: due_transitions(status, week_start, lock_offset, last_slot_end, now)
    T->>D: evaluate_scope(spans, qualifications, policy, tz, all assigned slots)
    D-->>T: sorted Violations
    T->>DB: end transaction, nothing written
    T-->>K: lifecycle_state and violations (employee IDs only)
```

## Screen: Holiday Part of SCR-21

Route `/staff/schedules/:scheduleId` (platform 8.8). Endpoints S3 and P1. Files (`structure.md` naming): `components/HolidayFlag.tsx`, `components/HolidayNotices.tsx`, `api/holidays.ts` (`refreshHolidays(year)` through `apiRequest`), `hooks/useRefreshHolidays.ts`, `types/holiday.ts`. `HolidayFlag` is also used on SCR-10, SCR-11, SCR-12 and SCR-23 (REQ-HOL-04.4).

| Element | Behavior | Implements |
| --- | --- | --- |
| Slot flag | `HolidayFlag` renders the visible text "Public holiday" (a text badge, not only a colour, with `aria-label` "Public holiday") on each slot with `is_holiday_shift` | REQ-HOL-04.4, NFR-ACC-01 |
| Notice for `STALE` | In a `role="status"` region, one paragraph per year: "Holiday data for 2026 may be out of date. The last update was on 14 Nov 2026. Holiday flags use the stored data." Date in the business time zone (`business_timezone` of the DTO). | REQ-HOL-05.3 |
| Warning for `NO_DATA` | "No holiday data is stored for 2027, so holiday shifts are not flagged for that year." | REQ-HOL-05.9 |
| Refresh button (Shift Manager only) | One button per covered year in `holiday_status`, label "Refresh holidays 2026", a native `button`. Disabled while the mutation runs. Rendered when the year is `FRESH` too (REQ-HOL-02.1). | REQ-HOL-02.1 |
| HR Admin | Same notices, no button (`canRefresh` false) | REQ-HOL-05.13 |
| Employee | `holiday_status` is absent, so `HolidayNotices` is not rendered; only flags show | REQ-HOL-05.12 |
| Result message | `role="status"` after P1: success "Holiday data for 2026 was updated." Failure "Holiday data for 2026 could not be updated. The stored data is still in use." A `422` or `403` uses `ErrorSummary` (platform 8.5). | REQ-HOL-02.2, 02.3 |
| After P1 | The mutation invalidates `['weekly-schedules','detail',id]` and `['hours-summaries']`, so notices, flags and Holiday Shift counts refetch (platform 8.3). No polling. | REQ-HOL-04.6, 05.8 |
| Non-blocking | No dialog, no disabled slot, publish or assignment control because of a notice | REQ-HOL-05.11 |

Every control is keyboard reachable and has a visible label (NFR-ACC-01, 02). Focus stays on the refresh button after the result message appears.

## Error Handling

| Failure | Detected by | Handling | What the caller sees | Section |
| --- | --- | --- | --- | --- |
| Hebcal timeout, error status, redirect, invalid data | `provider.py` | Whole response rejected, nothing stored | MCP error result `PROVIDER_ERROR` | 4.3, 7.8 |
| MCP server down, token rejected, call over 8 s, result invalid | `McpHolidayClient` | `HolidayRetrievalFailed(reason)`, failed attempt recorded, stored dates kept | S2 `201` or P1 `200` with `holiday_status` `STALE` or `NO_DATA` | 3.3, 3.4 |
| Lock timeout while storing | `HolidayService._attempt` | Attempt ends as not stored, logged | P1 `200` `FAILED`, never `409` | 3.3 |
| Invalid P1 body | `Deferred.parse()` | Nothing stored, no attempt | `422 VALIDATION_ERROR` | 8.1 |
| Wrong token on the MCP server | `BearerTokenMiddleware` | Rejected before any tool | HTTP `401` | 7.1 |
| Invalid tool input, unknown schedule | Tool functions | Error result, nothing read | `VALIDATION_ERROR`, `NOT_FOUND` | 7.2, 7.3 |
| Database down inside a diagnostic tool | Tool functions | Logged by class only | `PROVIDER_ERROR`, generic message | 7.2 |

## Correctness Properties

No property-based testing library is added (platform, Correctness Properties; `tech.md` change control). Each property is a universal statement checked by a parametrized pytest test over an explicit table or an exhaustive enumeration.

### Property 1: A failed attempt never changes stored dates

For every Failure Mode (provider timeout, provider error, invalid data, MCP unreachable, token rejected, call over 8 s, lock timeout) and every prior state (`NO_DATA`, `FRESH`, `STALE`), after the attempt `public_holidays` holds the same rows as before and the status is `STALE` (rows stored) or `NO_DATA` (none stored).

**Validates: Requirements REQ-HOL-02.3, REQ-HOL-03.3, REQ-HOL-05.2, REQ-HOL-05.9, NFR-REL-01.3.**

### Property 2: Success replaces exactly one year

For every pair of a stored year state and a validated result (including an empty result), after success the stored dates of that year equal the merged result dates, every other year is unchanged, each date appears once, and the status is `FRESH`.

**Validates: Requirements REQ-HOL-03.2, REQ-HOL-03.5, REQ-HOL-03.6, REQ-HOL-03.8, REQ-HOL-01.5.**

### Property 3: Status follows the rule

For every combination of `last_success_at` (absent, N minus 29 d 23 h 59 m 59 s, 30 d, 30 d 1 s, after N) and `last_attempt_succeeded`, `status_of` equals the reference table of 6.1.

**Validates: Requirements REQ-HOL-05.1, REQ-HOL-05.5, REQ-HOL-05.6, REQ-HOL-05.7, REQ-HOL-01.9.**

### Property 4: Flag from the local start date

For every start instant in the boundary table of 5 and for every Sunday-start week of the year 2026, `is_holiday_shift` equals "the local start date is in the set", whatever the end instant.

**Validates: Requirements REQ-HOL-04.1, REQ-HOL-04.2, REQ-HOL-04.3, REQ-HOL-04.8.**

### Property 5: Covered years are the years of the seven dates

For every Sunday from 2000-01-02 to 2100-12-26, `covered_years` equals the set of years of its seven dates and has one or two elements.

**Validates: Requirements REQ-HOL-01.1, REQ-HOL-01.4.**

### Property 6: Holiday data never changes a schedule result

For the same Weekly Schedule and the three holiday states (none, stale, fresh), `validate_schedule`, `due_transitions` and the S2 status and lifecycle outcome are equal.

**Validates: Requirements REQ-HOL-06.1, REQ-HOL-06.2, REQ-HOL-06.3, REQ-HOL-06.6, NFR-REL-01.1, NFR-REL-01.4.**

### Property 7: The MCP server never writes

For each tool and each input class (valid, invalid, unknown schedule, each lifecycle state including one with a due transition, extra argument, unknown tool), a hash of every table before and after the call is equal, and a DML statement through the MCP database user fails.

**Validates: Requirements REQ-HOL-09.1, REQ-HOL-09.2, REQ-HOL-09.3, REQ-HOL-09.5, REQ-HOL-09.6, REQ-HOL-13.7, NFR-SEC-01.8.**

### Property 8: Diagnostics equal the backend

For every dataset of the parity table (no Violation, each of R1 to R4, several at once, a neighbour in an adjacent week, each lifecycle state), the Violations of `check_rule_violations` equal those of S10 and the gaps of `check_staffing_gaps` equal those of S11.

**Validates: Requirements REQ-HOL-12.1, REQ-HOL-13.1, REQ-HOL-13.2, REQ-HOL-13.4, REQ-HOL-13.8.**

### Property 9: The token gates everything

For every tool, the path `/mcp`, an unknown path, and each token fault (missing, empty, wrong, wrong scheme), the answer is `401` and the counters of tool calls, database sessions and provider requests stay zero.

**Validates: Requirements REQ-HOL-08.1, REQ-HOL-08.2, REQ-HOL-08.3, REQ-HOL-08.4, NFR-SEC-01.7.**

### Property 10: Any invalid response is rejected whole

For every single-field mutation of the valid recorded response (wrong type, bad date, date outside the range or the year, missing field, name over 200 characters, oversize body, non-JSON), the tool returns `PROVIDER_ERROR` with no data and the backend stores nothing.

**Validates: Requirements REQ-HOL-03.1, REQ-HOL-03.3, REQ-HOL-03.4, REQ-HOL-10.7, REQ-HOL-11.3, REQ-HOL-11.4.**

## Testing Strategy

Names carry IDs (platform 13.5), for example `test_req_hol_05_6_exactly_30_days_is_not_stale`. Data comes from `backend/tests/factories.py`, `backend/seeds/` and recorded Hebcal responses in `backend/tests/fixtures/hebcal/` (2026 full year, the 2026-12-27 to 2027-01-02 week, an empty answer, two events on one date), which contain no personal data. No test reaches the network (NFR-REL-02).

| Level | Cases | Implements |
| --- | --- | --- |
| Unit, `domain/holiday.py` | The tables of 5 and 6.1 with `FakeClock` (second before, at and after 30 days); `covered_years` for all Sundays 2000 to 2100; `merge_holidays` (same date twice, equal names, 200-character limit); `is_valid_year` (1999, 2000, 2100, 2101, `True`) | REQ-HOL-01.1, 04, 05; Properties 3 to 5 |
| Unit, `provider.parse_hebcal` | Recorded fixtures: each item class of 4.1 (counts or not), `title_orig` against U+2019, ignored categories without inspection, mutated fields, extra fields dropped, name cleaning and the 200 limit, range edges | REQ-HOL-03.1, 03.3, 10.7, 10.10, 11.3, 11.4; Property 10 |
| Unit, request validation | `RefreshRequest` at 1999, 2000, 2100, 2101, `"2026"`, `true`, `null`, missing; `HolidayLookupInput` table of REQ-HOL-10 (not a date, wrong format, end before start, 366 and 367 days, years 1999 to 2101, equal ends) | REQ-HOL-02.4, 02.10, 10.8 to 10.14, 11.2 |
| Unit, client and provider with stubs | `StubHolidayLookup` and an in-process ASGI stub of the MCP server for each Failure Mode with millisecond limits; `httpx.MockTransport` for the provider: answer at 0.5 of the limit passes, an answer that never arrives gives `PROVIDER_ERROR` after one request (the exact 5.000 s tie cannot be timed; the rule "not arrived when the deadline fires" is the design) | REQ-HOL-06.4, 06.5, 06.7, 10.4 to 10.6 |
| Integration, S2 | Fresh, never retrieved, stale, two-year week with one year failing, rejected request (`409`, `422`) makes no attempt, the response status equals the success case in every Failure Mode and stays under 9 s, no `5xx` | REQ-HOL-01.1 to 01.10, 06.1, 06.2, NFR-REL-01 |
| Integration, P1 | `200` success and failed outcome, `422` cases, `403` Employee and HR Admin with an invalid body, `401`, `CSRF_FAILED`, check order, any Lifecycle State, no audit row | REQ-HOL-02.1 to 02.11 |
| Integration, L17 | Two attempts for one year held with `core.probes.after_lock`: both finish, the last committed data stays, neither returns an error; lock timeout gives `FAILED` and no `409`; two years do not block each other | REQ-HOL-03.9, 03.10; platform 13.4 |
| Integration, flags | Slot DTOs of S1 to S3, S11, S12 and the handoff DTOs show `is_holiday_shift`; no data gives false; a refresh changes the flag on the next read and no schedule row; schema scan of 5 | REQ-HOL-04.4 to 04.7 |
| Integration, visibility | `holiday_status` present for Shift Manager and HR Admin, absent for Employee | REQ-HOL-05.3, 05.4, 05.12 |
| MCP tool tests (ASGI app in process) | Token cases on every tool and an unknown path with spy counters; input tables; unknown tool and `tools/list` showing three names; extra argument rejected; read-only user DML and `users` read fail; table hashes unchanged; due `LOCKED` and `COMPLETED` returned and not saved; `NOT_FOUND`; marker-string privacy search of results, errors and logs; no `commit` and no `services/` import (static) | REQ-HOL-08 to 14; Properties 7, 9 |
| Parity | The same database state through S10 and S11 and through the two diagnostic tools (Property 8); policy changed between two calls changes both equally | REQ-HOL-12.1, 13.4 |
| Outbound recording | Both transports recorded during all Scheduling Flows and P1 (7.7) | REQ-HOL-07.1 to 07.4, NFR-PRIV-03.4 |
| Offline guard | `conftest.py` socket guard of platform 13.3 fails any non-local connection; the whole suite passes with it | NFR-REL-02 |
| Frontend unit (vitest) | `HolidayNotices` for each status and role flag, no button for HR Admin, flag text, button disabled while pending | REQ-HOL-05.3, 05.9, 05.11, 05.13 |
| Playwright (Chromium) | `REQ-HOL-02.1, 02.3, 05.3, 05.8, 05.13 a Shift Manager refreshes holidays, then a failed refresh keeps the flags and shows the notice, and the HR Admin sees the notice without a button`: run with the Compose override `frontend/e2e/docker-compose.e2e.yml` (platform 9.1, End-to-end override). Its service `hebcal-stub` serves the recorded responses of `frontend/e2e/hebcal-fixtures/`, and `HEBCAL_API_BASE_URL` points to it. The stub ignores the query string and returns one recorded response, a Hebcal answer for the year 2099, so the journey creates the week of Sunday 2099-01-04 and does not depend on today's date. Steps: log in as a seeded Shift Manager, create that week, press "Refresh holidays 2099", read the success message and the flags, stop `hebcal-stub` (Hebcal down), press the button again, read the failure message, the notice and the unchanged flags, then log in as HR Admin and check that the notice shows and no button exists. | REQ-HOL-02, 05 |

**Boundary review (requirements question 15).** Use the [workspace Skill](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/skills/shift-rule-boundary-builder/SKILL.md) with §§5 and 6.1 to check local start dates, cache age and failed retrievals. Keep the approved tables until the review is complete.

## Open Questions

Questions 1 and 2 were closed in v1.1 (weekly-schedule design v1.4, 2.5; platform design v1.8, 9.1). The numbers of the two remaining questions are kept.

3. **Deferred to the MCP spike (platform R-03).** The pinned SDK decides three details: whether a tool may advertise an explicit input schema while it validates raw arguments itself (D8), how an `isError` result is exposed to the client, and how HTTP `401` from the middleware reaches the client code (`ExceptionGroup`). The design states the required behavior; a spike with the pinned version fixes the code, and a difference that touches this design is recorded in a new version.
4. **Deferred to the first recorded response.** The titles and flags of 4.1 come from Hebcal output of 2026-12-13. If a later recorded year differs (for example a different title for Yom HaAtzma'ut), only `MODERN_PUBLIC_HOLIDAY_TITLES` and the fixtures change; the requirements do not.
