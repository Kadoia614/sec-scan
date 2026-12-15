import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0066_pentest_private_owner'),
    ]

    operations = [
        migrations.CreateModel(
            name='UiSettings',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('updated', models.DateTimeField(auto_now=True)),
                ('enabled', models.BooleanField(default=True)),
                ('logo_url', models.CharField(blank=True, default='/assets/stratasec_light.png', help_text='URL externa ou caminho servido pelo backend para a logo do sistema.', max_length=1000)),
                ('logo_alignment', models.CharField(choices=[('left', 'Esquerda'), ('center', 'Centralizada'), ('right', 'Direita')], default='center', max_length=10)),
                ('sidebar_active_color', models.CharField(default='#34d399', help_text='Cor (hex) do item selecionado no menu lateral.', max_length=20)),
                ('favicon_url', models.CharField(blank=True, default='/favicon.png', help_text='URL externa ou caminho servido pelo backend para o favicon.', max_length=1000)),
            ],
            options={
                'verbose_name': 'UI Settings',
                'verbose_name_plural': 'UI Settings',
            },
        ),
    ]
