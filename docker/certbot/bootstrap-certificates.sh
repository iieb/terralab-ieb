#!/bin/sh
set -eu

if [ "${TLS_DEV_MODE:-true}" = "True" ] || [ "${TLS_DEV_MODE:-true}" = "true" ] || [ "${TLS_DEV_MODE:-true}" = "1" ]; then
    exit 0
fi

: "${DOMAIN:?DOMAIN is required when TLS_DEV_MODE=false}"
: "${LETSENCRYPT_EMAIL:?LETSENCRYPT_EMAIL is required when TLS_DEV_MODE=false}"

CERT_DIR="/etc/letsencrypt/live/${DOMAIN}"
if [ -f "${CERT_DIR}/fullchain.pem" ] && [ -f "${CERT_DIR}/privkey.pem" ]; then
    exit 0
fi

certbot certonly --webroot -w /var/www/certbot \
    -d "${DOMAIN}" \
    --email "${LETSENCRYPT_EMAIL}" \
    --agree-tos --no-eff-email --non-interactive
