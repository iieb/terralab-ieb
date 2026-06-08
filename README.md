# terralab-ieb

Sistema de gestão de dados para comunidades indígenas — app Django autônomo, desacoplado do GeoNode.

## Stack

- **Backend:** Django 4.2 (Python 3.10)
- **DB:** PostgreSQL 15 + PostGIS
- **Tasks:** Celery + RabbitMQ
- **Servidor:** uWSGI + Nginx
- **Infra:** Docker Compose (6 serviços)

## Serviços

| Serviço | Imagem |
|---|---|
| django | build local |
| celery | build local |
| celery-beat | build local |
| db | postgis/postgis:15-3.3 |
| rabbitmq | rabbitmq:3-alpine |
| nginx | nginx:alpine |

## Subir o ambiente

```bash
# 1. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env: SECRET_KEY, POSTGRES_PASSWORD, EMAIL_*

# 2. Subir
docker compose up -d

# 3. Criar superuser
docker compose exec django python src/manage.py createsuperuser

# 4. Acessar
# Admin: http://localhost/admin/
# Sistema: http://localhost/ieb/
```

## Desenvolvimento local IEB sem GeoNode

### Subir ambiente

```bash
# 1. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env: SECRET_KEY, POSTGRES_PASSWORD, EMAIL_*

# 2. Subir serviços
# Use --build quando houver alterações no código, pois o compose não faz bind mount do repo.
docker compose up -d --build
```

### Criar dados mínimos Danida/Dinamarca

O arquivo real de atividades Danida é informação interna da organização e não é versionado neste repositório.
Para usar o seed local, mantenha uma cópia local ignorada pelo Git, por exemplo:

```text
data/danida/atividades.json
```

Se o arquivo ainda estiver fora do repo, copie-o antes de rebuildar a imagem:

```bash
mkdir -p data/danida
cp ../atividades.json data/danida/atividades.json
```

Para popular Programa, Financiador, Instituição, Projeto, equipe, componentes, atividades, subatividades, indicadores e metas mínimas:

```bash
docker compose up -d --build django
docker compose exec django python src/manage.py migrate
docker compose exec django python src/manage.py setup_dados_dev_danida --json /app/data/danida/atividades.json
```

O comando é idempotente: pode ser executado mais de uma vez sem duplicar dados criados por ele.

### Verificar formulários críticos

```bash
docker compose exec django python src/manage.py test ieb
docker compose exec django python src/manage.py check
curl -I http://localhost/ieb/
```

Acesse:

```text
http://localhost/ieb/
```

## Comandos úteis

```bash
# Shell Django
docker compose exec django python src/manage.py shell

# Migrations
docker compose exec django python src/manage.py makemigrations ieb
docker compose exec django python src/manage.py migrate

# Verificar configuração
docker compose exec django python src/manage.py check

# Logs
docker compose logs -f django
```

## Estrutura

```
src/
  ieb_project/   # configuração do projeto (settings, urls, wsgi, celery)
  ieb/           # app principal (models, views, forms, templates, static)
  manage.py
docker/
  Dockerfile
  uwsgi.ini
  nginx/nginx.conf
fixtures/        # dados iniciais (se houver)
```

## Origem

Desacoplado de `terralab_v2` (GeoNode 4.4) em maio/2026.
O app `ieb` foi copiado sem alterações funcionais — apenas o import `gis_models` não utilizado foi removido de `models.py`.
