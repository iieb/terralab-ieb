"""
Management command: criar_grupos

Cria os grupos de usuário base do sistema TerraLab IEB.
Executar após migrate na configuração inicial de um novo ambiente.

    python manage.py criar_grupos

Os grupos são criados sem permissões específicas por enquanto —
as permissões serão adicionadas ao implementar o issue #26.
"""
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


GRUPOS = [
    {
        'nome': 'tecnico_campo',
        'descricao': 'Técnico de campo — cria registros de atividade',
    },
    {
        'nome': 'coordenador',
        'descricao': 'Coordenador — edita narrativas, acessa todos os dashboards',
    },
    {
        'nome': 'financiador_danida',
        'descricao': 'Financiador DANIDA — acesso read-only ao painel DANIDA',
    },
    {
        'nome': 'gestor',
        'descricao': 'Gestor — acesso total ao sistema',
    },
]


class Command(BaseCommand):
    help = 'Cria os grupos de usuário base do sistema TerraLab IEB'

    def handle(self, *args, **options):
        self.stdout.write('Criando grupos de usuário...')
        criados = 0
        existentes = 0

        for g in GRUPOS:
            obj, created = Group.objects.get_or_create(name=g['nome'])
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Criado: {g["nome"]} — {g["descricao"]}')
                )
                criados += 1
            else:
                self.stdout.write(
                    self.style.WARNING(f'  · Já existe: {g["nome"]}')
                )
                existentes += 1

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Concluído: {criados} grupo(s) criado(s), {existentes} já existia(m).'
            )
        )
        self.stdout.write(
            'Permissões por grupo serão configuradas ao implementar o issue #26.'
        )
