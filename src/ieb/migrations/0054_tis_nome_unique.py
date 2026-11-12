from django.db import migrations, models


class Migration(migrations.Migration):
    """Separada de 0053 propositalmente: rodar o ALTER TABLE (unique) na
    mesma transação dos DELETEs em cascata da deduplicação causa
    'OperationalError: cannot ALTER TABLE because it has pending trigger
    events' no Postgres."""

    dependencies = [
        ('ieb', '0053_tis_dedup_nome'),
    ]

    operations = [
        migrations.AlterField(
            model_name='tis',
            name='nome',
            field=models.CharField(max_length=255, unique=True),
        ),
    ]
