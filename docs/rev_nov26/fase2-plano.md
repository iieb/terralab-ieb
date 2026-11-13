# Fase 2 — Plano de implementação (v2, pós-revisão)

> **Data:** 12 de novembro de 2026 · **Atualização de decisões:** 13 de novembro de 2026
> **Entrada:** issue [#60](https://github.com/transistir/terralab-ieb/issues/60) e `docs/rev_nov26/fase1-diagnostico-consolidado.md`
> **Autor:** Claude (sessão principal). **Revisão cega:** agente separado, sem contexto da sessão. Resultado na seção 10; ajustes incorporados nesta versão.
> **Status:** DEC-1 a DEC-8 decididas em 12/11/2026 e decisões complementares em 13/11/2026. P0/P1 executados e revisados em cópia anonimizada; resultados registrados em `p1-estado-dados.md`. O dump bruto foi removido do servidor e da máquina local. O gestor confirmou que o registro real ID `34` (cópia anonimizada) deveria ter dados de participantes; o preenchimento verificável fica pendente até localizar a informação. Não inventar valores. O PR #61 foi fechado sem merge; a continuidade é no fork `epassarojr/terralab-ieb`, em incrementos pequenos.
> **Regras herdadas do `AGENTS.md`:** arquivos < 400 linhas; TDD; branches `feature/` a partir de `develop`; PRs contra `develop`.

---

## 0. Princípios

1. **Uma regra de apuração, um lugar.** `Meta.realizado`, `MetaFinanciador.realizado`, dashboards, portal e camada de leitura saem do mesmo módulo `ieb/apuracao/`.
2. **Medir antes de migrar.** Toda migration que toca dado existente (órfãos, duplicatas, casamento de texto) só é escrita depois de contagem na cópia anonimizada de produção (passo 0).
3. **Comportamento antes de estrutura.** Correções de número (bloco A) antes de mudanças de esquema maiores (bloco B).
4. **PRs pequenos**, sem misturar refatoração com mudança de regra. Migrations serializadas (uma branch de migration por vez).
5. **Gates por aceite e evidência.** Uma etapa só é concluída quando seus critérios de aceite e evidências estão registrados. A3, A5, B1 e B2 não começam sem P1 executado e revisado; dependências independentes podem avançar.

---

## 1. Decisões do gestor (12/11/2026)

| # | Tema | Decisão |
|---|---|---|
| DEC-1 | Apuração de **planos** (D2) | **Duas medidas por plano e por projeto.** (1) **Transições:** `realizado` da meta = número de planos distintos com transição em `PlanoHistorico` no período, vinculada a registro finalizado; vale igual para IEB e financiador; score 1–5 como coluna informativa. (2) **Atividades relacionadas:** contagem de registros finalizados vinculados ao plano, por **tipo de relação** (elaboração, revisão, implementação, outro); é relatório no dashboard e em `leitura`, não meta. Consequência no formulário: selecionar plano + tipo de relação **obrigatório** + nova situação **opcional** (hoje o satélite só grava se há nova situação). |
| DEC-2 | `Meta.data_inicio` | Permanece opcional; nenhum dado é alterado. Metas sem `data_inicio` contam até `data`. Sobreposição impedida por `ExclusionConstraint` sobre `daterange(coalesce(data_inicio,'-infinity'), data, '[]')`. |
| DEC-3 | Camada de leitura | Tabela `leitura_realizado` mantida por Python (`apuracao`) + views SQL finas no schema `leitura`; papel PostgreSQL somente-leitura. API fica para a Fase 4. |
| DEC-4 | `apresentacao_moore`, `teste_parcerias`, `script.js` | Remover com o v1 (`script.js` só se exclusivo, verificado no PR). |
| DEC-5 | Sobreposição TI/UC | Fora desta fase; "distinto" = identidade do território. Documentado em C2. |
| DEC-6 | Participantes | Coexistem: `IEB-PART` (participantes de toda atividade) e indicadores específicos do tipo pessoas. `UniqueConstraint(Indicador.codigo)` após dedup; `has_delete_permission=False` para `IEB-PART`; injetado à parte em `load_indicadores`, não recebe `Meta`. |
| DEC-7 | Reabrir registro que alterou plano | **Reversão segura.** Se a transição do registro é a mais recente do plano: catálogo volta a `situacao_anterior` e o histórico recebe `revertida_em` (não é apagado). Se houve transição posterior de outro registro: catálogo intocado, aviso no detalhe. Refinalizar só gera histórico se a situação declarada difere da vigente. Soft-delete de finalizado pelo admin segue a mesma regra. |
| DEC-8 | Rota do formulário | Manter o nome interno `atividade_registro_v2`; URL `atividade_registro/` passa a servi-lo; `/v2/` redireciona 301. |

### Decisões complementares (13/11/2026)

| # | Tema | Decisão |
|---|---|---|
| DEC-9 | Falha ao finalizar | Preservar os campos e indicadores submetidos como rascunho quando a finalização falhar. A tentativa não altera situação do registro, catálogo de planos nem histórico; a finalização bem-sucedida aplica status, catálogo e histórico atomicamente. |
| DEC-10 | Exclusão de registro | A exclusão operacional é soft-delete: mantém registro e dados submetidos para auditoria, remove-os da apuração e recalcula os valores afetados. Não apaga objetos de catálogo relacionados. |
| DEC-11 | Exclusão de catálogo | `PROTECT` bloqueia a exclusão física de Projeto, Componente, Atividade, Equipe ou EquipeProjeto enquanto houver qualquer registro relacionado, inclusive soft-deleted. A alternativa operacional é desativar/arquivar. É mais restritivo que o critério 8 atual da issue #60; alinhar esse critério antes de implementar B3. |
| DEC-12 | Consistência da camada de leitura | Escritas que afetam a apuração passam pelos serviços de domínio; executar recálculo idempotente após as transições e reconciliação periódica para detectar/corrigir divergências. |
| DEC-13 | Validação e avanço | P0/P1 exige testes automatizados e execução ponta a ponta numa cópia controlada, incluindo permissões, anonimização, restauração e todas as consultas. Gates de avanço exigem critérios de aceite atendidos e evidências registradas. |
| DEC-14 | Continuidade do trabalho | Manter o trabalho no fork `epassarojr/terralab-ieb`; avaliar PRs menores no fork para testar e revisar cada incremento. Promoção ao repositório upstream fica para decisão posterior do gestor. |

---

## 2. Passo 0 — medição (sem código de aplicação)

**P0. Cópia anonimizada de produção (D8).** Os scripts de exportação/restauração (`docker/scripts/dump_producao.sh` e `docker/scripts/restaurar_anonimizado.sh`) e o SQL de anonimização (`Equipe.cpf/nome`, `email_organizacao`, `auth_user.{email,first_name,last_name}`, `Indigena.*`) operam sobre uma cópia controlada. Execução pelo gestor; o agente nunca acessa produção. O dump bruto deve ter permissões restritas antes de qualquer escrita, inclusive em caso de falha.

**P1. Relatório de estado dos dados**, consulta somente leitura na cópia, gravado em `docs/rev_nov26/p1-estado-dados.md`:
- órfãos (ambos FKs nulos) por satélite, 15 tabelas, separando os que têm indicador `pessoas` IEB na atividade (ambíguos) dos que não têm (virtuais);
- `Indicador.codigo` duplicados;
- metas com período sobreposto por atividade+indicador, em `Meta` e `MetaFinanciador`;
- registros cujo `local` casa com `^(.+) — TI( \(.+\))?$` e cujo nome existe em `TIs`;
- registros com projeto/componente/atividade incoerentes;
- registros finalizados sem satélite `Pessoas`.

**Gate P0/P1 — executado e revisado em 13/11/2026:** os três achados P1 da revisão (proteção do dump, verificação de anonimização com `UNION ALL` e execução de consultas SQL multilinha) foram corrigidos; os testes foram aprovados; o fluxo foi executado ponta a ponta numa cópia controlada, restaurando em banco separado, verificando anonimização e rodando as nove consultas. O gestor confirmou a origem da cópia e a remoção do dump bruto do servidor e da máquina local. O único registro finalizado sem `Pessoas` é real (ID `34` na cópia anonimizada) e deveria ter dados de participantes; seu preenchimento verificável fica pendente até localizar a informação. Resultados e encaminhamento estão em `docs/rev_nov26/p1-estado-dados.md`. O pacote de medição está concluído; o tratamento do registro entra como pendência de A1/A3, sem inserir participações presumidas. Itens dependentes podem avançar no planejamento, cobrindo o caso nos critérios e testes correspondentes.

---

## 3. Bloco A — correção dos números

### A0. Módulo único de apuração (fundação, zero mudança de comportamento)
- **Criar** `src/ieb/apuracao/`: `__init__.py`, `regras.py` (tipo → satélite/campo), `escopo.py` (`registros_apuraveis(...)`, sempre `finalizado` e `deleted_at IS NULL`), `realizado.py`.
- **Alterar** `models_indicadores.py`: as duas propriedades `realizado` delegam; remover `SUM_MAP` duplicados. `dashboard_danida.py`, `dashboard_monitoramento.py`, `dashboard_apresentacao.py` usam o módulo.
- **Testes:** caracterização escrita **antes** da extração, dividida em `test_apuracao_contagem.py` (pessoas, organizações, eventos, redes, pequenos projetos, fundos, leis) e `test_apuracao_valores.py` (área, áreas protegidas, parcerias, mobilizados, produtos, contratos, planos), ambos < 400 linhas.

### A1. Planos só mudam o catálogo na finalização (F1 → D3, DEC-7)
- **Alterar** `models_produtos.py`: `Planos.save()` só persiste.
- **Criar** `src/ieb/servicos/finalizacao.py`: `finalizar_registro(registro, usuario)`, em `transaction.atomic()`: (1) `registro.full_clean()`; (2) **bloqueia se o registro tem indicador `pessoas` esperado e nenhum satélite `Pessoas` válido** (hoje a edição finaliza ignorando `erros_pessoas`); (3) para cada `Planos` com `situacao_nova`, `select_for_update` no `Plano`, atualiza catálogo, cria `PlanoHistorico` com FK `atividade_registro`; (4) `registro.finalizar(usuario)`. Contrato: levanta `FinalizacaoInvalida(erros)`; as views traduzem em mensagens.
- **Alterar** `atividade_form.py`: **reordenar** — indicadores são gravados antes de tentar finalizar. Se a validação impedir a finalização, preservar as alterações como rascunho; não atualizar status finalizado, catálogo ou histórico. A tentativa bem-sucedida executa atomicamente a transição do registro e os efeitos no catálogo/histórico. `atividade_edicao.py` e `atividade_status.py` chamam o serviço.
- **Reabrir / soft-delete de finalizado (DEC-7, DEC-10):** `servicos/finalizacao.py::reabrir_registro(registro, usuario)`: para cada histórico gerado pelo registro, se for o mais recente do plano, reverte `Plano.situacao` para `situacao_anterior` e marca `revertida_em`; senão, não toca e registra aviso (exibido no detalhe). Soft-delete mantém o registro e seus dados submetidos para auditoria, exclui-os da apuração e dispara recálculo dos valores afetados; não apaga Projeto, Componente, Atividade ou outros objetos de catálogo relacionados. Apuração (DEC-1) ignora históricos com `revertida_em`.
- **Migration:** `PlanoHistorico.atividade_registro` (nullable, `SET_NULL`); `PlanoHistorico.revertida_em` (nullable); `PlanoHistorico.plano` de `CASCADE` para `PROTECT`.
- **Testes:** reescrever `test_planos.py` (manter o teste de concorrência em `TransactionTestCase`, agora contra o serviço) e `test_indicadores_planos_integration.py`; casos: rascunho não altera; finalizar altera e historia; três edições de rascunho → `situacao_anterior` correta; falha ao finalizar preserva campos/satélites como rascunho sem alterar catálogo/status/histórico; descartar nada; reabrir com transição mais recente → reverte e marca; reabrir com transição posterior de outro registro → não reverte, aviso; refinalizar sem mudança → sem histórico novo; finalizar com Pessoas inválida → bloqueado; soft-delete remove da apuração e recalcula sem apagar catálogo.

### A2. Planos: financiador, tipo de relação e duas medidas (F2 → D2, DEC-1)
- **Migration:** `Planos.tipo_relacao` (choices: `elaboracao`, `revisao`, `implementacao`, `outro`; backfill dos existentes = `outro`); `Planos.situacao_nova` passa a opcional de fato (já é `blank=True`).
- **Alterar** `atividade_indicadores_parse.py` (remover `and not is_fin`; ler `tipo_relacao`), `atividade_indicadores_utils.py` (`fin_planos_map`), `atividade_indicadores_create.py` (ramo fin; grava `Planos` quando há plano + tipo de relação, com ou sem nova situação).
- **Alterar** `static/ieb/js/v2/indicadores.js`: select "tipo de relação" obrigatório; "nova situação" com opção "manter"; incluir `em implementacao` (hoje omitida). `atividade_config.py` se necessário para as opções.
- **Alterar** `apuracao/regras.py`: `planos` (medida 1) lê `PlanoHistorico` não revertido; remove o caminho "score do último". Nova função `atividades_por_plano(escopo)` → registros finalizados × plano × tipo de relação × projeto (medida 2), exposta em `monitoramento_metas_view`/dashboard e em `leitura.plano_atividades` (C1).
- **Testes:** gravação via fin; gravação sem nova situação (só relação); `realizado` idêntico IEB/fin para o mesmo histórico; período; `atividades_por_plano` por projeto e tipo.

### A3. Indicador real de participantes (F3 → D4, DEC-6; absorve #51)
- **Pré-requisito:** P1 (órfãos por satélite).
- **Migration 1 (dados):** `UniqueConstraint(Indicador.codigo)` após dedup; cria `IEB-PART`. Backfill de órfãos **por satélite e por caso**, conforme P1: `Pessoas` sem indicador `pessoas` IEB na atividade → `IEB-PART`; órfãos ambíguos (atividade com indicador do tipo) → inferir pela `Meta` da atividade quando única, senão listar para decisão manual; órfãos de outros 14 satélites → mesma regra; `AtividadeRegistroModelo` incluído.
- **Migration 2 (esquema):** só após a 1 zerar órfãos: `indicador`/`indicador_financiador` de `SET_NULL` para `PROTECT` nos 15 satélites; `CheckConstraint` "pelo menos um" em `_satellite_constraints` (com o NAND existente, resulta "exatamente um").
- **Alterar** `ajax.py::load_indicadores`: injeta `IEB-PART` real no lugar do dict `-999`; `atividade_indicadores_parse.py`: remove os ramos `-999`. `helpers_bound_state.py` já reidrata por `item.id`; **o código do commit `f113450` fica obsoleto**; aproveita-se só o teste, adaptado.
- **Alterar** `admin.py` (já dividido, ver PR-S): `has_delete_permission` falso para `IEB-PART`.
- **Apuração:** `apuracao.participacoes(nivel, filtros)` = `IEB-PART` + indicadores `pessoas` IEB + fin equivalentes.
- **Testes:** ajustar `test_form_v2_a1_transicoes.py` e `test_indicadores_pessoas_organizacoes.py` (criam `Pessoas` sem indicador); novos: constraint, `load_indicadores` sem id negativo, backfill por caso, `participacoes` por nível.
- Fecha #51; branch `feature/ieb-51-*` é encerrada.

### A4. Dashboards e portal com regra única; financiador por FK (F4)
- **Alterar** `dashboard_danida.py`: `registros_qs` via `escopo.registros_apuraveis`; "últimos registros" só finalizados; projetos por `Q(financiadores__sigla__iexact=s) | Q(projeto_pai__financiadores__sigla__iexact=s)` (subprojetos herdam); parâmetro `?financiador=`, default `DANIDA`; rota antiga mantida como alias.
- **Alterar** `dashboard_apresentacao.py::ieb_index_view`: `total_registros` só finalizados (hoje conta rascunhos).
- **Alterar** `monitoramento_metas_view`: apuração em lote, sem N+1.
- **Testes:** rascunho fora dos totais e dos "últimos"; projeto com "danida" no nome e sem financiador fora; subprojeto dentro; `assertNumQueries`.

### A5. Metas sem sobreposição e agregação por nível (F5 → D5, DEC-2)
- **Pré-requisito:** P1 (sobreposições atuais) e dedup manual pelo gestor.
- **Migration:** extensão `btree_gist`; `ExclusionConstraint` em `Meta` **e** `MetaFinanciador` sobre `(atividade, indicador, daterange)`. `data_inicio` permanece opcional (DEC-2).
- **Alterar** `importar_metas.py`: lookup inclui período; `full_clean()` antes de criar.
- **Criar** `apuracao/agregacao.py`: `metas_por_nivel(nivel, filtros)`, **sensível ao tipo**: para `area`/`areas_protegidas` chama `territorios_tocados(escopo=nível)` em vez de somar atividades (senão viola D1b); demais tipos somam.
- **Alterar** `monitoramento_metas_view`: seletor de nível.
- **Testes:** sobreposição rejeitada no banco (não só em `clean`); componente = soma das atividades para pessoas; componente ≠ soma para hectares com TI repetida.

### A6. Hectares por território distinto (F6 → D1b, DEC-5)
- **Alterar** `apuracao/regras.py`: `territorios_tocados(escopo)` → conjunto distinto de TIs/UC/PA/TUC via `Area` e `AreasProtegidas`; `realizado` = soma de `area` dos distintos + soma de `ha_restrito` (não deduplicável, documentado). `Area.total_ha` continua como valor do registro, não entra em soma.
- **Testes:** mesma TI em 3 registros conta 1×; TI + UC somam; `ha_restrito` soma sempre; período.

---

## 4. Bloco B — estrutura

### B1. FK registro → TI (F7 → D9)
- **Pré-requisito:** P1 (taxa de casamento; registros anteriores a D12/D13 têm `local` livre).
- **Migration:** `AtividadeRegistro.ti = FK(TIs, null, PROTECT, related_name='registros')`. Backfill por regex `^(.+) — TI( \(.+\))?$` com nome em `TIs`; não casados listados em log. `TIs` passa a exigir reatribuição antes de dedup futura (documentar em `import_tis_geojson`).
- **Alterar** `forms.py::clean` (grava `ti`, mantém `local` para exibição), `helpers_bound_state.py` (reidrata a partir de `ti`), detalhe com link.
- **Testes:** gravação, ausência, backfill casa/não casa, reidratação.

### B2. Coerência projeto/componente/atividade (F8)
- **Pré-requisito:** P1.
- **Alterar** `models_registros.py::clean()`; `finalizar_registro` já chama `full_clean()` (A1).
- **Migration (dados):** só relatório; incoerentes não são corrigidos automaticamente.
- **Testes:** finalizar incoerente falha; rascunho aceito com aviso no detalhe.

### B3. Proteção contra exclusão em cascata (F9 → D12)
- **Migration:** `PROTECT` em `AtividadeRegistro.{projeto, componente, atividade, equipe_projeto}`, `EquipeProjeto.equipe`, `Componente.projeto`, `Atividade.componente`. Bloqueia exclusão de catálogo se houver qualquer registro relacionado, inclusive rascunho e soft-deleted (`all_objects`). Uma exclusão de registro nunca apaga os objetos de catálogo relacionados. Esta regra amplia o critério 8 da issue #60; alinhar o critério antes da implementação.
- **Alterar** `admin/`: mensagem clara em `ProtectedError`; campo `Projeto.ativo` + ação "desativar/arquivar". Verificar `setup_dados_dev_danida` (se apaga/recria projetos, adaptar).
- **Testes:** `ProtectedError` para registro ativo e soft-deleted; desativar/arquivar; apagar projeto sem registros ainda funciona; comando de seed continua verde.

### B4. Carimbos e trilha de status (F10)
- **Migration:** `criado_em` (default one-off + `RunPython` de backfill = `finalizado_em` ou `data_inicio` ou agora), `atualizado_em`; tabela `AtividadeRegistroEvento(registro, tipo, usuario, em)`.
- **Alterar** `models_registros.py`: transições recebem `usuario` e gravam evento; detalhe mostra linha do tempo.
- **Testes:** evento por transição; backfill.

### B5. Aposentar v1 e rotas de teste (D14, DEC-4, DEC-8)
- **Remover:** `atividade_registro_view`, `atividade_registro_form.html`, `_build_indicadores_config_legado`, ramo `if 'v2' in template`, `teste_parcerias`, `apresentacao_moore` (view, template, rota), `script.js` se exclusivo, reexports em `views/__init__.py` e `views/atividade.py`.
- **URLs:** `atividade_registro/` passa a servir o v2 com o nome `atividade_registro_v2` mantido; `/v2/` redireciona 301.
- **Testes:** ajustar `test_portal.py:50`, `test_seguranca.py:111-112`; remover testes exclusivos do v1; `grep` por cada símbolo removido.

### PR-S. Split de `admin.py` (pré-requisito de A3, A5, B3)
- `admin/__init__.py` (fachada) + `admin/projetos.py`, `admin/indicadores.py`, `admin/registros.py`, `admin/catalogos.py`. Sem mudança de comportamento; teste de que todos os modelos continuam registrados.

---

## 5. Bloco C — leitura e metodologia

### C2. Metodologia de M&A (antes de C1)
- `docs/rev_nov26/metodologia-ma.md`: por tipo, o que mede, unidade, regra, agregação por nível e período, soma fin → IEB, limitações (DEC-5, `ha_restrito`, participações ≠ pessoas). **Validada pelo consultor antes de C1.**

### C1. Camada de leitura (DEC-3)
- **Criar** tabela `leitura_realizado(meta_id|meta_fin_id, nivel, periodo, realizado, percentual, calculado_em)` mantida por `apuracao` nos serviços de domínio de finalização, reabertura e soft-delete. Toda escrita que afeta a apuração passa por esses serviços; alterações operacionais fora do fluxo são cobertas por `recalcular_apuracao` idempotente e por reconciliação periódica, com divergências registradas e corrigidas.
- **Migration `RunSQL`** idempotente ("drop & create") a partir de um módulo único `apuracao/sql_views.py`: schema `leitura` com `registro`, `resultado_<tipo>` (15), `meta_realizado` (projeção da tabela acima), `territorio_tocado`, `participacoes`, `plano_atividades` (DEC-1, medida 2). **Padrão declarado:** toda migration futura que altere coluna exposta por view roda a migration de views depois; `migrate` no CI valida.
- **Ops:** papel `leitura_ro` (`USAGE` no schema, `SELECT` nas views, nada em `public`); validar `CREATE SCHEMA` com o usuário da app no Docker e no test runner.
- **Testes:** views existem; `meta_realizado` = `apuracao.realizado`; rascunho ausente; `recalcular_apuracao` idempotente.

---

## 6. Bloco D — operacional

- **D2.** Fechar `feature/ieb-51-*` após A3.
- **D3.** Remover `STATUS.md`.
- **D4.** Atualizar `AGENTS.md` (papéis do Codex → agente revisor separado): **PR próprio, fora da #60**.

---

## 7. Ordem e PRs

O trabalho permanece no fork `epassarojr/terralab-ieb`. O PR #61 foi fechado sem merge após os apontamentos P1; as correções do pacote P0/P1 foram executadas, testadas e revisadas no PR do fork. Os incrementos seguintes podem ser enviados em PRs menores no fork para teste e revisão. A promoção ao repositório upstream não faz parte deste passo e dependerá de decisão do gestor.

```
P0 ─► P1 ─────────────────────────────────┐
B5 (independente, primeiro)               │
PR-S (split admin)                        │
A0 ─► A4                                  │
   ─► A1 ─► A2                            │
   ─► A6                                  │
   ─► A3 ◄────────────────── P1           │
   ─► B3, B4                              │
A5 ◄── P1 + dedup manual                  │
B1 ◄── P1 ;  B2 ◄── P1 + A1               │
C2 ─► C1 ◄── A5, A6, B1                   │
```

| # | PR | Risco | Migration |
|---|---|---|---|
| 0 | P0 + P1 medição | — | não |
| 1 | B5 remover v1 | baixo | não |
| 2 | PR-S split admin | baixo | não |
| 3 | A0 apuração | baixo | não |
| 4 | A4 dashboards + portal | baixo | não |
| 5 | A1 planos na finalização | médio | sim |
| 6 | A2 planos fin | baixo | não |
| 7 | A6 hectares distintos | baixo | não |
| 8 | B4 carimbos | baixo | sim |
| 9 | B3 PROTECT | médio | sim |
| 10 | A3 participantes | **alto** | sim ×2 |
| 11 | B1 FK TI | médio | sim |
| 12 | A5 metas exclusão | **alto** | sim |
| 13 | B2 coerência | baixo | dados |
| 14 | C2 metodologia | — | — |
| 15 | C1 leitura | médio | RunSQL |
| 16 | D3 + D4 | — | — |

Migrations (5, 8, 9, 10, 11, 12, 15) são serializadas: nenhuma branch de migration abre antes do merge da anterior.

---

## 8. Limites de 400 linhas
`admin.py` (386) → PR-S. `models_indicadores.py` (339) reduz com A0. `dashboard_danida.py` (304) cresce em A4, cabe. `atividade_indicadores_create.py` (251) cresce em A2, cabe. Testes de apuração divididos em dois arquivos.

---

## 9. Fora do plano
Financeiro (D16), organizações únicas (D11), geometria UC/PA/TUC e sobreposição (Fase 3), API/parceiros/LGPD indígena (Fase 4), pessoas únicas (roadmap).

---

## 10. Revisão cega — resultado e tratamento

Veredito do revisor: **aprovar com ajustes**. Oito bloqueantes, todos incorporados:

| Apontamento | Tratamento |
|---|---|
| D1 (cópia de produção) deve ser passo 0; A3/A5/B1/B2 dependem de medir | Seção 2 (P0, P1); dependências explícitas |
| A3: órfãos existem em 13 satélites desde a migration 0024, não só em Pessoas; backfill cego classificaria errado | Backfill por satélite e por caso, após P1; `AtividadeRegistroModelo` incluído; `Indicador.codigo` sem unique → constraint + dedup |
| A5: `UniqueConstraint` não impede sobreposição; `clean()` não roda em `create`; tornar `data_inicio` obrigatório muda os números | `ExclusionConstraint` em `Meta` e `MetaFinanciador`; `data_inicio` continua opcional (DEC-2 revista) |
| A5/A6: somar atividades duplica hectares | `metas_por_nivel` sensível ao tipo |
| A1: criação finaliza antes de gravar indicadores; edição finaliza ignorando erros de Pessoas; "reabrir não reverte" é decisão nova | Reordenação; bloqueio no serviço; DEC-7 |
| A2: template/config já suportam planos fin | Bullet removido; só parser + create + JS (`em implementacao`) |
| DEC-6: nada protege `IEB-PART` | Unique + `has_delete_permission` |
| Ordem: B5 primeiro; C2 antes de C1; split do admin como PR; decidir nome da rota | Tabela da seção 7; DEC-8 |

Apontamentos adicionais aceitos: portal conta rascunhos (A4); `PlanoHistorico.plano` CASCADE destrói histórico (A1); subprojetos sem financiador (A4); JS omite `em implementacao` (A2); DEC-3 trocada para tabela mantida por Python; `AGENTS.md` fora da #60 (D4).

Correções factuais aceitas: a constraint existente é NAND, não XOR; são 15 satélites; formato do `local` inclui região; o commit `f113450` fica obsoleto (só o teste aproveita); A4 não reduz `dashboard_danida.py`.
