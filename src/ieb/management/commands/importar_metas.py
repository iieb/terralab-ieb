"""
Importa registros de Meta a partir de um JSON gerado pelo comando exportar_metas.

Uso:
    docker compose exec django python manage.py importar_metas metas_export.json
    docker compose exec django python manage.py importar_metas metas_export.json --dry-run
    docker compose exec django python manage.py importar_metas metas_export.json --atualizar
"""
import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ieb.models import Atividade, Indicador, Meta


class Command(BaseCommand):
    help = 'Importa registros de Meta a partir de JSON gerado pelo exportar_metas'

    def add_arguments(self, parser):
        parser.add_argument('input', help='Caminho do arquivo JSON de entrada')
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Simula a importação sem salvar no banco',
        )
        parser.add_argument(
            '--atualizar', action='store_true',
            help='Atualiza registros existentes (padrão: pula duplicatas)',
        )

    def handle(self, *args, **options):
        input_path = options['input']
        dry_run = options['dry_run']
        atualizar = options['atualizar']

        try:
            with open(input_path, encoding='utf-8') as f:
                registros = json.load(f)
        except FileNotFoundError:
            raise CommandError(f'Arquivo não encontrado: {input_path}')
        except json.JSONDecodeError as e:
            raise CommandError(f'JSON inválido: {e}')

        criados = 0
        atualizados = 0
        pulados = 0
        erros = 0

        with transaction.atomic():
            for i, r in enumerate(registros, 1):
                try:
                    atividade = Atividade.objects.get(
                        codigo=r['atividade_codigo'],
                        componente__codigo=r['componente_codigo'],
                        componente__projeto__nome_fant=r['projeto_nome_fant'],
                    )
                except Atividade.DoesNotExist:
                    self.stderr.write(
                        f'[{i}] Atividade não encontrada: '
                        f'{r["projeto_nome_fant"]} / {r["componente_codigo"]} / {r["atividade_codigo"]}'
                    )
                    erros += 1
                    continue
                except Atividade.MultipleObjectsReturned:
                    raise CommandError(
                        f'[{i}] Atividade duplicada para: '
                        f'{r["projeto_nome_fant"]} / {r["componente_codigo"]} / {r["atividade_codigo"]}'
                    )

                try:
                    indicador = Indicador.objects.get(codigo=r['indicador_codigo'])
                except Indicador.DoesNotExist:
                    self.stderr.write(
                        f'[{i}] Indicador não encontrado: {r["indicador_codigo"]}'
                    )
                    erros += 1
                    continue
                except Indicador.MultipleObjectsReturned:
                    raise CommandError(
                        f'[{i}] Indicador duplicado: {r["indicador_codigo"]}'
                    )

                lookup = dict(
                    atividade=atividade,
                    indicador=indicador,
                    data=r['data'],
                    data_inicio=r['data_inicio'],
                )
                defaults = dict(
                    base=r['base'],
                    meta=r['meta'],
                )

                if dry_run:
                    exists = Meta.objects.filter(**lookup).exists()
                    if exists:
                        self.stdout.write(f'[{i}] existente: {atividade.codigo} / {indicador.codigo}')
                    else:
                        self.stdout.write(f'[{i}] novo: {atividade.codigo} / {indicador.codigo}')
                    continue

                if atualizar:
                    obj, created = Meta.objects.update_or_create(defaults=defaults, **lookup)
                    if created:
                        criados += 1
                    else:
                        atualizados += 1
                else:
                    if Meta.objects.filter(**lookup).exists():
                        pulados += 1
                    else:
                        Meta.objects.create(**lookup, **defaults)
                        criados += 1

            if dry_run:
                transaction.set_rollback(True)

        if dry_run:
            self.stdout.write(self.style.WARNING('Dry-run: nenhuma alteração salva.'))
        else:
            self.stdout.write(self.style.SUCCESS(
                f'Concluído — criados: {criados}, atualizados: {atualizados}, '
                f'pulados: {pulados}, erros: {erros}'
            ))
