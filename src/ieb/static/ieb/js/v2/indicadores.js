/**
 * indicadores.js — Render de indicadores (Issue #3: restrito vs direto) + renderField
 *
 * Issue #7: extraído de script_v2.js (linhas 270-309, 527-690).
 *
 * Exports:
 *   - loadAndRenderIndicadores(projetoId, atividadeId, indicadoresConfig)
 *   - applyIndicadoresValores(valores): hidrata inputs com valores do bound state
 *   - renderIndicador(item, config): cria o card de um indicador
 *   - renderField(field, fieldName): cria input/select/checkbox
 *
 * Dependências:
 *   - state.js (state.urls.indicadores)
 *   - utils.js (fetchJson)
 */
import { state } from './state.js';
import { fetchJson } from './utils.js';

export async function loadAndRenderIndicadores(projetoId, atividadeId, indicadoresConfig) {
    const container = document.getElementById('indicadores');
    const hint = document.getElementById('indicadores-hint');
    if (!container) return;
    container.innerHTML = '';
    if (!atividadeId) return;

    try {
        const data = await fetchJson(`${state.urls.indicadores}?atividade=${atividadeId}&projeto=${projetoId}`);
        if (data.length === 0) {
            if (hint) {
                hint.textContent = 'Nenhum indicador cadastrado para esta atividade.';
                hint.style.display = 'block';
            }
            return;
        }
        if (hint) hint.style.display = 'none';
        data.forEach(item => {
            const config = indicadoresConfig[item.tipo];
            if (!config) {
                console.warn(`Tipo de indicador sem configuração: "${item.tipo}"`);
                return;
            }
            container.appendChild(renderIndicador(item, config));
        });
    } catch (err) {
        console.error('Erro ao carregar indicadores:', err);
    }
}

export function applyIndicadoresValores(valores) {
    if (!valores || typeof valores !== 'object') return;
    Object.entries(valores).forEach(([key, value]) => {
        document.querySelectorAll(`[name="${CSS.escape(key)}"]`).forEach(input => {
            if (input.type === 'checkbox') {
                const list = Array.isArray(value) ? value.map(String) : [String(value)];
                input.checked = list.includes(String(input.value));
            } else if (input.type === 'radio') {
                input.checked = String(input.value) === String(value);
            } else {
                input.value = value ?? '';
            }
        });
    });
}

export function renderIndicador(item, config) {
    const card = document.createElement('div');
    card.className = 'indicator-card';

    const header = document.createElement('div');
    header.className = 'indicator-card-header';
    const h3 = document.createElement('h3');
    h3.textContent = item.nome;
    header.appendChild(h3);
    if (item.financiador_nome) {
        const badge = document.createElement('span');
        badge.className = 'indicator-financiador-badge';
        badge.textContent = item.financiador_nome;
        header.appendChild(badge);
    }
    card.appendChild(header);

    const body = document.createElement('div');
    body.className = 'indicator-card-body';

    const prefix = item.is_fin ? `indicadores_fin_${item.id}` : `indicadores_${item.id}`;
    const desag = item.desagregacoes || {};

    // Filtro por desag_key + mode (Issue #3: area restrito vs direto)
    let activeConfig = config.filter(f => !f.desag_key || desag[f.desag_key]);

    // Filtrar por modo para indicadores tipo 'area' (Greptile P1 PR #25: guard)
    const isRestrito = item.tipo === 'area' && desag.desag_restrito && !desag.desag_direto && !desag.desag_indireto;
    const isDireto   = item.tipo === 'area' && (desag.desag_direto || desag.desag_indireto) && !desag.desag_restrito;
    if (isRestrito || isDireto) {
        const targetMode = isRestrito ? 'restrito' : 'direto';
        activeConfig = activeConfig.filter(f => !f.mode || f.mode === targetMode);
    }

    const numericFields = activeConfig.filter(f => f.type === 'number');
    const otherFields   = activeConfig.filter(f => f.type !== 'number');

    // Seletor de plano para indicadores tipo 'planos'
    if (item.tipo === 'planos' && Array.isArray(item.available_plans)) {
        const planoWrapper = document.createElement('div');
        planoWrapper.className = 'field-group';
        const planoLabel = document.createElement('label');
        planoLabel.textContent = 'Plano';
        const planoSelect = document.createElement('select');
        planoSelect.name = `${prefix}_plano_id`;
        planoSelect.required = true;
        planoSelect.appendChild(new Option('-- Selecione o plano --', ''));
        item.available_plans.forEach(p => {
            planoSelect.appendChild(new Option(`${p.nome} (${p.situacao})`, p.id));
        });
        planoWrapper.appendChild(planoLabel);
        planoWrapper.appendChild(planoSelect);
        body.appendChild(planoWrapper);

        const sitWrapper = document.createElement('div');
        sitWrapper.className = 'field-group';
        const sitLabel = document.createElement('label');
        sitLabel.textContent = 'Nova situação';
        const sitSelect = document.createElement('select');
        sitSelect.name = `${prefix}_situacao_nova`;
        sitSelect.required = true;
        [['em desenvolvimento', 'Em Desenvolvimento'], ['proposto', 'Proposto'], ['adotado', 'Adotado'], ['implementado', 'Implementado']].forEach(([val, label]) => {
            sitSelect.appendChild(new Option(label, val));
        });
        sitWrapper.appendChild(sitLabel);
        sitWrapper.appendChild(sitSelect);
        body.appendChild(sitWrapper);
    }

    // Campos numéricos em grid
    if (numericFields.length > 0) {
        const grid = document.createElement('div');
        grid.className = 'numeric-grid';
        numericFields.forEach(field => {
            grid.appendChild(renderField(field, `${prefix}_${field.name}`));
        });
        body.appendChild(grid);
    }

    // Demais campos
    otherFields.forEach(field => {
        body.appendChild(renderField(field, `${prefix}_${field.name}`));
    });

    // Issue #3: total HA auto-calculado (modo direto)
    if (isDireto) {
        const totalDisplay = document.createElement('div');
        totalDisplay.className = 'area-total-ha';
        totalDisplay.style.cssText = 'margin-top: 12px; padding: 8px 12px; background: #e8f5e9; border-left: 4px solid #2e7d32; font-weight: bold; color: #2e7d32;';
        totalDisplay.textContent = 'Total calculado: 0,00 ha';
        body.appendChild(totalDisplay);

        const recalcularTotal = () => {
            let total = 0;
            body.querySelectorAll('input[type="checkbox"][data-area]:checked').forEach(cb => {
                total += parseFloat(cb.dataset.area) || 0;
            });
            totalDisplay.textContent = `Total calculado: ${total.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2})} ha`;
        };
        body.addEventListener('change', (e) => {
            if (e.target.type === 'checkbox' && e.target.dataset.area) {
                recalcularTotal();
            }
        });
        recalcularTotal();
    }

    card.appendChild(body);
    return card;
}

export function renderField(field, fieldName) {
    const wrapper = document.createElement('div');
    wrapper.className = 'field-group';

    const label = document.createElement('label');
    label.textContent = field.label;
    wrapper.appendChild(label);

    if (field.type === 'number' || field.type === 'text') {
        const input = document.createElement('input');
        input.type = field.type;
        input.name = fieldName;
        input.placeholder = field.placeholder || field.label;
        if (field.step) input.step = field.step;
        wrapper.appendChild(input);

    } else if (field.type === 'select') {
        field.options.forEach(option => {
            const div = document.createElement('div');
            div.className = 'radio-option';
            const inputId = `${fieldName}_${option.value}`;
            const input = document.createElement('input');
            input.type = 'radio';
            input.id = inputId;
            input.name = fieldName;
            input.value = option.value;
            const lbl = document.createElement('label');
            lbl.setAttribute('for', inputId);
            lbl.textContent = option.label;
            div.appendChild(input);
            div.appendChild(lbl);
            wrapper.appendChild(div);
        });

    } else if (field.type === 'checkbox') {
        field.options.forEach(option => {
            const div = document.createElement('div');
            div.className = 'checkbox-option';
            // Issue #3: data-area para auto-cálculo de total HA
            const inputId = `${fieldName}_${option.value}`;
            const input = document.createElement('input');
            input.type = 'checkbox';
            input.id = inputId;
            input.name = fieldName;
            input.value = option.value;
            if (option.area !== undefined && option.area !== null) {
                input.dataset.area = String(option.area);
            }
            const lbl = document.createElement('label');
            lbl.setAttribute('for', inputId);
            lbl.textContent = option.area
                ? `${option.label} (${Number(option.area).toLocaleString('pt-BR', {minimumFractionDigits: 0, maximumFractionDigits: 2})} ha)`
                : option.label;
            div.appendChild(input);
            div.appendChild(lbl);
            wrapper.appendChild(div);
        });
    }

    return wrapper;
}
