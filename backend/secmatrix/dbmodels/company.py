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

    # White-label: overrides the consultancy branding on the generated PDF
    white_label_enabled = models.BooleanField(
        default=False,
        help_text='Usa a logo e o nome configurados abaixo no PDF, no lugar da marca padrão.',
    )
    report_company_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Nome exibido no relatório no lugar da empresa de consultoria padrão.',
    )
    report_logo = models.FileField(
        upload_to='white_label',
        max_length=500,
        blank=True,
        default='',
        help_text='Logo normalizada (PNG com fundo transparente) usada na capa do relatório.',
    )
    report_logo_width = models.PositiveIntegerField(default=0)
    report_logo_height = models.PositiveIntegerField(default=0)

    # Which report theme this company's PDFs use. Null = inherit the global
    # default theme (ReportTheme.is_default).
    report_theme = models.ForeignKey(
        'secmatrix.ReportTheme',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='companies',
        help_text='Tema visual do relatório PDF. Vazio = usa o tema padrão.',
    )

    def get_report_company_name(self, fallback):
        """Consultancy name to print on the report."""
        if self.white_label_enabled and self.report_company_name.strip():
            return self.report_company_name.strip()
        return fallback

    class Meta:
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'
        ordering = ['name']

    def __str__(self):
        return self.name
