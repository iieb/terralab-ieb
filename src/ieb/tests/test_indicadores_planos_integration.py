"""Testes extraídos de test_indicadores.py — Fase 1, T3.

Planos + Integration (resave, post vazio, bound state).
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
    Area,
    Fundo,
    Planos,
    Plano,
)
from .helpers import _atividades_json_temporario, _vincular_usuario_equipe


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresPlanosTest(TestCase):
    """Testes unitários para _salvar_indicadores — Planos."""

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

    def test_salvar_indicador_planos_ieb(self):
        """Cria objeto Planos a partir do POST com plano selecionado."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='planos').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=planos no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()
        plano = Plano.objects.create(nome='Plano Teste', situacao='em desenvolvimento')

        sit_key = f'indicadores_{ind.pk}_situacao_nova'
        pid_key = f'indicadores_{ind.pk}_plano_id'

        post = type('Post', (), {
            '__iter__': lambda s: iter([sit_key, pid_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                sit_key: 'implementado',
                pid_key: str(plano.pk),
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Planos.objects.filter(atividade_registro=registro).count(), 1)
        pr = Planos.objects.get(atividade_registro=registro)
        self.assertEqual(pr.plano_id, plano.pk)
        self.assertEqual(pr.situacao_nova, 'implementado')


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresIntegrationTest(TestCase):
    """Testes de integração: resave, post vazio, bound state."""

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

    def test_salvar_indicadores_resave_substitui(self):
        """Segundo save substitui indicadores antigos."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        registro = self._criar_registro()

        key = f'indicadores_{ind.pk}_total_pessoas'

        post1 = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '100',
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post1)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)

        post2 = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '200',
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post2)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)
        p = Pessoas.objects.get(atividade_registro=registro)
        self.assertEqual(p.total_pessoas, 200)

    def test_salvar_indicadores_post_vazio(self):
        """POST sem chaves indicadores_* não cria nenhum objeto."""
        from ieb.views import _salvar_indicadores
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([]),
            '__contains__': lambda s, k: False,
            '__getitem__': lambda s, k: '',
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Organizacoes.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Area.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Planos.objects.filter(atividade_registro=registro).count(), 0)

    def test_bound_state_inclui_indicadores_salvos(self):
        """_build_bound_state_from_instance inclui valores para reidratar campos."""
        from ieb.views import _build_bound_state_from_instance, _salvar_indicadores
        ind_pessoas = Indicador.objects.filter(tipo='pessoas').first()
        ind_fundos = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind_pessoas)
        self.assertIsNotNone(ind_fundos)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind_pessoas,
            base=0, meta=100, data=date.today(),
        )
        Meta.objects.create(
            atividade=self.atividade, indicador=ind_fundos,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        p_key = f'indicadores_{ind_pessoas.pk}_total_pessoas'
        f_qtd_key = f'indicadores_{ind_fundos.pk}_quantidade'
        f_tipo_key = f'indicadores_{ind_fundos.pk}_tipo'
        post = type('Post', (), {
            '__iter__': lambda s: iter([p_key, f_qtd_key, f_tipo_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                p_key: '123',
                f_qtd_key: '2',
                f_tipo_key: 'privado',
            }[k],
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post)

        state = _build_bound_state_from_instance(registro)
        valores = state['indicadores_valores']
        self.assertEqual(valores[p_key], 123)
        self.assertEqual(valores[f_qtd_key], 2)
        self.assertEqual(valores[f_tipo_key], 'privado')
