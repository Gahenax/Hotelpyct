# KNOWN RISKS: ChechyLegis (v1.1.0)

This document lists the accepted residual risks for the GAHENAX-GOLD certification.

1. **Local Storage (SQLite):** The portable version uses SQLite for simplicity. While efficient, it does not support high-concurrency write operations as robustly as Postgres.
   - *Mitigation:* Recommended for single-user or small-team portable setups. Use Postgres for large-scale production.
2. **Offline Mode Limitations:** Features requiring the GAHENAX AI engine will fail when internet connectivity is lost.
   - *Mitigation:* UI clearly indicates connectivity status and provides graceful failure messages.
3. **External Dependencies:** relies on third-party libraries (FastAPI, SQLAlchemy, Google Generative AI).
   - *Mitigation:* Version pinning in `requirements.txt` to ensure reproducible builds.
4. **Browser-Side Security:** While HTTP-only cookies are used, the security of the client browser environment (extensions, phishing) remains outside the application's control.
   - *Mitigation:* Documented security best practices for users.
5. **No Built-in Rate Limiting:** The application does not currently implement application-level rate limiting.
   - *Mitigation:* Recommended for implementation in a production-level reverse proxy/load balancer.
