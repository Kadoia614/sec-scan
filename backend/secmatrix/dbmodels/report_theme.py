import base64
import struct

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


def _parse_hex(color):
    """Parse ``#rgb``/``#rrggbb`` into an (r, g, b) tuple; black on failure."""
    c = (color or '').strip().lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    if len(c) != 6:
        return (0, 0, 0)
    try:
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    except ValueError:
        return (0, 0, 0)


def _data_uri_px_size(data_uri):
    """Return the intrinsic (width, height) in pixels of a PNG/JPEG data URI.

    Used to work out how tall a cover logo renders when only its width is
    pinned (height left to scale). Returns ``None`` when the size cannot be
    read, so callers fall back to an estimate.
    """
    try:
        raw = base64.b64decode((data_uri or '').split(',', 1)[1])
    except (IndexError, ValueError, TypeError):
        return None
    # PNG: IHDR width/height are the 8 bytes after the 16-byte header.
    if raw[:8] == b'\x89PNG\r\n\x1a\n' and len(raw) >= 24:
        w, h = struct.unpack('>II', raw[16:24])
        return (w, h) if w and h else None
    # JPEG: scan the segment markers for a Start-Of-Frame (SOFn).
    if raw[:2] == b'\xff\xd8':
        i, n = 2, len(raw)
        while i + 9 < n:
            if raw[i] != 0xFF:
                i += 1
                continue
            marker = raw[i + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack('>HH', raw[i + 5:i + 9])
                return (w, h) if w and h else None
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = struct.unpack('>H', raw[i + 2:i + 4])[0]
            i += 2 + seg
    return None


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
    # Hide the subtitle / pentest-name lines and their separators, leaving a
    # clean title -> client -> date block (e.g. a banner-style cover).
    cover_hide_subtitle = models.BooleanField(default=False)
    # Render the client name in the accent colour instead of the title colour.
    cover_client_accent = models.BooleanField(default=False)
    # Optional date line on the cover. Empty override falls back to the report
    # date; show is gated separately so an empty cover stays clean.
    cover_show_date = models.BooleanField(default=False)
    cover_date_override = models.CharField(max_length=100, blank=True, default='')
    # Optional full-width divider rule across the cover (a header band under a
    # top logo). Position is measured in mm from the top of the page.
    cover_header_rule = models.BooleanField(default=False)
    cover_header_rule_mm = models.FloatField(default=48.0)
    cover_header_rule_color = models.CharField(max_length=20, default='#cccccc')
    # Explicit distance (mm) from the top of the page to the cover text block.
    # 0 = auto (measured from a top logo); >0 pins it exactly, for banner covers.
    cover_content_top_override_mm = models.FloatField(default=0.0)

    # --- Severity classification table ----------------------------------
    # Free text rendered just above the severity table (optional intro).
    severity_table_intro = models.TextField(blank=True, default='')
    # Draw cell borders (True) or a borderless, separator-only layout (False).
    severity_table_bordered = models.BooleanField(default=True)
    # Show the "Severity | Description" column header row.
    severity_table_show_header = models.BooleanField(default=True)
    # How the severity colour is applied: fill the cell background, or colour
    # the label text only (leaving the cell background plain).
    severity_table_color_mode = models.CharField(max_length=20, default='background')  # background|text
    # Orientation of the severity label: normal horizontal, or rotated vertical.
    severity_table_orientation = models.CharField(max_length=20, default='horizontal')  # horizontal|vertical
    # Show the numeric CVSS range (e.g. "9.0 - 10") beside/under each label.
    severity_table_show_range = models.BooleanField(default=False)
    # Per-severity numeric range overrides, keyed by css class
    # (critical/high/medium/low/informational). Empty = built-in CVSS defaults.
    severity_table_ranges = models.JSONField(default=dict, blank=True)

    # --- Methodology section default text, per framework --------------------
    # Maps a Framework slug -> Markdown/HTML rendered as the body of the
    # report's Methodology section when a pentest uses that framework (and has
    # no methodology text of its own). Raw HTML passes through, so authors can
    # build subitems, embed images and lay out custom tables.
    methodology_by_framework = models.JSONField(default=dict, blank=True)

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
            elif mode == 'band':
                # Full-width horizontal photo strip pinned to the top or bottom
                # edge, cropped with object-fit. height_mm sets the strip height;
                # offset_y_mm is the gap from the chosen edge (usually 0).
                edge = img.get('band_edge', 'bottom')
                if edge not in ('top', 'bottom'):
                    edge = 'bottom'
                oy, h = _mm('offset_y_mm'), _mm('height_mm')
                if h <= 0:
                    h = 120.0
                parts += ['left:0', 'width:210mm', f'height:{h}mm',
                          'object-fit:cover', f'{edge}:{oy}mm']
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
                '_order': 0 if mode == 'background' else (1 if mode == 'band' else 2),
            })

        # Full-bleed backgrounds first, then bands, then anchored overlays, so
        # DOM order matches intent for images that share a z-index.
        out.sort(key=lambda i: i['_order'])
        return out

    def cover_content_top_offset_mm(self):
        """How far down the cover title block must start to clear a top logo.

        The title column lives in the top-left of the cover, so a cover image
        anchored ``top_left`` or ``top_center`` would otherwise render on top of
        it. Here we measure the lowest edge of any such image (its vertical
        offset plus its rendered height) and add a gap, giving the template a
        padding-top that pushes the title below the logo. Images pinned to the
        right half never overlap the title column, so they are ignored. Returns
        0 when nothing collides (the template then keeps its default padding).

        An explicit ``cover_content_top_override_mm`` short-circuits the
        measurement, letting a banner theme pin the text block precisely.
        """
        if self.cover_content_top_override_mm and self.cover_content_top_override_mm > 0:
            return round(float(self.cover_content_top_override_mm), 1)
        GAP_MM = 8.0
        clearance = 0.0
        for img in (self.images or []):
            if not isinstance(img, dict):
                continue
            data = img.get('data') or ''
            if not data.startswith('data:image/') or img.get('enabled') is False:
                continue
            if img.get('mode', 'anchored') == 'background':
                continue
            anchor = img.get('anchor', 'bottom_right')
            if anchor not in ('top_left', 'top_center'):
                continue

            def _mm(key):
                try:
                    return float(img.get(key, 0) or 0)
                except (TypeError, ValueError):
                    return 0.0

            oy, w, h = _mm('offset_y_mm'), _mm('width_mm'), _mm('height_mm')
            if h <= 0:
                # Height scales from the pinned width via the intrinsic aspect;
                # fall back to a wordmark-ish ratio when the size is unreadable.
                px = _data_uri_px_size(data)
                ratio = (px[1] / px[0]) if px and px[0] else 0.35
                h = (w * ratio) if w > 0 else 18.0
            clearance = max(clearance, oy + h + GAP_MM)
        return round(clearance, 1)

    def methodology_box_colors(self):
        """Three accent colours for the Black/Gray/White Box methodology cards,
        interpolated between the theme's primary and cover-accent colours so the
        left-border gradient always derives from the current template."""
        a = _parse_hex(self.color_primary)
        b = _parse_hex(self.color_cover_accent)

        def lerp(t):
            return '#%02x%02x%02x' % tuple(
                round(a[i] + (b[i] - a[i]) * t) for i in range(3)
            )

        return [lerp(0.0), lerp(0.5), lerp(1.0)]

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
