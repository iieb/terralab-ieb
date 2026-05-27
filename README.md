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
