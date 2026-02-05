# FRONTEND ↔ BACKEND Contract Fixed (GAHENAX) v1.1

## Objetivo
Evitar que el frontend (HTML+JS) entorpezca el backend: rutas, payloads, spam, estados inválidos.

## Contratos Fijos (enforcement)
1) **API Gateway único:** no `fetch()` directo fuera de `static/ui/api_client.js`.
2) **Headers obligatorios:**
   - `X-Contract-Version: 1.1`
   - `X-Request-ID: <uuid>`
   - `Idempotency-Key: <uuid>` (POST/PATCH/acciones sys)
3) **Error envelope estable (backend):**
   - Success: `{ ok:true, data, request_id }`
   - Error:   `{ ok:false, code, message, request_id }`
4) **Anti-spam:**
   - Sys actions: single-flight + throttle (>=2s)
   - Search/AI: debounce (>=400ms)
5) **Sys/Jules whitelist:** frontend no envía comandos arbitrarios. Solo actions permitidas.
6) **Permission-aware UI:** botones sys deshabilitados si falta ADMIN/2FA/Permit.

## QA Gates (deterministas)
- Gate 1: `grep -R "fetch(" static/ui | FAIL` (excepto api_client.js)
- Gate 2: cada POST incluye Idempotency-Key
- Gate 3: sys endpoints requieren ADMIN + 2FA + Permit (backend)
