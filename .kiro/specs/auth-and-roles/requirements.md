Version: 1.1

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-11 | Resolved open questions with team decisions; removed untestable and internal criteria | Team review of v1.0 |
| 2026-12-11 | Initial version of the Authentication and Role-Based Access requirements. | First requirements draft for the `AUTH` domain. |

# Requirements Document

## Introduction

This specification covers the `AUTH` domain defined in `spec-conventions.md`: login with seeded accounts, logout, the current-user endpoint, session cookie and expiry, CSRF validation, CORS, password protection, the brute-force lockout, role-based access control (RBAC) by System Role, and the in-app privacy notice for Employees.

All security values (60-minute default session expiry, 15-minute lockout after 5 failed attempts within 15 minutes, the generic error message, cookie attributes, CSRF header name, CORS rule, password hashing) and the visibility matrix are defined in `security-policies.md`. HTTP status codes, the error payload format and the "Check order" are defined in `structure.md`. System Roles and glossary terms are defined in `product.md`. This document references them and does not redefine them. Where a rule in this document says "per the Visibility Matrix", the matrix in `security-policies.md` is authoritative.

Behaviour that other specifications own (schedule lifecycle, rule validation, handoffs, overrides, audit log content) is not specified here. This spec only defines who may call an endpoint and how a caller proves identity.

Items that steering and the request do not decide are listed under "Open Questions" at the end of this document and are not decided here.

## Glossary

- **ShiftFlow System**: The ShiftFlow web application backend and its HTTP API, as seen by the web frontend and other API clients.
- **User**, **Weekly Schedule**, **Shift Slot**, **Handoff Offer**, **Scheduling Policy**, **Audit Log Entry**: As defined in the glossary of `product.md`.
- **System Role**: One of `Employee`, `Shift Manager`, `HR Admin`, as defined in `product.md`. Every User holds exactly one System Role.
- **Employee**, **Shift Manager**, **HR Admin**: The System Roles defined in `product.md`.
- **Seeded Account**: A User account provisioned from synthetic seed data, as described under "Account Provisioning Scope" in `security-policies.md`.
- **Login Identifier**: The work email or identifier stored for a User, as named under "Data Minimization" in `security-policies.md`.
- **Failed Login Attempt**: A login request that is rejected with the Generic Login Error because the credentials do not match an active Seeded Account.
- **Locked Account**: An account for which the brute-force lockout rule in `security-policies.md` is in force at the current time.
- **Generic Login Error**: The HTTP `401` response whose `detail.message` is `"Invalid credentials"`, using the `{"detail": {"code", "message"}}` payload format in `structure.md`.
- **Deactivated User**: A User whose `is_active` value is `false`.
- **Session Cookie**: The `HttpOnly`, `SameSite=Lax` cookie that carries the signed session token, as described under "Session Transport" in `security-policies.md`.
- **Session Expiry**: The configured lifetime of a session token (default 60 minutes) as described in `security-policies.md`.
- **CSRF Token**: The cryptographically random token generated at login, which clients must send in the `X-CSRF-Token` header on state-changing requests.
- **State-Changing Request**: A request using the `POST`, `PUT`, `PATCH` or `DELETE` method.
- **Authenticated Request**: A request that carries a Session Cookie whose token is valid, correctly signed and not expired.
- **Visibility Matrix**: The "Authorization (RBAC) & Visibility Matrix" table in `security-policies.md`.
- **Public Endpoint**: The login endpoint or the health check endpoint. All other endpoints are protected endpoints.
- **Check Order**: The "Check order" sequence in `structure.md`: `401` → `403` (System Role or CSRF) → `404` → `403` (visibility scope) → `409` → `422`.
- **Privacy Notice**: The in-app notice described under "In-App Privacy Notice" in `security-policies.md`.

## Requirements

### REQ-AUTH-01: Login with Seeded Accounts
**Priority:** Must
**User Story:** As a User, I want to log in with the credentials of my Seeded Account, so that I can use ShiftFlow with my System Role.

#### Acceptance Criteria
- **REQ-AUTH-01.1 (Event-Driven):** WHEN a login request supplies the Login Identifier and password of an active Seeded Account that is not a Locked Account, THE ShiftFlow System SHALL respond with a success status and set a Session Cookie for that User.
- **REQ-AUTH-01.2 (Event-Driven):** WHEN a login request succeeds, THE ShiftFlow System SHALL generate a new CSRF Token and make it available to the client in that response.
- **REQ-AUTH-01.3:** Superseded in v1.1: not testable; covered by REQ-AUTH-01.4 and REQ-AUTH-01.5.
- **REQ-AUTH-01.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT provide a self-registration function.
- **REQ-AUTH-01.5 (Ubiquitous):** THE ShiftFlow System SHALL NOT provide a self-service password reset function.
- **REQ-AUTH-01.6 (Event-Driven):** WHEN a login request succeeds, THE ShiftFlow System SHALL NOT include the password or the password hash in the response.
- **REQ-AUTH-01.7 (Ubiquitous):** THE ShiftFlow System SHALL compare the Login Identifier case-insensitively after removing leading and trailing whitespace.
- **REQ-AUTH-01.8 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a successful login, a Failed Login Attempt or an account lockout to the Audit Log.

### REQ-AUTH-02: Generic Login Failure
**Priority:** Must
**User Story:** As a User, I want a failed login to give no hint about why it failed, so that attackers cannot find out which accounts exist or are locked.

#### Acceptance Criteria
- **REQ-AUTH-02.1 (Unwanted):** IF a login request supplies a correct Login Identifier with a wrong password, THEN THE ShiftFlow System SHALL respond with the Generic Login Error and set no Session Cookie.
- **REQ-AUTH-02.2 (Unwanted):** IF a login request supplies a Login Identifier that matches no account, THEN THE ShiftFlow System SHALL respond with the Generic Login Error and set no Session Cookie.
- **REQ-AUTH-02.3 (Unwanted):** IF a login request supplies the correct credentials of a Deactivated User, THEN THE ShiftFlow System SHALL respond with the Generic Login Error and set no Session Cookie.
- **REQ-AUTH-02.4 (Unwanted):** IF a login request is made for a Locked Account, THEN THE ShiftFlow System SHALL respond with the Generic Login Error and set no Session Cookie.
- **REQ-AUTH-02.5 (Ubiquitous):** THE ShiftFlow System SHALL return the same HTTP status, the same `detail.code` and the same `detail.message` for every case in REQ-AUTH-02.1 to REQ-AUTH-02.4.
- **REQ-AUTH-02.6 (Ubiquitous):** THE ShiftFlow System SHALL NOT state in any login response whether an account exists, is deactivated or is locked.
- **REQ-AUTH-02.7 (Ubiquitous):** THE ShiftFlow System SHALL use the error code `INVALID_CREDENTIALS` (see "Common error codes" in `structure.md`) in the Generic Login Error.

### REQ-AUTH-03: Brute-Force Lockout
**Priority:** Must
**User Story:** As a Shift Manager, I want an account to be locked after repeated wrong passwords, so that passwords cannot be guessed by trial and error.

#### Acceptance Criteria
- **REQ-AUTH-03.1 (Event-Driven):** WHEN the 4th Failed Login Attempt for an account within 15 minutes occurs, THE ShiftFlow System SHALL respond with the Generic Login Error and leave the account not locked.
- **REQ-AUTH-03.2 (Event-Driven):** WHEN the 5th Failed Login Attempt for an account within 15 minutes occurs, THE ShiftFlow System SHALL respond with the Generic Login Error and lock the account for 15 minutes from the time of that attempt.
- **REQ-AUTH-03.3 (Complex):** WHILE an account is a Locked Account, WHEN a login request supplies the correct password, THE ShiftFlow System SHALL respond with the Generic Login Error and set no Session Cookie.
- **REQ-AUTH-03.4 (Event-Driven):** WHEN a login request with correct credentials arrives at a time `>=` 15 minutes after the lock was applied, THE ShiftFlow System SHALL accept the login.
- **REQ-AUTH-03.5 (Event-Driven):** WHEN a login request with correct credentials arrives at a time `<` 15 minutes after the lock was applied, THE ShiftFlow System SHALL respond with the Generic Login Error.
- **REQ-AUTH-03.6 (Ubiquitous):** THE ShiftFlow System SHALL decide whether an account is locked by comparing the current time at the moment of each login request with the time the lock was applied.
- **REQ-AUTH-03.7 (Event-Driven):** WHEN a login succeeds, THE ShiftFlow System SHALL reset the failed-attempt counter of that account to 0.
- **REQ-AUTH-03.8 (Ubiquitous):** THE ShiftFlow System SHALL count only the Failed Login Attempts of an account that occurred within the 15 minutes before the current login request (sliding window).
- **REQ-AUTH-03.9 (Complex):** WHILE an account is a Locked Account, WHEN a login request is made for it, THE ShiftFlow System SHALL NOT count that request as a Failed Login Attempt.
- **REQ-AUTH-03.10 (Complex):** WHILE an account is a Locked Account, WHEN a login request is made for it, THE ShiftFlow System SHALL keep the unlock time unchanged.
- **REQ-AUTH-03.11 (Event-Driven):** WHEN a login request supplies a Login Identifier that matches no account, THE ShiftFlow System SHALL NOT record a failed-attempt count for that Login Identifier.
- **REQ-AUTH-03.12 (Event-Driven):** WHEN a login request is made for a Deactivated User, THE ShiftFlow System SHALL NOT count that request as a Failed Login Attempt.

**Boundary cases (default policy, lock applied at time T):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Lockout | 4th failure | 4 wrong passwords within 15 minutes, then the correct password | Login succeeds |
| Lockout | 5th failure | 5 wrong passwords within 15 minutes | 5th response is the Generic Login Error; account locked |
| Lockout | Correct password while locked | Correct password at T + 1 minute | Generic Login Error, no Session Cookie |
| Lockout | Just before unlock | Correct password at T + 14 min 59 s | Generic Login Error |
| Lockout | Exactly 15 minutes | Correct password at T + 15 min 00 s | Login succeeds |
| Lockout | Counter reset | 4 wrong passwords, 1 successful login, 4 wrong passwords | Account not locked; the next (5th since reset) wrong password locks it |
| Lockout | Sliding window | Wrong passwords at 10:00, 10:05, 10:10, 10:14 and 10:16 | Account not locked at 10:16 (the 10:00 failure is outside the 15-minute window, so 4 failures count) |
| Lockout | Attempt during a lock | Lock applied at T; failed attempt at T + 5 minutes | Generic Login Error; unlock time stays T + 15 minutes; the attempt does not count as a failure |
| Lockout | Unknown Login Identifier | 5 wrong attempts with a Login Identifier that matches no account | No lock and no counter for that Login Identifier |
| Lockout | Deactivated User | 5 attempts against a Deactivated User | Generic Login Error each time; no attempt counted |
| Lockout | Wrong vs locked | Wrong password for an unlocked account vs. correct password for a locked account | Identical status, `detail.code` and `detail.message` |

### REQ-AUTH-04: Session Cookie and Session Expiry
**Priority:** Must
**User Story:** As a User, I want my session to be protected and to end after a fixed time, so that a stolen or forgotten session does not stay valid indefinitely.

#### Acceptance Criteria
- **REQ-AUTH-04.1 (Event-Driven):** WHEN a login succeeds, THE ShiftFlow System SHALL set the Session Cookie with the `HttpOnly` attribute and `SameSite=Lax`.
- **REQ-AUTH-04.2 (Optional):** WHERE the deployment is served over HTTPS, THE ShiftFlow System SHALL set the `Secure` attribute on the Session Cookie.
- **REQ-AUTH-04.3 (Optional):** WHERE the environment configuration disables the `Secure` attribute for local HTTP development, THE ShiftFlow System SHALL set the Session Cookie without the `Secure` attribute.
- **REQ-AUTH-04.4 (Ubiquitous):** THE ShiftFlow System SHALL give each session token an expiry of 60 minutes after issue unless the environment configuration sets another value.
- **REQ-AUTH-04.5 (Event-Driven):** WHEN the configured Session Expiry is changed, THE ShiftFlow System SHALL issue new session tokens with the new expiry.
- **REQ-AUTH-04.6 (Unwanted):** IF a request to a protected endpoint carries a session token whose expiry time has been reached (`>=` the expiry time, as in REQ-AUTH-04.9), THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-04.7 (Unwanted):** IF a request to a protected endpoint carries a session token with an invalid signature, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-04.8 (Ubiquitous):** THE ShiftFlow System SHALL fix the Session Expiry of a session token at login and SHALL NOT renew or extend it on later requests.
- **REQ-AUTH-04.9 (Unwanted):** IF a request to a protected endpoint arrives at a time `>=` the expiry time of its session token, THEN THE ShiftFlow System SHALL respond with HTTP `401`.

**Boundary cases (default policy, token expiry time E):**

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Session Expiry | One second before expiry | Authenticated Request at E - 1 second | Request accepted |
| Session Expiry | At expiry | Request at E | HTTP `401` |

### REQ-AUTH-05: CSRF Protection
**Priority:** Must
**User Story:** As a User, I want state-changing requests to be accepted only from the ShiftFlow web application, so that other sites cannot act in my name.

#### Acceptance Criteria
- **REQ-AUTH-05.1 (Ubiquitous):** THE ShiftFlow System SHALL generate each CSRF Token with a cryptographically random source.
- **REQ-AUTH-05.2 (Event-Driven):** WHEN an Authenticated Request is a State-Changing Request and carries an `X-CSRF-Token` header equal to the CSRF Token issued for that session, THE ShiftFlow System SHALL continue with the remaining checks in the Check Order.
- **REQ-AUTH-05.3 (Unwanted):** IF an Authenticated Request is a State-Changing Request without an `X-CSRF-Token` header, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-05.4 (Unwanted):** IF an Authenticated Request is a State-Changing Request whose `X-CSRF-Token` header differs from the CSRF Token issued for that session, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-05.5 (Unwanted):** IF an Authenticated Request is a State-Changing Request whose `X-CSRF-Token` header holds a CSRF Token issued for a different session, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-05.6 (Event-Driven):** WHEN a login request arrives, THE ShiftFlow System SHALL NOT require a CSRF Token.
- **REQ-AUTH-05.7 (Unwanted):** IF an Authenticated Request to the logout endpoint has a missing or invalid `X-CSRF-Token` header, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-05.8 (Event-Driven):** WHEN a request uses the `GET` method, THE ShiftFlow System SHALL NOT check the CSRF Token and SHALL ignore any `X-CSRF-Token` header on it.

### REQ-AUTH-06: Cross-Origin Access (CORS)
**Priority:** Must
**User Story:** As an HR Admin, I want only the ShiftFlow frontend to be able to call the API from a browser, so that other websites cannot read ShiftFlow data.

#### Acceptance Criteria
- **REQ-AUTH-06.1 (Event-Driven):** WHEN a cross-origin request comes from an origin listed in the configured frontend origins, THE ShiftFlow System SHALL allow that origin, including requests that carry credentials.
- **REQ-AUTH-06.2 (Unwanted):** IF a cross-origin request comes from an origin that is not listed in the configured frontend origins, THEN THE ShiftFlow System SHALL NOT allow that origin.
- **REQ-AUTH-06.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT allow the wildcard origin `*` in any response that allows credentials.
- **REQ-AUTH-06.4 (Unwanted):** IF a cross-origin request comes from an origin that is not listed in the configured frontend origins, THEN THE ShiftFlow System SHALL send no CORS allow headers in the response.

### REQ-AUTH-07: Logout
**Priority:** Must
**User Story:** As a User, I want to log out, so that my browser no longer holds my session.

#### Acceptance Criteria
- **REQ-AUTH-07.1 (Event-Driven):** WHEN an Authenticated Request to the logout endpoint passes the CSRF check, THE ShiftFlow System SHALL respond with a success status and clear the Session Cookie.
- **REQ-AUTH-07.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT keep a server-side revocation list of session tokens.
- **REQ-AUTH-07.3 (Unwanted):** IF a request to the logout endpoint has no valid Session Cookie, THEN THE ShiftFlow System SHALL respond with HTTP `401`.

### REQ-AUTH-08: Current-User Endpoint
**Priority:** Must
**User Story:** As a User, I want the application to tell me who I am logged in as, so that the interface shows the right screens for my System Role.

#### Acceptance Criteria
- **REQ-AUTH-08.1 (Event-Driven):** WHEN an Authenticated Request is made to the current-user endpoint, THE ShiftFlow System SHALL respond with the identifier and System Role of the authenticated User.
- **REQ-AUTH-08.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT include the password or the password hash in the current-user response.
- **REQ-AUTH-08.3 (Ubiquitous):** THE ShiftFlow System SHALL return only the data of the authenticated User from the current-user endpoint.
- **REQ-AUTH-08.4 (Unwanted):** IF a request to the current-user endpoint has a missing or expired Session Cookie, THEN THE ShiftFlow System SHALL respond with HTTP `401`.

### REQ-AUTH-09: Password Protection
**Priority:** Must
**User Story:** As an HR Admin, I want passwords to be stored only as hashes and never exposed, so that a data leak does not reveal passwords.

#### Acceptance Criteria
- **REQ-AUTH-09.1 (Ubiquitous):** THE ShiftFlow System SHALL store each account password only as an Argon2id hash using the default Argon2id parameters.
- **REQ-AUTH-09.2 (Ubiquitous):** THE ShiftFlow System SHALL NOT store any account password in plaintext.
- **REQ-AUTH-09.3 (Ubiquitous):** THE ShiftFlow System SHALL NOT return a password or a password hash in any HTTP response, including error responses.
- **REQ-AUTH-09.4 (Ubiquitous):** THE ShiftFlow System SHALL NOT write a password, a password hash or a session token to application logs.

### REQ-AUTH-10: Authentication Required
**Priority:** Must
**User Story:** As a Shift Manager, I want every endpoint other than login and health check to require a logged-in User, so that no schedule data is available to anonymous callers.

#### Acceptance Criteria
- **REQ-AUTH-10.1 (Event-Driven):** WHEN a health check request arrives without a Session Cookie, THE ShiftFlow System SHALL process it without requiring authentication.
- **REQ-AUTH-10.2 (Event-Driven):** WHEN a login request arrives without a Session Cookie, THE ShiftFlow System SHALL process it without requiring authentication.
- **REQ-AUTH-10.3 (Unwanted):** IF a request to a protected endpoint has no Session Cookie, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-10.4 (Unwanted):** IF a request to a protected endpoint carries an expired session token, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-10.5 (Unwanted):** IF a request to a protected endpoint carries a malformed session token, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-10.6 (Ubiquitous):** THE ShiftFlow System SHALL return every `401` and `403` response in the `{"detail": {"code", "message"}}` payload format of `structure.md`.
- **REQ-AUTH-10.7 (Ubiquitous):** THE ShiftFlow System SHALL NOT include stack traces, SQL errors or internal paths in any `401` or `403` response.
- **REQ-AUTH-10.8 (Unwanted):** IF a request to a protected endpoint has a missing, invalid or expired session, THEN THE ShiftFlow System SHALL use the error code `UNAUTHENTICATED` (see "Common error codes" in `structure.md`) in the `401` response.
- **REQ-AUTH-10.9 (Unwanted):** IF a request is rejected with HTTP `403` because of a missing or invalid `X-CSRF-Token`, THEN THE ShiftFlow System SHALL use the error code `CSRF_FAILED` in the response.
- **REQ-AUTH-10.10 (Unwanted):** IF a request is rejected with HTTP `403` because of the System Role or the visibility scope, THEN THE ShiftFlow System SHALL use the error code `FORBIDDEN` in the response.
- **REQ-AUTH-10.11 (Event-Driven):** WHEN a User is deactivated while holding a valid session token, THE ShiftFlow System SHALL respond to that User's next Authenticated Request with HTTP `401` and the error code `UNAUTHENTICATED`.

### REQ-AUTH-11: Role-Based Access Control
**Priority:** Must
**User Story:** As a Shift Manager, I want each action to be available only to the System Roles allowed for it, so that Employees and HR Admins cannot do what only a Shift Manager may do.

#### Acceptance Criteria
- **REQ-AUTH-11.1 (Ubiquitous):** THE ShiftFlow System SHALL decide access to every protected endpoint from the System Role of the authenticated User and the Visibility Matrix.
- **REQ-AUTH-11.2 (Unwanted):** IF an Authenticated Request asks for an action that the Visibility Matrix marks `Forbidden` for the System Role of the authenticated User, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-11.3 (Unwanted):** IF an Authenticated Request asks to change data in a way that the Visibility Matrix marks `Read-only` for the System Role of the authenticated User, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-11.4 (Unwanted):** IF an Employee asks for data that the Visibility Matrix limits to `Own only` and that belongs to another User, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-11.5 (Ubiquitous):** THE ShiftFlow System SHALL identify the acting User and the System Role only from the session of the request.
- **REQ-AUTH-11.6 (Event-Driven):** WHEN a request contains a user ID or a System Role supplied by the client in the body, query parameters, path or headers, THE ShiftFlow System SHALL NOT use that value to decide who the acting User is or which System Role applies.
- **REQ-AUTH-11.7 (Ubiquitous):** THE ShiftFlow System SHALL apply the access decisions in this requirement to every request received by the API, including requests that do not come from the web frontend.
- **REQ-AUTH-11.8 (Ubiquitous):** THE ShiftFlow System SHALL authorize each User with exactly one System Role.
- **REQ-AUTH-11.9 (Event-Driven):** WHEN the System Role of a User is changed, THE ShiftFlow System SHALL apply the new System Role from that User's next Authenticated Request.
- **REQ-AUTH-11.10 (Ubiquitous):** THE ShiftFlow System SHALL use the current account state and System Role of the User on every Authenticated Request.

### REQ-AUTH-12: Order of Failing Checks
**Priority:** Must
**User Story:** As an API client developer, I want a predictable error when a request fails several checks, so that clients and tests can rely on one status code.

#### Acceptance Criteria
- **REQ-AUTH-12.1 (Unwanted):** IF a request to a protected endpoint fails more than one check, THEN THE ShiftFlow System SHALL respond with the status of the first failing check in the Check Order.
- **REQ-AUTH-12.2 (Unwanted):** IF a State-Changing Request has no valid Session Cookie and no valid CSRF Token, THEN THE ShiftFlow System SHALL respond with HTTP `401`.
- **REQ-AUTH-12.3 (Unwanted):** IF a State-Changing Request has a valid session, a wrong System Role and a missing CSRF Token, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-12.4 (Unwanted):** IF a request has a valid session and a wrong System Role and targets a resource that does not exist, THEN THE ShiftFlow System SHALL respond with HTTP `403`.
- **REQ-AUTH-12.5 (Unwanted):** IF a request has an expired session and a wrong System Role, THEN THE ShiftFlow System SHALL respond with HTTP `401`.

### REQ-AUTH-13: Privacy Notice for Employees
**Priority:** Must
**User Story:** As an Employee, I want to see what data managers can view and what is recorded about my actions, so that I know how my information is used.

#### Acceptance Criteria
- **REQ-AUTH-13.1 (State-Driven):** WHILE an Employee is logged in, THE ShiftFlow System SHALL display the Privacy Notice in the user interface.
- **REQ-AUTH-13.2 (Ubiquitous):** THE ShiftFlow System SHALL state in the Privacy Notice which operational data Shift Managers and HR Admins can view.
- **REQ-AUTH-13.3 (Ubiquitous):** THE ShiftFlow System SHALL state in the Privacy Notice which actions are recorded in the immutable Audit Log.
- **REQ-AUTH-13.4 (Ubiquitous):** THE ShiftFlow System SHALL make the Privacy Notice reachable from every screen for all System Roles.

## Out of Scope

- Self-registration of accounts.
- Password reset, including self-service reset.
- User management screens (account creation, editing, or deactivation through the application).
- Single sign-on.
- Multi-factor authentication.
- Server-side session revocation (no revocation list; logout only clears the Session Cookie).
- Payroll, GPS or biometric attendance, external SMS or WhatsApp messaging, multi-branch management, two-way swaps, automatic schedule generation, and background schedulers, as listed in `product.md`.

## Open Questions

2. **Success status codes and response bodies.** Which success status and body do login, logout, the current-user endpoint and the health check return? Which fields does the current-user response contain besides identifier and System Role (for example display name, Login Identifier, Job Roles)? Deferred to design.md.
3. **Cookie names and CSRF delivery.** What are the names of the Session Cookie and (if used) the CSRF cookie? Is the CSRF Token returned in the login response body, in a readable cookie, or both? `security-policies.md` says "session-bound/cookie token" without choosing. Deferred to design.md.
12. **Health check contract.** What is the health check path and response? Does it expose any detail beyond a status? Deferred to design.md.
14. **Privacy Notice wording and layout.** Exact wording and layout, deferred to design.md.
