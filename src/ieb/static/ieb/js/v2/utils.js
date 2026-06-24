/**
 * utils.js — Utilitários genéricos (sem DOM events)
 *
 * Issue #7: extraído de script_v2.js (linhas 105-122, 831-843).
 *
 * Exports:
 *   - fetchJson(url): wrapper sobre fetch com error handling
 *   - readBoundState(): lê form-bound-state injetado pelo template
 *   - resetSelect(select, placeholder, disable): limpa select
 *   - populateSelect(select, data): popula select com [{id, nome}]
 */
export async function fetchJson(url) {
    const r = await fetch(url);
    if (!r.ok) {
        const text = await r.text();
        throw new Error(`HTTP ${r.status}: ${text.substring(0, 300)}`);
    }
    return r.json();
}

export function readBoundState() {
    const el = document.getElementById('form-bound-state');
    if (!el) return {};
    try {
        return JSON.parse(el.textContent || '{}');
    } catch (e) {
        console.error('Erro ao parsear form-bound-state:', e);
        return {};
    }
}

export function resetSelect(select, placeholder, disable = false) {
    if (!select) return;
    select.innerHTML = `<option value="">${placeholder}</option>`;
    select.disabled = disable;
}

export function populateSelect(select, data) {
    if (!select) return;
    data.forEach(item => {
        const opt = document.createElement('option');
        opt.value = item.id;
        opt.textContent = item.nome;
        select.appendChild(opt);
    });
}
