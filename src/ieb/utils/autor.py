"""Utilitários relacionados ao autor (FK `AtividadeRegistro.usuario`).

Concentra a lógica de:
- backfill de registros legados com `usuario IS NULL` para um user técnico
  (usado pelo migration 0042);
- resolução do autor a partir de opções de management command (`--autor`
  ou env var `IEB_AUTOR`), para uso em qualquer comando que crie
  `AtividadeRegistro` programaticamente.

Exemplo de uso em um management command:

    from ieb.utils.autor import resolver_autor_usuario

    class Command(BaseCommand):
        def add_arguments(self, parser):
            parser.add_argument('--autor', help='Username do autor')

        def handle(self, *args, **options):
            autor = resolver_autor_usuario(options)  # raise CommandError
            AtividadeRegistro.objects.create(..., usuario=autor)
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError


SYSTEM_USER_USERNAME = 'sistema@ieb.local'
SYSTEM_USER_EMAIL = 'sistema@ieb.local'
AUTOR_ENV_VAR = 'IEB_AUTOR'


def get_or_create_system_user():
    """Retorna o User técnico usado para atribuir registros legados.

    Criado com `is_active=False` para impedir login. Sem `is_staff` nem
    `is_superuser`. Senha inutilizável (Django nunca define senha para
    esse user).
    """
    User = get_user_model()
    user, _ = User.objects.get_or_create(
        username=SYSTEM_USER_USERNAME,
        defaults={
            'email': SYSTEM_USER_EMAIL,
            'is_active': False,
            'is_staff': False,
            'is_superuser': False,
        },
    )
    return user


def backfill_atividaderegistro_usuario():
    """Popula `usuario` em todos os `AtividadeRegistro` legados.

    Idempotente: a segunda chamada não deve alterar nada.

    Returns:
        int: número de registros efetivamente atualizados.
    """
    # Import local para evitar import circular no momento de carregar
    # o módulo ieb.utils.autor (o migration 0042 importa daqui).
    from ieb.models import AtividadeRegistro

    system_user = get_or_create_system_user()
    # Usar `all_objects` para que esta função também seja segura em
    # estados intermediários de migration (a coluna `deleted_at` foi
    # adicionada na 0043, então em migrations anteriores o manager
    # filtrado `objects` ainda não funciona).
    qs = AtividadeRegistro.all_objects.filter(usuario__isnull=True)
    return qs.update(usuario=system_user)


def resolver_autor_usuario(options, env_var=AUTOR_ENV_VAR):
    """Resolve o `User` autor a partir de opções de management command.

    Ordem de resolução:
    1. `options['autor']` (sinalizado por `--autor <username>`)
    2. env var `IEB_AUTOR` (configurável)

    Args:
        options: dict com as opções parseadas pelo argparse do command
        env_var: nome da env var a consultar (default `IEB_AUTOR`)

    Returns:
        User: instância do user encontrado.

    Raises:
        CommandError: se nenhuma fonte informar o autor, se o username
            não existir, ou se o user estiver com `is_active=False`.
    """
    autor = options.get('autor') or os.environ.get(env_var)
    if not autor:
        raise CommandError(
            'É obrigatório informar o autor do registro. '
            'Use --autor <username> ou defina a env var IEB_AUTOR. '
            'Isso é necessário para fins de auditoria.'
        )

    User = get_user_model()
    try:
        user = User.objects.get(username=autor)
    except User.DoesNotExist:
        raise CommandError(
            f'User com username "{autor}" não encontrado. '
            'Crie-o no admin ou passe um username válido.'
        )

    if not user.is_active:
        raise CommandError(
            f'User "{autor}" está inativo (is_active=False). '
            'Reative-o antes de usá-lo como autor de novos registros.'
        )

    return user
