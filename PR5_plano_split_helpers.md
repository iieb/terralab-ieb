# PR 5: Dividir helpers.py — Plano Detalhado

## 1. Situação atual

**Arquivo:** `src/ieb/views/helpers.py` — **504 linhas** (acima do limite de 400).

### Funções/objetos presentes:

| # | Função/Objeto | Linhas | Usado por |
|---|---------------|--------|-----------|
| 1 | `normalize_string(s)` | 35–41 | **NUNCA** usado (dead code) |
| 2 | `gerar_pdf(template_src, context_dict)` | 44–57 | `enviar_email_notificacao` (internamente) |
| 3 | `enviar_email_notificacao(...)` | 59–154 | `atividade_form.py`, `__init__.py` |
| 4 | `_derivar_equipe_projeto_do_usuario(...)` | 156–171 | `atividade.py`, `atividade_form.py`, `__init__.py` |
| 5 | `FIELD_STEP` (dict) | 174–179 | `_first_error_step` (internamente) |
| 6 | `_first_error_step(...)` | 182–188 | `_build_bound_state` (internamente), `__init__.py` |
| 7 | `_equipes_projeto_from_usuarios_adicionais(...)` | 191–210 | `_aplicar_usuarios_adicionais` (internamente), `__init__.py` |
| 8 | `_aplicar_usuarios_adicionais(...)` | 213–222 | `atividade.py`, `atividade_form.py`, `atividade_edicao.py`, `__init__.py` |
| 9 | `_salvar_anexos_atividade(...)` | 225–255 | `atividade.py`, `atividade_form.py`, `atividade_edicao.py`, `__init__.py` |
| 10 | `_build_instance_from_form_data(...)` | 258–296 | `atividade.py`, `atividade_form.py`, `atividade_edicao.py`, `__init__.py` |
| 11 | `_build_bound_state(...)` | 299–346 | `atividade.py`, `atividade_form.py`, `__init__.py` |
| 12 | `_build_bound_state_json(...)` | 349–353 | `atividade.py`, `atividade_form.py`, `atividade_edicao.py`, `__init__.py` |
| 13 | `_build_bound_state_from_ids(...)` | 356–391 | `_build_bound_state_from_form`, `_build_bound_state_from_instance`, `__init__.py` |
| 14 | `_build_bound_state_from_form(...)` | 394–402 | `__init__.py` (re-export) |
| 15 | `_build_bound_state_from_instance(...)` | 405–502 | `atividade.py`, `atividade_form.py`, `atividade_edicao.py`, `__init__.py` |

### Dependências internas (no mesmo arquivo):

```
enviar_email_notificacao → gerar_pdf
_first_error_step → FIELD_STEP
_build_bound_state → _first_error_step
_build_bound_state_from_form → _build_bound_state_from_ids
_build_bound_state_from_instance → _build_bound_state_from_ids
_aplicar_usuarios_adicionais → _equipes_projeto_from_usuarios_adicionais
```

### Arquivos que importam de helpers.py:

| Arquivo | Tipo de import | Funções importadas |
|---------|---------------|-------------------|
| `views/__init__.py` | `from .helpers import (...)` | 11 funções (todas exceto `normalize_string`, `gerar_pdf`) |
| `views/atividade.py` | `from .helpers import *` + explícito | 7 funções explicitamente |
| `views/atividade_form.py` | `from .helpers import (...)` | 7 funções + lazy `enviar_email_notificacao` |
| `views/atividade_edicao.py` | `from .helpers import (...)` | 5 funções |

### Mock em testes (precisa de atenção):

```
tests/test_form_v2_a1.py:893 — patch('ieb.views.helpers.gerar_pdf', ...)
```

---

## 2. Proposta de split

Dividir em **4 submódulos** (< 400 linhas cada), mantendo `helpers.py` como **hub de re-export** para não quebrar imports existentes.

### 2a. `helpers_notificacao.py` (~100 linhas)

**Conteúdo:**
- `gerar_pdf(template_src, context_dict)`
- `enviar_email_notificacao(atividade_registro_id, email_organizacao)`

**Imports necessários:** `BytesIO`, `render_to_string`, `EmailMessage`, `EmailBackend`, `settings`, `pisa`, models do `AtividadeRegistro` e relacionados.

**Observações:** Funções autocontidas. A `_slug` interna fica no módulo como função local.

---

### 2b. `helpers_bound_state.py` (~210 linhas)

**Conteúdo:**
- `FIELD_STEP` (dict)
- `_first_error_step(form, erros_indicadores=None)`
- `_build_bound_state(form, erros_indicadores=None)`
- `_build_bound_state_json(bound_state)`
- `_build_bound_state_from_ids(projeto_id, componente_id, atividade_id, subatividade_id, equipe_projeto_id=None)`
- `_build_bound_state_from_form(form)`
- `_build_bound_state_from_instance(registro)` ← maior função (~98 linhas)

**Imports necessários:** `Componente`, `Atividade`, `EquipeProjeto`, `Projeto`, `Subatividade`, `Pessoas`, `Organizacoes`, `Area`, `Fundo`, `Planos`, `MembroEquipe`, TIs/UCs/PA/TUC, `FOCO_CHOICES`, `REDE_TIPO_CHOICES`, `INDICADOR_TIPO_CHOICES`, `get_user_model`, `ObjectDoesNotExist`.

**Dependências internas:** todas preservadas dentro do mesmo módulo.

---

### 2c. `helpers_atividade.py` (~110 linhas)

**Conteúdo:**
- `_derivar_equipe_projeto_do_usuario(user, projeto)`
- `_equipes_projeto_from_usuarios_adicionais(projeto_id, user_ids)`
- `_aplicar_usuarios_adicionais(registro, post_data)`
- `_salvar_anexos_atividade(registro, files)`
- `_build_instance_from_form_data(form, user)`

**Imports necessários:** `EquipeProjeto`, `MembroEquipe`, `AtividadeRegistro`, `AtividadeRegistroFoto`, `AtividadeRegistroListaPresenca`, `ObjectDoesNotExist`.

**Dependências internas:** `_aplicar_usuarios_adicionais` → `_equipes_projeto_from_usuarios_adicionais` (dentro do mesmo módulo).

---

### 2d. `helpers_utils.py` (~8 linhas) [OPCIONAL]

**Conteúdo:**
- `normalize_string(s)` — **dead code** (definido em helpers.py mas **nunca importado/ usado** em lugar nenhum do projeto)

**Decisão:** Podemos:
- (a) Criar o submódulo com a função (mais limpo, preserva existência)
- (b) Mover para dentro de `helpers_bound_state.py` (já importa `re`/`unicodedata`? Não. Mas pode ser incluído lá)
- (c) **Manter em `helpers.py`** e deixar o re-export funcionar, mas não criar submódulo para dead code.

**Recomendação:** Opção (a) — criar `helpers_utils.py`. Assim o plano fica completo e qualquer código futuro que queira usar `normalize_string` encontra onde espera.

---

### 2e. `helpers.py` transformado em hub de re-export (~25 linhas)

```python
from .helpers_notificacao import gerar_pdf, enviar_email_notificacao
from .helpers_atividade import (
    _aplicar_usuarios_adicionais,
    _build_instance_from_form_data,
    _derivar_equipe_projeto_do_usuario,
    _equipes_projeto_from_usuarios_adicionais,
    _salvar_anexos_atividade,
)
from .helpers_bound_state import (
    _build_bound_state,
    _build_bound_state_from_form,
    _build_bound_state_from_ids,
    _build_bound_state_from_instance,
    _build_bound_state_json,
    _first_error_step,
    FIELD_STEP,
)
from .helpers_utils import normalize_string
```

---

## 3. Resumo de tamanhos

| Arquivo | Linhas estimadas | Limite 400 | OK? |
|---------|-----------------|------------|-----|
| `helpers_notificacao.py` | ~100 | ✅ | Sim |
| `helpers_bound_state.py` | ~210 | ✅ | Sim |
| `helpers_atividade.py` | ~110 | ✅ | Sim |
| `helpers_utils.py` | ~8 | ✅ | Sim |
| `helpers.py` (re-export) | ~25 | ✅ | Sim |

---

## 4. Plano de migração — duas fases

### Fase 1 (PR 5): Criar submódulos, manter retrocompatibilidade

**Passos técnicos:**

1. **Criar `helpers_notificacao.py`** com `gerar_pdf` + `enviar_email_notificacao`
2. **Criar `helpers_bound_state.py`** com todas as funções de bound state
3. **Criar `helpers_atividade.py`** com as funções de atividade
4. **Criar `helpers_utils.py`** com `normalize_string` (opcional)
5. **Substituir `helpers.py`** pelo hub de re-export
6. **NÃO alterar** os imports em `__init__.py`, `atividade.py`, `atividade_form.py`, `atividade_edicao.py` — todos continuam apontando para `from .helpers import X`, que agora re-exporta.

**Efeito:** Nenhum import existente quebra. Nenhum teste quebra (mocks em `helpers.gerar_pdf` continuam funcionando).

### Fase 2 (futuro PR de limpeza): Atualizar imports e remover helpers.py

1. **`__init__.py`**: Mudar de `from .helpers import (...)` para importar diretamente dos submódulos
2. **`atividade.py`**: Mudar `from .helpers import *` para imports específicos dos submódulos
3. **`atividade_form.py`**: Atualizar imports e lazy import (`enviar_email_notificacao`)
4. **`atividade_edicao.py`**: Atualizar imports
5. **Deletar `helpers.py`**
6. **Atualizar mock em `test_form_v2_a1.py:893`** para `patch('ieb.views.helpers_notificacao.gerar_pdf', ...)`

---

## 5. Mapa detalhado de imports que PRECISAM ser atualizados

### Fase 2 (quando remover helpers.py):

#### `views/__init__.py` (linhas 34-47)
```
from .helpers import (  # ← mudar para imports dos submódulos
    _derivar_equipe_projeto_do_usuario,
    _first_error_step,
    _equipes_projeto_from_usuarios_adicionais,
    _aplicar_usuarios_adicionais,
    _salvar_anexos_atividade,
    _build_instance_from_form_data,
    _build_bound_state,
    _build_bound_state_json,
    _build_bound_state_from_ids,
    _build_bound_state_from_form,
    _build_bound_state_from_instance,
    enviar_email_notificacao,
)
```
→ **Destino:** `helpers_atividade`, `helpers_bound_state`, `helpers_notificacao`

#### `views/atividade.py` (linhas 39-48)
```
from .helpers import *  # ← mudar
from .helpers import (  # ← mudar
    _aplicar_usuarios_adicionais,
    _build_bound_state,
    _build_bound_state_from_instance,
    _build_bound_state_json,
    _build_instance_from_form_data,
    _derivar_equipe_projeto_do_usuario,
    _salvar_anexos_atividade,
)
```
→ **Destino:** `helpers_atividade`, `helpers_bound_state`

#### `views/atividade_form.py` (linhas 32-39 + lazy import linha 160)
```
from .helpers import (
    _aplicar_usuarios_adicionais,    → helpers_atividade
    _build_bound_state,              → helpers_bound_state
    _build_bound_state_from_instance,→ helpers_bound_state
    _build_bound_state_json,         → helpers_bound_state
    _build_instance_from_form_data,  → helpers_atividade
    _derivar_equipe_projeto_do_usuario,→ helpers_atividade
    _salvar_anexos_atividade,        → helpers_atividade
)
```
Lazy import linha 160:
```
    from .helpers import enviar_email_notificacao  → helpers_notificacao
```

#### `views/atividade_edicao.py` (linhas 28-34)
```
from .helpers import (
    _aplicar_usuarios_adicionais,    → helpers_atividade
    _build_bound_state_from_instance,→ helpers_bound_state
    _build_bound_state_json,         → helpers_bound_state
    _build_instance_from_form_data,  → helpers_atividade
    _salvar_anexos_atividade,        → helpers_atividade
)
```

#### Teste: `tests/test_form_v2_a1.py` (linha 893)
```
patch('ieb.views.helpers.gerar_pdf', ...)  → 'ieb.views.helpers_notificacao.gerar_pdf'
```

---

## 6. Riscos e mitigações

| Risco | Probabilidade | Impacto | Mitigação |
|-------|--------------|---------|-----------|
| **Mock de teste quebra** (`helpers.gerar_pdf`) | Alta na Fase 2 | Médio (1 teste falha) | Fase 1: não quebra (re-export). Fase 2: atualizar mock path |
| **Wildcard `from .helpers import *` perde função** | Baixa | Alto (NameError) | Re-export hub exporta **todas** as funções. Verificar lista de `__all__` ou usar imports explícitos |
| **Import circular** (`helpers` → `views` → `helpers`) | Nula | — | `helpers.py` e submódulos só importam de models e Django — sem ciclo |
| **Esquecer de re-exportar função no hub** | Média | Alto | Ao criar os submódulos, copiar todas as funções. Depois verificar diff entre helpers.py original e hub |
| **normalize_string é dead code mas alguém pode usar** | Baixa | Nenhum | Permanece em `helpers_utils.py`, re-exportado. Nada quebra |

---

## 7. Procedimento de verificação pós-split

Após aplicar o PR 5 (Fase 1):

```bash
# 1. Verificar syntax de todos os módulos
python3 -m py_compile src/ieb/views/helpers.py
python3 -m py_compile src/ieb/views/helpers_notificacao.py
python3 -m py_compile src/ieb/views/helpers_bound_state.py
python3 -m py_compile src/ieb/views/helpers_atividade.py
python3 -m py_compile src/ieb/views/helpers_utils.py

# 2. Verificar que os imports continuam funcionando
cd src
python3 -c "from ieb.views.helpers import gerar_pdf, _build_bound_state, _derivar_equipe_projeto_do_usuario, _salvar_anexos_atividade, normalize_string"

# 3. Rodar testes (minimo: os que usam helpers)
cd /home/hiure/Nextcloud/transistir/IEB/codigo/terralab-ieb
python3 -m pytest src/ieb/tests/test_form_v2_a1.py -x --no-header -q 2>&1 | tail -5

# 4. Verificar tamanhos
wc -l src/ieb/views/helpers_*.py
```

---

## 8. Ordem de execução recomendada

1. Criar `helpers_notificacao.py`
2. Criar `helpers_bound_state.py`
3. Criar `helpers_atividade.py`
4. Criar `helpers_utils.py` (opcional)
5. Reescrever `helpers.py` como hub de re-export
6. Rodar verificação de syntax + import + testes
7. Commitar como PR 5
