from django.db import models

from secmatrix.dbmodels.base import Base


class ActivityShare(Base):
    activity = models.ForeignKey(
        'secmatrix.Activity',
        on_delete=models.CASCADE,
        related_name='shares',
    )
    user = models.ForeignKey(
        'secmatrix.User',
        on_delete=models.CASCADE,
        related_name='activity_shares',
    )

    class Meta:
        verbose_name = 'Activity Share'
        verbose_name_plural = 'Activity Shares'
        ordering = ['created']
        unique_together = [('activity', 'user')]

    def __str__(self):
        return f'{self.activity} -> {self.user}'
