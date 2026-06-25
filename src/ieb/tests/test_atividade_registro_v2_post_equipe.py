"""Testes extraídos de test_atividade_registro_v2.py — Fase 1, T2.

POST válido: derivação de equipe, atribuição de usuário, detalhe.
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    EquipeProjeto,
    Projeto,
)
from .helpers import (
    _atividades_json_temporario,
    _metas_json_temporario,
    _vincular_usuario_equipe,
)


class AtividadeRegistroV2PostEquipeTest(TestCase):
    """POST válido: equipe derivada, usuário atribuído, detalhe."""

    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='smoke-user', password='smoke-pass')
        _vincular_usuario_equipe(cls.user)

    def test_detalhe_registro_exibe_autor_quando_setado(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        registro = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=componente,
            atividade=atividade,
            equipe_projeto=equipe_projeto,
            data_inicio='2026-04-01',
            data_final='2026-04-02',
            descricao='Registro de teste de autoria no detalhe.',
            local='Local de teste',
            email_organizacao='autor@example.org',
            usuario=self.user,
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_detalhe', kwargs={'pk': registro.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.username)

    def test_post_valido_v2_sem_equipe_projeto_deriva_automático(self):
        """D2 G1: user com equipe → equipe_projeto derivado automaticamente."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-05-01',
            'data_final': '2026-05-02',
            'descricao': 'Registro com equipe derivada automaticamente a partir do vinculo do usuario com o projeto.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com equipe derivada automaticamente a partir do vinculo do usuario com o projeto.')
        self.assertIsNotNone(registro.equipe_projeto)
        self.assertEqual(registro.usuario, self.user)

    def test_template_v2_nao_renderiza_select_equipe_projeto_e_mostra_responsavel(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="id_equipe_projeto"')
        self.assertContains(response, 'Você está registrando como')

    def test_detalhe_registro_exibe_responsavel_pelo_preenchimento_sem_equipe(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        registro = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=componente,
            atividade=atividade,
            equipe_projeto=None,
            data_inicio='2026-04-10',
            data_final='2026-04-11',
            descricao='Registro com responsavel User e sem equipe_projeto.',
            local='Local de teste',
            email_organizacao='autor@example.org',
            usuario=self.user,
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_detalhe', kwargs={'pk': registro.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Preenchido por:')
        self.assertContains(response, self.user.username)
        self.assertNotContains(response, 'Equipe: ')

    def test_post_valido_v2_user_com_equipe_tem_equipe_projeto_preenchido(self):
        """D2 G1: user com MembroEquipe sempre gera equipe_projeto preenchido."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-06-01',
            'data_final': '2026-06-02',
            'descricao': 'Registro de user com MembroEquipe D2 com descricao suficientemente longa para passar validacao.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro de user com MembroEquipe D2 com descricao suficientemente longa para passar validacao.')
        self.assertIsNotNone(registro.equipe_projeto)
        self.assertEqual(registro.usuario, self.user)

    def test_post_valido_v2_user_com_membroequipe_deriva_equipe_projeto_automaticamente(self):
        """D2 G1: user com MembroEquipe + EquipeProjeto → equipe_projeto derivado."""
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        self.client.force_login(self.user)
        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-06-10',
            'data_final': '2026-06-11',
            'descricao': 'Registro com derivacao automatica de equipe_projeto a partir do vinculo do usuario.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com derivacao automatica de equipe_projeto a partir do vinculo do usuario.')
        self.assertEqual(registro.usuario, self.user)
        self.assertIsNotNone(registro.equipe_projeto)

    def test_post_valido_v2_atribui_usuario_logado_ao_registro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-02',
            'descricao': 'Atividade de teste de autoria com descrição longa para validar tamanho mínimo exigido de oitenta caracteres.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Atividade de teste de autoria com descrição longa para validar tamanho mínimo exigido de oitenta caracteres.')
        self.assertEqual(registro.usuario, self.user)


from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
