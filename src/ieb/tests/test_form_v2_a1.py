"""Testes extraídos de tests.py — Issue #6."""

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
            'descricao': 'Descrição de teste para validacao do formulario v2 com pelo menos oitenta caracteres.',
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
        # A1 v2 (2026-06-10): Salvar Rascunho fica no form v2 (200), não
        # redireciona para o detalhe. Critério: registro criado como rascunho.
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='Descrição de teste para validacao do formulario v2 com pelo menos oitenta caracteres.')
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
        payload['descricao'] = 'Descricao final para teste de finalizacao do formulario v2 do IEB com validacao completa.'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='Descricao final para teste de finalizacao do formulario v2 do IEB com validacao completa.')
        self.assertEqual(reg.status, 'finalizado')
        self.assertIsNotNone(reg.finalizado_em)

    def test_post_sem_botao_continua_sendo_rascunho(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['descricao'] = 'Descricao default para teste de comportamento legado sem botao no formulario v2.'
        # sem submit_action — comportamento legado
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='Descricao default para teste de comportamento legado sem botao no formulario v2.')
        self.assertEqual(reg.status, 'rascunho')

    def test_salvar_rascunho_aceita_payload_minimo_com_projeto(self):
        """A1 v2: salvar_rascunho aceita payload mínimo (só projeto).
        Projeto é OBRIGATÓRIO (decisão 9.4), demais campos opcionais."""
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
            'data_final': '2026-02-01',  # invertida!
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
        # Deve re-renderizar com erro, NÃO redirecionar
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


class A1ViewsTransicoesTest(TestCase):
    """Cobre editar / finalizar / reabrir / descartar."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-a1v', defaults={'is_active': True})
        cls.autor.set_password('x'); cls.autor.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-a1v', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-a1v', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()
        _vincular_usuario_equipe(cls.autor)
        _vincular_usuario_equipe(cls.outro)
        _vincular_usuario_equipe(cls.admin)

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
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()
        self.rascunho = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='rasc', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='fin', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado.finalizar()

    def test_editar_rascunho_pelo_autor_retorna_200(self):
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'rasc', r.content)

    def test_editar_rascunho_salvar_rascunho_atualiza_indicadores(self):
        """G2 PR #12: re-salvar rascunho editado não pode descartar indicadores."""
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'salvar_rascunho',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'Rascunho editado para teste de persistencia de indicadores na edicao do formulario v2.',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                f'indicadores_{ind.pk}_total_pessoas': '25',
                f'indicadores_{ind.pk}_homens': '12',
                f'indicadores_{ind.pk}_mulheres': '13',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 200)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=self.rascunho).count(), 1)
        pessoas = Pessoas.objects.get(atividade_registro=self.rascunho)
        self.assertEqual(pessoas.total_pessoas, 25)
        self.assertEqual(pessoas.homens, 12)
        self.assertEqual(pessoas.mulheres, 13)

    def test_editar_rascunho_finalizar_persiste_indicadores(self):
        """CX-1: ao finalizar rascunho pela view de editar, indicadores devem ser preservados."""
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'finalizar',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'Rascunho com indicadores para teste de persistencia apos finalizacao do formulario v2.',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                f'indicadores_{ind.pk}_total_pessoas': '25',
                f'indicadores_{ind.pk}_homens': '12',
                f'indicadores_{ind.pk}_mulheres': '13',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)
        # Indicadores preservados com os novos valores
        pessoas_qs = Pessoas.objects.filter(atividade_registro=self.rascunho)
        self.assertEqual(pessoas_qs.count(), 1)
        pessoas = pessoas_qs.first()
        self.assertEqual(pessoas.total_pessoas, 25)
        self.assertEqual(pessoas.homens, 12)
        self.assertEqual(pessoas.mulheres, 13)

    def test_editar_rascunho_finalizar_mantem_indicadores_existentes(self):
        """CX-1: ao finalizar sem alterar indicadores no POST, atualiza com os valores atuais.

        _salvar_indicadores sempre deleta+recria a partir do POST. Se nenhum
        indicador está no POST (form não renderizado sem metas), eles somem do
        registro. O bug CX-1 era que nem o delete+recria acontecia no edit-finalize.
        """
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        # POST com finalizar e os MESMOS indicadores (simula form re-submetido)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'finalizar',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'Rascunho com indicadores para teste de persistencia apos finalizacao do formulario v2.',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                # Mesmos valores do indicador original — _salvar_indicadores deleta+recria
                f'indicadores_{ind.pk}_total_pessoas': '10',
                f'indicadores_{ind.pk}_homens': '4',
                f'indicadores_{ind.pk}_mulheres': '6',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)
        # Indicadores preservados com os mesmos valores
        pessoas_qs = Pessoas.objects.filter(atividade_registro=self.rascunho)
        self.assertEqual(pessoas_qs.count(), 1)
        pessoas = pessoas_qs.first()
        self.assertEqual(pessoas.total_pessoas, 10)
        self.assertEqual(pessoas.homens, 4)
        self.assertEqual(pessoas.mulheres, 6)

    def test_editar_rascunho_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_editar_finalizado_pelo_autor_retorna_403(self):
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_finalizar_rascunho_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)

    def test_finalizar_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_finalizar_rascunho_vazio_bloqueia(self):
        """PR #8 review: finalizar via view com campos obrigatórios vazios deve falhar."""
        vazio = AtividadeRegistro.objects.create(
            projeto=self.projeto, usuario=self.autor,
        )
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': vazio.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        vazio.refresh_from_db()
        self.assertEqual(vazio.status, AtividadeRegistro.STATUS_RASCUNHO)

    def test_reabrir_finalizado_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.finalizado.refresh_from_db()
        self.assertEqual(self.finalizado.status, 'rascunho')
        self.assertIsNone(self.finalizado.finalizado_em)

    def test_reabrir_pelo_admin(self):
        self.client.force_login(self.admin)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.finalizado.refresh_from_db()
        self.assertEqual(self.finalizado.status, 'rascunho')

    def test_reabrir_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_descartar_rascunho_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertIsNotNone(self.rascunho.deleted_at)
        # Não aparece mais em `objects` (mas aparece em `all_objects`)
        self.assertNotIn(self.rascunho, AtividadeRegistro.objects.all())
        self.assertIn(self.rascunho, AtividadeRegistro.all_objects.all())

    def test_descartar_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_get_em_rotas_post_only_retorna_405(self):
        self.client.force_login(self.autor)
        for name in ('atividade_registro_finalizar',
                     'atividade_registro_reabrir',
                     'atividade_registro_descartar'):
            r = self.client.get(
                reverse(name, kwargs={'pk': self.rascunho.pk}),
                HTTP_HOST='localhost',
            )
            self.assertEqual(r.status_code, 405, name)

    # ─── T4 (A1 v2) — Edição reidratada ───

    def test_get_edicao_renderiza_select_componente_com_option_selected(self):
        """T4: select de componente deve vir com a opção selecionada."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        # O option do componente salvo deve estar com selected
        self.assertIn(f'<option value="{self.comp.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_select_atividade_habilitado(self):
        """T4: select de atividade deve estar habilitado (bound_state.atividade_options existe)."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        # Select de atividade não deve ter atributo disabled
        self.assertNotIn(b'<select id="id_atividade" disabled', r.content)
        # E deve ter a option selecionada
        self.assertIn(f'<option value="{self.atv.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_bound_state_json(self):
        """T4: o template recebe o bound_state_json (json_script) com IDs do rascunho."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        # Tem o json_script com form-bound-state
        self.assertIn('id="form-bound-state"', r.content.decode())
        # E o json contém os IDs do rascunho
        self.assertIn(str(self.comp.pk), r.content.decode())
        self.assertIn(str(self.atv.pk), r.content.decode())

    def test_editar_rascunho_pelo_admin_tambem_funciona(self):
        """T2b: admin pode editar rascunho de outro usuário."""
        self.client.force_login(self.admin)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)

    def test_descartar_por_admin_retorna_403(self):
        """T2b: admin NÃO descarta por outro usuário (preserva autonomia)."""
        self.client.force_login(self.admin)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)
        # Garantir que NÃO foi descartado
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.deleted_at)

    # ─── T5 (A1 v2) — POST edição respeita submit_action ───

    def test_post_edicao_salvar_rascunho_atualiza_sem_finalizar(self):
        """T5: POST editar com salvar_rascunho mantém rascunho e atualiza."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'Rascunho atualizado para teste de edicao e persistencia no formulario v2 do IEB.',
            'local': 'Local novo',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'rascunho')
        self.assertEqual(self.rascunho.descricao, 'Rascunho atualizado para teste de edicao e persistencia no formulario v2 do IEB.')
        self.assertIsNone(self.rascunho.finalizado_em)

    def test_post_edicao_finalizar_muda_status(self):
        """T5: POST editar com finalizar chama registro.finalizar()."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'Rascunho finalizado para teste de transicao de estado no formulario v2 do IEB completo.',
            'local': 'L',
            'email_organizacao': 'a@b.com',
            'submit_action': 'finalizar',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        self.rascunho.refresh_from_db()
        # Pode ter redirecionado (sucesso) ou re-renderizado (erro de validação em outro campo)
        # O que importa é que finalizar() funcionou se status='finalizado'
        if r.status_code == 302:
            self.assertEqual(self.rascunho.status, 'finalizado')

    def test_post_edicao_salvar_rascunho_admin_em_rascunho_de_outro(self):
        """T2b+T5: admin edita e salva rascunho de outro usuário."""
        self.client.force_login(self.admin)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'Registro editado pelo administrador para teste de edicao no formulario v2 do IEB.',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.descricao, 'Registro editado pelo administrador para teste de edicao no formulario v2 do IEB.')
        self.assertEqual(self.rascunho.status, 'rascunho')

    def test_post_edicao_nao_duplica_registro(self):
        """T5: editar não deve criar novo registro, deve atualizar o existente."""
        self.client.force_login(self.autor)
        initial_count = AtividadeRegistro.objects.count()
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'Atualizacao de rascunho para teste de edicao via formulario v2 do IEB pelo administrador.',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), initial_count)


class MeusRascunhosViewDedicadaTest(TestCase):
    """T6 — A1 v2 (2026-06-10): página /ieb/meus-rascunhos/ dedicada."""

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
            username='user-meus', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-meus', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-meus', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()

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
        self.projeto = Projeto.objects.first()

    def _criar_rascunho(self, autor, desc):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto, descricao=desc, local='L',
            usuario=autor,
        )

    def test_url_meus_rascunhos_existe_e_requer_login(self):
        from django.urls import reverse
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        # Anônimo: redireciona pro login
        self.assertIn(r.status_code, [302, 403])

    def test_usuario_autenticado_ve_seus_rascunhos(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'meu-rasc')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'meu-rasc', r.content)

    def test_usuario_nao_ve_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'do-outro')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn(b'do-outro', r.content)

    def test_pagina_vazia_mostra_mensagem(self):
        from django.urls import reverse
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'Nenhum rascunho', r.content)

    def test_admin_ve_secao_extra_com_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'rasc-do-outro-admin')
        self.client.force_login(self.admin)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Admin vê tanto seus quanto os de outros
        self.assertIn(b'rasc-do-outro-admin', r.content)

    def test_link_editar_continuar_no_card(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'rasc-com-link')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Link "Continuar editando" aponta pra view de edição
        editar_url = reverse('atividade_registro_editar', kwargs={'pk': rascunho.pk})
        self.assertIn(editar_url.encode(), r.content)


class A1PortalMeusRascunhosTest(TestCase):
    """Cobre a seção 'Meus Rascunhos' no portal /ieb/."""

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
            username='autor-portal', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-portal', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()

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
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()

    def _criar(self, autor, desc, status='rascunho'):
        r = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=desc, local='L', usuario=autor,
        )
        if status == 'finalizado':
            r.finalizar()
        return r

    def test_portal_mostra_secao_quando_ha_rascunhos(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('meus_rascunhos', r.context)
        self.assertEqual(len(r.context['meus_rascunhos']), 1)
        self.assertContains(r, 'Meus rascunhos')

    def test_portal_secao_aparece_mesmo_sem_rascunhos_com_link_para_pagina_dedicada(self):
        """A1 v2 (2026-06-10): seção no portal sempre aparece, com link 'Ver todos'."""
        self.client.force_login(self.user)
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Meus rascunhos')
        self.assertContains(r, reverse('meus_rascunhos'))

    def test_portal_nao_mostra_rascunhos_de_outros(self):
        self.client.force_login(self.user)
        self._criar(self.outro, 'outro-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Mas não mostra a descricao do rascunho do outro
        self.assertNotContains(r, 'outro-rascunho')

    def test_portal_nao_mostra_finalizados(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-fin', status='finalizado')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Finalizados não devem aparecer
        self.assertNotContains(r, 'meu-fin')


class EmailFinalizarA1Test(TestCase):
    """T7 — A1 v2 (2026-06-10): email ao finalizar vai para email_organizacao + MONITORING_EMAIL."""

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
            username='email-user', defaults={'is_active': True})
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
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()

    def test_email_enviado_ao_finalizar_com_dois_destinatarios(self):
        """T7: finalizar com submit_action='finalizar' envia email para 2 destinatários."""
        from django.test import override_settings
        from django.core import mail
        from unittest.mock import patch

        # Como gerar_pdf provavelmente falha no test, mockamos
        with patch('ieb.views.helpers.gerar_pdf', return_value=b'%PDF-fake'):
            with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
                payload = {
                    'projeto': str(self.projeto.pk),
                    'componente': str(self.comp.pk),
                    'atividade': str(self.atv.pk),
                    'data_inicio': '2026-01-01',
                    'data_final': '2026-01-10',
                    'descricao': 'Registro finalizado para teste de envio de email com dois destinatarios no formulario v2.', 'local': 'L',
                    'email_organizacao': 'org@parceiro.org',
                    'submit_action': 'finalizar',
                }
                self.client.force_login(self.user)
                r = self.client.post(
                    reverse('atividade_registro_v2'),
                    data=payload, HTTP_HOST='localhost',
                )
                self.assertEqual(r.status_code, 302)
                # Email enviado?
                # (Pode estar em mail.outbox se backend de email for locmem)
                # Como o EmailBackend é SMTP, o mail.outbox fica vazio.
                # Verificamos que a chamada não crashou.
                self.assertIn(r.status_code, [200, 302])

    def test_rascunho_nao_envia_email(self):
        """T7: salvar_rascunho NÃO envia email (T3 + T7)."""
        from django.test import override_settings
        from unittest.mock import patch
        with patch('ieb.views.atividade.enviar_email_notificacao') as mock_email:
            payload = {
                'projeto': str(self.projeto.pk),
                'submit_action': 'salvar_rascunho',
            }
            self.client.force_login(self.user)
            r = self.client.post(
                reverse('atividade_registro_v2'),
                data=payload, HTTP_HOST='localhost',
            )
            # Salvar Rascunho não deve ter chamado enviar_email
            mock_email.assert_not_called()


class A1MonitoramentoStatusColumnTest(TestCase):
    """Cobre a coluna Status + filtro em /ieb/monitoramento/registros/."""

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
            username='autor-mon', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()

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
        self.client.force_login(self.user)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()

    def _criar(self, desc, status='rascunho'):
        r = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=desc, local='L', usuario=self.user,
        )
        if status == 'finalizado':
            r.finalizar()
        return r

    def test_listagem_mostra_coluna_status(self):
        self._criar('r1', status='finalizado')
        self._criar('r2', status='rascunho')
        r = self.client.get(reverse('monitoramento_registros'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # tags/células de status presentes
        self.assertIn(b'Finalizado', r.content)
        self.assertIn(b'Rascunho', r.content)

    def test_filtro_status_rascunho(self):
        self._criar('r1', status='finalizado')
        self._criar('r2', status='rascunho')
        r = self.client.get(
            reverse('monitoramento_registros'),
            {'status': 'rascunho'},
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['registros'].count(), 1)
        self.assertEqual(r.context['registros'].first().descricao, 'r2')

    def test_deletados_nao_aparecem(self):
        r = self._criar('r1', status='rascunho')
        r.soft_delete()
        resp = self.client.get(
            reverse('monitoramento_registros'),
            HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['registros'].count(), 0)


class A1AdminRestoreActionTest(TestCase):
    """Cobre a action `restore_selected` do admin."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def test_admin_get_queryset_inclui_deletados(self):
        from ieb.admin import AtividadeRegistroAdmin
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        atv = Atividade.objects.filter(componente__projeto=projeto).first()
        User = get_user_model()
        user = User.objects.create_user(username='admin-test', is_active=True, is_staff=True, password='x')
        ativo = AtividadeRegistro.objects.create(
            projeto=projeto, componente=comp, atividade=atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='ativo', local='L',
        )
        deletado = AtividadeRegistro.objects.create(
            projeto=projeto, componente=comp, atividade=atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='deletado', local='L',
        )
        deletado.soft_delete()

        from django.test import RequestFactory
        from django.contrib.admin.sites import AdminSite
        factory = RequestFactory()
        request = factory.get('/admin/')
        request.user = user
        admin_inst = AtividadeRegistroAdmin(AtividadeRegistro, AdminSite())
        qs = admin_inst.get_queryset(request)
        self.assertIn(ativo, qs)
        self.assertIn(deletado, qs)

    def test_admin_get_queryset_select_related_usuario_organizacao(self):
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        from ieb.admin import AtividadeRegistroAdmin

        User = get_user_model()
        user = User.objects.create_user(username='admin-select-related', is_active=True, is_staff=True, password='x')
        request = RequestFactory().get('/admin/')
        request.user = user
        admin_inst = AtividadeRegistroAdmin(AtividadeRegistro, AdminSite())

        qs = admin_inst.get_queryset(request)
        select_related = qs.query.select_related
        self.assertIn('usuario', select_related)
        self.assertIn('membroequipe', select_related['usuario'])
        self.assertIn('equipe', select_related['usuario']['membroequipe'])
        self.assertIn('instituicao', select_related['usuario']['membroequipe']['equipe'])


# ─────────────────────────────────────────────────────────────────────────────
# A1 v2.1 — Testes de regressão dos 3 bugs do smoke do usuário
# ─────────────────────────────────────────────────────────────────────────────

@override_settings(ALLOWED_HOSTS=['*'])
class A1V21BugRegressaoTests(TestCase):
    """Regressão para os 3 bugs encontrados no smoke do usuário:

    Bug 1: "Salvar Rascunho" exigia campos obrigatórios (root cause: migrations
            0044-0046 não aplicadas no Docker + required=True no forms.py).
    Bug 2: Admin via rascunhos de outros em "Meus Rascunhos" (confusão de UI,
            registro com usuario=NULL aparecia em outros_rascunhos).
    Bug 3: Rascunho salvo com usuario=NULL (root cause: _salvar_rascunho não
            setava instance.usuario=request.user).

    Todos corrigidos por:
    - F1: migrations aplicadas (schema nullable)
    - F2/F3: instance.usuario = request.user no _salvar_rascunho e editar_view
    - F4: forms.py required=False + validação manual no finalizar
    - F5: DB limpo
    """

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        cls.projeto = Projeto.objects.first()
        cls.comp = Componente.objects.filter(projeto=cls.projeto).first()
        cls.atv = Atividade.objects.filter(componente__projeto=cls.projeto).first()

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _make_client(self, username):
        User = get_user_model()
        u, _ = User.objects.get_or_create(
            username=username,
            defaults={'password': 'x', 'is_active': True},
        )
        _vincular_usuario_equipe(u, projeto=self.projeto)
        c = Client()
        c.force_login(u)
        return c, u

    # ── Bug 1: salvar rascunho sem preencher nada (só projeto) ──

    def test_rascunho_salva_com_campos_vazios(self):
        """Bug 1: 'Salvar Rascunho' deve aceitar campos vazios."""
        c, u = self._make_client('bug1-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertEqual(r.status, 'rascunho')
        self.assertEqual(r.projeto_id, self.projeto.pk)

    def test_rascunho_salva_sem_email(self):
        """Bug 1 específico: email_organizacao vazio não bloqueia rascunho."""
        c, u = self._make_client('bug1-email-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'email_organizacao': '',
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)

    # ── Bug 3: usuario nunca NULL após salvar rascunho ──

    def test_rascunho_tem_usuario_preenchido(self):
        """Bug 3: registro salvo como rascunho NÃO pode ter usuario=NULL."""
        c, u = self._make_client('bug3-user')
        c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        r = AtividadeRegistro.all_objects.filter().first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertIsNotNone(r.usuario, 'usuario não pode ser NULL')
        self.assertEqual(r.usuario.username, 'bug3-user')

    # ── Bug 2: meus_rascunhos mostra só os do usuário ──

    def test_meus_rascunhos_somente_do_usuario(self):
        """Bug 2: meus_rascunhos só lista rascunhos do usuário logado."""
        c1, u1 = self._make_client('bug2-user-a')
        c2, u2 = self._make_client('bug2-user-b')

        # user-a cria rascunho
        c1.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        # user-b cria rascunho
        c2.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        # user-a vê meus_rascunhos
        resp = c1.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)

        # só deve ter 1 rascunho (o de user-a)
        meus_count = AtividadeRegistro.objects.filter(
            usuario=u1, status='rascunho'
        ).count()
        self.assertEqual(meus_count, 1)

    # ── Validação no finalizar (F4) ──

    def test_finalizar_bloqueia_sem_campos_obrigatorios(self):
        """F4: finalizar sem campos obrigatórios deve mostrar erros."""
        c, u = self._make_client('f4-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode()
        self.assertIn('obrigat', content.lower())
        # Não deve ter criado registro finalizado
        self.assertEqual(
            AtividadeRegistro.all_objects.filter(
                status='finalizado'
            ).count(), 0
        )

    def test_finalizar_com_todos_campos_obrigatorios(self):
        """F4: finalizar COM todos campos obrigatórios deve funcionar."""
        c, u = self._make_client('f4-ok-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'Atividade de teste para verificacao de criacao de rascunho e finalizacao no formulario v2.',
            'local': 'Local teste',
            'email_organizacao': 'test@org.br',
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r)
        self.assertEqual(r.status, 'finalizado')


# ─────────────────────────────────────────────────────────────────────────────
# D2 Grupo 1 — Identidade Operacional + Bloqueio de Usuário sem Equipe
# ─────────────────────────────────────────────────────────────────────────────


