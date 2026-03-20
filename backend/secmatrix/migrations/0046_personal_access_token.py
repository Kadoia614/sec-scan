import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0045_alter_chatgptsettings_prompt'),
    ]

    operations = [
        migrations.CreateModel(
            name='PersonalAccessToken',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('updated', models.DateTimeField(auto_now=True)),
                ('enabled', models.BooleanField(default=True)),
                ('name', models.CharField(max_length=255)),
                ('token_hash', models.CharField(max_length=128, unique=True)),
                ('token_prefix', models.CharField(default='', max_length=10)),
                ('access', models.CharField(choices=[('read', 'Somente leitura'), ('write', 'Leitura e escrita')], default='read', max_length=10)),
                ('expires_at', models.DateTimeField()),
                ('last_used_at', models.DateTimeField(blank=True, null=True)),
                ('revoked', models.BooleanField(default=False)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='personal_access_tokens', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Personal Access Token',
                'verbose_name_plural': 'Personal Access Tokens',
                'ordering': ['-created'],
            },
        ),
    ]
