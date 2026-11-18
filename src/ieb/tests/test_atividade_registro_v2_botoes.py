"""Testes extraídos de test_atividade_registro_v2.py — Fase 1, T2.

Botões do template v2 (A1).
"""

import json
import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe


class AtividadeRegistroV2BotoesA1Test(TestCase):
    """A1 v2: confere que o template v2 tem os botões certos em cada etapa."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='botoes-user', password='x')
        _vincular_usuario_equipe(cls.user)

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def test_form_v2_passo_1_tem_botao_salvar_rascunho(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('value="salvar_rascunho"', r.content.decode())
        self.assertIn('formnovalidate', r.content.decode())

    def test_form_v2_passo_3_tem_botao_finalizar_e_enviar(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('value="finalizar"', r.content.decode())
        self.assertIn('Finalizar e Enviar', r.content.decode())

    def test_form_v2_nao_tem_botao_antigo_salvar_registro(self):
        """T9/T2b — nome antigo foi removido"""
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertNotIn('Salvar registro', r.content.decode())


from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
