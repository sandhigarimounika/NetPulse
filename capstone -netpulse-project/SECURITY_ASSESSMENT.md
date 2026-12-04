# NetPulse Security Assessment

## Verified findings

| Area | Status | Result |
|---|---|---|
| Authentication | Confirmed protected | PyJWT HS256 bearer tokens, Argon2 password hashing, login and profile routes |
| Authorization | Confirmed protected | Device writes require admin; read routes require an active authenticated user |
| Validation | Protected | Pydantic request schemas validate registration, status, login and query parameters |
| SQL queries | Protected | SQLAlchemy parameterized queries and scoped SQLite sessions |
| XSS | Protected | React text rendering and no unsafe HTML rendering |
| Error handling | Protected | Generic login 401, no password/hash disclosure, 403 permission errors |
| Secrets | Protected locally | JWT and demo passwords loaded from ignored `.env`; placeholder `.env.example` is safe |
| Logging | Protected | Structured logs; request bodies and secrets are not logged |
| CORS | Configured | localhost and 127.0.0.1 on port 5173; restricted headers and methods |
| Security headers | Protected | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, strict referrer policy |

## Authentication design

Passwords are hashed with Argon2. Password verification is separate from JWT signing. JWTs carry `sub`, `iat` and `exp`, use fixed HS256 validation, and expire after 30 minutes.

## Remaining limitations

- Local HTTP is not HTTPS.
- No refresh-token rotation or revocation list.
- No MFA.
- No password reset flow.
- No production rate limiting.
- Browser tokens and profiles are memory-only and disappear on refresh/logout.

## Database backup

Before the user-table schema change, the database was backed up to:

`docs/backups/netpulse.before-hands-on-9.db`
