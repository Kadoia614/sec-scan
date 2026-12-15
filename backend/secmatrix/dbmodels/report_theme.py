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

    # Anchors for theme images placed on the cover.
    IMAGE_ANCHORS = {
        'top_left', 'top_center', 'top_right',
        'middle_left', 'middle_center', 'middle_right',
        'bottom_left', 'bottom_center', 'bottom_right',
    }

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
    cover_hide_default_art = models.BooleanField(
        default=False,
        help_text='Oculta a arte padrão da capa (escudo, marca d\'água e logo) '
                  'para que apenas as imagens do tema apareçam.',
    )

    # Images embedded in the theme itself, as data URIs, so they travel with the
    # theme on JSON export/import. Each item is a dict:
    #   {name, data ("data:image/...;base64,.."), mode ("anchored"|"background"),
    #    anchor, offset_x_mm, offset_y_mm, width_mm, height_mm, opacity, z_index,
    #    enabled}
    images = models.JSONField(default=list, blank=True)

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

    def rendered_cover_images(self):
        """Return the enabled cover images with a computed CSS `style` string.

        The raw `images` list stores placement as data (anchor, offsets in mm,
        size, opacity); here that becomes an inline style the template can drop
        straight onto an <img>. Background images are emitted first (lowest
        z-index) so anchored images sit on top of them.
        """
        out = []
        for img in (self.images or []):
            if not isinstance(img, dict):
                continue
            data = img.get('data') or ''
            if not data.startswith('data:image/') or img.get('enabled') is False:
                continue

            mode = img.get('mode', 'anchored')
            opacity = img.get('opacity', 100)
            try:
                opacity = max(0, min(100, float(opacity)))
            except (TypeError, ValueError):
                opacity = 100
            z = img.get('z_index', 1)
            try:
                z = int(z)
            except (TypeError, ValueError):
                z = 1

            def _mm(key):
                try:
                    return float(img.get(key, 0) or 0)
                except (TypeError, ValueError):
                    return 0.0

            parts = ['position:absolute', f'opacity:{opacity / 100:.2f}',
                     f'z-index:{z}']

            if mode == 'background':
                parts += ['top:0', 'left:0', 'width:210mm', 'height:297mm',
                          'object-fit:cover']
            else:
                anchor = img.get('anchor', 'bottom_right')
                if anchor not in self.IMAGE_ANCHORS:
                    anchor = 'bottom_right'
                ox, oy = _mm('offset_x_mm'), _mm('offset_y_mm')
                w, h = _mm('width_mm'), _mm('height_mm')

                vert, horiz = anchor.split('_')
                transforms = []

                if vert == 'top':
                    parts.append(f'top:{oy}mm')
                elif vert == 'bottom':
                    parts.append(f'bottom:{oy}mm')
                else:  # middle
                    parts.append('top:50%')
                    transforms.append('translateY(-50%)')

                if horiz == 'left':
                    parts.append(f'left:{ox}mm')
                elif horiz == 'right':
                    parts.append(f'right:{ox}mm')
                else:  # center
                    parts.append('left:50%')
                    transforms.append('translateX(-50%)')

                if transforms:
                    parts.append(f'transform:{" ".join(transforms)}')
                if w > 0:
                    parts.append(f'width:{w}mm')
                if h > 0:
                    parts.append(f'height:{h}mm')

            out.append({
                'data': data,
                'style': ';'.join(parts) + ';',
                'is_background': mode == 'background',
            })

        # Backgrounds first so anchored images render above them.
        out.sort(key=lambda i: (not i['is_background'],))
        return out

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
