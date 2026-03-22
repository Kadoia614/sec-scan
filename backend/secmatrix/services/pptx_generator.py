"""Generate PPTX reports using a template + placeholder mappings + report data."""
import base64
import io
import logging
from datetime import datetime

from pptx import Presentation
from pptx.util import Inches, Pt, Emu

from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)


# Data fields available for each component type
COMPONENT_DATA_FIELDS = {
    'cover': [
        'pentest_name', 'company_name', 'classification',
        'classification_display', 'version', 'report_date',
        'consultant_company', 'pentest_type_display',
    ],
    'summary': [
        'overview', 'title',
    ],
    'scope': [
        'scope', 'title', 'start_date', 'end_date',
    ],
    'methodology': [
        'methodology', 'title',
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
    'finding': [
        'finding_header_image', 'name', 'risk', 'risk_display', 'status_display',
        'description', 'recommendation', 'affected_resources',
        'framework_ref_label', 'framework_ref_value',
        'technique_name', 'technique_id',
        'owasp_item_name', 'owasp_item_id',
        'caveat_description',
    ],
    'evidence': [
        'evidence_image', 'evidence_name', 'figure_number',
        'finding_name', 'finding_status',
    ],
    'evidence_text': [
        'evidence_text_content', 'evidence_name', 'figure_number',
        'finding_name', 'finding_status',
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
    'detection_tool_efficacy': [
        'tool_efficacy_image', 'title',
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
}


# Order in which components are generated in the PPTX
COMPONENT_GENERATION_ORDER = [
    'cover', 'summary', 'scope', 'methodology',
    'stakeholders',
    'severity_chart', 'attack_chain',
    'execution_stats',
    'detection_summary', 'detection_times', 'detection_chart', 'detection_tool_efficacy',
    'timeline_cover', 'timeline',
    'findings_cover', 'finding', 'evidence', 'evidence_text', 'evidence_note',
    'retest_cover', 'retest_summary', 'retest_finding',
    'observations', 'final_considerations',
]


def get_component_data_fields(component_type):
    """Return the list of available data fields for a component type."""
    return COMPONENT_DATA_FIELDS.get(component_type, [])


def _generate_timeline_images(findings, has_blue_team, img_width_px, img_height_px):
    """Generate paginated timeline images matching the HTML panel layout.

    Returns a list of base64-encoded PNG strings, each fitting within
    the given pixel dimensions.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch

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
    risk_labels = {
        'critical': 'Critico', 'high': 'Alto', 'medium': 'Medio',
        'low': 'Baixo', 'info': 'Info',
    }
    status_labels = {
        'running': 'Em execucao', 'success': 'Sucesso',
        'failure': 'Sem sucesso', 'caveat': 'Com ressalvas',
    }
    det_status_labels = {
        'blocked': 'Bloqueado', 'partial_block': 'Bloqueio parcial',
        'detected': 'Detectado', 'partial_detect': 'Deteccao parcial',
        'not_detected': 'Nao detectado', 'not_applicable': 'N/A',
        'not_integrated': 'Nao integrado',
    }
    det_status_colors = {
        'blocked': '#10b981', 'partial_block': '#eab308',
        'detected': '#3b82f6', 'partial_detect': '#f97316',
        'not_detected': '#ef4444', 'not_applicable': '#9ca3af',
        'not_integrated': '#6b7280',
    }
    response_labels = {
        'no_incident': 'Sem incidente', 'responding': 'Respondendo',
        'contained': 'Contido', 'eradicated': 'Erradicado',
        'recovered': 'Recuperado', 'closed': 'Encerrado',
    }

    def _fmt_dt(dt):
        if not dt:
            return ''
        if hasattr(dt, 'strftime'):
            return dt.strftime('%d/%m/%Y %H:%M')
        return str(dt)

    def _elapsed(from_dt, to_str):
        if not from_dt or not to_str:
            return None
        try:
            from datetime import datetime as _dt
            if not hasattr(from_dt, 'timestamp'):
                return None
            start = from_dt
            end = _dt.strptime(to_str, '%d/%m/%Y %H:%M')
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

    def trunc(s, mx=42):
        return (s[:mx - 1] + '...') if s and len(s) > mx else (s or '')

    def _svg_to_axes(coords, cx, cy, s):
        """Convert SVG coords (0-24 viewBox) to axes coords centered at cx,cy."""
        return [(cx + (x - 12) * s / 12, cy + (y - 12) * s / 12) for x, y in coords]

    def _draw_sword_icon(ax, cx, cy, r):
        """Draw lucide sword icon inside a circle.

        SVG source (24x24 viewBox):
        polyline: 14.5,17.5 3,6 3,3 6,3 17.5,14.5
        line: 13,19 -> 19,13
        line: 16,16 -> 20,20
        line: 19,21 -> 21,19
        """
        c = Circle((cx, cy), r, fc='#fef2f2', ec='#fca5a5', lw=1.5, zorder=10)
        ax.add_patch(c)
        s = r * 0.75
        color = '#ef4444'
        lw = 1.5

        # polyline: blade + guard
        pts = _svg_to_axes(
            [(14.5, 17.5), (3, 6), (3, 3), (6, 3), (17.5, 14.5)], cx, cy, s,
        )
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=color, lw=lw, solid_capstyle='round', zorder=11)

        # line: cross guard
        for p1, p2 in [((13, 19), (19, 13)), ((16, 16), (20, 20)), ((19, 21), (21, 19))]:
            pts = _svg_to_axes([p1, p2], cx, cy, s)
            xs, ys = zip(*pts)
            ax.plot(xs, ys, color=color, lw=lw, solid_capstyle='round', zorder=11)

    def _draw_shield_icon(ax, cx, cy, r):
        """Draw lucide shield icon inside a circle.

        SVG source (24x24 viewBox):
        path: M20,13 c0,5 -3.5,7.5 -7.66,8.95 ... C7.5,20.5 4,18 4,13 V6
              a1,1 ... c2,0 4.5,-1.2 6.24,-2.72 ... C14.51,3.81 17,5 19,5 a1,1 ... z
        Approximated as polygon from key points.
        """
        c = Circle((cx, cy), r, fc='#eff6ff', ec='#93c5fd', lw=1.5, zorder=10)
        ax.add_patch(c)
        s = r * 0.75
        color = '#3b82f6'
        lw = 1.5

        # Approximate shield path as polygon (key points from SVG)
        from matplotlib.patches import Polygon

        shield_pts = [
            (12, 2.3),    # top center
            (14.5, 3.8),  # top right curve
            (17, 5),      # right shoulder
            (19, 5),      # far right
            (20, 6),      # right edge top
            (20, 13),     # right edge mid
            (18, 17),     # right lower
            (15, 19.5),   # right bottom curve
            (12, 22),     # bottom point
            (9, 19.5),    # left bottom curve
            (6, 17),      # left lower
            (4, 13),      # left edge mid
            (4, 6),       # left edge top
            (5, 5),       # far left
            (7, 5),       # left shoulder
            (9.5, 3.8),   # top left curve
        ]
        pts = _svg_to_axes(shield_pts, cx, cy, s)
        shield = Polygon(pts, closed=True, fc='none', ec=color, lw=lw, zorder=11)
        ax.add_patch(shield)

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
                facecolor='#fef2f2', edgecolor='#fecaca', linewidth=0.8,
            )
            ax.add_patch(box)

            # Row 1: PASSO N + risk badge
            y1 = yt + 0.22
            ax.text(rx + 0.15, y1, f'PASSO {gi + 1}',
                    fontsize=8, color='#ef4444', fontweight='bold')
            ax.text(rx + 1.3, y1, risk_labels.get(risk, ''),
                    fontsize=7, color=rc, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.12', fc='white', ec=rc, lw=0.7))

            # Row 2: Activity name
            y2 = yt + 0.52
            ax.text(rx + 0.15, y2, trunc(finding.get('name', ''), 38),
                    fontsize=10, color='#111827', fontweight='bold')

            # Row 3: Framework ref
            y3 = yt + 0.80
            fw = finding.get('framework_ref_value', '')
            if fw:
                ax.text(rx + 0.15, y3, trunc(fw, 42),
                        fontsize=7.5, color='#6b7280')

            # Row 4: Status + date
            y4 = yt + 1.05
            st = status_labels.get(finding.get('status', ''), '')
            dt = _fmt_dt(finding.get('start_datetime'))
            line = st
            if dt:
                line += f'   {dt}'
            ax.text(rx + 0.15, y4, line, fontsize=7.5, color='#9ca3af')

            # --- CENTER ICONS ---
            _draw_sword_icon(ax, cx, yc - 0.22, 0.18)

            # --- BLUE TEAM CARD (right) ---
            if has_blue_team:
                bx = cx + CENTER_W / 2
                has_det = finding.get('has_detection', False)
                ds_tool = finding.get('detection_status_tool', '')
                ds_siem = finding.get('detection_status_siem', '')
                # Same rule as frontend: fully not_detected = no detection
                _not_det = ('not_detected', '', None, 'Não detectado', 'Nao detectado')
                is_fully_not_detected = (
                    has_det
                    and ds_tool in _not_det
                    and ds_siem in _not_det
                )
                effective_det = has_det and not is_fully_not_detected
                ds_raw = ds_tool or ds_siem

                _draw_shield_icon(ax, cx, yc + 0.22, 0.18)

                if effective_det and ds_raw:
                    dc = det_status_colors.get(ds_raw, '#9ca3af')
                    dl = det_status_labels.get(ds_raw, ds_raw or '')

                    box_b = FancyBboxPatch(
                        (bx, yt), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#eff6ff', edgecolor='#bfdbfe', linewidth=0.8,
                    )
                    ax.add_patch(box_b)

                    # Row 1: DETECCAO header
                    ax.text(bx + 0.15, y1, 'DETECCAO',
                            fontsize=8, color='#3b82f6', fontweight='bold')

                    # Row 2: Status
                    ax.text(bx + 0.15, y2, dl,
                            fontsize=10, color=dc, fontweight='bold')

                    # Row 3: Tool | SIEM
                    ts = finding.get('detection_status_tool', '')
                    ss = finding.get('detection_status_siem', '')
                    parts = []
                    if ts:
                        parts.append(f'Ferramenta: {det_status_labels.get(ts, ts)}')
                    if ss:
                        parts.append(f'SIEM: {det_status_labels.get(ss, ss)}')
                    if parts:
                        ax.text(bx + 0.15, y3, trunc(' | '.join(parts), 42),
                                fontsize=7.5, color='#4b5563')

                    # Row 4: Response + timing on same line
                    r4_parts = []
                    resp = finding.get('response_status')
                    if resp and resp != 'no_incident':
                        r4_parts.append(response_labels.get(resp, resp))

                    start_dt = finding.get('start_datetime')
                    det_at = finding.get('detection_tool_detected_at') or finding.get('detection_siem_detected_at')
                    el_det = _elapsed(start_dt, det_at)
                    if el_det:
                        r4_parts.append(f'Det: {el_det}')
                    cont_at = finding.get('detection_tool_contained_at') or finding.get('detection_siem_contained_at')
                    el_cont = _elapsed(start_dt, cont_at)
                    if el_cont:
                        r4_parts.append(f'Cont: {el_cont}')
                    resp_at = finding.get('response_started_at')
                    el_resp = _elapsed(start_dt, resp_at)
                    if el_resp:
                        r4_parts.append(f'Resp: {el_resp}')

                    if r4_parts:
                        ax.text(bx + 0.15, y4, trunc('  |  '.join(r4_parts), 48),
                                fontsize=7, color='#9ca3af')

                else:
                    # No detection card
                    box_b = FancyBboxPatch(
                        (bx, yt), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#f9fafb', edgecolor='#e5e7eb',
                        linewidth=0.8, linestyle='dashed',
                    )
                    ax.add_patch(box_b)
                    ax.text(bx + CARD_W / 2, yc, 'Sem registro de deteccao',
                            fontsize=8, color='#d1d5db',
                            ha='center', va='center', style='italic')

        plt.tight_layout(pad=0.15)
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=DPI, bbox_inches='tight', transparent=True)
        plt.close(fig)
        buf.seek(0)
        images_b64.append(base64.b64encode(buf.read()).decode('utf-8'))

    return images_b64


def _generate_finding_header_image(finding):
    """Generate a header table image for a finding, similar to the HTML report table.

    Shows: Severidade, Recursos Afetados, Status, Framework ref, Reteste status.
    Returns a base64 PNG string.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    retest_colors = {
        'mitigated': '#10b981', 'not_fixed': '#ef4444',
        'not_reproducible': '#f97316', 'pending': '#eab308',
    }

    rows = [
        ('Severidade', finding.get('risk_display', ''), risk_colors.get(finding.get('risk'), '#666')),
        ('Recursos Afetados', finding.get('affected_resources', ''), '#374151'),
        ('Status', finding.get('status_display', ''), finding.get('status_color', '#666')),
    ]
    if finding.get('framework_ref_label'):
        rows.append((
            finding['framework_ref_label'],
            finding.get('framework_ref_value', ''),
            '#374151',
        ))
    if finding.get('start_datetime'):
        dt = finding['start_datetime']
        dt_str = dt.strftime('%d/%m/%Y %H:%M') if hasattr(dt, 'strftime') else str(dt)
        rows.append(('Data de Execução', dt_str, '#374151'))
    if finding.get('retest_status'):
        rows.append((
            'Status do Reteste',
            finding.get('retest_status_display', ''),
            retest_colors.get(finding.get('retest_status'), '#666'),
        ))

    n_rows = len(rows)
    row_h = 0.45
    fig_w = 8.0
    fig_h = n_rows * row_h + 0.2

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(n_rows * row_h, 0)
    ax.axis('off')
    fig.patch.set_alpha(0)
    ax.set_facecolor('none')

    label_w = 2.2

    for i, (label, value, color) in enumerate(rows):
        y = i * row_h
        bg_color = '#f9fafb' if i % 2 == 0 else '#ffffff'

        # Row background
        ax.fill_between(
            [0, fig_w], y, y + row_h,
            color=bg_color, zorder=0,
        )
        # Border
        ax.plot([0, fig_w], [y, y], color='#e5e7eb', linewidth=0.5)

        # Label
        ax.text(
            0.3, y + row_h / 2, label,
            fontsize=8, fontweight='bold', color='#374151',
            va='center',
        )

        # Value
        ax.text(
            label_w + 0.3, y + row_h / 2, str(value) if value else '—',
            fontsize=8, fontweight='600', color=color,
            va='center',
        )

    # Bottom border
    ax.plot([0, fig_w], [n_rows * row_h, n_rows * row_h], color='#e5e7eb', linewidth=0.5)

    plt.tight_layout(pad=0.1)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_tool_efficacy_image(tool_heatmap_rows):
    """Generate the tool efficacy heatmap table as a PNG image.

    Columns: Ferramenta | Bloqueado | Bloq. parcial | Detectado | Detect. parcial | Não detectado | Score
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not tool_heatmap_rows:
        return ''

    status_cols = [
        ('blocked', 'Bloqueado', '#10b981'),
        ('partial_block', 'Bloq. parcial', '#eab308'),
        ('detected', 'Detectado', '#3b82f6'),
        ('partial_detect', 'Detect. parcial', '#f97316'),
        ('not_detected', 'Não detectado', '#ef4444'),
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
    ax.text(col_tool_x, header_h / 2, 'Ferramenta',
            fontsize=8, color='white', fontweight='bold', va='center')
    for i, (_, label, _) in enumerate(status_cols):
        ax.text(col_starts[i] + col_w / 2, header_h / 2, label,
                fontsize=7, color='white', fontweight='bold',
                va='center', ha='center')
    ax.text(col_score_x + 0.4, header_h / 2, 'Score',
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
    ax.text(0.15, y_bottom + 0.15,
            'Score de 0 a 5 — Bloqueado=1.0 | Bloq. parcial=0.7 | Detectado=0.5 | Detect. parcial=0.3 | Não detectado=0',
            fontsize=6, color='#9ca3af')

    plt.tight_layout(pad=0.1)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _set_placeholder_text(slide, ph_idx, text):
    """Set text in a placeholder by index, preserving formatting."""
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            # Clear existing text but keep formatting
            if ph.has_text_frame:
                for paragraph in ph.text_frame.paragraphs:
                    for run in paragraph.runs:
                        run.text = ''
                if ph.text_frame.paragraphs:
                    if ph.text_frame.paragraphs[0].runs:
                        ph.text_frame.paragraphs[0].runs[0].text = str(text or '')
                    else:
                        ph.text_frame.paragraphs[0].text = str(text or '')
            return True
    return False


def _fit_image_to_placeholder(image_b64, ph_width, ph_height):
    """Resize image to fit placeholder aspect ratio with white padding.

    This prevents insert_picture from cropping the image.
    Returns a new base64 PNG string.
    """
    try:
        from PIL import Image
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
    offset_y = (canvas_h - src_h) // 2
    canvas.paste(src, (offset_x, offset_y), src)

    buf = io.BytesIO()
    canvas.save(buf, format='PNG')
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _set_placeholder_image(slide, ph_idx, image_b64):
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
                    image_b64, ph.width, ph.height,
                )
                image_data = base64.b64decode(fitted_b64)
                image_stream = io.BytesIO(image_data)

                # Try insert_picture first (works for PICTURE placeholders)
                try:
                    ph.insert_picture(image_stream)
                    return True
                except (AttributeError, TypeError):
                    pass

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
    """Remove HTML tags and convert to plain text."""
    import re
    if not text:
        return ''
    text = str(text)
    # Replace <br>, <br/>, </p>, </li> with newlines
    text = re.sub(r'<br\s*/?>|</p>|</li>', '\n', text)
    # Remove all remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode common HTML entities
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')
    # Collapse multiple blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _fill_slide_placeholders(slide, mappings, data):
    """Fill all mapped placeholders in a slide with data."""
    image_fields = {'chart_image', 'evidence_image', 'timeline_image', 'finding_header_image', 'tool_efficacy_image'}

    for mapping in mappings:
        if not mapping.data_field:
            continue

        value = _get_field_value(data, mapping.data_field)

        # Use image insertion for image data fields or PICTURE placeholders
        if mapping.data_field in image_fields or mapping.placeholder_type == 'PICTURE':
            _set_placeholder_image(slide, mapping.placeholder_idx, value)
        else:
            _set_placeholder_text(slide, mapping.placeholder_idx, _strip_html(value))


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
        template = report.pptx_template
        if not template or not template.parsed:
            raise ValueError('Template PPTX não encontrado ou não foi processado.')

        # Collect report data
        data = collect_report_data(report)

        # Open the template PPTX — keep existing slides as-is
        template.file.open('rb')
        prs = Presentation(template.file)
        template.file.close()

        # Get all mapped layouts ordered by component type priority
        component_order = COMPONENT_GENERATION_ORDER

        # Load component mappings (component_type → layout + placeholders)
        component_mappings = PptxComponentMapping.objects.filter(
            template=template, enabled=True,
        ).select_related('slide_layout').prefetch_related('placeholder_mappings')

        mappings_by_type = {}
        for cm in component_mappings:
            mappings_by_type[cm.component_type] = cm

        # Build the slide layout map from template
        template_layouts = {}
        for master in prs.slide_masters:
            for sl_layout in master.slide_layouts:
                template_layouts[sl_layout.name] = sl_layout

        def _get_pptx_layout(db_layout):
            """Find the python-pptx layout object matching the DB layout."""
            return template_layouts.get(db_layout.layout_name)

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

        # --- Generate slides in order ---

        # Cover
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

        # Summary / Overview
        _add_component_slide('summary', {
            'overview': data.get('overview_raw', ''),
            'title': 'Visão Geral',
        })

        # Scope
        _add_component_slide('scope', {
            'scope': data.get('scope_raw', ''),
            'title': 'Escopo',
            'start_date': data['start_date'],
            'end_date': data['end_date'],
        })

        # Methodology
        _add_component_slide('methodology', {
            'methodology': data.get('methodology_raw', ''),
            'title': 'Metodologia',
        })

        # Stakeholders
        if data['stakeholders'] and 'stakeholders' in mappings_by_type:
            stakeholder_names = ', '.join(
                s['name'] for s in data['stakeholders']
            )
            stakeholder_companies = ', '.join(
                s['company'] for s in data['stakeholders']
            )
            stakeholder_contacts = ', '.join(
                s['contact'] for s in data['stakeholders']
            )
            _add_component_slide('stakeholders', {
                'stakeholder_name': stakeholder_names,
                'stakeholder_company': stakeholder_companies,
                'stakeholder_contact': stakeholder_contacts,
                'title': 'Partes Interessadas',
            })

        # Severity Chart
        _add_component_slide('severity_chart', {
            'chart_image': data['severity_chart_b64'],
            'title': 'Distribuição de Severidade',
        })

        # Attack Chain
        _add_component_slide('attack_chain', {
            'chart_image': data['attack_chain_b64'],
            'title': 'Cadeia de Ataque',
        })

        # Execution Stats
        findings_list = data['findings']
        total_scenarios = len(findings_list)
        if total_scenarios > 0:
            red_success = sum(1 for f in findings_list if f.get('status') == 'success')
            red_failure = sum(1 for f in findings_list if f.get('status') == 'failure')
            detected = sum(1 for f in findings_list if f.get('has_detection'))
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
                'title': 'Resumo de Execução',
            })

        # Detection (before findings)
        if data['has_detections'] and data.get('detection_data'):
            det = data['detection_data']
            _add_component_slide('detection_summary', {
                'detection_coverage': det.get('detection_coverage', ''),
                'mttd_formatted': det.get('mttd_formatted', ''),
                'mttr_formatted': det.get('mttr_formatted', ''),
                'simulation_efficiency': det.get('simulation_efficiency', ''),
                'fully_handled': det.get('fully_handled', 0),
                'title': 'Resumo de Detecção',
            })

            _add_component_slide('detection_times', {
                'mttd_formatted': det.get('mttd_formatted', ''),
                'mttd_tool_formatted': det.get('mttd_tool_formatted', ''),
                'mttd_siem_formatted': det.get('mttd_siem_formatted', ''),
                'mttd_delta': det.get('mttd_delta', ''),
                'mttc_tool_formatted': det.get('mttc_tool_formatted', ''),
                'mttc_siem_formatted': det.get('mttc_siem_formatted', ''),
                'mttr_formatted': det.get('mttr_formatted', ''),
                'title': 'Tempos de Detecção',
            })

            _add_component_slide('detection_chart', {
                'chart_image': det.get('donuts_b64', ''),
                'title': 'Detecção Consolidada',
            })

            # Tool efficacy heatmap
            heatmap_rows = det.get('tool_heatmap_rows', [])
            if heatmap_rows:
                efficacy_b64 = _generate_tool_efficacy_image(heatmap_rows)
                if efficacy_b64:
                    _add_component_slide('detection_tool_efficacy', {
                        'tool_efficacy_image': efficacy_b64,
                        'title': 'Eficácia por Ferramenta de Detecção',
                    })

        # Timeline
        timeline_cm = mappings_by_type.get('timeline')
        if timeline_cm and data['findings']:
            # Find the PICTURE placeholder to get image dimensions
            tl_mappings = list(timeline_cm.placeholder_mappings.filter(enabled=True))
            img_w_px, img_h_px = 1280, 720  # sensible defaults
            for m in tl_mappings:
                if m.data_field == 'timeline_image' or m.placeholder_type == 'PICTURE':
                    # Get dimensions from layout placeholders_json (EMUs)
                    for ph in timeline_cm.slide_layout.placeholders_json or []:
                        if ph['idx'] == m.placeholder_idx:
                            # Convert EMUs to pixels (1 inch = 914400 EMUs, 150 DPI)
                            img_w_px = int(ph.get('width', 0) / 914400 * 150) or 1280
                            img_h_px = int(ph.get('height', 0) / 914400 * 150) or 720
                            break
                    break

            _add_component_slide('timeline_cover', {
                'title': 'Timeline',
            })

            has_blue = data.get('has_detections', False)
            timeline_images = _generate_timeline_images(
                data['findings'], has_blue, img_w_px, img_h_px,
            )
            total_tl = len(timeline_images)
            for tl_idx, tl_b64 in enumerate(timeline_images):
                _add_component_slide('timeline', {
                    'timeline_image': tl_b64,
                    'title': f'Timeline {tl_idx + 1} de {total_tl}',
                })

        # Findings Cover
        _add_component_slide('findings_cover', {
            'title': 'Achados',
        })

        # Findings + Evidences (evidence slides follow each finding)
        for finding in data['findings']:
            # Generate finding header image on-the-fly
            finding['finding_header_image'] = _generate_finding_header_image(finding)
            _add_component_slide('finding', finding)

            for ev in finding.get('evidences', []):
                ev_base = {
                    'evidence_name': ev.get('name', ''),
                    'figure_number': f'Figura {ev.get("figure_num", "")}',
                    'finding_name': finding.get('name', ''),
                    'finding_status': finding.get('status_display', ''),
                }
                ft = ev.get('file_type', '')
                if ft == 'image':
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

        # Retest Cover + Retest
        if data['has_retest']:
            _add_component_slide('retest_cover', {
                'title': 'Reteste',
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
                'title': 'Resumo do Reteste',
            })

            for finding in data['findings']:
                if finding.get('retest_status'):
                    _add_component_slide('retest_finding', {
                        'name': finding['name'],
                        'risk_display': finding['risk_display'],
                        'retest_status_display': finding.get('retest_status_display', ''),
                        'retest_observations': finding.get('retest_observations', ''),
                        'title': f'Reteste: {finding["name"]}',
                    })

        # Observations
        _add_component_slide('observations', {
            'observations': data.get('observations_raw', ''),
            'title': 'Observações',
        })

        # Final Considerations
        _add_component_slide('final_considerations', {
            'final_considerations': data.get('final_considerations_raw', ''),
            'title': 'Considerações Finais',
        })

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
