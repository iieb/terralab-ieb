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

/**
 * D12+D13: Carrega TIs filtradas por região (SULAM ou RR).
 * Popula o select visível (#id_ti_selecionada_display) e sincroniza
 * o hidden field (#id_ti_selecionada) com o ID selecionado.
 */
export async function loadTIsPorRegiao(regiao, tiSelecionadaId) {
    const displaySelect = document.getElementById('id_ti_selecionada_display');
    const hiddenInput = document.getElementById('id_ti_selecionada');
    if (!displaySelect || !hiddenInput) return;

    resetSelect(displaySelect, 'Carregando...', true);
    hiddenInput.value = '';  // P1-2 FIX: limpa TI stale ao trocar região

    if (!regiao) {
        resetSelect(displaySelect, 'Selecione uma região primeiro');
        return;
    }

    try {
        const data = await fetchJson(`${state.urls.tis}?regiao=${encodeURIComponent(regiao)}`);
        if (data.length > 0) {
            // P1 FIX: usar populateSelect (textContent) em vez de innerHTML — evita XSS
            resetSelect(displaySelect, 'Selecione uma TI');
            populateSelect(displaySelect, data);
            displaySelect.disabled = false;
            // Restaurar seleção prévia (re-render com erro)
            if (tiSelecionadaId) {
                displaySelect.value = String(tiSelecionadaId);
                hiddenInput.value = String(tiSelecionadaId);
            }
        } else {
            resetSelect(displaySelect, 'Nenhuma TI encontrada para esta região');
        }
    } catch (e) {
        resetSelect(displaySelect, 'Erro ao carregar TIs');
        console.error('Erro ao carregar TIs:', e);
    }

    // P2 FIX: registrar listener apenas uma vez (evita acúmulo)
    if (!displaySelect._tiChangeListenerAdded) {
        displaySelect.addEventListener('change', function() {
            const selectedOption = this.options[this.selectedIndex];
            hiddenInput.value = this.value || '';

            // Popular #id_local com nome da TI + região
            const localInput = document.getElementById('id_local');
            if (localInput && selectedOption && this.value) {
                const nome = selectedOption.textContent || '';
                const regiaoSelect = document.getElementById('id_regiao_ti');
                const regiao = regiaoSelect ? regiaoSelect.value : '';
                localInput.value = regiao
                    ? `${nome} — TI (${regiao})`
                    : `${nome} — TI`;
            }
        });
        displaySelect._tiChangeListenerAdded = true;
    }
}
