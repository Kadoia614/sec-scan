from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0059_tactical_position_pentest_scope'),
    ]

    operations = [
        migrations.AddField(
            model_name='activity',
            name='display_order',
            field=models.IntegerField(default=999999, help_text='Ordem de exibição nos relatórios'),
        ),
        migrations.AlterModelOptions(
            name='activity',
            options={
                'verbose_name': 'Activity',
                'verbose_name_plural': 'Activities',
                'ordering': ['display_order', '-created'],
            },
        ),
    ]
