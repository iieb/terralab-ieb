"""
Importa/atualiza Terras Indígenas (TIs) a partir de um GeoJSON no padrão FUNAI,
incluindo a geometria (MultiPolygon).

Colunas esperadas no GeoJSON (padrão shapefile FUNAI + colunas customizadas):
    terrai_nom -> nome
    superficie -> area
    fase_ti    -> fase
    etnia_nome -> etnia
    municipio_ -> municipio
    uf_sigla   -> uf
    modalidade -> modalidade
    regiao     -> regiao (coluna extra, não faz parte do shapefile oficial)

Uso:
    docker compose exec django python manage.py import_tis_geojson tis.geojson
    docker compose exec django python manage.py import_tis_geojson tis.geojson --dry-run
"""
from django.contrib.gis.gdal import DataSource
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ieb.models_movimento import TIs

CAMPO_MAP = {
    'nome': 'terrai_nom',
    'area': 'superficie',
    'fase': 'fase_ti',
    'etnia': 'etnia_nome',
    'municipio': 'municipio_',
    'uf': 'uf_sigla',
    'modalidade': 'modalidade',
    'regiao': 'regiao',
}


class Command(BaseCommand):
    help = 'Importa/atualiza TIs (com geometria) a partir de um GeoJSON no padrão FUNAI'

    def add_arguments(self, parser):
        parser.add_argument('input', help='Caminho do arquivo GeoJSON de entrada')
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Simula a importação sem salvar no banco',
        )

    def handle(self, *args, **options):
        input_path = options['input']
        dry_run = options['dry_run']

        try:
            ds = DataSource(input_path)
        except Exception as e:
            raise CommandError(f'Não foi possível abrir o GeoJSON: {e}')

        layer = ds[0]

        criados = 0
        atualizados = 0
        erros = 0

        with transaction.atomic():
            for i, feature in enumerate(layer, 1):
                try:
                    valores = {
                        campo: feature.get(coluna)
                        for campo, coluna in CAMPO_MAP.items()
                    }
                    nome = valores.pop('nome')
                    if not nome:
                        raise ValueError(f"coluna '{CAMPO_MAP['nome']}' vazia")

                    geom = feature.geom.geos
                    if isinstance(geom, Polygon):
                        geom = MultiPolygon(geom)
                    valores['geom'] = geom
                except Exception as e:
                    self.stderr.write(f'[{i}] erro ao ler feature: {e}')
                    erros += 1
                    continue

                if dry_run:
                    existente = TIs.objects.filter(nome=nome).exists()
                    self.stdout.write(f"[{i}] {'existente' if existente else 'novo'}: {nome}")
                    continue

                try:
                    with transaction.atomic():
                        obj, created = TIs.objects.update_or_create(nome=nome, defaults=valores)
                    if created:
                        criados += 1
                    else:
                        atualizados += 1
                except Exception as e:
                    self.stderr.write(f'[{i}] erro ao salvar "{nome}": {e}')
                    erros += 1

            if dry_run:
                transaction.set_rollback(True)

        if erros:
            self.stderr.write(self.style.ERROR(f'Total de erros ao processar features: {erros}'))
        if dry_run:
            self.stdout.write(self.style.WARNING('Dry-run: nenhuma alteração salva.'))
        else:
            self.stdout.write(self.style.SUCCESS(
                f'Concluído — criados: {criados}, atualizados: {atualizados}, erros: {erros}'
            ))
