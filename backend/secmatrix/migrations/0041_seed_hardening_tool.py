from django.db import migrations


def add_hardening(apps, schema_editor):
    DetectionTool = apps.get_model('secmatrix', 'DetectionTool')
    DetectionTool.objects.get_or_create(name='Hardening', defaults={'order': 16})


def remove_hardening(apps, schema_editor):
    DetectionTool = apps.get_model('secmatrix', 'DetectionTool')
    DetectionTool.objects.filter(name='Hardening').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0040_activity_depends_on_m2m'),
    ]

    operations = [
        migrations.RunPython(add_hardening, remove_hardening),
    ]
