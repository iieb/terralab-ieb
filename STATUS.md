# STATUS — Projeto terralab-ieb

> **Atualizado em:** 2026-06-17 (v4 — DI-0 executado)
> **Prioridade atual:** Formulários de indicadores Danida
> **Branch ativa:** `feature/ieb-di-reporte-rapido`
> **PR ativo:** [#22 — DI-0 consolidar indicadores_config + add planos](https://github.com/transistir/terralab-ieb/pull/22)
> **Status:** Aguardando re-review do Greptile (force-push corrigiu 2 críticos)
> **Próximo passo:** DET-1 (reformular view de detalhe) após aprovação do PR #22

---

## ✅ Concluído em `main`

| PR | O quê | Data |
|----|-------|------|
| #18 | Remover `adicionar_plano` + propagação `Planos.save()` → `Plano.situacao` + `PlanoHistorico` | 2026-06-15 |
| #19 | Remover view órfã `atualizar_situacao_plano` + rota + template | 2026-06-15 |
| #20 | W1 Segurança: CSRF, `@login_required`, IDOR, validação de parâmetros (26 testes) | 2026-06-16 |
| #21 | P2-T4: persistir fotos/listas nos 4 caminhos + PIL error handling (6 testes) | 2026-06-16 |

## 📬 Submetido (PR #22 — aguardando Greptile)

| PR | O quê | Status |
|----|-------|--------|
| #22 | **DI-0:** `"planos": []` em `_build_indicadores_config()` + condicional `if 'v2' in template` em `_atividade_registro_process()`. Inline dict da v1 preservado intacto. 3 testes anti-double-render. | 🔄 Force-pushed (corrigiu 2 críticos do Greptile) |

### Correções aplicadas após Greptile

| Crítica | Problema | Correção |
|---------|----------|----------|
| 🔴 `.id`/`.nome` em dicts de `values()` | `_build_indicadores_config_v1()` causava AttributeError | Função removida — v1 mantém inline dict original |
| ⚠️ 8 tipos viram `[]` | `_build_indicadores_config_v1()` esvaziou `eventos`, `redes`, etc. | Função removida — v1 mantém inline dict original |

---

## 🔜 Próximas tasks (sequência)

| ID | Descrição | Esforço | Depends | Status |
|----|-----------|---------|---------|--------|
| **DI-0** | Consolidar configs: add `"planos": []` + condicional v2 | 🟡 15 min | — | ✅ **PR #22 submetido** |
| **DET-1** | Reformular `atividade_registro_detalhe.html` em 3 etapas + dados completos (fundos, area, planos) | 🟡 30 min | — | ⏳ Após aprovação do #22 |
| **DET-2** | CSS + navegação "Voltar ao início" + badges de situação | 🔵 15 min | DET-1 | ⏳ |
| **DET-3** | Testes: DI-0, DET-1, regressão form v1 e v2 | 🟡 20 min | DI-0, DET-2 | ⏳ |

### DET-1 em detalhe (próxima task)

Reformular `atividade_registro_detalhe.html` em 3 etapas:
1. **Identificação** — breadcrumb + chips (já existe, melhorar)
2. **Detalhamento** — descrição + fotos (thumbnails) + listas de presença + narrativa
3. **Indicadores Coletados** — cards por tipo com dados completos:
   - `planos`: mostrar `situacao_nova` (🆕 hoje não mostra!)
   - `fundos`: mostrar `valor_total` + `tipo`
   - `area`: breakdown TIs/UCs/PAs/TUCs
   - `pessoas`/`organizacoes`: dados completos com desagregações

---

## ⏸️ Pausado

| Item | Motivo |
|------|--------|
| T5 — Documentar fixtures realistas | Prioridade: Danida |
| T6 — Testes integrados Plano | Prioridade: Danida |
| T7 — README fluxo de Plano | Prioridade: Danida |
| T8 — Smoke staging | Bloqueado 502 + prioridade Danida |

---

## 🗂️ Planos

| Arquivo | Status |
|---------|--------|
| `.hermes/plans/2026-06-16-ieb-danida-indicadores-v3.md` | 🆕 **ATIVO** |
| `.hermes/plans/2026-06-16-ieb-danida-indicadores-v2.md` | 📦 Substituído pelo v3 |
| `.hermes/plans/2026-06-15-ieb-p2-preparar-terreno-testes.md` | 📦 Arquivado |
| `.hermes/plans/2026-06-15-ieb-p2-review-codex.md` | 📦 Histórico |
| `.hermes/plans/p2-t4-plan.md` | 📦 Concluído (PR #21) |

---

## Observações

- 🔴 **502 Bad Gateway no staging** — não resolvido, mas não bloqueia o PR #22 (afeta deploy, não o código)
- 🟡 **Branch `feature/ieb-di-reporte-rapido`** — nome é alucinação de sessão anterior; o conteúdo do PR é correto
- 🟡 **Repo canônico = `transistir/terralab-ieb`** — confirmado e salvo em memória. O clone local está em `Nextcloud/transistir/IEB/codigo/terralab-ieb`
