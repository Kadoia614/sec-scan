from django.db import models

from secmatrix.dbmodels.base import Base


class DetectionTool(Base):
    """
    Configurable list of detection tools (Firewall, EDR/XDR, etc.)
    Managed in global settings. Used by Blue Team when registering detections.
    """
    name = models.CharField(max_length=100)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Detection Tool'
        verbose_name_plural = 'Detection Tools'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name
