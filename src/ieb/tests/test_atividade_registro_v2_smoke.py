"""Testes extraídos de test_atividade_registro_v2.py — Fase 1, T2.

Smoke tests: GET/render, AJAX endpoints, POST inválido (preservação de dados).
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
    Subatividade,
)
from .helpers import (
    _atividades_json_temporario,
    _json_script,
    _metas_json_temporario,
    _vincular_usuario_equipe,
)


class AtividadeRegistroV2SmokeTest(TestCase):
    """GET/render, endpoints AJAX, POST inválido — preservação de dados."""

    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='smoke-user', password='smoke-pass')
        _vincular_usuario_equipe(cls.user)

    def test_formulario_v2_abre_e_renderiza_projeto(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dinamarca')
        self.assertContains(response, 'data-url-componentes')
        self.assertContains(response, 'data-url-atividades')
        self.assertContains(response, 'data-url-equipes')
        self.assertContains(response, 'data-url-indicadores')

    def test_endpoints_ajax_retornam_dados_minimos_do_formulario_v2(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        componentes_response = self.client.get(reverse('load_componentes'), {'projeto': projeto.pk})
        self.assertEqual(componentes_response.status_code, 200)
        self.assertGreaterEqual(len(componentes_response.json()), 1)

        atividades_response = self.client.get(reverse('load_atividades'), {'componente': componente.pk})
        self.assertEqual(atividades_response.status_code, 200)
        self.assertGreaterEqual(len(atividades_response.json()), 1)

        equipes_response = self.client.get(reverse('load_equipes'), {'projeto': projeto.pk})
        self.assertEqual(equipes_response.status_code, 200)
        self.assertGreaterEqual(len(equipes_response.json()), 1)

        indicadores_response = self.client.get(
            reverse('load_indicadores'),
            {'projeto': projeto.pk, 'atividade': atividade.pk},
        )
        self.assertEqual(indicadores_response.status_code, 200)
        self.assertGreaterEqual(len(indicadores_response.json()), 1)

    def test_post_invalido_v2_preserva_projeto_e_email_no_html(self):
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
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preservada.',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertInHTML(
            f'<option value="{projeto.pk}" selected>{projeto.nome}</option>',
            html,
        )
        self.assertContains(response, 'value="preservar@example.org"')

    def test_post_invalido_v2_expoe_estado_bound_para_javascript(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        subatividade = Subatividade.objects.filter(atividade=atividade).first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'subatividade': subatividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'equipe_adicional': [equipe_projeto.pk],
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preservada.',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        bound_state = _json_script(response, 'form-bound-state')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(bound_state['projeto'], str(projeto.pk))
        self.assertEqual(bound_state['componente'], str(componente.pk))
        self.assertEqual(bound_state['atividade'], str(atividade.pk))
        self.assertEqual(bound_state['subatividade'], str(subatividade.pk))
        self.assertEqual(bound_state['equipe_projeto'], str(equipe_projeto.pk))
        self.assertEqual(bound_state['equipe_adicional'], [str(equipe_projeto.pk)])

    def test_post_invalido_v2_expoe_etapa_do_primeiro_erro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'submit_action': 'finalizar',
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': '',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        bound_state = _json_script(response, 'form-bound-state')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(bound_state['step'], 2)

    def test_post_invalido_v2_renderiza_selects_com_valores_preservados(self):
        """Server-side: selects dependentes devem vir pré-populados após POST inválido."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': 'Descricao valida',
            'local': 'Local X',
            'email_organizacao': 'isso-nao-e-email',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        import re

        comp_pattern = re.compile(
            r'<select[^>]*id="id_componente"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(componente.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(comp_pattern.search(content))
        atv_pattern = re.compile(
            r'<select[^>]*id="id_atividade"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(atividade.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(atv_pattern.search(content))
        self.assertNotRegex(content, r'<select[^>]*id="id_componente"[^>]*disabled')
        self.assertNotRegex(content, r'<select[^>]*id="id_atividade"[^>]*disabled')

    def test_get_formulario_v2_etapa1_ativa_por_default(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(response.status_code, 200)
        import re
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
        )
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-2"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-2"[^>]*>',
        )

    def test_post_invalido_v2_renderiza_etapa_do_erro_no_html(self):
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
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': 'Descricao valida',
            'local': 'Local X',
            'email_organizacao': 'isso-nao-e-email',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 200)
        import re
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-3"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-3"[^>]*>',
        )
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
        )

    def test_formulario_v2_inclui_script_de_reidratacao_bound_state_no_get(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="form-bound-state"')

    def test_script_v2_js_contem_funcao_hydrate_bound_state(self):
        import os
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'static', 'ieb', 'js', 'v2', 'hydration.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()
        self.assertIn('hydrateBoundState', js_content)
        self.assertIn('readBoundState', js_content)

    def test_script_v2_js_tolerante_a_ausencia_de_equipe_projeto(self):
        import os
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'static', 'ieb', 'js', 'v2', 'equipe-adicional.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()
        self.assertIn("getElementById('id_equipe_projeto')", js_content)
        self.assertIn('if (!select)', js_content)

    def test_post_invalido_v2_preserva_campos_basicos_e_nao_cria_registro(self):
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
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preenchida no smoke test.',
            'local': 'Local de smoke test',
            'email_organizacao': 'organizacao@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A data final não pode ser anterior à data de início.')
        self.assertContains(response, 'Descrição preenchida no smoke test.')
        self.assertEqual(AtividadeRegistro.objects.count(), 0)


from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
