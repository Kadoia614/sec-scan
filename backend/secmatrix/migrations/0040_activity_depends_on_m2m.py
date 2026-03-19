"""Convert Activity.depends_on from ForeignKey to ManyToManyField.

Preserves existing dependency relationships by migrating data from
the old FK column to the new M2M table before removing the FK.
"""
from django.db import migrations, models


def migrate_fk_to_m2m(apps, schema_editor):
    """Copy existing depends_on FK values into the new M2M relationship."""
    Activity = apps.get_model('secmatrix', 'Activity')
    for activity in Activity.objects.filter(depends_on__isnull=False).select_related('depends_on'):
        activity.depends_on_activities.add(activity.depends_on)


def migrate_m2m_to_fk(apps, schema_editor):
    """Reverse: take the first M2M entry and set it as FK (lossy for multiple deps)."""
    Activity = apps.get_model('secmatrix', 'Activity')
    for activity in Activity.objects.all():
        first = activity.depends_on_activities.first()
        if first:
            activity.depends_on = first
            activity.save(update_fields=['depends_on'])


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0039_add_text_fields_to_pentest'),
    ]

    operations = [
        # Step 1: Add the new M2M field
        migrations.AddField(
            model_name='activity',
            name='depends_on_activities',
            field=models.ManyToManyField(
                blank=True,
                related_name='dependent_activities',
                to='secmatrix.activity',
            ),
        ),
        # Step 2: Copy FK data to M2M
        migrations.RunPython(migrate_fk_to_m2m, migrate_m2m_to_fk),
        # Step 3: Remove the old FK field
        migrations.RemoveField(
            model_name='activity',
            name='depends_on',
        ),
    ]
