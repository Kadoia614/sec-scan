from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0071_activity_tactic'),
    ]

    operations = [
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_intro',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_bordered',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_show_header',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_color_mode',
            field=models.CharField(default='background', max_length=20),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_orientation',
            field=models.CharField(default='horizontal', max_length=20),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_show_range',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='reporttheme',
            name='severity_table_ranges',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
