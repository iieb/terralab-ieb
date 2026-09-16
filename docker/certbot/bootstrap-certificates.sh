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

while :; do
    certbot renew --webroot -w /var/www/certbot --quiet --deploy-hook /usr/local/bin/reload-nginx.sh
    sleep 12h & wait $!
done
