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


def get_component_data_fields(component_type):
    """Return the list of available data fields for a component type."""
    return COMPONENT_DATA_FIELDS.get(component_type, [])


def _generate_timeline_images(findings, has_blue_team, img_width_px, img_height_px):
    """Generate paginated timeline images matching the HTML panel layout.

    Returns a list of base64-encoded PNG strings, each fitting within
    the given pixel dimensions.

    The layout mirrors the frontend Timeline.js:
    - Central vertical line
    - Red Team cards on the left (activity info)
    - Blue Team cards on the right (detection info, if available)
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    if not findings:
        return []

    # Sort by start_datetime (same as frontend)
    sorted_findings = sorted(
        findings,
        key=lambda f: f.get('start_datetime') or datetime.max,
    )

    # Layout constants (in data-coord units)
    CARD_W = 4.0         # card width
    CARD_H = 1.2         # card height per entry
    V_GAP = 0.4          # vertical gap between entries
    CENTER_GAP = 0.6     # gap for central line
    ENTRY_H = CARD_H + V_GAP

    # Figure dimensions in inches (use image pixel size at 150 DPI)
    DPI = 150
    fig_w = img_width_px / DPI
    fig_h = img_height_px / DPI

    # How many entries fit per page
    usable_h = fig_h - 0.6  # margin top/bottom
    entries_per_page = max(int(usable_h / ENTRY_H), 1)

    # Paginate
    pages = []
    for i in range(0, len(sorted_findings), entries_per_page):
        pages.append(sorted_findings[i:i + entries_per_page])

    total_pages = len(pages)

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    risk_labels = {
        'critical': 'Crítico', 'high': 'Alto', 'medium': 'Médio',
        'low': 'Baixo', 'info': 'Info',
    }
    status_labels = {
        'running': 'Em execução', 'success': 'Sucesso',
        'failure': 'Sem sucesso', 'caveat': 'Com ressalvas',
    }
    det_status_labels = {
        'blocked': 'Bloqueado', 'partial_block': 'Bloqueio parcial',
        'detected': 'Detectado', 'partial_detect': 'Detecção parcial',
        'not_detected': 'Não detectado', 'not_applicable': 'N/A',
        'not_integrated': 'Não integrado',
    }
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
            return dt.strftime('%d/%m/%Y %H:%M')
        return str(dt)

    def truncate(s, mx=35):
        return (s[:mx - 1] + '…') if s and len(s) > mx else (s or '')

    images_b64 = []

    for page_idx, page_entries in enumerate(pages):
        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        total_data_w = CARD_W * 2 + CENTER_GAP
        ax.set_xlim(-0.3, total_data_w + 0.3)
        ax.set_ylim(len(page_entries) * ENTRY_H + 0.2, -0.3)
        ax.set_aspect('auto')
        ax.axis('off')
        fig.patch.set_facecolor('#ffffff')
        ax.set_facecolor('#ffffff')

        center_x = total_data_w / 2

        # Central vertical line
        ax.plot(
            [center_x, center_x],
            [-0.1, len(page_entries) * ENTRY_H],
            color='#d1d5db', linewidth=2, zorder=0,
        )

        for idx, finding in enumerate(page_entries):
            global_idx = page_idx * entries_per_page + idx
            y_top = idx * ENTRY_H

            # --- Red Team card (left) ---
            red_x = center_x - CENTER_GAP / 2 - CARD_W
            risk = finding.get('risk', 'info')
            r_color = risk_colors.get(risk, '#999')

            box = FancyBboxPatch(
                (red_x, y_top), CARD_W, CARD_H,
                boxstyle='round,pad=0.06',
                facecolor='#fef2f2', edgecolor='#fca5a5', linewidth=0.8,
            )
            ax.add_patch(box)

            # Risk accent bar
            ax.plot(
                [red_x + 0.05, red_x + CARD_W - 0.05],
                [y_top, y_top],
                color=r_color, linewidth=3, solid_capstyle='round',
            )

            # Step label + risk badge
            step_text = f'Passo {global_idx + 1}'
            risk_text = risk_labels.get(risk, '')
            ax.text(
                red_x + 0.15, y_top + 0.2,
                f'{step_text}  •  {risk_text}',
                fontsize=5.5, color=r_color, fontweight='bold',
            )

            # Activity name
            ax.text(
                red_x + 0.15, y_top + 0.45,
                truncate(finding.get('name', ''), 40),
                fontsize=7, color='#1f2937', fontweight='600',
            )

            # Framework ref
            fw_text = finding.get('framework_ref_value', '')
            if fw_text:
                ax.text(
                    red_x + 0.15, y_top + 0.68,
                    truncate(fw_text, 45),
                    fontsize=5, color='#6b7280',
                )

            # Status + datetime
            status_text = status_labels.get(finding.get('status', ''), '')
            dt_text = _fmt_dt(finding.get('start_datetime'))
            bottom_text = status_text
            if dt_text:
                bottom_text += f'  |  {dt_text}'
            ax.text(
                red_x + 0.15, y_top + 0.88,
                bottom_text,
                fontsize=5, color='#9ca3af',
            )

            # --- Center icon (red dot) ---
            ax.plot(
                center_x, y_top + CARD_H / 2,
                'o', color='#ef4444', markersize=8,
                markeredgecolor='#fca5a5', markeredgewidth=1.5, zorder=5,
            )

            # --- Blue Team card (right) ---
            if has_blue_team:
                blue_x = center_x + CENTER_GAP / 2
                has_det = finding.get('has_detection', False)
                det_status = finding.get('detection_status_tool') or finding.get('detection_status_siem')

                if has_det and det_status:
                    # Detection card
                    det_color = det_status_colors.get(det_status, '#9ca3af')
                    det_label = det_status_labels.get(det_status, det_status or '')

                    box_b = FancyBboxPatch(
                        (blue_x, y_top), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#eff6ff', edgecolor='#93c5fd', linewidth=0.8,
                    )
                    ax.add_patch(box_b)

                    ax.text(
                        blue_x + 0.15, y_top + 0.2,
                        'Detecção',
                        fontsize=5.5, color='#3b82f6', fontweight='bold',
                    )
                    ax.text(
                        blue_x + 0.15, y_top + 0.45,
                        det_label,
                        fontsize=7, color=det_color, fontweight='600',
                    )

                    # Tool / SIEM status
                    tool_st = finding.get('detection_status_tool', '')
                    siem_st = finding.get('detection_status_siem', '')
                    detail_parts = []
                    if tool_st:
                        detail_parts.append(f'Ferramenta: {det_status_labels.get(tool_st, tool_st)}')
                    if siem_st:
                        detail_parts.append(f'SIEM: {det_status_labels.get(siem_st, siem_st)}')
                    if detail_parts:
                        ax.text(
                            blue_x + 0.15, y_top + 0.68,
                            truncate(' | '.join(detail_parts), 45),
                            fontsize=5, color='#6b7280',
                        )

                    # Timing
                    timing_parts = []
                    det_at = finding.get('detection_tool_detected_at') or finding.get('detection_siem_detected_at')
                    if det_at:
                        timing_parts.append(f'Det: {det_at}')
                    cont_at = finding.get('detection_tool_contained_at') or finding.get('detection_siem_contained_at')
                    if cont_at:
                        timing_parts.append(f'Cont: {cont_at}')
                    if timing_parts:
                        ax.text(
                            blue_x + 0.15, y_top + 0.88,
                            truncate(' | '.join(timing_parts), 50),
                            fontsize=5, color='#9ca3af',
                        )

                    # Blue dot
                    ax.plot(
                        center_x, y_top + CARD_H / 2,
                        'o', color='#3b82f6', markersize=6,
                        markeredgecolor='#93c5fd', markeredgewidth=1.5, zorder=6,
                    )
                else:
                    # Empty blue card
                    box_b = FancyBboxPatch(
                        (blue_x, y_top), CARD_W, CARD_H,
                        boxstyle='round,pad=0.06',
                        facecolor='#f9fafb', edgecolor='#e5e7eb',
                        linewidth=0.8, linestyle='dashed',
                    )
                    ax.add_patch(box_b)
                    ax.text(
                        blue_x + CARD_W / 2, y_top + CARD_H / 2,
                        'Sem detecção',
                        fontsize=6, color='#d1d5db',
                        ha='center', va='center', style='italic',
                    )

        plt.tight_layout(pad=0.2)
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=DPI, bbox_inches='tight', facecolor='#ffffff')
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
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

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
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor='#ffffff')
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


def _set_placeholder_image(slide, ph_idx, image_b64):
    """Replace a placeholder with an image from base64 data."""
    if not image_b64:
        return False

    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            try:
                image_data = base64.b64decode(image_b64)
                image_stream = io.BytesIO(image_data)
                ph.insert_picture(image_stream)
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
    image_fields = {'chart_image', 'evidence_image', 'timeline_image', 'finding_header_image'}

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
        component_order = [
            'cover', 'summary', 'scope', 'methodology',
            'stakeholders',
            'severity_chart', 'attack_chain',
            'execution_stats',
            'detection_summary', 'detection_times', 'detection_chart',
            'timeline_cover', 'timeline',
            'findings_cover', 'finding', 'evidence',
            'retest_cover', 'retest_summary', 'retest_finding',
            'observations', 'final_considerations',
        ]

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
                _add_component_slide('evidence', {
                    'evidence_image': ev.get('base64', ''),
                    'evidence_name': ev.get('name', ''),
                    'figure_number': f'Figura {ev.get("figure_num", "")}',
                    'finding_name': finding.get('name', ''),
                    'finding_status': finding.get('status_display', ''),
                })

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
