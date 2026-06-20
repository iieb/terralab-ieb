"""Testes extraídos de tests.py — Issue #6."""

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


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class VisibilidadeRegistroTests(TestCase):
    """G1-T3: rascunhos por equipe, finalizados globais."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        # Criar duas equipes distintas
        self.inst_a = Instituicao.objects.create(nome='Org A', sigla='OA')
        self.inst_b = Instituicao.objects.create(nome='Org B', sigla='OB')
        self.equipe_a = Equipe.objects.create(
            nome='Equipe A', cargo='Analista', cpf='22222222222',
            instituicao=self.inst_a,
        )
        self.equipe_b = Equipe.objects.create(
            nome='Equipe B', cargo='Analista', cpf='33333333333',
            instituicao=self.inst_b,
        )
        self.user_a = User.objects.create_user(username='userA', password='p')
        self.user_b = User.objects.create_user(username='userB', password='p')
        MembroEquipe.objects.create(user=self.user_a, equipe=self.equipe_a)
        MembroEquipe.objects.create(user=self.user_b, equipe=self.equipe_b)

        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.ep_a = EquipeProjeto.objects.create(equipe=self.equipe_a, projeto=projeto)
        self.ep_b = EquipeProjeto.objects.create(equipe=self.equipe_b, projeto=projeto)

        # Rascunho da equipe A
        self.rascunho_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='rascunho',
            descricao='Rascunho A',
        )
        # Rascunho da equipe B
        self.rascunho_b = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_b,
            usuario=self.user_b, status='rascunho',
            descricao='Rascunho B',
        )
        # Finalizado da equipe A
        self.finalizado_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='finalizado',
            descricao='Finalizado A',
        )

    def test_finalizado_visivel_para_outra_equipe(self):
        """User B pode ver detalhe de registro finalizado da equipe A."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(self.user_b, self.finalizado_a))

    def test_rascunho_nao_visivel_para_outra_equipe(self):
        """User B não pode ver rascunho da equipe A."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertFalse(user_pode_ver_registro(self.user_b, self.rascunho_a))

    def test_rascunho_visivel_para_propria_equipe(self):
        """User A pode ver rascunho da própria equipe."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(self.user_a, self.rascunho_a))

    def test_admin_ve_todos_rascunhos(self):
        """Admin vê rascunhos de todas as equipes."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='admvis', password='p')
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(admin, self.rascunho_a))
        self.assertTrue(user_pode_ver_registro(admin, self.rascunho_b))

    def test_meus_rascunhos_filtra_por_equipe(self):
        """Meus rascunhos lista apenas rascunhos da equipe do user."""
        self.client.force_login(self.user_a)
        resp = self.client.get(reverse('meus_rascunhos'))
        self.assertEqual(resp.status_code, 200)
        # Rascunho A deve aparecer
        self.assertContains(resp, 'Rascunho A')
        # Rascunho B NÃO deve aparecer
        self.assertNotContains(resp, 'Rascunho B')

    def test_rascunho_legado_sem_equipe_projeto_autor_ve(self):
        """Rascunho legado sem equipe_projeto: só autor vê."""
        from ieb.utils.permissoes import user_pode_ver_registro
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        legado = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=None,
            usuario=self.user_a, status='rascunho',
            descricao='Legado sem EP',
        )
        self.assertTrue(user_pode_ver_registro(self.user_a, legado))
        self.assertFalse(user_pode_ver_registro(self.user_b, legado))

    def test_user_pode_criar_no_projeto_da_equipe(self):
        """User pode criar no projeto que sua equipe está vinculada."""
        from ieb.utils.permissoes import user_pode_criar_no_projeto
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.assertTrue(user_pode_criar_no_projeto(self.user_a, projeto))

    def test_user_nao_pode_criar_em_projeto_sem_vinculo(self):
        """User não pode criar em projeto sem EquipeProjeto para sua equipe."""
        from ieb.utils.permissoes import user_pode_criar_no_projeto
        outro_proj = Projeto.objects.create(nome='Outro', nome_fant='Outro')
        self.assertFalse(user_pode_criar_no_projeto(self.user_a, outro_proj))


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class ReviewPR9RegressionTests(TestCase):
    """Testes de regressão para fixes do review PR #9."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        # Criar duas equipes distintas
        self.inst_a = Instituicao.objects.create(nome='Org A', sigla='OA')
        self.inst_b = Instituicao.objects.create(nome='Org B', sigla='OB')
        self.equipe_a = Equipe.objects.create(
            nome='Equipe A', cargo='Analista', cpf='44444444444',
            instituicao=self.inst_a,
        )
        self.equipe_b = Equipe.objects.create(
            nome='Equipe B', cargo='Analista', cpf='55555555555',
            instituicao=self.inst_b,
        )
        self.user_a = User.objects.create_user(username='reviewA', password='p')
        self.user_b = User.objects.create_user(username='reviewB', password='p')
        MembroEquipe.objects.create(user=self.user_a, equipe=self.equipe_a)
        MembroEquipe.objects.create(user=self.user_b, equipe=self.equipe_b)

        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.ep_a = EquipeProjeto.objects.create(equipe=self.equipe_a, projeto=projeto)
        self.ep_b = EquipeProjeto.objects.create(equipe=self.equipe_b, projeto=projeto)

        # Rascunho da equipe A
        self.rascunho_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='rascunho',
            descricao='Rascunho Review A',
        )
        # Finalizado da equipe A
        self.finalizado_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='finalizado',
            descricao='Finalizado Review A',
        )

    # --- P1: visibilidade no detalhe ---

    def test_detalhe_rascunho_outra_equipe_bloqueado(self):
        """PR #9 review: user B não vê detalhe de rascunho da equipe A."""
        self.client.force_login(self.user_b)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho_a.pk})
        )
        self.assertEqual(resp.status_code, 403)

    def test_detalhe_finalizado_outra_equipe_permitido(self):
        """PR #9 review: user B vê detalhe de finalizado da equipe A."""
        self.client.force_login(self.user_b)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.finalizado_a.pk})
        )
        self.assertEqual(resp.status_code, 200)

    def test_detalhe_rascunho_propria_equipe_permitido(self):
        """PR #9 review: user A vê detalhe de rascunho da própria equipe."""
        self.client.force_login(self.user_a)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho_a.pk})
        )
        self.assertEqual(resp.status_code, 200)

    # --- P1: visibilidade no monitoramento ---

    def test_monitoramento_nao_admin_nao_ve_rascunho_outra_equipe(self):
        """PR #9 review: monitoramento não mostra rascunho de outra equipe."""
        self.client.force_login(self.user_b)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'Rascunho Review A')

    def test_monitoramento_nao_admin_ve_finalizado_outra_equipe(self):
        """PR #9 review: monitoramento mostra finalizado de outra equipe."""
        self.client.force_login(self.user_b)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        pks = [r.pk for r in resp.context['registros']]
        self.assertIn(self.finalizado_a.pk, pks)

    def test_monitoramento_admin_ve_tudo(self):
        """PR #9 review: admin vê rascunhos e finalizados de todas as equipes."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='revadm', password='p')
        self.client.force_login(admin)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        pks = [r.pk for r in resp.context['registros']]
        self.assertIn(self.rascunho_a.pk, pks)
        self.assertIn(self.finalizado_a.pk, pks)

    # --- P1: reabrir gate ---

    def test_reabrir_admin_sem_equipe_bloqueado(self):
        """PR #9 review: admin sem equipe não pode reabrir."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='revadm2', password='p')
        self.client.force_login(admin)
        resp = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado_a.pk})
        )
        self.assertEqual(resp.status_code, 403)

    # --- P2: criar em projeto sem vínculo ---

    def test_post_projeto_sem_vinculo_bloqueado(self):
        """PR #9 review: POST com projeto sem vínculo não cria registro."""
        self.client.force_login(self.user_a)
        outro_proj = Projeto.objects.create(nome='ReviewProj', nome_fant='ReviewProj')
        before = AtividadeRegistro.objects.filter(projeto=outro_proj).count()
        payload = {
            'projeto': outro_proj.pk,
            'descricao': 'NAO DEVE CRIAR REVIEW PR9',
            'submit_action': 'salvar_rascunho',
        }
        resp = self.client.post(
            reverse('atividade_registro_v2'), payload, HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 200)
        after = AtividadeRegistro.objects.filter(projeto=outro_proj).count()
        self.assertEqual(before, after)
        self.assertFalse(
            AtividadeRegistro.objects.filter(
                descricao='NAO DEVE CRIAR REVIEW PR9'
            ).exists()
        )


from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
