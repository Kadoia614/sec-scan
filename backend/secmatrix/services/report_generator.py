import base64
import io
import logging
import os
from collections import Counter
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import markdown as md

from django.conf import settings
from django.core.files.base import ContentFile
from django.template.loader import render_to_string

import weasyprint

from secmatrix.models import (
    Activity, ActivityEvidence, Pentest, PentestMember, Report,
)

logger = logging.getLogger(__name__)

MONTHS_PT = {
    1: 'janeiro', 2: 'fevereiro', 3: 'marco', 4: 'abril',
    5: 'maio', 6: 'junho', 7: 'julho', 8: 'agosto',
    9: 'setembro', 10: 'outubro', 11: 'novembro', 12: 'dezembro',
}

RISK_ORDER = ['critical', 'high', 'medium', 'low', 'info']

RISK_DISPLAY = {
    'critical': 'CRITICAL',
    'high': 'HIGH',
    'medium': 'MEDIUM',
    'low': 'LOW',
    'info': 'INFORMATIONAL',
}

RISK_COLORS = {
    'critical': '#dc3545',
    'high': '#fd7e14',
    'medium': '#ffc107',
    'low': '#28a745',
    'info': '#17a2b8',
}

STATUS_DISPLAY = {
    'running': 'Em execução',
    'finished': 'Finalizado',
    'success': 'Executado com sucesso',
    'failure': 'Executado sem sucesso',
    'caveat': 'Executado com ressalvas',
}

STATUS_COLORS = {
    'running': '#9ca3af',     # gray-400
    'finished': '#facc15',    # yellow-400
    'success': '#34d399',     # emerald-400
    'failure': '#ef4444',     # red-500
    'caveat': '#fb923c',      # orange-400
}

PENTEST_TYPE_DISPLAY = {
    'web': 'Web Application',
    'mobile': 'Mobile Application',
    'infra': 'Infrastructure',
    'cloud': 'Cloud',
    'wargame': 'War Games',
}

IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg'}

REPORTS_TEMPLATE_DIR = os.path.join(
    os.path.dirname(__file__), '..', 'templates', 'reports',
)


def _load_image_b64(filename):
    """Load an image file as base64 for embedding in the report."""
    try:
        path = os.path.join(REPORTS_TEMPLATE_DIR, filename)
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    except Exception as e:
        logger.warning(f'Could not load image {filename}: {e}')
        return ''


def _md_to_html(text):
    """Convert markdown text to HTML. Returns empty string if blank."""
    if not text or not text.strip():
        return ''
    return md.markdown(
        text,
        extensions=['tables', 'fenced_code', 'nl2br', 'sane_lists'],
    )


def _generate_severity_chart(risk_counts):
    """Generate a bar chart of severity distribution, return base64-encoded PNG."""
    labels = []
    values = []
    colors = []

    for risk in RISK_ORDER:
        count = risk_counts.get(risk, 0)
        labels.append(RISK_DISPLAY.get(risk, risk).capitalize())
        values.append(count)
        colors.append(RISK_COLORS.get(risk, '#999'))

    fig, ax = plt.subplots(figsize=(10, 3.5))
    bars = ax.bar(labels, values, color=colors, edgecolor='#333', linewidth=0.5)

    for bar, val in zip(bars, values):
        if val > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.15,
                str(val),
                ha='center', va='bottom', fontweight='bold', fontsize=10,
            )

    ax.set_title('Severidade', fontsize=14, fontweight='bold')
    ax.set_ylabel('')
    ax.set_ylim(0, max(values + [1]) + 1.5)
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _get_evidence_data(evidence, figure_counter):
    """Read evidence file and return data for rendering in the report."""
    ext = evidence.file_name.rsplit('.', 1)[-1].lower() if '.' in evidence.file_name else ''
    is_image = ext in IMAGE_EXTENSIONS
    is_text = evidence.file_type in ('source_code', 'text')

    result = {
        'name': evidence.name,
        'file_name': evidence.file_name,
        'file_type': evidence.file_type,
        'file_type_display': evidence.get_file_type_display(),
        'is_image': is_image,
        'is_text': is_text,
        'extension': ext if ext != 'jpg' else 'jpeg',
        'base64': '',
        'text_content': '',
        'figure_num': figure_counter,
    }

    if not evidence.file:
        return result

    try:
        evidence.file.open('rb')
        data = evidence.file.read()
        evidence.file.close()

        if is_image:
            result['base64'] = base64.b64encode(data).decode('utf-8')
        elif is_text:
            result['text_content'] = data.decode('utf-8', errors='replace')
    except Exception as e:
        logger.warning(f'Could not read evidence file {evidence.file_name}: {e}')

    return result


def _build_finding_data(activity, figure_counter):
    """Transform an Activity into template-ready finding dict."""
    risk = activity.risk or 'info'

    # Build affected resources from origin + destination
    resources = []
    if activity.origin:
        resources.extend(
            item if isinstance(item, str) else str(item)
            for item in activity.origin
        )
    if activity.destination:
        resources.extend(
            item if isinstance(item, str) else str(item)
            for item in activity.destination
        )
    affected_resources = ', '.join(resources) if resources else '-'

    # Load evidences (only image, source_code, text)
    evidences_data = []
    for ev in activity.evidences.filter(
        enabled=True, file_type__in=['image', 'source_code', 'text'],
    ).order_by('order', 'created'):
        figure_counter += 1
        evidences_data.append(_get_evidence_data(ev, figure_counter))

    # MITRE technique info
    technique_name = ''
    technique_id = ''
    if activity.technique:
        technique_name = activity.technique.name_pt or activity.technique.name
        technique_id = activity.technique.mitre_id

    return {
        'name': activity.name,
        'risk': risk,
        'risk_display': RISK_DISPLAY.get(risk, risk),
        'status': activity.status,
        'status_display': STATUS_DISPLAY.get(activity.status, activity.status),
        'status_color': STATUS_COLORS.get(activity.status, '#666'),
        'affected_resources': affected_resources,
        'description': _md_to_html(activity.description),
        'caveat_description': _md_to_html(activity.caveat_description),
        'recommendation': _md_to_html(activity.recommendation),
        'technique_name': technique_name,
        'technique_id': technique_id,
        'evidences': evidences_data,
    }, figure_counter


def generate_pentest_report(report):
    """Generate a PDF report for a pentest and save it to the Report model."""
    report.status = 'generating'
    report.save()

    try:
        pentest = report.pentest
        company = pentest.company

        # Get activities ordered by risk severity
        activities = Activity.objects.filter(
            pentest=pentest, enabled=True,
        ).select_related('technique').prefetch_related('evidences').order_by('created')

        # Sort by risk order
        risk_priority = {r: i for i, r in enumerate(RISK_ORDER)}
        sorted_activities = sorted(
            activities,
            key=lambda a: risk_priority.get(a.risk or 'info', 99),
        )

        # Build findings data
        findings = []
        figure_counter = 0
        for act in sorted_activities:
            finding_data, figure_counter = _build_finding_data(act, figure_counter)
            findings.append(finding_data)

        # Risk counts for chart
        risk_counts = Counter(a.risk or 'info' for a in activities)

        # Generate severity chart
        severity_chart_b64 = _generate_severity_chart(risk_counts)

        # Build stakeholders list from pentest members
        stakeholders = []
        members = PentestMember.objects.filter(
            pentest=pentest,
        ).select_related('user').order_by('team', 'user__first_name')

        for member in members:
            user = member.user
            stakeholders.append({
                'company': company.name,
                'name': f'{user.first_name} {user.last_name}'.strip() or user.email,
                'position': member.get_team_display(),
                'contact': user.email,
            })

        # Author
        author = report.generated_by
        author_name = (
            f'{author.first_name} {author.last_name}'.strip()
            if author else 'Sistema'
        ) or (author.email if author else 'Sistema')

        # Classification
        classification_map = dict(Report.CLASSIFICATION_CHOICES)
        classification_display = classification_map.get(
            report.classification, report.classification
        )

        # Consultant company name (from settings or default)
        consultant_company = getattr(settings, 'CONSULTANT_COMPANY_NAME', 'StrataSec')

        # Load logos
        logo_b64 = _load_image_b64('logo_strata_2.png')
        offsec_logo_b64 = _load_image_b64('offsec_team.png')
        s_logo_b64 = _load_image_b64('s_logo.png')

        # Date formatting (pt-BR)
        def _fmt_full(dt):
            return f'{dt.day} de {MONTHS_PT[dt.month]} de {dt.year}'

        def _fmt_month_year(dt):
            return f'{MONTHS_PT[dt.month]} de {dt.year}'

        report_date = _fmt_full(report.created) if report.created else _fmt_full(datetime.now())
        start_date = _fmt_month_year(pentest.start_date) if pentest.start_date else '-'
        end_date = _fmt_month_year(pentest.end_date) if pentest.end_date else '-'

        # Build template context
        context = {
            'company_name': company.name,
            'consultant_company': consultant_company,
            'pentest_name': pentest.name,
            'pentest_type_display': PENTEST_TYPE_DISPLAY.get(
                pentest.pentest_type, pentest.pentest_type
            ),
            'classification_display': classification_display,
            'report_date': report_date,
            'report_version': report.version,
            'version_notes': 'Primeira versao',
            'author_name': author_name,
            'stakeholders': stakeholders,
            'findings': findings,
            'severity_chart_b64': severity_chart_b64,
            'overview': _md_to_html(report.overview),
            'scope': _md_to_html(report.scope),
            'methodology': _md_to_html(report.methodology),
            'observations': _md_to_html(report.observations),
            'final_considerations': _md_to_html(report.final_considerations),
            'start_date': start_date,
            'end_date': end_date,
            'risk_counts': risk_counts,
            'logo_b64': logo_b64,
            'offsec_logo_b64': offsec_logo_b64,
            's_logo_b64': s_logo_b64,
        }

        # Render HTML
        html_content = render_to_string('reports/pentest_report.html', context)

        # Generate PDF with WeasyPrint
        pdf_bytes = weasyprint.HTML(
            string=html_content,
            base_url=settings.BASE_DIR if hasattr(settings, 'BASE_DIR') else '.',
        ).write_pdf()

        # Save PDF to report
        filename = (
            f'report_{company.name}_{pentest.name}_{report.version}'
            .replace(' ', '_')
            .replace('/', '-')
            + '.pdf'
        )
        report.file.save(filename, ContentFile(pdf_bytes), save=False)
        report.status = 'completed'
        report.save()

        logger.info(f'Report generated successfully: {report.id}')
        return report

    except Exception as e:
        logger.exception(f'Failed to generate report {report.id}: {e}')
        report.status = 'failed'
        report.error_message = str(e)
        report.save()
        raise
