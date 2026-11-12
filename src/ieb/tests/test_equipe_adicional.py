"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.test import Client
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Equipe,
    EquipeProjeto,
    MembroEquipe,
    Instituicao,
    Projeto,
)

@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class EquipeAdicionalUsuariosModalTests(TestCase):
    """G1-T5: modal 'Adicionar equipe adicional' seleciona Django Users.

    Fluxo esperado: organização vinculada ao projeto → Users daquela organização
    via MembroEquipe → persistência em AtividadeRegistro.equipe_adicional por
    conversão User → MembroEquipe → EquipeProjeto.
    """

    def setUp(self):
        User = get_user_model()
        self.client = Client()
        self.projeto = Projeto.objects.create(nome='Projeto G1T5', nome_fant='Projeto G1T5')
        self.outro_projeto = Projeto.objects.create(nome='Outro Projeto G1T5', nome_fant='Outro Projeto G1T5')

        self.org_a = Instituicao.objects.create(nome='Organização Alpha', sigla='ALPHA')
        self.org_b = Instituicao.objects.create(nome='Organização Beta', sigla='BETA')
        self.org_fora = Instituicao.objects.create(nome='Organização Fora', sigla='FORA')

        self.componente = Componente.objects.create(
            nome='Componente G1T5',
            projeto=self.projeto,
            instituicao=self.org_a,
        )
        self.atividade = Atividade.objects.create(nome='Atividade G1T5', componente=self.componente)

        self.autor = self._criar_user_com_equipe(
            username='autor-g1t5',
            first_name='Autora',
            last_name='G1T5',
            instituicao=self.org_a,
            projeto=self.projeto,
            cargo='Autora',
        )
        self.user_alpha = self._criar_user_com_equipe(
            username='alpha-g1t5',
            first_name='Ana',
            last_name='Alpha',
            instituicao=self.org_a,
            projeto=self.projeto,
            cargo='Técnica',
        )
        self.user_beta = self._criar_user_com_equipe(
            username='beta-g1t5',
            first_name='Bruno',
            last_name='Beta',
            instituicao=self.org_b,
            projeto=self.projeto,
            cargo='Coordenador',
        )
        self.user_fora = self._criar_user_com_equipe(
            username='fora-g1t5',
            first_name='Fora',
            last_name='Projeto',
            instituicao=self.org_fora,
            projeto=self.outro_projeto,
            cargo='Fora',
        )

        self.ep_alpha = EquipeProjeto.objects.get(
            projeto=self.projeto,
            equipe=self.user_alpha.membroequipe.equipe,
        )
        self.ep_beta = EquipeProjeto.objects.get(
            projeto=self.projeto,
            equipe=self.user_beta.membroequipe.equipe,
        )

    def _criar_user_com_equipe(self, username, first_name, last_name, instituicao, projeto, cargo):
        User = get_user_model()
        user = User.objects.create_user(
            username=username,
            password='test-pass',
            first_name=first_name,
            last_name=last_name,
            email=f'{username}@example.org',
        )
        equipe = Equipe.objects.create(
            nome=f'{first_name} {last_name}',
            cargo=cargo,
            cpf=f'{user.pk:011d}'[-11:],
            instituicao=instituicao,
        )
        MembroEquipe.objects.create(user=user, equipe=equipe)
        EquipeProjeto.objects.create(equipe=equipe, projeto=projeto)
        return user

    def test_form_tem_modal_organizacao_primeiro_para_adicionar_equipe_adicional(self):
        self.client.force_login(self.autor)

        resp = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')

        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn('Adicionar equipe', html)
        self.assertIn('id="modal-equipe-adicional"', html)
        self.assertIn('id="id_organizacao_equipe_adicional"', html)
        self.assertIn('id="usuarios-equipe-adicional"', html)
        self.assertIn('name="usuarios_adicionais"', html)
        self.assertIn('data-url-projeto-organizacoes=', html)
        self.assertIn('data-url-projeto-usuarios=', html)

    def test_endpoint_organizacoes_retorna_apenas_organizacoes_com_users_vinculados_ao_projeto(self):
        self.client.force_login(self.autor)

        resp = self.client.get(
            '/ieb/ajax/projeto-organizacoes/',
            {'projeto': self.projeto.pk},
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        siglas = {item['sigla'] for item in data}
        self.assertEqual(siglas, {'ALPHA', 'BETA'})
        self.assertNotIn('FORA', siglas)

    def test_endpoint_usuarios_filtra_por_organizacao_e_projeto(self):
        self.client.force_login(self.autor)

        resp = self.client.get(
            '/ieb/ajax/projeto-usuarios/',
            {'projeto': self.projeto.pk, 'instituicao': self.org_a.pk},
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        user_ids = {item['user_id'] for item in data}
        self.assertIn(self.autor.pk, user_ids)
        self.assertIn(self.user_alpha.pk, user_ids)
        self.assertNotIn(self.user_beta.pk, user_ids)
        self.assertNotIn(self.user_fora.pk, user_ids)
        alpha_item = next(item for item in data if item['user_id'] == self.user_alpha.pk)
        self.assertEqual(alpha_item['equipe_projeto_id'], self.ep_alpha.pk)
        self.assertIn('Ana Alpha', alpha_item['label'])
        self.assertIn('ALPHA', alpha_item['label'])

    def test_salvar_rascunho_com_usuarios_adicionais_preserva_descricao_livre(self):
        self.client.force_login(self.autor)
        descricao_livre = 'Texto livre digitado pelo usuário; não pode receber equipe adicional.'

        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {
                'projeto': self.projeto.pk,
                'descricao': descricao_livre,
                'usuarios_adicionais': [self.user_alpha.pk, self.user_beta.pk],
                'submit_action': 'salvar_rascunho',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        registro = AtividadeRegistro.objects.get(descricao=descricao_livre)
        self.assertEqual(registro.descricao, descricao_livre)
        self.assertCountEqual(
            list(registro.equipe_adicional.values_list('pk', flat=True)),
            [self.ep_alpha.pk, self.ep_beta.pk],
        )
        html = resp.content.decode()
        textarea_start = html.index('id="id_descricao"')
        textarea_end = html.index('</textarea>', textarea_start)
        descricao_textarea = html[textarea_start:textarea_end]
        self.assertIn(descricao_livre, descricao_textarea)
        self.assertNotIn('Ana Alpha', descricao_textarea)
        self.assertNotIn('Bruno Beta', descricao_textarea)

    def test_finalizar_com_usuarios_adicionais_converte_e_ignora_user_de_outro_projeto(self):
        self.client.force_login(self.autor)
        descricao_livre = 'Finalização com usuários adicionais sem contaminar descrição do texto livre que deve ter mais de oitenta caracteres.'

        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {
                'projeto': self.projeto.pk,
                'componente': self.componente.pk,
                'atividade': self.atividade.pk,
                'data_inicio': '2026-06-11',
                'data_final': '2026-06-11',
                'local': 'Aldeia Teste',
                'descricao': descricao_livre,
                'email_organizacao': 'teste@example.org',
                'usuarios_adicionais': [self.user_alpha.pk, self.user_fora.pk],
                'submit_action': 'finalizar',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao=descricao_livre)
        self.assertEqual(registro.descricao, descricao_livre)
        self.assertCountEqual(
            list(registro.equipe_adicional.values_list('pk', flat=True)),
            [self.ep_alpha.pk],
        )


# ─────────────────────────────────────────────────────────────────────────────
# G2 — Testes para _salvar_indicadores (helper de persistência)
# ─────────────────────────────────────────────────────────────────────────────


