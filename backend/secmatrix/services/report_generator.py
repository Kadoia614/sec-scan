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
from django.db import models
from django.core.files.base import ContentFile
from django.template.loader import render_to_string

import weasyprint

from secmatrix.models import (
    Activity, ActivityEvidence, CompanyMember, Framework, OwaspItem, Pentest,
    PentestMember, Report, Retest, RetestActivity, RetestEvidence, User,
)
from secmatrix.views.pentest import FRAMEWORK_PRIORITY

logger = logging.getLogger(__name__)

MONTHS_PT = {
    1: 'janeiro', 2: 'fevereiro', 3: 'março', 4: 'abril',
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

RETEST_STATUS_DISPLAY = {
    'pending': 'Pendente',
    'mitigated': 'Mitigado',
    'not_reproducible': 'Não foi possível reproduzir',
    'not_fixed': 'Não corrigido',
}

RETEST_STATUS_COLORS = {
    'pending': '#9ca3af',
    'mitigated': '#28a745',
    'not_reproducible': '#ffc107',
    'not_fixed': '#dc3545',
}

PENTEST_TYPE_DISPLAY = {
    'web': 'Web Application',
    'mobile': 'Mobile Application',
    'infra': 'Infrastructure',
    'cloud': 'Cloud',
    'wargame': 'Ataque e Defesa',
    'api': 'API',
}

def _get_pentest_type_display(pentest):
    """Get display name for pentest type (supports both FK and legacy slug)."""
    if pentest.pentest_type:
        return pentest.pentest_type.name
    return ''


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


def _ensure_blank_before_lists(text):
    """Insert a blank line before the FIRST list item of a block when missing,
    so the markdown parser detects them as lists. Preserves indented sub-items."""
    import re
    list_re = re.compile(r'^(\s*)(\d+\.\s+|- )')
    lines = text.split('\n')
    result = []
    in_list = False
    for i, line in enumerate(lines):
        is_list_item = bool(list_re.match(line))
        if is_list_item:
            if not in_list:
                # Starting a new list block — ensure blank line before it
                prev = result[-1] if result else ''
                if prev.strip():
                    result.append('')
                in_list = True
        else:
            if line.strip() == '':
                pass  # blank lines are fine inside or outside lists
            else:
                in_list = False
        result.append(line)
    return '\n'.join(result)


def _md_to_html(text):
    """Convert markdown text to HTML. Returns empty string if blank."""
    if not text or not text.strip():
        return ''
    text = _ensure_blank_before_lists(text)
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
    is_image = evidence.file_type == 'image'
    is_text = evidence.file_type in ('source_code', 'text')
    is_note = evidence.file_type == 'note'

    result = {
        'name': evidence.name,
        'file_name': evidence.file_name,
        'file_type': evidence.file_type,
        'file_type_display': evidence.get_file_type_display(),
        'is_image': is_image,
        'is_text': is_text,
        'is_note': is_note,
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
        elif is_text or is_note:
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
        enabled=True, file_type__in=['image', 'source_code', 'text', 'note'],
    ).order_by('order', 'created'):
        figure_counter += 1
        evidences_data.append(_get_evidence_data(ev, figure_counter))

    # MITRE technique info
    technique_name = ''
    technique_id = ''
    if activity.technique:
        technique_name = activity.technique.name_pt or activity.technique.name
        technique_id = activity.technique.mitre_id

    # OWASP item info
    owasp_item_name = ''
    owasp_item_id = ''
    if activity.owasp_item:
        owasp_item_name = activity.owasp_item.name_pt or activity.owasp_item.name
        owasp_item_id = activity.owasp_item.owasp_id

    # Framework reference (generic label for the template)
    framework_ref_label = ''
    framework_ref_value = ''
    if technique_id:
        framework_ref_label = 'MITRE ATT&CK'
        framework_ref_value = f'{technique_id} - {technique_name}'
    elif owasp_item_id:
        framework_ref_label = 'OWASP'
        framework_ref_value = f'{owasp_item_id} - {owasp_item_name}'

    return {
        'id': str(activity.pk),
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
        'owasp_item_name': owasp_item_name,
        'owasp_item_id': owasp_item_id,
        'framework_ref_label': framework_ref_label,
        'framework_ref_value': framework_ref_value,
        'evidences': evidences_data,
        # Retest fields (populated later if applicable)
        'retest_status': None,
        'retest_status_display': None,
        'retest_status_color': None,
        'retest_observations': None,
        'retest_evidences': [],
    }, figure_counter


def _build_framework_sections(findings, activities, pentest_frameworks):
    """Group findings into framework sections, respecting priority order.

    Each section is a dict with 'name', 'framework_type', and 'findings'.
    Activities not matching any framework go into an 'Outros' section at the end.
    """
    if not pentest_frameworks:
        # No frameworks: single unnamed section with all findings
        return [{'name': '', 'framework_type': '', 'findings': findings}]

    # Build a map of activity_id -> finding_data
    act_list = list(activities)
    finding_map = {}
    for idx, act in enumerate(act_list):
        if idx < len(findings):
            finding_map[str(act.pk)] = findings[idx]

    # Get OWASP framework IDs
    owasp_fw_ids = {
        fw.id: fw for fw in pentest_frameworks
        if fw.framework_type.startswith('owasp_')
    }

    has_mitre = any(fw.framework_type == 'mitre_attack' for fw in pentest_frameworks)

    # Assign each finding to a framework
    fw_findings = {fw.id: [] for fw in pentest_frameworks}
    unassigned = []
    assigned_ids = set()

    for act in act_list:
        finding = finding_map.get(str(act.pk))
        if not finding:
            continue

        placed = False

        # Check MITRE
        if has_mitre and act.technique_id:
            mitre_fw = next(
                (fw for fw in pentest_frameworks if fw.framework_type == 'mitre_attack'),
                None,
            )
            if mitre_fw:
                fw_findings[mitre_fw.id].append(finding)
                assigned_ids.add(finding['id'])
                placed = True

        # Check OWASP
        if not placed and act.owasp_item_id and act.owasp_item:
            fw_id = act.owasp_item.framework_id
            if fw_id in owasp_fw_ids:
                fw_findings[fw_id].append(finding)
                assigned_ids.add(finding['id'])
                placed = True

        if not placed:
            unassigned.append(finding)

    sections = []
    for fw in pentest_frameworks:
        section_findings = fw_findings.get(fw.id, [])
        if section_findings:
            sections.append({
                'name': fw.name,
                'framework_type': fw.framework_type,
                'findings': section_findings,
            })

    if unassigned:
        sections.append({
            'name': 'Outros',
            'framework_type': '',
            'findings': unassigned,
        })

    return sections


def generate_pentest_report(report):
    """Generate a PDF report for a pentest and save it to the Report model."""
    report.status = 'generating'
    report.save()

    try:
        pentest = report.pentest
        company = pentest.company

        # Get activities ordered by start_datetime (nulls last)
        activities = Activity.objects.filter(
            pentest=pentest, enabled=True,
        ).select_related('technique', 'owasp_item', 'owasp_item__framework').prefetch_related(
            'evidences',
        ).order_by(
            models.F('start_datetime').asc(nulls_last=True), 'created',
        )

        # Get pentest frameworks ordered by priority
        pentest_frameworks = []
        if pentest.pentest_type:
            pentest_frameworks = list(
                pentest.pentest_type.frameworks.filter(enabled=True)
                .order_by('framework_type')
            )
            pentest_frameworks.sort(
                key=lambda fw: FRAMEWORK_PRIORITY.get(fw.framework_type, 99)
            )

        # Build findings data
        findings = []
        figure_counter = 0
        for act in activities:
            finding_data, figure_counter = _build_finding_data(act, figure_counter)
            findings.append(finding_data)

        # Group findings into framework sections
        multiple_frameworks = len(pentest_frameworks) > 1
        framework_sections = _build_framework_sections(
            findings, activities, pentest_frameworks,
        )

        # If a retest is linked, enrich findings with retest data
        retest = report.retest
        has_retest = False
        retest_summary = {}
        if retest and retest.enabled:
            has_retest = True
            retest_activities = RetestActivity.objects.filter(
                retest=retest, enabled=True,
            ).select_related('activity').prefetch_related('evidences')

            # Map activity_id -> retest_activity
            ra_map = {str(ra.activity_id): ra for ra in retest_activities}

            for finding in findings:
                # Match by activity name (since we don't have activity id in finding_data,
                # we'll rebuild the map using index)
                pass

            # Rebuild: we need activity IDs - iterate activities again
            for idx, act in enumerate(activities):
                ra = ra_map.get(str(act.pk))
                if ra and idx < len(findings):
                    findings[idx]['retest_status'] = ra.status
                    findings[idx]['retest_status_display'] = RETEST_STATUS_DISPLAY.get(
                        ra.status, ra.status
                    )
                    findings[idx]['retest_status_color'] = RETEST_STATUS_COLORS.get(
                        ra.status, '#666'
                    )
                    findings[idx]['retest_observations'] = _md_to_html(ra.observations)

                    # Load retest evidences
                    retest_evs = []
                    for rev in ra.evidences.filter(
                        enabled=True, file_type__in=['image', 'source_code', 'text', 'note'],
                    ).order_by('order', 'created'):
                        figure_counter += 1
                        retest_evs.append(_get_evidence_data(rev, figure_counter))
                    findings[idx]['retest_evidences'] = retest_evs

            # Retest summary counts
            retest_summary = {
                'name': retest.name,
                'total': retest_activities.count(),
                'mitigated': retest_activities.filter(status='mitigated').count(),
                'not_fixed': retest_activities.filter(status='not_fixed').count(),
                'not_reproducible': retest_activities.filter(status='not_reproducible').count(),
                'pending': retest_activities.filter(status='pending').count(),
            }

        # Risk counts for chart
        risk_counts = Counter(a.risk or 'info' for a in activities)

        # Generate severity chart
        severity_chart_b64 = _generate_severity_chart(risk_counts)

        # Build stakeholders list (deduped, ordered)
        def _user_entry(user, company_name):
            return {
                'company': company_name,
                'name': f'{user.first_name} {user.last_name}'.strip() or user.email,
                'contact': user.email,
            }

        stakeholders = []
        seen_user_ids = set()
        consultant_company_name = getattr(settings, 'CONSULTANT_COMPANY_NAME', 'StrataSec')

        # 1) System-wide admins first
        system_admins = User.objects.filter(
            is_admin=True, is_active=True,
        ).order_by('first_name')
        for sa in system_admins:
            if sa.pk not in seen_user_ids:
                stakeholders.append(_user_entry(sa, consultant_company_name))
                seen_user_ids.add(sa.pk)

        # 2) Report author
        if report.generated_by and report.generated_by.pk not in seen_user_ids:
            stakeholders.append(_user_entry(report.generated_by, company.name))
            seen_user_ids.add(report.generated_by.pk)

        # 3) Company admins
        company_admins = CompanyMember.objects.filter(
            company=company, is_admin=True, enabled=True,
        ).select_related('user').order_by('user__first_name')
        for cm in company_admins:
            if cm.user.pk not in seen_user_ids:
                stakeholders.append(_user_entry(cm.user, company.name))
                seen_user_ids.add(cm.user.pk)

        # 4) Pentest team members (red, blue, purple, etc.)
        pentest_members = PentestMember.objects.filter(
            pentest=pentest, enabled=True,
        ).select_related('user').order_by('team', 'user__first_name')
        for pm in pentest_members:
            if pm.user.pk not in seen_user_ids:
                stakeholders.append(_user_entry(pm.user, company.name))
                seen_user_ids.add(pm.user.pk)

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

        def _fmt_datetime(dt):
            return f'{dt.day} de {MONTHS_PT[dt.month]} de {dt.year} {dt.strftime("%H:%M")}'

        # Build version history from all completed reports of this pentest
        version_history = []
        previous_reports = Report.objects.filter(
            pentest=pentest, enabled=True, status='completed',
        ).exclude(pk=report.pk).select_related('generated_by').order_by('created')

        for prev in previous_reports:
            prev_author = prev.generated_by
            prev_author_name = (
                f'{prev_author.first_name} {prev_author.last_name}'.strip()
                if prev_author else 'Sistema'
            ) or (prev_author.email if prev_author else 'Sistema')
            version_history.append({
                'version': prev.version,
                'date': _fmt_datetime(prev.created),
                'author': prev_author_name,
            })

        # Add current report as last entry
        version_history.append({
            'version': report.version,
            'date': _fmt_datetime(report.created) if report.created else _fmt_datetime(datetime.now()),
            'author': author_name,
        })

        # Build template context
        context = {
            'company_name': company.name,
            'consultant_company': consultant_company,
            'pentest_name': pentest.name,
            'pentest_type_display': _get_pentest_type_display(pentest),
            'classification_display': classification_display,
            'report_date': report_date,
            'version_history': version_history,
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
            'has_retest': has_retest,
            'retest_summary': retest_summary,
            'framework_sections': framework_sections,
            'multiple_frameworks': multiple_frameworks,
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
