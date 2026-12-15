from django.db import migrations


def bump_version(apps, schema_editor):
    """Bump the Enterprise ATT&CK framework label to v20 (v19 split
    Defense Evasion into Stealth + Defense Impairment; the data itself
    is refreshed by the ingest_mitre_attack command)."""
    Framework = apps.get_model('secmatrix', 'Framework')
    Framework.objects.filter(slug='mitre_attack').update(version='v20')


def reverse(apps, schema_editor):
    Framework = apps.get_model('secmatrix', 'Framework')
    Framework.objects.filter(slug='mitre_attack').update(version='v15')


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0077_mitretechnique_search_index'),
    ]

    operations = [
        migrations.RunPython(bump_version, reverse),
    ]
