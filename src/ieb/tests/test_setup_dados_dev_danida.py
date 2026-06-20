"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from ieb.models import (
    Atividade,
    Componente,
    Equipe,
    EquipeProjeto,
    MembroEquipe,
    Financiador,
    Indicador,
    Instituicao,
    Meta,
    Programa,
    Projeto,
    Subatividade,
    TIs,
    UC,
)
from .helpers import _atividades_json_temporario, _metas_json_temporario

class SetupDadosDevDanidaCommandTest(TestCase):
    def test_setup_dados_dev_danida_cria_base_minima_idempotente_com_json_externo(self):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()

        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        self.assertEqual(Programa.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Financiador.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Instituicao.objects.filter(sigla='IEB').count(), 1)
        self.assertEqual(Projeto.objects.filter(nome_fant__icontains='Dinamarca').count(), 1)
        self.assertEqual(Componente.objects.count(), 1)
        self.assertEqual(Atividade.objects.count(), 1)
        self.assertEqual(Subatividade.objects.count(), 1)
        self.assertEqual(EquipeProjeto.objects.count(), 1)
        self.assertEqual(Indicador.objects.filter(codigo__startswith='DANIDA-').count(), 14)
        self.assertGreaterEqual(Meta.objects.count(), 1)

        counts_before = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }

        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        counts_after = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }
        self.assertEqual(counts_before, counts_after)

    def test_setup_dados_dev_danida_limpa_artefatos_smoke_locais_antes_do_seed(self):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()

        smoke_instituicao = Instituicao.objects.create(sigla='SMK-TST', nome='Smoke Organização')
        smoke_equipe = Equipe.objects.create(
            nome='Smoke Equipe', cargo='Teste', cpf='12345678901', instituicao=smoke_instituicao
        )
        smoke_user = get_user_model().objects.create_user(username='legado-user', password='x')
        MembroEquipe.objects.create(user=smoke_user, equipe=smoke_equipe)
        Projeto.objects.create(nome='Smoke Projeto', nome_fant='SMOKE Projeto Legado')
        TIs.objects.create(
            nome='SMOKE TI AREA', area=10.0, fase='Legado', etnia='X',
            municipio='Y', uf='Z', modalidade='TI',
        )
        UC.objects.create(nome='SMOKE UC AREA', area=20.0)
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), limpar_smoke_local=True, verbosity=0)

        self.assertEqual(get_user_model().objects.filter(username__icontains='smoke').count(), 0)
        self.assertEqual(Instituicao.objects.filter(sigla__icontains='SMK').count(), 0)
        self.assertEqual(Equipe.objects.filter(nome__icontains='Smoke').count(), 0)
        self.assertEqual(MembroEquipe.objects.filter(user=smoke_user).count(), 0)
        self.assertEqual(Projeto.objects.filter(nome_fant__icontains='SMOKE').count(), 0)
        self.assertEqual(TIs.objects.filter(nome__icontains='SMOKE').count(), 0)
        self.assertEqual(UC.objects.filter(nome__icontains='SMOKE').count(), 0)
        self.assertEqual(Projeto.objects.filter(nome_fant='Dinamarca').count(), 1)

    def test_setup_dados_dev_danida_sem_json_orienta_uso_de_arquivo_externo(self):
        caminho_inexistente = '/tmp/atividades-danida-inexistente.json'

        with self.assertRaisesMessage(
            CommandError,
            'Informe --json com o caminho local para o arquivo interno da organização.',
        ):
            call_command('setup_dados_dev_danida', json=caminho_inexistente, verbosity=0)





from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
