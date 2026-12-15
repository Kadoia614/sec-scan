from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0068_reporttheme'),
    ]

    operations = [
        migrations.AddField(
            model_name='reporttheme',
            name='cover_hide_default_art',
            field=models.BooleanField(default=False, help_text="Oculta a arte padrão da capa (escudo, marca d'água e logo) para que apenas as imagens do tema apareçam."),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='images',
            field=models.JSONField(blank=True, default=list),
        ),
    ]
