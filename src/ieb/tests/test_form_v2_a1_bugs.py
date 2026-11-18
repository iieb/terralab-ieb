"""Form V2 — regressão dos 3 bugs do smoke do usuário (A1 v2.1)."""

from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe


@override_settings(ALLOWED_HOSTS=['*'])
class A1V21BugRegressaoTests(TestCase):
    """Regressão para os 3 bugs encontrados no smoke do usuário:

    Bug 1: "Salvar Rascunho" exigia campos obrigatórios (root cause: migrations
            0044-0046 não aplicadas no Docker + required=True no forms.py).
    Bug 2: Admin via rascunhos de outros em "Meus Rascunhos" (confusão de UI,
            registro com usuario=NULL aparecia em outros_rascunhos).
    Bug 3: Rascunho salvo com usuario=NULL (root cause: _salvar_rascunho não
            setava instance.usuario=request.user).

    Todos corrigidos por:
    - F1: migrations aplicadas (schema nullable)
    - F2/F3: instance.usuario = request.user no _salvar_rascunho e editar_view
    - F4: forms.py required=False + validação manual no finalizar
    - F5: DB limpo
    """

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        cls.projeto = Projeto.objects.first()
        cls.comp = Componente.objects.filter(projeto=cls.projeto).first()
        cls.atv = Atividade.objects.filter(componente__projeto=cls.projeto).first()

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _make_client(self, username):
        User = get_user_model()
        u, _ = User.objects.get_or_create(
            username=username,
            defaults={'password': 'x', 'is_active': True},
        )
        _vincular_usuario_equipe(u, projeto=self.projeto)
        c = Client()
        c.force_login(u)
        return c, u

    # ── Bug 1: salvar rascunho sem preencher nada (só projeto) ──

    def test_rascunho_salva_com_campos_vazios(self):
        """Bug 1: 'Salvar Rascunho' deve aceitar campos vazios."""
        c, u = self._make_client('bug1-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertEqual(r.status, 'rascunho')
        self.assertEqual(r.projeto_id, self.projeto.pk)

    def test_rascunho_salva_sem_email(self):
        """Bug 1 específico: email_organizacao vazio não bloqueia rascunho."""
        c, u = self._make_client('bug1-email-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'email_organizacao': '',
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)

    # ── Bug 3: usuario nunca NULL após salvar rascunho ──

    def test_rascunho_tem_usuario_preenchido(self):
        """Bug 3: registro salvo como rascunho NÃO pode ter usuario=NULL."""
        c, u = self._make_client('bug3-user')
        c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        r = AtividadeRegistro.all_objects.filter().first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertIsNotNone(r.usuario, 'usuario não pode ser NULL')
        self.assertEqual(r.usuario.username, 'bug3-user')

    # ── Bug 2: meus_rascunhos mostra só os do usuário ──

    def test_meus_rascunhos_somente_do_usuario(self):
        """Bug 2: meus_rascunhos só lista rascunhos do usuário logado."""
        c1, u1 = self._make_client('bug2-user-a')
        c2, u2 = self._make_client('bug2-user-b')

        c1.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        c2.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        resp = c1.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)

        meus_count = AtividadeRegistro.objects.filter(
            usuario=u1, status='rascunho'
        ).count()
        self.assertEqual(meus_count, 1)

    # ── Validação no finalizar (F4) ──

    def test_finalizar_bloqueia_sem_campos_obrigatorios(self):
        """F4: finalizar sem campos obrigatórios deve mostrar erros."""
        c, u = self._make_client('f4-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode()
        self.assertIn('obrigat', content.lower())
        self.assertEqual(
            AtividadeRegistro.all_objects.filter(
                status='finalizado'
            ).count(), 0
        )

    def test_finalizar_com_todos_campos_obrigatorios(self):
        """F4: finalizar COM todos campos obrigatórios deve funcionar."""
        c, u = self._make_client('f4-ok-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'Atividade de teste com descricao longa o suficiente para passar validacao de oitenta caracteres no formulario.',
            'local': 'Local teste',
            'email_organizacao': 'test@org.br',
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r)
        self.assertEqual(r.status, 'finalizado')
