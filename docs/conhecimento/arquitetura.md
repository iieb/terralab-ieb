# Arquitetura do conhecimento — indicadores, planejamento e execução

> **Registro de status:** 13 de novembro de 2026
> **Escopo:** conhecimento de domínio construído durante a revisão dos
> indicadores do Terralab-IEB. Este registro consolida o que está decidido,
> observado e pendente; não é uma especificação final do sistema nem autoriza
> mudanças de código.

## 1. Para que serve este documento

Este é o ponto de situação versionável da arquitetura de conhecimento em
construção. Ele conecta:

- decisões institucionais confirmadas pelo gestor;
- conceitos e relações de domínio já identificados;
- comportamento observado no modelo e nos fluxos atuais;
- lacunas que ainda precisam de decisão ou evidência;
- próximos artefatos necessários para transformar o conhecimento em uma
  especificação verificável.

Não substitui o método portátil da
[skill de gestão de indicadores](../../.github/skills/gestao-indicadores/SKILL.md),
o diagnóstico técnico, o plano de implementação nem os resultados de medição.
Se houver divergência, registrar separadamente a intenção aprovada e o
comportamento observado; não tratar o código como fonte de regra institucional.

## 2. Já existia algum registro de arquitetura do conhecimento?

**Sim, existia trabalho relacionado, mas ainda não este registro consolidado de
status e decisões do domínio de indicadores.**

- [Avaliação do plano + engenharia do conhecimento + LLM local](../avaliacao-plano-e-graphrag.md)
  já propunha um método de engenharia do conhecimento: glossário governado,
  fichas por elemento, mapa versionado de entidades e relações, perguntas de
  competência e validação por casos. É uma proposta metodológica mais ampla
  para a ferramenta institucional; não registra o andamento nem as decisões
  recentes desta rodada de indicadores. No estado do repositório em que este
  documento foi criado, esse arquivo aparece como não rastreado pelo Git.
- [Diagnóstico técnico consolidado da Fase 1](fase1-diagnostico-consolidado.md)
  registra o mapa técnico inicial e as decisões D1–D16. Seu foco é diagnóstico
  e insumo para o plano, não uma arquitetura de conhecimento em evolução.
- [Plano da Fase 2](fase2-plano.md) registra decisões DEC e etapas de
  implementação; não deve ser confundido com glossário ou contrato semântico
  completo.
- [Estado dos dados P1](p1-estado-dados.md) registra evidência agregada de uma
  cópia anonimizada, não regras gerais para toda a base.

Portanto, este arquivo inaugura o **registro consolidado de status do domínio
de indicadores**. Glossário institucional, fichas de conceitos, matriz completa
de métricas, mapa YAML/Mermaid e perguntas de competência ainda não foram
consolidados como conjunto.

## 3. Camadas e fontes de conhecimento

| Camada | Fonte | Função e limite |
|---|---|---|
| Método | `.github/skills/gestao-indicadores/SKILL.md` | Procedimento reutilizável e decisões confirmadas de indicadores; portável a outros modelos quando carregada explicitamente. |
| Decisões institucionais anteriores | `fase1-diagnostico-consolidado.md` e `fase2-plano.md` | Decisões D/DEC aprovadas e plano de execução, com escopos e datas próprios. |
| Estado atual do domínio | Este documento | Índice e síntese do que está conhecido, observado e aberto; deve evoluir com novas decisões. |
| Evidência de dados | `p1-estado-dados.md` e consultas documentadas | Resultados medidos na cópia anonimizada, com limites da amostra; não generalizar além dela. |
| Implementação | Modelos, formulários, serviços, relatórios e testes | Demonstra o comportamento técnico atual; não prova por si só a correção da regra de negócio. |
| Método ampliado de engenharia do conhecimento | `docs/avaliacao-plano-e-graphrag.md`, Parte C | Proposta de glossário, fichas, mapa, perguntas de competência e validação; não é evidência de que esses artefatos já foram produzidos. |

O fluxo de trabalho conceitual é:

```text
realidade institucional
        ↓ validação pelo gestor e pelas equipes
conceitos, unidades e regras de negócio
        ↓ rastreamento e comparação
modelo e fluxos atuais + dados/testes como evidências distintas
        ↓ explicitação de lacunas e decisões
contratos de métricas + mapa de relações + perguntas de competência
        ↓ aprovação antes de mudanças comportamentais
implementação e testes alinhados ao conhecimento aprovado
```

## 4. Mapa conceitual provisório

Este mapa é textual e parcial. Ele expressa decisões e relações discutidas,
não substitui um diagrama validado nem pretende ser a lista completa de
entidades do produto.

```text
Projeto
  ├─ organiza Componentes → Atividades → Subatividades
  ├─ habilita um portfólio de Indicadores
  └─ agrega resultados das Atividades segundo a regra de cada indicador

Indicador habilitado no Projeto
  └─ Meta por Atividade: base, alvo e período de apuração
       └─ Registro de Atividade finalizado
            └─ resultado/satélite com unidade e fonte próprias

Registro de Atividade
  ├─ local onde a atividade ocorreu
  ├─ território explicitamente alcançado pelo resultado (relação distinta)
  └─ organizações explicitamente envolvidas na atividade
```

### Relações e semânticas confirmadas

- Em registros completos/finalizados, a Atividade é a referência de verdade
  para a hierarquia Projeto → Componente → Atividade. Rascunhos podem estar
  incompletos; uma Subatividade informada deve pertencer à Atividade do
  registro.
- Alterar a hierarquia ou os rótulos do catálogo atual reclassifica/exibe
  registros históricos pela estrutura e pelos nomes atuais. Não há snapshot
  histórico da classificação. A política de retificação auditável continua
  aberta.
- O portfólio de indicadores é definido no Projeto; as Metas são definidas por
  Atividade. Um indicador sem Meta pode estar em preparação, mas deve ser
  indicado como pendência e não apurar realizado nem ficar disponível para
  registro naquela Atividade. Quais Atividades deveriam receber Meta depende
  do plano de trabalho; não se presume que todas recebam todos os indicadores.
- Para indicadores **aditivos**, as bases e metas agregadas no Projeto são as
  somas das bases e metas por Atividade. Não há total independente do Projeto
  para reconciliar internamente. Medidas distintas e estados qualitativos
  precisam de regra específica por indicador. Um total externo, se existir,
  pode servir como referência/alerta, não como alvo próprio do Projeto.
- O local físico de uma atividade é diferente do território alcançado/afetado
  por seu resultado. Vínculos de planejamento com território não comprovam
  alcance realizado; esse alcance exige vínculo explícito ao registro ou
  resultado.
- Para **organizações envolvidas**, cadastro no Projeto ou papel de parceira
  não basta: é necessário vínculo explícito com atividade efetivamente
  realizada e identidade organizacional reconhecível. Organizações distintas,
  ocorrências/atividades e projetos distintos são medidas diferentes; papéis
  diferentes permanecem em relações separadas. Financiadores não entram nessa
  métrica.
- Pessoas contam participações, não pessoas únicas. Participantes de eventos
  devem compor Pessoas sem contar o mesmo público duas vezes; a fonte
  autoritativa ainda não foi definida.
- Territórios distintos, hectares distintos e ações por território são
  medidas distintas. Planos também exigem tratamento próprio para transições
  de situação e atividades relacionadas.

## 5. Relação com o modelo atual

**Comportamento observado no código** (não equivale a decisão de negócio):

- `ProjetoIndicador` e `ProjetoIndicadorFin` guardam a associação Projeto–
  Indicador; `Meta` e `MetaFinanciador` guardam base, alvo e datas por
  Atividade. Referências: [models_projetos.py](../../src/ieb/models_projetos.py)
  e [models_indicadores.py](../../src/ieb/models_indicadores.py).
- O fluxo `load_indicadores` filtra pelo Projeto e pela Meta da Atividade
  selecionada; indicador sem Meta não aparece ali como pendência.
  Referência: [ajax.py](../../src/ieb/views/ajax.py).
- A apuração observada usa registros finalizados e satélites por tipo, mas a
  propriedade `Meta.realizado` aplica o limite final da Meta apenas quando há
  data inicial; o percentual observado divide realizado por meta sem usar a
  base. Esses comportamentos precisam ser tratados à luz das decisões de
  período e progresso registradas na skill e no plano.
- A aplicação possui relações e modelos que representam parte do mapa, mas
  ainda não há nesta rodada uma verificação completa de consumidores, testes,
  relatórios e todos os caminhos de gravação para cada indicador.

## 6. Maturidade do trabalho

| Artefato ou frente | Estado atual | Próximo passo |
|---|---|---|
| Método de descoberta | Estabelecido na skill compartilhada | Mantê-lo carregado e separar decisão, evidência, código e hipótese. |
| Decisões do domínio | Parcial; há decisões da Fase 1/2 e decisões complementares registradas na skill | Consolidar referências cruzadas e não duplicar decisões divergentes. |
| Mapa de conceitos e relações | Parcial, em narrativa e baseado no diagnóstico técnico | Validar relações, cardinalidade, temporalidade, obrigatoriedade e responsáveis; só então publicar mapa versionado. |
| Glossário institucional | Ainda não consolidado para esta frente | Definir termos canônicos, sinônimos, definições e responsável institucional. |
| Fichas e contratos por métrica | Parcial; regras gerais estão decididas, mas sem matriz completa por indicador | Preencher unidade, fonte, operação, período, estado, escopo, duplicidade, agregação e evidência para cada métrica. |
| Perguntas de competência | Ainda não coletadas/consolidadas nesta frente | Reunir perguntas operacionais reais e verificar se o mapa consegue respondê-las. |
| Validação institucional | Em elicitação com o gestor; ainda sem rodada documentada com as equipes | Fazer walkthrough de casos e registrar divergências, exemplos e aprovação. |
| Alinhamento com implementação | Parcial; há achados do diagnóstico, do plano e da cópia P1 | Rastrear ponta a ponta e criar testes só depois de aprovar cada contrato. |

## 7. Questões em aberto

1. Qual satélite é a fonte autoritativa dos participantes e como evitar
   duplicidade entre Evento e Pessoas?
2. Qual é a operação de agregação de cada medida não aditiva ou estado,
   incluindo organizações distintas e transições de planos?
3. Qual definição operacional se aplica a cada indicador territorial,
   incluindo áreas protegidas, territórios e hectares?
4. Como reconhecer uma organização entre cadastros e papéis sem fusões
   indevidas, preservando unidades locais, regionais e coletivos?
5. Como auditar retificações quando uma alteração atual de catálogo muda a
   classificação de registros históricos?
6. Em quais Atividades cada indicador do portfólio deveria receber Meta, de
   acordo com o plano de trabalho, e como tornar essas pendências visíveis?
7. Como tratar a referência externa de metas quando existir, sem confundi-la
   com o agregado do sistema?
8. Qual fórmula de percentual se aplica a cada tipo de indicador, em especial
   fluxos, medidas distintas e estados qualitativos?
9. Quais exceções justificam período específico por Meta, dado que o período
   geral de execução pertence ao Projeto?

## 8. Próxima sequência recomendada

1. Escolher indicadores representativos e completar contratos de métrica,
   começando por um aditivo, um de contagem distinta e um estado qualitativo.
2. Rastrear cada um desde configuração Projeto/Atividade/Meta até formulário,
   gravação, estado do registro, cálculo e consumidor (relatório/dashboard),
   anotando testes existentes e lacunas.
3. Validar termos e relações com exemplos concretos antes de transformar o
   mapa narrativo em glossário e mapa versionado.
4. Coletar perguntas de competência que representem consultas reais dos
   gestores e traçá-las no mapa.
5. Só então decidir quais regras entram no A0 como refatoração, quais são
   correções comportamentais separadas e quais permanecem fora de escopo.
6. Atualizar este status e a skill quando decisões forem confirmadas; não
   implementar mudança de apuração sem contrato aprovado e testes apropriados.

## 9. Limites deste registro

- Não é uma ontologia completa, glossário aprovado pelas equipes, diagrama
  validado ou especificação de implementação.
- Decisões aqui resumidas devem ser conferidas na skill e nos documentos
  originais antes de orientar desenvolvimento.
- Evidências P1 descrevem apenas a cópia anonimizada medida; não são
  generalizações sobre toda a população.
- Nenhum código, dado de negócio ou configuração foi alterado para produzir
  este registro.
