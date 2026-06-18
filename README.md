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
# Editar .env: SECRET_KEY, DOMAIN, ALLOWED_HOSTS, POSTGRES_PASSWORD, EMAIL_*

# 2. Subir
# O Nginx fica nas portas 80/443; o Django não expõe 8000 para fora.
docker compose up -d --build

# 3. Criar superuser
docker compose exec django python src/manage.py createsuperuser

# 4. Acessar
# Admin: http://localhost/admin/
# Sistema: http://localhost/ieb/
```

## HTTPS em produção

O fluxo simplificado usa uma única variável pública: `TLS_DEV_MODE`.

- `TLS_DEV_MODE=true` → HTTP only, nunca tenta emitir certificado
- `TLS_DEV_MODE=false` → HTTPS, reusa certificado existente ou emite um novo no bootstrap

### O que fica no servidor

- o Nginx continua no container `nginx`
- os certificados ficam no volume Docker `letsencrypt`
- o bootstrap/renewal de certificado roda no container `certbot` e mantém a renovação a cada 12h
- enquanto o certificado ainda não existe, o Nginx sobe em HTTP-only para servir o desafio ACME

### Sequência recomendada para `terra.iieb.org.br`

```bash
cp .env.example .env

# ajustar pelo menos:
# DOMAIN=terra.iieb.org.br
# ALLOWED_HOSTS=terra.iieb.org.br,localhost,127.0.0.1
# CSRF_TRUSTED_ORIGINS=https://terra.iieb.org.br
# LETSENCRYPT_EMAIL=seu-email@iieb.org.br
# TLS_DEV_MODE=false
#
# Para desenvolvimento local, mantenha TLS_DEV_MODE=true.

# dev/local: sobe só o stack HTTP
# docker compose up -d --build

#

# ─── ATUALIZAR O SERVIDOR ────────────────────────────────────────────
#
# Sempre que puxar mudanças do Git (git pull), NUNCA use "docker compose restart".
# O restart mantém imagens antigas e não reexecuta os scripts de entrada do Nginx.
#
# Comando correto:
#
#   git pull
#   docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
#
# Isso:
#   - reconstrói as imagens com o código novo (--build)
#   - recria os containers com as configurações atualizadas
#   - expõe a porta 443 (necessária para HTTPS)
#   - monta os volumes de certificados e o container certbot
#
# Se estiver em HTTP-only (sem override https.yml), use:
#
#   docker compose up -d --build
#
# Mas lembre: TLS_DEV_MODE=true no .env e a porta 443 não fica exposta.
# produção: bootstrap de cert + nginx HTTPS
# docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
```

Esse fluxo faz o Nginx:

- responder em HTTP no `/.well-known/acme-challenge/` para o Let’s Encrypt
- redirecionar o restante do HTTP para HTTPS quando `TLS_DEV_MODE=false`
- servir `/static/` e `/media/`
- repassar `X-Forwarded-Proto=https` para o Django

O Django, por sua vez, deriva `SECURE_SSL_REDIRECT`, cookies seguros e `CSRF_TRUSTED_ORIGINS` do mesmo `TLS_DEV_MODE`.

## Desenvolvimento local IEB sem GeoNode

### Subir ambiente

```bash
# 1. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env: SECRET_KEY, POSTGRES_PASSWORD, EMAIL_*

# 2. Subir serviços
# Use --build quando houver alterações no código, pois o compose não faz bind mount do repo.
# O Nginx fica na porta 80 em dev; no modo TLS, use o override de HTTPS.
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
  nginx/10-generate-nginx-conf.sh
fixtures/        # dados iniciais (se houver)
docker-compose.https.yml  # override para TLS
```

## Origem

Desacoplado de `terralab_v2` (GeoNode 4.4) em maio/2026.
O app `ieb` foi copiado sem alterações funcionais — apenas o import `gis_models` não utilizado foi removido de `models.py`.
