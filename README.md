# terralab-ieb

Sistema de gestão e monitoramento de atividades com comunidades indígenas —
app Django + Wagtail, desacoplado do GeoNode.

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Django 4.2 (Python 3.10) |
| CMS | Wagtail 6.x |
| Banco | PostgreSQL 15 + PostGIS 3.3 |
| Tasks | Celery + RabbitMQ |
| Servidor | uWSGI + Nginx |
| Infra | Docker Compose (6 serviços) |

## Serviços Docker

| Serviço | Imagem | Porta |
|---|---|---|
| django | build local | 8000 (interno) |
| celery | build local | — |
| celery-beat | build local | — |
| db | postgis/postgis:15-3.3 | 5432 (interno) |
| rabbitmq | rabbitmq:3-alpine | 5672 (interno) |
| nginx | nginx:alpine | 80 |

## Subir o ambiente

```bash
# 1. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env: SECRET_KEY, POSTGRES_PASSWORD, WAGTAILADMIN_BASE_URL, EMAIL_*

# 2. Build e subir
docker compose build
docker compose up -d

# 3. Migrations (Django + Wagtail + apps)
docker compose exec django python src/manage.py migrate

# 4. Criar grupos de usuário
docker compose exec django python src/manage.py criar_grupos

# 5. Criar superuser
docker compose exec django python src/manage.py createsuperuser

# 6. Configurar homepage no Wagtail Admin
#    http://localhost/cms/ → Settings → Sites
#    Apontar root page para a HomePage criada via migrate
```

## Acessos

| URL | Descrição |
|---|---|
| `http://localhost/` | Homepage (requer login) |
| `http://localhost/cms/` | Wagtail Admin — conteúdo editorial |
| `http://localhost/admin/` | Django Admin — dados operacionais |
| `http://localhost/ieb/` | App IEB — formulários e dashboards |
| `http://localhost/accounts/login/` | Login |

## Comandos úteis

```bash
# Shell Django
docker compose exec django python src/manage.py shell

# Migrations
docker compose exec django python src/manage.py makemigrations
docker compose exec django python src/manage.py migrate

# Grupos base
docker compose exec django python src/manage.py criar_grupos

# Indicadores DANIDA
docker compose exec django python src/manage.py criar_indicadores_danida

# Verificar configuração
docker compose exec django python src/manage.py check

# Coletar estáticos
docker compose exec django python src/manage.py collectstatic --no-input

# Logs
docker compose logs -f django
```

## Estrutura

```
src/
  ieb_project/      # configuração do projeto (settings, urls, wsgi, celery)
  ieb/              # app principal: models (63), views, forms, templates, static
  home/             # app Wagtail: homepage editável (StreamField)
  cms/              # app Wagtail: conteúdo editorial (PecaComunicacao)
  manage.py
plans/              # documentação de decisões arquiteturais
```

## Apps principais

### `ieb` — dados operacionais
- 63 modelos: projetos, componentes, atividades, metas, indicadores,
  resultados satélite, territórios indígenas, políticas públicas
- Formulário multi-step com indicadores dinâmicos (`/ieb/atividade_registro/v2/`)
- Dashboards de monitoramento (registros, metas, DANIDA)
- Exportação PDF com `xhtml2pdf`

### `home` — homepage Wagtail
- `HomePage(Page)` com `StreamField` de cards e links
- Editável sem deploy via Wagtail Admin
- Auth guard: redireciona para login se não autenticado
- CSS nativo com paleta IEB (sem Bootstrap/Tailwind)

### `cms` — conteúdo editorial
- `PecaComunicacao`: snippets com rich text, imagens, documentos, vídeo
- `DraftStateMixin` (draft/publicado) + `RevisionMixin` (versionamento)
- `AtividadeRegistro` como Snippet: edição narrativa no Wagtail Admin

## Grupos de usuário

| Grupo | Perfil |
|---|---|
| `tecnico_campo` | Preenche formulários de campo |
| `coordenador` | Edita narrativas, acessa dashboards |
| `financiador_danida` | Acesso read-only ao painel DANIDA |
| `gestor` | Acesso total |

> Permissões granulares a configurar via issue #26.

## Decisões arquiteturais

Ver `plans/` para análises completas:
- `analise_arquitetural_geonode_wagtail_v1.md` — análise pré-desacoplamento
- `wagtail_scaffolding_v2.md` — plano e registro do scaffolding Wagtail

## Origem

Desacoplado de `transistir/terralab_v2` (GeoNode 4.4) em maio/2026.
O app `ieb` foi extraído sem alterações funcionais.
Wagtail adicionado em maio/2026 (branch `wag`) para suportar
homepage editável, peças de comunicação e histórico de versões.
