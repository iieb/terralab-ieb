/**
 * navigation.js — Stepper e listeners de navegação
 *
 * Issue #7: extraído de script_v2.js (linhas 19-66).
 *
 * Exports:
 *   - goToStep(step): muda o step ativo + atualiza visual
 *   - initNavigationListeners(): conecta botões "Avançar"/"Voltar"
 *
 * Dependências:
 *   - state.js (state.currentStep)
 *   - validation.js (validateStep) — import dinâmico para evitar ciclo
 */
import { state } from './state.js';

export function goToStep(step) {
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

    state.currentStep = step;
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

export function initNavigationListeners() {
    const btn2 = document.getElementById('btn-to-step2');
    const btn3 = document.getElementById('btn-to-step3');
    const back1 = document.getElementById('btn-back-to-step1');
    const back2 = document.getElementById('btn-back-to-step2');

    if (btn2) {
        btn2.addEventListener('click', () => {
            import('./validation.js').then(m => {
                if (m.validateStep(1)) goToStep(2);
            }).catch(err => console.error('Falha ao carregar validation.js:', err));
        });
    }
    if (btn3) {
        btn3.addEventListener('click', () => {
            import('./validation.js').then(m => {
                if (m.validateStep(2)) goToStep(3);
            }).catch(err => console.error('Falha ao carregar validation.js:', err));
        });
    }
    if (back1) back1.addEventListener('click', () => goToStep(1));
    if (back2) back2.addEventListener('click', () => goToStep(2));

    // beforeunload (formDirty)
    const mainForm = document.getElementById('main-form');
    if (mainForm) {
        mainForm.addEventListener('input', () => { state.formDirty = true; });
        mainForm.addEventListener('submit', () => { state.formDirty = false; });
    }
    window.addEventListener('beforeunload', (e) => {
        if (state.formDirty) {
            e.preventDefault();
            e.returnValue = '';
            return '';
        }
    });
}
