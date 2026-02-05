/**
 * GAHENAX CORE - App Orchestrator
 * Lex-Tech Tribunal Digital
 */

const App = {
    async init() {
        console.log("GAHENAX Core Initializing (Lex-Tech Standard)...");

        // Initialize Layout (renders header + sidebar)
        window.GahenaxLayout.init();

        // Initialize UI Engine (Registers its own shared delegation)
        window.GahenaxRender.init('content');

        // Main App Delegation (Header, Sidebar, Search, Chat)
        this.setupGlobalDelegation();

        // Sync Initial State
        const initialState = window.GahenaxStore.state;
        this.updateUI(initialState);

        // Check for direct view navigation
        const urlParams = new URLSearchParams(window.location.search);
        const view = urlParams.get('view');
        if (view && ['settings', 'support', 'form', 'list'].includes(view)) {
            this.navigate(view);
        }
    },

    setupGlobalDelegation() {
        // Delegación de CLICKS Globales
        document.body.addEventListener('click', (e) => {
            const el = e.target.closest('[data-click]');
            if (!el) return;

            const action = el.dataset.click;

            // Handle actions safely
            if (action === 'navigate') {
                e.preventDefault();
                this.navigate(el.dataset.view);
            } else if (action === 'performAISearch') {
                this.performAISearch();
            } else if (action === 'toggleChat') {
                this.toggleChat();
            } else if (action === 'sendChatMessage') {
                this.sendChatMessage();
            } else if (action === 'alert') {
                alert(el.dataset.message);
            }
        });

        // Delegación de CHANGE (Role Selector)
        document.body.addEventListener('change', (e) => {
            const el = e.target.closest('[data-change]');
            if (!el) return;

            if (el.dataset.change === 'setRole') {
                window.GahenaxStore.setRole(el.value);
                const display = document.getElementById('current-user-display');
                if (display) display.innerText = el.value.toUpperCase();
            }
        });

        // Delegación de KEYPRESS (Chat input)
        document.body.addEventListener('keypress', (e) => {
            const el = e.target.closest('[data-keypress]');
            if (!el) return;

            if (el.dataset.keypress === 'sendChat' && e.key === 'Enter') {
                this.sendChatMessage();
            }
        });
    },

    navigate(view) {
        // Clear edit state if navigating away from form
        if (view !== 'form') window.GahenaxStore.state.editData = null;

        window.GahenaxStore.setView(view);
        this.updateActiveNav(`nav-${view === 'list' ? 'list' : (view === 'form' ? 'create' : (view === 'support' ? 'support' : 'settings'))}`);
    },

    updateUI(state) {
        window.GahenaxRender.renderLayout(state);
    },

    updateActiveNav(id) {
        document.querySelectorAll('.lex-sidebar a').forEach(a => a.classList.remove('active'));
        const el = document.getElementById(id);
        if (el) el.classList.add('active');
    },

    updateFilter(key, val) {
        const filters = { ...window.GahenaxStore.state.filters, [key]: val };
        window.GahenaxStore.setFilters(filters);
    },

    async viewDetail(id) {
        window.GahenaxStore.state.activeId = id;
        this.navigate('detail');
    },

    async editExpediente(id) {
        try {
            const data = await window.GahenaxAPI.getExpediente(id);
            window.GahenaxStore.state.editData = data;
            this.navigate('form');
        } catch (err) { alert(err.message); }
    },

    async performAISearch() {
        const input = document.getElementById('ai-search-input');
        const query = input?.value.trim();
        if (!query) return;

        window.GahenaxRender.clearContent();
        try {
            const result = await window.GahenaxAPI.analyzeCriminalCase(query);
            window.GahenaxStore.state.lastAnalysis = result;
            window.GahenaxStore.state.lastQuery = query;
            this.navigate('analysis');
        } catch (err) { window.GahenaxRender.renderError(err); }
    },

    toggleChat() {
        const widget = document.getElementById('ai-chat-widget');
        if (widget) widget.classList.toggle('hidden');
    },

    async sendChatMessage() {
        const input = document.getElementById('chat-input');
        const container = document.getElementById('chat-messages');
        const text = input?.value.trim();
        if (!text || !container) return;

        container.innerHTML += `<div class="chat-message user" style="border-radius:0; border:1px solid var(--lex-border); background:rgba(255,255,255,0.02);">${text}</div>`;
        input.value = '';
        container.scrollTop = container.scrollHeight;

        try {
            container.innerHTML += `<div class="chat-message assistant" id="lex-typing">Iniciando consulta al motor jurídico...</div>`;
            const result = await window.GahenaxAPI.analyzeCriminalCase(text);
            const typing = document.getElementById('lex-typing');
            if (typing) typing.remove();

            // Usamos delegación para el botón del chat también
            const btnHtml = `<button class="lex-btn" style="padding:0.2rem 0.6rem; font-size:0.6rem;" data-click="navigate" data-view="analysis" data-analysis='${JSON.stringify(result).replace(/'/g, "&apos;")}' data-query="${text}">VER INFORME EXPERTO</button>`;

            container.innerHTML += `
                <div class="chat-message assistant" style="border-radius:0; border:1px solid var(--lex-primary);">
                    <span class="accent-color" style="font-weight:700;">GAHENAX LEGAL REPORT:</span><br>
                    ${result.analysis.substring(0, 150)}...
                    <br><br>
                    ${btnHtml}
                </div>`;
            container.scrollTop = container.scrollHeight;

            // Manual state sync for this special case (chat report data transfer)
            window.GahenaxStore.state.lastAnalysis = result;
            window.GahenaxStore.state.lastQuery = text;

        } catch (err) {
            const typing = document.getElementById('lex-typing');
            if (typing) typing.remove();
            container.innerHTML += `<div class="chat-message assistant" style="color:var(--lex-error)">FALLO DE CONEXIÓN: ${err.message}</div>`;
        }
    }
};

window.App = App;

// Initialization
document.addEventListener('DOMContentLoaded', () => App.init());
