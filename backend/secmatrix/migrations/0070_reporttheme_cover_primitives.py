from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0069_reporttheme_images'),
    ]

    operations = [
        migrations.AddField(
            model_name='reporttheme',
            name='cover_hide_subtitle',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_client_accent',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_show_date',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_date_override',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_header_rule',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_header_rule_mm',
            field=models.FloatField(default=48.0),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_header_rule_color',
            field=models.CharField(default='#cccccc', max_length=20),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='cover_content_top_override_mm',
            field=models.FloatField(default=0.0),
        ),
    ]
