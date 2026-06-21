/**
 * ajax-loaders.js — Carregadores AJAX de selects dependentes
 *
 * Issue #7: extraído de script_v2.js (linhas 117-158).
 *
 * Exports:
 *   - loadAndSelectComponente(projetoId, componenteId): popula #id_componente
 *   - loadAndSelectAtividade(componenteId, atividadeId): popula #id_atividade
 *   - loadAndSelectSubatividade(atividadeId, subatividadeId): popula #id_subatividade
 *
 * NOTA: loadAndSelectEquipe foi MOVIDO para equipe-adicional.js (revisão Codex).
 *
 * Dependências:
 *   - state.js (state.urls.*)
 *   - utils.js (fetchJson, populateSelect, resetSelect)
 */
import { state } from './state.js';
import { fetchJson, populateSelect, resetSelect } from './utils.js';

export async function loadAndSelectComponente(projetoId, componenteId) {
    const select = document.getElementById('id_componente');
    if (!select) return;
    resetSelect(select, 'Selecione um componente', true);
    if (!projetoId) return;
    const data = await fetchJson(`${state.urls.componentes}?projeto=${projetoId}`);
    data.sort((a, b) => a.nome.localeCompare(b.nome));
    populateSelect(select, data);
    if (componenteId) {
        select.value = String(componenteId);
    }
    select.disabled = false;
}

export async function loadAndSelectAtividade(componenteId, atividadeId) {
    const select = document.getElementById('id_atividade');
    if (!select) return;
    resetSelect(select, 'Selecione uma atividade', true);
    if (!componenteId) return;
    const data = await fetchJson(`${state.urls.atividades}?componente=${componenteId}`);
    data.sort((a, b) => a.nome.localeCompare(b.nome));
    populateSelect(select, data);
    if (atividadeId) {
        select.value = String(atividadeId);
    }
    select.disabled = false;
}

export async function loadAndSelectSubatividade(atividadeId, subatividadeId) {
    const select = document.getElementById('id_subatividade');
    const group = document.getElementById('subatividade-group');
    if (!select || !group) return;
    resetSelect(select, 'Selecione uma subatividade');
    group.style.display = 'none';
    if (!atividadeId) return;
    const data = await fetchJson(`${state.urls.subatividades}?atividade=${atividadeId}`);
    if (data.length > 0) {
        populateSelect(select, data);
        if (subatividadeId) {
            select.value = String(subatividadeId);
        }
        group.style.display = '';
    }
}
