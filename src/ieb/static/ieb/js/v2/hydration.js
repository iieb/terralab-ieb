/**
 * hydration.js — Reidratação do form após POST inválido (bound state)
 *
 * Issue #7: extraído de script_v2.js (linhas 311-385).
 *
 * Exports:
 *   - hydrateBoundState(indicadoresConfig): reidrata todos os campos do form
 *
 * Dependências:
 *   - state.js (state.totalSteps, state.urls.*)
 *   - utils.js (readBoundState)
 *   - ajax-loaders.js (loadAndSelect*)
 *   - equipe-adicional.js (loadAndSelectEquipe, loadEquipeAdicional, renderUsuariosAdicionaisSelecionados, usuariosAdicionaisSelecionados)
 *   - indicadores.js (loadAndRenderIndicadores, applyIndicadoresValores)
 *   - navigation.js (goToStep)
 */
import { state } from './state.js';
import { readBoundState } from './utils.js';
import { loadAndSelectComponente, loadAndSelectAtividade, loadAndSelectSubatividade } from './ajax-loaders.js';
import { loadAndSelectEquipe, loadEquipeAdicional, renderUsuariosAdicionaisSelecionados, usuariosAdicionaisSelecionados } from './equipe-adicional.js';
import { loadAndRenderIndicadores, applyIndicadoresValores } from './indicadores.js';

export async function hydrateBoundState(indicadoresConfig) {
    const boundState = readBoundState();
    if (!boundState || !boundState.projeto) return;

    try {
        await loadAndSelectComponente(boundState.projeto, boundState.componente);
    } catch (err) {
        console.error('Erro ao reidratar componente:', err);
    }

    try {
        await loadAndSelectEquipe(boundState.projeto, boundState.equipe_projeto);
    } catch (err) {
        console.error('Erro ao reidratar equipe:', err);
    }

    try {
        await loadEquipeAdicional(boundState.projeto, boundState.equipe_adicional || []);
    } catch (err) {
        console.error('Erro ao reidratar equipe adicional:', err);
    }

    // G1-T5: restaurar usuarios adicionais salvos (independente dos selects)
    if (boundState.usuarios_adicionais_info && boundState.usuarios_adicionais_info.length > 0) {
        boundState.usuarios_adicionais_info.forEach(info => {
            usuariosAdicionaisSelecionados.set(String(info.user_id), {
                label: info.label,
            });
        });
        renderUsuariosAdicionaisSelecionados();
    }

    try {
        if (boundState.componente) {
            await loadAndSelectAtividade(boundState.componente, boundState.atividade);
        }
        if (boundState.atividade) {
            await loadAndSelectSubatividade(boundState.atividade, boundState.subatividade);

            // D06: restaurar toggle "Outros" e valor de subatividade_outro
            const subSelect = document.getElementById('id_subatividade');
            const outroGroup = document.getElementById('subatividade-outro-group');
            const outroInput = document.getElementById('id_subatividade_outro');
            if (subSelect && outroGroup) {
                const isOutro = boundState.subatividade === 'outro' || (outroInput && outroInput.value);
                if (isOutro) {
                    subSelect.value = 'outro';
                    outroGroup.style.display = 'block';
                    if (outroInput && boundState.subatividade_outro) {
                        outroInput.value = boundState.subatividade_outro;
                    }
                }
            }

            await loadAndRenderIndicadores(boundState.projeto, boundState.atividade, indicadoresConfig);
            applyIndicadoresValores(boundState.indicadores_valores);
            // Issue #3 / Greptile P1: recalcular totais de área após hidratação
            document.querySelectorAll('input[type="checkbox"][data-area]:checked').forEach(cb => {
                cb.dispatchEvent(new Event('change', { bubbles: true }));
            });
        }

        const targetStep = Number(boundState.step || 1);
        if (targetStep >= 1 && targetStep <= state.totalSteps) {
            try {
                const { goToStep } = await import('./navigation.js');
                goToStep(targetStep);
            } catch (impErr) {
                console.error('Falha ao carregar navigation.js para hidratação:', impErr);
            }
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
