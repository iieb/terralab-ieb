"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Financiador,
    Instituicao,
    Meta,
    Programa,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe

class AtividadeRegistroStatusFieldsTest(TestCase):
    """Cobre os novos campos status / finalizado_em / deleted_at e properties."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='autor-a1',
            defaults={'is_active': True},
        )
        cls.user.set_password('x')
        cls.user.save()

        programa, _ = Programa.objects.get_or_create(nome='P')
        financ, _ = Financiador.objects.get_or_create(sigla='F', defaults={'nome': 'F'})
        inst, _ = Instituicao.objects.get_or_create(sigla='I', defaults={'nome': 'I'})
        projeto, _ = Projeto.objects.get_or_create(
            nome='P1', nome_fant='PF1',
        )
        projeto.programas.add(programa)
        projeto.financiadores.add(financ)
        componente, _ = Componente.objects.get_or_create(
            projeto=projeto, codigo='1',
            defaults={'nome': 'C', 'instituicao': inst},
        )
        atividade, _ = Atividade.objects.get_or_create(
            componente=componente, codigo='1.1',
            defaults={'nome': 'A'},
        )
        cls.minimo = {
            'projeto': projeto, 'componente': componente,
            'atividade': atividade,
        }

    def _criar(self, **over):
        defaults = dict(
            projeto=self.minimo['projeto'],
            componente=self.minimo['componente'],
            atividade=self.minimo['atividade'],
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
        )
        defaults.update(over)
        return AtividadeRegistro.objects.create(**defaults)

    def test_novo_registro_defaulta_status_rascunho(self):
        r = self._criar()
        self.assertEqual(r.status, 'rascunho')

    def test_finalizado_em_e_deleted_at_iniciam_nulos(self):
        r = self._criar()
        self.assertIsNone(r.finalizado_em)
        self.assertIsNone(r.deleted_at)

    def test_properties_de_estado(self):
        r = self._criar()
        self.assertTrue(r.is_rascunho)
        self.assertFalse(r.is_finalizado)
        self.assertFalse(r.is_deleted)

    def test_objects_exclui_soft_deleted_e_all_objects_inclui(self):
        ativo = self._criar()
        deletado = self._criar(descricao='vai sumir')
        deletado.soft_delete()
        self.assertIn(ativo, AtividadeRegistro.objects.all())
        self.assertNotIn(deletado, AtividadeRegistro.objects.all())
        self.assertIn(deletado, AtividadeRegistro.all_objects.all())


class AtividadeRegistroTransicoesTest(TestCase):
    """Cobre finalizar / reabrir / soft_delete / restore."""

    @classmethod
    def setUpTestData(cls):
        cls._criar_dados_danida()

    @classmethod
    def _criar_dados_danida(cls):
        from django.core.management import call_command
        import tempfile, os, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _criar_registro(self):
        projeto = Projeto.objects.first()
        return AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
        )

    def test_finalizar_muda_status_e_set_finalizado_em(self):
        r = self._criar_registro()
        r.finalizar()
        self.assertEqual(r.status, 'finalizado')
        self.assertIsNotNone(r.finalizado_em)
        r.refresh_from_db()
        self.assertEqual(r.status, 'finalizado')
        self.assertIsNotNone(r.finalizado_em)

    def test_reabrir_volta_para_rascunho_e_zera_finalizado_em(self):
        r = self._criar_registro()
        r.finalizar()
        r.reabrir()
        r.refresh_from_db()
        self.assertEqual(r.status, 'rascunho')
        self.assertIsNone(r.finalizado_em)

    def test_soft_delete_seta_deleted_at_e_restore_limpa(self):
        r = self._criar_registro()
        r.soft_delete()
        r.refresh_from_db()
        self.assertIsNotNone(r.deleted_at)
        r.restore()
        r.refresh_from_db()
        self.assertIsNone(r.deleted_at)
        self.assertIn(r, AtividadeRegistro.objects.all())


class AtividadeRegistroPermissoesTest(TestCase):
    """Cobre ieb.utils.permissoes (matriz de autor/admin/sistema/outro)."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, os, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-perm', defaults={'is_active': True})
        cls.autor.set_password('x'); cls.autor.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-perm', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-perm', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()
        cls.sistema, _ = User.objects.get_or_create(
            username='sistema@ieb.local', defaults={'is_active': False})
        cls.sistema.set_password('x'); cls.sistema.save()
        _vincular_usuario_equipe(cls.autor)
        _vincular_usuario_equipe(cls.outro)
        _vincular_usuario_equipe(cls.admin)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _criar_registro(self, autor):
        projeto = Projeto.objects.first()
        r = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
            usuario=autor,
        )
        return r

    def test_rascunho_autor_ativo_pode_editar_finalizar_descartar(self):
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        self.assertTrue(pode_editar_rascunho(r, self.autor))
        self.assertTrue(pode_finalizar(r, self.autor))
        self.assertTrue(pode_descartar(r, self.autor))

    def test_rascunho_outro_usuario_nao_pode_editar(self):
        from ieb.utils.permissoes import pode_editar_rascunho
        r = self._criar_registro(self.autor)
        self.assertFalse(pode_editar_rascunho(r, self.outro))

    def test_rascunho_admin_pode_editar_e_finalizar_por_autor_outro(self):
        # A1 v2 (decisão 2026-06-10): admin pode editar e finalizar
        # rascunho de qualquer usuário. Só descarte permanece restrito ao autor.
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        self.assertTrue(pode_editar_rascunho(r, self.admin))
        self.assertTrue(pode_finalizar(r, self.admin))
        # Descarte NÃO é delegado a admin (decisão 2026-06-10)
        self.assertFalse(pode_descartar(r, self.admin))

    def test_rascunho_autor_sistema_inativo_nao_pode_editar(self):
        from ieb.utils.permissoes import pode_editar_rascunho
        r = self._criar_registro(self.sistema)
        self.assertFalse(pode_editar_rascunho(r, self.sistema))

    def test_finalizado_autor_nao_edita_mas_pode_reabrir(self):
        from ieb.utils.permissoes import pode_editar_rascunho, pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertFalse(pode_editar_rascunho(r, self.autor))
        self.assertTrue(pode_reabrir(r, self.autor))

    def test_finalizado_admin_pode_reabrir(self):
        from ieb.utils.permissoes import pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertTrue(pode_reabrir(r, self.admin))

    def test_finalizado_outro_nao_pode_reabrir(self):
        from ieb.utils.permissoes import pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertFalse(pode_reabrir(r, self.outro))

    def test_deletado_ninguem_interage_via_ui_comum(self):
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_reabrir, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        r.soft_delete()
        self.assertFalse(pode_editar_rascunho(r, self.autor))
        self.assertFalse(pode_finalizar(r, self.autor))
        self.assertFalse(pode_reabrir(r, self.autor))
        self.assertFalse(pode_descartar(r, self.autor))


class MetaRealizadoIgnoraRascunhoTest(TestCase):
    """Garante que Meta.realizado só soma registros finalizados ativos."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, os, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _criar(self, **over):
        projeto = Projeto.objects.first()
        return AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
            **over,
        )

    def test_meta_realizado_ignora_rascunho_e_deletado(self):
        from ieb.models import Fundo
        meta = Meta.objects.first()
        if meta is None:
            self.skipTest('Setup não criou Meta')
        # Escolhe um indicador de tipo 'fundos' (compatível com o setup)
        meta_fundos = Meta.objects.filter(indicador__tipo='fundos').first()
        if meta_fundos is None:
            self.skipTest('Setup não criou Meta de fundos')
        reg_final = self._criar()
        reg_final.finalizar()
        Fundo.objects.create(
            atividade_registro=reg_final,
            indicador=meta_fundos.indicador,
            quantidade=10, valor_total=0, tipo='',
        )
        reg_rascunho = self._criar()
        Fundo.objects.create(
            atividade_registro=reg_rascunho,
            indicador=meta_fundos.indicador,
            quantidade=999, valor_total=0, tipo='',
        )
        reg_deletado = self._criar()
        reg_deletado.finalizar()
        reg_deletado.soft_delete()
        Fundo.objects.create(
            atividade_registro=reg_deletado,
            indicador=meta_fundos.indicador,
            quantidade=9999, valor_total=0, tipo='',
        )
        self.assertEqual(meta_fundos.realizado, 10)


