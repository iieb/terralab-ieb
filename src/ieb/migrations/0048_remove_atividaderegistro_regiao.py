# Generated manually — reverts the regiao FK added by 0047_d14_regiao_fk
# D14 foi removida do modelo; esta migration garante que DBs que já
# aplicaram 0047_d14_regiao_fk façam a limpeza correta.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0047_d14_regiao_fk'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='atividaderegistro',
            name='regiao',
        ),
    ]
