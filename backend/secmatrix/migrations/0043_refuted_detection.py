import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
import uuid


def migrate_existing_refuted(apps, schema_editor):
    """Move existing refuted DetectionLog data into RefutedDetection archive."""
    DetectionLog = apps.get_model('secmatrix', 'DetectionLog')
    ResponseLog = apps.get_model('secmatrix', 'ResponseLog')
    DetectionEvidence = apps.get_model('secmatrix', 'DetectionEvidence')
    RefutedDetection = apps.get_model('secmatrix', 'RefutedDetection')

    refuted_dets = DetectionLog.objects.filter(refuted=True, enabled=True)

    for det in refuted_dets:
        # Snapshot detection data
        detection_data = {
            'detected_by_id': str(det.detected_by_id) if det.detected_by_id else None,
            'detected_at': det.detected_at.isoformat() if det.detected_at else None,
            'detection_method': det.detection_method,
            'detection_source': det.detection_source,
            'alert_triggered_at': det.alert_triggered_at.isoformat() if det.alert_triggered_at else None,
            'is_true_positive': det.is_true_positive,
            'confidence': det.confidence,
            'status': det.status,
            'status_tool': det.status_tool,
            'status_siem': det.status_siem,
            'tool_other': det.tool_other,
            'observations': det.observations,
            'tool_detected_at': det.tool_detected_at.isoformat() if det.tool_detected_at else None,
            'tool_contained_at': det.tool_contained_at.isoformat() if det.tool_contained_at else None,
            'siem_detected_at': det.siem_detected_at.isoformat() if det.siem_detected_at else None,
            'siem_contained_at': det.siem_contained_at.isoformat() if det.siem_contained_at else None,
            'tool_ids': [str(t.id) for t in det.tools.all()],
        }

        # Snapshot responses
        responses_data = []
        for resp in ResponseLog.objects.filter(detection=det, enabled=True):
            resp_evidences = []
            for ev in DetectionEvidence.objects.filter(response=resp, enabled=True):
                resp_evidences.append({
                    'id': str(ev.id),
                    'file': ev.file.name if ev.file else '',
                    'thumbnail': ev.thumbnail.name if ev.thumbnail else '',
                    'name': ev.name,
                    'file_name': ev.file_name,
                    'file_type': ev.file_type,
                    'order': ev.order,
                })
            responses_data.append({
                'id': str(resp.id),
                'responded_by_id': str(resp.responded_by_id) if resp.responded_by_id else None,
                'response_started_at': resp.response_started_at.isoformat() if resp.response_started_at else None,
                'response_completed_at': resp.response_completed_at.isoformat() if resp.response_completed_at else None,
                'containment_action': resp.containment_action,
                'eradication_action': resp.eradication_action,
                'recovery_action': resp.recovery_action,
                'status': resp.status,
                'observations': resp.observations,
                'evidences': resp_evidences,
            })

        # Snapshot detection evidences
        evidences_data = []
        for ev in DetectionEvidence.objects.filter(detection=det, enabled=True):
            evidences_data.append({
                'id': str(ev.id),
                'file': ev.file.name if ev.file else '',
                'thumbnail': ev.thumbnail.name if ev.thumbnail else '',
                'name': ev.name,
                'file_name': ev.file_name,
                'file_type': ev.file_type,
                'order': ev.order,
            })

        # Create archive
        RefutedDetection.objects.create(
            id=uuid.uuid4(),
            pentest_id=det.pentest_id,
            activity_id=det.activity_id,
            detection_log=det,
            detection_data=detection_data,
            responses_data=responses_data,
            evidences_data=evidences_data,
            refuted_by_id=det.refuted_by_id,
            refuted_at=det.refuted_at,
            refutation_reason=det.refutation_reason,
        )

        # Clean the detection log (reset to empty state)
        det.status = 'not_detected'
        det.status_tool = 'not_detected'
        det.status_siem = 'not_detected'
        det.detection_method = 'other'
        det.detection_source = ''
        det.confidence = 'medium'
        det.is_true_positive = True
        det.observations = ''
        det.tool_other = ''
        det.tool_detected_at = None
        det.tool_contained_at = None
        det.siem_detected_at = None
        det.siem_contained_at = None
        det.alert_triggered_at = None
        det.tools.clear()
        det.save()

        # Soft-delete original responses and their evidences
        ResponseLog.objects.filter(detection=det).update(enabled=False)
        DetectionEvidence.objects.filter(detection=det, enabled=True).update(enabled=False)


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0042_pentest_closed_fields'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RefutedDetection',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('updated', models.DateTimeField(auto_now=True)),
                ('enabled', models.BooleanField(default=True)),
                ('detection_data', models.JSONField(default=dict)),
                ('responses_data', models.JSONField(default=list)),
                ('evidences_data', models.JSONField(default=list)),
                ('refuted_at', models.DateTimeField()),
                ('refutation_reason', models.TextField()),
                ('activity', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='refuted_detections',
                    to='secmatrix.activity',
                )),
                ('detection_log', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='refuted_archives',
                    to='secmatrix.detectionlog',
                )),
                ('pentest', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='refuted_detections',
                    to='secmatrix.pentest',
                )),
                ('refuted_by', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='refuted_detection_archives',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'verbose_name': 'Refuted Detection',
                'verbose_name_plural': 'Refuted Detections',
                'ordering': ['-refuted_at'],
            },
        ),
        migrations.RunPython(migrate_existing_refuted, migrations.RunPython.noop),
    ]
