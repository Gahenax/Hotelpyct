// static/ui/api_client.js
// GAHENAX FRONT CONTRACT LAYER v1.1
// Single gateway for HTTP calls. NO raw fetch() outside this file.

export const CONTRACT_VERSION = "1.1";
export const API_BASE = "/api/v1";

function uuidv4() {
    // Lightweight UUID (no crypto dependency)
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => {
        const r = Math.random() * 16 | 0, v = c === "x" ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

function nowMs() { return Date.now(); }

export class ApiError extends Error {
    constructor(payload, status) {
        super(payload?.message || "Request failed");
        this.name = "ApiError";
        this.status = status;
        this.code = payload?.code || "UNKNOWN";
        this.request_id = payload?.request_id || null;
        this.payload = payload || null;
    }
}

// Single-flight map for critical actions (prevents double-click storms)
const inflight = new Map();

// Throttle registry
const lastCall = new Map();

// Debounce registry
const debounceTimers = new Map();

export function throttle(key, ms) {
    const t = lastCall.get(key) || 0;
    const n = nowMs();
    if (n - t < ms) return false;
    lastCall.set(key, n);
    return true;
}

export function debounce(key, ms, fn) {
    clearTimeout(debounceTimers.get(key));
    const id = setTimeout(fn, ms);
    debounceTimers.set(key, id);
}

function buildHeaders(extra = {}, idempotencyKey = null) {
    const headers = {
        "Content-Type": "application/json",
        "X-Contract-Version": CONTRACT_VERSION,
        "X-Request-ID": uuidv4(),
        ...extra
    };
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    return headers;
}

async function parseJsonSafe(res) {
    const txt = await res.text();
    try { return txt ? JSON.parse(txt) : null; }
    catch { return { ok: false, code: "BAD_JSON", message: "Invalid JSON response", raw: txt }; }
}

export async function request(path, {
    method = "GET",
    body = null,
    token = null,
    roomGrant = null,
    idempotencyKey = null,
    headers = {},
} = {}) {
    const url = path.startsWith("http") ? path : `${API_BASE}${path.startsWith("/") ? "" : "/"}${path}`;

    const h = buildHeaders(headers, idempotencyKey);
    if (token) h["Authorization"] = `Bearer ${token}`;
    if (roomGrant) h["X-Room-Grant"] = roomGrant;

    const opts = { method, headers: h };
    if (body !== null) opts.body = JSON.stringify(body);

    const res = await fetch(url, opts);
    const payload = await parseJsonSafe(res);

    // Expect backend envelope:
    // success: { ok:true, data:..., request_id }
    // error:   { ok:false, code, message, request_id }
    if (!res.ok || (payload && payload.ok === false)) {
        throw new ApiError(payload || { ok: false, code: "HTTP_" + res.status, message: "HTTP error" }, res.status);
    }
    return payload;
}

// Single-flight wrapper (prevents duplicate in-flight calls)
export async function singleFlight(key, fn) {
    if (inflight.has(key)) return inflight.get(key);
    const p = Promise.resolve().then(fn).finally(() => inflight.delete(key));
    inflight.set(key, p);
    return p;
}

// SYS (Jules) action whitelist: NO arbitrary commands.
export const SYS_ACTIONS = Object.freeze({
    "security.scan": true,
    "releases.build": true,
    "qa.run": true,
    "audit.export": true
});

export function assertSysAction(action) {
    if (!SYS_ACTIONS[action]) {
        throw new Error(`SYS_ACTION_NOT_ALLOWED: ${action}`);
    }
}
