from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class DetectionLog(Base):
    STATUS_CHOICES = [
        ('blocked', 'Bloqueado'),
        ('partial_block', 'Bloqueado parcialmente'),
        ('not_detected', 'Nao detectado'),
        ('detected', 'Detectado'),
        ('partial_detect', 'Detectado parcialmente'),
        ('not_applicable', 'Nao aplicavel'),
        ('not_integrated', 'Nao integrado'),
    ]

    CONFIDENCE_CHOICES = [
        ('low', 'Baixa'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('critical', 'Critica'),
    ]

    DETECTION_METHOD_CHOICES = [
        ('siem', 'SIEM'),
        ('edr', 'EDR'),
        ('ids_ips', 'IDS/IPS'),
        ('ndr', 'NDR'),
        ('waf', 'WAF'),
        ('dlp', 'DLP'),
        ('av', 'Antivirus'),
        ('email_gateway', 'Email Gateway'),
        ('manual', 'Analise Manual'),
        ('threat_hunting', 'Threat Hunting'),
        ('log_analysis', 'Analise de Logs'),
        ('user_report', 'Reporte de Usuario'),
        ('hardening', 'Hardening'),
        ('other', 'Outro'),
    ]

    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.CASCADE,
        related_name='detection_logs',
    )
    activity = models.ForeignKey(
        'secmatrix.Activity',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='detection_logs',
    )
    detected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='detections_made',
    )
    detected_at = models.DateTimeField(
        help_text='Data/hora em que a atividade foi detectada',
    )
    detection_method = models.CharField(
        max_length=30,
        choices=DETECTION_METHOD_CHOICES,
        default='other',
    )
    detection_source = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Nome da ferramenta/alerta especifico',
    )
    alert_triggered_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora em que o alerta automatico foi disparado',
    )
    is_true_positive = models.BooleanField(
        default=True,
        help_text='Se a deteccao e um verdadeiro positivo',
    )
    confidence = models.CharField(
        max_length=20,
        choices=CONFIDENCE_CHOICES,
        default='medium',
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='not_detected',
        help_text='Status kept for backward compat; prefer status_tool/status_siem',
    )
    status_tool = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='not_detected',
        help_text='Status da deteccao por ferramenta',
    )
    status_siem = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='not_detected',
        help_text='Status da deteccao pelo SIEM',
    )
    tools = models.ManyToManyField(
        'secmatrix.DetectionTool',
        blank=True,
        related_name='detection_logs',
        help_text='Ferramentas que detectaram a atividade',
    )
    tool_other = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Ferramenta(s) nao listada(s)',
    )
    tactical_position = models.ForeignKey(
        'secmatrix.TacticalPosition',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detection_logs',
        help_text='Posição tática onde a detecção/resposta foi executada',
    )
    observations = models.TextField(blank=True, default='')

    # Blue Team timestamps
    tool_detected_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora da deteccao pela ferramenta',
    )
    tool_contained_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora da contencao pela ferramenta',
    )
    siem_detected_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora da deteccao pelo SIEM',
    )
    siem_contained_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora da contencao pelo SIEM',
    )

    # Refutation fields (Purple/Red Team can contest Blue Team detections)
    refuted = models.BooleanField(
        default=False,
        help_text='Se a deteccao foi refutada pelo Purple/Red Team',
    )
    refuted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detections_refuted',
    )
    refuted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora da refutacao',
    )
    refutation_reason = models.TextField(
        blank=True,
        default='',
        help_text='Motivo da refutacao pelo Purple/Red Team',
    )

    class Meta:
        verbose_name = 'Detection Log'
        verbose_name_plural = 'Detection Logs'
        ordering = ['-detected_at']

    def __str__(self):
        activity_name = self.activity.name if self.activity else 'Falso Positivo'
        return f'Detection: {activity_name} by {self.detected_by}'