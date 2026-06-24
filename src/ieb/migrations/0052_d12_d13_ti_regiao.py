# D12+D13: Adiciona campo 'regiao' em TIs + data migration por UF

from django.db import migrations, models


def populate_ti_regiao_por_uf(apps, schema_editor):
    """Popula o campo regiao baseado em UF existente."""
    TIs = apps.get_model('ieb', 'TIs')
    UF_TO_REGIAO = {
        'RR': 'RR',
        'AM': 'SULAM', 'AC': 'SULAM', 'RO': 'SULAM', 'MT': 'SULAM',
        'PA': 'SULAM', 'MA': 'SULAM', 'TO': 'SULAM', 'AP': 'SULAM',
    }
    to_update = []
    for ti in TIs.objects.all():
        uf = (ti.uf or '').upper().strip()
        ti.regiao = UF_TO_REGIAO.get(uf, '')
        to_update.append(ti)
    if to_update:
        TIs.objects.bulk_update(to_update, ['regiao'])


def reverse_populate(apps, schema_editor):
    """Reverse: limpa o campo regiao (não pode restaurar UF → vazio)."""
    TIs = apps.get_model('ieb', 'TIs')
    TIs.objects.all().update(regiao='')


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0051_d09b_focoatividadeconfig'),
    ]

    operations = [
        migrations.AddField(
            model_name='tis',
            name='regiao',
            field=models.CharField(
                blank=True,
                choices=[('SULAM', 'SULAM'), ('RR', 'RR')],
                max_length=10,
                verbose_name='Região',
            ),
        ),
        migrations.RunPython(populate_ti_regiao_por_uf, reverse_populate),
    ]
