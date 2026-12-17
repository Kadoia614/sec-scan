"""Generate PPTX reports using a template + placeholder mappings + report data."""
import base64
import io
import logging
import re
from datetime import datetime

from pptx import Presentation
from pptx.util import Inches, Pt, Emu

from django.core.files.base import ContentFile

from secmatrix.services import pptx_branding, report_i18n
from secmatrix.services.report_i18n import DEFAULT_LANGUAGE

logger = logging.getLogger(__name__)


def _reverse_label_map(label_map):
    """Map every translated label back to its raw key.

    The collector stores detection/response statuses already translated, so the
    raw key has to be recovered before it can be used for colour lookups or
    compared against the `not_detected`-style sentinels.
    """
    return {label: key for key, label in label_map.items()}


# Data fields available for each component type
COMPONENT_DATA_FIELDS = {
    'cover': [
        'pentest_name', 'company_name', 'classification',
        'classification_display', 'version', 'report_date',
        'consultant_company', 'pentest_type_display',
    ],
    # pentest_type_{slug} components share the same fields as cover
    # and are registered dynamically via get_pentest_type_data_fields()
    'summary': [
        'overview', 'title',
    ],
    'scope': [
        'scope', 'title', 'start_date', 'end_date',
    ],
    'context_scope': [
        'context_scope_image', 'title',
    ],
    'schedule': [
        'schedule_image', 'title',
    ],
    'methodology': [
        'methodology', 'title',
    ],
    'applied_methodology': [
        'applied_methodology', 'title',
    ],
    'generic_image': [
        'generic_image_image', 'title',
    ],
    'severity_chart': [
        'chart_image', 'title',
    ],
    'attack_chain': [
        'chart_image', 'title',
    ],
    'execution_stats': [
        'total_scenarios', 'red_team_success', 'red_team_success_pct',
        'no_detection', 'no_detection_pct',
        'red_team_failure', 'red_team_failure_pct',
        'detected', 'detected_pct', 'title',
    ],
    'timeline_cover': [
        'title',
    ],
    'timeline': [
        'timeline_image', 'title',
    ],
    'findings_cover': [
        'title',
    ],
    'findings_list': [
        'findings_list_image', 'title',
    ],
    'finding': [
        'finding_header_image', 'name', 'risk', 'risk_display', 'status_display',
        'description', 'recommendation', 'affected_resources',
        'framework_ref_label', 'framework_ref_value',
        'technique_name', 'technique_id',
        'owasp_item_name', 'owasp_item_id',
        'caveat_description',
    ],
    'caveat': [
        'caveat_description', 'finding_name', 'finding_status', 'title',
    ],
    'evidence': [
        'evidence_image', 'evidence_name', 'figure_number',
        'finding_name', 'finding_status',
    ],
    'evidence_text': [
        'evidence_text_content', 'evidence_name', 'figure_number',
        'finding_name', 'finding_status',
    ],
    'recommendation': [
        'recommendation', 'finding_name', 'finding_status', 'title',
    ],
    'evidence_note': [
        'evidence_text_content', 'evidence_name', 'figure_number',
        'finding_name', 'finding_status',
    ],
    'retest_cover': [
        'title',
    ],
    'retest_summary': [
        'retest_name', 'total', 'mitigated', 'not_fixed',
        'not_reproducible', 'pending', 'title',
    ],
    'retest_finding': [
        'name', 'risk_display', 'retest_status_display',
        'retest_observations', 'title',
    ],
    'detection_summary': [
        'detection_coverage', 'mttd_formatted', 'mttr_formatted',
        'simulation_efficiency', 'fully_handled', 'title',
    ],
    'detection_times': [
        'mttd_formatted', 'mttd_tool_formatted', 'mttd_siem_formatted',
        'mttd_delta',
        'mttc_tool_formatted', 'mttc_siem_formatted',
        'mttr_formatted', 'title',
    ],
    'detection_chart': [
        'chart_image', 'title',
    ],
    'detection_comparison': [
        'comparison_image', 'title',
    ],
    'detection_tool_efficacy': [
        'tool_efficacy_image', 'title',
    ],
    'detection_position_coverage': [
        'position_coverage_image', 'title',
    ],
    'observations': [
        'observations', 'title',
    ],
    'final_considerations': [
        'final_considerations', 'title',
    ],
    'stakeholders': [
        'stakeholder_name', 'stakeholder_company',
        'stakeholder_contact', 'title',
    ],
    'end': [
        'pentest_name', 'company_name', 'classification',
        'classification_display', 'version', 'report_date',
        'consultant_company', 'pentest_type_display',
    ],
}


# Order in which components are generated in the PPTX
COMPONENT_GENERATION_ORDER = [
    'cover', 'summary', 'scope', 'context_scope', 'schedule',
    'methodology', 'generic_image', 'applied_methodology',
    'stakeholders',
    'execution_stats',
    'detection_summary', 'detection_times', 'detection_chart', 'detection_comparison', 'detection_tool_efficacy', 'detection_position_coverage',
    'severity_chart', 'findings_list',
    'timeline_cover', 'timeline',
    'findings_cover', 'attack_chain', 'finding', 'caveat', 'evidence', 'evidence_text', 'evidence_note', 'recommendation',
    'retest_cover', 'retest_summary', 'retest_finding',
    'observations', 'final_considerations',
    'end',
]


PENTEST_TYPE_COMPONENT_FIELDS = [
    'pentest_name', 'company_name', 'classification',
    'classification_display', 'version', 'report_date',
    'consultant_company', 'pentest_type_display',
]


def get_component_data_fields(component_type):
    """Return the list of available data fields for a component type."""
    if component_type.startswith('pentest_type_'):
        return PENTEST_TYPE_COMPONENT_FIELDS
    return COMPONENT_DATA_FIELDS.get(component_type, [])


def _generate_timeline_images(findings, has_blue_team, img_width_px, img_height_px,
                              lang=DEFAULT_LANGUAGE):
    """Generate paginated timeline images matching the HTML panel layout.

    Returns a list of base64-encoded PNG strings, each fitting within
    the given pixel dimensions.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not findings:
        return []

    sorted_findings = sorted(
        findings,
        key=lambda f: f.get('start_datetime') or datetime.max,
    )

    # Layout constants
    CARD_W = 4.2
    CARD_H = 1.4
    V_GAP = 0.3
    CENTER_W = 0.8
    ENTRY_H = CARD_H + V_GAP

    DPI = 150
    fig_w = img_width_px / DPI
    fig_h = img_height_px / DPI

    usable_h = fig_h - 0.4
    entries_per_page = max(int(usable_h / ENTRY_H), 1)

    pages = []
    for i in range(0, len(sorted_findings), entries_per_page):
        pages.append(sorted_findings[i:i + entries_per_page])

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    labels = report_i18n.get_labels(lang)
    t = report_i18n.get_pptx_strings(lang)

    risk_labels = {
        'critical': 'Critical', 'high': 'High', 'medium': 'Medium',
        'low': 'Low', 'info': 'Info',
    }
    status_labels = labels['attack_chain_status']
    det_status_labels = labels['detection_status_labels']
    # The collector stores detection statuses already translated, so the raw
    # key has to be recovered before looking a colour up.
    det_status_keys = _reverse_label_map(det_status_labels)
    response_keys = _reverse_label_map(labels['response_status_labels'])
    det_status_colors = {
        'blocked': '#10b981', 'partial_block': '#eab308',
        'detected': '#3b82f6', 'partial_detect': '#f97316',
        'not_detected': '#ef4444', 'not_applicable': '#9ca3af',
        'not_integrated': '#6b7280',
    }

    def _fmt_dt(dt):
        if not dt:
            return ''
        if hasattr(dt, 'strftime'):
            return report_i18n.format_short_datetime(dt, lang)
        return str(dt)

    def _elapsed(from_dt, to_str):
        if not from_dt or not to_str:
            return None
        try:
            if not hasattr(from_dt, 'timestamp'):
                return None
            start = from_dt
            end = report_i18n.parse_short_datetime(to_str, lang)
            if end is None:
                return None
            if hasattr(start, 'tzinfo') and start.tzinfo:
                start = start.replace(tzinfo=None)
            total_s = int((end - start).total_seconds())
            if total_s < 0:
                return None
            d, rem = divmod(total_s, 86400)
            h, rem = divmod(rem, 3600)
            m = rem // 60
            if d > 0:
                return f'{d}d {h}h {m}m'
            if h > 0:
                return f'{h}h {m}m'
            return f'{m}m'
        except Exception:
            return None

    # Calculate max chars based on card width (usable area = CARD_W - 0.3 padding)
    # ~0.095 data units per char at fontsize 10, ~0.075 at fontsize 7.5
    _card_usable_w = CARD_W - 0.3
    _max_chars_name = int(_card_usable_w / 0.095)      # for fontsize 10 (activity name)
    _max_chars_detail = int(_card_usable_w / 0.075)    # for fontsize 7.5 (framework, etc)
    _max_chars_small = int(_card_usable_w / 0.070)     # for fontsize 7 (timing)

    def trunc(s, mx=None):
        if mx is None:
            mx = _max_chars_detail
        return (s[:mx - 1] + '...') if s and len(s) > mx else (s or '')

    def _render_icon(icon_type, size_px=64):
        """Render a sword or shield icon as a small RGBA image."""
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt_icon
        from matplotlib.patches import Circle, Polygon

        fig_i, ax_i = plt_icon.subplots(figsize=(1, 1))
        ax_i.set_xlim(-1.2, 1.2)
        ax_i.set_ylim(-1.2, 1.2)
        ax_i.set_aspect('equal')
        ax_i.axis('off')
        fig_i.patch.set_alpha(0)

        # SVG viewBox is top-down (Y increases downward), same as our timeline.
        # matplotlib Y is bottom-up, so we negate Y to flip icons upright.
        def svg_to_local(coords, scale=0.45):
            """Convert SVG-style coords (24x24 viewBox, Y-down) to matplotlib (Y-up)."""
            return [(( x - 12) / 12 * scale, -(y - 12) / 12 * scale) for x, y in coords]

        if icon_type == 'sword':
            c = Circle((0, 0), 1.0, fc='#fef2f2', ec='#fca5a5', lw=2)
            ax_i.add_patch(c)
            color = '#ef4444'
            # Lucide sword: polyline 14.5,17.5 3,6 3,3 6,3 17.5,14.5
            blade = svg_to_local([(14.5, 17.5), (3, 6), (3, 3), (6, 3), (17.5, 14.5)])
            xs, ys = zip(*blade)
            ax_i.plot(xs, ys, color=color, lw=2, solid_capstyle='round', zorder=2)
            # Lines: 13,19->19,13  16,16->20,20  19,21->21,19
            for p1, p2 in [((13, 19), (19, 13)), ((16, 16), (20, 20)), ((19, 21), (21, 19))]:
                pts = svg_to_local([p1, p2])
                ax_i.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]],
                          color=color, lw=2, solid_capstyle='round', zorder=2)
        else:  # shield
            c = Circle((0, 0), 1.0, fc='#eff6ff', ec='#93c5fd', lw=2)
            ax_i.add_patch(c)
            # Lucide shield path approximated as polygon
            shield_svg = [
                (12, 2.3), (14.5, 3.8), (17, 5), (19, 5), (20, 6),
                (20, 13), (18, 17), (15, 19.5), (12, 22),
                (9, 19.5), (6, 17), (4, 13), (4, 6), (5, 5), (7, 5), (9.5, 3.8),
            ]
            pts = svg_to_local(shield_svg)
            shield = Polygon(pts, closed=True, fc='none', ec='#3b82f6', lw=2, zorder=2)
            ax_i.add_patch(shield)

        buf_i = io.BytesIO()
        fig_i.savefig(buf_i, format='png', dpi=size_px, bbox_inches='tight',
                      transparent=True, pad_inches=0.05)
        plt_icon.close(fig_i)
        buf_i.seek(0)
        return buf_i

    # Pre-render icons once
    _sword_icon_buf = _render_icon('sword', 80)
    _shield_icon_buf = _render_icon('shield', 80)

    def _place_icon(ax, fig, icon_buf, cx, cy, size_data=0.35):
        """Place a pre-rendered icon image at the given data coordinates."""
        from matplotlib.offsetbox import OffsetImage, AnnotationBbox
        from PIL import Image as PILImage

        icon_buf.seek(0)
        img = PILImage.open(icon_buf)
        img_arr = __import__('numpy').array(img)

        # Calculate zoom based on desired size in display coords
        display_coords = ax.transData.transform([(0, 0), (size_data, 0)])
        px_size = abs(display_coords[1][0] - display_coords[0][0])
        zoom = px_size / img_arr.shape[1] if img_arr.shape[1] > 0 else 0.3

        imagebox = OffsetImage(img_arr, zoom=zoom)
        ab = AnnotationBbox(imagebox, (cx, cy), frameon=False, zorder=10)
        ax.add_artist(ab)

    images_b64 = []

    for page_idx, page_entries in enumerate(pages):
        total_data_w = CARD_W * 2 + CENTER_W
        page_h = len(page_entries) * ENTRY_H
        # Scale figure to fill available space
        scale_x = fig_w / (total_data_w + 0.6)
        scale_y = fig_h / (page_h + 0.4) if page_h > 0 else 1.0
        scale = min(scale_x, scale_y, 1.5)

        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        ax.set_xlim(-0.3, total_data_w + 0.3)
        ax.set_ylim(page_h + 0.2, -0.2)
        ax.set_aspect('auto')
        ax.axis('off')
        fig.patch.set_alpha(0)
        ax.set_facecolor('none')

        cx = total_data_w / 2

        # Central vertical line
        ax.plot([cx, cx], [-0.1, page_h], color='#e5e7eb', lw=2, zorder=0)

        for idx, finding in enumerate(page_entries):
            gi = page_idx * entries_per_page + idx
            yt = idx * ENTRY_H
            yc = yt + CARD_H / 2

            risk = finding.get('risk', 'info')
            rc = risk_colors.get(risk, '#999')

            # --- RED TEAM CARD (left) ---
            rx = cx - CENTER_W / 2 - CARD_W
            box = FancyBboxPatch(
                (rx, yt), CARD_W, CARD_H,
                boxstyle='round,pad=0.06',
                facecolor='#fff5f5', edgecolor='#e8b4b4', linewidth=1.0,
            )
            ax.add_patch(box)

            # Row 1: step number + risk badge (top-right corner)
            y1 = yt + 0.22
            ax.text(rx + 0.15, y1, t['timeline_step'].format(number=gi + 1),
                    fontsize=8, color='#dc2626', fontweight='bold')
            risk_display = risk_labels.get(risk, '').upper()
            badge_w = max(len(risk_display) * 0.1 + 0.25, 0.7)
            badge_x = rx + CARD_W - badge_w - 0.12
            badge = FancyBboxPatch(
                (badge_x, y1 - 0.1), badge_w, 0.22,
                boxstyle='round,pad=0.03',
                facecolor=rc, edgecolor='none', zorder=2,
            )
            ax.add_patch(badge)
            ax.text(badge_x + badge_w / 2, y1, risk_display,
                    fontsize=6.5, color='white', fontweight='bold',
                    ha='center', va='center', zorder=3)

            # Row 2: Activity name
            y2 = yt + 0.52
            ax.text(rx + 0.15, y2, trunc(finding.get('name', ''), _max_chars_name),
                    fontsize=10, color='#1a1a1a', fontweight='bold')

            # Row 3: Framework ref
            y3 = yt + 0.80
            fw = finding.get('framework_ref_value', '')
            if fw:
                ax.text(rx + 0.15, y3, trunc(fw, _max_chars_detail),
                        fontsize=7.5, color='#4a4a4a')

            # Row 4: Status + date
            y4 = yt + 1.05
            st = status_labels.get(finding.get('status', ''), '')
            dt = _fmt_dt(finding.get('start_datetime'))
            line = st
            if dt:
                line += f'   {dt}'
            ax.text(rx + 0.15, y4, line, fontsize=7.5, color='#6b6b6b')

            # --- CENTER ICONS ---
            _place_icon(ax, fig, _sword_icon_buf, cx, yc - 0.22, 0.35)

            # --- BLUE TEAM CARD (right) ---
            if has_blue_team:
                bx = cx + CENTER_W / 2
                has_det = finding.get('has_detection', False)
                ds_tool = finding.get('detection_status_tool', '')
                ds_siem = finding.get('detection_status_siem', '')
                # Same rule as frontend: fully not_detected = no detection
                _not_det = ('not_detected', '', None, 'not_applicable')
                is_fully_not_detected = (
                    has_det
                    and det_status_keys.get(ds_tool, ds_tool) in _not_det
                    and det_status_keys.get(ds_siem, ds_siem) in _not_det
                )
                effective_det = has_det and not is_fully_not_detected
                ds_raw = ds_tool or ds_siem

                _place_icon(ax, fig, _shield_icon_buf, cx, yc + 0.22, 0.35)

                if effective_det and ds_raw:
                    dc = det_status_colors.get(
                        det_status_keys.get(ds_raw, ds_raw), '#9ca3af',
                    )
                    dl = det_status_labels.get(ds_raw, ds_raw or '')

                    box_b = FancyBboxPatch(
                        (bx, yt), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#f0f7ff', edgecolor='#a3c4e8', linewidth=1.0,
                    )
                    ax.add_patch(box_b)

                    # Row 1: detection header
                    ax.text(bx + 0.15, y1, t['timeline_detection'],
                            fontsize=8, color='#1d4ed8', fontweight='bold')

                    # Row 2: Status
                    ax.text(bx + 0.15, y2, dl,
                            fontsize=10, color=dc, fontweight='bold')

                    # Row 3: Tool | SIEM
                    ts = finding.get('detection_status_tool', '')
                    ss = finding.get('detection_status_siem', '')
                    parts = []
                    if ts:
                        parts.append(f'{t["timeline_tool"]}: {det_status_labels.get(ts, ts)}')
                    if ss:
                        parts.append(f'{t["timeline_siem"]}: {det_status_labels.get(ss, ss)}')
                    if parts:
                        ax.text(bx + 0.15, y3, trunc(' | '.join(parts), _max_chars_detail),
                                fontsize=7.5, color='#374151')

                    # Row 4: Response + timing on same line
                    r4_parts = []
                    resp = finding.get('response_status')
                    if resp and response_keys.get(resp, resp) != 'no_incident':
                        r4_parts.append(resp)

                    start_dt = finding.get('start_datetime')
                    det_at = finding.get('detection_tool_detected_at') or finding.get('detection_siem_detected_at')
                    el_det = _elapsed(start_dt, det_at)
                    if el_det:
                        r4_parts.append(f'{t["timeline_detected_abbr"]}: {el_det}')
                    cont_at = finding.get('detection_tool_contained_at') or finding.get('detection_siem_contained_at')
                    el_cont = _elapsed(start_dt, cont_at)
                    if el_cont:
                        r4_parts.append(f'{t["timeline_contained_abbr"]}: {el_cont}')
                    resp_at = finding.get('response_started_at')
                    el_resp = _elapsed(start_dt, resp_at)
                    if el_resp:
                        r4_parts.append(f'{t["timeline_response_abbr"]}: {el_resp}')

                    if r4_parts:
                        ax.text(bx + 0.15, y4, trunc('  |  '.join(r4_parts), _max_chars_small),
                                fontsize=7, color='#555555')

                else:
                    # No detection card
                    box_b = FancyBboxPatch(
                        (bx, yt), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#f5f5f5', edgecolor='#cccccc',
                        linewidth=0.8, linestyle='dashed',
                    )
                    ax.add_patch(box_b)
                    ax.text(bx + CARD_W / 2, yc, t['timeline_no_detection'],
                            fontsize=8, color='#999999',
                            ha='center', va='center', style='italic')

        plt.tight_layout(pad=0.15)
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=DPI, bbox_inches='tight', transparent=True)
        plt.close(fig)
        buf.seek(0)
        images_b64.append(base64.b64encode(buf.read()).decode('utf-8'))

    return images_b64


def _generate_scope_table_image(scope_rows, img_width_px, img_height_px,
                                lang=DEFAULT_LANGUAGE, header_color='#4c1d95',
                                header_text_color='#ffffff'):
    """Render the Context & Scope table (Nome | Descrição) as a PNG.

    Two columns, wrapping the description text. Returns a single base64-encoded
    PNG string, or '' when there are no rows.
    """
    import base64 as _b64
    import io as _io
    import textwrap
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    rows = [
        r for r in (scope_rows or [])
        if (r.get('name') or r.get('description'))
    ]
    if not rows:
        return ''

    t = report_i18n.get_strings(lang)
    header_name = t.get('col_name') or ('Name' if lang == 'en' else 'Nome')
    header_desc = t.get('col_description') or ('Description' if lang == 'en' else 'Descrição')

    DPI = 150
    fig_w = max(img_width_px, 1) / DPI
    fig_h = max(img_height_px, 1) / DPI

    # Column geometry (in inches)
    pad = 0.12
    table_w = fig_w - 2 * pad
    col_name_w = table_w * 0.30
    col_desc_w = table_w * 0.70
    col_name_x = pad
    col_desc_x = pad + col_name_w

    header_h = 0.5
    line_h = 0.26          # per wrapped line of description
    v_pad = 0.14           # vertical padding inside a row
    font_sz = 11

    # Description strips any HTML (rows carry rendered HTML) and is word-wrapped
    # to the description column width (~chars that fit at this font size).
    chars_per_line = max(int(col_desc_w / (font_sz * 0.0085)), 10)

    prepared = []  # (name, [desc_lines], row_height)
    for r in rows:
        name = _strip_html(r.get('name', '')).strip()
        desc = _strip_html(r.get('description', '')).strip()
        desc = ' '.join(desc.split())  # collapse whitespace/newlines
        wrapped = textwrap.wrap(desc, width=chars_per_line) or ['']
        name_wrapped = textwrap.wrap(name, width=max(int(col_name_w / (font_sz * 0.0095)), 8)) or ['']
        n_lines = max(len(wrapped), len(name_wrapped))
        row_h = max(n_lines * line_h + 2 * v_pad, 0.5)
        prepared.append((name_wrapped, wrapped, row_h))

    total_h = header_h + sum(p[2] for p in prepared)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(total_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    # Header bar
    ax.add_patch(plt.Rectangle(
        (pad, 0), table_w, header_h, facecolor=header_color, edgecolor='none',
    ))
    ax.text(col_name_x + 0.12, header_h / 2, header_name, va='center', ha='left',
            fontsize=font_sz + 1, fontweight='bold', color=header_text_color)
    ax.text(col_desc_x + 0.12, header_h / 2, header_desc, va='center', ha='left',
            fontsize=font_sz + 1, fontweight='bold', color=header_text_color)

    # Rows (zebra striping)
    y = header_h
    for i, (name_wrapped, desc_lines, row_h) in enumerate(prepared):
        if i % 2 == 1:
            ax.add_patch(plt.Rectangle(
                (pad, y), table_w, row_h, facecolor='#f5f3fb', edgecolor='none',
            ))
        ax.add_patch(plt.Rectangle(
            (pad, y), table_w, row_h, facecolor='none',
            edgecolor='#e5e7eb', linewidth=0.6,
        ))
        # Name (bold, purple), top-aligned
        ty = y + v_pad
        for ln in name_wrapped:
            ax.text(col_name_x + 0.12, ty, ln, va='top', ha='left',
                    fontsize=font_sz, fontweight='bold', color=header_color)
            ty += line_h
        # Description, top-aligned
        ty = y + v_pad
        for ln in desc_lines:
            ax.text(col_desc_x + 0.12, ty, ln, va='top', ha='left',
                    fontsize=font_sz, color='#1f2937')
            ty += line_h
        y += row_h

    buf = _io.BytesIO()
    fig.savefig(buf, format='png', dpi=DPI, bbox_inches='tight',
                pad_inches=0.05, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return _b64.b64encode(buf.read()).decode('ascii')


def _generate_findings_list_images(findings, img_width_px, img_height_px,
                                   lang=DEFAULT_LANGUAGE):
    """Generate paginated table images listing all findings.

    Columns: ID | Vulnerability | Severity | Status
    Returns a list of base64-encoded PNG strings.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not findings:
        return []

    t = report_i18n.get_pptx_strings(lang)

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    # Keyed by the raw status so the colour survives the report language
    status_colors = {
        'success': '#10b981',
        'failure': '#ef4444',
        'running': '#3b82f6',
        'caveat': '#f97316',
    }

    DPI = 150
    fig_w = img_width_px / DPI
    fig_h = img_height_px / DPI

    row_h = 0.55
    header_h = 0.55
    usable_h = fig_h - header_h - 0.3
    rows_per_page = max(int(usable_h / row_h), 3)

    # Paginate
    pages = []
    for i in range(0, len(findings), rows_per_page):
        pages.append(findings[i:i + rows_per_page])

    # Column layout (proportional to fig_w)
    col_id_x = 0.1
    col_id_w = fig_w * 0.07
    col_name_x = col_id_x + col_id_w
    col_name_w = fig_w * 0.55
    col_sev_x = col_name_x + col_name_w
    col_sev_w = fig_w * 0.18
    col_st_x = col_sev_x + col_sev_w
    col_st_w = fig_w * 0.18
    table_w = fig_w - 0.2

    def trunc(s, mx=55):
        return (s[:mx - 1] + '...') if s and len(s) > mx else (s or '')

    images_b64 = []

    for page_idx, page_entries in enumerate(pages):
        # Always render rows_per_page rows for consistent height
        total_rows = rows_per_page
        total_h = header_h + total_rows * row_h

        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        ax.set_xlim(0, fig_w)
        ax.set_ylim(total_h, 0)
        ax.axis('off')
        fig.patch.set_alpha(0)
        ax.set_facecolor('none')

        # Header row
        ax.fill_between([col_id_x, col_id_x + table_w], 0, header_h,
                        color='#1f2937', zorder=0)
        ax.text(col_id_x + col_id_w / 2, header_h / 2, t['col_id'],
                fontsize=9, color='white', fontweight='bold',
                ha='center', va='center')
        ax.text(col_name_x + 0.15, header_h / 2, t['col_vulnerability'],
                fontsize=9, color='white', fontweight='bold', va='center')
        ax.text(col_sev_x + col_sev_w / 2, header_h / 2, t['col_severity'],
                fontsize=9, color='white', fontweight='bold',
                ha='center', va='center')
        ax.text(col_st_x + col_st_w / 2, header_h / 2, t['col_status'],
                fontsize=9, color='white', fontweight='bold',
                ha='center', va='center')

        # All rows (data + empty)
        for r_idx in range(total_rows):
            y = header_h + r_idx * row_h
            bg = '#f9fafb' if r_idx % 2 == 0 else '#ffffff'

            ax.fill_between([col_id_x, col_id_x + table_w], y, y + row_h,
                            color=bg, zorder=0)
            ax.plot([col_id_x, col_id_x + table_w], [y, y],
                    color='#e5e7eb', lw=0.5)

        # Data rows (only filled ones)
        for r_idx, finding in enumerate(page_entries):
            global_idx = page_idx * rows_per_page + r_idx
            y = header_h + r_idx * row_h

            # ID
            ax.text(col_id_x + col_id_w / 2, y + row_h / 2,
                    str(global_idx + 1),
                    fontsize=9, color='#374151', ha='center', va='center')

            # Name
            ax.text(col_name_x + 0.15, y + row_h / 2,
                    trunc(finding.get('name', '')),
                    fontsize=9, color='#111827', fontweight='600', va='center')

            # Severity badge
            risk = finding.get('risk', 'info')
            risk_display = finding.get('risk_display', risk).upper()
            rc = risk_colors.get(risk, '#999')
            badge_w = max(len(risk_display) * 0.11 + 0.3, 0.8)
            badge_x = col_sev_x + (col_sev_w - badge_w) / 2
            badge = FancyBboxPatch(
                (badge_x, y + row_h / 2 - 0.13), badge_w, 0.26,
                boxstyle='round,pad=0.04',
                facecolor=rc, edgecolor='none', zorder=2,
            )
            ax.add_patch(badge)
            ax.text(col_sev_x + col_sev_w / 2, y + row_h / 2,
                    risk_display,
                    fontsize=7.5, color='white', fontweight='bold',
                    ha='center', va='center', zorder=3)

            # Status
            status_display = finding.get('status_display', '')
            sc = status_colors.get(finding.get('status', ''), '#374151')
            ax.text(col_st_x + col_st_w / 2, y + row_h / 2,
                    status_display,
                    fontsize=8, color=sc, fontweight='bold',
                    ha='center', va='center')

        # Bottom border
        y_bottom = header_h + total_rows * row_h
        ax.plot([col_id_x, col_id_x + table_w], [y_bottom, y_bottom],
                color='#e5e7eb', lw=0.5)

        plt.tight_layout(pad=0.1)
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=DPI, bbox_inches='tight', transparent=True)
        plt.close(fig)
        buf.seek(0)
        images_b64.append(base64.b64encode(buf.read()).decode('utf-8'))

    return images_b64


def _generate_finding_header_image(finding, ph_width_emu=0, lang=DEFAULT_LANGUAGE):
    """Generate a header table image for a finding with red/blue team sections.

    Left border: red for Red Team rows, blue for Blue Team rows.
    Full width based on placeholder width.
    Returns a base64 PNG string.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    labels = report_i18n.get_labels(lang)
    t = report_i18n.get_pptx_strings(lang)

    # The collector stores detection/response statuses already translated, so
    # the raw key has to be recovered before looking a colour up.
    det_status_keys = _reverse_label_map(labels['detection_status_labels'])
    response_keys = _reverse_label_map(labels['response_status_labels'])

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    retest_colors = {
        'mitigated': '#10b981', 'not_fixed': '#ef4444',
        'not_reproducible': '#f97316', 'pending': '#eab308',
    }
    det_status_colors = {
        'blocked': '#10b981', 'partial_block': '#eab308',
        'detected': '#3b82f6', 'partial_detect': '#f97316',
        'not_detected': '#ef4444', 'not_applicable': '#9ca3af',
        'not_integrated': '#6b7280',
    }
    response_colors = {
        'responding': '#f59e0b', 'contained': '#10b981',
        'eradicated': '#059669', 'recovered': '#0284c7',
        'closed': '#6b7280',
    }

    def _det_color(status_display):
        return det_status_colors.get(
            det_status_keys.get(status_display, status_display), '#374151',
        )

    def _fmt_dt(dt):
        if not dt:
            return ''
        if hasattr(dt, 'strftime'):
            return report_i18n.format_short_datetime(dt, lang)
        return str(dt)

    def _elapsed_str(from_dt, to_str):
        """Compute elapsed time between a datetime and a formatted timestamp string."""
        if not from_dt or not to_str:
            return ''
        try:
            if not hasattr(from_dt, 'timestamp'):
                return ''
            start = from_dt
            end = report_i18n.parse_short_datetime(to_str, lang)
            if end is None:
                return ''
            if hasattr(start, 'tzinfo') and start.tzinfo:
                start = start.replace(tzinfo=None)
            total_s = int((end - start).total_seconds())
            if total_s < 0:
                return ''
            d, rem = divmod(total_s, 86400)
            h, rem = divmod(rem, 3600)
            m = rem // 60
            if d > 0:
                return f'{d}d {h}h {m}m'
            if h > 0:
                return f'{h}h {m}m'
            return f'{m}m'
        except Exception:
            return ''

    # 'red' = Red Team section, 'blue' = Blue Team section
    # Each row: (label, value, color, team)
    rows = [
        (t['row_severity'], finding.get('risk_display', ''), risk_colors.get(finding.get('risk'), '#666'), 'red'),
        (t['row_affected_resources'], finding.get('affected_resources', ''), '#374151', 'red'),
        (t['row_tactical_position'], finding.get('tactical_position_name', '') or '—', '#374151', 'red'),
        (t['row_status'], finding.get('status_display', ''), finding.get('status_color', '#666'), 'red'),
    ]
    if finding.get('framework_ref_label'):
        rows.append((
            finding['framework_ref_label'],
            finding.get('framework_ref_value', ''),
            '#374151', 'red',
        ))

    # Start/End datetime
    start_dt = _fmt_dt(finding.get('start_datetime'))
    end_dt = _fmt_dt(finding.get('end_datetime'))
    if start_dt or end_dt:
        dt_value = start_dt or '—'
        if end_dt:
            dt_value += f'  —  {end_dt}'
        rows.append((t['row_execution_period'], dt_value, '#374151', 'red'))

    # Retest
    if finding.get('retest_status'):
        rows.append((
            t['row_retest_status'],
            finding.get('retest_status_display', ''),
            retest_colors.get(finding.get('retest_status'), '#666'), 'red',
        ))

    # Detection info (Blue Team section)
    if finding.get('has_detection'):
        start_datetime = finding.get('start_datetime')
        _not_det_vals = ('not_detected', 'not_applicable', 'not_integrated', '', None)

        ds_tool = finding.get('detection_status_tool', '')
        ds_siem = finding.get('detection_status_siem', '')
        # A channel that did not detect must not carry detection/containment
        # dates — otherwise a 'not detected' status prints timestamps, which is
        # contradictory.
        tool_detected = det_status_keys.get(ds_tool, ds_tool) not in _not_det_vals
        siem_detected = det_status_keys.get(ds_siem, ds_siem) not in _not_det_vals

        # Tool detection
        if ds_tool:
            rows.append((t['row_tool_status'], ds_tool, _det_color(ds_tool), 'blue'))

        det_tools = finding.get('detection_tools')
        if det_tools:
            rows.append((t['row_tool_used'], det_tools, '#374151', 'blue'))

        if tool_detected:
            det_tool_at = finding.get('detection_tool_detected_at')
            if det_tool_at:
                elapsed = _elapsed_str(start_datetime, det_tool_at)
                val = det_tool_at
                if elapsed:
                    val += f'  ({elapsed})'
                rows.append((t['row_tool_detected_at'], val, '#374151', 'blue'))

            cont_tool_at = finding.get('detection_tool_contained_at')
            if cont_tool_at:
                elapsed = _elapsed_str(start_datetime, cont_tool_at)
                val = cont_tool_at
                if elapsed:
                    val += f'  ({elapsed})'
                rows.append((t['row_tool_contained_at'], val, '#374151', 'blue'))

        # SIEM detection
        if ds_siem:
            rows.append((t['row_siem_status'], ds_siem, _det_color(ds_siem), 'blue'))

        if siem_detected:
            det_siem_at = finding.get('detection_siem_detected_at')
            if det_siem_at:
                elapsed = _elapsed_str(start_datetime, det_siem_at)
                val = det_siem_at
                if elapsed:
                    val += f'  ({elapsed})'
                rows.append((t['row_siem_detected_at'], val, '#374151', 'blue'))

            cont_siem_at = finding.get('detection_siem_contained_at')
            if cont_siem_at:
                elapsed = _elapsed_str(start_datetime, cont_siem_at)
                val = cont_siem_at
                if elapsed:
                    val += f'  ({elapsed})'
                rows.append((t['row_siem_contained_at'], val, '#374151', 'blue'))

        # Only show "detected by" if at least one channel actually detected
        det_by = finding.get('detection_detected_by')
        if det_by and (tool_detected or siem_detected):
            rows.append((t['row_detected_by'], det_by, '#374151', 'blue'))

    # Response info (Blue Team)
    if finding.get('has_response'):
        resp_status = finding.get('response_status')
        if resp_status:
            rows.append((
                t['row_response_status'], resp_status,
                response_colors.get(
                    response_keys.get(resp_status, resp_status), '#374151',
                ), 'blue',
            ))
        resp_by = finding.get('response_responded_by')
        if resp_by:
            rows.append((t['row_responded_by'], resp_by, '#374151', 'blue'))
        resp_start = finding.get('response_started_at')
        if resp_start:
            rows.append((t['row_response_started_at'], resp_start, '#374151', 'blue'))
        resp_end = finding.get('response_completed_at')
        if resp_end:
            rows.append((t['row_response_completed_at'], resp_end, '#374151', 'blue'))

    n_rows = len(rows)
    row_h = 0.45
    bar_w = 0.08  # left color bar width
    label_w = 2.5

    # Figure width based on placeholder or default
    if ph_width_emu > 0:
        fig_w = ph_width_emu / 914400  # EMU to inches
    else:
        fig_w = 10.0
    fig_h = n_rows * row_h + 0.1

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(n_rows * row_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    team_colors = {'red': '#ef4444', 'blue': '#3b82f6'}

    for i, (label, value, color, team) in enumerate(rows):
        y = i * row_h
        bg_color = '#f9fafb' if i % 2 == 0 else '#ffffff'

        # Row background
        ax.fill_between([bar_w, fig_w], y, y + row_h, color=bg_color, zorder=0)

        # Left color bar (red/blue team indicator)
        bar_color = team_colors.get(team, '#999')
        ax.fill_between([0, bar_w], y, y + row_h, color=bar_color, zorder=1)

        # Border
        ax.plot([bar_w, fig_w], [y, y], color='#e5e7eb', linewidth=0.5)

        # Label
        ax.text(bar_w + 0.2, y + row_h / 2, label,
                fontsize=8, fontweight='bold', color='#374151', va='center')

        # Value
        ax.text(label_w + 0.3, y + row_h / 2, str(value) if value else '—',
                fontsize=8, fontweight='600', color=color, va='center')

    # Bottom border
    ax.plot([bar_w, fig_w], [n_rows * row_h, n_rows * row_h], color='#e5e7eb', linewidth=0.5)

    plt.tight_layout(pad=0.05)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_tool_efficacy_image(tool_heatmap_rows, lang=DEFAULT_LANGUAGE):
    """Generate the tool efficacy heatmap table as a PNG image.

    Columns: Tool | Blocked | Partial block | Detected | Partial detect | Not detected | Score
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not tool_heatmap_rows:
        return ''

    t = report_i18n.get_pptx_strings(lang)

    status_cols = [
        ('blocked', t['col_blocked'], '#10b981'),
        ('partial_block', t['col_partial_block'], '#eab308'),
        ('detected', t['col_detected'], '#3b82f6'),
        ('partial_detect', t['col_partial_detect'], '#f97316'),
        ('not_detected', t['col_not_detected'], '#ef4444'),
    ]

    n_rows = len(tool_heatmap_rows)
    row_h = 0.45
    header_h = 0.5
    fig_w = 10.0
    fig_h = header_h + n_rows * row_h + 0.3

    # Column x positions
    col_tool_x = 0.15
    col_starts = [2.5, 3.8, 5.1, 6.4, 7.7]
    col_score_x = 9.0
    col_w = 1.0

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(header_h + n_rows * row_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    # Header
    ax.fill_between([0, fig_w], 0, header_h, color='#1f2937', zorder=0)
    ax.text(col_tool_x, header_h / 2, t['col_tool'],
            fontsize=8, color='white', fontweight='bold', va='center')
    for i, (_, label, _) in enumerate(status_cols):
        ax.text(col_starts[i] + col_w / 2, header_h / 2, label,
                fontsize=7, color='white', fontweight='bold',
                va='center', ha='center')
    ax.text(col_score_x + 0.4, header_h / 2, t['col_score'],
            fontsize=8, color='white', fontweight='bold',
            va='center', ha='center')

    # Rows
    for r_idx, row in enumerate(tool_heatmap_rows):
        y = header_h + r_idx * row_h
        bg = '#f9fafb' if r_idx % 2 == 0 else '#ffffff'
        ax.fill_between([0, fig_w], y, y + row_h, color=bg, zorder=0)
        ax.plot([0, fig_w], [y, y], color='#e5e7eb', lw=0.5)

        # Tool name
        ax.text(col_tool_x, y + row_h / 2, row.get('tool', ''),
                fontsize=8, color='#111827', fontweight='bold', va='center')

        by_status = row.get('by_status', {})
        for i, (st_key, _, st_color) in enumerate(status_cols):
            val = by_status.get(st_key, 0)
            cx = col_starts[i] + col_w / 2
            cy = y + row_h / 2
            if val:
                badge = FancyBboxPatch(
                    (cx - 0.25, cy - 0.12), 0.5, 0.24,
                    boxstyle='round,pad=0.04',
                    facecolor=st_color, edgecolor='none', zorder=2,
                )
                ax.add_patch(badge)
                ax.text(cx, cy, str(val),
                        fontsize=7, color='white', fontweight='bold',
                        ha='center', va='center', zorder=3)
            else:
                ax.text(cx, cy, '—',
                        fontsize=8, color='#d1d5db',
                        ha='center', va='center')

        # Score
        score = row.get('score', 0)
        score_color = row.get('score_color', '#666')
        ax.text(col_score_x + 0.4, y + row_h / 2, f'{score:.1f}',
                fontsize=9, color=score_color, fontweight='800',
                ha='center', va='center')

    # Bottom border
    y_bottom = header_h + n_rows * row_h
    ax.plot([0, fig_w], [y_bottom, y_bottom], color='#e5e7eb', lw=0.5)

    # Footer note
    ax.text(0.15, y_bottom + 0.15, t['tool_score_note'],
            fontsize=6, color='#9ca3af')

    plt.tight_layout(pad=0.1)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_position_coverage_image(position_heatmap_rows, lang=DEFAULT_LANGUAGE):
    """Generate the tactical position coverage heatmap table as a PNG image.

    Columns: Tactical position | Critical | High | Medium | Low | Info | Total | Score
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not position_heatmap_rows:
        return ''

    t = report_i18n.get_pptx_strings(lang)

    risk_cols = [
        ('critical', t['col_critical'], '#9333ea'),
        ('high', t['col_high'], '#ef4444'),
        ('medium', t['col_medium'], '#f97316'),
        ('low', t['col_low'], '#eab308'),
        ('info', t['col_info'], '#3b82f6'),
    ]

    n_rows = len(position_heatmap_rows)
    row_h = 0.45
    header_h = 0.5
    fig_w = 10.0
    fig_h = header_h + n_rows * row_h + 0.3

    # Column x positions
    col_pos_x = 0.15
    col_starts = [2.5, 3.6, 4.7, 5.8, 6.9]
    col_total_x = 8.0
    col_score_x = 9.0
    col_w = 0.9

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(header_h + n_rows * row_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    # Header
    ax.fill_between([0, fig_w], 0, header_h, color='#1f2937', zorder=0)
    ax.text(col_pos_x, header_h / 2, t['col_tactical_position'],
            fontsize=8, color='white', fontweight='bold', va='center')
    for i, (_, label, _) in enumerate(risk_cols):
        ax.text(col_starts[i] + col_w / 2, header_h / 2, label,
                fontsize=7, color='white', fontweight='bold',
                va='center', ha='center')
    ax.text(col_total_x + col_w / 2, header_h / 2, t['col_total'],
            fontsize=7, color='white', fontweight='bold',
            va='center', ha='center')
    ax.text(col_score_x + 0.4, header_h / 2, t['col_score'],
            fontsize=8, color='white', fontweight='bold',
            va='center', ha='center')

    # Rows
    for r_idx, row in enumerate(position_heatmap_rows):
        y = header_h + r_idx * row_h
        bg = '#f9fafb' if r_idx % 2 == 0 else '#ffffff'
        ax.fill_between([0, fig_w], y, y + row_h, color=bg, zorder=0)
        ax.plot([0, fig_w], [y, y], color='#e5e7eb', lw=0.5)

        # Position name
        ax.text(col_pos_x, y + row_h / 2, row.get('position', ''),
                fontsize=8, color='#111827', fontweight='bold', va='center')

        by_risk = row.get('by_risk', {})
        for i, (rk_key, _, rk_color) in enumerate(risk_cols):
            val = by_risk.get(rk_key, 0)
            cx = col_starts[i] + col_w / 2
            cy = y + row_h / 2
            if val:
                badge = FancyBboxPatch(
                    (cx - 0.25, cy - 0.12), 0.5, 0.24,
                    boxstyle='round,pad=0.04',
                    facecolor=rk_color, edgecolor='none', zorder=2,
                )
                ax.add_patch(badge)
                ax.text(cx, cy, str(val),
                        fontsize=7, color='white', fontweight='bold',
                        ha='center', va='center', zorder=3)
            else:
                ax.text(cx, cy, '—',
                        fontsize=8, color='#d1d5db',
                        ha='center', va='center')

        # Total
        total = row.get('total', 0)
        ax.text(col_total_x + col_w / 2, y + row_h / 2, str(total),
                fontsize=8, color='#111827', fontweight='bold',
                ha='center', va='center')

        # Score
        score = row.get('score', 0)
        score_color = row.get('score_color', '#666')
        ax.text(col_score_x + 0.4, y + row_h / 2, f'{score:.1f}',
                fontsize=9, color=score_color, fontweight='800',
                ha='center', va='center')

    # Bottom border
    y_bottom = header_h + n_rows * row_h
    ax.plot([0, fig_w], [y_bottom, y_bottom], color='#e5e7eb', lw=0.5)

    # Footer note
    ax.text(0.15, y_bottom + 0.15, t['position_score_note'],
            fontsize=6, color='#9ca3af')

    plt.tight_layout(pad=0.1)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_comparison_image(comparison_rows, tool_rate, siem_rate, gap_formatted,
                               lang=DEFAULT_LANGUAGE):
    """Generate the security tools vs SIEM comparison table as a PNG image.

    Columns: Status | Tools | SIEM
    Footer: rates and gap.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not comparison_rows:
        return ''

    t = report_i18n.get_pptx_strings(lang)

    status_colors = {
        'blocked': '#10b981', 'partial_block': '#eab308',
        'not_detected': '#ef4444', 'detected': '#3b82f6',
        'partial_detect': '#f97316', 'not_applicable': '#6b7280',
        'not_integrated': '#374151',
    }

    n_rows = len(comparison_rows)
    row_h = 0.5
    header_h = 0.55
    footer_h = 0.7
    fig_w = 8.0
    fig_h = header_h + n_rows * row_h + footer_h

    col_status_x = 0.1
    col_tool_x = 4.5
    col_siem_x = 6.3
    table_w = fig_w - 0.2

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(header_h + n_rows * row_h + footer_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    # Header
    ax.fill_between([col_status_x, col_status_x + table_w], 0, header_h,
                    color='#1f2937', zorder=0)
    ax.text(col_status_x + 0.2, header_h / 2, t['col_status'],
            fontsize=9, color='white', fontweight='bold', va='center')
    ax.text(col_tool_x + 0.6, header_h / 2, t['col_tools'],
            fontsize=9, color='white', fontweight='bold',
            ha='center', va='center')
    ax.text(col_siem_x + 0.6, header_h / 2, t['col_siem'],
            fontsize=9, color='white', fontweight='bold',
            ha='center', va='center')

    # Data rows
    for r_idx, row in enumerate(comparison_rows):
        y = header_h + r_idx * row_h
        bg = '#f9fafb' if r_idx % 2 == 0 else '#ffffff'

        ax.fill_between([col_status_x, col_status_x + table_w], y, y + row_h,
                        color=bg, zorder=0)
        ax.plot([col_status_x, col_status_x + table_w], [y, y],
                color='#e5e7eb', lw=0.5)

        # Color indicator + label
        st_color = status_colors.get(row.get('status', ''), '#999')
        badge = FancyBboxPatch(
            (col_status_x + 0.2, y + row_h / 2 - 0.1), 0.2, 0.2,
            boxstyle='round,pad=0.03', facecolor=st_color, edgecolor='none', zorder=2,
        )
        ax.add_patch(badge)
        ax.text(col_status_x + 0.6, y + row_h / 2, row.get('label', ''),
                fontsize=8.5, color='#374151', va='center')

        # Tool count
        ax.text(col_tool_x + 0.6, y + row_h / 2, str(row.get('tool_count', 0)),
                fontsize=9, color='#374151', fontweight='bold',
                ha='center', va='center')

        # SIEM count
        ax.text(col_siem_x + 0.6, y + row_h / 2, str(row.get('siem_count', 0)),
                fontsize=9, color='#374151', fontweight='bold',
                ha='center', va='center')

    # Bottom border
    y_bottom = header_h + n_rows * row_h
    ax.plot([col_status_x, col_status_x + table_w], [y_bottom, y_bottom],
            color='#e5e7eb', lw=0.5)

    # Footer: rates + gap
    fy = y_bottom + 0.15
    ax.text(col_status_x + 0.2, fy + 0.15,
            t['comparison_rates'].format(tool_rate=tool_rate, siem_rate=siem_rate),
            fontsize=8, color='#6b7280')
    if gap_formatted:
        ax.text(col_status_x + 0.2, fy + 0.42,
                t['comparison_gap'].format(gap=gap_formatted),
                fontsize=8, color='#374151', fontweight='bold')

    plt.tight_layout(pad=0.1)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _placeholder_px(component_mapping, data_field, dpi=150):
    """Pixel size of the image placeholder a component draws into.

    Returns `(width, height)`, or `None` when the component is not mapped or
    the layout carries no measurement for it.
    """
    if not component_mapping:
        return None

    for m in component_mapping.placeholder_mappings.filter(enabled=True):
        if m.data_field != data_field and m.placeholder_type not in ('PICTURE', 'CHART', 'OBJECT'):
            continue
        for ph in component_mapping.slide_layout.placeholders_json or []:
            if ph['idx'] != m.placeholder_idx:
                continue
            width = int(ph.get('width', 0) / 914400 * dpi)
            height = int(ph.get('height', 0) / 914400 * dpi)
            return (width, height) if width and height else None
        return None

    return None


def _set_placeholder_text(slide, ph_idx, text):
    """Set text in a placeholder, parsing markdown formatting.

    Supports: **bold**, *italic*, - list items, numbered lists.
    Preserves the first paragraph/run formatting as a template.
    """
    import re
    from pptx.util import Pt
    from copy import deepcopy

    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            if not ph.has_text_frame:
                return True

            tf = ph.text_frame
            text = str(text or '')

            # Capture template formatting from the first paragraph/run
            template_font = None
            template_para_fmt = None
            if tf.paragraphs and tf.paragraphs[0].runs:
                tr = tf.paragraphs[0].runs[0]
                template_font = {
                    'size': tr.font.size,
                    'name': tr.font.name,
                    'color_rgb': tr.font.color.rgb if tr.font.color and tr.font.color.rgb else None,
                }

            # Clear all paragraphs
            for paragraph in tf.paragraphs:
                for run in paragraph.runs:
                    run.text = ''
            # Remove extra paragraphs (keep first)
            while len(tf.paragraphs) > 1:
                p_elem = tf.paragraphs[-1]._p
                p_elem.getparent().remove(p_elem)

            if not text.strip():
                tf.paragraphs[0].text = ''
                return True

            lines = text.split('\n')

            def _apply_font(run, bold=False, italic=False):
                if template_font:
                    if template_font['size']:
                        run.font.size = template_font['size']
                    if template_font['name']:
                        run.font.name = template_font['name']
                    if template_font['color_rgb']:
                        run.font.color.rgb = template_font['color_rgb']
                run.font.bold = bold
                run.font.italic = italic

            def _apply_code_font(run):
                """Apply monospace font for inline code."""
                if template_font and template_font['size']:
                    run.font.size = template_font['size']
                if template_font and template_font['color_rgb']:
                    run.font.color.rgb = template_font['color_rgb']
                run.font.name = 'Courier New'
                run.font.bold = False
                run.font.italic = False

            def _add_formatted_runs(paragraph, line_text):
                """Parse markdown inline formatting and add runs.

                Supports: **bold**, *italic*, `inline code`
                """
                # Split by `code`, **bold**, *italic*
                parts = re.split(r'(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)', line_text)
                for part in parts:
                    if not part:
                        continue
                    if part.startswith('`') and part.endswith('`'):
                        run = paragraph.add_run()
                        run.text = part[1:-1]
                        _apply_code_font(run)
                    elif part.startswith('**') and part.endswith('**'):
                        run = paragraph.add_run()
                        run.text = part[2:-2]
                        _apply_font(run, bold=True)
                    elif part.startswith('*') and part.endswith('*'):
                        run = paragraph.add_run()
                        run.text = part[1:-1]
                        _apply_font(run, italic=True)
                    else:
                        run = paragraph.add_run()
                        run.text = part
                        _apply_font(run)

            # Process lines, handling fenced code blocks (```)
            in_code_block = False
            line_idx = 0

            for i, line in enumerate(lines):
                stripped = line.strip()

                # Toggle fenced code block
                if stripped.startswith('```'):
                    in_code_block = not in_code_block
                    continue  # skip the ``` delimiter line

                if line_idx == 0:
                    para = tf.paragraphs[0]
                    for run in para.runs:
                        run.text = ''
                else:
                    para = tf.add_paragraph()
                line_idx += 1

                # Inside code block — monospace, preserve as-is
                if in_code_block:
                    run = para.add_run()
                    run.text = line  # preserve indentation
                    _apply_code_font(run)
                # List items: - item or * item
                elif re.match(r'^[-*]\s+', stripped):
                    item_text = re.sub(r'^[-*]\s+', '', stripped)
                    run = para.add_run()
                    run.text = '  \u2022  '
                    _apply_font(run)
                    _add_formatted_runs(para, item_text)
                # Numbered list: 1. item or 1) item
                elif re.match(r'^\d+[.)]\s+', stripped):
                    _add_formatted_runs(para, stripped)
                # Heading: ### or ## or #
                elif stripped.startswith('#'):
                    heading_text = stripped.lstrip('#').strip()
                    run = para.add_run()
                    run.text = heading_text
                    _apply_font(run, bold=True)
                else:
                    _add_formatted_runs(para, stripped)

            return True
    return False


def _fit_image_to_placeholder(image_b64, ph_width, ph_height, align_top=False):
    """Resize image to fit placeholder aspect ratio with transparent padding.

    This prevents insert_picture from cropping the image.
    If align_top=True, image is placed at top instead of centered.
    Returns a new base64 PNG string.
    """
    try:
        from PIL import Image
        # Allow large images (attack chain charts can be very wide)
        Image.MAX_IMAGE_PIXELS = 300_000_000
    except ImportError:
        return image_b64  # fallback: return original

    if not ph_width or not ph_height:
        return image_b64

    image_data = base64.b64decode(image_b64)
    src = Image.open(io.BytesIO(image_data))

    src_w, src_h = src.size
    target_ratio = ph_width / ph_height
    src_ratio = src_w / src_h

    if abs(src_ratio - target_ratio) < 0.01:
        return image_b64  # already matches

    # Create canvas with placeholder aspect ratio (transparent background)
    if src_ratio > target_ratio:
        # Image is wider — fit to width, pad height
        canvas_w = src_w
        canvas_h = int(src_w / target_ratio)
    else:
        # Image is taller — fit to height, pad width
        canvas_h = src_h
        canvas_w = int(src_h * target_ratio)

    canvas = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    # Convert source to RGBA if needed
    if src.mode != 'RGBA':
        src = src.convert('RGBA')
    offset_x = (canvas_w - src_w) // 2
    offset_y = 0 if align_top else (canvas_h - src_h) // 2
    canvas.paste(src, (offset_x, offset_y), src)

    buf = io.BytesIO()
    canvas.save(buf, format='PNG')
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _set_placeholder_image(slide, ph_idx, image_b64, align_top=False):
    """Replace a placeholder with an image from base64 data.

    Supports both PICTURE placeholders (insert_picture) and
    Content/Body placeholders (add_picture to slide, positioned over placeholder).
    Fits the image to the placeholder aspect ratio before inserting.
    """
    if not image_b64:
        return False

    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            try:
                # Fit image to placeholder aspect ratio
                fitted_b64 = _fit_image_to_placeholder(
                    image_b64, ph.width, ph.height, align_top=align_top,
                )
                image_data = base64.b64decode(fitted_b64)
                image_stream = io.BytesIO(image_data)

                # Try insert_picture first (works for PICTURE placeholders)
                try:
                    ph.insert_picture(image_stream)
                    return True
                except Exception as insert_err:
                    logger.debug(f'insert_picture failed for ph {ph_idx}, using fallback: {insert_err}')

                # Fallback for Content/Body/Object placeholders:
                # Add the image directly to the slide at the placeholder position
                image_stream.seek(0)
                left, top, width, height = ph.left, ph.top, ph.width, ph.height

                # Remove the placeholder text frame content
                if ph.has_text_frame:
                    for paragraph in ph.text_frame.paragraphs:
                        for run in paragraph.runs:
                            run.text = ''
                    if ph.text_frame.paragraphs:
                        ph.text_frame.paragraphs[0].text = ''

                # Add picture at the exact placeholder position
                slide.shapes.add_picture(
                    image_stream, left, top, width, height,
                )
                return True
            except Exception as e:
                logger.warning(f'Failed to insert image into placeholder {ph_idx}: {e}')
                return False
    return False


def _get_field_value(data, field_name, component_type=None):
    """Extract a field value from the report data dict."""
    return data.get(field_name, '')


def _strip_html(text):
    """Convert HTML to markdown-preserving plain text.

    Converts <strong>/<b> to **bold**, <em>/<i> to *italic*,
    <li> to bullet points, and strips remaining tags.
    """
    import re
    if not text:
        return ''
    text = str(text)
    # Drop elements whose *content* is not display text (style/script/svg/head/
    # template). The tag-stripping further down only removes the angle-bracket
    # tags, so without this the inner text — CSS rules, SVG path/style data —
    # would leak as visible text (e.g. the methodology diagram's ".label-dark
    # { ... }" rules showing up on the slide).
    text = re.sub(
        r'<(style|script|svg|head|template)\b[^>]*>.*?</\1>',
        '', text, flags=re.DOTALL | re.IGNORECASE,
    )
    # Drop any stray self-closing or unmatched svg/style openers too.
    text = re.sub(r'<(?:svg|style|script)\b[^>]*/?>', '', text, flags=re.IGNORECASE)
    # Convert code blocks to markdown fenced blocks
    text = re.sub(r'<pre[^>]*>\s*<code[^>]*>(.*?)</code>\s*</pre>', r'\n```\n\1\n```\n', text, flags=re.DOTALL)
    text = re.sub(r'<pre[^>]*>(.*?)</pre>', r'\n```\n\1\n```\n', text, flags=re.DOTALL)
    # Convert inline code to markdown
    text = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', text, flags=re.DOTALL)
    # Convert bold tags to markdown
    text = re.sub(r'<(?:strong|b)>(.*?)</(?:strong|b)>', r'**\1**', text, flags=re.DOTALL)
    # Convert italic tags to markdown
    text = re.sub(r'<(?:em|i)>(.*?)</(?:em|i)>', r'*\1*', text, flags=re.DOTALL)
    # Convert list items to bullet points
    text = re.sub(r'<li[^>]*>\s*', '- ', text)
    # Remove </li> without adding newline (the next <li>/- already starts a new line)
    text = re.sub(r'</li>\s*', '\n', text)
    # Remove list container tags without extra newlines
    text = re.sub(r'</?[uo]l[^>]*>\s*', '', text)
    # Replace </p> with single newline, remove <p> opener (avoid double newlines)
    text = re.sub(r'</p>\s*', '\n', text)
    text = re.sub(r'<p[^>]*>', '', text)
    # Replace <br> with newline
    text = re.sub(r'<br\s*/?>', '\n', text)
    # Remove all remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode common HTML entities
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')
    # Collapse multiple blank lines into single
    #text = re.sub(r'\n{2,}', '\n', text)
    return text.strip()


def _html_to_pdf_bytes(html_doc, base_url=None):
    """Render a full HTML document to PDF bytes with WeasyPrint.

    WeasyPrint rasterizes inline ``<svg>``, data-URI images and tables exactly
    as it does for the HTML report, so the PPTX gets the same visuals. Raises on
    failure; callers wrap this so report generation never breaks.
    """
    from weasyprint import HTML
    from secmatrix.services.pdf_safety import safe_report_url_fetcher
    return HTML(string=html_doc, base_url=base_url,
                url_fetcher=safe_report_url_fetcher).write_pdf()


def _pdf_to_png_b64_pages(pdf_bytes, dpi=192):
    """Rasterize each page of a PDF to a base64 PNG using ``pdftoppm``.

    ``pdftoppm`` (poppler-utils) is a system binary — no Python dependency and
    no copyleft Python lib pulled in. Returns one base64 PNG per page, or ``[]``
    when poppler is unavailable or rasterization fails (logged, non-fatal).
    """
    import glob
    import os
    import shutil
    import subprocess
    import tempfile

    if not shutil.which('pdftoppm'):
        logger.warning('pdftoppm (poppler-utils) not found; cannot rasterize '
                       'HTML fragments to images for generic_image slides')
        return []

    tmpdir = tempfile.mkdtemp(prefix='pptx_gi_')
    try:
        pdf_path = os.path.join(tmpdir, 'in.pdf')
        with open(pdf_path, 'wb') as fh:
            fh.write(pdf_bytes)
        out_prefix = os.path.join(tmpdir, 'page')
        subprocess.run(
            ['pdftoppm', '-png', '-r', str(int(dpi)), pdf_path, out_prefix],
            check=True, capture_output=True, timeout=120,
        )
        pages = []
        for path in sorted(glob.glob(out_prefix + '*.png')):
            with open(path, 'rb') as fh:
                pages.append(base64.b64encode(fh.read()).decode('ascii'))
        return pages
    except Exception:
        logger.exception('pdftoppm rasterization failed')
        return []
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _fragment_css(theme, width_px, height_px):
    """Slide-friendly CSS for a rasterized HTML fragment.

    The page size matches the target image placeholder's aspect ratio so the
    rendered PNG drops into the slide without distortion; content taller than
    one page paginates (→ one slide per page). Tables are painted with the
    report theme's header colors and headings with the accent color, so the
    look tracks the HTML report without dragging in its print-only stylesheet.
    """
    theme = theme or {}
    color_text = theme.get('color_text') or '#1f2937'
    color_accent = theme.get('color_primary') or '#4c1d95'
    header_bg = theme.get('color_table_header_bg') or '#4c1d95'
    header_text = theme.get('color_table_header_text') or '#ffffff'
    # Render close to the content width the PDF report uses — A4 portrait with 2 cm
    # side margins leaves a 170 mm content box; we go 15% wider — so diagrams,
    # tables and text come out at roughly PDF size instead of shrinking into the
    # much wider slide canvas. (Previously the page width was the placeholder's
    # pixel size, which WeasyPrint reads at 96 dpi as a ~400 mm-wide page, making
    # everything tiny.) The page HEIGHT tracks the target image placeholder's
    # aspect ratio so the rasterized PNG fills the slide without letterboxing;
    # content taller than one page paginates into extra slides.
    margin_mm = 3  # half the former 6 mm margin
    content_mm = round(170 * 1.15, 1)  # 15% wider than the report's 170 mm box
    page_w_mm = content_mm + 2 * margin_mm
    try:
        aspect = float(height_px) / float(width_px)
    except (TypeError, ZeroDivisionError):
        aspect = 9 / 16
    if not (0.1 <= aspect <= 10):
        aspect = 9 / 16
    page_h_mm = round(page_w_mm * aspect, 1)
    return f"""
    @page {{ size: {page_w_mm}mm {page_h_mm}mm; margin: {margin_mm}mm; }}
    html, body {{ margin: 0; padding: 0; background: #ffffff; }}
    body {{ font-family: 'DejaVu Sans', 'Liberation Sans', Arial, sans-serif;
            color: {color_text}; font-size: 15px; line-height: 1.5; }}
    h1, h2, h3, h4, h5, h6 {{ color: {color_accent}; margin: 0 0 10px;
            line-height: 1.25; }}
    h1 {{ font-size: 24px; }} h2 {{ font-size: 21px; }} h3 {{ font-size: 18px; }}
    h4, h5, h6 {{ font-size: 16px; }}
    p {{ margin: 0 0 9px; text-align: justify; }}
    a {{ color: {color_accent}; }}
    img, svg {{ max-width: 100%; height: auto; }}
    ul, ol {{ margin: 0 0 9px; padding-left: 22px; }}
    li {{ margin: 0 0 3px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 10px 0;
             font-size: 13px; }}
    th {{ background: {header_bg}; color: {header_text}; padding: 7px 10px;
          text-align: left; border: 1px solid {header_bg}; }}
    td {{ padding: 6px 10px; border: 1px solid #d1d5db; vertical-align: top;
          text-align: justify; }}
    tbody tr:nth-child(even) td {{ background: #f3f4f6; }}
    pre, code {{ font-family: 'DejaVu Sans Mono', 'Liberation Mono', monospace;
                 font-size: 12px; }}
    pre {{ background: #0f172a; color: #e2e8f0; padding: 11px; border-radius: 6px;
           white-space: pre-wrap; word-wrap: break-word; }}
    code {{ background: #eef2ff; padding: 1px 4px; border-radius: 4px; }}
    pre code {{ background: transparent; padding: 0; }}
    blockquote {{ border-left: 4px solid {color_accent}; margin: 9px 0;
                  padding: 4px 14px; color: #475569; }}
    """


_HEADING_RE = re.compile(r'<h([1-6])[^>]*>(.*?)</h\1>', re.DOTALL | re.IGNORECASE)


def _split_html_by_headings(html):
    """Split body HTML into ``[(title, body_html), …]`` at every heading.

    Each heading (any level) starts a new section whose body runs until the next
    heading; the heading text becomes the section title (→ the PPT slide title)
    and is dropped from the body. Content before the first heading becomes a
    leading, untitled section. Returns ``[]`` for empty input.
    """
    if not html or not html.strip():
        return []
    matches = list(_HEADING_RE.finditer(html))
    if not matches:
        return [('', html)]
    sections = []
    lead = html[:matches[0].start()]
    if _strip_html(lead).strip():
        sections.append(('', lead))
    for i, m in enumerate(matches):
        title = _strip_html(m.group(2)).strip()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(html)
        sections.append((title, html[m.end():body_end]))
    return sections


def _body_has_visible_content(body_html):
    """True if a fragment would render anything (text or a visual element)."""
    if _strip_html(body_html).strip():
        return True
    return _html_has_rich_content(body_html)


# HTML elements that the plain-text slide path cannot faithfully reproduce and
# that therefore justify rasterizing the content to an image instead. Headings,
# lists and inline emphasis are NOT here: the text placeholder renders those
# (it parses markdown), so prose methodologies keep crisp, selectable text.
_RICH_HTML_TAGS = ('<img', '<svg', '<table', '<pre', '<figure', '<iframe', '<canvas')


def _html_has_rich_content(html):
    """True if HTML holds visual content (image, SVG, table, code block, …).

    Used to decide whether the methodology is worth rendering through the
    WeasyPrint→image pipeline at all: plain prose falls back to the normal
    text slides; only genuinely rich content triggers rasterization.
    """
    low = (html or '').lower()
    return any(tag in low for tag in _RICH_HTML_TAGS)


# A leading auto-numbering such as "3.3.1. " / "3.3.2 " that _number_and_color_
# headings prepends to methodology headings. It is always multi-level (the
# section prefix "3.3" plus at least ".n"), so requiring one or more ".n" groups
# avoids stripping a title that merely starts with a year or figure number.
_HEADING_NUMBER_RE = re.compile(r'^\s*\d+(?:\.\d+)+\.?\s+')


def _strip_heading_number(title):
    """Drop a leading auto-numbering ('3.3.1. ') from a heading, keep the text."""
    return _HEADING_NUMBER_RE.sub('', title or '').strip()


def _render_fragment_pages(body_html, css):
    """Render one HTML fragment to a list of base64 PNG pages.

    WeasyPrint (HTML→PDF) rasterizes inline SVG, data-URI images and tables, then
    pdftoppm (PDF→PNG) turns each page into an image. Returns ``[]`` on any
    failure (or when poppler is missing), letting the caller fall back to text.
    """
    doc = ('<!DOCTYPE html><html><head><meta charset="utf-8">'
           f'<style>{css}</style></head><body>{body_html}</body></html>')
    try:
        pdf = _html_to_pdf_bytes(doc)
    except Exception:
        logger.exception('WeasyPrint render of an HTML fragment failed')
        return []
    return _pdf_to_png_b64_pages(pdf)


def _fill_slide_placeholders(slide, mappings, data):
    """Fill all mapped placeholders in a slide with data."""
    image_fields = {'chart_image', 'evidence_image', 'timeline_image', 'finding_header_image', 'tool_efficacy_image', 'position_coverage_image', 'findings_list_image', 'comparison_image', 'context_scope_image', 'schedule_image', 'generic_image_image'}

    for mapping in mappings:
        if not mapping.data_field:
            continue

        value = _get_field_value(data, mapping.data_field)

        # Use image insertion for image data fields or image-capable placeholders
        _image_ph_types = ('PICTURE', 'CHART', 'OBJECT', 'CLIP_ART', 'BITMAP')
        if mapping.data_field in image_fields or mapping.placeholder_type in _image_ph_types:
            # Align finding header image to top
            top = mapping.data_field == 'finding_header_image'
            _set_placeholder_image(slide, mapping.placeholder_idx, value, align_top=top)
        else:
            _set_placeholder_text(slide, mapping.placeholder_idx, _strip_html(value))


def _get_or_create_section_list(prs):
    """Get or create the p14:sectionLst element in the presentation XML."""
    import uuid as _uuid
    from lxml import etree

    nsmap = {
        'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
        'p14': 'http://schemas.microsoft.com/office/powerpoint/2010/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    }
    P14 = 'http://schemas.microsoft.com/office/powerpoint/2010/main'
    P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
    SECTION_URI = '{521415D9-36F7-43E2-AB2F-B90AF26B5E84}'

    prs_elem = prs._element

    # Find or create extLst
    ext_lst = prs_elem.find(f'{{{P}}}extLst')
    if ext_lst is None:
        ext_lst = etree.SubElement(prs_elem, f'{{{P}}}extLst')

    # Find ext with section URI
    section_ext = None
    for ext in ext_lst.findall(f'{{{P}}}ext'):
        if ext.get('uri') == SECTION_URI:
            section_ext = ext
            break

    if section_ext is None:
        section_ext = etree.SubElement(ext_lst, f'{{{P}}}ext')
        section_ext.set('uri', SECTION_URI)

    # Find or create sectionLst
    section_lst = section_ext.find(f'{{{P14}}}sectionLst')
    if section_lst is None:
        section_lst = etree.SubElement(section_ext, f'{{{P14}}}sectionLst')
        # Register p14 namespace
        etree.register_namespace('p14', P14)

    return section_lst


def _get_slide_id(prs, slide):
    """Get the numeric slide ID for a slide from the presentation's sldIdLst."""
    P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

    # Find the rId for this slide's part
    slide_part = slide.part
    slide_r_id = None
    for rel in prs.part.rels.values():
        if rel.target_part is slide_part:
            slide_r_id = rel.rId
            break

    if not slide_r_id:
        return None

    # Find the sldId element with that rId
    for sld_id_elem in prs._element.findall(f'.//{{{P}}}sldId'):
        if sld_id_elem.get(f'{{{R}}}id') == slide_r_id:
            return sld_id_elem.get('id')

    return None


class _SectionManager:
    """Manages PPTX sections during report generation."""

    def __init__(self, prs):
        import uuid as _uuid
        self._prs = prs
        self._uuid = _uuid
        self._section_lst = _get_or_create_section_list(prs)
        self._P14 = 'http://schemas.microsoft.com/office/powerpoint/2010/main'
        self._current_section = None
        self._existing_sections = list(self._section_lst)
        self._reuse_idx = 0

    def start_section(self, name):
        """Start a new section. Reuses empty existing sections or creates new ones."""
        from lxml import etree

        # Try to reuse an existing section that has no slides
        while self._reuse_idx < len(self._existing_sections):
            existing = self._existing_sections[self._reuse_idx]
            self._reuse_idx += 1
            sld_lst = existing.find(f'{{{self._P14}}}sldIdLst')
            has_slides = sld_lst is not None and len(sld_lst) > 0
            if not has_slides:
                # Reuse: rename this empty section
                existing.set('name', name)
                self._current_section = existing
                # Ensure it has a sldIdLst
                if sld_lst is None:
                    etree.SubElement(existing, f'{{{self._P14}}}sldIdLst')
                return

        # Create new section
        section = etree.SubElement(self._section_lst, f'{{{self._P14}}}section')
        section.set('name', name)
        section.set('id', f'{{{self._uuid.uuid4()}}}')
        sld_id_lst = etree.SubElement(section, f'{{{self._P14}}}sldIdLst')
        self._current_section = section

    def add_slide_to_current(self, slide):
        """Add a slide to the current section."""
        if self._current_section is None:
            return
        from lxml import etree

        slide_id = _get_slide_id(self._prs, slide)
        if not slide_id:
            return

        sld_id_lst = self._current_section.find(f'{{{self._P14}}}sldIdLst')
        if sld_id_lst is None:
            sld_id_lst = etree.SubElement(
                self._current_section, f'{{{self._P14}}}sldIdLst',
            )

        sld_id_elem = etree.SubElement(sld_id_lst, f'{{{self._P14}}}sldId')
        sld_id_elem.set('id', str(slide_id))


def generate_pptx_report(report):
    """Generate a PPTX report using the template and placeholder mappings.

    Opens the PPTX template, iterates through mapped layouts, creates slides
    for each component, and fills placeholders with report data.
    """
    from secmatrix.services.report_data_collector import collect_report_data
    from secmatrix.models import PptxComponentMapping

    report.status = 'generating'
    report.save()

    try:
        # The report language is resolved from the company, the same source the
        # PDF uses. It is needed before the data is collected so the template
        # error message itself is translated.
        lang = report_i18n.get_company_language(report.pentest.company)
        t = report_i18n.get_pptx_strings(lang)
        # Strings shared with the PDF report (scope/schedule section titles, the
        # applied-methodology copy and its approach rows). These live in the
        # report string map, not the PPTX-only map, so we read them from there
        # to keep a single source of truth and avoid duplication/drift.
        rt = report_i18n.get_strings(lang)

        template = report.pptx_template
        if not template or not template.parsed:
            raise ValueError(t['error_template_not_parsed'])

        # Collect report data. White-label branding replaces the consultancy
        # name on the cover, matching what is rewritten into the template below.
        data = collect_report_data(report, white_label=True)

        # Open the template PPTX — keep existing slides as-is
        template.file.open('rb')
        prs = Presentation(template.file)
        template.file.close()

        # First phase: rebrand the template itself. The consultancy logo and
        # name live on the slide masters and layouts, which no placeholder ever
        # touches, so they have to be rewritten before any slide is generated.
        branding = pptx_branding.apply_white_label(prs, report.pentest.company)
        if branding['applied']:
            logger.info(
                f'White label applied to report {report.id}: '
                f'{branding["logos_replaced"]} logos, '
                f'{branding["texts_replaced"]} text runs'
            )

        # Set the default language of all text to the report language
        from lxml import etree as _etree
        _A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
        pptx_lang = report_i18n.get_pptx_lang(lang)
        for defRPr in prs._element.iter(f'{{{_A}}}defRPr'):
            defRPr.set('lang', pptx_lang)
        for rpr in prs._element.iter(f'{{{_A}}}rPr'):
            rpr.set('lang', pptx_lang)

        # Fix copyright year in all existing slides
        import re as _re
        current_year = str(datetime.now().year)
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if 'Copyright' in run.text and _re.search(r'©\s*\d{4}', run.text):
                                run.text = _re.sub(
                                    r'©\s*\d{4}', f'© {current_year}', run.text,
                                )

        # Also fix in slide masters and layouts (for new slides)
        for master in prs.slide_masters:
            for shape in master.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if 'Copyright' in run.text and _re.search(r'©\s*\d{4}', run.text):
                                run.text = _re.sub(
                                    r'©\s*\d{4}', f'© {current_year}', run.text,
                                )
            for layout in master.slide_layouts:
                for shape in layout.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            for run in para.runs:
                                if 'Copyright' in run.text and _re.search(r'©\s*\d{4}', run.text):
                                    run.text = _re.sub(
                                        r'©\s*\d{4}', f'© {current_year}', run.text,
                                    )

        # Get all mapped layouts ordered by component type priority
        component_order = COMPONENT_GENERATION_ORDER

        # Load component mappings (component_type → layout + placeholders)
        component_mappings = PptxComponentMapping.objects.filter(
            template=template, enabled=True,
        ).select_related('slide_layout').prefetch_related('placeholder_mappings')

        mappings_by_type = {}
        multi_mappings_by_type = {}  # for components allowing multiple slides
        for cm in component_mappings:
            if cm.component_type.startswith('pentest_type_'):
                multi_mappings_by_type.setdefault(cm.component_type, []).append(cm)
            else:
                mappings_by_type[cm.component_type] = cm

        # Build the slide layout map from template
        template_layouts = {}
        for master in prs.slide_masters:
            for sl_layout in master.slide_layouts:
                template_layouts[sl_layout.name] = sl_layout

        def _get_pptx_layout(db_layout):
            """Find the python-pptx layout object matching the DB layout."""
            return template_layouts.get(db_layout.layout_name)

        # Initialize section manager
        sections = _SectionManager(prs)

        def _add_component_slide(component_type, slide_data):
            """Add a slide for a component type with the given data."""
            cm = mappings_by_type.get(component_type)
            if not cm:
                return

            pptx_layout = _get_pptx_layout(cm.slide_layout)
            if not pptx_layout:
                logger.warning(
                    f'Layout "{cm.slide_layout.layout_name}" not found in template PPTX'
                )
                return

            slide = prs.slides.add_slide(pptx_layout)
            mappings = list(cm.placeholder_mappings.filter(enabled=True))
            _fill_slide_placeholders(slide, mappings, slide_data)
            sections.add_slide_to_current(slide)

        def _add_paginated_text_slides(component_type, text_field, text_content,
                                       title_field='title', title_value='',
                                       extra_fields=None):
            """Add one or more slides for long text content, splitting by paragraphs.

            Estimates how many lines fit in the text placeholder based on its
            height and a conservative line height, then splits the text across
            multiple slides.
            """
            cm = mappings_by_type.get(component_type)
            if not cm:
                return

            pptx_layout = _get_pptx_layout(cm.slide_layout)
            if not pptx_layout:
                return

            # Find the text placeholder dimensions
            text_mapping = None
            for m in cm.placeholder_mappings.filter(enabled=True):
                if m.data_field == text_field:
                    text_mapping = m
                    break

            if not text_mapping:
                # No text field mapped — just add single slide
                slide_data = {text_field: text_content, title_field: title_value}
                if extra_fields:
                    slide_data.update(extra_fields)
                _add_component_slide(component_type, slide_data)
                return

            # Get pre-measured text capacity from placeholder data
            # (calculated during template parsing using actual font properties)
            chars_per_line = 0
            max_lines = 0
            for ph in cm.slide_layout.placeholders_json or []:
                if ph['idx'] == text_mapping.placeholder_idx:
                    chars_per_line = ph.get('chars_per_line', 0)
                    max_lines = ph.get('max_lines', 0)
                    break

            # Fallback if not measured (old templates without capacity data)
            if not chars_per_line or not max_lines:
                ph_height_emu = 0
                ph_width_emu = 0
                for ph in cm.slide_layout.placeholders_json or []:
                    if ph['idx'] == text_mapping.placeholder_idx:
                        ph_height_emu = ph.get('height', 0)
                        ph_width_emu = ph.get('width', 0)
                        break
                if not chars_per_line:
                    char_w_emu = int(12 * 12700)
                    if ph_width_emu > 0:
                        chars_per_line = max(int(ph_width_emu * 0.85) // char_w_emu, 15)
                    else:
                        chars_per_line = 45
                if not max_lines:
                    line_h_emu = int(30 * 12700)
                    if ph_height_emu > 0:
                        max_lines = max(int(ph_height_emu * 0.80) // line_h_emu, 2)
                    else:
                        max_lines = 10

            # Clean text
            clean_text = _strip_html(text_content)
            if not clean_text:
                _add_component_slide(component_type, {
                    text_field: '', title_field: title_value,
                })
                return

            # Split text into paragraphs
            paragraphs = clean_text.split('\n')

            # Calculate how many visual lines each paragraph takes
            pages = []
            current_page = []
            current_lines = 0

            for para in paragraphs:
                if not para.strip():
                    # Empty line = 1 line
                    para_lines = 1
                else:
                    effective_len = len(para)
                    effective_cpl = chars_per_line
                    # Bullet items have prefix "  •  " (5 chars) reducing usable width
                    if para.strip().startswith('- ') or para.strip().startswith('* '):
                        effective_cpl = max(chars_per_line - 6, 10)
                    # Word-wrap estimate: count chars and divide
                    para_lines = max(1, -(-effective_len // effective_cpl))  # ceil division
                    # Add spacing factor for paragraph gap
                    para_lines += 0.4

                if current_lines + para_lines > max_lines and current_page:
                    # Start new page
                    pages.append('\n'.join(current_page))
                    current_page = [para]
                    current_lines = para_lines
                else:
                    current_page.append(para)
                    current_lines += para_lines

            if current_page:
                pages.append('\n'.join(current_page))

            # Generate slides
            total = len(pages)
            for i, page_text in enumerate(pages):
                if total > 1:
                    page_title = f'{title_value} ({i + 1}/{total})'
                else:
                    page_title = title_value
                slide_data = {
                    text_field: page_text,
                    title_field: page_title,
                }
                if extra_fields:
                    slide_data.update(extra_fields)
                _add_component_slide(component_type, slide_data)

        # --- Generate slides in order (with sections) ---

        # Section: Introduction
        sections.start_section(t['section_introduction'])
        cover_data = {
            'pentest_name': data['pentest_name'],
            'company_name': data['company_name'],
            'classification': data['classification'],
            'classification_display': data['classification_display'],
            'version': data['version'],
            'report_date': data['report_date'],
            'consultant_company': data['consultant_company'],
            'pentest_type_display': data['pentest_type_display'],
        }
        _add_component_slide('cover', cover_data)

        # Pentest type specific slides (dynamic, supports multiple slides)
        pentest = report.pentest
        if pentest.pentest_type:
            pt_comp_type = f'pentest_type_{pentest.pentest_type.slug}'
            pt_cms = multi_mappings_by_type.get(pt_comp_type, [])
            if pt_cms:
                # Sort by order
                pt_cms.sort(key=lambda cm: cm.order)
                for pt_cm in pt_cms:
                    pptx_layout = _get_pptx_layout(pt_cm.slide_layout)
                    if pptx_layout:
                        slide = prs.slides.add_slide(pptx_layout)
                        pt_mappings = list(pt_cm.placeholder_mappings.filter(enabled=True))
                        _fill_slide_placeholders(slide, pt_mappings, cover_data)
                        sections.add_slide_to_current(slide)
            else:
                # Fallback: try single mapping
                _add_component_slide(pt_comp_type, cover_data)

        # Summary / Overview (paginated)
        _add_paginated_text_slides(
            'summary', 'overview', data.get('overview_raw', ''),
            title_value=t['title_overview'],
        )

        # Scope (paginated)
        _add_paginated_text_slides(
            'scope', 'scope', data.get('scope_raw', ''),
            title_value=t['title_scope'],
            extra_fields={'start_date': data['start_date'], 'end_date': data['end_date']},
        )

        # Context & Scope table (Nome | Descrição), rendered as an image.
        cs_cm = mappings_by_type.get('context_scope')
        if cs_cm and data.get('scope_rows'):
            cs_px = _placeholder_px(cs_cm, 'context_scope_image')
            cs_w, cs_h = cs_px if cs_px else (1280, 720)
            _theme = data.get('theme') or {}
            cs_img = _generate_scope_table_image(
                data['scope_rows'], cs_w, cs_h, lang=lang,
                header_color=_theme.get('color_table_header_bg') or '#4c1d95',
                header_text_color=_theme.get('color_table_header_text') or '#ffffff',
            )
            if cs_img:
                _add_component_slide('context_scope', {
                    'context_scope_image': cs_img,
                    'title': rt['scope'],
                })

        # Schedule / Cronograma (Gantt image, already rendered by the collector)
        if data.get('schedule_gantt_b64') and 'schedule' in mappings_by_type:
            _add_component_slide('schedule', {
                'schedule_image': data['schedule_gantt_b64'],
                'title': rt['schedule'],
            })

        # Methodology (section 3.3), rendered per heading-section:
        #   * a text-only section → a text slide via the 'methodology' component
        #     (crisp, selectable text), its heading — minus the auto-numbering —
        #     as the slide title;
        #   * a section with rich content (inline SVG, tables, images, code) → a
        #     rasterized image slide via the 'generic_image' component, so the
        #     visuals match the HTML report.
        # Only engages when the methodology actually carries rich content; a
        # plain-prose methodology (or a failure of the image pipeline) falls back
        # to a single plain-text methodology slide.
        methodology_html = data.get('methodology') or ''
        gi_cm = mappings_by_type.get('generic_image')
        has_methodology_text = 'methodology' in mappings_by_type
        _methodology_rendered = False

        def _emit_generic_image_slides(pages, title):
            """One generic_image slide per rasterized page (paginated title)."""
            n = len(pages)
            for i, png in enumerate(pages):
                ptitle = f'{title} ({i + 1}/{n})' if n > 1 else title
                _add_component_slide('generic_image', {
                    'generic_image_image': png, 'title': ptitle,
                })

        if methodology_html.strip() and _html_has_rich_content(methodology_html):
            gi_css = ''
            if gi_cm:
                gi_px = _placeholder_px(gi_cm, 'generic_image_image')
                gi_w, gi_h = gi_px if gi_px else (1280, 720)
                gi_css = _fragment_css(data.get('theme') or {}, gi_w, gi_h)

            for sec_title, body in _split_html_by_headings(methodology_html):
                if not _body_has_visible_content(body):
                    continue
                title = _strip_heading_number(sec_title) or t['title_methodology']

                # Rich section → image slide, when a generic_image layout exists.
                if gi_cm and _html_has_rich_content(body):
                    pages = _render_fragment_pages(body, gi_css)
                    if pages:
                        _emit_generic_image_slides(pages, title)
                        _methodology_rendered = True
                        continue
                    # pipeline unavailable/failed → fall through to text below

                # Text-only section (or a rich one we could not rasterize):
                # prefer a methodology text slide; if that component is not
                # mapped, rasterize so the content is not dropped.
                if has_methodology_text:
                    _add_paginated_text_slides(
                        'methodology', 'methodology', body, title_value=title,
                    )
                    _methodology_rendered = True
                elif gi_cm:
                    pages = _render_fragment_pages(body, gi_css)
                    if pages:
                        _emit_generic_image_slides(pages, title)
                        _methodology_rendered = True

        if not _methodology_rendered:
            _add_paginated_text_slides(
                'methodology', 'methodology', data.get('methodology_raw', ''),
                title_value=t['title_methodology'],
            )

        # Applied methodology (the chosen Black/Gray/White Box approach)
        applied_key = data.get('applied_methodology_key')
        if applied_key and 'applied_methodology' in mappings_by_type:
            applied_label = data.get('applied_methodology_label', '')
            applied_desc = ''
            for _row in rt.get('methodology_rows', []):
                if _row.get('key') == applied_key:
                    applied_desc = _row.get('description', '')
                    break
            _parts = [p for p in (
                data.get('methodology_applied_intro', ''), applied_desc,
            ) if p]
            applied_title = rt['methodology_applied_title']
            if applied_label:
                applied_title = f"{applied_title}: {applied_label}"
            _add_paginated_text_slides(
                'applied_methodology', 'applied_methodology',
                '\n\n'.join(_parts),
                title_value=applied_title,
            )

        # Stakeholders
        if data['stakeholders'] and 'stakeholders' in mappings_by_type:
            def _dedup_join(values):
                """Join unique, non-empty values, preserving first-seen order."""
                seen = []
                for v in values:
                    v = (v or '').strip()
                    if v and v not in seen:
                        seen.append(v)
                return ', '.join(seen)

            stakeholder_names = _dedup_join(
                s['name'] for s in data['stakeholders']
            )
            stakeholder_companies = _dedup_join(
                s['company'] for s in data['stakeholders']
            )
            stakeholder_contacts = _dedup_join(
                s['contact'] for s in data['stakeholders']
            )
            _add_component_slide('stakeholders', {
                'stakeholder_name': stakeholder_names,
                'stakeholder_company': stakeholder_companies,
                'stakeholder_contact': stakeholder_contacts,
                'title': t['title_stakeholders'],
            })

        # Section: Statistics
        sections.start_section(t['section_statistics'])

        # Execution Stats
        findings_list = data['findings']
        total_scenarios = len(findings_list)
        if total_scenarios > 0:
            # Red team success: scenarios with status success or caveat
            red_success = sum(
                1 for f in findings_list if f.get('status') in ('success', 'caveat')
            )
            red_failure = sum(
                1 for f in findings_list if f.get('status') == 'failure'
            )

            # Detected: only explicitly detected or partial_detect. The
            # collector stores the translated label, so it is mapped back to
            # the raw key before being compared.
            _det_status_keys = _reverse_label_map(
                report_i18n.get_labels(lang)['detection_status_labels']
            )
            _det_vals = ('detected', 'partial_detect')

            def _is_detected(f):
                if not f.get('has_detection'):
                    return False
                ds_tool = f.get('detection_status_tool', '')
                ds_siem = f.get('detection_status_siem', '')
                return (
                    _det_status_keys.get(ds_tool, ds_tool) in _det_vals
                    or _det_status_keys.get(ds_siem, ds_siem) in _det_vals
                )

            detected = sum(1 for f in findings_list if _is_detected(f))
            # No detection: no detection record OR both channels not detected
            no_detection = total_scenarios - detected

            def _pct(n, total):
                return f'{n / total * 100:.0f}%' if total else '0%'

            _add_component_slide('execution_stats', {
                'total_scenarios': str(total_scenarios),
                'red_team_success': str(red_success),
                'red_team_success_pct': _pct(red_success, total_scenarios),
                'no_detection': str(no_detection),
                'no_detection_pct': _pct(no_detection, total_scenarios),
                'red_team_failure': str(red_failure),
                'red_team_failure_pct': _pct(red_failure, total_scenarios),
                'detected': str(detected),
                'detected_pct': _pct(detected, total_scenarios),
                'title': t['title_execution_summary'],
            })

        # Detection times + chart (in the statistics section)
        if data['has_detections'] and data.get('detection_data'):
            det = data['detection_data']

            _add_component_slide('detection_times', {
                'mttd_formatted': det.get('mttd_formatted', ''),
                'mttd_tool_formatted': det.get('mttd_tool_formatted', ''),
                'mttd_siem_formatted': det.get('mttd_siem_formatted', ''),
                'mttd_delta': det.get('mttd_delta', ''),
                'mttc_tool_formatted': det.get('mttc_tool_formatted', ''),
                'mttc_siem_formatted': det.get('mttc_siem_formatted', ''),
                'mttr_formatted': det.get('mttr_formatted', ''),
                'title': t['title_detection_times'],
            })

            _add_component_slide('detection_chart', {
                'chart_image': det.get('donuts_b64', ''),
                'title': t['title_detection_consolidated'],
            })

            # Comparison table (security tools vs SIEM)
            comp_rows = det.get('comparison_rows', [])
            if comp_rows:
                comp_b64 = _generate_comparison_image(
                    comp_rows,
                    det.get('tool_rate', '0'),
                    det.get('siem_rate', '0'),
                    det.get('gap_formatted', ''),
                    lang=lang,
                )
                if comp_b64:
                    _add_component_slide('detection_comparison', {
                        'comparison_image': comp_b64,
                        'title': t['title_detection_comparison'],
                    })

        # Section: Findings
        sections.start_section(t['section_findings'])

        if data['has_detections'] and data.get('detection_data'):
            det = data['detection_data']
            _add_component_slide('detection_summary', {
                'detection_coverage': det.get('detection_coverage', ''),
                'mttd_formatted': det.get('mttd_formatted', ''),
                'mttr_formatted': det.get('mttr_formatted', ''),
                'simulation_efficiency': det.get('simulation_efficiency', ''),
                'fully_handled': det.get('fully_handled', 0),
                'title': t['title_detection_summary'],
            })

            # Tool efficacy heatmap
            heatmap_rows = det.get('tool_heatmap_rows', [])
            if heatmap_rows:
                efficacy_b64 = _generate_tool_efficacy_image(heatmap_rows, lang=lang)
                if efficacy_b64:
                    _add_component_slide('detection_tool_efficacy', {
                        'tool_efficacy_image': efficacy_b64,
                        'title': t['title_tool_efficacy'],
                    })

            # Position coverage heatmap
            pos_rows = det.get('position_heatmap_rows', [])
            if pos_rows:
                pos_b64 = _generate_position_coverage_image(pos_rows, lang=lang)
                if pos_b64:
                    _add_component_slide('detection_position_coverage', {
                        'position_coverage_image': pos_b64,
                        'title': t['title_position_coverage'],
                    })

        # Severity Chart (after detection consolidated)
        _add_component_slide('severity_chart', {
            'chart_image': data['severity_chart_b64'],
            'title': t['title_severity_chart'],
        })

        # Findings list table (paginated, after severity chart)
        fl_cm = mappings_by_type.get('findings_list')
        if fl_cm and data['findings']:
            fl_w_px, fl_h_px = 1280, 720
            fl_mappings = list(fl_cm.placeholder_mappings.filter(enabled=True))
            for m in fl_mappings:
                if m.data_field == 'findings_list_image' or m.placeholder_type in ('PICTURE', 'CHART', 'OBJECT'):
                    for ph in fl_cm.slide_layout.placeholders_json or []:
                        if ph['idx'] == m.placeholder_idx:
                            fl_w_px = int(ph.get('width', 0) / 914400 * 150) or 1280
                            fl_h_px = int(ph.get('height', 0) / 914400 * 150) or 720
                            break
                    break

            fl_images = _generate_findings_list_images(
                data['findings'], fl_w_px, fl_h_px, lang=lang,
            )
            total_fl = len(fl_images)
            for fl_idx, fl_b64 in enumerate(fl_images):
                title = t['title_findings_list']
                if total_fl > 1:
                    title = f'{title} ({fl_idx + 1}/{total_fl})'
                _add_component_slide('findings_list', {
                    'findings_list_image': fl_b64,
                    'title': title,
                })

        # Section: Timeline
        sections.start_section(t['section_timeline'])

        # Timeline
        timeline_cm = mappings_by_type.get('timeline')
        if timeline_cm and data['findings']:
            # Find the PICTURE placeholder to get image dimensions
            tl_mappings = list(timeline_cm.placeholder_mappings.filter(enabled=True))
            img_w_px, img_h_px = 1280, 720  # sensible defaults
            for m in tl_mappings:
                if m.data_field == 'timeline_image' or m.placeholder_type in ('PICTURE', 'CHART', 'OBJECT'):
                    # Get dimensions from layout placeholders_json (EMUs)
                    for ph in timeline_cm.slide_layout.placeholders_json or []:
                        if ph['idx'] == m.placeholder_idx:
                            # Convert EMUs to pixels (1 inch = 914400 EMUs, 150 DPI)
                            img_w_px = int(ph.get('width', 0) / 914400 * 150) or 1280
                            img_h_px = int(ph.get('height', 0) / 914400 * 150) or 720
                            break
                    break

            _add_component_slide('timeline_cover', {
                'title': t['title_timeline'],
            })

            has_blue = data.get('has_detections', False)
            timeline_images = _generate_timeline_images(
                data['findings'], has_blue, img_w_px, img_h_px, lang=lang,
            )
            total_tl = len(timeline_images)
            for tl_idx, tl_b64 in enumerate(timeline_images):
                _add_component_slide('timeline', {
                    'timeline_image': tl_b64,
                    'title': t['title_timeline_page'].format(
                        index=tl_idx + 1, total=total_tl,
                    ),
                })

        # Section: Storytelling
        sections.start_section(t['section_storytelling'])

        # Findings Cover
        _add_component_slide('findings_cover', {
            'title': t['title_findings'],
        })

        # Attack Chain (after findings cover). Redrawn at the size of the
        # placeholder it lands in: the copy built for the PDF is laid out to
        # the tree's own proportions, and a deep chain scaled into a wide slide
        # leaves most of the width empty.
        attack_chain_b64 = data.get('attack_chain_b64', '')
        ac_px = _placeholder_px(mappings_by_type.get('attack_chain'), 'chart_image')
        if ac_px and data.get('activities'):
            from secmatrix.services.report_generator import _generate_attack_chain_chart
            try:
                attack_chain_b64 = _generate_attack_chain_chart(
                    data['activities'], data['pentest_name'], lang, canvas_px=ac_px,
                ) or attack_chain_b64
            except Exception as e:
                logger.warning(f'Could not redraw attack chain for the slide: {e}')
        if not attack_chain_b64:
            logger.warning('Attack chain chart is empty — skipping slide')
        _add_component_slide('attack_chain', {
            'chart_image': attack_chain_b64,
            'title': t['title_attack_chain'],
        })

        # Get finding header image placeholder width
        fh_ph_width = 0
        finding_cm = mappings_by_type.get('finding')
        if finding_cm:
            for m in finding_cm.placeholder_mappings.filter(enabled=True):
                if m.data_field == 'finding_header_image' or m.placeholder_type in ('PICTURE', 'CHART', 'OBJECT'):
                    for ph in finding_cm.slide_layout.placeholders_json or []:
                        if ph['idx'] == m.placeholder_idx:
                            fh_ph_width = ph.get('width', 0)
                            break
                    break

        # Findings + Evidences (evidence slides follow each finding)
        for finding in data['findings']:
            # Generate finding header image on-the-fly
            finding['finding_header_image'] = _generate_finding_header_image(
                finding, ph_width_emu=fh_ph_width, lang=lang,
            )
            _add_component_slide('finding', finding)

            # Caveat slide (only for findings with status 'caveat')
            if finding.get('status') == 'caveat' and finding.get('caveat_description'):
                _add_component_slide('caveat', {
                    'caveat_description': finding.get('caveat_description', ''),
                    'finding_name': finding.get('name', ''),
                    'finding_status': finding.get('status_display', ''),
                    'title': t['title_caveat'],
                })

            for ev in finding.get('evidences', []):
                ev_base = {
                    'evidence_name': ev.get('name', ''),
                    'figure_number': t['figure'].format(
                        number=ev.get('figure_num', ''),
                    ),
                    'finding_name': finding.get('name', ''),
                    'finding_status': finding.get('status_display', ''),
                }
                ft = ev.get('file_type', '')
                if ft == 'body_text':
                    continue  # body_text evidences are not shown in PPTX
                elif ft == 'image':
                    ev_base['evidence_image'] = ev.get('base64', '')
                    _add_component_slide('evidence', ev_base)
                elif ft in ('source_code', 'text'):
                    ev_base['evidence_text_content'] = ev.get('text_content', '')
                    _add_component_slide('evidence_text', ev_base)
                elif ft == 'note':
                    ev_base['evidence_text_content'] = ev.get('text_content', '')
                    _add_component_slide('evidence_note', ev_base)
                else:
                    ev_base['evidence_image'] = ev.get('base64', '')
                    _add_component_slide('evidence', ev_base)

            # Recommendation slide (after evidences)
            if finding.get('recommendation'):
                _add_component_slide('recommendation', {
                    'recommendation': finding.get('recommendation', ''),
                    'finding_name': finding.get('name', ''),
                    'finding_status': finding.get('status_display', ''),
                    'title': t['title_recommendations'],
                })

        # Section: Retest
        sections.start_section(t['section_retest'])

        # Retest Cover + Retest
        if data['has_retest']:
            _add_component_slide('retest_cover', {
                'title': t['title_retest'],
            })

        if data['has_retest']:
            rs = data['retest_summary']
            _add_component_slide('retest_summary', {
                'retest_name': rs.get('name', ''),
                'total': rs.get('total', 0),
                'mitigated': rs.get('mitigated', 0),
                'not_fixed': rs.get('not_fixed', 0),
                'not_reproducible': rs.get('not_reproducible', 0),
                'pending': rs.get('pending', 0),
                'title': t['title_retest_summary'],
            })

            for finding in data['findings']:
                if finding.get('retest_status'):
                    _add_component_slide('retest_finding', {
                        'name': finding['name'],
                        'risk_display': finding['risk_display'],
                        'retest_status_display': finding.get('retest_status_display', ''),
                        'retest_observations': finding.get('retest_observations', ''),
                        'title': t['title_retest_finding'].format(
                            name=finding['name'],
                        ),
                    })

        # Section: Considerations
        sections.start_section(t['section_considerations'])

        # Observations (paginated)
        _add_paginated_text_slides(
            'observations', 'observations', data.get('observations_raw', ''),
            title_value=t['title_observations'],
        )

        # Final Considerations (paginated)
        _add_paginated_text_slides(
            'final_considerations', 'final_considerations',
            data.get('final_considerations_raw', ''),
            title_value=t['title_final_considerations'],
        )

        # Section: Closing
        sections.start_section(t['section_closing'])

        # End slide
        _add_component_slide('end', cover_data)

        # Save the generated PPTX
        output = io.BytesIO()
        prs.save(output)
        output.seek(0)

        pentest = report.pentest
        company = pentest.company
        epoch = int(datetime.now().timestamp())
        filename = (
            f'report_{company.name}_{pentest.name}_{report.version}_{epoch}'
            .replace(' ', '_')
            .replace('/', '-')
            + '.pptx'
        )
        filepath = f'reports/{company.id}/{filename}'
        report.file.save(filepath, ContentFile(output.read()), save=False)
        report.status = 'completed'
        report.save()

        logger.info(f'PPTX report generated successfully: {report.id}')
        return report

    except Exception as e:
        logger.exception(f'Failed to generate PPTX report {report.id}: {e}')
        report.status = 'failed'
        report.error_message = str(e)
        report.save()
        raise
