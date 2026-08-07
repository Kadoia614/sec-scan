from django.db import models

from secmatrix.dbmodels.base import Base


class Company(Base):
    REPORT_LANGUAGE_CHOICES = [
        ('pt-br', 'Português (Brasil)'),
        ('en', 'English'),
    ]

    name = models.CharField(max_length=255)
    cnpj = models.CharField(max_length=18, unique=True, blank=True, null=True)
    report_language = models.CharField(
        max_length=10,
        choices=REPORT_LANGUAGE_CHOICES,
        default='pt-br',
        help_text='Idioma usado nos textos fixos dos relatórios e na geração por IA.',
    )

    class Meta:
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'
        ordering = ['name']

    def __str__(self):
        return self.name
