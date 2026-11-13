#!/usr/bin/env bash
# P1 (Fase 2, issue #60) — passo 3 de 3: medir o estado dos dados.
#
# Roda cada consulta de src/ieb/sql/p1_estado_dados.sql (blocos `-- @@ nome`) sobre o
# banco anonimizado e imprime os resultados com cabeçalho. Somente leitura.
#
# Uso:
#   bash docker/scripts/p1_estado_dados.sh > /tmp/p1.txt
set -euo pipefail

cd "$(dirname "$0")/../.."
set -a; . ./.env; set +a
: "${POSTGRES_DB:?}"; : "${POSTGRES_USER:?}"

COMPOSE="docker compose -f docker-compose.yml"
[ -f docker-compose.dev.yml ] && COMPOSE="$COMPOSE -f docker-compose.dev.yml"
ALVO="${POSTGRES_DB}_prod_anon"
SQL=src/ieb/sql/p1_estado_dados.sql

echo "# P1 — estado dos dados ($(date -u +%Y-%m-%dT%H:%MZ), banco ${ALVO})"

# Divide o arquivo nos marcadores `-- @@ nome` e roda bloco a bloco.
awk '
    /^-- @@ / { if (nome != "") { print nome "\t" sql }; nome = $3; sql = ""; next }
    nome != "" { gsub(/\t/, " "); sql = sql $0 "\n" }
    END { if (nome != "") print nome "\t" sql }
' "$SQL" | while IFS=$'\t' read -r nome consulta; do
    echo
    echo "## ${nome}"
    printf '%s' "$consulta" | $COMPOSE exec -T db psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$ALVO"
done
