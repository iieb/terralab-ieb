# Levantamento — Bloco L: revisão do PR transistir/terralab-ieb#64

Status: **respostas do gestor, 18/11/2026**. PR transistir/terralab-ieb#64; issues transistir/terralab-ieb#60, #63, #65, #67 e #70.

**Origem:** em 17/11 e 18/11, a revisão do PR #64 no `transistir` bloqueou o merge por política de repositório, e foram abertas as issues #65 a #72, mais o roadmap da #67. O assistente conferiu cada ponto no código, nos documentos e no GitHub, sem acessar produção. Nesta rodada, a pedido do gestor, as perguntas vieram com contexto e sem recomendação do assistente; a DEC-48 continua valendo (L23). A resposta do gestor está registrada literalmente. O texto em itálico é contexto do assistente, não resposta do gestor.

**Rótulos:** Ln = este bloco. As perguntas 4.x e 5.x da conversa estão indicadas entre parênteses.

## Rodada 1 — repositórios e `AGENTS.md`

| # | Tema | Resposta do gestor |
|---|---|---|
| L1 | *A revisão do #64 afirmou que "o gestor definiu que o repositório de desenvolvimento é `transistir/terralab-ieb`; a política de fork não é aceita". A DEC-31, aprovada pelo gestor em 14/11, diz que o desenvolvimento acontece em `epassarojr/terralab-ieb` e em `transistir/terralab-ieb`.* A decisão citada foi do gestor? | "a ideia é que possa ser desenvolvida no meu repositorio e na transistir, quando consolidado é enviado ao iieb. as alteracoes que eu faço em meu repositório devem ser enviadas PR para transistir para integridade do codigo e consolidacao antes de envio para iieb" |
| L2 | *A DEC-31 não diz que a ida ao `transistir` é por PR, nem que o `transistir` consolida.* A DEC-31 descreve o fluxo, ou precisa de complemento? | "pode adensar com o que disse acima, transistir é onde o código sera consolidado antes de ir para iieb, eu mando pr para transistir, e nao há nenhuma requisicao de que prs da transistir sejam enviados ao meu fork" |
| L3 | *O #64 levou 5 PRs e 56 commits de uma vez.* Os PRs de `epassarojr` para o `transistir` são em lote ou por feature? | "depende dos casos" |
| L4 | *O `AGENTS.md` do #64 traz correções operacionais, a regra de conhecimento, papéis neutros e o fluxo por `epassarojr:develop`. A revisão pediu para tirá-lo do PR.* Manter, ajustar ou tirar do #64? | "acho que o 3" (tirar do #64; as mudanças entram pela #65) |
| L5 | *A #65 não menciona o comando do verificador da base (grupo A) nem a regra de conhecimento (grupo B).* O que fazer com eles? | "o 1, pedir para entrar na #65" |
| L6 | *Pelas convenções, complemento que não muda a regra entra datado no Histórico. O bloco F é registro de origem. A RP1 diz "Código e PRs de trabalho ficam no fork".* Como registrar? A RP1 ainda vale? | "1a, 2b, 3 código e PRs podem ficar nos dois" (complemento no Histórico da DEC-31; nota no bloco F; código e PRs nos dois repositórios) |
| L7 | Redação do complemento da DEC-31 | "aqui quando cita fork nao é melhor especificar de qual repositorio? isso que pode levar o agente da transistir pensar que qualquer fork teria esse comportamento" |
| L8 | *Se o `epassarojr` editar o `AGENTS.md`, cada edição vai junto em todo PR para o `transistir`.* O `AGENTS.md` fica igual nos dois? Onde ficam as regras próprias do `epassarojr`? | Pergunta do gestor: "acho que para poder realizar desenvolvimento por aqui sem conflitar com o transistir devemos usar o mesmo agents?". Respostas: "3a sim, 3b c" (mesmo `AGENTS.md`, sem edição no `epassarojr`; regras no `AGENTS.md` comum e no arquivo local) |
| L9 | Seis regras próprias do `epassarojr` (PRs de feature contra `epassarojr:develop`; issue citada por extenso; fechamento à mão; PR caso a caso; consolidação no `transistir`; `AGENTS.md` sem edição no `epassarojr`): comum ou local? Entram na DEC-31? | "3c todas no comum, 3d sim.. mas nada deve conflitar com o que o agents da transistir ja tem (como o caso de fechar a issue na mão, isso pode conflitar com lógica propria do transistir.. cuidado) hiure valida isso no momento certo" |

## Rodada 2 — conflitos da #60 com as decisões (issue #70)

| # | Tema | Resposta do gestor |
|---|---|---|
| L10 | *Unicidade de metas (4.1). Hoje nada impede metas sobrepostas, e o `Projeto` não tem vigência. P1: 23 metas, 0 sobrepostas. E3: trava por Meta adiada para o controle anual.* A E3 continua? Alguma trava agora? A vigência entra na fase e limita as metas sem `data_inicio`? | "4.1a sim, E3 continua valendo. 4.1b nada por enquanto. 4.1c sim e sim" |
| L11 | *Finalizado ou validado (4.2). O código só tem `rascunho` e `finalizado`. DEC-39: até a validação existir, o relatório usa o finalizado, com aviso.* A DEC-39 responde? O ciclo de validação entra na fase? | "4.2a sim, 4.2b fica para issue futura" |
| L12 | *Hectares (4.3). O realizado de área soma `total_ha` por registro, e o mesmo território conta várias vezes. Nada trata a sobreposição geográfica.* Contar cada território uma vez entra na fase? A sobreposição fica fora? A separação herdada × intervenção entra? | "4.3a sim, 4.3b sim, 4.3c espera a rodada de indicadores. são formas diferente de contabilizacao, quando o ha_restrito é foco nós relatamos áreas com intervenção direta e os ha gerais das areas contabilizam o total do territorio" |
| L13 | *O `total_ha` é calculado em dois lugares com regras diferentes (só `ha_restrito` × `ha_restrito` + territórios).* Registrar a explicação na DEC-16? Como tratar o `ha_restrito`? | "4.3d sim, 4.3e 3, 4.3f pode ter ambos no registro" (complemento da DEC-16; números separados, sem soma). *A 4.3f foi corrigida na L14.* |
| L14 | *Correção do assistente: o tipo de área já existe em parte, nas flags `desag_restrito`, `desag_direto` e `desag_indireto` do indicador, usadas pelo formulário. O cálculo não olha as flags.* A 4.3c e a 4.3e continuam? | "4.3c as flags já existem e devem se manter, com garantia que analises sejam feitas de maneira correta. rodada de indicadores podem entrar em detalhes. 4.3e podemos corrigir essa informação.. 1 mesmo indicador não terá as 2 flags acionadas... o que pode acontecer é uma mesma atividade abastecer um indicador de tipo restrito e tb um outro indicador que usa area direta ou indireta" |
| L15 | Impedir no cadastro mais de um modo de área? Direto e indireto juntos? Diferença entre eles? Onde entra no roadmap? | "pode incluir no roadmap uma forma que um indicador seja cadastrado para apenas um dos tipos de area". "não ao mesmo tempo, como acima, devera respeitar o cadastro para apenas um dos tipos". Diferença: "em aberto para a rodada". Roadmap: "a" (comentário na #67) |
| L16 | *Percentual (4.4). O código usa `realizado ÷ meta` e ignora a base. Regra de planos: IEB conta linhas; financiador usa o score do último plano.* O percentual muda na fase? Aviso? A regra de planos se unifica? | "4.4a necessário contabilizar a linha de base nos calculos, para medir avanço real do projeto (projeto atual linha de base é 0, isso não terá influencia, mas precisamos que essa questão seja levada em conta, 4.4b sim, 4.4c espera a rodada". *A 4.4b foi revista na L18.* |
| L17 | *O realizado do código conta só as entregas novas.* A meta é total a atingir ou acréscimo? A fórmula vale como provisória? Meta igual ou menor que a base? | "4.4d total a atingir, mas pode veriar em indicadores qualitativos. 4.4e sim. 4.4f esses casos não devem acontecer, deixar para rodada de indicadores". Divisão por zero: "mostrar 0% ok" |
| L18 | *Com a base no cálculo, o motivo do aviso da 4.4b deixou de existir. O Danida também calcula um percentual agregado por tipo.* Aviso? Agregado? | "nao sei se precisamos de aviso, o aviso só vale caso não seja viável implementar esse calculo. 2 - a, na rodada revisar todos" (agregado `Σ realizado ÷ (Σ meta − Σ base)` nos aditivos) |
| L19 | *K9 (DEC-38, em aberto): meta sem início conta desde o início do projeto, com o fim limitado ao prazo.* Qual o fim do período? O registro depois do prazo conta? Vale para metas com `data_inicio`? | "a para fins de monitoramento, mas ainda entram registros dentro da vigencia do projeto que poderão ter o aviso de entrada depois da meta". DEC-38: "idem 1". Registro depois do prazo: "ii" (entra no realizado, com aviso). Limite = fim da vigência: "sim". Metas com `data_inicio`: "a" (mesma regra). K9: "K9 sai do em aberto" |

## Rodada 3 — política de e-mail no plano da #63

| # | Tema | Resposta do gestor |
|---|---|---|
| L20 | *O plano da #63 manda PDF restrito ao e-mail digitado. A política de 16/11 (K2, K3) manda só aviso com link, sem anexo. Hoje o `MONITORING_EMAIL`, quando preenchido, recebe o PDF completo.* A política vale? `MONITORING_EMAIL`? Endereços coincidentes? | "5a sim, 5c sim". `MONITORING_EMAIL`: "5b-1 recebe só aviso, 5b-2 tenho acesso, atualmente nao esta sendo usado" |

## Rodada 4 — encaminhamento

| # | Tema | Resposta do gestor |
|---|---|---|
| L21 | *Os planos da #60 e da #63 (17/11) aguardam revisão. Os dois foram feitos antes das respostas L10 a L20.* Revisar já ou pedir que sejam refeitos? | "2" (o planejador refaz os planos com estas respostas; depois, revisão). Perguntas P1, P2 e P6 a P9 do plano da #63: "abertas" |
| L22 | Onde entram os complementos? Que decisão recebe a vigência? Conflito do `.gitignore`? Fluxo e envio? Issue do ciclo de validação? | "7a no #64, 7b DEC-19". `.gitignore`: "1, versão do transistir". "7d-1 fluxo normal, 7d-2 opção 1, 7d-3 eu, 7d-4 depois"; envio: "vc envia, ordem ok" |
| L23 | *A DEC-48 manda perguntas com a recomendação do assistente, escritas para que "sim" aceite.* Formato das rodadas | No início da rodada: "nao tome decisões ou inferencias, me pergunte sempre que necessario"; "quero contexto em cada uma das perguntas para que eu possa reponder. me guie uma por ua". Sobre a DEC-48, primeiro: "1 sim, 2 recomendação só quando eu pedir". Depois, ao ver as opções de registro: "pode manter as recomendacoes, eu avalio se uso ou nao", e, entre manter a DEC-48 como está ou complementá-la: "i". **Prevalece a última:** a DEC-48 fica como está. *Nesta rodada, as perguntas vieram sem recomendação.* |
| L24 | *O item 7 do §9 das convenções diz "PR pequeno por rodada, contra `develop` do fork", a mesma ambiguidade apontada na L7.* Especificar o repositório? | "passa a especificar, sempre quanto mais claro melhor" |
| L25 | *A #65 deixa em aberto: arquivos-ponte (`CLAUDE.md`, `.github/copilot-instructions.md`, `.cursorrules`) que só apontam para o `AGENTS.md`, ou arquivo único e cada pessoa configura o seu agente.* Criar os arquivos-ponte? | "2 sim" |

## Decisões complementadas

- [DEC-31](../decisoes/DEC-31-fluxo-repositorios.md) — L1 a L3, L6 a L9.
- [DEC-16](../decisoes/DEC-16-territorios-hectares-e-tipos-de-area.md) — L12 a L15.
- [DEC-18](../decisoes/DEC-18-percentual-entre-base-e-meta.md) — L16 a L18.
- [DEC-19](../decisoes/DEC-19-periodo-do-projeto-e-data-do-fato.md) e [DEC-38](../decisoes/DEC-38-periodo-de-reporte-e-copia.md) — L10, L19.
- [CONVENCOES §9](../CONVENCOES.md#9-rodada-de-elaboração), item 7 — L24.
- Confirmadas sem mudança: E3 / DEC-29 (L10), DEC-39 (L11), DEC-5 (L12), política de e-mail da #63 (L20), DEC-48 (L23).
