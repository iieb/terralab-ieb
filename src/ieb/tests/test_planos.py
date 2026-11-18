"""Testes extraídos de tests.py — Issue #6."""

from threading import Thread
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import transaction
from django.test import TransactionTestCase
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    EquipeProjeto,
    MembroEquipe,
    Indicador,
    Projeto,
    Planos,
    Plano,
    PlanoHistorico,
)
from .helpers import _atividades_json_temporario, _metas_json_temporario, _vincular_usuario_equipe

class PlanosPropagacaoSituacaoTest(TransactionTestCase):
    """Testa que Planos.save() propaga situacao_nova para Plano.situacao
    e cria PlanoHistorico. Decisao D1-B: registro de atividade e autoritativo.

    Usa TransactionTestCase porque Planos.save() usa select_for_update(),
    que exige transacao real (TestCase usa savepoint/rollback que nao
    suporta row-level locks).
    """

    def setUp(self):
        """TransactionTestCase nao chama setUpTestData() no Django 4.2.
        Precisamos recriar os dados a cada teste pois TransactionTestCase
        faz flush de todas as tabelas entre testes."""
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        User = get_user_model()
        self.user = User.objects.create_user(
            username='plano-tester', password='x', email='plano@teste.org'
        )

        self.projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.componente = Componente.objects.filter(projeto=self.projeto).order_by('codigo').first()
        self.atividade = Atividade.objects.filter(componente=self.componente).order_by('codigo').first()

        _vincular_usuario_equipe(self.user, projeto=self.projeto)
        self.equipe_projeto = EquipeProjeto.objects.get(
            equipe=MembroEquipe.objects.get(user=self.user).equipe,
            projeto=self.projeto,
        )

    def _criar_registro(self, usuario=None, descricao='Registro plano teste'):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto,
            componente=self.componente,
            atividade=self.atividade,
            equipe_projeto=self.equipe_projeto,
            data_inicio='2026-01-01',
            data_final='2026-01-02',
            descricao=descricao,
            local='Local de teste',
            email_organizacao='org@teste.org',
            usuario=usuario or self.user,
        )

    def _criar_plano(self, nome='Plano Teste', tipo='PGTA', situacao='em desenvolvimento'):
        """Factory function: cria um Plano catálogo."""
        return Plano.objects.create(nome=nome, tipo=tipo, situacao=situacao)

    def test_planos_save_propaga_situacao_nova_para_catalogo(self):
        """Quando Planos é criado com situacao_nova, Plano.situacao deve ser atualizado."""
        with transaction.atomic():
            plano = self._criar_plano(situacao='em desenvolvimento')
            registro = self._criar_registro()
            indicador = Indicador.objects.filter(tipo='planos').first()

            satelite = Planos.objects.create(
                atividade_registro=registro,
                indicador=indicador,
                plano=plano,
                situacao_nova='adotado',
            )

        plano.refresh_from_db()
        self.assertEqual(plano.situacao, 'adotado',
                         'Plano.situacao deve ser propagado para "adotado"')

    def test_planos_save_cria_historico(self):
        """Um Planos criado com situacao_nova diferente da anterior deve criar PlanoHistorico."""
        with transaction.atomic():
            plano = self._criar_plano(situacao='em desenvolvimento')
            registro = self._criar_registro()
            indicador = Indicador.objects.filter(tipo='planos').first()

            Planos.objects.create(
                atividade_registro=registro,
                indicador=indicador,
                plano=plano,
                situacao_nova='adotado',
            )

        historicos = PlanoHistorico.objects.filter(plano=plano)
        self.assertEqual(historicos.count(), 1)
        h = historicos.first()
        self.assertEqual(h.situacao_anterior, 'em desenvolvimento')
        self.assertEqual(h.situacao_nova, 'adotado')
        self.assertEqual(h.usuario, self.user)

    def test_planos_mesma_situacao_nao_cria_historico(self):
        """Se situacao_nova == situacao_anterior, não cria PlanoHistorico."""
        with transaction.atomic():
            plano = self._criar_plano(situacao='em desenvolvimento')
            registro = self._criar_registro()
            indicador = Indicador.objects.filter(tipo='planos').first()

            Planos.objects.create(
                atividade_registro=registro,
                indicador=indicador,
                plano=plano,
                situacao_nova='em desenvolvimento',  # mesma situacao
            )

        self.assertEqual(PlanoHistorico.objects.filter(plano=plano).count(), 0)

    def test_planos_plano_none_nao_propaga_nem_cria_historico(self):
        """Se plano FK for NULL (SET_NULL), propagacao não acontece."""
        with transaction.atomic():
            registro = self._criar_registro()
            indicador = Indicador.objects.filter(tipo='planos').first()

            satelite = Planos.objects.create(
                atividade_registro=registro,
                indicador=indicador,
                plano=None,
                situacao_nova='adotado',
            )

        # Não deve crashar e não deve criar PlanoHistorico
        self.assertEqual(PlanoHistorico.objects.count(), 0)

    def test_planos_dois_registros_atualizam_catalogo(self):
        """Dois registros diferentes atualizando o mesmo plano - o ultimo vence."""
        plano = self._criar_plano(situacao='em desenvolvimento')
        indicador = Indicador.objects.filter(tipo='planos').first()

        reg1 = self._criar_registro(descricao='Registro 1')
        with transaction.atomic():
            Planos.objects.create(
                atividade_registro=reg1,
                indicador=indicador,
                plano=plano,
                situacao_nova='proposto',
            )

        reg2 = self._criar_registro(descricao='Registro 2')
        with transaction.atomic():
            Planos.objects.create(
                atividade_registro=reg2,
                indicador=indicador,
                plano=plano,
                situacao_nova='adotado',
            )

        plano.refresh_from_db()
        self.assertEqual(plano.situacao, 'adotado',
                         'O ultimo registro deve vencer')
        self.assertEqual(PlanoHistorico.objects.filter(plano=plano).count(), 2)

    def test_planos_concorrencia_situacao_anterior_nao_corrompe_audit_trail(self):
        """Greptile P1: dois saves concorrentes para o mesmo Plano nao devem
        registrar o mesmo situacao_anterior nas duas PlanoHistorico linhas.
        Graças ao select_for_update(), as transacoes serializam e a segunda
        le a situacao ja atualizada pela primeira.
        """
        plano = self._criar_plano(situacao='em desenvolvimento')
        indicador = Indicador.objects.filter(tipo='planos').first()

        reg1 = self._criar_registro(descricao='Concorrente 1')
        reg2 = self._criar_registro(descricao='Concorrente 2')

        results = {}
        def worker(reg, situacao, key):
            try:
                with transaction.atomic():
                    Planos.objects.create(
                        atividade_registro=reg,
                        indicador=indicador,
                        plano=plano,
                        situacao_nova=situacao,
                    )
                results[key] = 'ok'
            except Exception as e:
                results[key] = f'erro: {e}'

        t1 = Thread(target=worker, args=(reg1, 'proposto', 't1'))
        t2 = Thread(target=worker, args=(reg2, 'adotado', 't2'))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        self.assertEqual(results.get('t1'), 'ok', results.get('t1'))
        self.assertEqual(results.get('t2'), 'ok', results.get('t2'))

        # Ambas transacoes passaram. A ordem de serializacao pode ser
        # qualquer uma, mas o audit trail nao pode estar corrompido:
        # uma PlanoHistorico tem situacao_anterior = 'em desenvolvimento',
        # e a outra tem situacao_anterior = a nova-situacao-da-anterior.
        historico = list(
            PlanoHistorico.objects.filter(plano=plano)
            .order_by('id')
            .values_list('situacao_anterior', 'situacao_nova')
        )
        self.assertEqual(len(historico), 2)
        # A primeira a commitar leu 'em desenvolvimento'.
        # A segunda a commitar leu a nova situacao da primeira.
        primeiros_anteriores = [h[0] for h in historico]
        self.assertIn('em desenvolvimento', primeiros_anteriores,
                      f'A primeira gravacao deve registrar situacao_anterior=inicial. '
                      f'Historico: {historico}')
        # A segunda gravacao NAO pode ter o mesmo situacao_anterior da primeira.
        # (se select_for_update nao estivesse, ambas leriao 'em desenvolvimento')
        if historico[0][0] == historico[1][0]:
            self.fail(
                f'Audit trail corrompido: ambas as PlanoHistorico tem o mesmo '
                f'situacao_anterior. Race condition nao prevenida. '
                f'Historico: {historico}'
            )

        plano.refresh_from_db()
        # O estado final do catalogo deve ser uma das duas situacoes.
        self.assertIn(plano.situacao, ['proposto', 'adotado'])


