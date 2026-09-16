#!/usr/bin/env python3
"""Checa a expiração do certificado TLS público de um domínio (porta 443).

Não lê .env, senhas ou tokens: apenas o certificado público servido pelo
domínio e as datas nele contidas. Ver docs/operacao/tls-renovacao.md.
"""
import argparse
import subprocess
import sys
from datetime import datetime, timezone

LIMIARES_PADRAO = [30, 14, 7]


# exit codes por posição de tier (do menos ao mais restritivo); o último
# tier é sempre CRITICO com exit 20, independente de quantos tiers existam.
_EXIT_CODES_POR_TIER = [10, 14, 20]


def classificar(dias_restantes, limiares):
    """Classifica dias_restantes segundo os limiares (do menos ao mais crítico).

    Retorna (status, exit_code). Função pura, sem rede — testável isolada.
    """
    if dias_restantes is None:
        return "ERRO", 30
    if dias_restantes < 0:
        return "VENCIDO", 30

    limiares_ordenados = sorted(set(limiares), reverse=True)
    maior = limiares_ordenados[0]

    if dias_restantes > maior:
        return "OK", 0

    # tier mais restritivo atingido (o menor limiar cuja condição dias<=limiar vale)
    tier_idx = 0
    for i, limiar in enumerate(limiares_ordenados):
        if dias_restantes <= limiar:
            tier_idx = i

    limiar_atingido = limiares_ordenados[tier_idx]
    codigo = _EXIT_CODES_POR_TIER[min(tier_idx, len(_EXIT_CODES_POR_TIER) - 1)]

    if tier_idx == len(limiares_ordenados) - 1:
        return f"CRITICO_{limiar_atingido}", 20
    return f"ALERTA_{limiar_atingido}", codigo


def obter_not_after(domain, port, timeout):
    """Retorna a data notAfter (UTC, aware) do cert público, ou None se falhar."""
    try:
        comando = [
            "openssl", "s_client",
            "-connect", f"{domain}:{port}",
            "-servername", domain,
        ]
        conexao = subprocess.run(
            comando,
            input=b"",
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
        parse = subprocess.run(
            ["openssl", "x509", "-noout", "-enddate"],
            input=conexao.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
        saida = parse.stdout.decode().strip()
        # formato: "notAfter=Sep 10 12:00:00 2026 GMT"
        _, valor = saida.split("=", 1)
        not_after = datetime.strptime(valor.strip(), "%b %d %H:%M:%S %Y %Z")
        return not_after.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def dias_restantes_de(not_after):
    agora = datetime.now(timezone.utc)
    return (not_after - agora).days


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Checa expiração do certificado TLS público de um domínio."
    )
    parser.add_argument("domain")
    parser.add_argument(
        "--warn-days", type=int, nargs="+", default=LIMIARES_PADRAO,
        help="Limiares em dias, do menos ao mais crítico (padrão: 30 14 7).",
    )
    parser.add_argument("--port", type=int, default=443)
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args(argv)

    not_after = obter_not_after(args.domain, args.port, args.timeout)
    dias = dias_restantes_de(not_after) if not_after is not None else None

    status, exit_code = classificar(dias, args.warn_days)
    dias_str = dias if dias is not None else "N/A"
    print(f"{args.domain} dias_restantes={dias_str} status={status}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
