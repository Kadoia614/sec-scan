from django.db import models

from secmatrix.dbmodels.base import Base


class TacticalPosition(Base):
    """
    Configurable list of tactical positions (e.g. SOC, NOC, Data Center, etc.)
    Used by Blue Team when registering detections to indicate the tactical
    position from which the detection/response was performed.
    Scoped per pentest.
    """
    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.CASCADE,
        related_name='tactical_positions',
    )
    name = models.CharField(max_length=150)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Tactical Position'
        verbose_name_plural = 'Tactical Positions'
        ordering = ['order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['pentest', 'name'],
                condition=models.Q(enabled=True),
                name='unique_tactical_position_per_pentest',
            ),
        ]

    def __str__(self):
        return self.name
