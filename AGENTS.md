# AGENTS.md — terralab-ieb

Guia de operação para agentes de IA (Claude Code, Copilot, Codex, Hermes, modelos locais) e humanos neste repositório.

## Regras gerais do projeto

- **Nenhum arquivo de código pode passar de 400 linhas.** Arquivos grandes devem ser divididos em submódulos + fachada com reexports (PRÉ-REQUISITO para qualquer feature em arquivo grande).
- **NUNCA push/merge direto em `main`.** `main` é protegida — mudanças entram apenas via PR revisado e mergeado pelo usuário após testes locais.
- **TDD obrigatório:** testes novos acompanham qualquer feature/fix. Rodar testes com:
  `docker exec -w /app/src terralab-ieb-django-1 python manage.py test ieb.tests --noinput`
- **Verificador da base de conhecimento** (PRs que tocam `docs/`, `.github/skills/` ou `ferramentas/`):
  `python3 ferramentas/verificar_conhecimento.py --indice` e `python3 -m unittest discover -s ferramentas/tests -t .`
- **Container:** projeto roda via Docker Compose (sem bind mount). Sync de código:
  `tar --exclude=__pycache__ -cf - src docker/scripts | docker cp - terralab-ieb-django-1:/app/`
  No macOS, o tar precisa deixar de fora os atributos estendidos, que fazem o `docker cp` falhar (`lsetxattr com.apple.macl`):
  `COPYFILE_DISABLE=1 tar --no-xattrs --no-mac-metadata --exclude=__pycache__ -cf - src docker/scripts | docker cp - terralab-ieb-django-1:/app/`
  O `docker/scripts` vai junto porque os testes do P0/P1 leem os scripts de lá. Após sync: limpar `__pycache__` e restart do container.
- **Verificar no repo real, nunca assumir.** Estado real > suposição. Diagnóstico direto no servidor quando aplicável.
- Não deixar dead code. "Não precisa manter X" = remover completamente.
- **Conhecimento do domínio:** em trabalho de indicadores, apuração, formulários de registro, dashboards ou monitoramento, carregar primeiro a skill `.github/skills/gestao-indicadores/SKILL.md` e o índice `docs/conhecimento/INDEX.md`, e citar decisões por ID (`DEC-NN`). Decisão nova ou alterada vai para `docs/conhecimento/decisoes/`. Em clientes sem suporte a skills (ex.: Ollama), fornecer os dois arquivos como contexto.

## Fluxo de trabalho (WORKFLOW OBRIGATÓRIO)

Todo trabalho de feature/fix segue este pipeline. **Nunca pule etapas.**

### Etapa 1 — Issue
1. Criar issue no GitHub em `transistir/terralab-ieb` descrevendo o problema/recurso, com contexto e critérios de aceite.
2. **Entregar a issue ao usuário para revisão** antes de qualquer planejamento. Só prosseguir após o usuário confirmar.

### Etapa 2 — Plano
1. **Um agente independente (sem contexto da sessão) cria o plano** de implementação (tarefas bite-sized, arquivos afetados, mudanças necessárias). O plano é rascunhado localmente, sem commit.
2. **Claude revisa o plano** e retorna ao usuário o **comportamento esperado depois do plano implementado** (o que muda na prática, de forma clara).
3. **Usuário aprova o plano** antes de qualquer código. Sem aprovação explícita = zero código.
4. O plano aprovado é publicado como comentário na issue e o rascunho local é apagado (DEC-30).

### Etapa 3 — Desenvolvimento (branch feature)
1. Todo desenvolvimento acontece em **branch de feature** criada a partir de `develop`.
2. **Claude desenvolve** (ou delega o desenvolvimento).
3. **Um agente independente (sem contexto da sessão) revisa** o código produzido.

### Etapa 4 — Pull Request contra `develop`
1. **Todos os PRs de trabalho são abertos contra `epassarojr:develop`** (o fork de desenvolvimento) — nunca contra `main`. A issue é citada sempre por extenso, `transistir/terralab-ieb#N`, inclusive em "Closes".
2. Os PRs são revisados pelos **bots no GitHub** (ex.: Greptile).
3. O usuário roda **testes locais** e, se passar, **libera o merge**.
4. `develop` acumula as features; quando o usuário decidir, `develop` é promovida a `main` por PR revisado.

### Etapa 5 — Promoção (somente quando o usuário decidir)
- Fluxo entre repositórios (DEC-31): `epassarojr/terralab-ieb` (desenvolvimento) → `transistir/terralab-ieb` (equipe, issues e planos) → `iieb/terralab-ieb` (consolidado), sempre por PR revisado.
- PR de `develop` → `main`, revisado e mergeado pelo usuário.

## Papéis dos agentes

| Agente | Papel |
|--------|-------|
| Agente independente (sem contexto da sessão) | Cria planos; revisa código desenvolvido |
| Claude | Revisa planos (e reporta comportamento esperado); desenvolve código |
| Bots GitHub (Greptile) | Revisam PRs abertos contra `develop` |
| Usuário | Aprova issue/plano, testa localmente, libera merge |

## Política de branches

- `main` — produção. Protegida. Nada de push direto.
- `develop` — branch de integração. Alvo de todos os PRs de feature.
- `feature/<nome>` — branch de trabalho, criada a partir de `develop`, mergeada via PR revisado.

## Convenções de commit
- Commits em PT-BR, mensagens curtas e descritivas.
- Preferência de prefixo: `feat(ieb):`, `fix(ieb):`, `refactor(ieb):`, `test(ieb):`, `cleanup:`.
