# Runbook: renovação de certificado TLS

## Contexto

O certificado TLS de `terra.iieb.org.br` é emitido pelo container `certbot`,
que roda em loop verificando a cada 12h se o certificado está a ~30 dias do
vencimento e renovando automaticamente quando necessário.

Incidente #55: o certificado expirou em 10/set/2026 porque o loop de renovação
do container `certbot` estava inativo (bootstrap havia saído silenciosamente
por falta de `LETSENCRYPT_EMAIL` no `.env` — validação adicionada no deploy
desde então). Este runbook documenta como validar manualmente que a renovação
está funcionando, sem depender só do loop automático.

## Validação manual end-to-end

Procedimento repetível, com timeout operacional de 15 minutos:

```sh
ssh -o BatchMode=yes geonode@terra.iieb.org.br
cd /opt/terralab-ieb

# confirma que os containers relevantes estão de pé
docker compose -f docker-compose.yml -f docker-compose.https.yml ps certbot nginx

# dry-run de renovação, com timeout operacional
timeout 900 docker exec terralab-ieb-certbot-1 certbot renew \
  --dry-run \
  --webroot -w /var/www/certbot \
  --no-random-sleep-on-renew
```

**Importante:** o `--no-random-sleep-on-renew` é essencial. Por padrão o
certbot dorme um intervalo aleatório de até 8 minutos antes de renovar (para
distribuir carga no servidor da Let's Encrypt), o que pode ultrapassar
timeouts curtos usados em execuções manuais — provável causa do
"travamento" observado em tentativas anteriores com timeout de 180s. Sem essa
flag, um timeout de 900s pode não ser suficiente para cobrir a espera
aleatória mais o tempo real de renovação.

## Diagnóstico se travar ou falhar

1. Logs dos containers envolvidos:
   ```sh
   docker logs terralab-ieb-certbot-1
   docker logs terralab-ieb-nginx-1
   ```
2. Confirmar que o desafio HTTP-01 está acessível na porta 80:
   ```sh
   curl -I http://terra.iieb.org.br/.well-known/acme-challenge/
   ```
3. Verificar variáveis do `.env` do servidor (**nunca imprimir valores de
   senha/segredo** — só confirmar presença/formato das chaves relevantes):
   ```sh
   grep -E '^(TLS_DEV_MODE|DOMAIN|LETSENCRYPT_EMAIL)=' .env
   ```
   Esperado: `TLS_DEV_MODE=false`, `DOMAIN=terra.iieb.org.br` e
   `LETSENCRYPT_EMAIL` preenchido com um e-mail válido.

## Checagem manual de expiração

Para verificar a data de expiração do certificado atualmente servido, sem
precisar acessar o servidor:

```sh
echo | openssl s_client -connect terra.iieb.org.br:443 -servername terra.iieb.org.br 2>/dev/null \
  | openssl x509 -noout -enddate
```

O mesmo cheque está automatizado em `scripts/check_tls_expiry.py` (usado pelo workflow
diário `monitoramento-tls.yml`). Exit codes do script:

| Código | Significado |
|--------|-------------|
| 0 | OK (acima do maior limiar, padrão 30 dias) |
| 10 | ALERTA no limiar menos crítico (padrão: <=30 dias) |
| 14 | ALERTA em limiar intermediário (padrão: <=14 dias) |
| 20 | CRITICO no limiar mais restritivo (padrão: <=7 dias) |
| 30 | VENCIDO ou erro de leitura do certificado |

Premissa: o parsing da data usa a saída do `openssl` em inglês/locale C (padrão em
runners GitHub Actions e servidores Linux). Em ambiente com outro locale, exporte
`LC_ALL=C` antes de rodar o script.

## Segurança

- Nunca exibir o conteúdo completo do `.env`, chaves privadas ou tokens em
  logs, screenshots ou mensagens compartilhadas.
- Ao depurar, prefira comandos que confirmem presença/formato de uma
  variável (`grep -E '^CHAVE='`) em vez de imprimir seu valor.
