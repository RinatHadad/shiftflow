Version: 1.2

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-13 | Cross-check of all nine designs: baseline is platform design v1.9; no content change. | Final consistency check before the Design milestone (ai-review-log #36). |
| 2026-12-12 | Updated to platform design v1.3 (1.1). Open Questions 1 to 3 removed; references in 2.7 and 3.4 now cite platform 2.2 and 3.6 v1.3. Section 6: all eleven seed account names replaced with invented names. Section 7.2: sentence about failed login attempts replaced. | Team decisions on the review of v1.0. |
| 2026-12-12 | Initial design of Authentication and Role-Based Access (requirements v1.1, platform design v1.2 as baseline). | Design milestone for the `auth-and-roles` specification. |

# Design Document: Authentication and Role-Based Access

## Overview

### 1.1 What this spec owns

This design implements `.kiro/specs/auth-and-roles/requirements.md` v1.1 (`REQ-AUTH-01` to `REQ-AUTH-13`). Architecture, check stages, error classes, tables, routes and the test approach come from `.kiro/specs/platform/design.md` v1.9 and are cited as "platform 3.4", not repeated. This spec adds only what platform leaves open:

- the exact lockout arithmetic and its equality cases (`domain/lockout.py`, section 3);
- the signatures of `core/security.py`, `services/auth_service.py`, the two repositories and the routes A1 to A4 (section 2);
- the login, logout and CSRF flows in detail, and the equal-response rule (section 4);
- the account state read on every request (section 5), the seed accounts (section 6) and the screens SCR-01 to SCR-04 with the Privacy Notice wording (section 7).

It adds no table, column, route, role, environment variable, dependency or error code. Requirements open questions 2, 3 and 12 are closed by platform 3.4; their remaining details are in 2.5 and 4.2. Open question 14 and platform Q-07 are closed in 7.2.

### 1.2 What platform already decides

| Topic | Platform section | Used here as |
| --- | --- | --- |
| Check stages and how order is enforced (`ShiftFlowRoute`, `CheckPipeline`) | 3.1, 3.2 | Stage 1 `AUTHENTICATION`, stage 2 `CSRF_AND_ROLE` |
| Cookie names, JWT claims, CSRF double submit, login algorithm, response bodies, health | 3.4 | Baseline of sections 3 and 4 |
| CORS middleware | 3.5 | Section 4.5 |
| Error classes and body | 3.6 | `InvalidCredentialsError`, `AuthenticationError`, `CsrfError`, `ForbiddenError` |
| Application log | 3.8 | Section 4.1 (log lines) |
| Lock `L16` (user row `GUARD_EXCLUSIVE`) | 4.2 | Section 3.4 |
| Tables `users`, `failed_logins`; grants; seed | 5.3, 5.6, 5.7, 9.4 | Sections 3.2 and 6 |
| Routes A1 to A4 and the route table | 6.4, 6.5 | Section 2.6, 9 |
| Routing per role, API client, privacy link, screens | 8.2, 8.4, 8.7, 8.8 | Section 7 |

### 1.3 Requirement coverage

| Requirement | Designed in |
| --- | --- |
| REQ-AUTH-01 Login with Seeded Accounts | 2.4, 3.2, 4.1, 6, 7.1 |
| REQ-AUTH-02 Generic Login Failure | 3.3, 4.5, 7.1 |
| REQ-AUTH-03 Brute-Force Lockout | 3 (all) |
| REQ-AUTH-04 Session Cookie and Expiry | 2.1, 4.1, 4.6 |
| REQ-AUTH-05 CSRF Protection | 2.1, 4.4 |
| REQ-AUTH-06 CORS | 4.5 |
| REQ-AUTH-07 Logout | 4.2, 7.3 |
| REQ-AUTH-08 Current-User Endpoint | 2.5, 4.2 |
| REQ-AUTH-09 Password Protection | 2.1, 4.1, 6 |
| REQ-AUTH-10 Authentication Required | 2.6, 2.7, 4.4, 5 |
| REQ-AUTH-11 Role-Based Access Control | 2.7, 5 |
| REQ-AUTH-12 Order of Failing Checks | 2.7, Property 1 |
| REQ-AUTH-13 Privacy Notice | 7.2 |

## Architecture

Placement follows `structure.md` and platform 2.2. The credential check and the lockout rule live in `domain/` and `services/`; the session check is in `core/` and reaches the User through a resolver injected by `main.py` (2.7).

```mermaid
flowchart LR
    SPA[SPA] --> RT[core ShiftFlowRoute: stages 1 and 2]
    RT -->|decode_session, check_csrf| SEC[core/security.py]
    RT -->|actor resolver| AS[services/auth_service.py]
    SPA --> AUTH[api/auth.py, api/health.py]
    AUTH --> AS
    AS --> LK[domain/lockout.py]
    AS --> UR[repositories: user, failed_login]
    UR --> DB[(users, failed_logins)]
```

## Data Models

No new table, column or constraint. Used from platform 5.3: `users` (read and written; `uq_users_email`, `ck` on role, lower-case email) and `failed_logins` (`ix_failed_logins_user_id_attempted_at`). Python value types are in 2.1, 2.2 and 2.5. Implements REQ-AUTH-01, 03, 09.

## Components and Interfaces

Layers follow platform 2.2. `domain/` takes `now` as an argument and imports nothing but the standard library.

### 2.1 `core/security.py` (platform 2.3; REQ-AUTH-04, 05, 09)

Platform names the module, not its functions. This spec fixes them. Argon2 and JWT parameters are those of platform 3.4.

```python
@dataclass(frozen=True, slots=True)
class SessionClaims: user_id: UUID; issued_at: int; expires_at: int; csrf_hash: str
@dataclass(frozen=True, slots=True)
class IssuedSession: token: str; csrf_token: str; expires_at: datetime; max_age_seconds: int
@dataclass(frozen=True, slots=True)
class Actor: id: UUID; system_role: SystemRole          # the only identity services receive

def hash_password(plain: str) -> str                                  # PasswordHasher() defaults, Argon2id
def verify_password(password_hash: str, plain: str) -> bool           # False on mismatch, never raises on mismatch
def verify_dummy(plain: str) -> None                                  # verifies against DUMMY_HASH, result discarded
def issue_session(user_id: UUID, now: datetime, *, key: str, algorithm: str, expire_minutes: int) -> IssuedSession
def decode_session(token: str | None, now: datetime, *, key: str, algorithm: str) -> SessionClaims  # raises AuthenticationError
def check_csrf(header: str | None, cookie: str | None, claims: SessionClaims) -> None               # raises CsrfError
```

- `DUMMY_HASH` is computed once at import with the same `PasswordHasher()` and a random string, so its cost equals a real verification (4.5). It is not a credential.
- `issue_session`: `issued_at = int(now.timestamp())` (fraction dropped), `expires_at = issued_at + expire_minutes * 60`, fixed for the token (REQ-AUTH-04.4, 04.8). A new CSRF token comes from `secrets.token_urlsafe(32)` (REQ-AUTH-05.1) and only its SHA-256 hex goes into the token.
- `decode_session`: `jwt.decode` with `algorithms=[algorithm]`, `verify_exp=False`, required claims `sub`, `iat`, `exp`, `csrf`. Any `PyJWTError`, a missing cookie, an empty value, a non-integer `exp` or a `sub` that is not a UUID raises `AuthenticationError`. Then `int(now.timestamp()) >= expires_at` raises the same error (REQ-AUTH-04.6, 04.7, 04.9, 10.4, 10.5).
- `check_csrf`: both values must be present and non-empty; `header == cookie` and `sha256(header) == csrf_hash` are compared with `hmac.compare_digest` on UTF-8 bytes, so a non-ASCII header gives `CsrfError`, not `TypeError`.
- Messages (English, fixed): `AuthenticationError` "Authentication required.", `CsrfError` "The security token is missing or invalid.", `ForbiddenError` at stage 2 "You do not have permission to perform this action.". They never name the cause (REQ-AUTH-10.7).

### 2.2 `domain/lockout.py` (REQ-AUTH-03)

```python
LOCKOUT_WINDOW: Final = timedelta(minutes=15)       # fixed by security-policies.md, no environment variable
LOCKOUT_DURATION: Final = timedelta(minutes=15)
LOCKOUT_MAX_FAILURES: Final = 5

@dataclass(frozen=True, slots=True)
class FailureDecision: failure_count: int; locked_until: datetime | None   # None = not locked by this failure

def is_locked(locked_until: datetime | None, now: datetime) -> bool                    # locked_until is not None and now < locked_until
def counts_in_window(attempted_at: datetime, now: datetime) -> bool                    # now - LOCKOUT_WINDOW < attempted_at <= now
def evaluate_failure(previous_attempts: Iterable[datetime], now: datetime) -> FailureDecision
```

All datetimes must be aware (`ValueError` otherwise). `evaluate_failure` counts `previous_attempts` that satisfy `counts_in_window`, adds the current attempt, and returns `locked_until = now + LOCKOUT_DURATION` when the count is at least `LOCKOUT_MAX_FAILURES`.

### 2.3 Repositories (module map, platform 2.4; no commit, no business decision)

| Module | Functions | Implements |
| --- | --- | --- |
| `repositories/user_repository.py` | `lock_by_email(session, email: str) -> User \| None` (`SELECT ... FOR NO KEY UPDATE` through `lock_guard`, mode `GUARD_EXCLUSIVE`, calls `after_lock`); `get_by_id(session, user_id: UUID) -> User \| None` (no lock); `set_locked_until(session, user_id: UUID, value: datetime \| None) -> None`; `count(session) -> int`; `add(session, *, full_name, email, password_hash, system_role) -> User`; `ping(session) -> None` (`SELECT 1`); `UserDirectory.display_names` (platform 3.7) | REQ-AUTH-01, 03, 10.11, 11.10 |
| `repositories/failed_login_repository.py` | `attempts_after(session, user_id: UUID, after: datetime) -> list[datetime]` (`attempted_at > after`); `delete_not_after(session, user_id: UUID, cutoff: datetime) -> None` (`attempted_at <= cutoff`); `add(session, user_id: UUID, attempted_at: datetime) -> None`; `delete_all(session, user_id: UUID) -> None` | REQ-AUTH-03.7, 03.8 |

Both use the grants of platform 5.6 (`users` S, I, U; `failed_logins` S, I, D). `password_hash` is read only inside `auth_service.login`; no mapper copies it into a DTO (platform 3.7, REQ-AUTH-09.3).

### 2.4 `services/auth_service.py` (REQ-AUTH-01 to 04, 07, 08, 10, 11)

```python
class AuthService:
    def __init__(self, uow: UnitOfWork, clock: Clock, settings: Settings) -> None: ...
    def login(self, *, email: str, password: str) -> LoginSession          # raises InvalidCredentialsError
    def resolve_actor(self, user_id: UUID) -> Actor | None                 # None: missing or inactive user
    def current_user(self, *, actor: Actor) -> MeRead
    def check_database(self) -> None                                       # health check; any failure propagates
@dataclass(frozen=True, slots=True)
class LoginSession: me: MeRead; issued: IssuedSession
```

- `login` runs the algorithm of platform 3.4 with the arithmetic of section 3. It reads `clock.now()` once. The transaction is opened with the default isolation (`READ COMMITTED`), never `REPEATABLE READ` (3.4). Failures are committed first and `InvalidCredentialsError` is raised after the transaction block ends (platform 4.1 rule 3).
- `resolve_actor` opens a short `read_only` transaction and reads the row without a lock (section 5).
- `check_database` exists because the module map has no health service; it calls `UserRepository.ping`. No other service is involved.

### 2.5 DTOs in `schemas/auth.py` (strict, `extra="forbid"`, platform 6.1)

| DTO | Fields | Notes |
| --- | --- | --- |
| `LoginRequest` | `email: str` (1 to 254 chars), `password: str` (1 to 256 chars) | Parsed with `DeferredBody` at stage 6. The identifier is normalised with `strip().lower()` (REQ-AUTH-01.7); the password is never trimmed. A missing or empty field gives `422 VALIDATION_ERROR` and is not a Failed Login Attempt. The length limit on the password bounds Argon2 work. |
| `MeRead` | `id: UUID`, `full_name: str`, `system_role: SystemRole` | Fixed by platform 3.4. No email, no hash (REQ-AUTH-01.6, 08.2, 08.3). Used by login and `/auth/me`. |
| `HealthRead` | `status: Literal["ok"]` | Nothing else is exposed (platform 3.4). |

### 2.6 Routes (`api/auth.py`, `api/health.py`; platform 6.4)

| ID | Route | `roles` | Handler | Implements |
| --- | --- | --- | --- | --- |
| A1 | `GET /health` | `public=True` | `service.check_database()`, returns `HealthRead` (`200`) | REQ-AUTH-10.1 |
| A2 | `POST /auth/login` | `public=True` | parse `LoginRequest`, `service.login`, set two cookies, return `MeRead` (`200`) | REQ-AUTH-01, 02, 03, 05.6, 10.2 |
| A3 | `POST /auth/logout` | all three roles | clear two cookies, return `204` | REQ-AUTH-07 |
| A4 | `GET /auth/me` | all three roles | `service.current_user(actor=request.state.actor)` | REQ-AUTH-08 |

Handlers only map results to responses (`structure.md`). Cookies are set with `response.set_cookie(..., httponly=True/False, samesite="lax", secure=settings.COOKIE_SECURE, path="/", max_age=...)` as platform 3.4 lists them.

### 2.7 How the System Role guard of every route uses the current-user dependency

1. `core/routing.ShiftFlowRoute` runs stage 1 before parsing: `decode_session` (2.1), then the **actor resolver**, then stage 2.
2. `core/` may not import `services/`, and may import only `domain/enums.py` from `domain/` (`SystemRole`, in `core/routing.py` and `core/security.py`; platform 2.2 v1.3). The resolver is therefore a callable `Callable[[UUID], Actor | None]` that `main.py` stores in `app.state.actor_resolver`, bound to `AuthService.resolve_actor`. `ShiftFlowRoute` calls it and raises `AuthenticationError` on `None`.
3. Stage 2 for a state-changing method calls `check_csrf`, then tests `actor.system_role in route.roles`; a miss raises `ForbiddenError(stage=2)`. A public route skips both stages.
4. The route stores `request.state.actor` (`Actor`). Services receive only this value and never a user ID or role from the client (REQ-AUTH-11.5, 11.6). This replaces the `Depends(require_role(...))` example of `security-policies.md` with the same effect: no route exists without `roles` or `public=True` (platform 3.2 item 1, REQ-AUTH-11.1, 11.7).
5. The same code path serves every client, with or without a browser (REQ-AUTH-11.7).

Implements: REQ-AUTH-10.3 to 10.5, 10.8 to 10.10, REQ-AUTH-11.1 to 11.3, 11.5 to 11.8, REQ-AUTH-12.

## 3. Lockout Algorithm (REQ-AUTH-03)

### 3.1 Rules and equality cases

All instants come from `clock.now()`. Let `now` be the time of a login request and `T` the time of a failure that locked the account.

| Question | Decision | Test instant | Implements |
| --- | --- | --- | --- |
| Is a stored failure inside the window? | `now - 15 min < attempted_at <= now`. A failure exactly 15 min 00 s old is outside. | age 14:59 counts, 15:00 and 15:01 do not | REQ-AUTH-03.8 |
| Does the current failure count? | Yes. The 5th counted failure (4 earlier + current) locks. | 4th: no lock, 5th: lock | REQ-AUTH-03.1, 03.2 |
| Lock time | `locked_until = now + 15 min`, `now` read at the start of the 5th attempt. | | REQ-AUTH-03.2 |
| Is the account locked? | `now < locked_until`. | `T+14:59` locked, `T+15:00` not locked, `T+15:01` not locked | REQ-AUTH-03.4 to 03.6 |
| Correct password at `locked_until` | Login succeeds. | `T+15:00` | REQ-AUTH-03.4 |
| Wrong password at `locked_until` | Counted as a failure; the failure that locked at `T` is exactly 15 min old and outside the window, so the count is 1. | | REQ-AUTH-03.8 |

The strict edge is also what makes the counter start again after a lock: the 5th failure at `T` and the four before it are all outside the window at `T + 15 min`.

### 3.2 What is stored and deleted

| Event | `failed_logins` | `users.locked_until` |
| --- | --- | --- |
| Wrong password, account not locked | delete rows with `attempted_at <= now - 15 min`; read rows `> now - 15 min`; decide; insert one row with `attempted_at = now` | set to `now + 15 min` if the decision locks, otherwise unchanged |
| Correct password, not locked | delete all rows of the User (REQ-AUTH-03.7) | set to `NULL` |
| Any attempt while locked (right or wrong password) | unchanged | unchanged (REQ-AUTH-03.9, 03.10) |
| Unknown identifier | no row exists to write (REQ-AUTH-03.11) | none |
| Deactivated User | unchanged (REQ-AUTH-03.12) | unchanged |

An expired `locked_until` stays in the row until the next successful login or the next lock; `is_locked` ignores it. Rows are never deleted by anything else (no scheduler, ADR-004).

### 3.3 Branches and responses (REQ-AUTH-02, 03)

| Order | Condition (after `lock_by_email`) | Password work | Stored | Response |
| --- | --- | --- | --- | --- |
| 1 | no User with that email | `verify_dummy` | nothing | `401 INVALID_CREDENTIALS` |
| 2 | `is_active` is false | `verify_dummy` | nothing | same |
| 3 | `is_locked(locked_until, now)` | `verify_dummy` | nothing | same |
| 4 | `verify_password` is false | the real verification | failure row, maybe `locked_until` | same |
| 5 | `verify_password` is true | the real verification | resets (3.2) | `200 MeRead` and cookies |

Every `401` carries `{"detail": {"code": "INVALID_CREDENTIALS", "message": "Invalid credentials"}}` and no `Set-Cookie` (REQ-AUTH-02.1 to 02.7).

### 3.4 Concurrency under L16

`lock_by_email` takes the user row `FOR NO KEY UPDATE` before any other statement, so login attempts for one account run one after the other (platform 4.2, L16). Each waiting attempt then reads `failed_logins` and `locked_until` after the winner has committed (`READ COMMITTED`, statement-level snapshot). Two parallel wrong attempts at 4 failures therefore give one lock, and the second attempt sees the lock and stores nothing. The lock hold time is one Argon2 verification (tens of milliseconds), far below the 3-second `lock_timeout`.

If the lock wait still times out (`55P03`), `login` returns the generic `401 INVALID_CREDENTIALS` and stores nothing, instead of the `409` that platform 3.6 maps for other routes (the login-route exception of platform 3.6 v1.3). A `409` could only occur for an existing account, so it would reveal that the account exists (REQ-AUTH-02.6). The cost is that a request flood on one account can leave a few attempts uncounted; the flood is still serialised by the lock and the 5-failure limit is not exceeded.

### 3.5 Worked timeline (default policy, all times 10:xx:00 on one day)

| Time | Attempt | Window `(now - 15 min, now]` holds | Count | Result | `locked_until` |
| --- | --- | --- | --- | --- | --- |
| 10:00 | wrong | none before | 1 | 401 | none |
| 10:03 | wrong | 10:00 | 2 | 401 | none |
| 10:07 | wrong | 10:00, 10:03 | 3 | 401 | none |
| 10:09 | wrong | 10:00, 10:03, 10:07 | 4 | 401 | none |
| 10:15 | wrong | 10:03, 10:07, 10:09 (10:00 is exactly 15:00 old, outside) | 4 | 401 | none |
| 10:16 | wrong | 10:03, 10:07, 10:09, 10:15 | 5 | 401, lock | 10:31 |
| 10:20 | correct | not read | - | 401, nothing stored | 10:31 |
| 10:20:30 | wrong | not read | - | 401, not counted | 10:31 |
| 10:30:59 | correct | not read | - | 401 | 10:31 |
| 10:31 | correct | | - | `200`, rows deleted | `NULL` |

## 4. Login, Logout and Current User

### 4.1 Successful login (REQ-AUTH-01, 04, 09)

```mermaid
sequenceDiagram
    autonumber
    participant SPA as Browser SPA
    participant API as api/auth.py
    participant S as AuthService
    participant DB as PostgreSQL
    SPA->>API: POST /api/v1/auth/login {email, password}
    API->>API: parse LoginRequest, normalise email
    API->>S: login(email, password)
    S->>DB: BEGIN, SELECT user FOR NO KEY UPDATE (by email)
    S->>S: now = clock.now(), not locked, is_active
    S->>S: verify_password (Argon2id)
    S->>DB: DELETE failed_logins of user, locked_until = NULL, COMMIT
    S->>S: issue_session(user_id, now)
    S-->>API: LoginSession
    API-->>SPA: 200 MeRead, Set-Cookie shiftflow_session (HttpOnly), Set-Cookie shiftflow_csrf
```

Log lines (platform 3.8, logger `shiftflow.security`): `login_succeeded` with `user_id`. For a failure the message is `login_failed reason=<unknown_account|inactive|locked|wrong_password>`, with `user_id` only when the account exists. The email, password and tokens are never passed to a logger (REQ-AUTH-09.4). Nothing is written to the Audit Log (REQ-AUTH-01.8).

### 4.2 Logout and current user (REQ-AUTH-07, 08)

- `POST /auth/logout` (A3): stages 1 and 2 have passed, so a request with no valid session gives `401` and one with a bad CSRF header gives `403 CSRF_FAILED` before the handler runs (REQ-AUTH-05.7, 07.3). The handler sets both cookies to an empty value with `Max-Age=0` and the same `Path`, `SameSite`, `Secure` attributes as at login, and returns `204`. Nothing is stored, so an old token stays valid until its expiry if someone kept a copy (REQ-AUTH-07.2).
- `GET /auth/me` (A4): returns `MeRead` built from the row read at stage 1 (section 5), so it needs no second query and never shows another User (REQ-AUTH-08.1 to 08.4).

### 4.3 Failed login that locks the account (REQ-AUTH-03.2)

```mermaid
sequenceDiagram
    autonumber
    participant SPA as Browser SPA
    participant API as api/auth.py
    participant S as AuthService
    participant L as domain/lockout.py
    participant DB as PostgreSQL
    SPA->>API: POST /auth/login (5th wrong password within 15 minutes)
    API->>S: login(email, password)
    S->>DB: BEGIN, SELECT user FOR NO KEY UPDATE
    S->>S: not locked, active, verify_password is false
    S->>DB: DELETE failed_logins where attempted_at <= now - 15 min
    S->>DB: SELECT attempted_at where attempted_at > now - 15 min (4 rows)
    S->>L: evaluate_failure(rows, now)
    L-->>S: failure_count 5, locked_until now + 15 min
    S->>DB: INSERT failure row, UPDATE locked_until, COMMIT
    S-->>API: raise InvalidCredentialsError (after the commit)
    API-->>SPA: 401 INVALID_CREDENTIALS "Invalid credentials", no cookie
```

### 4.4 State-changing request with CSRF check (REQ-AUTH-05, 10, 12)

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser SPA
    participant R as ShiftFlowRoute (core)
    participant A as actor resolver (AuthService)
    participant H as handler and service
    B->>R: PUT /api/v1/... cookies shiftflow_session and shiftflow_csrf, header X-CSRF-Token
    R->>R: decode_session, now less than exp (stage 1)
    R->>A: resolve_actor(sub)
    A-->>R: Actor (current role, is_active) or None
    R->>R: None gives 401 UNAUTHENTICATED
    R->>R: check_csrf: header equals cookie, sha256 equals claim (stage 2)
    R->>R: mismatch gives 403 CSRF_FAILED, then role in route.roles else 403 FORBIDDEN
    R->>H: request.state.actor, raw body
    H-->>B: 2xx, or 404, 403 scope, 409, 422 from later stages
```

`GET` requests skip `check_csrf` and ignore the header (REQ-AUTH-05.8). Login skips both stage-2 checks (REQ-AUTH-05.6). A request that fails CSRF and the role check returns `CSRF_FAILED`, because the CSRF check runs first (platform 3.1 notes).

### 4.5 Generic failure and equal response time (REQ-AUTH-02)

- **Same body.** The four causes of 3.3 raise the same `InvalidCredentialsError` instance type, so status, code, message, headers and body are identical. The SPA shows the server message plus one fixed hint (7.1), also identical.
- **Same work.** Branches 1 to 3 run `verify_dummy`, which costs one Argon2id verification with the same parameters as branch 4. All branches open one transaction and lock or look for one row.
- **Residual difference.** Branch 4 also writes to `failed_logins`. This is a few milliseconds against an Argon2 verification of tens of milliseconds. The design does not claim constant time; the timing test (9.2) bounds the difference.

CORS (REQ-AUTH-06) is fully specified by platform 3.5. This spec adds only its tests (9.2): an allowed origin gets `Access-Control-Allow-Origin` equal to that origin and `Access-Control-Allow-Credentials: true`; any other origin, including `null`, gets no `Access-Control-Allow-*` header on a simple request and `403` with the error body on a preflight; no response contains `*` together with credentials.

### 4.6 Session expiry (REQ-AUTH-04)

The expiry is read from `JWT_EXPIRE_MINUTES` when the process starts, so a changed value applies to tokens issued after the restart (REQ-AUTH-04.5). Tokens are never reissued: no route other than login sets `shiftflow_session` (REQ-AUTH-04.8). Because `issued_at` drops the fraction of a second, a token expires at most 1 second before 60 minutes have passed; tests use whole-second clock values.

## 5. Account State on Every Request (REQ-AUTH-10.11, 11.9, 11.10)

Stage 1 reads the `users` row by `sub` for every authenticated request, in a short read-only transaction, and builds `Actor(id, system_role)` from that row. Nothing about role or `is_active` is cached in the token, the process or the SPA.

| Change while a session is valid | Next request returns | Notes |
| --- | --- | --- |
| `is_active` set to false | `401 UNAUTHENTICATED` on every protected route, including `/auth/me` and logout | The cookie stays in the browser until it expires; the SPA goes to `/login` (7.3). Login for this User gives the generic error. REQ-AUTH-10.11 |
| System Role changed, route allows the new role | Success; the request is authorized with the new role | REQ-AUTH-11.9 |
| System Role changed, route does not allow the new role | `403 FORBIDDEN` (stage 2), or `403 CSRF_FAILED` first when the CSRF check also fails | The token is still valid; only the role differs |
| Row deleted | `401` | Users are never deleted by the application (`security-policies.md`) |

- A request that already passed stage 1 finishes with the role it was admitted with. The change applies from the next request, which is what REQ-AUTH-11.9 requires. No second role read happens later in the same request.
- The SPA learns of a role change when `['auth','me']` is refetched on window focus or navigation (platform 8.3). `RequireRole` then redirects to the home route of the new role (platform 8.2).
- There is no function in this application that changes a role or deactivates a User (user management is out of scope), so tests and operators change the row directly in the database.

## 6. Seed Accounts (REQ-AUTH-01, 09)

The seed loader of platform 5.7 creates the `users` rows below. Names are invented and not real persons; every address is `@example.com` (NFR-PRIV-04.1). Qualifications, Job Roles and demonstration schedules belong to `rule-engine` and `weekly-schedule` and are not listed here.

| System Role | Count | Accounts (email, name) |
| --- | --- | --- |
| `HR_ADMIN` | 1 | `hr.admin@example.com` Zelka Verrin |
| `SHIFT_MANAGER` | 2 | `manager.a@example.com` Torvan Elmsley; `manager.b@example.com` Pelida Marrowby |
| `EMPLOYEE` | 8 | `employee.01@example.com` Brannok Ilves; `.02` Quillon Dray; `.03` Sorrel Vandemere; `.04` Tamsin Oarwick; `.05` Jorvik Penhallow; `.06` Ismera Blenkarn; `.07` Halvard Mintoft; `.08` Perrin Ashgrove (all `employee.NN@example.com`) |

- All accounts are active, with `locked_until` empty. Every account gets the same password from `SEED_ACCOUNT_PASSWORD`, hashed with `hash_password` at load time (REQ-AUTH-09.1, 09.2). The loader stops with an error when the variable is empty, and never logs or prints it.
- **Idempotent restart (platform 9.4).** The loader runs only when `UserRepository.count` is 0, in one transaction under `pg_advisory_xact_lock`, so users are created all or none and two starting containers cannot create duplicates. On every later start nothing is read from the seed or changed. Passwords, `is_active` and lockout state therefore survive a restart, and changing `SEED_ACCOUNT_PASSWORD` has no effect until the database volume is recreated.
- Test factories create Users with the same hasher. A hash of the test password is computed once per test session and reused to keep tests fast.

## 7. Screens

Routing per role and the API client are those of platform 8.2 and 8.4. All text is English, left to right; every input has a visible label (`Field`, platform 8.6).

### 7.1 SCR-01 Login (`/login`; REQ-AUTH-01, 02, 03)

- **Fields.** "Work email" (`type="email"`, `autocomplete="username"`) and "Password" (`type="password"`, `autocomplete="current-password"`). Button "Log in". The page has no registration link and no "forgot password" link (REQ-AUTH-01.4, 01.5). The header holds the Privacy link.
- **Client checks (usability only).** Both fields must be non-empty before submit.
- **Success.** The `MeRead` response is stored under `['auth','me']`, then the SPA navigates (replace) to the home route of the role: Employee `/employee/schedule`, Shift Manager `/staff/schedules`, HR Admin `/staff/policy`. The map is `homeRouteFor(role)` in `lib/homeRoute.ts` and is also used by SCR-03. A "return to" address is not used.
- **Failure `401 INVALID_CREDENTIALS`.** `ErrorSummary` (focused) shows "Invalid credentials" followed by one fixed line: "Check your work email and password and try again." The text is the same for a wrong password, an unknown email, a deactivated account and a locked account, and no text mentions a lock or a number of attempts (REQ-AUTH-02.6). The email stays in the field, the password is cleared and focus moves to the summary.
- **Other errors.** `422` shows field messages; `NETWORK_ERROR` shows "The server cannot be reached. Try again."; `500` shows the generic message and the request ID (platform 8.5).
- **Already logged in.** If `GET /auth/me` succeeds, `/login` redirects to the home route.
- **Reason notice.** When the SPA arrives with `state.reason = "session-ended"` (7.3), a `role="status"` line above the form reads "Your session has ended. Please log in again."

### 7.2 SCR-02 Privacy Notice (`/privacy`; REQ-AUTH-13; closes requirements open question 14 and platform Q-07)

A static page, no API call, the same for every role and for visitors who are not logged in. `PrivacyLink` (text "Privacy notice") is in the header of every layout, including `/login` and the not-found page (platform 8.7, REQ-AUTH-13.4). Layout: `main` with `h1`, then `h2` sections in the order below, one table with a `caption`, plain paragraphs and lists, and a link "Back" that goes to `/`.

**Text** (final wording):

> # Privacy notice
> ShiftFlow is a scheduling tool for one business location. This notice explains what it stores about you, why, who can see it, and what is recorded about your actions.
>
> ## What ShiftFlow stores about you
> Your name, your work email (used only to log in), a password that is stored only as a protected hash, your System Role (Employee, Shift Manager or HR Admin), your Job Roles, and whether your account is active. For scheduling it also stores your assigned shifts, your availability marks, and the handoff offers you make or claim. Failed login attempts are kept only to protect your account. Attempts older than 15 minutes are deleted at the next failed attempt, and all of them are deleted when you log in successfully. Two cookies keep you logged in and protect your requests; the session ends after a fixed time (60 minutes by default).
> ShiftFlow does not store payroll or bank details, national ID numbers, personal phone numbers or location data.
>
> ## Why it is stored
> To build weekly schedules, check them against the business's scheduling rules, let you offer and claim shifts, and keep a record of important decisions.
>
> ## Who can see it
> *(table, caption "Who can see which data")*
>
> | Data | You | Other Employees | Shift Managers | HR Admins |
> | --- | --- | --- | --- | --- |
> | Your assigned shifts and weekly hours | Yes | No | Yes | Yes |
> | Your availability marks | Yes | No | Yes | Yes |
> | Your Job Roles | Yes | No | Yes | Yes |
> | Your name | Yes | Only in a handoff that you made or claimed, after it is claimed | Yes | Yes |
> | Your handoff offers and claims | Yes | Open offers show the shift only, not who offers it | Yes | Yes |
> | Audit log entries about your actions | No | No | Yes, except policy changes | Yes |
>
> No screen shows anyone's work email or contact details to other users.
>
> ## What is recorded in the audit log
> The audit log records who did what and when, using user IDs. It records: schedule publications, automatic schedule locking and completion, handoff approvals, rejections, cancellations and expirations, emergency overrides together with the written justification, and changes to the scheduling policy. It does not record logins, failed logins, availability marks, handoff offers or handoff claims. Audit entries cannot be edited or deleted in ShiftFlow.
>
> ## How long it is kept
> Accounts are never deleted. They are deactivated, so that past schedules and audit entries still show who acted. Completed schedules and audit entries are kept under the business's internal retention policy.
>
> ## Demonstration data
> This installation uses invented names and example.com addresses only. It contains no real personal data.
>
> ## Not legal advice
> ShiftFlow applies the business's own scheduling policies. It does not give legal advice and does not guarantee compliance with any labor or privacy law. Questions about your data: ask your HR Admin.

**Employee banner (REQ-AUTH-13.1).** While an Employee is logged in, the Employee layout (`/employee/...`) shows `PrivacyBanner` above the page content on every Employee screen. It cannot be dismissed. Text: "Privacy notice: Shift Managers and HR Admins can see your shifts, weekly hours, availability marks and Job Roles. Schedule publications, handoff decisions, emergency overrides and policy changes are recorded in an audit log that cannot be edited. [Read the full privacy notice]". It states both what managers can view (REQ-AUTH-13.2) and what is recorded (REQ-AUTH-13.3). Shift Managers and HR Admins have the header link only.

### 7.3 SCR-03 redirect, SCR-04 not found and session end (REQ-AUTH-08, 10, 07)

- **SCR-03 `/`.** Shows "Loading" (`role="status"`) while `['auth','me']` loads, then replaces the location with `homeRouteFor(role)`; a `401` goes to `/login` without a message.
- **SCR-04 `*`.** Inside the public layout (header with Privacy link, works with or without a session). `h1` "Page not found", text "The page you asked for does not exist.", link "Go to the start page" to `/`.
- **Session ended (platform 8.4).** On any `401` from a call other than login, `apiRequest` clears the query cache once (a guard flag stops repeated runs when several calls fail together) and navigates to `/login` with `state.reason = "session-ended"`. The same happens after expiry, a deactivated account or a deleted row. Unsaved form data is not kept. A `401` from `GET /auth/me` on `/login`, `/privacy` or `*` is treated as "not logged in" and shows nothing.
- **Logout.** The header button "Log out" calls A3. On `204` or `401` the cache is cleared and the SPA goes to `/login` without a reason; any other result shows `ErrorSummary` and keeps the session.

## Correctness Properties

No property-based testing library is added (`tech.md`, change control). Each property is checked by exhaustive or parametrized `pytest` cases against an independent reference function written in the test.

### Property 1: Order of failing checks

For every combination of session state (valid, missing, expired, bad signature, inactive User), CSRF state (valid, missing, mismatched), role (allowed, not allowed) and target (exists, missing) on a state-changing test route, the response is that of the first failing check: `401`, then `403 CSRF_FAILED`, then `403 FORBIDDEN`, then `404`, and success when none fails. That is 5 x 3 x 2 x 2 = 60 cases, plus the same for a `GET` route where CSRF is skipped.

**Validates: Requirements REQ-AUTH-12.1, REQ-AUTH-12.2, REQ-AUTH-12.3, REQ-AUTH-12.4, REQ-AUTH-12.5, REQ-AUTH-10.9, REQ-AUTH-10.10.**

### Property 2: A lock is never extended and counts only real failures

For every sequence of up to 6 login attempts, each with an outcome (wrong or correct password) and a gap before it (1 s, 14 min 59 s or 15 min 0 s), the stored state equals that of a straightforward reference model, and: an attempt at `now < locked_until` changes neither `locked_until` nor `failed_logins`; `locked_until` is only set to `now + 15 min` by the attempt that is the 5th failure in its window; after a successful login the User has no `failed_logins` rows and no `locked_until`; no attempt at or after `locked_until` is locked. That is 6^6 sequences at most (46,656) run against `domain/lockout.py` and the in-memory repositories.

**Validates: Requirements REQ-AUTH-03.1, REQ-AUTH-03.2, REQ-AUTH-03.4, REQ-AUTH-03.5, REQ-AUTH-03.7, REQ-AUTH-03.8, REQ-AUTH-03.9, REQ-AUTH-03.10.**

### Property 3: One indistinguishable login failure

For every failure case (unknown email, wrong password, deactivated User with the right password, locked User with the right password, and the same four with different letter case and padding of the email), the response status, headers (without `Date` and `X-Request-ID`), body and absence of `Set-Cookie` are equal.

**Validates: Requirements REQ-AUTH-02.1, REQ-AUTH-02.2, REQ-AUTH-02.3, REQ-AUTH-02.4, REQ-AUTH-02.5, REQ-AUTH-02.6, REQ-AUTH-02.7, REQ-AUTH-01.7.**

### Property 4: Fixed session lifetime

For every issue time `t` and expiry setting `m`, a request at `t + m*60 s - 1 s` is accepted and a request at `t + m*60 s` or later is rejected with `401`, and no response to an authenticated request sets `shiftflow_session`.

**Validates: Requirements REQ-AUTH-04.4, REQ-AUTH-04.5, REQ-AUTH-04.6, REQ-AUTH-04.8, REQ-AUTH-04.9.**

### Property 5: Role and state are read per request

For every ordered pair of different System Roles and for deactivation, a request made after the change is authorized with the new role or rejected with `401`, with the same token as before.

**Validates: Requirements REQ-AUTH-10.11, REQ-AUTH-11.9, REQ-AUTH-11.10.**

## Error Handling

All failures use the classes and body of platform 3.6. Login failures: 3.3. Session, CSRF and role failures: 4.4 and 5. Health failure: `500 INTERNAL_ERROR`. No response contains a password, hash, token or internal text (REQ-AUTH-09.3, 10.7).

## Testing Strategy

Levels, fixtures (`FakeClock`, test database, offline guard) and the naming rule are those of platform 13. Test names start with the lower-case ID, for example `test_req_auth_03_5_correct_password_at_14m59s_is_rejected`; Playwright titles start with the ID.

### 9.1 Unit tests (`backend/tests/unit/`)

| Area | Cases (1 second before, at, after each limit unless stated) | Requirements |
| --- | --- | --- |
| `domain/lockout.py` window | failure age 14:59 counts, 15:00 and 15:01 do not | REQ-AUTH-03.8 |
| `domain/lockout.py` count | 3, 4, 5 earlier failures plus the current one: no lock, no lock, lock; lock time is `now + 15 min` | REQ-AUTH-03.1, 03.2 |
| `domain/lockout.py` lock duration | `locked_until - 1 s` locked, `locked_until` not locked, `locked_until + 1 s` not locked | REQ-AUTH-03.4 to 03.6 |
| Timeline of 3.5 | every row of the table through `evaluate_failure` and `is_locked` | REQ-AUTH-03 |
| `core/security.py` expiry | `exp - 1 s` accepted, `exp` and `exp + 1 s` raise `AuthenticationError`; wrong algorithm, wrong key, missing claim, non-integer `exp`, empty token | REQ-AUTH-04.6, 04.7, 04.9, 10.5 |
| `core/security.py` CSRF | missing header, missing cookie, empty, header differs from cookie, cookie differs from claim hash, non-ASCII header, valid pair | REQ-AUTH-05.2 to 05.5 |
| Hashing | hash starts with `$argon2id$`, no plaintext in the hash, `verify_dummy` returns nothing | REQ-AUTH-09.1, 09.2 |
| DTO leaks | `MeRead` and `HealthRead` field lists equal 2.5; `LoginRequest` rejects extra fields | REQ-AUTH-01.6, 08.2, 09.3 |
| Properties 1 to 5 | as in Correctness Properties | REQ-AUTH-12, 03, 02, 04, 11 |

### 9.2 Integration tests (`backend/tests/integration/`, PostgreSQL, fake clock)

| Area | Cases | Requirements |
| --- | --- | --- |
| Login | success sets both cookies with the attributes of platform 3.4 and `Secure` only when `COOKIE_SECURE=true`; body is `MeRead`; no hash or password in any body; login with no CSRF header works; email case and padding | REQ-AUTH-01.1, 01.2, 01.6, 01.7, 04.1 to 04.3, 05.6 |
| Lockout over HTTP | the timeline of 3.5 with `FakeClock`; counter reset; unknown email and deactivated User store nothing; `failed_logins` contents after each step | REQ-AUTH-03 (all) |
| Concurrency | 10 parallel wrong passwords at 4 stored failures give exactly one lock and 5 stored rows at most | REQ-AUTH-03.2, platform L16 |
| No audit entry | login, failure and lock leave `audit_log_entries` unchanged | REQ-AUTH-01.8 |
| Logout and me | logout clears both cookies, needs session and CSRF; `me` returns only the caller, never an email; expired and missing cookie give `401 UNAUTHENTICATED` | REQ-AUTH-07, 08, 10.8 |
| CSRF | for every state-changing route of the route table: no header gives `403 CSRF_FAILED` for each role (also for a wrong role); header of another session gives `403`; `GET` with a wrong header succeeds | REQ-AUTH-05.2 to 05.8, 10.9 |
| CORS | allowed origin, other origin, `null` origin, preflight from each, no `*` with credentials, no allow headers for other origins | REQ-AUTH-06.1 to 06.4 |
| RBAC matrix | read `route_table` of platform 6.5; for each route and for no session and each of the three roles: no session gives `401`; a role outside `roles` gives `403 FORBIDDEN` (with a valid CSRF header); a role inside `roles` gives neither `401` nor `403` when called with a random UUID in the path; public routes never give `UNAUTHENTICATED`; the test fails on a route missing from the table and the reverse | REQ-AUTH-11.1 to 11.3, 11.7, 10.1 to 10.3 |
| Client-supplied identity | headers `X-User-Id`, `X-User-Role`, query `user_id`, body `system_role`: ignored or `422`, never a change of actor; an Employee calling a path with another `{user_id}` gets `403` | REQ-AUTH-11.4, 11.6 |
| Account state | deactivate, then the next request gives `401`; role change takes effect on the next request (Property 5) | REQ-AUTH-10.11, 11.9, 11.10 |
| Error shape | every `401` and `403` has `{"detail": {"code", "message"}}`, no trace, SQL or path | REQ-AUTH-10.6, 10.7 |
| Secrets in logs | marker password, session token and CSRF token never appear in captured log records or responses | REQ-AUTH-09.3, 09.4 |
| Health | `200 {"status": "ok"}` without cookie; no other field; database down gives `500 INTERNAL_ERROR` | REQ-AUTH-10.1 |
| Seed | on an empty database 11 users with the roles of section 6, all `@example.com`, all hashes Argon2id, none equal to the password; a second run changes nothing, including after the password variable changes | REQ-AUTH-01, 09.1, 09.2 |
| Timing | marker `timing`, 20 requests per case after 5 warm-up requests, real Argon2 parameters: median of unknown email, deactivated, locked and wrong password differ by at most a factor of 1.5 | REQ-AUTH-02.5 (supports 02.6) |

### 9.3 Frontend and end to end

| Level | Case | Requirements |
| --- | --- | --- |
| `vitest` | login form shows the fixed hint and the server message for each `401`, never a lock text; `apiRequest` on `401` clears the cache once and routes to `/login` with the reason; `RequireRole` redirects on a changed role; `homeRouteFor` for the three roles | REQ-AUTH-02.6, 10.3, 11.9 |
| Playwright | `REQ-AUTH-01.1 Employee logs in and lands on /employee/schedule`, same for Shift Manager (`/staff/schedules`) and HR Admin (`/staff/policy`), each with the seeded password | REQ-AUTH-01.1, 08.1 |
| Playwright | `REQ-AUTH-02.1 wrong password shows Invalid credentials and no role hint` | REQ-AUTH-02 |
| Playwright | `REQ-AUTH-07.1 logout returns to /login and /employee/schedule then redirects to /login` | REQ-AUTH-07.1 |
| Playwright | `REQ-AUTH-13.4 the Privacy link opens /privacy from /login, an Employee screen, a staff screen and the not-found page`, for every role; `REQ-AUTH-13.1 the Employee banner is visible on every Employee screen`; the notice text contains the seven headings of 7.2 | REQ-AUTH-13 |
| Playwright | `REQ-AUTH-11.1 an Employee opening /staff/schedules is redirected to /employee/schedule` | REQ-AUTH-11.7 |

The lockout journey is not run in a browser: it would leave a seeded account locked for 15 minutes and the end-to-end suite uses the real clock. Section 9.2 covers it with the fake clock.

## 10. Open Questions

None.
