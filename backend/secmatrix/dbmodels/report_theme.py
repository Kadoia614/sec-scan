from django.db import models

from secmatrix.dbmodels.base import Base


# Built-in defaults that reproduce the current (pre-theme) report look exactly.
DEFAULT_RISK_COLORS = {
    'critical': '#dc3545',
    'high': '#fd7e14',
    'medium': '#ffc107',
    'low': '#28a745',
    'info': '#17a2b8',
}


class ReportTheme(Base):
    """A reusable visual theme for generated PDF reports.

    Themes form a named library: several may exist at once. Exactly one is the
    global default (``is_default``); a company may point at a specific theme
    (``Company.report_theme``) or inherit the default. Resolution falls back
    company choice -> global default -> built-in field defaults, so report
    generation never depends on a theme row existing.
    """

    COVER_LAYOUT_CHOICES = [
        ('classic', 'Clássico (barra lateral)'),
        ('centered', 'Centralizado'),
        ('left_bar', 'Barra à esquerda'),
        ('minimal', 'Minimalista'),
    ]

    LOGO_POSITION_CHOICES = [
        ('bottom_right', 'Inferior direita'),
        ('bottom_center', 'Inferior centro'),
        ('bottom_left', 'Inferior esquerda'),
        ('top_right', 'Superior direita'),
    ]

    name = models.CharField(max_length=120, default='Tema', help_text='Nome do tema na biblioteca.')
    is_default = models.BooleanField(
        default=False,
        help_text='Tema usado por padrão quando a empresa não escolheu outro. '
                  'Apenas um tema pode ser o padrão.',
    )

    # ---------- Colors ----------
    color_primary = models.CharField(
        max_length=20, default='#dc3545',
        help_text='Cor de destaque: títulos de seção, separadores, cabeçalho.',
    )
    color_text = models.CharField(max_length=20, default='#333333')
    color_cover_bg = models.CharField(max_length=20, default='#1a1a1a')
    color_cover_title = models.CharField(max_length=20, default='#ffffff')
    color_cover_accent = models.CharField(max_length=20, default='#dc3545')
    color_table_header_bg = models.CharField(max_length=20, default='#1a1a1a')
    color_table_header_text = models.CharField(max_length=20, default='#ffffff')
    risk_colors = models.JSONField(
        default=dict, blank=True,
        help_text='Paleta por severidade (critical/high/medium/low/info). '
                  'Chaves ausentes usam o padrão.',
    )

    # ---------- Typography ----------
    font_family = models.CharField(
        max_length=255,
        default='"Helvetica Neue", Helvetica, Arial, sans-serif',
    )
    font_size_base = models.FloatField(
        default=10.0, help_text='Tamanho base do corpo em pt.',
    )

    # ---------- Header ----------
    header_enabled = models.BooleanField(default=True)
    header_text = models.CharField(
        max_length=255, blank=True, default='',
        help_text='Vazio = texto padrão por idioma. '
                  'Placeholders: {company}, {consultant}.',
    )
    header_color = models.CharField(max_length=20, default='#dc3545')
    header_show_rule = models.BooleanField(
        default=True, help_text='Mostra a linha divisória sob o cabeçalho.',
    )

    # ---------- Footer ----------
    footer_enabled = models.BooleanField(default=True)
    footer_left_text = models.CharField(
        max_length=255, blank=True, default='',
        help_text='Vazio = texto padrão por idioma. '
                  'Placeholders: {company}, {consultant}.',
    )
    footer_show_page_numbers = models.BooleanField(default=True)

    # ---------- Cover ----------
    cover_layout = models.CharField(
        max_length=20, choices=COVER_LAYOUT_CHOICES, default='classic',
    )
    cover_title_override = models.CharField(
        max_length=255, blank=True, default='',
        help_text='Vazio = título padrão por idioma.',
    )
    cover_show_watermark = models.BooleanField(default=True)
    cover_logo_position = models.CharField(
        max_length=20, choices=LOGO_POSITION_CHOICES, default='bottom_right',
    )

    # Escape hatch for future theme knobs without a migration.
    extra = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = 'Report Theme'
        verbose_name_plural = 'Report Themes'
        ordering = ['-is_default', 'name']

    def __str__(self):
        return self.name or f'ReportTheme<{self.pk}>'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Keep a single default: demote every other theme when this one wins.
        if self.is_default:
            ReportTheme.objects.exclude(pk=self.pk).filter(
                is_default=True,
            ).update(is_default=False)

    def effective_risk_colors(self):
        """Risk palette with built-in defaults filling any missing/blank key."""
        merged = dict(DEFAULT_RISK_COLORS)
        if isinstance(self.risk_colors, dict):
            merged.update({k: v for k, v in self.risk_colors.items() if v})
        return merged

    @classmethod
    def get_default(cls):
        """Return the global default theme, creating it on first use."""
        theme = cls.objects.filter(is_default=True, enabled=True).first()
        if theme:
            return theme
        theme = cls.objects.filter(enabled=True).order_by('created').first()
        if theme:
            return theme
        return cls.objects.create(name='Padrão', is_default=True)

    @classmethod
    def resolve_for(cls, company):
        """Theme used for a company's reports: its choice, else the default."""
        chosen = getattr(company, 'report_theme', None) if company else None
        if chosen and chosen.enabled:
            return chosen
        return cls.get_default()
