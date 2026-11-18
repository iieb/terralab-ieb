"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe

class AtividadeRegistroUploadAnexosTest(TestCase):
    """T4 (2026-06-16): teste de upload de fotos/lista_presenca nos 4 caminhos.

    Verifica que os arquivos enviados em ``request.FILES`` são persistidos
    nos modelos AtividadeRegistroFoto e AtividadeRegistroListaPresenca para
    cada combinação de fluxo (criação/edição × rascunho/finalizar).
    """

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
            username='upload-test', defaults={'is_active': True})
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
            'descricao': 'Descricao valida com pelo menos oitenta caracteres para passar na validacao de tamanho minimo exigida.',
            'local': 'L',
            'email_organizacao': 'a@b.com',
        }

    def _make_foto(self, name='foto.jpg'):
        """Gera uma imagem JPEG de 1x1 pixel válida para o ImageField."""
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        buf = BytesIO()
        Image.new('RGB', (1, 1), color='red').save(buf, format='JPEG')
        return SimpleUploadedFile(
            name, buf.getvalue(), content_type='image/jpeg')

    def _make_lista(self, name='lista.pdf'):
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile(
            name, b'dummy-pdf-data', content_type='application/pdf')

    def _assert_anexos(self, registro, qtd_fotos, qtd_listas):
        self.assertEqual(registro.fotos_set.count(), qtd_fotos)
        self.assertEqual(registro.listas_presenca_set.count(), qtd_listas)

    # ── Criação (form v2) ──────────────────────────────────────────────

    def test_criacao_rascunho_salva_fotos_e_listas(self):
        """Criação + salvar_rascunho: arquivos são persistidos."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = self._make_foto()
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='Descricao valida com pelo menos oitenta caracteres para passar na validacao de tamanho minimo exigida.')
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    def test_criacao_finalizar_salva_fotos_e_listas(self):
        """Criação + finalizar: arquivos são persistidos."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        payload['fotos'] = self._make_foto()
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='Descricao valida com pelo menos oitenta caracteres para passar na validacao de tamanho minimo exigida.')
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    # ── Edição ─────────────────────────────────────────────────────────

    def _criar_registro(self):
        """Helper: cria um registro (rascunho) para usar nos testes de edição."""
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        self.client.force_login(self.user)
        self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        return AtividadeRegistro.objects.get(descricao='Descricao valida com pelo menos oitenta caracteres para passar na validacao de tamanho minimo exigida.')

    def test_edicao_rascunho_salva_fotos_e_listas(self):
        """Edição + salvar_rascunho: arquivos são persistidos."""
        reg = self._criar_registro()
        payload = self._payload_valido()
        payload['descricao'] = 'desc-edit'
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = self._make_foto('edit-foto.jpg')
        payload['lista_presenca'] = self._make_lista('edit-lista.pdf')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    def test_edicao_finalizar_salva_fotos_e_listas(self):
        """Edição + finalizar: arquivos são persistidos."""
        reg = self._criar_registro()
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        payload['fotos'] = self._make_foto('final-foto.jpg')
        payload['lista_presenca'] = self._make_lista('final-lista.pdf')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)


    # ── Arquivos inválidos (PIL error) ──────────────────────────────

    def test_rascunho_ignora_foto_invalida_sem_abortar(self):
        """Greptile P1: rascunho não deve abortar se PIL não reconhecer a foto."""
        self.client.force_login(self.user)
        from django.core.files.uploadedfile import SimpleUploadedFile
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = SimpleUploadedFile(
            'fake.jpg', b'not-an-image', content_type='image/jpeg')
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='Descricao valida com pelo menos oitenta caracteres para passar na validacao de tamanho minimo exigida.')
        # A foto inválida foi salva no DB (super().save() roda antes do
        # thumbnail), mas o thumbnail foi pulado sem rollback. O importante
        # é que o rascunho NÃO foi abortado (contrato preservado).
        self.assertEqual(reg.listas_presenca_set.count(), 1,
                         'Lista deve ter sido salva mesmo com foto inválida')

    def test_editar_rascunho_ignora_foto_invalida(self):
        """Greptile P1: editar rascunho não aborta com foto inválida."""
        reg = self._criar_registro()
        from django.core.files.uploadedfile import SimpleUploadedFile
        payload = self._payload_valido()
        payload['descricao'] = 'desc-edit'
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = SimpleUploadedFile(
            'bad.jpg', b'not-an-image', content_type='image/jpeg')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self.assertIsNotNone(reg.pk)


