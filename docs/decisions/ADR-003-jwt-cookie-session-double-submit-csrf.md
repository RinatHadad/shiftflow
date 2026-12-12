# ADR-003: JWT cookie session with double-submit CSRF

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 3.4)

## Context

`security-policies.md` requires a signed JWT in an `HttpOnly`, `SameSite=Lax` cookie with a fixed 60-minute expiry, a CSRF token checked in the `X-CSRF-Token` header on every state-changing request, and a User state (active flag, System Role) read on every request. There is no server-side revocation (REQ-AUTH-07.2). The SPA and the API run on different ports of the same host in Docker Compose.

## Decision

- At login the backend sets two cookies: the session cookie `shiftflow_session` (`HttpOnly`, `SameSite=Lax`, `Secure` by configuration) holding the JWT, and the CSRF cookie `shiftflow_csrf` (readable by JavaScript, same `SameSite` and `Secure` settings, same lifetime) holding a random 32-byte token.
- The JWT carries `sub` (user ID), `iat`, `exp` and `csrf`, the SHA-256 hash of the CSRF token. It carries no role.
- A state-changing request is accepted only when the `X-CSRF-Token` header equals the `shiftflow_csrf` cookie and the SHA-256 hash of that value equals the `csrf` claim (compared in constant time). The claim binds the token to one session (REQ-AUTH-05.5).
- The expiry is checked by the backend against the injectable clock, not by the JWT library clock (`exp` check disabled in the library). The algorithm is pinned to `JWT_ALGORITHM`.
- On every request the backend loads the User by `sub` and applies the current `is_active` and System Role.

## Alternatives considered

1. **Server-side session table** (opaque session ID in the cookie). Allows revocation and holds the CSRF token on the server. Rejected: `security-policies.md` and REQ-AUTH-07.2 fix a signed JWT and no revocation list; it adds a table and a read per request without a stated need.
2. **JWT in `localStorage` sent as a bearer header.** No CSRF risk. Rejected: any script injected into the SPA can read the token, which `HttpOnly` prevents.
3. **Synchronizer token stored on the server per session.** Standard and does not need a readable cookie. Rejected: needs server session state, which this design does not have.
4. **`SameSite=Strict` or `Origin` header checks only.** No token handling in the SPA. Rejected: the requirements demand the `X-CSRF-Token` check (REQ-AUTH-05) and `Lax` cookies.

## Consequences

- The SPA reads `shiftflow_csrf` and sends it in `X-CSRF-Token` on `POST`, `PUT`, `PATCH`, `DELETE`.
- The API and the SPA must share the host name (both `localhost` in the local setup), because JavaScript can only read cookies of its own host. Cookies do not depend on the port.
- A stolen token stays valid until expiry. Accepted by REQ-AUTH-07.2.
- The login response carries no token in its body.

## Requirements involved

REQ-AUTH-01.2, REQ-AUTH-04, REQ-AUTH-05, REQ-AUTH-06, REQ-AUTH-07, REQ-AUTH-10, REQ-AUTH-11.10, NFR-SEC-01.3, NFR-SEC-01.6, NFR-REL-03.3.
