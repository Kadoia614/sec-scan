from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0060_activity_display_order'),
    ]

    operations = [
        migrations.AlterField(
            model_name='activityevidence',
            name='file_type',
            field=models.CharField(
                max_length=20,
                choices=[
                    ('image', 'Imagem'),
                    ('source_code', 'Codigo fonte'),
                    ('text', 'Arquivo texto'),
                    ('note', 'Nota'),
                    ('body_text', 'Body text'),
                    ('other', 'Outro'),
                ],
                default='other',
            ),
        ),
        migrations.AlterField(
            model_name='detectionevidence',
            name='file_type',
            field=models.CharField(
                max_length=20,
                choices=[
                    ('image', 'Imagem'),
                    ('source_code', 'Codigo fonte'),
                    ('text', 'Arquivo texto'),
                    ('note', 'Nota'),
                    ('body_text', 'Body text'),
                    ('other', 'Outro'),
                ],
                default='other',
            ),
        ),
        migrations.AlterField(
            model_name='retestevidence',
            name='file_type',
            field=models.CharField(
                max_length=20,
                choices=[
                    ('image', 'Imagem'),
                    ('source_code', 'Codigo fonte'),
                    ('text', 'Arquivo texto'),
                    ('note', 'Nota'),
                    ('body_text', 'Body text'),
                    ('other', 'Outro'),
                ],
                default='other',
            ),
        ),
    ]
