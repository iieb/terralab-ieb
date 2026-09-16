# AGENTS.md — terralab-ieb

Guia de operação para agentes de IA (Codex, Claude Code, Hermes) e humanos neste repositório.

## Regras gerais do projeto

- **Nenhum arquivo de código pode passar de 400 linhas.** Arquivos grandes devem ser divididos em submódulos + fachada com reexports (PRÉ-REQUISITO para qualquer feature em arquivo grande).
- **NUNCA push/merge direto em `main`.** `main` é protegida — mudanças entram apenas via PR revisado e mergeado pelo usuário após testes locais.
- **TDD obrigatório:** testes novos acompanham qualquer feature/fix. Rodar testes com:
  `docker exec -w /app/src python manage.py test ieb.tests --noinput`
- **Container:** projeto roda via Docker Compose (sem bind mount). Sync de código:
  `docker cp src/ terralab-ieb-django-1:/app/` (usar `tar --exclude=__pycache__` se o Nextcloud bloquear).
  Após sync: limpar `__pycache__` e restart do container.
- **Verificar no repo real, nunca assumir.** Estado real > suposição. Diagnóstico direto no servidor quando aplicável.
- Não deixar dead code. "Não precisa manter X" = remover completamente.

## Fluxo de trabalho (WORKFLOW OBRIGATÓRIO)

Todo trabalho de feature/fix segue este pipeline. **Nunca pule etapas.**

### Etapa 1 — Issue
1. Criar issue no GitHub (transistir/terralab-ieb) descrevendo o problema/recurso, com contexto e critérios de aceite.
2. **Entregar a issue ao usuário para revisão** antes de qualquer planejamento. Só prosseguir após o usuário confirmar.

### Etapa 2 — Plano
1. **Codex cria o plano** de implementação (tarefas bite-sized, arquivos afetados, mudanças necessárias).
2. **Claude revisa o plano** e retorna ao usuário o **comportamento esperado depois do plano implementado** (o que muda na prática, de forma clara).
3. **Usuário aprova o plano** antes de qualquer código. Sem aprovação explícita = zero código.

### Etapa 3 — Desenvolvimento (branch feature)
1. Todo desenvolvimento acontece em **branch de feature** criada a partir de `develop`.
2. **Claude desenvolve** (ou delega o desenvolvimento).
3. **Codex revisa** o código produzido.

### Etapa 4 — Pull Request contra `develop`
1. **Todos os PRs são abertos contra a branch `develop`** — nunca contra `main`.
2. Os PRs são revisados pelos **bots no GitHub** (ex.: Greptile).
3. O usuário roda **testes locais** e, se passar, **libera o merge**.
4. `develop` acumula as features; quando o usuário decidir, `develop` é promovida a `main` por PR revisado.

### Etapa 5 — Promoção para `main` (somente quando o usuário decidir)
- PR de `develop` → `main`, revisado e mergeado pelo usuário.

## Papéis dos agentes

| Agente | Papel |
|--------|-------|
| Codex | Cria planos; revisa código desenvolvido |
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
