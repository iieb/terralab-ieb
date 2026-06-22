/**
 * submit.js — Validação no submit + modal de erros
 *
 * Issue #7: extraído de script_v2.js (linhas 703-826).
 *
 * Exports:
 *   - showValidationModal(errors): exibe modal com lista de erros
 *   - initSubmitHandler(): conecta listener de submit no main-form
 *
 * Dependências:
 *   - state.js (FIELD_STEP_MAP, state.formDirty, state.currentStep)
 *   - navigation.js (goToStep) — import dinâmico para evitar ciclo
 */
import { state, FIELD_STEP_MAP } from './state.js';

export function showValidationModal(errors) {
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
            import('./navigation.js').then(m => {
                m.goToStep(err.step);
                setTimeout(() => {
                    const el = document.getElementById('id_' + err.field);
                    if (el) { el.focus(); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
                }, 150);
            }).catch(impErr => console.error('Falha ao carregar navigation.js:', impErr));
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
        import('./navigation.js').then(m => {
            m.goToStep(first.step);
            setTimeout(() => {
                const el = document.getElementById('id_' + first.field);
                if (el) { el.focus(); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
            }, 150);
        }).catch(impErr => console.error('Falha ao carregar navigation.js:', impErr));
    });
    box.appendChild(btn);

    overlay.appendChild(box);
    document.body.appendChild(overlay);
    overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
}

export function initSubmitHandler() {
    const mainForm = document.getElementById('main-form');
    if (!mainForm) return;
    mainForm.addEventListener('submit', function (e) {
        // A1 v2 (2026-06-10): bypass para "Salvar Rascunho"
        const submitter = e.submitter;
        const submitAction = (submitter && submitter.name === 'submit_action')
            ? submitter.value : '';
        if (submitAction === 'salvar_rascunho') {
            state.formDirty = false;  // impede alerta de saída
            return;  // deixa o form submeter sem validateStep
        }

        // Coletar TODOS os erros de TODAS as etapas
        const errors = [];
        let firstErrorStep = null;
        for (const [field, info] of Object.entries(FIELD_STEP_MAP)) {
            const el = document.getElementById('id_' + field);
            if (!el) continue;
            const val = (el.value || '').trim();
            if (!val) {
                errors.push({ field, step: info.step, label: info.label });
                if (firstErrorStep === null) firstErrorStep = info.step;
            }
            // D07: validar campos com minlength (ex.: descrição = 80 chars)
            const min = parseInt(el.getAttribute('minlength'), 10);
            if (!Number.isNaN(min) && val && val.length < min) {
                errors.push({ field, step: info.step, label: `${info.label} (mínimo ${min} caracteres)` });
                if (firstErrorStep === null) firstErrorStep = info.step;
            }
        }

        // Checar datas invertidas
        const di = document.getElementById('id_data_inicio');
        const df = document.getElementById('id_data_final');
        if (di && df && di.value && df.value && df.value < di.value) {
            if (!errors.find(errItem => errItem.field === 'data_final')) {
                errors.push({ field: 'data_final', step: 1, label: 'Data final anterior à data de início' });
                if (firstErrorStep === null) firstErrorStep = 1;
            }
        }

        if (errors.length > 0) {
            e.preventDefault();
            showValidationModal(errors);
            // Navegar para a etapa do primeiro erro
            if (firstErrorStep !== null && state.currentStep !== firstErrorStep) {
                import('./navigation.js').then(m => m.goToStep(firstErrorStep))
                    .catch(impErr => console.error('Falha ao carregar navigation.js:', impErr));
            }
        }
    });
}
