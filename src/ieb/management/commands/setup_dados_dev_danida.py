import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ieb.management.commands.criar_indicadores_danida import INDICADORES_DANIDA
from ieb.models import (
    Atividade,
    Componente,
    Equipe,
    EquipeProjeto,
    Financiador,
    Indicador,
    Instituicao,
    Meta,
    Programa,
    Projeto,
    ProjetoIndicador,
    Subatividade,
)


DEFAULT_JSON = Path(settings.BASE_DIR).parent / 'data' / 'danida' / 'atividades.json'


def _truncar(texto, limite=255):
    texto = texto or ''
    if len(texto) <= limite:
        return texto
    return texto[: limite - 3] + '...'


class Command(BaseCommand):
    help = 'Cria dados mínimos Danida/Dinamarca para desenvolvimento local e smoke tests.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--json',
            default=str(DEFAULT_JSON),
            help=f'Caminho para atividades.json (padrão: {DEFAULT_JSON})',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        json_path = Path(options['json'])
        if not json_path.exists():
            raise CommandError(
                f'Arquivo não encontrado: {json_path}. '
                'Informe --json com o caminho local para o arquivo interno da organização.'
            )

        data = json.loads(json_path.read_text(encoding='utf-8'))
        if not isinstance(data, list):
            raise CommandError('O JSON de atividades deve ter uma lista na raiz.')

        programa, _ = Programa.objects.update_or_create(
            sigla='DANIDA',
            defaults={
                'nome': 'Programa Danida / Dinamarca',
                'descricao': 'Base mínima de desenvolvimento para o projeto Danida/Dinamarca.',
                'ativo': True,
            },
        )
        financiador, _ = Financiador.objects.update_or_create(
            sigla='DANIDA',
            defaults={'nome': 'Danida'},
        )
        instituicao, _ = Instituicao.objects.update_or_create(
            sigla='IEB',
            defaults={'nome': 'Instituto Internacional de Educação do Brasil'},
        )
        projeto, _ = Projeto.objects.update_or_create(
            nome_fant='Dinamarca',
            defaults={'nome': 'Projeto Danida / Dinamarca'},
        )
        projeto.programas.add(programa)
        projeto.financiadores.add(financiador)

        equipe, _ = Equipe.objects.update_or_create(
            cpf='00000000000',
            defaults={
                'nome': 'Usuário de Desenvolvimento IEB',
                'cargo': 'Equipe de desenvolvimento',
                'instituicao': instituicao,
            },
        )
        EquipeProjeto.objects.get_or_create(equipe=equipe, projeto=projeto)

        for comp_data in data:
            componente, _ = Componente.objects.update_or_create(
                projeto=projeto,
                codigo=str(comp_data['cod_componente']),
                defaults={
                    'nome': _truncar(comp_data['componente']),
                    'instituicao': instituicao,
                },
            )
            for ativ_data in comp_data.get('atividades', []):
                atividade, _ = Atividade.objects.update_or_create(
                    componente=componente,
                    codigo=str(ativ_data['cod_atividade']),
                    defaults={
                        'nome': _truncar(ativ_data['atividade']),
                        'descricao': _truncar(ativ_data['atividade']),
                    },
                )
                for sub_data in ativ_data.get('subatividades', []):
                    Subatividade.objects.update_or_create(
                        atividade=atividade,
                        codigo=str(sub_data['cod_subatividade']),
                        defaults={
                            'nome': _truncar(sub_data['descricao']),
                            'descricao': _truncar(sub_data['descricao']),
                        },
                    )

        indicadores = []
        for item in INDICADORES_DANIDA:
            dados = item.copy()
            codigo = dados.pop('codigo')
            indicador, _ = Indicador.objects.update_or_create(
                codigo=codigo,
                defaults=dados,
            )
            ProjetoIndicador.objects.get_or_create(projeto=projeto, indicador=indicador)
            indicadores.append(indicador)

        primeira_atividade = (
            Atividade.objects.filter(componente__projeto=projeto).order_by('codigo').first()
        )
        if primeira_atividade:
            for indicador in indicadores[:3]:
                Meta.objects.update_or_create(
                    atividade=primeira_atividade,
                    indicador=indicador,
                    defaults={
                        'base': 0,
                        'meta': 1,
                        'data_inicio': date(2026, 1, 1),
                        'data': date(2026, 12, 31),
                    },
                )

        self.stdout.write(
            self.style.SUCCESS('Dados mínimos Danida/Dinamarca criados/atualizados com sucesso.')
        )
        self.stdout.write(
            f'Componentes={Componente.objects.filter(projeto=projeto).count()} | '
            f'Atividades={Atividade.objects.filter(componente__projeto=projeto).count()} | '
            f'Subatividades={Subatividade.objects.filter(atividade__componente__projeto=projeto).count()} | '
            f'Indicadores Danida={Indicador.objects.filter(codigo__startswith="DANIDA-").count()} | '
            f'Metas={Meta.objects.filter(atividade__componente__projeto=projeto).count()}'
        )
