#!/bin/sh
# Checagem somente-leitura do container certbot, executada NO SERVIDOR a
# partir de /opt/terralab-ieb (via SSH pelo workflow de monitoramento).
#
# Não lê nem imprime o conteúdo do .env: só extrai o valor de DOMAIN.
# Ver docs/operacao/tls-renovacao.md.
set -eu

CONTAINER="terralab-ieb-certbot-1"
ENV_FILE=".env"
FALHOU=0

status=$(docker inspect -f '{{.State.Status}}' "$CONTAINER" 2>/dev/null || echo "erro")
if [ "$status" = "running" ]; then
    echo "check=ok componente=status detalhe=running"
else
    echo "check=fail componente=status detalhe=$status"
    FALHOU=1
fi

restarting=$(docker inspect -f '{{.State.Restarting}}' "$CONTAINER" 2>/dev/null || echo "erro")
if [ "$restarting" = "false" ]; then
    echo "check=ok componente=restarting detalhe=false"
else
    echo "check=fail componente=restarting detalhe=$restarting"
    FALHOU=1
fi

# Container sem healthcheck conta como FALHA (não como ok): se um rollback
# trouxer um release anterior sem healthcheck, o loop de renovação pode estar
# morto e este monitor precisa acusar em vez de fechar o alerta existente.
health=$(docker inspect -f '{{.State.Health.Status}}' "$CONTAINER" 2>/dev/null || echo "")
if [ -z "$health" ] || [ "$health" = "<no value>" ]; then
    echo "check=fail componente=healthcheck detalhe=sem_healthcheck"
    FALHOU=1
elif [ "$health" = "healthy" ] || [ "$health" = "starting" ]; then
    # `starting` é o start_period do healthcheck: não é falha.
    echo "check=ok componente=healthcheck detalhe=$health"
else
    echo "check=fail componente=healthcheck detalhe=$health"
    FALHOU=1
fi

DOMAIN=$(grep '^DOMAIN=' "$ENV_FILE" 2>/dev/null | cut -d= -f2)
if [ -z "$DOMAIN" ]; then
    echo "check=fail componente=dominio detalhe=DOMAIN_ausente_no_env"
    FALHOU=1
else
    echo "check=ok componente=dominio detalhe=$DOMAIN"

    if docker exec "$CONTAINER" test -f "/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"; then
        echo "check=ok componente=cert_local detalhe=fullchain_presente"
    else
        echo "check=fail componente=cert_local detalhe=fullchain_ausente"
        FALHOU=1
    fi

    if docker exec "$CONTAINER" certbot certificates --cert-name "$DOMAIN" >/dev/null 2>&1; then
        echo "check=ok componente=certbot_certificates detalhe=execucao_ok"
    else
        echo "check=fail componente=certbot_certificates detalhe=falha_execucao"
        FALHOU=1
    fi
fi

if [ "$FALHOU" -eq 0 ]; then
    exit 0
fi
exit 1
