"""Testes extraídos de test_indicadores.py — Fase 1, T3.

Pessoas + Organizações.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Indicador,
    Meta,
    Projeto,
    Subatividade,
    Pessoas,
    Organizacoes,
)
from .helpers import _atividades_json_temporario, _vincular_usuario_equipe


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresPessoasTest(TestCase):
    """Testes unitários para _salvar_indicadores — Pessoas."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='g2-test-user', password='g2-test-pass')
        _vincular_usuario_equipe(cls.user)

        cls.projeto = Projeto.objects.first()
        cls.componente = Componente.objects.first()
        cls.atividade = Atividade.objects.first()
        cls.subatividade = Subatividade.objects.first()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        try:
            cls._tmp.unlink()
        except FileNotFoundError:
            pass

    def _criar_registro(self, **kwargs):
        defaults = {
            'usuario': self.user,
            'projeto': self.projeto,
            'componente': self.componente,
            'atividade': self.atividade,
            'status': AtividadeRegistro.STATUS_RASCUNHO,
        }
        defaults.update(kwargs)
        return AtividadeRegistro.objects.create(**defaults)

    def test_salvar_indicador_pessoas_ieb(self):
        """Cria objeto Pessoas a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_total_pessoas',
                f'indicadores_{ind.pk}_homens',
                f'indicadores_{ind.pk}_mulheres',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_total_pessoas': '150',
                f'indicadores_{ind.pk}_homens': '80',
                f'indicadores_{ind.pk}_mulheres': '70',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)
        p = Pessoas.objects.get(atividade_registro=registro)
        self.assertEqual(p.total_pessoas, 150)
        self.assertEqual(p.homens, 80)
        self.assertEqual(p.mulheres, 70)
        self.assertEqual(p.indicador_id, ind.pk)

    def test_criar_pessoas_total_zero_retorna_erro(self):
        """D18 T4: total_pessoas=0 retorna erro, não salva."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=0)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertIn('Total de pessoas deve ser maior que zero', str(err))
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_homens_excedem_total_retorna_erro(self):
        """D18 T2: homens > total_pessoas retorna erro, não salva."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=5, homens=10, mulheres=None)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_soma_diferente_total_retorna_erro(self):
        """D18 T3: homens + mulheres != total_pessoas retorna erro."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=10, homens=3, mulheres=3)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertIn('deve ser igual a total_pessoas', str(err))
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_soma_igual_total_salva_ok(self):
        """D18 T3: homens + mulheres == total_pessoas salva sem erro."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=5, homens=3, mulheres=2)
        self.assertIsNone(err)
        self.assertIsNotNone(inst)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresOrganizacoesTest(TestCase):
    """Testes unitários para _salvar_indicadores — Organizações."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='g2-test-user', password='g2-test-pass')
        _vincular_usuario_equipe(cls.user)

        cls.projeto = Projeto.objects.first()
        cls.componente = Componente.objects.first()
        cls.atividade = Atividade.objects.first()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        try:
            cls._tmp.unlink()
        except FileNotFoundError:
            pass

    def _criar_registro(self, **kwargs):
        defaults = {
            'usuario': self.user,
            'projeto': self.projeto,
            'componente': self.componente,
            'atividade': self.atividade,
            'status': AtividadeRegistro.STATUS_RASCUNHO,
        }
        defaults.update(kwargs)
        return AtividadeRegistro.objects.create(**defaults)

    def test_salvar_indicador_organizacoes_ieb(self):
        """Cria objeto Organizacoes a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='organizacoes').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=organizacoes no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=50, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_total_organizacoes',
                f'indicadores_{ind.pk}_org_sociedade_civil',
                f'indicadores_{ind.pk}_foco',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_total_organizacoes': '10',
                f'indicadores_{ind.pk}_org_sociedade_civil': '7',
                f'indicadores_{ind.pk}_foco': 'indireto',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Organizacoes.objects.filter(atividade_registro=registro).count(), 1)
        o = Organizacoes.objects.get(atividade_registro=registro)
        self.assertEqual(o.total_organizacoes, 10)
        self.assertEqual(o.org_sociedade_civil, 7)
        self.assertEqual(o.foco, 'indireto')
