from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0062_company_report_language'),
    ]

    operations = [
        migrations.AddField(
            model_name='company',
            name='white_label_enabled',
            field=models.BooleanField(
                default=False,
                help_text='Usa a logo e o nome configurados abaixo no PDF, no lugar da marca padrão.',
            ),
        ),
        migrations.AddField(
            model_name='company',
            name='report_company_name',
            field=models.CharField(
                max_length=255,
                blank=True,
                default='',
                help_text='Nome exibido no relatório no lugar da empresa de consultoria padrão.',
            ),
        ),
        migrations.AddField(
            model_name='company',
            name='report_logo',
            field=models.FileField(
                upload_to='white_label',
                max_length=500,
                blank=True,
                default='',
                help_text='Logo normalizada (PNG com fundo transparente) usada na capa do relatório.',
            ),
        ),
        migrations.AddField(
            model_name='company',
            name='report_logo_width',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='company',
            name='report_logo_height',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
