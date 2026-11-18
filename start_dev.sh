#!/usr/bin/env bash
# ====================================================================
# start_dev.sh — Ambiente de Desenvolvimento terralab-ieb
# ====================================================================
# Uso:   ./start_dev.sh
#        Acessar: http://localhost:8000
# Parar: Ctrl+C  (db continua rodando)
#        ./start_dev.sh --stop  (para tudo, dados preservados)
#        ./start_dev.sh --stop-db  (para tudo + apaga banco)
# ====================================================================
set -euo pipefail
cd "$(dirname "$0")"

COMPOSE="docker compose -f docker-compose.yml -f docker-compose.dev.yml"
PROJECT_ROOT="$(pwd)"

# ── Help ──────────────────────────────────────────────────────────
show_help() {
  grep "^#" "$0" | grep -v "^#!/\|^# =\|^# \|^$" | sed 's/^# //'
  echo ""
  echo "Comandos:"
  echo "  ./start_dev.sh          Inicia ambiente de desenvolvimento"
  echo "  ./start_dev.sh --stop   Para todos os containers"
  echo "  ./start_dev.sh --stop-db  Para tudo + apaga volume do banco"
  echo "  ./start_dev.sh --help   Mostra esta ajuda"
  exit 0
}

[ $# -gt 0 ] && case "$1" in
  --help|-h)    show_help ;;
  --stop)       echo "→ Parando containers..."; $COMPOSE down; exit 0 ;;
  --stop-db)    echo "→ Parando tudo + volume do banco..."; $COMPOSE down -v; exit 0 ;;
  *)            echo "❌ Comando desconhecido: $1"; show_help ;;
esac

# ── Pré-requisitos ────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
  echo "❌ Docker não encontrado. Instale Docker e tente novamente."
  exit 1
fi

if [ ! -f .env ]; then
  echo "❌ Arquivo .env não encontrado."
  echo "   Copie .env.example para .env e configure as variáveis."
  echo "   cp .env.example .env"
  echo "   (Para dev local, só SECRET_KEY é obrigatória.)"
  exit 1
fi

if [ ! -f docker-compose.dev.yml ]; then
  echo "❌ docker-compose.dev.yml não encontrado."
  echo "   Execute este script da raiz do projeto."
  exit 1
fi

# ── Início ────────────────────────────────────────────────────────
echo ""
echo "  🌱  terralab-ieb — Ambiente de Desenvolvimento"
echo "  ─────────────────────────────────────────────"
echo ""

# 1. Dependências (DB + RabbitMQ)
echo "  [1/4] Iniciando PostgreSQL e RabbitMQ..."
$COMPOSE up -d db rabbitmq 2>&1 | grep -v "Network\|Volume" || true

# 2. Aguardar DB
echo "  [2/4] Aguardando PostgreSQL ficar saudável..."
wait_count=0
until $COMPOSE exec -T db pg_isready -U terralab 2>/dev/null; do
  printf "."
  sleep 1
  wait_count=$((wait_count + 1))
  if [ $wait_count -gt 60 ]; then
    echo ""
    echo "  ❌ PostgreSQL não ficou pronto em 60s. Verifique docker logs."
    exit 1
  fi
done
echo "  ✓  Banco pronto!"

# 3. Migrations
echo "  [3/4] Executando migrations..."
$COMPOSE run --rm --build django python src/manage.py migrate --noinput

# 4. Servidor dev
echo "  [4/4] Iniciando servidor Django..."
echo ""
echo "  ─────────────────────────────────────────────────────"
echo "   🚀  http://localhost:8000"
echo "   📝  Ctrl+C para parar (DB continua rodando)"
echo "   🧹  ./start_dev.sh --stop      → para tudo"
echo "   🗑️   ./start_dev.sh --stop-db  → para + apaga banco"
echo "  ─────────────────────────────────────────────────────"
echo ""
exec $COMPOSE up django
