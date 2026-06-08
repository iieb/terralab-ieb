# F4 — Smoke test local dos formulários críticos

Data: 2026-06-08
Ambiente: Docker Compose local, Django 4.2, PostgreSQL/PostGIS

## Setup executado

- [x] `docker compose up -d --build django celery celery-beat`
- [x] `docker compose exec django python src/manage.py setup_dados_dev_danida --json /app/data/danida/atividades.json`
- [x] `docker compose exec django python src/manage.py test ieb.tests.SetupDadosDevDanidaCommandTest`
- [x] `docker compose exec django python src/manage.py test ieb.tests.AtividadeRegistroV2SmokeDataTest.test_formulario_v2_abre_e_renderiza_projeto ieb.tests.AtividadeRegistroV2SmokeDataTest.test_endpoints_ajax_retornam_dados_minimos_do_formulario_v2`
- [x] `docker compose exec django python src/manage.py test ieb.tests.AtividadeRegistroV2SmokeDataTest.test_post_invalido_v2_preserva_campos_basicos_e_nao_cria_registro`
- [x] `docker compose exec django python src/manage.py test ieb` — 8 testes OK
- [x] `docker compose exec django python src/manage.py check` — sem issues
- [x] `curl -I http://localhost/ieb/` — 302 para `/accounts/login/?next=/ieb/`
- [x] `curl -I http://localhost/static/ieb/css/estilo.css` — 200 OK

## Evidências automatizadas

- [x] Seed idempotente passou: cria 7 componentes, 20 atividades, 46 subatividades, 14 indicadores Danida e 3 metas mínimas.
- [x] GET formulário v2 renderiza projeto `Dinamarca` e URLs dos endpoints AJAX.
- [x] Endpoints AJAX de componente/atividade/equipe/indicadores retornam dados mínimos.
- [x] POST inválido preserva descrição preenchida, mostra erro de data final anterior à inicial e não cria `AtividadeRegistro`.

## Smoke manual

- [ ] Login acessível
- [ ] `/ieb/` abre após autenticação
- [ ] Card “Formulário Danida v2” abre
- [ ] Formulário mostra Projeto Dinamarca
- [ ] Formulário carrega Componentes/Atividades via AJAX
- [ ] Formulário carrega Equipe do projeto via AJAX
- [ ] Formulário carrega Indicadores via AJAX após seleção de atividade
- [ ] Erro de data final anterior à inicial aparece na tela

## Bloqueios encontrados

Nenhum bloqueio técnico automatizado até o momento.

## Observações

- O Docker Compose atual não usa bind mount do código. Depois de alterar arquivos Python, é necessário rebuildar os serviços (`docker compose up -d --build ...`) antes de rodar testes no container.
- O arquivo real de atividades é dado interno da organização, fica ignorado pelo Git em `data/danida/atividades.json` e deve ser passado ao comando com `--json /app/data/danida/atividades.json` depois do rebuild.
