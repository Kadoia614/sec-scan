"""Rebrand StrataSec -> SecMatrix: new field defaults + migrate existing rows that
still carry the old StrataSec defaults (customised values are left untouched)."""

from django.db import migrations, models

OLD_LOGO = '/assets/stratasec_light.png'
NEW_LOGO = 'https://media.sec4us.com.br/logo/sec4us-light-mode.png'
OLD_FAVICON = '/favicon.png'
NEW_FAVICON = 'https://media.sec4us.com.br/icon/favicon.ico'

OLD_BLACKLIST = 'sec4us,stratasec,admin,123456,password,senha,qwerty,abc123'
NEW_BLACKLIST = 'sec4us,admin,123456,password,senha,qwerty,abc123'


def forwards(apps, schema_editor):
    UiSettings = apps.get_model('secmatrix', 'UiSettings')
    UiSettings.objects.filter(logo_url=OLD_LOGO).update(logo_url=NEW_LOGO)
    UiSettings.objects.filter(favicon_url__in=['', OLD_FAVICON]).update(favicon_url=NEW_FAVICON)

    PasswordPolicy = apps.get_model('secmatrix', 'PasswordPolicy')
    PasswordPolicy.objects.filter(blacklist_words=OLD_BLACKLIST).update(blacklist_words=NEW_BLACKLIST)


def backwards(apps, schema_editor):
    UiSettings = apps.get_model('secmatrix', 'UiSettings')
    UiSettings.objects.filter(logo_url=NEW_LOGO).update(logo_url=OLD_LOGO)
    UiSettings.objects.filter(favicon_url=NEW_FAVICON).update(favicon_url=OLD_FAVICON)

    PasswordPolicy = apps.get_model('secmatrix', 'PasswordPolicy')
    PasswordPolicy.objects.filter(blacklist_words=NEW_BLACKLIST).update(blacklist_words=OLD_BLACKLIST)


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0083_backuparchive_kind_backuparchive_pentest'),
    ]

    operations = [
        migrations.AlterField(
            model_name='uisettings',
            name='logo_url',
            field=models.CharField(
                blank=True, default=NEW_LOGO, max_length=1000,
                help_text='URL externa ou caminho servido pelo backend para a logo do sistema.'),
        ),
        migrations.AlterField(
            model_name='uisettings',
            name='favicon_url',
            field=models.CharField(
                blank=True, default=NEW_FAVICON, max_length=1000,
                help_text='URL externa ou caminho servido pelo backend para o favicon.'),
        ),
        migrations.AlterField(
            model_name='passwordpolicy',
            name='blacklist_words',
            field=models.TextField(
                blank=True, default=NEW_BLACKLIST,
                help_text='Comma-separated list of blacklisted words'),
        ),
        migrations.RunPython(forwards, backwards),
    ]
