# DEC-31 — Fluxo entre repositórios

- ID: DEC-31
- Tipo: processo
- Status: aprovada
- Data: 2026-11-14
- Aprovada por: Eduardo (gestor)
- Origem: [bloco F](../levantamento/bloco-f-revisao-plano.md) — RP1 e RP2; adendo 1 (https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6875715655)
- Alcance: processo
- Substitui: —
- Substituída por: —
- Relacionadas: DEC-14

## Decisão

O desenvolvimento acontece em `epassarojr/terralab-ieb` (fork; PRs de feature contra `epassarojr:develop`) e em `transistir/terralab-ieb` (desenvolvimento em equipe, issues e planos). O consolidado é `iieb/terralab-ieb`. A promoção a cada nível é decidida pelo gestor. Nos PRs e commits do fork, a issue é citada sempre por extenso, `transistir/terralab-ieb#N`. Sem permissão de escrita no `transistir`, a issue é fechada à mão depois do merge, ou pelo PR de promoção.

## Histórico

- 2026-11-14 — aprovada no adendo 1 ao plano da transistir/terralab-ieb#62.
- 2026-11-18 — complemento (revisão do PR transistir/terralab-ieb#64; origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md)): o `transistir/terralab-ieb` é onde o código é consolidado e tem a integridade verificada antes de ir para o `iieb/terralab-ieb`. As mudanças feitas em `epassarojr/terralab-ieb` chegam ao `transistir/terralab-ieb` por PR, e o tamanho do PR (uma feature ou várias) é decidido caso a caso. Código e PRs de trabalho podem ficar em `epassarojr/terralab-ieb` e em `transistir/terralab-ieb`. Não há fluxo de `transistir/terralab-ieb` para `epassarojr/terralab-ieb`: PRs do `transistir` não são enviados ao `epassarojr`. O `AGENTS.md` é o mesmo nos dois repositórios e não é editado em `epassarojr/terralab-ieb`; mudanças nele são propostas em `transistir/terralab-ieb`. Esta regra vale só para `epassarojr/terralab-ieb`, e não para outros forks.
