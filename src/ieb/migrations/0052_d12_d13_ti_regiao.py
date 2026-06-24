# D12+D13: Adiciona campo 'regiao' em TIs + data migration por UF
#
# NOTA DE COMPATIBILIDADE: PR #38 também adiciona 'regiao' (max_length=255).
# Quando o PR #38 for mergeado, remover o AddField desta migration e adicionar
# dependência em '0051_tis_geom_tis_regiao'. Manter apenas o RunPython.

from django.db import migrations, models


def populate_ti_regiao_por_uf(apps, schema_editor):
    """Popula o campo regiao baseado em UF existente.
    SULAM: AM, AC, RO, MT, PA, MA, TO, AP
    RR:    RR
    Outras UFs ficam em branco — admin pode cadastrar depois.
    """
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
    TIs = apps.get_model('ieb', 'TIs')
    TIs.objects.all().update(regiao='')


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0051_d09b_focoatividadeconfig'),
    ]

    operations = [
        # max_length=255 sem choices — compatível com PR #38
        migrations.AddField(
            model_name='tis',
            name='regiao',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RunPython(populate_ti_regiao_por_uf, reverse_populate),
    ]
