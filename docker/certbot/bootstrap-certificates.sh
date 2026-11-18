#!/bin/sh
set -eu

TLS_DEV_MODE="${TLS_DEV_MODE:-false}"
if [ "$TLS_DEV_MODE" = "True" ] || [ "$TLS_DEV_MODE" = "true" ] || [ "$TLS_DEV_MODE" = "1" ]; then
    exit 0
fi

: "${DOMAIN:?DOMAIN is required when TLS_DEV_MODE=false}"
: "${LETSENCRYPT_EMAIL:?LETSENCRYPT_EMAIL is required when TLS_DEV_MODE=false}"

CERT_DIR="/etc/letsencrypt/live/${DOMAIN}"
if [ ! -f "${CERT_DIR}/fullchain.pem" ] || [ ! -f "${CERT_DIR}/privkey.pem" ]; then
    certbot certonly --webroot -w /var/www/certbot \
        -d "${DOMAIN}" \
        --email "${LETSENCRYPT_EMAIL}" \
        --agree-tos --no-eff-email --non-interactive
fi

HEARTBEAT_STARTED=/tmp/certbot-renew-loop-started
HEARTBEAT_SUCCESS=/tmp/certbot-renew-loop-last-success
HEARTBEAT_FAILURE=/tmp/certbot-renew-loop-last-failure
HEARTBEAT_ERROR=/tmp/certbot-renew-loop-last-error

date +%s > "$HEARTBEAT_STARTED"

while :; do
    if ERRO=$(certbot renew --webroot -w /var/www/certbot --quiet \
        --no-random-sleep-on-renew \
        --deploy-hook /usr/local/bin/reload-nginx.sh 2>&1 1>/dev/null); then
        date +%s > "$HEARTBEAT_SUCCESS"
    else
        date +%s > "$HEARTBEAT_FAILURE"
        echo "$ERRO" | tail -c 500 > "$HEARTBEAT_ERROR"
        echo "certbot renew falhou: $ERRO" >&2
    fi
    sleep 12h & wait $!
done
