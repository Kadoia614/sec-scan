import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0067_uisettings'),
    ]

    operations = [
        migrations.CreateModel(
            name='ReportTheme',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('updated', models.DateTimeField(auto_now=True)),
                ('enabled', models.BooleanField(default=True)),
                ('name', models.CharField(default='Tema', help_text='Nome do tema na biblioteca.', max_length=120)),
                ('is_default', models.BooleanField(default=False, help_text='Tema usado por padrão quando a empresa não escolheu outro. Apenas um tema pode ser o padrão.')),
                ('color_primary', models.CharField(default='#dc3545', help_text='Cor de destaque: títulos de seção, separadores, cabeçalho.', max_length=20)),
                ('color_text', models.CharField(default='#333333', max_length=20)),
                ('color_cover_bg', models.CharField(default='#1a1a1a', max_length=20)),
                ('color_cover_title', models.CharField(default='#ffffff', max_length=20)),
                ('color_cover_accent', models.CharField(default='#dc3545', max_length=20)),
                ('color_table_header_bg', models.CharField(default='#1a1a1a', max_length=20)),
                ('color_table_header_text', models.CharField(default='#ffffff', max_length=20)),
                ('risk_colors', models.JSONField(blank=True, default=dict, help_text='Paleta por severidade (critical/high/medium/low/info). Chaves ausentes usam o padrão.')),
                ('font_family', models.CharField(default='"Helvetica Neue", Helvetica, Arial, sans-serif', max_length=255)),
                ('font_size_base', models.FloatField(default=10.0, help_text='Tamanho base do corpo em pt.')),
                ('header_enabled', models.BooleanField(default=True)),
                ('header_text', models.CharField(blank=True, default='', help_text='Vazio = texto padrão por idioma. Placeholders: {company}, {consultant}.', max_length=255)),
                ('header_color', models.CharField(default='#dc3545', max_length=20)),
                ('header_show_rule', models.BooleanField(default=True, help_text='Mostra a linha divisória sob o cabeçalho.')),
                ('footer_enabled', models.BooleanField(default=True)),
                ('footer_left_text', models.CharField(blank=True, default='', help_text='Vazio = texto padrão por idioma. Placeholders: {company}, {consultant}.', max_length=255)),
                ('footer_show_page_numbers', models.BooleanField(default=True)),
                ('cover_layout', models.CharField(choices=[('classic', 'Clássico (barra lateral)'), ('centered', 'Centralizado'), ('left_bar', 'Barra à esquerda'), ('minimal', 'Minimalista')], default='classic', max_length=20)),
                ('cover_title_override', models.CharField(blank=True, default='', help_text='Vazio = título padrão por idioma.', max_length=255)),
                ('cover_show_watermark', models.BooleanField(default=True)),
                ('cover_logo_position', models.CharField(choices=[('bottom_right', 'Inferior direita'), ('bottom_center', 'Inferior centro'), ('bottom_left', 'Inferior esquerda'), ('top_right', 'Superior direita')], default='bottom_right', max_length=20)),
                ('extra', models.JSONField(blank=True, default=dict)),
            ],
            options={
                'verbose_name': 'Report Theme',
                'verbose_name_plural': 'Report Themes',
                'ordering': ['-is_default', 'name'],
            },
        ),
        migrations.AddField(
            model_name='company',
            name='report_theme',
            field=models.ForeignKey(blank=True, help_text='Tema visual do relatório PDF. Vazio = usa o tema padrão.', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='companies', to='secmatrix.reporttheme'),
        ),
    ]
