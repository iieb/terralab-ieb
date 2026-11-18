"""Testes extraídos de test_indicadores.py — Fase 1, T3.

Área + Fundos.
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
    Area,
    Fundo,
    TIs,
    UC,
)
from .helpers import _atividades_json_temporario, _vincular_usuario_equipe


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresAreaTest(TestCase):
    """Testes unitários para _salvar_indicadores — Área."""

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

    def test_salvar_indicador_area_ieb(self):
        """Cria objeto Area com M2M (tis/ucs) a partir do POST."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()

        ti = TIs.objects.create(
            nome='TI Teste', area=123.4, fase='Regularizada', etnia='Teste',
            municipio='Município Teste', uf='UF', modalidade='TI',
        )
        uc = UC.objects.create(nome='UC Teste', area=567.8)

        ha_key = f'indicadores_{ind.pk}_ha_restrito'
        ti_key = f'indicadores_{ind.pk}_tis'
        uc_key = f'indicadores_{ind.pk}_ucs'

        post_data = {ha_key: '500.5'}
        m2m_data = {ti_key: [str(ti.pk)], uc_key: [str(uc.pk)]}

        post = type('Post', (), {
            '__iter__': lambda s: iter([ha_key, ti_key, uc_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: post_data.get(k, ''),
            'getlist': lambda s, k: m2m_data.get(k, []),
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Area.objects.filter(atividade_registro=registro).count(), 1)
        a = Area.objects.get(atividade_registro=registro)
        self.assertEqual(a.ha_restrito, 500.5)
        self.assertIn(ti, a.tis.all())
        self.assertIn(uc, a.ucs.all())
        self.assertAlmostEqual(a.total_ha, 500.5 + 123.4 + 567.8)

    def test_salvar_indicador_area_restrito_apenas(self):
        """Issue #3: modo restrito — só ha_restrito, sem M2M."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()
        ha_key = f'indicadores_{ind.pk}_ha_restrito'

        post = type('Post', (), {
            '__iter__': lambda s: iter([ha_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {ha_key: '750.0'}.get(k, ''),
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        a = Area.objects.get(atividade_registro=registro)
        self.assertEqual(a.ha_restrito, 750.0)
        self.assertEqual(a.tis.count(), 0)
        self.assertEqual(a.ucs.count(), 0)
        self.assertAlmostEqual(a.total_ha, 750.0)

    def test_salvar_indicador_area_direto_sem_ha_restrito(self):
        """Issue #3: modo direto — só tis, sem ha_restrito."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()
        ti1 = TIs.objects.create(
            nome='TI Alfa', area=200.0, fase='Regularizada', etnia='X',
            municipio='M', uf='UF', modalidade='TI')
        ti2 = TIs.objects.create(
            nome='TI Beta', area=300.0, fase='Regularizada', etnia='Y',
            municipio='N', uf='UF', modalidade='TI')

        ti_key = f'indicadores_{ind.pk}_tis'
        m2m_data = {ti_key: [str(ti1.pk), str(ti2.pk)]}
        post = type('Post', (), {
            '__iter__': lambda s: iter([ti_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '',
            'getlist': lambda s, k: m2m_data.get(k, []),
        })()

        _salvar_indicadores(registro, post)

        a = Area.objects.get(atividade_registro=registro)
        self.assertIsNone(a.ha_restrito, 'ha_restrito deve ser None no modo direto')
        self.assertIn(ti1, a.tis.all())
        self.assertIn(ti2, a.tis.all())
        self.assertAlmostEqual(a.total_ha, 500.0)

    def test_indicadores_config_area_has_mode(self):
        """Issue #3: config consolidada de 'area' tem 'mode' nos fields."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['area']
        ha_field = next((f for f in cfg if f['name'] == 'ha_restrito'), None)
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(ha_field)
        self.assertIsNotNone(tis_field)
        self.assertEqual(ha_field.get('mode'), 'restrito')
        self.assertEqual(tis_field.get('mode'), 'direto')

    def test_indicadores_config_area_options_have_area(self):
        """Issue #3: options de TIs/UCs incluem 'area' para auto-cálculo no JS."""
        from ieb.views import _build_indicadores_config
        TIs.objects.create(
            nome='TI Config Test', area=42.5, fase='X', etnia='Y',
            municipio='Z', uf='UF', modalidade='M')
        cfg = _build_indicadores_config()['area']
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(tis_field)
        self.assertTrue(len(tis_field['options']) > 0)
        self.assertIn('area', tis_field['options'][0])


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresFundosTest(TestCase):
    """Testes unitários para _salvar_indicadores — Fundos."""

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

    def test_salvar_indicador_fundos_ieb(self):
        """Cria objeto Fundo a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=fundos no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_quantidade',
                f'indicadores_{ind.pk}_valor_total',
                f'indicadores_{ind.pk}_tipo',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_quantidade': '3',
                f'indicadores_{ind.pk}_valor_total': '150000.50',
                f'indicadores_{ind.pk}_tipo': 'publico',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 1)
        f = Fundo.objects.get(atividade_registro=registro)
        self.assertEqual(f.quantidade, 3)
        self.assertEqual(f.valor_total, 150000.50)
        self.assertEqual(f.tipo, 'publico')

    def test_salvar_fundos_quantidade_zero_nao_cria(self):
        """Fundo com quantidade=0 não é criado."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        key = f'indicadores_{ind.pk}_quantidade'
        post = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '0',
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)
        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 0)
