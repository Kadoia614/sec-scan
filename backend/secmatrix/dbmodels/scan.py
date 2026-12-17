from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class ScanJob(Base):
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    PROFILE_CHOICES = [
        ('smart', 'Smart'), ('quick', 'Quick'), ('web', 'Web'),
        ('api', 'API'), ('repository', 'Repository'),
        ('container', 'Container'), ('full', 'Full'),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='scan_jobs',
    )
    pentest = models.ForeignKey(
        'secmatrix.Pentest', null=True, blank=True, on_delete=models.CASCADE,
        related_name='scan_jobs',
    )
    name = models.CharField(max_length=255, blank=True, default='')
    profile = models.CharField(max_length=20, choices=PROFILE_CHOICES, default='smart')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued', db_index=True)
    authorized = models.BooleanField(default=False)
    active_scan = models.BooleanField(default=False)
    active_authorized = models.BooleanField(default=False)
    inputs = models.JSONField(default=dict, blank=True)
    config = models.JSONField(default=dict, blank=True)
    credentials_encrypted = models.TextField(blank=True, default='')
    progress = models.PositiveSmallIntegerField(default=0)
    current_tool = models.CharField(max_length=50, blank=True, default='')
    error = models.TextField(blank=True, default='')
    summary = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    retention_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created']
        indexes = [models.Index(fields=['status', 'created'], name='scan_job_status_created')]


class ScanTask(Base):
    STATUS_CHOICES = ScanJob.STATUS_CHOICES + [
        ('planned', 'Planned'), ('skipped', 'Skipped'), ('timeout', 'Timeout'),
    ]

    job = models.ForeignKey(ScanJob, on_delete=models.CASCADE, related_name='tasks')
    tool = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued', db_index=True)
    order = models.PositiveSmallIntegerField(default=0)
    command = models.JSONField(default=list, blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['order', 'created']
        constraints = [
            models.UniqueConstraint(fields=['job', 'tool'], name='unique_scan_job_tool'),
        ]


class ScanFinding(Base):
    STATUS_CHOICES = [
        ('candidate', 'Candidate'), ('accepted', 'Accepted'),
        ('rejected', 'Rejected'), ('false_positive', 'False positive'),
        ('risk_accepted', 'Risk accepted'), ('duplicate', 'Duplicate'),
    ]
    SEVERITY_CHOICES = [
        ('critical', 'Critical'), ('high', 'High'), ('medium', 'Medium'),
        ('low', 'Low'), ('info', 'Informational'), ('unknown', 'Unknown'),
    ]
    CONFIDENCE_CHOICES = [('high', 'High'), ('medium', 'Medium'), ('low', 'Low')]

    job = models.ForeignKey(ScanJob, on_delete=models.CASCADE, related_name='findings')
    task = models.ForeignKey(
        ScanTask, null=True, blank=True, on_delete=models.SET_NULL, related_name='findings',
    )
    tool = models.CharField(max_length=50)
    rule_id = models.CharField(max_length=255, blank=True, default='')
    fingerprint = models.CharField(max_length=64)
    title = models.CharField(max_length=500)
    description = models.TextField(blank=True, default='')
    recommendation = models.TextField(blank=True, default='')
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='unknown', db_index=True)
    confidence = models.CharField(max_length=20, choices=CONFIDENCE_CHOICES, default='medium')
    location = models.JSONField(default=dict, blank=True)
    identifiers = models.JSONField(default=dict, blank=True)
    references = models.JSONField(default=list, blank=True)
    evidence = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='candidate', db_index=True)
    duplicate_of = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='duplicates',
    )
    accepted_activity = models.ForeignKey(
        'secmatrix.Activity', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='scan_findings',
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='reviewed_scan_findings',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['severity', 'tool', 'title']
        constraints = [
            models.UniqueConstraint(fields=['job', 'fingerprint'], name='unique_scan_fingerprint'),
        ]


class ScanArtifact(Base):
    job = models.ForeignKey(ScanJob, on_delete=models.CASCADE, related_name='artifacts')
    task = models.ForeignKey(
        ScanTask, null=True, blank=True, on_delete=models.SET_NULL, related_name='artifacts',
    )
    kind = models.CharField(max_length=50, default='raw')
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to='scans/%Y/%m/%d', max_length=500)
    content_type = models.CharField(max_length=120, blank=True, default='application/octet-stream')
    size = models.BigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True, default='')

    class Meta:
        ordering = ['created']
