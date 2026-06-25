from django.db import migrations, models
from django.db.models import Count, Max


def dedup_tis_nome(apps, schema_editor):
    TIs = apps.get_model('ieb', 'TIs')
    Aldeia = apps.get_model('ieb', 'Aldeia')
    TIsIGATI = apps.get_model('ieb', 'TIsIGATI')
    duplicados = (
        TIs.objects.values('nome')
        .annotate(total=Count('id'), max_id=Max('id'))
        .filter(total__gt=1)
    )
    for entry in duplicados:
        nome = entry['nome']
        id_keeper = entry['max_id']
        ids_to_delete = list(
            TIs.objects.filter(nome=nome).exclude(id=id_keeper).values_list('id', flat=True)
        )
        Aldeia.objects.filter(tis_id__in=ids_to_delete).update(tis_id=id_keeper)
        TIsIGATI.objects.filter(tis_id__in=ids_to_delete).update(tis_id=id_keeper)
        TIs.objects.filter(id__in=ids_to_delete).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0052_tis_geom_tis_regiao'),
    ]

    operations = [
        migrations.RunPython(dedup_tis_nome, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='tis',
            name='nome',
            field=models.CharField(max_length=255, unique=True),
        ),
    ]
