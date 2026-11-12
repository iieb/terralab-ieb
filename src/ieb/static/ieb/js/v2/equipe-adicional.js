/**
 * equipe-adicional.js — Modal CRUD de usuários adicionais + loadEquipeAdicional
 *
 * Issue #7: extraído de script_v2.js (linhas 165-269, 155-158, 424-443).
 *
 * Exports:
 *   - usuariosAdicionaisSelecionados: Map<userId, {label}>
 *   - renderUsuariosAdicionaisSelecionados(): renderiza badges + inputs hidden
 *   - loadOrganizacoesEquipeAdicional(projetoId): popula #id_organizacao_equipe_adicional
 *   - loadUsuariosEquipeAdicional(projetoId, instituicaoId): popula checkboxes de usuários
 *   - loadEquipeAdicional(projetoId, equipeSelecionados): carrega equipe adicional (GET)
 *   - loadAndSelectEquipe(projetoId, equipeId): popula #id_equipe_projeto
 *   - abrirModalEquipeAdicional() / fecharModalEquipeAdicional()
 *   - confirmarUsuariosEquipeAdicional(): fecha modal + renderiza selecionados
 *   - initEquipeAdicionalListeners(): conecta botões do modal
 *
 * Dependências:
 *   - state.js (state.urls.*)
 *   - utils.js (fetchJson)
 */
import { state } from './state.js';
import { fetchJson } from './utils.js';

export const usuariosAdicionaisSelecionados = new Map();

export function renderUsuariosAdicionaisSelecionados() {
    const resumo = document.getElementById('equipe-adicional-selecionados');
    const inputs = document.getElementById('usuarios-adicionais-inputs');
    if (!resumo || !inputs) return;
    resumo.innerHTML = '';
    inputs.innerHTML = '';
    if (usuariosAdicionaisSelecionados.size === 0) {
        inputs.innerHTML = '<input type="hidden" name="usuarios_adicionais" value="">';
        resumo.innerHTML = '<p class="hint">Nenhum usuário adicional selecionado.</p>';
        return;
    }
    usuariosAdicionaisSelecionados.forEach((info, userId) => {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'usuarios_adicionais';
        input.value = userId;
        inputs.appendChild(input);

        const badge = document.createElement('span');
        badge.className = 'badge bg-secondary me-1 mb-1';
        badge.textContent = info.label;
        resumo.appendChild(badge);
    });
}

export async function loadOrganizacoesEquipeAdicional(projetoId) {
    const select = document.getElementById('id_organizacao_equipe_adicional');
    if (!select) return;
    if (!projetoId) {
        select.innerHTML = '<option value="">Selecione uma organização</option>';
        return;
    }
    const data = await fetchJson(`${state.urls.projetoOrganizacoes}?projeto=${projetoId}`);
    select.innerHTML = '<option value="">Selecione uma organização</option>';
    data.forEach(option => {
        const opt = document.createElement('option');
        opt.value = option.id;
        opt.textContent = option.label || option.sigla || option.nome || '';
        select.appendChild(opt);
    });
}

export async function loadUsuariosEquipeAdicional(projetoId, instituicaoId) {
    const container = document.getElementById('usuarios-equipe-adicional');
    if (!container) return;
    container.innerHTML = '';
    if (!projetoId || !instituicaoId) return;
    const data = await fetchJson(`${state.urls.projetoUsuarios}?projeto=${projetoId}&instituicao=${instituicaoId}`);
    data.forEach(user => {
        const userId = user.user_id;
        const userLabel = user.label || user.nome || '';
        const label = document.createElement('label');
        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.className = 'usuario-adicional-opcao';
        cb.value = userId;
        cb.setAttribute('data-label', userLabel);
        if (usuariosAdicionaisSelecionados.has(String(userId))) {
            cb.checked = true;
        }
        label.appendChild(cb);
        label.appendChild(document.createTextNode(' ' + (userLabel || userId)));
        container.appendChild(label);
    });
}

export async function loadAndSelectEquipe(projetoId, equipeId) {
    const select = document.getElementById('id_equipe_projeto');
    if (!select) return;
    if (!projetoId) {
        select.innerHTML = '<option value="">Selecione uma equipe</option>';
        select.disabled = true;
        return;
    }
    const data = await fetchJson(`${state.urls.equipes}?projeto=${projetoId}`);
    data.sort((a, b) => a.nome.localeCompare(b.nome));
    select.innerHTML = '<option value="">Selecione uma equipe</option>';
    data.forEach(item => {
        const opt = document.createElement('option');
        opt.value = item.id;
        opt.textContent = item.nome;
        select.appendChild(opt);
    });
    if (equipeId) {
        select.value = String(equipeId);
    }
    select.disabled = false;
}

export async function loadEquipeAdicional(projetoId, equipeSelecionados) {
    usuariosAdicionaisSelecionados.clear();
    await loadOrganizacoesEquipeAdicional(projetoId);
    if (Array.isArray(equipeSelecionados) && equipeSelecionados.length > 0) {
        // Pré-popular usuariosAdicionaisSelecionados com IDs do bound state
        equipeSelecionados.forEach(id => {
            usuariosAdicionaisSelecionados.set(String(id), { label: `(carregando: ${id})` });
        });
    }
    renderUsuariosAdicionaisSelecionados();
}

export function abrirModalEquipeAdicional() {
    const projetoId = document.getElementById('id_projeto').value;
    if (!projetoId) {
        alert('Selecione um projeto antes de adicionar equipe adicional.');
        return;
    }
    const modal = document.getElementById('modal-equipe-adicional');
    if (!modal) return;
    loadOrganizacoesEquipeAdicional(projetoId)
        .catch(err => console.error('Erro ao carregar organizações:', err));
    modal.hidden = false;
    modal.setAttribute('aria-hidden', 'false');
    modal.style.display = 'block';
}

export function fecharModalEquipeAdicional() {
    const modal = document.getElementById('modal-equipe-adicional');
    if (!modal) return;
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
    modal.style.display = 'none';
}

export function confirmarUsuariosEquipeAdicional() {
    // Remove all users that appear in the current modal's checkboxes
    // (both checked and unchecked) before re-adding the checked ones.
    // This ensures Cancel leaves the Map untouched (no change listeners).
    document.querySelectorAll('.usuario-adicional-opcao').forEach(input => {
        usuariosAdicionaisSelecionados.delete(String(input.value));
    });
    document.querySelectorAll('.usuario-adicional-opcao:checked').forEach(input => {
        usuariosAdicionaisSelecionados.set(String(input.value), {
            label: input.dataset.label || input.value,
        });
    });
    renderUsuariosAdicionaisSelecionados();
    fecharModalEquipeAdicional();
}

export function initEquipeAdicionalListeners() {
    const btnAdicionar = document.getElementById('btn-adicionar-equipe-adicional');
    if (btnAdicionar) {
        btnAdicionar.addEventListener('click', abrirModalEquipeAdicional);
    }
    ['btn-fechar-equipe-adicional', 'btn-cancelar-equipe-adicional'].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) btn.addEventListener('click', fecharModalEquipeAdicional);
    });
    const btnConfirmar = document.getElementById('btn-confirmar-equipe-adicional');
    if (btnConfirmar) {
        btnConfirmar.addEventListener('click', confirmarUsuariosEquipeAdicional);
    }
    const org = document.getElementById('id_organizacao_equipe_adicional');
    if (org) {
        org.addEventListener('change', function () {
            const projetoId = document.getElementById('id_projeto').value;
            loadUsuariosEquipeAdicional(projetoId, this.value)
                .catch(err => console.error('Erro ao carregar usuários:', err));
        });
    }
}
