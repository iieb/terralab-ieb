"""Form V2 — criar rascunho e finalizar (botões Salvar Rascunho / Finalizar)."""

from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Indicador,
    Meta,
    Projeto,
    Pessoas,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe


class FormV2CriarRascunhoFinalizarTest(TestCase):
    """Cobre os botões 'Salvar Rascunho' e 'Finalizar' do form v2."""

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
            username='autor-v2', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        _vincular_usuario_equipe(cls.user)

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

    def _payload_valido(self):
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        atv = Atividade.objects.filter(componente__projeto=projeto).first()
        return {
            'projeto': str(projeto.pk),
            'componente': str(comp.pk),
            'atividade': str(atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.',
            'local': 'L',
            'email_organizacao': 'a@b.com',
        }

    def test_post_botao_salvar_rascunho_cria_rascunho_sem_finalizar(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.')
        self.assertEqual(reg.status, 'rascunho')
        self.assertIsNone(reg.finalizado_em)

    def test_post_botao_salvar_rascunho_ficou_no_form_v2_com_mensagem(self):
        """A1 v2: Salvar Rascunho → 200 (no form v2) com mensagem de sucesso."""
        from django.contrib.messages import get_messages
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        messages = list(get_messages(r.wsgi_request))
        self.assertTrue(any('Rascunho salvo' in str(m) for m in messages))

    def test_post_botao_finalizar_cria_finalizado(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['descricao'] = 'Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.')
        self.assertEqual(reg.status, 'finalizado')

    def test_post_sem_botao_continua_sendo_rascunho(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['descricao'] = 'Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.')
        self.assertEqual(reg.status, 'rascunho')

    def test_salvar_rascunho_aceita_payload_minimo_com_projeto(self):
        """A1 v2: salvar_rascunho aceita payload mínimo (só projeto)."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        payload = {
            'projeto': str(projeto.pk),
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')
        self.assertEqual(reg.projeto_id, projeto.pk)
        self.assertIsNone(reg.componente_id)
        self.assertIsNone(reg.atividade_id)
        self.assertIsNone(reg.data_inicio)
        self.assertIsNone(reg.data_final)
        self.assertIn(reg.email_organizacao, ['', None])
        self.assertIn(reg.descricao, ['', None])

    def test_salvar_rascunho_aceita_payload_sem_email_nem_descricao(self):
        """A1 v2: salvar_rascunho sem campos obrigatórios (mas com projeto)."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        payload = {
            'projeto': str(projeto.pk),
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')
        self.assertIn(reg.email_organizacao, ['', None])

    def test_salvar_rascunho_aceita_datas_invertidas(self):
        """A1 v2: rascunho aceita data_inicio > data_final sem rejeitar."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        payload = {
            'projeto': str(projeto.pk),
            'componente': str(comp.pk),
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')

    def test_finalizar_ainda_exige_email_obrigatorio(self):
        """A1 v2: finalizar mantém validação completa."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        del payload['email_organizacao']
        payload['descricao'] = 'desc-sem-email'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'email_organizacao')
        self.assertEqual(AtividadeRegistro.objects.count(), 0)

    def test_finalizar_rejeita_datas_invertidas(self):
        """A1 v2: finalizar mantém validação de data_final >= data_inicio."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['data_inicio'] = '2026-02-10'
        payload['data_final'] = '2026-02-01'
        payload['descricao'] = 'desc-datas-inv'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(AtividadeRegistro.objects.count(), 0)
