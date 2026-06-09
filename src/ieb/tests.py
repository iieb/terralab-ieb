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

    def test_listagem_exibe_em_dash_para_registro_sem_autor(self):
        self._criar_registro(usuario=None, descricao='Registro legado sem autor')
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        self.assertInHTML(
            '<td class="cell-muted">—</td>',
            response.content.decode(),
        )
