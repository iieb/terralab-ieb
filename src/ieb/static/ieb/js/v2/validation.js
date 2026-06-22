/**
 * validation.js — Validação por step + validação em tempo real
 *
 * Issue #7: extraído de script_v2.js (linhas 68-103, 846-867).
 * D07: adicionado validateMinLengthField + listeners para [minlength]
 *
 * Exports:
 *   - validateStep(step): valida campos required de uma etapa
 *   - markValid(el) / markInvalid(el): toggle de classes CSS
 *   - validateDatas(): validação específica de data_final >= data_inicio
 *   - initValidationListeners(): listeners de change nos required + datas
 */

// D07: helper reutilizável para validação de minlength
function validateMinLengthField(field, allowEmpty = false) {
    const value = field.value.trim();
    const min = parseInt(field.getAttribute('minlength'), 10);
    if (Number.isNaN(min)) return true;

    if (!value) {
        if (allowEmpty) return true;
        markInvalid(field);
        return false;
    }

    if (value.length < min) {
        markInvalid(field);
        return false;
    }

    markValid(field);
    return true;
}

export function validateStep(step, strictMode = false) {
    const stepEl = document.getElementById(`step-${step}`);
    if (!stepEl) return true;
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
    // D07: validar campos com minlength (ex.: descrição = 80 chars)
    // strictMode=true: bloqueia vazio (no submit)
    // strictMode=false: só bloqueia se há conteúdo < min (na navegação entre steps)
    stepEl.querySelectorAll('[minlength]').forEach(field => {
        if (!validateMinLengthField(field, !strictMode)) valid = false;
    });
    // Re-verifica intervalo de datas para step 1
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

export function markValid(el)   {
    if (!el) return;
    el.classList.add('valid');
    el.classList.remove('invalid');
}

export function markInvalid(el) {
    if (!el) return;
    el.classList.add('invalid');
    el.classList.remove('valid');
}

export function validateDatas() {
    const dataInicio = document.getElementById('id_data_inicio');
    const dataFinal  = document.getElementById('id_data_final');
    const dataFinalError = document.getElementById('data-final-error');
    if (!dataInicio || !dataFinal || !dataFinalError) return;
    if (dataInicio.value && dataFinal.value && dataFinal.value < dataInicio.value) {
        dataFinalError.style.display = 'block';
        markInvalid(dataFinal);
    } else {
        dataFinalError.style.display = 'none';
        if (dataFinal.value) markValid(dataFinal);
    }
}

export function initValidationListeners() {
    // Validação em tempo real nos campos required da etapa 1
    document.querySelectorAll('#step-1 [required]').forEach(field => {
        field.addEventListener('change', () => field.value.trim() ? markValid(field) : markInvalid(field));
    });

    // D07: validação em tempo real para campos com minlength
    document.querySelectorAll('[minlength]').forEach(field => {
        field.addEventListener('input', () => validateMinLengthField(field));
    });

    // Validação em tempo real de datas
    const dataInicio = document.getElementById('id_data_inicio');
    const dataFinal  = document.getElementById('id_data_final');
    if (dataInicio && dataFinal) {
        dataInicio.addEventListener('change', validateDatas);
        dataFinal.addEventListener('change', validateDatas);
    }
}
