# Data migration: backfill de `usuario` em AtividadeRegistro legados.
#
# Decisão de produto (fechada com o usuário): registros existentes com
# `usuario IS NULL` recebem um user técnico "sistema@ieb.local" (criado on
# demand, `is_active=False` para impedir login). A partir do PR desta
# mudança, novos registros NÃO podem mais ter `usuario=None` (bloqueios
# no admin, no form v2 e em management commands).
#
# Idempotente: rodar este migration mais de uma vez é seguro.

from django.db import migrations


def _backfill_forward(apps, schema_editor):
    # Import lazy para evitar carregar o módulo ieb.utils.autor em
    # momentos em que os models ainda não estão totalmente inicializados
    # (e.g. `migrate --plan`).
    from ieb.utils.autor import backfill_atividaderegistro_usuario
    backfill_atividaderegistro_usuario()


def _backfill_reverse(apps, schema_editor):
    # Reverter o backfill: nenhum registro deveria ter `usuario=None` por
    # origem, então só restauramos se o user técnico ainda existir.
    from django.contrib.auth import get_user_model
    from ieb.models import AtividadeRegistro

    User = get_user_model()
    system_user = User.objects.filter(username='sistema@ieb.local').first()
    if system_user is None:
        return
    AtividadeRegistro.objects.filter(usuario=system_user).update(usuario=None)


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0041_membroequipe'),
    ]

    operations = [
        migrations.RunPython(_backfill_forward, _backfill_reverse),
    ]
