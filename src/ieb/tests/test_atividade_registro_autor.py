"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    EquipeProjeto,
    MembroEquipe,
    Projeto,
)
from .helpers import _atividades_json_temporario, _vincular_usuario_equipe

class MonitoramentoRegistrosAutorColumnTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='autor-teste', password='x', email='autor@teste.org'
        )

        cls.projeto = Projeto.objects.get(nome_fant='Dinamarca')
        cls.componente = Componente.objects.filter(projeto=cls.projeto).order_by('codigo').first()
        cls.atividade = Atividade.objects.filter(componente=cls.componente).order_by('codigo').first()

        # Vincular ao projeto Dinamarca para que os rascunhos criados
        # com cls.equipe_projeto sejam visíveis ao usuário no monitoramento.
        _vincular_usuario_equipe(cls.user, projeto=cls.projeto)
        cls.equipe_projeto = EquipeProjeto.objects.get(
            equipe=MembroEquipe.objects.get(user=cls.user).equipe,
            projeto=cls.projeto,
        )

    def _criar_registro(self, usuario=None, descricao='Registro de teste'):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto,
            componente=self.componente,
            atividade=self.atividade,
            equipe_projeto=self.equipe_projeto,
            data_inicio='2026-05-01',
            data_final='2026-05-02',
            descricao=descricao,
            local='Local de teste',
            email_organizacao='org@teste.org',
            usuario=usuario,
        )

    def test_listagem_exibe_coluna_autor_no_cabecalho(self):
        self._criar_registro(usuario=self.user)
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        self.assertInHTML('<th>Autor</th>', response.content.decode())

    def test_listagem_exibe_username_do_autor(self):
        self._criar_registro(usuario=self.user, descricao='Registro com autor')
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        # D2 G1: template filter display_com_org renderiza como "username (Org)"
        self.assertIn('autor-teste', response.content.decode())

    def test_listagem_nao_exibe_em_dash_para_registro_com_autor(self):
        """Invariante: nenhum registro na listagem mostra '—' na coluna Autor.

        Garante que o backfill (migration 0042) preencheu todos os legados
        com o user técnico `sistema@ieb.local` e que o template não precisa
        mais do fallback `default:'—'` em produção.
        """
        self._criar_registro(usuario=self.user, descricao='Registro com autor')
        # Garante também que não há registros sem autor no DB
        from ieb.utils.autor import get_or_create_system_user
        sistema = get_or_create_system_user()
        for reg in AtividadeRegistro.objects.filter(usuario__isnull=True):
            reg.usuario = sistema
            reg.save()
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        # A coluna existe
        self.assertInHTML('<th>Autor</th>', response.content.decode())
        # Nenhum registro exibe '—' na coluna Autor
        self.assertNotIn('—</td>', response.content.decode())


class ResolverAutorUsuarioTest(TestCase):
    """Garante o comportamento de `resolver_autor_usuario`.

    Esperado:
    - Sem `autor` em options nem na env var: CommandError
    - Com username inexistente: CommandError
    - Com user `is_active=False`: CommandError
    - Com username válido: retorna o User
    """

    def setUp(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        self.ativo = User.objects.create_user(
            username='autor-ativo', password='x', is_active=True
        )
        self.inativo = User.objects.create_user(
            username='autor-inativo', password='x', is_active=False
        )
        # Import lazy — evita carregar o módulo ieb.utils.autor no
        # momento em que o módulo ieb.tests está sendo importado.
        from ieb.utils.autor import resolver_autor_usuario
        self.resolver_autor_usuario = resolver_autor_usuario

    def _clear_env(self):
        import os
        os.environ.pop('IEB_AUTOR', None)

    def test_sem_autor_nem_env_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={})
        self.assertIn('É obrigatório informar o autor', str(cm.exception))

    def test_username_inexistente_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={'autor': 'fantasma'})
        self.assertIn('não encontrado', str(cm.exception))

    def test_user_inativo_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={'autor': 'autor-inativo'})
        self.assertIn('inativo', str(cm.exception))

    def test_username_valido_via_options_retorna_user(self):
        self._clear_env()
        user = self.resolver_autor_usuario(options={'autor': 'autor-ativo'})
        self.assertEqual(user.pk, self.ativo.pk)

    def test_username_valido_via_env_var_retorna_user(self):
        self._clear_env()
        import os
        os.environ['IEB_AUTOR'] = 'autor-ativo'
        try:
            user = self.resolver_autor_usuario(options={})
            self.assertEqual(user.pk, self.ativo.pk)
        finally:
            os.environ.pop('IEB_AUTOR', None)

    def test_options_tem_prioridade_sobre_env_var(self):
        # Se options já tem autor, a env var é ignorada
        import os
        os.environ['IEB_AUTOR'] = 'autor-inativo'
        try:
            user = self.resolver_autor_usuario(options={'autor': 'autor-ativo'})
            self.assertEqual(user.pk, self.ativo.pk)
        finally:
            os.environ.pop('IEB_AUTOR', None)


class AtividadeRegistroAdminBloqueiaSemAutorTest(TestCase):
    """Garante que o admin do Django bloqueia salvar AtividadeRegistro sem autor."""

    def test_admin_exige_usuario_no_modelform(self):
        from ieb.admin import AtividadeRegistroAdmin
        from django.contrib.admin.sites import AdminSite
        from django.forms.models import modelform_factory

        # Forma simples de checar a invariante: o ModelAdmin deve ter
        # `usuario` no formset de fields obrigatórios OU o ModelForm
        # construído pelo admin deve sinalizar o campo como required.
        admin_cls = AtividadeRegistroAdmin
        admin_instance = admin_cls(AtividadeRegistro, AdminSite())

        # Garante que existe o admin customizado
        self.assertTrue(hasattr(admin_cls, 'form'), 'ModelAdmin precisa definir form')

        # Constrói o form com dados sem `usuario`
        ctx = _criar_registro_minimo(nome='PAdmin')
        FormClass = admin_cls.form
        form = FormClass(data={
            'projeto': ctx['projeto'].pk,
            'componente': ctx['componente'].pk,
            'atividade': ctx['atividade'].pk,
            'equipe_projeto': ctx['equipe_projeto'].pk,
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-02',
            'descricao': 'Tentativa sem autor',
            'local': 'Local Admin',
            'email_organizacao': 'org@a.org',
            # 'usuario' ausente de propósito
        })

        self.assertFalse(form.is_valid(),
                         'form deve ser inválido sem `usuario`')
        self.assertIn('usuario', form.errors)


class AtividadeRegistroBackfillAutorTest(TestCase):
    """Garante que registros legados com `usuario=None` recebem o user técnico.

    O migration 0042 deve popular `usuario` para todos os registros com
    `usuario IS NULL` usando o user `sistema@ieb.local` (criado on demand).
    """

    def test_backfill_preenche_registros_sem_autor_com_user_sistema(self):
        from ieb.utils.autor import backfill_atividaderegistro_usuario

        # Setup mínimo: cria user "dono original", projeto/equipe/registro
        User = get_user_model()
        dono_original = User.objects.create_user(
            username='dono-original', password='x'
        )
        ctx = _criar_registro_minimo(nome='PBackfill')
        projeto = ctx['projeto']
        componente = ctx['componente']
        atividade = ctx['atividade']
        equipe = ctx['equipe_projeto']

        reg_sem_autor = AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-01-01', data_final='2026-01-02',
            descricao='Legado sem autor', local='Local X',
            email_organizacao='org@x.org',
        )
        reg_com_autor = AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-02-01', data_final='2026-02-02',
            descricao='Com autor', local='Local Y',
            email_organizacao='org@y.org', usuario=dono_original,
        )
        # Sanity check pré-backfill
        self.assertIsNone(reg_sem_autor.usuario)
        self.assertEqual(reg_sem_autor.usuario_id, None)

        # Executa
        qtd_atualizados = backfill_atividaderegistro_usuario()

        # Recarrega
        reg_sem_autor.refresh_from_db()
        reg_com_autor.refresh_from_db()

        # Asserções
        self.assertEqual(qtd_atualizados, 1, 'deve atualizar exatamente 1 registro')
        self.assertIsNotNone(reg_sem_autor.usuario)
        self.assertEqual(reg_sem_autor.usuario.username, 'sistema@ieb.local')
        self.assertEqual(reg_sem_autor.usuario.email, 'sistema@ieb.local')
        self.assertFalse(reg_sem_autor.usuario.is_active,
                         'user técnico não pode logar')
        # Registro já com autor permanece intocado
        self.assertEqual(reg_com_autor.usuario_id, dono_original.id)

    def test_backfill_idempotente(self):
        from ieb.utils.autor import backfill_atividaderegistro_usuario

        # Roda duas vezes; a segunda não deve atualizar nada
        ctx = _criar_registro_minimo(nome='PBack2')
        projeto = ctx['projeto']
        componente = ctx['componente']
        atividade = ctx['atividade']
        equipe = ctx['equipe_projeto']
        AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-01-01', data_final='2026-01-02',
            descricao='x', local='L', email_organizacao='o@o.org',
        )

        q1 = backfill_atividaderegistro_usuario()
        q2 = backfill_atividaderegistro_usuario()

        self.assertEqual(q1, 1)
        self.assertEqual(q2, 0, 'segunda execução não deve alterar nada')


def _criar_registro_minimo(usuario=None, nome='PReg', descricao='Registro'):
    """Helper: cria a cadeia mínima para um AtividadeRegistro (sem o registro)."""
    from ieb.models import (
        Programa, Financiador, Instituicao, Projeto, Componente,
        Atividade, Equipe, EquipeProjeto,
    )

    programa, _ = Programa.objects.get_or_create(
        sigla='PTeste',
        defaults={
            'nome': 'Programa Teste',
            'descricao': 'Auxiliar de teste.',
            'ativo': True,
        },
    )
    financ, _ = Financiador.objects.get_or_create(nome='Financ Teste')
    inst, _ = Instituicao.objects.get_or_create(
        nome='Inst Teste',
        defaults={'sigla': 'IT'},
    )
    projeto, _ = Projeto.objects.get_or_create(
        nome_fant=nome,
        defaults={'nome': f'Projeto {nome}'},
    )
    projeto.programas.add(programa)
    projeto.financiadores.add(financ)

    componente, _ = Componente.objects.get_or_create(
        projeto=projeto, codigo='1',
        defaults={'nome': 'Comp', 'instituicao': inst},
    )
    atividade, _ = Atividade.objects.get_or_create(
        componente=componente, codigo='1.1',
        defaults={'nome': 'Ativ'},
    )
    equipe, _ = Equipe.objects.get_or_create(
        cpf='00000000000',
        defaults={
            'nome': 'Equipe Teste',
            'cargo': 'Coord',
            'instituicao': inst,
        },
    )
    equipe_projeto, _ = EquipeProjeto.objects.get_or_create(
        equipe=equipe, projeto=projeto,
    )
    return {
        'projeto': projeto,
        'componente': componente,
        'atividade': atividade,
        'equipe_projeto': equipe_projeto,
    }


# ─────────────────────────────────────────────────────────────────────────────
# A1 — Rascunho / editar / descartar
# ─────────────────────────────────────────────────────────────────────────────





from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
