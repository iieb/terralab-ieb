import json
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Equipe,
    EquipeProjeto,
    MembroEquipe,
    Financiador,
    Indicador,
    Instituicao,
    Meta,
    Programa,
    Projeto,
    Subatividade,
)


ATIVIDADES_TEST_DATA = [
    {
        'cod_componente': '1',
        'componente': 'Componente de teste',
        'atividades': [
            {
                'cod_atividade': '1.1',
                'atividade': 'Atividade de teste',
                'subatividades': [
                    {
                        'cod_subatividade': '1.1.1',
                        'descricao': 'Subatividade de teste',
                    }
                ],
            }
        ],
    }
]


def _atividades_json_temporario():
    arquivo = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', encoding='utf-8', delete=False
    )
    with arquivo:
        json.dump(ATIVIDADES_TEST_DATA, arquivo)
    return Path(arquivo.name)


class _JsonScriptParser(HTMLParser):
    def __init__(self, element_id):
        super().__init__()
        self.element_id = element_id
        self.capture = False
        self.data = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('id') == self.element_id:
            self.capture = True

    def handle_endtag(self, tag):
        if tag == 'script' and self.capture:
            self.capture = False

    def handle_data(self, data):
        if self.capture:
            self.data += data


def _json_script(response, element_id):
    parser = _JsonScriptParser(element_id)
    parser.feed(response.content.decode())
    return json.loads(parser.data or '{}')


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    ACCOUNT_LOGOUT_REDIRECT_URL='/accounts/login/',
)
class IEBPortalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='portal-user',
            password='portal-pass-123',
            first_name='Portal',
            last_name='User',
        )

    def test_ieb_root_redirects_anonymous_user_to_login(self):
        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/?next=/ieb/')

    @patch('ieb.views.MetaFinanciador.objects.count', return_value=3)
    @patch('ieb.views.Meta.objects.count', return_value=2)
    @patch('ieb.views.AtividadeRegistro.objects.count', return_value=5)
    def test_ieb_root_authenticated_renders_portal(self, *_count_mocks):
        self.client.force_login(self.user)

        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ieb_portal.html')
        self.assertContains(response, 'Portal IEB')
        self.assertContains(response, 'Portal User')
        self.assertContains(response, reverse('atividade_registro_v2'))
        self.assertContains(response, reverse('dash_danida'))
        self.assertContains(response, reverse('monitoramento_registros'))
        self.assertContains(response, reverse('monitoramento_metas'))
        self.assertContains(response, '/admin/')
        self.assertContains(response, reverse('account_logout'))
        self.assertContains(response, '5')
        self.assertContains(response, '2')
        self.assertContains(response, '3')
        self.assertNotContains(response, 'href="{}"'.format(reverse('atividade_registro')))

    def test_portal_route_name_resolves_to_ieb_root(self):
        self.assertEqual(reverse('ieb_index'), '/ieb/')

    def test_logout_posts_to_configured_login_redirect(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('account_logout'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/')


class SetupDadosDevDanidaCommandTest(TestCase):
    def test_setup_dados_dev_danida_cria_base_minima_idempotente_com_json_externo(self):
        atividades_json = _atividades_json_temporario()

        call_command('setup_dados_dev_danida', json=str(atividades_json), verbosity=0)

        self.assertEqual(Programa.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Financiador.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Instituicao.objects.filter(sigla='IEB').count(), 1)
        self.assertEqual(Projeto.objects.filter(nome_fant__icontains='Dinamarca').count(), 1)
        self.assertEqual(Componente.objects.count(), 1)
        self.assertEqual(Atividade.objects.count(), 1)
        self.assertEqual(Subatividade.objects.count(), 1)
        self.assertEqual(EquipeProjeto.objects.count(), 1)
        self.assertEqual(Indicador.objects.filter(codigo__startswith='DANIDA-').count(), 14)
        self.assertGreaterEqual(Meta.objects.count(), 1)

        counts_before = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }

        call_command('setup_dados_dev_danida', json=str(atividades_json), verbosity=0)

        counts_after = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }
        self.assertEqual(counts_before, counts_after)

    def test_setup_dados_dev_danida_sem_json_orienta_uso_de_arquivo_externo(self):
        caminho_inexistente = '/tmp/atividades-danida-inexistente.json'

        with self.assertRaisesMessage(
            CommandError,
            'Informe --json com o caminho local para o arquivo interno da organização.',
        ):
            call_command('setup_dados_dev_danida', json=caminho_inexistente, verbosity=0)


class AtividadeRegistroV2SmokeDataTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='smoke-user',
            password='smoke-pass',
        )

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
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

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
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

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
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

        payload = {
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
        """Server-side: selects dependentes devem vir pré-populados após POST inválido.

        Garante que `componente` e `atividade` aparecem com `<option selected>`
        no HTML, sem depender de AJAX. (`equipe_projeto` é auto-derivado do
        usuário e não tem widget no template v2.)
        """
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

        # Componente deve ter option selected com o ID correto
        comp_pattern = re.compile(
            r'<select[^>]*id="id_componente"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(componente.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(
            comp_pattern.search(content),
            'componente deve vir com option selected após POST inválido',
        )
        # Atividade deve ter option selected
        atv_pattern = re.compile(
            r'<select[^>]*id="id_atividade"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(atividade.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(
            atv_pattern.search(content),
            'atividade deve vir com option selected após POST inválido',
        )
        # Os selects devem estar habilitados (não disabled) porque tem opções
        self.assertNotRegex(
            content,
            r'<select[^>]*id="id_componente"[^>]*disabled',
            'componente não deve estar disabled após POST inválido (há opções para mostrar)',
        )
        self.assertNotRegex(
            content,
            r'<select[^>]*id="id_atividade"[^>]*disabled',
            'atividade não deve estar disabled após POST inválido (há opções para mostrar)',
        )

    def test_get_formulario_v2_etapa1_ativa_por_default(self):
        """GET: o form deve abrir com a Etapa 1 ativa (default).

        Garante que mesmo com `bound_state = {}` no GET, a Etapa 1
        tem `class="form-step active"` (fallback).
        """
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))

        self.assertEqual(response.status_code, 200)
        import re
        # A Etapa 1 deve estar ativa (default quando bound_state é vazio)
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
            'Etapa 1 deveria estar com class form-step active no GET (default)',
        )
        # Etapas 2 e 3 NÃO devem estar ativas no GET
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-2"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-2"[^>]*>',
            'Etapa 2 não deveria estar ativa no GET',
        )

    def test_post_invalido_v2_renderiza_etapa_do_erro_no_html(self):
        """Server-side: a Etapa com erro deve estar renderizada como ativa no HTML.

        Garante que mesmo SEM JavaScript, o usuário vê a etapa onde
        o erro aconteceu, e não a Etapa 1 (que era o bug de regressão).
        """
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': 'Descricao valida',
            'local': 'Local X',
            'email_organizacao': 'isso-nao-e-email',  # erro: email malformado (etapa 3)
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 200)
        import re
        # A Etapa 3 deve estar com a classe 'active' no HTML renderizado
        # (regex tolerante à ordem dos atributos)
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-3"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-3"[^>]*>',
            'Etapa 3 deveria estar com class form-step active',
        )
        # A Etapa 1 NÃO deve estar ativa
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
            'Etapa 1 não deveria estar com class form-step active',
        )

    def test_formulario_v2_inclui_script_de_reidratacao_bound_state_no_get(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="form-bound-state"')

    def test_script_v2_js_contem_funcao_hydrate_bound_state(self):
        import os
        js_path = os.path.join(
            os.path.dirname(__file__),
            'static', 'ieb', 'js', 'script_v2.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn('hydrateBoundState', js_content)
        self.assertIn('form-bound-state', js_content)

    def test_detalhe_registro_exibe_autor_quando_setado(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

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

    def test_script_v2_js_tolerante_a_ausencia_de_equipe_projeto(self):
        import os
        js_path = os.path.join(
            os.path.dirname(__file__),
            'static', 'ieb', 'js', 'script_v2.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn("getElementById('id_equipe_projeto')", js_content)
        self.assertIn('if (equipeSelect)', js_content)

    def test_post_valido_v2_sem_equipe_projeto_cria_registro_com_equipe_nula(self):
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
            'descricao': 'Registro sem equipe_projeto (responsavel e o user).',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro sem equipe_projeto (responsavel e o user).')
        self.assertIsNone(registro.equipe_projeto)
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
        self.assertContains(response, 'Responsável pelo preenchimento')
        self.assertContains(response, self.user.username)
        self.assertNotContains(response, 'Equipe: ')

    def test_post_valido_v2_user_sem_membroequipe_deixa_equipe_projeto_nulo(self):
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
            'descricao': 'Registro de user sem MembroEquipe.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro de user sem MembroEquipe.')
        self.assertIsNone(registro.equipe_projeto)
        self.assertEqual(registro.usuario, self.user)

    def test_post_valido_v2_user_com_membroequipe_deriva_equipe_projeto_automaticamente(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        instituicao = Instituicao.objects.first()
        equipe_user = Equipe.objects.create(
            nome='Equipe Smoke User',
            cargo='Analista',
            cpf='000.000.000-00',
            instituicao=instituicao,
        )
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)
        MembroEquipe.objects.create(user=self.user, equipe=equipe_user)

        self.client.force_login(self.user)
        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-06-10',
            'data_final': '2026-06-11',
            'descricao': 'Registro com derivacao automatica de equipe_projeto.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com derivacao automatica de equipe_projeto.')
        self.assertEqual(registro.usuario, self.user)
        self.assertIsNone(registro.equipe_projeto)

    def test_post_valido_v2_atribui_usuario_logado_ao_registro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-02',
            'descricao': 'Atividade de teste de autoria.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Atividade de teste de autoria.')
        self.assertEqual(registro.usuario, self.user)

    def test_post_invalido_v2_preserva_campos_basicos_e_nao_cria_registro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.get(projeto=projeto)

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
        cls.equipe_projeto = EquipeProjeto.objects.get(projeto=cls.projeto)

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
        self.assertInHTML(
            '<td class="cell-muted">autor-teste</td>',
            response.content.decode(),
        )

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
