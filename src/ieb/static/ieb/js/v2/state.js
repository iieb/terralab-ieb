/**
 * state.js — Estado global e FIELD_STEP_MAP
 *
 * Issue #7: extraído de script_v2.js (linhas 9-17, 21-25, 707-717).
 *
 * Exports:
 *   - state: objeto global mutável (urls, currentStep, totalSteps, formDirty)
 *   - initStateFromDom(): popula state.urls a partir de #url-container
 *   - FIELD_STEP_MAP: mapping field → step + label
 */
export const state = {
    urls: {},
    currentStep: 1,
    totalSteps: 3,
    formDirty: false,
};

export const FIELD_STEP_MAP = {
    'projeto':           { step: 1, label: 'Projeto' },
    'componente':        { step: 1, label: 'Componente' },
    'atividade':         { step: 1, label: 'Atividade' },
    'data_inicio':       { step: 1, label: 'Data de início' },
    'data_final':        { step: 1, label: 'Data de encerramento' },
    'local':             { step: 1, label: 'Local de realização' },
    'descricao':         { step: 2, label: 'Descrição da atividade' },
    'email_organizacao': { step: 3, label: 'E-mail para notificação' },
};

export function initStateFromDom() {
    const urlContainer = document.getElementById('url-container');
    if (!urlContainer) return false;
    state.urls.componentes        = urlContainer.dataset.urlComponentes;
    state.urls.equipes            = urlContainer.dataset.urlEquipes;
    state.urls.equipesAdicionais  = urlContainer.dataset.urlEquipesAdicionais;
    state.urls.projetoOrganizacoes = urlContainer.dataset.urlProjetoOrganizacoes;
    state.urls.projetoUsuarios    = urlContainer.dataset.urlProjetoUsuarios;
    state.urls.atividades         = urlContainer.dataset.urlAtividades;
    state.urls.indicadores        = urlContainer.dataset.urlIndicadores;
    state.urls.subatividades      = urlContainer.dataset.urlSubatividades;
    state.urls.tis                = urlContainer.dataset.urlTis;
    return true;
}
