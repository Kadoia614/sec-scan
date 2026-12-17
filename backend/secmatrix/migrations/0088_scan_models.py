from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ('secmatrix', '0087_widen_placeholder_idx'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ScanJob',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)), ('updated', models.DateTimeField(auto_now=True)),
                ('enabled', models.BooleanField(default=True)), ('name', models.CharField(blank=True, default='', max_length=255)),
                ('profile', models.CharField(choices=[('smart', 'Smart'), ('quick', 'Quick'), ('web', 'Web'), ('api', 'API'), ('repository', 'Repository'), ('container', 'Container'), ('full', 'Full')], default='smart', max_length=20)), ('status', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('completed', 'Completed'), ('failed', 'Failed'), ('cancelled', 'Cancelled')], db_index=True, default='queued', max_length=20)),
                ('authorized', models.BooleanField(default=False)), ('active_scan', models.BooleanField(default=False)),
                ('active_authorized', models.BooleanField(default=False)), ('inputs', models.JSONField(blank=True, default=dict)),
                ('config', models.JSONField(blank=True, default=dict)), ('credentials_encrypted', models.TextField(blank=True, default='')),
                ('progress', models.PositiveSmallIntegerField(default=0)), ('current_tool', models.CharField(blank=True, default='', max_length=50)),
                ('error', models.TextField(blank=True, default='')), ('summary', models.JSONField(blank=True, default=dict)),
                ('started_at', models.DateTimeField(blank=True, null=True)), ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('heartbeat_at', models.DateTimeField(blank=True, null=True)), ('retention_until', models.DateTimeField(blank=True, null=True)),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='scan_jobs', to=settings.AUTH_USER_MODEL)),
                ('pentest', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='scan_jobs', to='secmatrix.pentest')),
            ], options={'ordering': ['-created']},
        ),
        migrations.CreateModel(
            name='ScanTask',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)), ('updated', models.DateTimeField(auto_now=True)), ('enabled', models.BooleanField(default=True)),
                ('tool', models.CharField(max_length=50)), ('status', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('completed', 'Completed'), ('failed', 'Failed'), ('cancelled', 'Cancelled'), ('planned', 'Planned'), ('skipped', 'Skipped'), ('timeout', 'Timeout')], db_index=True, default='queued', max_length=20)),
                ('order', models.PositiveSmallIntegerField(default=0)), ('command', models.JSONField(blank=True, default=list)),
                ('exit_code', models.IntegerField(blank=True, null=True)), ('started_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)), ('error', models.TextField(blank=True, default='')),
                ('job', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tasks', to='secmatrix.scanjob')),
            ], options={'ordering': ['order', 'created']},
        ),
        migrations.CreateModel(
            name='ScanFinding',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)), ('updated', models.DateTimeField(auto_now=True)), ('enabled', models.BooleanField(default=True)),
                ('tool', models.CharField(max_length=50)), ('rule_id', models.CharField(blank=True, default='', max_length=255)),
                ('fingerprint', models.CharField(max_length=64)), ('title', models.CharField(max_length=500)),
                ('description', models.TextField(blank=True, default='')), ('recommendation', models.TextField(blank=True, default='')),
                ('severity', models.CharField(choices=[('critical', 'Critical'), ('high', 'High'), ('medium', 'Medium'), ('low', 'Low'), ('info', 'Informational'), ('unknown', 'Unknown')], db_index=True, default='unknown', max_length=20)), ('confidence', models.CharField(choices=[('high', 'High'), ('medium', 'Medium'), ('low', 'Low')], default='medium', max_length=20)),
                ('location', models.JSONField(blank=True, default=dict)), ('identifiers', models.JSONField(blank=True, default=dict)),
                ('references', models.JSONField(blank=True, default=list)), ('evidence', models.JSONField(blank=True, default=dict)),
                ('status', models.CharField(choices=[('candidate', 'Candidate'), ('accepted', 'Accepted'), ('rejected', 'Rejected'), ('false_positive', 'False positive'), ('risk_accepted', 'Risk accepted'), ('duplicate', 'Duplicate')], db_index=True, default='candidate', max_length=20)), ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('accepted_activity', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='scan_findings', to='secmatrix.activity')),
                ('duplicate_of', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='duplicates', to='secmatrix.scanfinding')),
                ('job', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='findings', to='secmatrix.scanjob')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_scan_findings', to=settings.AUTH_USER_MODEL)),
                ('task', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='findings', to='secmatrix.scantask')),
            ], options={'ordering': ['severity', 'tool', 'title']},
        ),
        migrations.CreateModel(
            name='ScanArtifact',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created', models.DateTimeField(auto_now_add=True)), ('updated', models.DateTimeField(auto_now=True)), ('enabled', models.BooleanField(default=True)),
                ('kind', models.CharField(default='raw', max_length=50)), ('name', models.CharField(max_length=255)),
                ('file', models.FileField(max_length=500, upload_to='scans/%Y/%m/%d')), ('content_type', models.CharField(blank=True, default='application/octet-stream', max_length=120)),
                ('size', models.BigIntegerField(default=0)), ('sha256', models.CharField(blank=True, default='', max_length=64)),
                ('job', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='artifacts', to='secmatrix.scanjob')),
                ('task', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='artifacts', to='secmatrix.scantask')),
            ], options={'ordering': ['created']},
        ),
        migrations.AddIndex(model_name='scanjob', index=models.Index(fields=['status', 'created'], name='scan_job_status_created')),
        migrations.AddConstraint(model_name='scantask', constraint=models.UniqueConstraint(fields=('job', 'tool'), name='unique_scan_job_tool')),
        migrations.AddConstraint(model_name='scanfinding', constraint=models.UniqueConstraint(fields=('job', 'fingerprint'), name='unique_scan_fingerprint')),
    ]
