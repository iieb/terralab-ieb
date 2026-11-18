#!/bin/sh
# Healthcheck do container certbot: verifica se o loop de renovação (12h,
# ver bootstrap-certificates.sh) ainda está vivo e se o último ciclo não
# falhou. Ver docs/operacao/tls-renovacao.md.
set -eu

STARTED=/tmp/certbot-renew-loop-started
SUCCESS=/tmp/certbot-renew-loop-last-success
FAILURE=/tmp/certbot-renew-loop-last-failure

# janela tolerante para um loop de 12h (evita alerta por ciclo isolado lento)
MAX_IDADE_SEGUNDOS=$((26 * 3600))

mtime_epoch() {
    [ -f "$1" ] || return 1
    stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null
}

MAIS_RECENTE=0
for arquivo in "$STARTED" "$SUCCESS"; do
    epoch=$(mtime_epoch "$arquivo") || continue
    if [ "$epoch" -gt "$MAIS_RECENTE" ]; then
        MAIS_RECENTE=$epoch
    fi
done

if [ "$MAIS_RECENTE" -eq 0 ]; then
    echo "heartbeat ausente: loop de renovação nunca iniciou" >&2
    exit 1
fi

AGORA=$(date +%s)
IDADE=$((AGORA - MAIS_RECENTE))
if [ "$IDADE" -gt "$MAX_IDADE_SEGUNDOS" ]; then
    echo "heartbeat velho demais: ${IDADE}s (limite ${MAX_IDADE_SEGUNDOS}s)" >&2
    exit 1
fi

EPOCH_FALHA=$(mtime_epoch "$FAILURE") || EPOCH_FALHA=0
EPOCH_SUCESSO=$(mtime_epoch "$SUCCESS") || EPOCH_SUCESSO=0
if [ "$EPOCH_FALHA" -gt "$EPOCH_SUCESSO" ]; then
    echo "último ciclo de renovação falhou" >&2
    exit 1
fi

exit 0
