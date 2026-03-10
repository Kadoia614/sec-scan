from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0016_report'),
    ]

    operations = [
        migrations.AddField(
            model_name='activityevidence',
            name='order',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AlterModelOptions(
            name='activityevidence',
            options={
                'ordering': ['order', 'created'],
                'verbose_name': 'Activity Evidence',
                'verbose_name_plural': 'Activity Evidences',
            },
        ),
    ]
