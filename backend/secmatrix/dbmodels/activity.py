from django.db import models

from secmatrix.dbmodels.base import Base


class Activity(Base):
    STATUS_CHOICES = [
        ('running', 'Em execucao'),
        ('success', 'Executado com sucesso'),
        ('failure', 'Executado sem sucesso'),
        ('caveat', 'Executado com ressalvas'),
    ]

    RISK_CHOICES = [
        ('critical', 'Critico'),
        ('high', 'Alto'),
        ('medium', 'Medio'),
        ('low', 'Baixo'),
        ('info', 'Informacional'),
    ]

    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.CASCADE,
        related_name='activities',
    )
    framework = models.ForeignKey(
        'secmatrix.Framework',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
    )
    technique = models.ForeignKey(
        'secmatrix.MitreTechnique',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
    )
    # Which ATT&CK tactic/phase this scenario represents. A technique can map to
    # several tactics; this pins the one the scenario belongs to, so the sidebar
    # nav counts it under a single phase instead of every tactic of the
    # technique. Resolved from the technique's primary tactic when unset.
    tactic = models.ForeignKey(
        'secmatrix.MitreTactic',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
    )
    owasp_item = models.ForeignKey(
        'secmatrix.OwaspItem',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
    )
    owasp_test_guides = models.ManyToManyField(
        'secmatrix.OwaspTestGuide',
        blank=True,
        related_name='activities',
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    start_datetime = models.DateTimeField(null=True, blank=True)
    end_datetime = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='running')
    risk = models.CharField(max_length=20, choices=RISK_CHOICES, null=True, blank=True)
    caveat_description = models.TextField(blank=True, default='')
    tactical_position = models.ForeignKey(
        'secmatrix.TacticalPosition',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        help_text='Posição tática de execução do cenário',
    )
    origin = models.JSONField(default=list, blank=True)
    destination = models.JSONField(default=list, blank=True)
    recommendation = models.TextField(blank=True, default='')
    display_order = models.IntegerField(default=999999, help_text='Ordem de exibição nos relatórios')
    depends_on_activities = models.ManyToManyField(
        'self',
        symmetrical=False,
        blank=True,
        related_name='dependent_activities',
    )

    class Meta:
        verbose_name = 'Activity'
        verbose_name_plural = 'Activities'
        ordering = ['display_order', '-created']

    def __str__(self):
        return f'{self.name} ({self.pentest})'
