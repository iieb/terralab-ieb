---
name: gestao-indicadores
description: "Use para gestao, analise, revisao, desenho ou implementacao de indicadores, metas, linha de base, realizado, periodos de apuracao, dashboards, participantes, territorios e equivalencia de financiadores no Terralab-IEB. Priorize significado de negocio e evidencia antes de alterar calculos."
---

# Gestao de indicadores

## Objetivo

Estabelecer o significado de negocio e a procedencia dos numeros antes de
refatorar ou alterar a apuracao. Evitar transformar comportamento legado,
testes incompletos ou suposicoes em regra institucional.

## Quando usar

- Revisar ou desenhar indicadores, metas, linha de base, realizado ou percentual.
- Investigar divergencias entre formulario, modelos, banco, dashboards e relatorios.
- Definir como contar participacoes, atividades, entidades, territorios ou hectares.
- Centralizar regras de apuracao, criar testes de caracterizacao ou planejar migrations.
- Construir ou revisar a arquitetura do conhecimento do projeto para que o dominio,
  as decisoes e a estrutura tecnica reflitam a realidade e a viabilidade operacional.
- Retomar a analise de indicadores em outro modelo/agente que suporte Agent Skills.

## Portabilidade entre modelos

- Este `SKILL.md` e a fonte canonica compartilhada no repositorio. Mantenha o
  procedimento em Markdown simples e o frontmatter limitado a `name` e
  `description`; nao dependa de ferramentas, sintaxe de prompt ou APIs de um
  fornecedor especifico.
- A skill pode ser usada por qualquer modelo capaz de receber instrucoes em
  texto, inclusive modelos locais via Ollama, desde que o cliente que executa o
  modelo carregue este arquivo e o inclua no contexto da conversa.
- Um modelo Ollama, por si so, nao descobre arquivos do repositorio nem garante
  que esta skill foi carregada. O cliente/runner deve fornecer a skill como
  instrucao de sistema ou contexto; se isso nao for possivel, colar o conteudo
  relevante explicitamente antes de iniciar o trabalho.
- Ao retomar uma tarefa em outro modelo, carregar tambem os registros atuais de
  decisoes e o estado do codigo indicados abaixo. A skill define o metodo; nao
  substitui o contexto atualizado do projeto.

## Regras de trabalho

1. Identifique se o pedido e analise, planejamento ou implementacao. Em analise,
   mantenha o trabalho somente-leitura: nao altere codigo, dados ou documentos
   sem autorizacao explicita.
2. Leia `AGENTS.md` e as fontes atuais do projeto antes de concluir:
   - `docs/rev_nov26/fase1-diagnostico-consolidado.md`
   - `docs/rev_nov26/fase2-plano.md`
   - `docs/rev_nov26/p1-estado-dados.md`, se existir.
   - `docs/rev_nov26/arquitetura-conhecimento-indicadores.md`, se existir.
   Verifique tambem a branch, o diff, os testes e o estado atual do codigo.
   Planos e relatorios podem ficar desatualizados; confirme os fatos no repositorio.
3. Separe explicitamente:
   - decisao confirmada pelo gestor;
   - comportamento observado no codigo;
   - comportamento coberto por teste;
   - evidencia medida em copia anonimizada;
   - hipotese ou pergunta ainda aberta.
4. Codigo demonstra o que o sistema faz, nao prova que a regra esta correta.
   Testes podem preservar uma regra antiga; revisao automatizada como Greptile
   verifica codigo, nao substitui validacao do significado de negocio.
5. Nao acesse producao nem solicite dados pessoais. Para diagnosticos de dados,
   use somente copia autorizada e anonimizada, consultas somente-leitura e
   resultados agregados. Nao inclua nomes, textos pessoais ou identificadores
   reais em relatorios, prompts ou fixtures.
6. Use `ask_user` para decisoes de negocio que mudem contagens, percentuais,
   periodos, escopo ou deduplicacao. Se o gestor ainda nao souber, registre como
   pendencia; nao force uma resposta nem adote silenciosamente a regra atual.

## Procedimento de descoberta

### 1. Definir o fato que esta sendo medido

Para cada indicador, esclareca:

- pergunta de negocio e definicao operacional;
- unidade e granularidade: pessoa-participacao, pessoa unica, atividade,
  territorio, hectare, organizacao, transicao de plano ou outra;
- se o resultado e fluxo acumulavel, estoque em uma data, evento ou relacao;
- fonte autoritativa e entidade que representa cada fato;
- se repeticoes sao novas entregas ou duplicatas do mesmo fato.

Nao trate indicadores diferentes como equivalentes apenas porque usam o mesmo
campo ou modelo satelite.

### 2. Rastrear o caminho ponta a ponta

Mapeie, para cada valor:

1. projeto, atividade e meta que disponibilizam o indicador;
2. formulario, parser e criacao/atualizacao do registro satelite;
3. estado do registro (rascunho, finalizado, reaberto, soft-deleted);
4. agregacoes/sinais que mantem campos derivados;
5. propriedade ou servico que calcula realizado e percentual;
6. dashboards, portal, admin, exportacoes e consultas que consomem o valor;
7. testes existentes, seus casos-limite e lacunas.

Use referencias/call hierarchy do LSP quando disponiveis. Nao conclua que dois
consumidores compartilham regra sem rastrear seus caminhos.

### 3. Registrar o contrato de cada metrica

Monte uma matriz com, no minimo:

| Campo | Pergunta a responder |
|---|---|
| Definicao | O que o resultado significa para a operacao? |
| Unidade/granularidade | O que exatamente e contado ou somado? |
| Fonte | Qual registro/campo e autoritativo? |
| Operacao | Soma, contagem, distinto, ultimo estado ou calculo espacial? |
| Linha de base/meta | Como a base participa do progresso e do percentual? |
| Periodo | Qual data do fato define inclusao e quais limites sao inclusivos? |
| Data de registro | Como distinguir quando a atividade ocorreu de quando foi registrada/finalizada? |
| Escopo | Como filtrar e agregar por atividade, componente e projeto? |
| Duplicidade | Qual chave identifica repeticao e quando ela e permitida? |
| Estado | Quais status e registros excluidos entram na apuracao? |
| Equivalencia | Como resultados IEB e de financiador se relacionam? |
| Evidencia | Qual decisao, teste ou consulta sustenta a regra? |

Quando uma metrica representar conceitos diferentes (por exemplo, numero de
territorios, hectares e atividades relacionadas ao territorio), modele-os como
medidas distintas, com unidades e regras explicitas.

### 4. Comparar intencao e implementacao

Produza uma lista priorizada de:

- regra confirmada e implementada;
- regra confirmada mas divergente do codigo;
- comportamento legado sem decisao;
- inconsistencias da amostra de dados;
- ausencia de cobertura de teste;
- perguntas que bloqueiam uma implementacao segura.

Nao atribua uma divergencia a um desenvolvedor sem verificar o historico Git.
Uma amostra anonimizada descreve somente o estado medido, nao toda a populacao.

### 5. Planejar A0 sem mascarar mudancas

Antes da refatoracao:

1. aprove com o gestor o contrato das metricas que A0 pretende centralizar;
2. escreva testes de caracterizacao para o comportamento aprovado;
3. registre divergencias conhecidas em separado, com mudanca esperada e teste;
4. exclua do teste de "zero mudanca" comportamentos ja rejeitados pelo gestor;
5. compare os mesmos resultados antes/depois da extracao e execute testes focados.

A0 e uma refatoracao somente quando preserva regras aprovadas. Corrigir regra de
negocio, dados, status, janela temporal ou dashboard e uma mudanca comportamental:
deve ser identificada, justificada, testada e planejada explicitamente, nao
introduzida como efeito colateral da centralizacao.

## Decisoes IEB ja confirmadas

Confirme-as nas fontes atuais antes de usar; nao as reinterprete sem nova decisao:

- Pessoas contam participacoes, nao pessoas unicas (D1a).
- Hectares usam territorios distintos, sem repeticao entre atividades e sem
dupla contagem de sobreposicoes (D1b).
- Metas sao definidas por atividade; componente e projeto agregam suas metas
(D5).
- A associacao Indicador–Projeto define o portfolio de indicadores do Projeto;
  a Meta vinculada a uma Atividade define alvo e periodo para aquela atividade.
  Um indicador do portfolio sem Meta pode permanecer em preparacao, mas deve ser
  visivel como pendencia e nao apurar realizado nem ficar disponivel para
  registro naquela atividade. O escopo da pendencia (indicador sem Meta em todo
  o Projeto ou Meta ausente em Atividades esperadas) depende do plano de
  trabalho; nao assumir que todo indicador deve estar alocado em todas as
  Atividades. Para indicadores aditivos, a linha de base e a meta agregadas no
  Projeto sao derivadas da soma das respectivas bases e metas por Atividade; nao
  existe um valor total independente no Projeto para reconciliacao interna.
  Medidas distintas e estados qualitativos exigem regra de agregacao especifica
  por indicador. Se houver um total externo de planejamento, ele pode ser
  comparado com a agregacao aplicavel apenas como referencia/alerta, sem se
  tornar um alvo proprio do Projeto.
- Planos tem duas medidas: transicoes de situacao ligadas a registros
finalizados e atividades relacionadas por tipo de relacao (DEC-1).
- Periodo de apuracao com inicio opcional: inicio ausente significa desde o
inicio ate a data final da meta (DEC-2).
- Indicadores de participantes IEB coexistem com indicadores especificos
(DEC-6).
- Resultados de indicadores de financiador equivalentes devem compor o realizado
IEB; manter tambem a visao propria do financiador.
- Participantes informados em eventos devem compor a medida geral de Pessoas,
mas o mesmo publico deve ser registrado/contado uma unica vez. A fonte
autoritativa entre o satelite de evento e o de Pessoas ainda precisa ser
definida antes de implementar a integracao.
- Para a metrica **organizacoes envolvidas**, e necessario identificar a
organizacao com identidade estavel e preservar sua relacao explicita com
atividades efetivamente realizadas. Ser parceira ou estar cadastrada no
projeto, por si so, nao conta como envolvimento em atividade. Devem ser
consultaveis: organizacoes distintas no acumulado de cada projeto,
organizacoes distintas em cada periodo selecionado e quantidade de projetos
distintos por organizacao. Ocorrencias de atividade sao uma medida separada.
A mesma identidade pode exercer papeis diferentes, registrados em relacoes
separadas. Financiadores nao contam como organizacoes envolvidas, embora
possam estar associados a varios projetos. A unidade contada e cada unidade
organizacional distinta efetivamente envolvida; unidades locais e regionais
podem contar separadamente se ambas participarem. Coletivos sem personalidade
juridica podem ter identidade interna. A entidade deve poder ser reconhecida
entre cadastros e papeis; regras para confirmar correspondencias e evitar
fusoes indevidas ainda precisam de desenho.
- Territorios distintos, hectares distintos e acoes/atividades por territorio
sao medidas separadas. A visao de acoes deve permitir discriminar o tipo de
acao (por exemplo, formacao ou expedicao); nao deduzir essa medida da contagem
atual de territorios selecionados.
- O local onde uma atividade ocorre e distinto do territorio alcancado/afetado
por seus resultados. Uma atividade pode ocorrer em varios locais. So contar
territorio alcancado com vinculo explicito ao registro/resultado; associacoes
de ProjetoTI/AtividadeTI sao contexto de planejamento, nao evidencia de
alcance realizado.
- Em registros completos/finalizados, Atividade e a fonte de verdade da
hierarquia Projeto → Componente → Atividade; rascunhos podem estar incompletos.
Uma Subatividade, quando informada, deve pertencer a Atividade do registro.
- Registros historicos acompanham a hierarquia atual do catalogo: mover uma
Atividade para outro Componente reclassifica tambem os registros anteriores;
nomes e descricoes exibem o valor atual, sem snapshot da epoca. A politica
para retificacao auditavel de mudancas historicas ainda precisa ser definida.
- Para parcerias, produtos, contratos, leis/politicas, redes, pequenos projetos
e fundos, cada ocorrencia/vinculo em uma atividade pode contar como entrega;
repeticao da mesma entidade em outra atividade pode ser valida. Confirme a
definicao especifica do indicador antes de aplicar esta regra geral.
- Em geral, resultados registrados por atividade sao incrementos/fluxos que se
somam a linha de base. A matriz deve declarar excecoes: estados qualitativos
(como transicoes de planos) e contagens nao cumulativas/distintas (como
organizacoes assessoradas).
- O periodo geral de execucao pertence ao Projeto. Periodos especificos por
Meta/indicador so devem ser excecoes explicitas e justificadas.
- A data de inicio da atividade determina o periodo do fato; a data em que o
registro e criado/registrado deve ser preservada separadamente.
- A linha de base e o ponto inicial e a meta e o alvo final; percentual deve
representar progresso entre ambos. Determine primeiro se cada indicador armazena
incrementos, um total acumulado, uma medida distinta ou um estado qualitativo.
Para fluxos, meça progresso do incremento sobre a distancia entre base e meta;
nao aplique essa formula automaticamente a medidas distintas ou estados.
- Participantes de eventos e medidas de areas protegidas ainda exigem analise
especifica; a composicao de participantes em Pessoas esta decidida, mas a
fonte autoritativa e a prevencao de duplicidade ainda estao abertas. Territorios,
hectares e acoes sao medidas distintas, mas a semantica de cada indicador
concreto ainda precisa ser mapeada.

## Pontos de atencao conhecidos (rever no codigo antes de agir)

- O codigo observado calculava percentual como `realizado / meta`, sem usar
  `base`; confirme a formula aprovada por tipo antes de substituir.
- O filtro temporal observado usava `data_inicio` do registro apenas quando a
  meta tinha data inicial; nesse caso aplicava limites inclusivos. Sem inicio,
  nao aplicava limite temporal. Compare com DEC-2.
- `AtividadeRegistro` observado tinha `data_inicio`, `data_final` e
  `finalizado_em`; verifique se passou a guardar tambem o momento de criacao do
  rascunho.
- `Evento.participantes` era armazenado, mas o realizado de eventos usava o
  total de formacoes, seminarios, encontros e reunioes.
- `AreasProtegidas` guardava quantidade de unidades e hectares; a apuracao
  observada usava quantidade. Valide o significado desejado.
- Planos tem historico e ciclo de vida especiais; nao os reduza a uma soma
  generica sem aplicar DEC-1, DEC-7 e os criterios de A1/A2.
- O fluxo observado filtra indicadores de registro pela associacao ao Projeto
  e pela existencia de Meta na Atividade selecionada. Indicadores do portfolio
  sem Meta nao aparecem nesse fluxo como pendencias; compare esse comportamento
  com a decisao de permitir preparacao visivel sem apuracao.
- `ProjetoIndicador` e `ProjetoIndicadorFin` observados guardam apenas o vinculo
  entre Projeto e Indicador; base e alvo estao em `Meta`/`MetaFinanciador`,
  vinculadas a Atividades. A ausencia de alvo total proprio no modelo e
  consistente com a decisao de agregar base e meta do Projeto a partir das
  Atividades; eventual referencia externa de planejamento nao esta representada
  por esses modelos.

## Formato de entrega da analise

Apresente:

1. escopo e fontes verificadas;
2. mapa simples de conceitos e fluxo de dados;
3. matriz das metricas com comportamento atual e regra aprovada;
4. divergencias confirmadas, riscos e lacunas de teste, com nivel de confianca;
5. decisoes ja tomadas e perguntas ainda abertas;
6. sequencia recomendada, gates e comportamento esperado;
7. confirmacao explicita do que nao foi alterado.

Use links para arquivos/simbolos existentes e linguagem direta em portugues.

## Manutencao desta skill

- Atualize as decisoes confirmadas quando o gestor aprovar novas regras durante
  o desenvolvimento; nao promova hipoteses a decisoes.
- Reconfira os documentos e o codigo antes de atualizar fatos tecnicos. Remova
  observacoes que deixaram de ser verdade e mantenha pendencias ainda abertas.
- Nao registre dados pessoais, credenciais, dumps ou identificadores de registros
  reais. Prefira apontar para documentos do repositorio sob acesso controlado.
- Mantenha a skill como guia de processo e contexto duravel; detalhes extensos de
  analises especificas pertencem aos documentos de decisao/relatorio do projeto.
- Mantenha `docs/rev_nov26/arquitetura-conhecimento-indicadores.md` como registro
  de status e indice do conhecimento do dominio de indicadores. Nao o trate como
  substituto dos documentos que originaram as decisoes nem como especificacao
  final antes da validacao institucional.
