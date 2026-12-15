from django.db import migrations


def seed_ics_framework(apps, schema_editor):
    """Create the MITRE ATT&CK for ICS framework so it can be attached to a
    pentest type. Its tactics/techniques are populated separately with
    `manage.py ingest_mitre_attack --domain ics`."""
    Framework = apps.get_model('secmatrix', 'Framework')
    Framework.objects.update_or_create(
        slug='mitre_ics',
        defaults={
            'name': 'MITRE ATT&CK for ICS',
            'framework_type': 'mitre_ics',
            'description': (
                'MITRE ATT&CK for ICS is a knowledge base of adversary tactics '
                'and techniques against industrial control systems (ICS/OT).'
            ),
            'version': 'v20',
            'url': 'https://attack.mitre.org/matrices/ics/',
        },
    )


def reverse_seed(apps, schema_editor):
    Framework = apps.get_model('secmatrix', 'Framework')
    Framework.objects.filter(slug='mitre_ics').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0074_mitretactic_domain_mitretechnique_domain_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_ics_framework, reverse_seed),
    ]
