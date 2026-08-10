from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0064_report_include_stakeholders'),
    ]

    operations = [
        migrations.AddField(
            model_name='downloadtoken',
            name='uses',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='downloadtoken',
            name='max_uses',
            field=models.PositiveIntegerField(default=1),
        ),
    ]
