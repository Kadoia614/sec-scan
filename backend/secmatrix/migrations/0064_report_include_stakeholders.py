from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0063_company_white_label'),
    ]

    operations = [
        migrations.AddField(
            model_name='report',
            name='include_stakeholders',
            field=models.BooleanField(
                default=True,
                help_text='Inclui a seção "Partes interessadas" (1.2) no relatório.',
            ),
        ),
    ]
