import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from ieb.management.commands.criar_indicadores_danida import INDICADORES_DANIDA
from ieb.models import (
    Atividade,
    Componente,
    Equipe,
    EquipeProjeto,
    Financiador,
    Indicador,
    Instituicao,
    MembroEquipe,
    Meta,
    OIsRegional,
    Programa,
    Projeto,
    ProjetoIndicador,
    Subatividade,
    TIs,
    UC,
)
# Meta permanece importado para uso no resumo final (Meta.objects.filter).


DEFAULT_JSON = Path(settings.BASE_DIR).parent / 'data' / 'danida' / 'atividades.json'


def _truncar(texto, limite=255):
    texto = texto or ''
    if len(texto) <= limite:
        return texto
    return texto[: limite - 3] + '...'


class Command(BaseCommand):
    help = 'Cria dados mínimos oficiais Danida/Dinamarca para desenvolvimento local.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--json',
            default=str(DEFAULT_JSON),
            help=f'Caminho para atividades.json (padrão: {DEFAULT_JSON})',
        )
        parser.add_argument(
            '--metas-json',
            default=None,
            help='Caminho do metas_export.json para importar metas oficiais (opcional).',
        )
        parser.add_argument(
            '--limpar-smoke-local',
            action='store_true',
            help='Remove artefatos locais de smoke/teste antes de recriar o seed oficial.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        json_path = Path(options['json'])
        if not json_path.exists():
            raise CommandError(
                f'Arquivo não encontrado: {json_path}. '
                'Informe --json com o caminho local para o arquivo interno da organização.'
            )

        if options.get('limpar_smoke_local'):
            self._limpar_dados_smoke_legados()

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

        # --- Importar metas reais do metas_export.json (via importar_metas) ---
        metas_json = options.get('metas_json')
        if metas_json:
            metas_json = Path(metas_json)
            if metas_json.exists():
                self.stdout.write(f'Importando metas reais de {metas_json}...')
                call_command('importar_metas', str(metas_json), atualizar=True)
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'metas_export.json não encontrado em {metas_json} — metas não importadas'
                    )
                )

        # D14: seed de OIsRegional (SULAM e RR — valores iniciais)
        _regioes = [
            {'ois_reg': 'Amazônia Sul', 'ois_reg_sigla': 'SULAM', 'endereco': '', 'cnpj': '', 'nome_repr': '', 'cargo': ''},
            {'ois_reg': 'Roraima', 'ois_reg_sigla': 'RR', 'endereco': '', 'cnpj': '', 'nome_repr': '', 'cargo': ''},
        ]
        for reg_data in _regioes:
            OIsRegional.objects.get_or_create(
                ois_reg_sigla=reg_data['ois_reg_sigla'],
                defaults=reg_data,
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

    def _limpar_dados_smoke_legados(self):
        """Remove artefatos locais de smoke/teste que não podem poluir o seed oficial."""
        removidos = {}
        User = get_user_model()

        smoke_users = User.objects.filter(
            Q(username__icontains='smoke') | Q(username='semquipe-test')
        )
        removidos['usuarios'] = smoke_users.count()
        smoke_users.delete()

        smoke_instituicoes = Instituicao.objects.filter(
            Q(sigla__icontains='smk') |
            Q(nome__icontains='smoke')
        )
        removidos['instituicoes'] = smoke_instituicoes.count()

        smoke_equipes = Equipe.objects.filter(
            Q(nome__icontains='smoke') |
            Q(cpf='00000000000') |
            Q(instituicao__in=smoke_instituicoes)
        )
        removidos['equipes'] = smoke_equipes.count()
        smoke_equipes_ids = list(smoke_equipes.values_list('id', flat=True))
        if smoke_equipes_ids:
            MembroEquipe.objects.filter(equipe_id__in=smoke_equipes_ids).delete()
        smoke_equipes.delete()

        smoke_instituicoes.delete()

        smoke_projetos = Projeto.objects.filter(
            Q(nome__icontains='smoke') |
            Q(nome_fant__icontains='smoke')
        )
        removidos['projetos'] = smoke_projetos.count()
        smoke_projetos.delete()

        for model in (TIs, UC):
            qs = model.objects.filter(Q(nome__icontains='smoke'))
            removidos[model.__name__] = qs.count()
            qs.delete()

        if any(removidos.values()):
            self.stdout.write(
                self.style.WARNING(
                    'Limpando artefatos smoke locais: '
                    + ', '.join(f'{k}={v}' for k, v in removidos.items())
                )
            )
