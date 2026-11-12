/**
 * form_v2.js — ENTRY POINT do form de registro de atividade v2
 *
 * Issue #7: Orquestra todos os módulos e cascatas de select dependentes.
 *
 * Carregado via <script type="module"> que é defer — DOM já está pronto
 * quando este módulo executa. Ainda assim, espera DOMContentLoaded por
 * segurança (e porque o template pode injetar #url-container depois).
 *
 * Dependências:
 *   - state.js (initStateFromDom)
 *   - navigation.js (initNavigationListeners)
 *   - validation.js (initValidationListeners)
 *   - ajax-loaders.js (loadAndSelect*)
 *   - equipe-adicional.js (loadAndSelectEquipe, loadEquipeAdicional, initEquipeAdicionalListeners, renderUsuariosAdicionaisSelecionados)
 *   - indicadores.js (loadAndRenderIndicadores, applyIndicadoresValores)
 *   - submit.js (initSubmitHandler)
 *   - hydration.js (hydrateBoundState)
 */
import { state, initStateFromDom } from './state.js';
import { resetSelect } from './utils.js';
import { initNavigationListeners } from './navigation.js';
import { initValidationListeners } from './validation.js';
import { loadAndSelectComponente, loadAndSelectAtividade, loadAndSelectSubatividade, loadTIsPorRegiao } from './ajax-loaders.js';
import { loadAndSelectEquipe, loadEquipeAdicional, renderUsuariosAdicionaisSelecionados, initEquipeAdicionalListeners } from './equipe-adicional.js';
import { loadAndRenderIndicadores, applyIndicadoresValores } from './indicadores.js';
import { initSubmitHandler } from './submit.js';
import { hydrateBoundState } from './hydration.js';

// indicadoresConfig é injetado pelo template via window.indicadoresConfig
const indicadoresConfig = window.indicadoresConfig || {};

document.addEventListener('DOMContentLoaded', () => {
    if (!initStateFromDom()) return;  // #url-container ausente

    // Listeners de inicialização
    initNavigationListeners();
    initValidationListeners();
    initEquipeAdicionalListeners();
    initSubmitHandler();

    // Cascatas de selects dependentes
    initProjetoCascade();
    initComponenteCascade();
    initAtividadeCascade();

    // Misc (collapsibles + file upload)
    initCollapsibles();
    initFileUploadFeedback();

    // D06 + D08: toggles
    initSubatividadeOutroToggle();
    initSemControleListaToggle();

    // D12+D13: toggle terra indígena
    initTerraIndigenaToggle();

    // Chamadas iniciais
    renderUsuariosAdicionaisSelecionados();
    hydrateBoundState(indicadoresConfig);
});

function initProjetoCascade() {
    const projetoSelect = document.getElementById('id_projeto');
    if (!projetoSelect) return;
    projetoSelect.addEventListener('change', function () {
        const projetoId = this.value;
        const compSelect  = document.getElementById('id_componente');
        const ativSelect  = document.getElementById('id_atividade');
        const subSelect   = document.getElementById('id_subatividade');
        const subGroup    = document.getElementById('subatividade-group');
        const indicadores = document.getElementById('indicadores');

        // Reset selects dependentes
        resetSelect(compSelect, 'Selecione um componente', true);
        resetSelect(ativSelect, 'Selecione uma atividade', true);
        resetSelect(subSelect, 'Selecione uma subatividade');
        if (subGroup) subGroup.style.display = 'none';
        if (indicadores) indicadores.innerHTML = '';

        if (!projetoId) return;

        loadAndSelectComponente(projetoId).catch(err => console.error('Falha ao carregar componente:', err));
        loadAndSelectEquipe(projetoId).catch(err => console.error('Falha ao carregar equipe:', err));
        loadEquipeAdicional(projetoId, []).catch(err => console.error('Falha ao carregar equipe adicional:', err));
    });
}

function initComponenteCascade() {
    const componenteSelect = document.getElementById('id_componente');
    if (!componenteSelect) return;
    componenteSelect.addEventListener('change', function () {
        const compId = this.value;
        const ativSelect  = document.getElementById('id_atividade');
        const subSelect   = document.getElementById('id_subatividade');
        const subGroup    = document.getElementById('subatividade-group');
        const indicadores = document.getElementById('indicadores');

        resetSelect(ativSelect, 'Selecione uma atividade', true);
        resetSelect(subSelect, 'Selecione uma subatividade');
        if (subGroup) subGroup.style.display = 'none';
        if (indicadores) indicadores.innerHTML = '';

        if (!compId) return;
        loadAndSelectAtividade(compId).catch(err => console.error('Falha ao carregar atividade:', err));
    });
}

function initAtividadeCascade() {
    const atividadeSelect = document.getElementById('id_atividade');
    if (!atividadeSelect) return;
    atividadeSelect.addEventListener('change', function () {
        const atividadeId = this.value;
        const projetoId = document.getElementById('id_projeto').value;
        if (!atividadeId) {
            const subatividadeGroup = document.getElementById('subatividade-group');
            if (subatividadeGroup) subatividadeGroup.style.display = 'none';
            return;
        }
        loadAndSelectSubatividade(atividadeId).catch(err => console.error('Falha ao carregar subatividade:', err));
        loadAndRenderIndicadores(projetoId, atividadeId, indicadoresConfig).catch(err => console.error('Falha ao renderizar indicadores:', err));
    });
}

// D06: toggle campo "Outros" subatividade
function initSubatividadeOutroToggle() {
    const subSelect = document.getElementById('id_subatividade');
    const outroGroup = document.getElementById('subatividade-outro-group');
    if (!subSelect || !outroGroup) return;
    subSelect.addEventListener('change', function() {
        const isOutro = this.value === 'outro';
        outroGroup.style.display = isOutro ? 'block' : 'none';
    });
}

// D08: toggle área de lista de presença
function initSemControleListaToggle() {
    const checkbox = document.getElementById('id_sem_controle_lista');
    const listaArea = document.getElementById('lista-upload-area');
    if (!checkbox || !listaArea) return;
    const toggle = () => {
        listaArea.style.opacity = checkbox.checked ? '0.5' : '1';
        listaArea.style.pointerEvents = checkbox.checked ? 'none' : 'auto';
    };
    checkbox.addEventListener('change', toggle);
    toggle();
}

// D12+D13: toggle "É terra indígena?" — mostra/esconde selects de região/TI
function initTerraIndigenaToggle() {
    const checkbox    = document.getElementById('id_eh_terra_indigena');
    const tiGroup     = document.getElementById('local-ti-group');
    const livreGroup  = document.getElementById('local-livre-group');
    const localInput  = document.getElementById('id_local');
    const regiaoSelect = document.getElementById('id_regiao_ti');
    const hiddenTi    = document.getElementById('id_ti_selecionada');

    if (!checkbox || !tiGroup || !livreGroup) return;

    function toggle() {
        if (checkbox.checked) {
            tiGroup.style.display = '';
            livreGroup.style.display = 'none';
            if (localInput) localInput.value = '';
            // P2-A FIX: restaurar TIs se região já selecionada (re-render com erro)
            if (regiaoSelect && regiaoSelect.value) {
                const tiId = hiddenTi ? hiddenTi.value : '';
                loadTIsPorRegiao(regiaoSelect.value, tiId);
            }
        } else {
            tiGroup.style.display = 'none';
            livreGroup.style.display = '';
            if (hiddenTi) hiddenTi.value = '';
        }
    }

    checkbox.addEventListener('change', toggle);
    if (regiaoSelect) {
        regiaoSelect.addEventListener('change', function() {
            loadTIsPorRegiao(this.value);
        });
    }
    toggle(); // init
}

function initCollapsibles() {
    document.querySelectorAll('.collapsible-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            btn.classList.toggle('open');
            const content = btn.nextElementSibling;
            if (content) content.classList.toggle('open');
        });
    });
}

function initFileUploadFeedback() {
    document.querySelectorAll('.file-upload-area input[type="file"]').forEach(input => {
        const label = input.closest('.file-upload-area').querySelector('.file-label');
        if (label) label.dataset.default = label.textContent;
        input.addEventListener('change', function () {
            if (!label) return;
            if (this.files && this.files.length > 0) {
                label.textContent = this.files.length === 1
                    ? this.files[0].name
                    : `${this.files.length} arquivos selecionados`;
                label.style.color = '#d26b16';
            } else {
                label.textContent = label.dataset.default;
                label.style.color = '';
            }
        });
    });
}
