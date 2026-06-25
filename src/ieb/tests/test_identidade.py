"""Testes extraídos de test_identidade_visibilidade.py — Fase 1, T4.

Identidade operacional (G1-T1) e bloqueio de usuário sem equipe (G1-T2).
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from ieb.models import (
    AtividadeRegistro,
    Equipe,
    EquipeProjeto,
    Instituicao,
    MembroEquipe,
    Projeto,
)
from .helpers import _atividades_json_temporario


class IdentidadeOperacionalTests(TestCase):
    """G1-T1: helpers em utils/identidade.py."""

    def setUp(self):
        User = get_user_model()
        self.user_com_equipe = User.objects.create_user(
            username='edu',
            password='pass123',
            first_name='Edu',
            last_name='Queiroz',
        )
        self.user_sem_equipe = User.objects.create_user(
            username='semquipe',
            password='pass123',
            first_name='Sem',
            last_name='Equipe',
        )
        self.instituicao = Instituicao.objects.create(
            nome='Instituto Internacional de Educação do Brasil',
            sigla='IEB',
        )
        self.equipe = Equipe.objects.create(
            nome='Edu Queiroz',
            cargo='Analista',
            cpf='00000000000',
            instituicao=self.instituicao,
        )
        self.membro = MembroEquipe.objects.create(
            user=self.user_com_equipe,
            equipe=self.equipe,
        )

    # --- get_membro_equipe ---

    def test_get_membro_equipe_retorna_membro_para_user_com_vinculo(self):
        from ieb.utils.identidade import get_membro_equipe
        result = get_membro_equipe(self.user_com_equipe)
        self.assertEqual(result, self.membro)

    def test_get_membro_equipe_retorna_none_para_user_sem_vinculo(self):
        from ieb.utils.identidade import get_membro_equipe
        self.assertIsNone(get_membro_equipe(self.user_sem_equipe))

    def test_get_membro_equipe_retorna_none_para_user_none(self):
        from ieb.utils.identidade import get_membro_equipe
        self.assertIsNone(get_membro_equipe(None))

    # --- get_equipe_usuario ---

    def test_get_equipe_usuario_retorna_equipe(self):
        from ieb.utils.identidade import get_equipe_usuario
        self.assertEqual(get_equipe_usuario(self.user_com_equipe), self.equipe)

    def test_get_equipe_usuario_retorna_none_sem_vinculo(self):
        from ieb.utils.identidade import get_equipe_usuario
        self.assertIsNone(get_equipe_usuario(self.user_sem_equipe))

    # --- get_instituicao_usuario ---

    def test_get_instituicao_usuario_retorna_instituicao(self):
        from ieb.utils.identidade import get_instituicao_usuario
        self.assertEqual(get_instituicao_usuario(self.user_com_equipe), self.instituicao)

    def test_get_instituicao_usuario_retorna_none_sem_vinculo(self):
        from ieb.utils.identidade import get_instituicao_usuario
        self.assertIsNone(get_instituicao_usuario(self.user_sem_equipe))

    # --- usuario_tem_equipe ---

    def test_usuario_tem_equipe_true_com_vinculo(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertTrue(usuario_tem_equipe(self.user_com_equipe))

    def test_usuario_tem_equipe_false_sem_vinculo(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertFalse(usuario_tem_equipe(self.user_sem_equipe))

    def test_usuario_tem_equipe_false_para_none(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertFalse(usuario_tem_equipe(None))

    # --- display_usuario_com_organizacao ---

    def test_display_com_organizacao(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(self.user_com_equipe),
            'Edu Queiroz (IEB)',
        )

    def test_display_sem_organizacao(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(self.user_sem_equipe),
            'Sem Equipe (sem organização)',
        )

    def test_display_usuario_none(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(None),
            'Usuário não informado',
        )

    def test_display_sem_sigla_usa_nome_instituicao(self):
        """Se instituição não tem sigla, usa o nome."""
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.instituicao.sigla = ''
        self.instituicao.save()
        self.assertEqual(
            display_usuario_com_organizacao(self.user_com_equipe),
            'Edu Queiroz (Instituto Internacional de Educação do Brasil)',
        )

    def test_display_sem_first_name_usa_username(self):
        """Se user não tem nome, usa username."""
        from ieb.utils.identidade import display_usuario_com_organizacao
        User = get_user_model()
        user_s = User.objects.create_user(username='soloninho', password='p')
        self.assertEqual(
            display_usuario_com_organizacao(user_s),
            'soloninho (sem organização)',
        )


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class BloqueioSemEquipeTests(TestCase):
    """G1-T2: usuário sem equipe não acessa formulário."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        self.user_sem_equipe = User.objects.create_user(
            username='semquipe', password='pass123',
        )
        self.user_com_equipe = User.objects.create_user(
            username='comquipe', password='pass123',
            first_name='Com', last_name='Equipe',
        )
        # Criar vínculo para user_com_equipe
        instituicao = Instituicao.objects.create(nome='Test Org', sigla='TST')
        equipe = Equipe.objects.create(
            nome='Equipe Test', cargo='Analista', cpf='11111111111',
            instituicao=instituicao,
        )
        MembroEquipe.objects.create(user=self.user_com_equipe, equipe=equipe)
        # Vincular equipe ao projeto Danida
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        EquipeProjeto.objects.create(equipe=equipe, projeto=projeto)

    def test_get_form_sem_equipe_bloqueado(self):
        """GET /ieb/atividade_registro/v2/ com user sem equipe → 403."""
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 403)
        self.assertContains(resp, 'vínculo', status_code=403)

    def test_post_salvar_rascunho_sem_equipe_bloqueado(self):
        """POST salvar_rascunho sem equipe não cria registro."""
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {'submit_action': 'salvar_rascunho', 'projeto': '1'},
            HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(AtividadeRegistro.objects.count(), 0)

    def test_get_form_com_equipe_permitido(self):
        """GET /ieb/atividade_registro/v2/ com user com equipe → 200."""
        self.client.force_login(self.user_com_equipe)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 200)

    def test_admin_sem_equipe_bloqueado_no_form(self):
        """Admin sem equipe também é bloqueado no formulário."""
        User = get_user_model()
        admin = User.objects.create_superuser(
            username='adminsem', password='pass123',
        )
        self.client.force_login(admin)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_sem_equipe_ve_meus_rascunhos(self):
        """Admin sem equipe ainda acessa listas/detalhes."""
        User = get_user_model()
        admin = User.objects.create_superuser(
            username='adminsem2', password='pass123',
        )
        self.client.force_login(admin)
        resp = self.client.get(reverse('meus_rascunhos'))
        self.assertEqual(resp.status_code, 200)

    def test_editar_view_sem_equipe_bloqueado(self):
        """Editar rascunho sem equipe → 403."""
        # Criar rascunho com user com equipe
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        reg = AtividadeRegistro.objects.create(
            projeto=projeto, usuario=self.user_com_equipe,
        )
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk})
        )
        self.assertEqual(resp.status_code, 403)


from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
