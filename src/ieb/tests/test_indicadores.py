"""Testes extraídos de tests.py — Issue #6."""

from datetime import date
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.test import override_settings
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
    TIs,
    UC,
)
from .helpers import _atividades_json_temporario, _vincular_usuario_equipe

@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresTests(TestCase):
    """Testes unitários para _salvar_indicadores."""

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
        """Helper: cria um AtividadeRegistro rascunho."""
        defaults = {
            'usuario': self.user,
            'projeto': self.projeto,
            'componente': self.componente,
            'atividade': self.atividade,
            'status': AtividadeRegistro.STATUS_RASCUNHO,
        }
        defaults.update(kwargs)
        return AtividadeRegistro.objects.create(**defaults)

    # ── Pessoas ──────────────────────────────────────────────────────────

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

    # ── Organizações ─────────────────────────────────────────────────────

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

    # ── Fundos ───────────────────────────────────────────────────────────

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

    # ── Área ─────────────────────────────────────────────────────────────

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

        # Criar TIs e UCs para M2M
        ti = TIs.objects.create(
            nome='TI Teste', area=123.4, fase='Regularizada', etnia='Teste',
            municipio='Município Teste', uf='UF', modalidade='TI',
        )
        uc = UC.objects.create(nome='UC Teste', area=567.8)

        ha_key = f'indicadores_{ind.pk}_ha_restrito'
        ti_key = f'indicadores_{ind.pk}_tis'
        uc_key = f'indicadores_{ind.pk}_ucs'

        post_data = {
            ha_key: '500.5',
        }
        m2m_data = {
            ti_key: [str(ti.pk)],
            uc_key: [str(uc.pk)],
        }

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
        """Issue #3: modo restrito — só ha_restrito, sem M2M. total_ha = ha_restrito."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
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
        """Issue #3: modo direto — só tis selecionadas, sem ha_restrito.
        total_ha deve ser a soma das áreas das tis, sem dupla contagem."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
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
        # total_ha = soma das áreas (200 + 300), sem dupla contagem
        self.assertAlmostEqual(a.total_ha, 500.0)

    def test_indicadores_config_area_has_mode(self):
        """Issue #3: config consolidada de 'area' tem 'mode' nos fields."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['area']
        ha_field = next((f for f in cfg if f['name'] == 'ha_restrito'), None)
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(ha_field, 'Config deve ter field ha_restrito')
        self.assertIsNotNone(tis_field, 'Config deve ter field tis')
        self.assertEqual(ha_field.get('mode'), 'restrito')
        self.assertEqual(tis_field.get('mode'), 'direto')

    def test_indicadores_config_area_options_have_area(self):
        """Issue #3: options de TIs/UCs/PAs/TUCs incluem 'area' para auto-cálculo no JS."""
        from ieb.views import _build_indicadores_config
        # Criar uma TI de teste para garantir que há pelo menos uma option
        TIs.objects.create(
            nome='TI Config Test', area=42.5, fase='X', etnia='Y',
            municipio='Z', uf='UF', modalidade='M')
        cfg = _build_indicadores_config()['area']
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(tis_field)
        self.assertTrue(len(tis_field['options']) > 0, 'Deve haver options de TIs')
        self.assertIn('area', tis_field['options'][0],
                      'Cada option de TI deve incluir chave "area"')

    # ── Planos ───────────────────────────────────────────────────────────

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

    # ── Re-save (delete + recria) ────────────────────────────────────────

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

        # Primeiro save
        post1 = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '100',
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post1)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)

        # Segundo save com valor diferente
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

    # ── POST vazio não cria nada ─────────────────────────────────────────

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

    # ── Fundos: quantidade=0 não cria ────────────────────────────────────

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

    # ── Bound state / rehidratação ───────────────────────────────────────

    def test_bound_state_inclui_indicadores_salvos(self):
        """_build_bound_state_from_instance inclui valores para reidratar campos de indicadores."""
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


# ── Planos propagação (P2 — D1-B) ──────────────────────────────────

