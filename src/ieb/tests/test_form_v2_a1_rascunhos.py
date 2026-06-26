"""Form V2 — meus rascunhos: view dedicada + portal."""

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA


class MeusRascunhosViewDedicadaTest(TestCase):
    """T6 — A1 v2 (2026-06-10): página /ieb/meus-rascunhos/ dedicada."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='user-meus', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-meus', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-meus', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()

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

    def _criar_rascunho(self, autor, desc):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto, descricao=desc, local='L',
            usuario=autor,
        )

    def test_url_meus_rascunhos_existe_e_requer_login(self):
        from django.urls import reverse
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertIn(r.status_code, [302, 403])

    def test_usuario_autenticado_ve_seus_rascunhos(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'meu-rasc')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'meu-rasc', r.content)

    def test_usuario_nao_ve_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'do-outro')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn(b'do-outro', r.content)

    def test_pagina_vazia_mostra_mensagem(self):
        from django.urls import reverse
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'Nenhum rascunho', r.content)

    def test_admin_ve_secao_extra_com_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'rasc-do-outro-admin')
        self.client.force_login(self.admin)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'rasc-do-outro-admin', r.content)

    def test_link_editar_continuar_no_card(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'rasc-com-link')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        editar_url = reverse('atividade_registro_editar', kwargs={'pk': rascunho.pk})
        self.assertIn(editar_url.encode(), r.content)


class A1PortalMeusRascunhosTest(TestCase):
    """Cobre a seção 'Meus Rascunhos' no portal /ieb/."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='autor-portal', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-portal', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()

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

    def _criar(self, autor, desc, status='rascunho'):
        r = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=desc, local='L', usuario=autor,
        )
        if status == 'finalizado':
            r.finalizar()
        return r

    def test_portal_mostra_secao_quando_ha_rascunhos(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('meus_rascunhos', r.context)
        self.assertEqual(len(r.context['meus_rascunhos']), 1)
        self.assertContains(r, 'Meus rascunhos')

    def test_portal_secao_aparece_mesmo_sem_rascunhos_com_link_para_pagina_dedicada(self):
        """A1 v2 (2026-06-10): seção no portal sempre aparece, com link 'Ver todos'."""
        self.client.force_login(self.user)
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Meus rascunhos')
        self.assertContains(r, reverse('meus_rascunhos'))

    def test_portal_nao_mostra_rascunhos_de_outros(self):
        self.client.force_login(self.user)
        self._criar(self.outro, 'outro-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'outro-rascunho')

    def test_portal_nao_mostra_finalizados(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-fin', status='finalizado')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'meu-fin')
