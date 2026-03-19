from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class RefutedDetection(Base):
    """
    Archive of refuted detection data.
    When a detection is refuted, all detection info, responses, and evidences
    are moved here. The original DetectionLog is reset to a clean state.
    """
    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.CASCADE,
        related_name='refuted_detections',
    )
    activity = models.ForeignKey(
        'secmatrix.Activity',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='refuted_detections',
    )
    detection_log = models.ForeignKey(
        'secmatrix.DetectionLog',
        on_delete=models.CASCADE,
        related_name='refuted_archives',
    )

    # Snapshot of detection data at time of refutation
    detection_data = models.JSONField(
        default=dict,
        help_text='Snapshot of detection fields at time of refutation',
    )
    # Snapshot of responses
    responses_data = models.JSONField(
        default=list,
        help_text='Snapshot of response logs at time of refutation',
    )
    # Evidence file references (kept in storage, referenced by path)
    evidences_data = models.JSONField(
        default=list,
        help_text='Snapshot of evidence metadata at time of refutation',
    )

    # Refutation audit
    refuted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='refuted_detection_archives',
    )
    refuted_at = models.DateTimeField()
    refutation_reason = models.TextField()

    class Meta:
        verbose_name = 'Refuted Detection'
        verbose_name_plural = 'Refuted Detections'
        ordering = ['-refuted_at']

    def __str__(self):
        return f'Refuted detection for {self.activity} by {self.refuted_by}'
