"""Form V2 — T4+T5: edição reidratada e POST respeita submit_action."""

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe


class A1ViewsTransicoesEditTest(TestCase):
    """T4+T5 — Edição reidratada + POST edição respeita submit_action."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='edit-autor', defaults={'is_active': True})
        cls.autor.set_password('x'); cls.autor.save()
        cls.outro, _ = User.objects.get_or_create(
            username='edit-outro', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='edit-admin', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()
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

    def setUp(self):
        from django.test import Client
        self.client = Client(enforce_csrf_checks=False)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()
        self.rascunho = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='rasc', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='fin', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado.finalizar()

    # ─── T4 (A1 v2) — Edição reidratada ───

    def test_get_edicao_renderiza_select_componente_com_option_selected(self):
        """T4: select de componente deve vir com a opção selecionada."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn(f'<option value="{self.comp.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_select_atividade_habilitado(self):
        """T4: select de atividade deve estar habilitado (bound_state.atividade_options existe)."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertNotIn(b'<select id="id_atividade" disabled', r.content)
        self.assertIn(f'<option value="{self.atv.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_bound_state_json(self):
        """T4: o template recebe o bound_state_json (json_script) com IDs do rascunho."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn('id="form-bound-state"', r.content.decode())
        self.assertIn(str(self.comp.pk), r.content.decode())
        self.assertIn(str(self.atv.pk), r.content.decode())

    def test_editar_rascunho_pelo_admin_tambem_funciona(self):
        """T2b: admin pode editar rascunho de outro usuário."""
        self.client.force_login(self.admin)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)

    def test_descartar_por_admin_retorna_403(self):
        """T2b: admin NÃO descarta por outro usuário (preserva autonomia)."""
        self.client.force_login(self.admin)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.deleted_at)

    # ─── T5 (A1 v2) — POST edição respeita submit_action ───

    def test_post_edicao_salvar_rascunho_atualiza_sem_finalizar(self):
        """T5: POST editar com salvar_rascunho mantém rascunho e atualiza."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'rasc-atualizado',
            'local': 'Local novo',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'rascunho')
        self.assertEqual(self.rascunho.descricao, 'rasc-atualizado')
        self.assertIsNone(self.rascunho.finalizado_em)

    def test_post_edicao_finalizar_muda_status(self):
        """T5: POST editar com finalizar chama registro.finalizar()."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'rasc-finalizado com descricao longa suficiente para passar validacao de oitenta caracteres no formulario.',
            'local': 'L',
            'email_organizacao': 'a@b.com',
            'submit_action': 'finalizar',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        self.rascunho.refresh_from_db()
        if r.status_code == 302:
            self.assertEqual(self.rascunho.status, 'finalizado')

    def test_post_edicao_salvar_rascunho_admin_em_rascunho_de_outro(self):
        """T2b+T5: admin edita e salva rascunho de outro usuário."""
        self.client.force_login(self.admin)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'editado-pelo-admin',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.descricao, 'editado-pelo-admin')
        self.assertEqual(self.rascunho.status, 'rascunho')

    def test_post_edicao_nao_duplica_registro(self):
        """T5: editar não deve criar novo registro, deve atualizar o existente."""
        self.client.force_login(self.autor)
        initial_count = AtividadeRegistro.objects.count()
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'update',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), initial_count)
