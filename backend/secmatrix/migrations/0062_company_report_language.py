from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0061_add_body_text_evidence_type'),
    ]

    operations = [
        migrations.AddField(
            model_name='company',
            name='report_language',
            field=models.CharField(
                max_length=10,
                choices=[
                    ('pt-br', 'Português (Brasil)'),
                    ('en', 'English'),
                ],
                default='pt-br',
                help_text='Idioma usado nos textos fixos dos relatórios e na geração por IA.',
            ),
        ),
    ]
