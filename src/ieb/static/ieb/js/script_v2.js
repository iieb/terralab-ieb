document.addEventListener('DOMContentLoaded', function () {

    // ----------------------------------------------------------------
    // URLs
    // ----------------------------------------------------------------
    const urlContainer = document.getElementById('url-container');
    if (!urlContainer) return;

    const urlComponentes       = urlContainer.dataset.urlComponentes;
    const urlEquipes           = urlContainer.dataset.urlEquipes;
    const urlEquipesAdicionais = urlContainer.dataset.urlEquipesAdicionais;
    const urlProjetoOrganizacoes = urlContainer.dataset.urlProjetoOrganizacoes;
    const urlProjetoUsuarios = urlContainer.dataset.urlProjetoUsuarios;
    const urlAtividades        = urlContainer.dataset.urlAtividades;
    const urlIndicadores       = urlContainer.dataset.urlIndicadores;
    const urlSubatividades     = urlContainer.dataset.urlSubatividades;

    // ----------------------------------------------------------------
    // Stepper
    // ----------------------------------------------------------------
    let currentStep = 1;
    const totalSteps = 3;

    // A1 v2 (2026-06-10): flag de dados não salvos para alerta beforeunload
    let formDirty = false;
    document.getElementById('main-form').addEventListener('input', () => {
        formDirty = true;
    });
    document.getElementById('main-form').addEventListener('submit', () => {
        formDirty = false;  // submit limpa o flag (sucesso do POST)
    });
    window.addEventListener('beforeunload', (e) => {
        if (formDirty) {
            e.preventDefault();
            e.returnValue = '';  // dispara diálogo nativo
            return '';
        }
    });

    function goToStep(step) {
        document.querySelectorAll('.form-step').forEach(el => el.classList.remove('active'));
        document.getElementById(`step-${step}`).classList.add('active');

        document.querySelectorAll('.step').forEach(el => {
            const s = parseInt(el.dataset.step);
            el.classList.remove('active', 'completed');
            if (s === step) el.classList.add('active');
            if (s < step)  el.classList.add('completed');
        });

        document.querySelectorAll('.step-line').forEach((line, idx) => {
            line.classList.toggle('completed', idx < step - 1);
        });

        currentStep = step;
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    document.getElementById('btn-to-step2').addEventListener('click', () => {
        if (validateStep(1)) goToStep(2);
    });
    document.getElementById('btn-to-step3').addEventListener('click', () => {
        if (validateStep(2)) goToStep(3);
    });
    document.getElementById('btn-back-to-step1').addEventListener('click', () => goToStep(1));
    document.getElementById('btn-back-to-step2').addEventListener('click', () => goToStep(2));

    // ----------------------------------------------------------------
    // Validação por etapa
    // ----------------------------------------------------------------
    function validateStep(step) {
        const stepEl = document.getElementById(`step-${step}`);
        const required = stepEl.querySelectorAll('[required]');
        let valid = true;
        required.forEach(field => {
            if (!field.value.trim()) {
                markInvalid(field);
                valid = false;
            } else {
                markValid(field);
            }
        });
        // Após o loop (que pode ter chamado markValid em dataFinal),
        // re-verifica o intervalo de datas para step 1
        if (step === 1) {
            const di = document.getElementById('id_data_inicio');
            const df = document.getElementById('id_data_final');
            const dfErr = document.getElementById('data-final-error');
            if (di && df && di.value && df.value && df.value < di.value) {
                if (dfErr) dfErr.style.display = 'block';
                markInvalid(df);
                valid = false;
            }
        }
        if (!valid) {
            const first = stepEl.querySelector('.invalid');
            if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
        return valid;
    }

    function markValid(el)   { el.classList.add('valid');   el.classList.remove('invalid'); }
    function markInvalid(el) { el.classList.add('invalid'); el.classList.remove('valid');   }

    // ----------------------------------------------------------------
    // Reidratação após POST inválido
    // ----------------------------------------------------------------
    async function fetchJson(url) {
        const r = await fetch(url);
        if (!r.ok) {
            const text = await r.text();
            throw new Error(`HTTP ${r.status}: ${text.substring(0, 300)}`);
        }
        return r.json();
    }

    function readBoundState() {
        const el = document.getElementById('form-bound-state');
        if (!el) return {};
        try { return JSON.parse(el.textContent || '{}'); } catch (e) { return {}; }
    }

    async function loadAndSelectComponente(projetoId, selectedId) {
        const select = document.getElementById('id_componente');
        if (!projetoId) return;
        const data = await fetchJson(`${urlComponentes}?projeto=${projetoId}`);
        data.sort((a, b) => a.nome.localeCompare(b.nome));
        populateSelect(select, data);
        select.disabled = false;
        if (selectedId) select.value = String(selectedId);
    }

    async function loadAndSelectAtividade(componenteId, selectedId) {
        const select = document.getElementById('id_atividade');
        if (!componenteId) return;
        const data = await fetchJson(`${urlAtividades}?componente=${componenteId}`);
        data.sort((a, b) => a.nome.localeCompare(b.nome));
        populateSelect(select, data);
        select.disabled = false;
        if (selectedId) select.value = String(selectedId);
    }

    async function loadAndSelectSubatividade(atividadeId, selectedId) {
        const select = document.getElementById('id_subatividade');
        const group = document.getElementById('subatividade-group');
        if (!atividadeId) return;
        const data = await fetchJson(`${urlSubatividades}?atividade=${atividadeId}`);
        if (data.length > 0) {
            populateSelect(select, data);
            group.style.display = '';
            if (selectedId) select.value = String(selectedId);
        }
    }

    async function loadAndSelectEquipe(projetoId, selectedId) {
        const select = document.getElementById('id_equipe_projeto');
        if (!projetoId) return;
        const data = await fetchJson(`${urlEquipes}?projeto=${projetoId}`);
        data.sort((a, b) => a.nome.localeCompare(b.nome));
        populateSelect(select, data);
        select.disabled = false;
        if (selectedId) select.value = String(selectedId);
    }

    const usuariosAdicionaisSelecionados = new Map();

    function renderUsuariosAdicionaisSelecionados() {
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
        usuariosAdicionaisSelecionados.forEach((item, userId) => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'usuarios_adicionais';
            input.value = userId;
            inputs.appendChild(input);

            const badge = document.createElement('span');
            badge.className = 'selected-item';
            badge.textContent = item.label;
            resumo.appendChild(badge);
        });
    }

    async function loadOrganizacoesEquipeAdicional(projetoId) {
        const select = document.getElementById('id_organizacao_equipe_adicional');
        if (!select || !projetoId) return;
        const data = await fetchJson(`${urlProjetoOrganizacoes}?projeto=${projetoId}`);
        select.innerHTML = '<option value="">Selecione uma organização</option>';
        data.forEach(item => {
            const option = document.createElement('option');
            option.value = item.id;
            option.textContent = item.label || item.sigla || item.nome;
            select.appendChild(option);
        });
    }

    async function loadUsuariosEquipeAdicional(projetoId, instituicaoId) {
        const container = document.getElementById('usuarios-equipe-adicional');
        if (!container || !projetoId || !instituicaoId) return;
        const data = await fetchJson(`${urlProjetoUsuarios}?projeto=${projetoId}&instituicao=${instituicaoId}`);
        container.innerHTML = '';
        if (data.length === 0) {
            container.innerHTML = '<p class="hint">Nenhum usuário encontrado para esta organização.</p>';
            return;
        }
        data.forEach(item => {
            const label = document.createElement('label');
            const cb = document.createElement('input');
            cb.type = 'checkbox';
            cb.className = 'usuario-adicional-opcao';
            cb.value = item.user_id;
            cb.setAttribute('data-label', item.label);
            if (usuariosAdicionaisSelecionados.has(String(item.user_id))) {
                cb.checked = true;
            }
            label.appendChild(cb);
            label.appendChild(document.createTextNode(' ' + item.label));
            container.appendChild(label);
        });
    }

    function abrirModalEquipeAdicional() {
        const projetoId = document.getElementById('id_projeto').value;
        if (!projetoId) {
            alert('Selecione um projeto antes de adicionar equipe adicional.');
            return;
        }
        const modal = document.getElementById('modal-equipe-adicional');
        if (!modal) return;
        modal.hidden = false;
        modal.setAttribute('aria-hidden', 'false');
        loadOrganizacoesEquipeAdicional(projetoId).catch(err => console.error('Erro ao carregar organizações:', err));
    }

    function fecharModalEquipeAdicional() {
        const modal = document.getElementById('modal-equipe-adicional');
        if (!modal) return;
        modal.hidden = true;
        modal.setAttribute('aria-hidden', 'true');
    }

    function confirmarUsuariosEquipeAdicional() {
        // Remove all users that appear in the current modal's checkboxes
        // (both checked and unchecked) before re-adding the checked ones.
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

    async function loadEquipeAdicional(projetoId, selectedIds) {
        usuariosAdicionaisSelecionados.clear();
        renderUsuariosAdicionaisSelecionados();
    }

    async function loadAndRenderIndicadores(projetoId, atividadeId) {
        const container = document.getElementById('indicadores');
        const hint = document.getElementById('indicadores-hint');
        if (!projetoId || !atividadeId) return;
        const data = await fetchJson(`${urlIndicadores}?atividade=${atividadeId}&projeto=${projetoId}`);
        container.innerHTML = '';
        if (data.length === 0) {
            hint.textContent = 'Nenhum indicador cadastrado para esta atividade.';
            hint.style.display = 'block';
            return;
        }
        hint.style.display = 'none';
        data.forEach(item => {
            const config = indicadoresConfig[item.tipo];
            if (!config) {
                console.warn(`Tipo de indicador sem configuração: "${item.tipo}"`);
                return;
            }
            container.appendChild(renderIndicador(item, config));
        });
    }

    function applyIndicadoresValores(valores) {
        if (!valores) return;
        Object.entries(valores).forEach(([name, value]) => {
            const inputs = document.querySelectorAll(`[name="${CSS.escape(name)}"]`);
            if (!inputs || inputs.length === 0) return;

            inputs.forEach(input => {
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

    async function hydrateBoundState() {
        const state = readBoundState();
        if (!state || !state.projeto) return;

        try {
            await loadAndSelectComponente(state.projeto, state.componente);
        } catch (err) {
            console.error('Erro ao reidratar componente:', err);
        }

        try {
            await loadAndSelectEquipe(state.projeto, state.equipe_projeto);
        } catch (err) {
            console.error('Erro ao reidratar equipe:', err);
        }

        try {
            await loadEquipeAdicional(state.projeto, state.equipe_adicional || []);
        } catch (err) {
            console.error('Erro ao reidratar equipe adicional:', err);
        }

        // G1-T5: restaurar usuarios adicionais salvos (independente dos selects)
        if (state.usuarios_adicionais_info && state.usuarios_adicionais_info.length > 0) {
            state.usuarios_adicionais_info.forEach(info => {
                usuariosAdicionaisSelecionados.set(String(info.user_id), {
                    label: info.label,
                });
            });
            renderUsuariosAdicionaisSelecionados();
        }

        try {
            if (state.componente) {
                await loadAndSelectAtividade(state.componente, state.atividade);
            }
            if (state.atividade) {
                await loadAndSelectSubatividade(state.atividade, state.subatividade);
                await loadAndRenderIndicadores(state.projeto, state.atividade);
                applyIndicadoresValores(state.indicadores_valores);
                // Issue #3 / Greptile P1: recalcular totais de área após hidratação
                // applyIndicadoresValores seta input.checked sem disparar 'change',
                // então o event listener que recalcula o total nunca roda.
                document.querySelectorAll('input[type="checkbox"][data-area]:checked').forEach(cb => {
                    cb.dispatchEvent(new Event('change', { bubbles: true }));
                });
            }

            const targetStep = Number(state.step || 1);
            if (targetStep >= 1 && targetStep <= totalSteps) {
                goToStep(targetStep);
            }

            // Destacar campos com erro de validação (D18)
            if (window.__errosFields && window.__errosFields.length > 0) {
                window.__errosFields.forEach(name => {
                    const el = document.querySelector(`[name="${name}"]`);
                    if (el) {
                        el.classList.add('invalid');
                        el.style.borderColor = '#dc3545';
                    }
                });
                // Scroll para o primeiro campo com erro
                setTimeout(() => {
                    const firstErr = document.querySelector('.invalid');
                    if (firstErr) {
                        firstErr.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        firstErr.focus();
                    }
                }, 300);
            }
        } catch (err) {
            console.error('Erro ao reidratar formulário:', err);
        }
    }


    document.getElementById('id_projeto').addEventListener('change', function () {
        const projetoId = this.value;

        const compSelect  = document.getElementById('id_componente');
        const ativSelect  = document.getElementById('id_atividade');

        resetSelect(compSelect,   'Selecione um componente', true);
        resetSelect(ativSelect,   'Selecione uma atividade', true);
        document.getElementById('indicadores').innerHTML = '';
        resetSelect(document.getElementById('id_subatividade'), 'Selecione uma subatividade');
        document.getElementById('subatividade-group').style.display = 'none';

        if (!projetoId) return;

        fetch(`${urlComponentes}?projeto=${projetoId}`)
            .then(r => r.json())
            .then(data => {
                data.sort((a, b) => a.nome.localeCompare(b.nome));
                populateSelect(compSelect, data);
                compSelect.disabled = false;
            });

        const equipeSelect = document.getElementById('id_equipe_projeto');
        if (equipeSelect) {
            fetch(`${urlEquipes}?projeto=${projetoId}`)
                .then(r => r.json())
                .then(data => {
                    data.sort((a, b) => a.nome.localeCompare(b.nome));
                    populateSelect(equipeSelect, data);
                    equipeSelect.disabled = false;
                });
        }

        loadEquipeAdicional(projetoId, []);
    });

    const btnAdicionarEquipeAdicional = document.getElementById('btn-adicionar-equipe-adicional');
    if (btnAdicionarEquipeAdicional) {
        btnAdicionarEquipeAdicional.addEventListener('click', abrirModalEquipeAdicional);
    }
    ['btn-fechar-equipe-adicional', 'btn-cancelar-equipe-adicional'].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) btn.addEventListener('click', fecharModalEquipeAdicional);
    });
    const btnConfirmarEquipeAdicional = document.getElementById('btn-confirmar-equipe-adicional');
    if (btnConfirmarEquipeAdicional) {
        btnConfirmarEquipeAdicional.addEventListener('click', confirmarUsuariosEquipeAdicional);
    }
    const organizacaoEquipeAdicional = document.getElementById('id_organizacao_equipe_adicional');
    if (organizacaoEquipeAdicional) {
        organizacaoEquipeAdicional.addEventListener('change', function () {
            const projetoId = document.getElementById('id_projeto').value;
            loadUsuariosEquipeAdicional(projetoId, this.value)
                .catch(err => console.error('Erro ao carregar usuários:', err));
        });
    }

    // ----------------------------------------------------------------
    // Cascata: Componente → Atividade
    // ----------------------------------------------------------------
    document.getElementById('id_componente').addEventListener('change', function () {
        const compId = this.value;
        const ativSelect = document.getElementById('id_atividade');
        resetSelect(ativSelect, 'Selecione uma atividade', true);
        document.getElementById('indicadores').innerHTML = '';
        resetSelect(document.getElementById('id_subatividade'), 'Selecione uma subatividade');
        document.getElementById('subatividade-group').style.display = 'none';

        if (!compId) return;

        fetch(`${urlAtividades}?componente=${compId}`)
            .then(r => r.json())
            .then(data => {
                data.sort((a, b) => a.nome.localeCompare(b.nome));
                populateSelect(ativSelect, data);
                ativSelect.disabled = false;
            });
    });

    // ----------------------------------------------------------------
    // Cascata: Atividade → Subatividades + Indicadores
    // ----------------------------------------------------------------
    document.getElementById('id_atividade').addEventListener('change', function () {
        const atividadeId = this.value;

        // — Subatividades —
        const subatividadeGroup = document.getElementById('subatividade-group');
        const subatividadeSelect = document.getElementById('id_subatividade');
        resetSelect(subatividadeSelect, 'Selecione uma subatividade');
        subatividadeGroup.style.display = 'none';

        // — Indicadores —
        const container = document.getElementById('indicadores');
        const hint = document.getElementById('indicadores-hint');
        container.innerHTML = '';

        if (!atividadeId) return;

        fetch(`${urlSubatividades}?atividade=${atividadeId}`)
            .then(r => r.json())
            .then(data => {
                if (data.length > 0) {
                    populateSelect(subatividadeSelect, data);
                    subatividadeGroup.style.display = '';
                }
            })
            .catch(err => console.error('Erro ao carregar subatividades:', err));

        const projetoId = document.getElementById('id_projeto').value;
        fetch(`${urlIndicadores}?atividade=${atividadeId}&projeto=${projetoId}`)
            .then(r => {
                if (!r.ok) {
                    return r.text().then(text => { throw new Error(`HTTP ${r.status}: ${text.substring(0, 300)}`); });
                }
                return r.json();
            })
            .then(data => {
                if (data.length === 0) {
                    hint.textContent = 'Nenhum indicador cadastrado para esta atividade.';
                    hint.style.display = 'block';
                    return;
                }
                hint.style.display = 'none';

                data.forEach(item => {
                    const config = indicadoresConfig[item.tipo];
                    if (!config) {
                        console.warn(`Tipo de indicador sem configuração: "${item.tipo}"`);
                        return;
                    }
                    container.appendChild(renderIndicador(item, config));
                });
            })
            .catch(err => console.error('Erro ao carregar indicadores:', err));
    });

    // ----------------------------------------------------------------
    // Render de indicador
    // ----------------------------------------------------------------
    function renderIndicador(item, config) {
        const card = document.createElement('div');
        card.className = 'indicator-card';

        const header = document.createElement('div');
        header.className = 'indicator-card-header';
        header.innerHTML = `<h3>${item.nome}</h3>`;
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

        // Filtro por desag_key (comportamento existente) + mode (Issue #3: area restrito vs direto)
        let activeConfig = config.filter(f => !f.desag_key || desag[f.desag_key]);

        // Filtrar por modo para indicadores tipo 'area':
        //   - desag_restrito=True (e direto/indireto=False)  → só fields mode="restrito" (ha_restrito)
        //   - desag_direto/indireto=True (e restrito=False)   → só fields mode="direto"   (tis/ucs/pas/tucs)
        //   - ambos True ou ambos False                       → mostra tudo (backward compat)
        // Guard: só aplica para tipo='area' (Greptile review PR #25)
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

        // Issue #3: em modo direto (area), mostrar total HA auto-calculado como UI read-only.
        // NÃO cria input[name=ha_restrito] — o backend já calcula total_ha a partir do M2M.
        // Enviar ha_restrito no POST causaria dupla contagem (atividade.py:172 + signals.py:96).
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
            // Event delegation no body do card
            body.addEventListener('change', (e) => {
                if (e.target.type === 'checkbox' && e.target.dataset.area) {
                    recalcularTotal();
                }
            });
            // Cálculo inicial (pode haver valores pré-selecionados via hydrate)
            recalcularTotal();
        }

        card.appendChild(body);
        return card;
    }

    function renderField(field, fieldName) {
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
                div.innerHTML = `
                    <input type="radio" id="${fieldName}_${option.value}"
                           name="${fieldName}" value="${option.value}">
                    <label for="${fieldName}_${option.value}">${option.label}</label>
                `;
                wrapper.appendChild(div);
            });

        } else if (field.type === 'checkbox') {
            field.options.forEach(option => {
                const div = document.createElement('div');
                div.className = 'checkbox-option';
                // Issue #3: incluir data-area nos checkboxes territoriais (tis/ucs/pas/tucs)
                // para permitir auto-cálculo do total HA no modo direto
                const dataAreaAttr = (option.area !== undefined && option.area !== null)
                    ? ` data-area="${option.area}"` : '';
                div.innerHTML = `
                    <input type="checkbox" id="${fieldName}_${option.value}"
                           name="${fieldName}" value="${option.value}"${dataAreaAttr}>
                    <label for="${fieldName}_${option.value}">${option.label}${option.area ? ` (${Number(option.area).toLocaleString('pt-BR', {minimumFractionDigits: 0, maximumFractionDigits: 2})} ha)` : ''}</label>
                `;
                wrapper.appendChild(div);
            });
        }

        return wrapper;
    }

    // ----------------------------------------------------------------
    // Collapsible (campos narrativos)
    // ----------------------------------------------------------------
    document.querySelectorAll('.collapsible-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            btn.classList.toggle('open');
            const content = btn.nextElementSibling;
            content.classList.toggle('open');
        });
    });

    // ----------------------------------------------------------------
    // Validação no submit (A1 v2: bypass para salvar_rascunho)
    // ----------------------------------------------------------------

    // Mapeamento campo → step + rótulo amigável
    const FIELD_STEP_MAP = {
        'projeto':           { step: 1, label: 'Projeto' },
        'componente':        { step: 1, label: 'Componente' },
        'atividade':         { step: 1, label: 'Atividade' },
        'data_inicio':       { step: 1, label: 'Data de início' },
        'data_final':        { step: 1, label: 'Data de encerramento' },
        'local':             { step: 1, label: 'Local de realização' },
        'descricao':         { step: 2, label: 'Descrição da atividade' },
        'email_organizacao': { step: 3, label: 'E-mail para notificação' },
    };

    function showValidationModal(errors) {
        // Remover modal anterior se existir
        const old = document.getElementById('validation-error-modal');
        if (old) old.remove();

        const overlay = document.createElement('div');
        overlay.id = 'validation-error-modal';
        overlay.style.cssText = 'position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.5);z-index:10000;display:flex;align-items:center;justify-content:center;';

        const box = document.createElement('div');
        box.style.cssText = 'background:#fff;border-radius:12px;padding:28px 32px;max-width:440px;width:90%;box-shadow:0 8px 32px rgba(0,0,0,.25);font-family:inherit;';

        const title = document.createElement('h3');
        title.style.cssText = 'margin:0 0 16px;color:#b71c1c;font-size:1.15rem;';
        title.textContent = '⚠️ Campos obrigatórios pendentes';
        box.appendChild(title);

        const list = document.createElement('ul');
        list.style.cssText = 'margin:0 0 20px;padding:0 0 0 20px;color:#333;line-height:1.8;';
        errors.forEach(err => {
            const li = document.createElement('li');
            li.textContent = err.label + ' (Etapa ' + err.step + ')';
            li.style.cursor = 'pointer';
            li.style.transition = 'color .15s';
            li.addEventListener('mouseenter', () => li.style.color = '#b71c1c');
            li.addEventListener('mouseleave', () => li.style.color = '#333');
            li.addEventListener('click', () => {
                overlay.remove();
                goToStep(err.step);
                setTimeout(() => {
                    const el = document.getElementById('id_' + err.field);
                    if (el) { el.focus(); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
                }, 150);
            });
            list.appendChild(li);
        });
        box.appendChild(list);

        const hint = document.createElement('p');
        hint.style.cssText = 'margin:0 0 16px;font-size:.85rem;color:#666;';
        hint.textContent = 'Clique em um item para ir direto ao campo.';
        box.appendChild(hint);

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'btn btn-primary';
        btn.style.cssText = 'width:100%;padding:10px;';
        btn.textContent = 'Ir para o primeiro campo pendente';
        btn.addEventListener('click', () => {
            overlay.remove();
            const first = errors[0];
            goToStep(first.step);
            setTimeout(() => {
                const el = document.getElementById('id_' + first.field);
                if (el) { el.focus(); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
            }, 150);
        });
        box.appendChild(btn);

        overlay.appendChild(box);
        document.body.appendChild(overlay);
        overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
    }

    document.getElementById('main-form').addEventListener('submit', function (e) {
        // A1 v2 (2026-06-10): se o botão clicado foi "Salvar Rascunho",
        // pula a validação client-side. O servidor também não valida.
        const submitter = e.submitter;
        const submitAction = (submitter && submitter.name === 'submit_action')
            ? submitter.value : '';
        if (submitAction === 'salvar_rascunho') {
            formDirty = false;  // impede alerta de saída
            return;  // deixa o form submeter sem validateStep
        }

        // Coletar TODOS os erros de TODAS as etapas
        const errors = [];
        let firstErrorStep = null;
        for (const [field, info] of Object.entries(FIELD_STEP_MAP)) {
            const el = document.getElementById('id_' + field);
            if (!el) continue;
            // Para selects, verificar se tem valor
            const val = (el.value || '').trim();
            if (!val) {
                errors.push({ field, step: info.step, label: info.label });
                if (firstErrorStep === null) firstErrorStep = info.step;
            }
        }

        // Checar datas invertidas
        const di = document.getElementById('id_data_inicio');
        const df = document.getElementById('id_data_final');
        if (di && df && di.value && df.value && df.value < di.value) {
            if (!errors.find(e => e.field === 'data_final')) {
                errors.push({ field: 'data_final', step: 1, label: 'Data final anterior à data de início' });
                if (firstErrorStep === null) firstErrorStep = 1;
            }
        }

        if (errors.length > 0) {
            e.preventDefault();
            showValidationModal(errors);
            // Navegar para a etapa do primeiro erro
            if (firstErrorStep !== null && currentStep !== firstErrorStep) {
                goToStep(firstErrorStep);
            }
        }
    });

    // ----------------------------------------------------------------
    // Helpers
    // ----------------------------------------------------------------
    function resetSelect(select, placeholder, disable = false) {
        select.innerHTML = `<option value="">${placeholder}</option>`;
        select.disabled = disable;
    }

    function populateSelect(select, data) {
        data.forEach(item => {
            const opt = document.createElement('option');
            opt.value = item.id;
            opt.textContent = item.nome;
            select.appendChild(opt);
        });
    }

    // Validação em tempo real nos campos obrigatórios da etapa 1
    document.querySelectorAll('#step-1 [required]').forEach(field => {
        field.addEventListener('change', () => field.value.trim() ? markValid(field) : markInvalid(field));
    });

    // Validação em tempo real: data final não pode ser anterior à data de início
    const dataInicio = document.getElementById('id_data_inicio');
    const dataFinal  = document.getElementById('id_data_final');
    const dataFinalError = document.getElementById('data-final-error');
    function validateDatas() {
        if (!dataInicio || !dataFinal || !dataFinalError) return;
        if (dataInicio.value && dataFinal.value && dataFinal.value < dataInicio.value) {
            dataFinalError.style.display = 'block';
            markInvalid(dataFinal);
        } else {
            dataFinalError.style.display = 'none';
            if (dataFinal.value) markValid(dataFinal);
        }
    }
    if (dataInicio && dataFinal) {
        dataInicio.addEventListener('change', validateDatas);
        dataFinal.addEventListener('change', validateDatas);
    }

    // ----------------------------------------------------------------
    // Feedback visual nos campos de upload de arquivo
    // ----------------------------------------------------------------
    document.querySelectorAll('.file-upload-area input[type="file"]').forEach(input => {
        input.addEventListener('change', function () {
            const label = this.closest('.file-upload-area').querySelector('.file-label');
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
        // Guarda o texto original para restaurar se necessário
        const label = input.closest('.file-upload-area').querySelector('.file-label');
        if (label) label.dataset.default = label.textContent;
    });

    renderUsuariosAdicionaisSelecionados();

    // Reidratar formulário se houver estado bound (após POST inválido)
    hydrateBoundState();

});
