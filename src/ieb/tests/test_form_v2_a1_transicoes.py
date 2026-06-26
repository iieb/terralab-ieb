"""Form V2 — transições de estado: editar, finalizar, reabrir, descartar."""

from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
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


class A1ViewsTransicoesTest(TestCase):
    """Cobre editar / finalizar / reabrir / descartar (transições básicas)."""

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
                'descricao': 'rasc editado',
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
                'descricao': 'rasc com indicadores e descricao longa suficiente para passar validacao de oitenta caracteres exigida.',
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
        pessoas_qs = Pessoas.objects.filter(atividade_registro=self.rascunho)
        self.assertEqual(pessoas_qs.count(), 1)
        pessoas = pessoas_qs.first()
        self.assertEqual(pessoas.total_pessoas, 25)
        self.assertEqual(pessoas.homens, 12)
        self.assertEqual(pessoas.mulheres, 13)

    def test_editar_rascunho_finalizar_mantem_indicadores_existentes(self):
        """CX-1: ao finalizar sem alterar indicadores no POST, atualiza com os valores atuais."""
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
                'descricao': 'rasc com indicadores e descricao longa o suficiente para passar validacao de oitenta caracteres no formulario.',
                'local': 'L',
                'email_organizacao': 'test@example.com',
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
