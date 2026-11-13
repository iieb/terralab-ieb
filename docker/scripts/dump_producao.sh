#!/usr/bin/env bash
# P0 (Fase 2, issue #60) — passo 1 de 3: gerar dump do banco de produção.
#
# Rodar NO SERVIDOR, dentro da pasta do projeto (ex.: /opt/terralab-ieb).
# Lê POSTGRES_* do .env e usa o serviço `db` do docker compose.
# Gera um arquivo .dump (formato custom do pg_dump) com dados BRUTOS:
# trate-o como dado pessoal até passar por restaurar_anonimizado.sh.
#
# Uso:
#   bash docker/scripts/dump_producao.sh [arquivo_saida]
set -euo pipefail

cd "$(dirname "$0")/../.."
[ -f .env ] || { echo "ERRO: .env não encontrado em $(pwd)" >&2; exit 1; }
set -a; . ./.env; set +a
: "${POSTGRES_DB:?POSTGRES_DB ausente no .env}"
: "${POSTGRES_USER:?POSTGRES_USER ausente no .env}"

COMPOSE="docker compose -f docker-compose.yml"
[ -f docker-compose.https.yml ] && COMPOSE="$COMPOSE -f docker-compose.https.yml"

SAIDA="${1:-terralab_$(date +%Y%m%d_%H%M%S).dump}"

echo ">> pg_dump de ${POSTGRES_DB} para ${SAIDA}"
$COMPOSE exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc --no-owner --no-acl > "$SAIDA"
chmod 600 "$SAIDA"

echo ">> gerado: $(du -h "$SAIDA" | cut -f1) em ${SAIDA}"
echo ">> copie para a máquina local (scp) e apague daqui depois:"
echo "   scp $(whoami)@$(hostname -f 2>/dev/null || hostname):$(pwd)/${SAIDA} ."
echo "   rm ${SAIDA}"
