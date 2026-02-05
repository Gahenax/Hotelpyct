// static/api/client.js
// LEGACY CLIENT ALIAS -> FRONT CONTRACT LAYER
// This file exists for backward compatibility.
// DO NOT use raw fetch() anywhere else.

(function () {
    const CONTRACT_VERSION = (window.CONTRACT_VERSION || "1.1");
    const API_BASE = (window.API_BASE || "/api/v1");

    function uuidv4() {
        return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => {
            const r = Math.random() * 16 | 0, v = c === "x" ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    }

    async function parseJsonSafe(res) {
        const txt = await res.text();
        try { return txt ? JSON.parse(txt) : null; }
        catch { return { ok: false, code: "BAD_JSON", message: "Invalid JSON response", raw: txt }; }
    }

    async function request(path, opts) {
        opts = opts || {};
        const url = path.startsWith("http") ? path : (API_BASE + (path.startsWith("/") ? "" : "/") + path);

        const headers = Object.assign({
            "Content-Type": "application/json",
            "X-Contract-Version": CONTRACT_VERSION,
            "X-Request-ID": uuidv4()
        }, (opts.headers || {}));

        if (opts.idempotencyKey) headers["Idempotency-Key"] = opts.idempotencyKey;
        if (opts.token) headers["Authorization"] = "Bearer " + opts.token;
        if (opts.roomGrant) headers["X-Room-Grant"] = opts.roomGrant;

        const res = await fetch(url, {
            method: opts.method || "GET",
            headers,
            body: opts.body ? JSON.stringify(opts.body) : undefined
        });

        const payload = await parseJsonSafe(res);
        if (!res.ok || (payload && payload.ok === false)) {
            const e = new Error(payload?.message || "Request failed");
            e.code = payload?.code || ("HTTP_" + res.status);
            e.request_id = payload?.request_id || null;
            e.status = res.status;
            throw e;
        }
        return payload;
    }

    // Expose legacy surface:
    const APIClient = {
        request,
        async getExpedientes(filters) {
            const query = new URLSearchParams(filters).toString();
            return request(`/procesos?${query}`);
        },
        async getExpediente(id) {
            return request(`/procesos/${id}`);
        },
        async saveExpediente(data, id = null) {
            if (id) return request(`/procesos/${id}`, 'PUT', data);
            return request('/procesos', 'POST', data);
        },
        async deleteExpediente(id) {
            return request(`/procesos/${id}`, 'DELETE');
        },
        async analyzeCriminalCase(query) {
            return request(`/analysis/criminal?query=${encodeURIComponent(query)}`, 'POST');
        },
        async submitSupportTicket(data) {
            return request('/support/ticket', 'POST', data);
        },
        async dispatchJulesTask(data) {
            const permit = await request('/hotel/permits/jules', 'POST', {
                scope: { actions: [data.action], max_duration_sec: 600 }
            });
            return request('/sys/dispatch', 'POST', data, {
                'X-Jules-Permit': JSON.stringify(permit)
            });
        },
        async fetchJulesReport(taskId) {
            return request(`/sys/status/${taskId}`);
        }
    };

    window.GahenaxAPI = APIClient;
})();
