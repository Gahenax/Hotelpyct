# SECURITY BASELINE: ChechyLegis (GAHENAX-GOLD)

This document maps the security controls implemented in ChechyLegis to standard security practices (OWASP-aligned).

## Identity and Access Management (IAM)
- **Authentication:** JWT-based session management with secure HTTP-only cookies.
- **Authorization:** Role-Based Access Control (RBAC) covering `viewer`, `customer`, `operator`, and `admin`.
- **Key Control:** Unified "Hotel" gateway enforcing valid license keys for feature access.

## Data Protection
- **Storage:** Local SQLite database for audit and metadata; files stored in a dedicated sandbox.
- **Transport:** TLS/SSL expected in production (handled by Gateway/Proxy).
- **Sanitization:** Input validation on API endpoints using Pydantic models.

## Security Controls
- **Audit Logs:** Every access attempt (success or failure) is logged with context (IP, User-Agent, Timestamp).
- **Error Handling:** Standardized API responses to avoid stack-trace leakage in production.
- **Security Headers:** Enforcement of `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY`.

## Known Gaps and Mitigations
- **Rate Limiting:** Currently handled at the gateway level; recommended for dedicated production proxy.
- **Encryption at Rest:** Not enabled by default in the portable version; recommended to use OS-level disk encryption for sensitive environments.
