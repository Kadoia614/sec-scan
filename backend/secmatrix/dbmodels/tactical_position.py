from django.db import models

from secmatrix.dbmodels.base import Base


class TacticalPosition(Base):
    """
    Configurable list of tactical positions (e.g. SOC, NOC, Data Center, etc.)
    Used by Blue Team when registering detections to indicate the tactical
    position from which the detection/response was performed.
    """
    name = models.CharField(max_length=150, unique=True)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Tactical Position'
        verbose_name_plural = 'Tactical Positions'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name
