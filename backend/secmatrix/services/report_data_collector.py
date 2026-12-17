"""Collect all data needed for report generation (PDF or PPTX).

This module extracts the data collection logic from report_generator.py
into a reusable function so both PDF and PPTX generators can share it.
"""
import base64
import io
import logging
import re
from collections import Counter
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import markdown as md

from django.conf import settings
from django.db import models
from django.utils import timezone

from secmatrix.models import (
    Activity, CompanyMember, PentestMember, Report, ReportTheme,
    Retest, RetestActivity, User,
)
from secmatrix.views.pentest import FRAMEWORK_PRIORITY
from secmatrix.services.report_generator import (
    RISK_ORDER, RISK_DISPLAY, RISK_COLORS,
    STATUS_COLORS, RETEST_STATUS_COLORS,
    _md_to_html, _md_to_html_numbered, _load_image_b64, _get_evidence_data,
    _build_finding_data, _build_framework_sections,
    _generate_severity_chart, _generate_attack_chain_chart,
    _generate_schedule_gantt,
    _compute_blue_team_data, _get_pentest_type_display,
)
from secmatrix.services import report_i18n

logger = logging.getLogger(__name__)


def _methodology_for_lang(value, lang):
    """Resolve a per-framework methodology entry for the report language.

    Supports two stored shapes, for backward compatibility:
      - a plain string (legacy, language-agnostic);
      - a dict ``{lang: text}`` (language-aware), where the report language is
        preferred, falling back to English, then Portuguese, then any value.
    """
    if not value:
        return ''
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        norm = report_i18n.normalize_language(lang)
        for key in (norm, 'en', 'pt-br'):
            txt = value.get(key)
            if txt and txt.strip():
                return txt
        for txt in value.values():
            if txt and txt.strip():
                return txt
    return ''


def _load_company_logo_b64(company):
    """Read the company's white-label logo as base64. Empty string on failure."""
    try:
        with company.report_logo.open('rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    except Exception as e:
        logger.warning(
            f'Could not load white-label logo for company {company.pk}: {e}'
        )
        return ''


def _build_theme_context(theme, strings, company_name, consultant_company,
                         report_date=''):
    """Resolve a ReportTheme into the flat dict the HTML template consumes.

    Header and footer texts fall back to the language defaults when the theme
    leaves them blank, and the ``{company}`` / ``{consultant}`` placeholders are
    interpolated here so the template stays declarative.
    """
    # Placeholders available in the header/footer text fields.
    import re as _re
    import html as _html
    _year_match = _re.findall(r'\d{4}', report_date or '')
    _placeholders = {
        'company': company_name,
        'consultant': consultant_company,
        'year': _year_match[-1] if _year_match else str(datetime.now().year),
        'date': report_date or '',
    }

    def _interp(tmpl, default):
        """Render a header/footer field to safe HTML (for a WeasyPrint running
        element): interpolate {placeholders}, then support simple Markdown
        (**bold** / *italic* / _italic_). Bold is tinted with the theme's
        highlight colour. Everything else is HTML-escaped first, so names or
        template text can never inject markup."""
        text = (tmpl or '').strip()
        if not text:
            text = default
        else:
            try:
                text = text.format(**_placeholders)
            except (KeyError, IndexError, ValueError):
                # A malformed placeholder must never break report generation.
                pass
        text = _html.escape(text, quote=False)
        # **bold** -> <strong> (highlight colour applied via CSS)
        text = _re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        # *italic* or _italic_ -> <em>
        text = _re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)
        text = _re.sub(r'_(.+?)_', r'<em>\1</em>', text)
        return text

    # Built-in CVSS v3.x numeric ranges, keyed by severity css class. Overridden
    # per-theme via ``severity_table_ranges``.
    _DEFAULT_SEVERITY_RANGES = {
        'critical': '9.0 – 10',
        'high': '7.0 – 8.9',
        'medium': '4.0 – 6.9',
        'low': '0.1 – 3.9',
        'info': '0.0',
    }
    range_overrides = theme.severity_table_ranges or {}
    severity_rows = []
    for row in strings.get('severity_rows', []) or []:
        css = row.get('css', '')
        severity_rows.append({
            'label': row.get('label', ''),
            'css': css,
            'description': row.get('description', ''),
            'range': (range_overrides.get(css)
                      or _DEFAULT_SEVERITY_RANGES.get(css, '')),
        })

    header_default = f"{strings.get('page_header_prefix', '')} {company_name}".strip()
    footer_default = (
        f"{strings.get('page_footer_between', '')} {company_name} "
        f"{strings.get('page_footer_and', '')} {consultant_company}"
    ).strip()

    return {
        # Colors
        'color_primary': theme.color_primary,
        'color_text': theme.color_text,
        'color_cover_bg': theme.color_cover_bg,
        'color_cover_title': theme.color_cover_title,
        'color_cover_accent': theme.color_cover_accent,
        'color_table_header_bg': theme.color_table_header_bg,
        'color_table_header_text': theme.color_table_header_text,
        'risk_colors': theme.effective_risk_colors(),
        # Typography
        'font_family': theme.font_family,
        'font_size_base': theme.font_size_base,
        # Header
        'header_enabled': theme.header_enabled,
        'header_text': _interp(theme.header_text, header_default),
        'header_color': theme.header_color,
        'header_show_rule': theme.header_show_rule,
        # Footer
        'footer_enabled': theme.footer_enabled,
        'footer_left_text': _interp(theme.footer_left_text, footer_default),
        'footer_show_page_numbers': theme.footer_show_page_numbers,
        # Cover
        'cover_layout': theme.cover_layout,
        'cover_title_override': theme.cover_title_override,
        'cover_show_watermark': theme.cover_show_watermark,
        'cover_logo_position': theme.cover_logo_position,
        'cover_hide_default_art': theme.cover_hide_default_art,
        'cover_hide_subtitle': theme.cover_hide_subtitle,
        'cover_client_accent': theme.cover_client_accent,
        'cover_show_date': theme.cover_show_date,
        # Explicit override wins; otherwise fall back to the report date.
        'cover_date': (theme.cover_date_override or '').strip() or report_date,
        'cover_header_rule': theme.cover_header_rule,
        'cover_header_rule_mm': theme.cover_header_rule_mm,
        'cover_header_rule_color': theme.cover_header_rule_color,
        'cover_images': theme.rendered_cover_images(),
        'cover_content_top_mm': theme.cover_content_top_offset_mm(),
        # Severity classification table
        'severity_table_intro': (theme.severity_table_intro or '').strip(),
        'severity_table_bordered': theme.severity_table_bordered,
        'severity_table_show_header': theme.severity_table_show_header,
        'severity_table_color_mode': theme.severity_table_color_mode,
        'severity_table_orientation': theme.severity_table_orientation,
        'severity_table_show_range': theme.severity_table_show_range,
        'severity_rows': severity_rows,
    }


def collect_report_data(report, white_label=True, theme=None):
    """Collect all report data and return a context dict.

    This is the shared data collection used by both PDF and PPTX generators.
    Returns a dict with all the data needed to render a report.

    `white_label` controls whether the company's white-label branding (custom
    logo and consultancy name) is applied. It is enabled for the PDF and off
    for the PPTX, which keeps the default branding.

    `theme` lets a caller force a specific ReportTheme (used by the live
    preview); left None it resolves from the company's selection, falling back
    to the global default theme.
    """
    pentest = report.pentest
    company = pentest.company

    if theme is None:
        theme = ReportTheme.resolve_for(company)

    # Report language comes from the company configuration
    lang = report_i18n.get_company_language(company)
    labels = report_i18n.get_labels(lang)

    # Resolve branding once, up front: the custom name and the custom logo
    # travel together, so a logo that cannot be read falls the whole report
    # back to the default branding instead of mixing the two.
    default_consultant_name = getattr(settings, 'CONSULTANT_COMPANY_NAME', 'Matrix')
    white_label_logo_b64 = ''
    if white_label and company.white_label_enabled and company.report_logo:
        white_label_logo_b64 = _load_company_logo_b64(company)

    white_label = bool(white_label_logo_b64)
    consultant_company_name = (
        company.get_report_company_name(default_consultant_name)
        if white_label else default_consultant_name
    )

    # Manual ordering first (display_order is what the drag-and-drop reorder
    # writes; it defaults to 999999, so activities never reordered all tie and
    # fall back to chronological order), then start_datetime, then creation.
    activities = Activity.objects.filter(
        pentest=pentest, enabled=True,
    ).select_related('technique', 'owasp_item', 'owasp_item__framework', 'tactical_position').prefetch_related(
        'evidences', 'depends_on_activities',
    ).order_by(
        'display_order', models.F('start_datetime').asc(nulls_last=True), 'created',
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
        finding_data, figure_counter = _build_finding_data(act, figure_counter, lang)
        findings.append(finding_data)

    # Group findings into framework sections
    multiple_frameworks = len(pentest_frameworks) > 1
    framework_sections = _build_framework_sections(
        findings, activities, pentest_frameworks, lang,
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

        ra_map = {str(ra.activity_id): ra for ra in retest_activities}

        for idx, act in enumerate(activities):
            ra = ra_map.get(str(act.pk))
            if ra and idx < len(findings):
                findings[idx]['retest_status'] = ra.status
                findings[idx]['retest_status_display'] = labels['retest_status_display'].get(
                    ra.status, ra.status
                )
                findings[idx]['retest_status_color'] = RETEST_STATUS_COLORS.get(
                    ra.status, '#666'
                )
                findings[idx]['retest_observations'] = _md_to_html(ra.observations)

                retest_evs = []
                for rev in ra.evidences.filter(
                    enabled=True, file_type__in=['image', 'source_code', 'text', 'note', 'body_text'],
                ).order_by('order', 'created'):
                    figure_counter += 1
                    retest_evs.append(_get_evidence_data(rev, figure_counter))
                findings[idx]['retest_evidences'] = retest_evs

        retest_summary = {
            'name': retest.name,
            'total': retest_activities.count(),
            'mitigated': retest_activities.filter(status='mitigated').count(),
            'not_fixed': retest_activities.filter(status='not_fixed').count(),
            'not_reproducible': retest_activities.filter(status='not_reproducible').count(),
            'pending': retest_activities.filter(status='pending').count(),
        }

    # Enrich findings with detection data (if blue team enabled)
    has_detections = False
    if pentest.blue_team_enabled:
        from secmatrix.models import DetectionLog, DetectionEvidence, ResponseLog

        all_dets = DetectionLog.objects.filter(
            pentest=pentest, enabled=True, refuted=False,
            activity__isnull=False,
        ).select_related('activity', 'detected_by').prefetch_related('tools')

        det_map = {}
        for d in all_dets:
            det_map[str(d.activity_id)] = d

        def _fmt_dt(dt):
            return report_i18n.format_short_datetime(dt, lang) if dt else None

        for idx, act in enumerate(activities):
            d = det_map.get(str(act.pk))
            if d and idx < len(findings):
                has_detections = True
                f = findings[idx]
                f['has_detection'] = True

                detected_by = d.detected_by
                f['detection_detected_by'] = (
                    f'{detected_by.first_name} {detected_by.last_name}'.strip()
                    or detected_by.email
                ) if detected_by else None
                has_action = d.status_tool != 'not_detected' or d.status_siem != 'not_detected'
                f['detection_has_action'] = has_action
                f['detection_method'] = labels['detection_method_labels'].get(
                    d.detection_method, d.get_detection_method_display()
                )
                f['detection_source'] = d.detection_source or None
                f['detection_confidence'] = labels['confidence_labels'].get(
                    d.confidence, d.get_confidence_display()
                )
                f['detection_is_tp'] = labels['yes'] if d.is_true_positive else labels['no']

                f['detection_status_tool'] = labels['detection_status_labels'].get(
                    d.status_tool, d.status_tool
                )
                f['detection_status_siem'] = labels['detection_status_labels'].get(
                    d.status_siem, d.status_siem
                )

                tool_names = [t.name for t in d.tools.all()]
                if d.tool_other:
                    tool_names.append(d.tool_other)
                f['detection_tools'] = ', '.join(tool_names) if tool_names else None

                # Detection/containment timestamps only make sense when the
                # channel actually detected — a 'not detected' (or n/a) status must
                # not carry dates, otherwise the report shows a contradiction
                # (status "Não detectado" alongside a detection time).
                _no_det = ('not_detected', 'not_applicable', 'not_integrated', '', None)
                _tool_det = d.status_tool not in _no_det
                _siem_det = d.status_siem not in _no_det
                f['detection_tool_detected_at'] = _fmt_dt(d.tool_detected_at) if _tool_det else None
                f['detection_tool_contained_at'] = _fmt_dt(d.tool_contained_at) if _tool_det else None
                f['detection_siem_detected_at'] = _fmt_dt(d.siem_detected_at) if _siem_det else None
                f['detection_siem_contained_at'] = _fmt_dt(d.siem_contained_at) if _siem_det else None

                f['detection_observations'] = _md_to_html(d.observations)

                det_evs = []
                for ev in DetectionEvidence.objects.filter(
                    detection=d, enabled=True,
                    file_type__in=['image', 'source_code', 'text', 'note', 'body_text'],
                ).order_by('order', 'created'):
                    figure_counter += 1
                    det_evs.append(_get_evidence_data(ev, figure_counter))
                f['detection_evidences'] = det_evs

                resp = ResponseLog.objects.filter(
                    detection=d, enabled=True,
                ).select_related('responded_by').order_by('-response_started_at').first()
                if resp:
                    f['has_response'] = True
                    f['response_status'] = labels['response_status_labels'].get(
                        resp.status, resp.get_status_display()
                    )
                    responded_by = resp.responded_by
                    f['response_responded_by'] = (
                        f'{responded_by.first_name} {responded_by.last_name}'.strip()
                        or responded_by.email
                    ) if responded_by else None
                    f['response_started_at'] = _fmt_dt(resp.response_started_at)
                    f['response_completed_at'] = _fmt_dt(resp.response_completed_at)
                    f['response_containment'] = _md_to_html(resp.containment_action)
                    f['response_eradication'] = _md_to_html(resp.eradication_action)
                    f['response_recovery'] = _md_to_html(resp.recovery_action)
                    f['response_observations'] = _md_to_html(resp.observations)

    # Risk counts for chart
    risk_counts = Counter(a.risk or 'info' for a in activities)

    # Generate severity chart
    theme_risk_palette = theme.effective_risk_colors()
    severity_chart_b64 = _generate_severity_chart(risk_counts, lang, theme_risk_palette)

    # Generate attack chain (dependency graph)
    attack_chain_b64 = _generate_attack_chain_chart(
        activities, pentest.name, lang, risk_palette=theme_risk_palette,
    )

    # Scope (Escopo) table and schedule (Cronograma) Gantt — pentest content
    # shown right after the "Contexto e Escopo" section.
    scopes = list(pentest.scopes.filter(enabled=True).order_by('display_order', 'name'))
    scope_rows = [
        {'name': s.name, 'description': _md_to_html(s.description)}
        for s in scopes
    ]
    schedule_items = list(
        pentest.schedule_items.filter(enabled=True)
        .order_by('display_order', 'start_date', 'name')
    )
    schedule_gantt_b64 = _generate_schedule_gantt(schedule_items, lang)

    # Blue team data (only if blue team enabled)
    detection_data = None
    if pentest.blue_team_enabled:
        detection_data = _compute_blue_team_data(pentest, list(activities), lang)

    # Build stakeholders list (deduped, ordered by group then name).
    # Skipped entirely when the report opts out of the section, so the user
    # queries below are not run at all.
    include_stakeholders = report.include_stakeholders

    def _user_entry(user, fallback_company):
        return {
            'company': user.company_name or fallback_company,
            'name': f'{user.first_name} {user.last_name}'.strip() or user.email,
            'contact': user.email,
        }

    stakeholders_raw = []
    seen_user_ids = set()
    target_company_name = company.name
    consultant_names = {'sec4us', consultant_company_name.lower().strip()}

    def _add_user(user, fallback):
        if user.pk in seen_user_ids:
            return
        seen_user_ids.add(user.pk)
        stakeholders_raw.append(_user_entry(user, fallback))

    if include_stakeholders:
        system_admins = User.objects.filter(is_admin=True, is_active=True)
        for sa in system_admins:
            _add_user(sa, consultant_company_name)

        if report.generated_by:
            _add_user(report.generated_by, company.name)

        company_admins = CompanyMember.objects.filter(
            company=company, is_admin=True, enabled=True,
        ).select_related('user')
        for cm in company_admins:
            _add_user(cm.user, company.name)

        pentest_members = PentestMember.objects.filter(
            pentest=pentest, enabled=True,
        ).select_related('user')
        for pm in pentest_members:
            _add_user(pm.user, company.name)

    def _stakeholder_sort_key(s):
        co = (s.get('company') or '').lower().strip()
        if co in consultant_names:
            group = 0
        elif co == target_company_name.lower().strip():
            group = 1
        else:
            group = 2
        return (group, (s.get('name') or '').lower())

    stakeholders = sorted(stakeholders_raw, key=_stakeholder_sort_key)

    # Author
    system_author = labels['system_author']
    author = report.generated_by
    author_name = (
        f'{author.first_name} {author.last_name}'.strip()
        if author else system_author
    ) or (author.email if author else system_author)

    # Classification
    classification_map = dict(Report.CLASSIFICATION_CHOICES)
    classification_display = classification_map.get(
        report.classification, report.classification
    )

    # Branding: a company with white-label enabled replaces the consultancy
    # name and cover logo, and drops the default brand artwork entirely.
    consultant_company = consultant_company_name

    if white_label:
        logo_b64 = white_label_logo_b64
        offsec_logo_b64 = ''
        s_logo_b64 = ''
    else:
        logo_b64 = _load_image_b64('logo_strata_2.png')
        offsec_logo_b64 = _load_image_b64('offsec_team.png')
        s_logo_b64 = _load_image_b64('s_logo.png')

    # A white-label logo can be any shape, so cap its height on the cover.
    logo_max_height_mm = 22 if white_label else 0

    # Date formatting (follows the company report language)
    def _fmt_full(dt):
        return report_i18n.format_full_date(dt, lang)

    def _fmt_month_year(dt):
        return report_i18n.format_month_year(dt, lang)

    report_date = _fmt_full(report.created) if report.created else _fmt_full(datetime.now())
    start_date = _fmt_month_year(pentest.start_date) if pentest.start_date else '-'
    end_date = _fmt_month_year(pentest.end_date) if pentest.end_date else '-'

    def _fmt_datetime(dt):
        return report_i18n.format_full_datetime(dt, lang)

    # Build version history from all completed reports of this pentest
    version_history = []
    previous_reports = Report.objects.filter(
        pentest=pentest, enabled=True, status='completed',
    ).exclude(pk=report.pk).select_related('generated_by').order_by('created')

    for prev in previous_reports:
        prev_author = prev.generated_by
        prev_author_name = (
            f'{prev_author.first_name} {prev_author.last_name}'.strip()
            if prev_author else system_author
        ) or (prev_author.email if prev_author else system_author)
        version_history.append({
            'version': prev.version,
            'date': _fmt_datetime(prev.created),
            'author': prev_author_name,
        })

    version_history.append({
        'version': report.version,
        'date': _fmt_datetime(report.created) if report.created else _fmt_datetime(datetime.now()),
        'author': author_name,
    })

    # Translated hardcoded strings for the HTML template, with the report
    # placeholders (company, dates, ...) already interpolated.
    strings = report_i18n.get_strings(
        lang,
        company_name=company.name,
        consultant_company=consultant_company,
        pentest_name=pentest.name,
        pentest_type_display=_get_pentest_type_display(pentest),
        start_date=start_date,
        end_date=end_date,
        retest_name=retest_summary.get('name', ''),
    )

    theme_ctx = _build_theme_context(
        theme, strings, company.name, consultant_company,
        report_date=report_date,
    )

    # Applied testing methodology (black/gray/white box), shown as a subitem of
    # the Methodology section when set on the pentest.
    _methodology_labels = {
        'black_box': 'Black Box', 'gray_box': 'Gray Box', 'white_box': 'White Box',
    }
    applied_methodology_key = pentest.methodology_type or ''
    applied_methodology_label = _methodology_labels.get(applied_methodology_key, '')

    # Methodology section body: the pentest's own text wins; otherwise fall back
    # to the theme's default content for the pentest's framework (by priority,
    # Markdown/HTML); otherwise the template uses the built-in default string.
    # Headings (## / ###) are numbered as subitems of 3.3 (3.3.1, 3.3.1.1, ...)
    # and painted in the theme accent color.
    methodology_raw = report.methodology
    if not (methodology_raw and methodology_raw.strip()) and pentest_frameworks:
        theme_methodology_map = theme.methodology_by_framework or {}
        for fw in pentest_frameworks:
            txt = _methodology_for_lang(theme_methodology_map.get(fw.slug), lang)
            if txt and txt.strip():
                methodology_raw = txt
                break
    methodology_body, methodology_subitem_count = _md_to_html_numbered(
        methodology_raw, '3.3',
    )

    methodology_applied_intro = ''
    if applied_methodology_key:
        try:
            methodology_applied_intro = strings['methodology_applied_intro'].format(
                applied=f'<strong>{applied_methodology_label}</strong>'
            )
        except (KeyError, IndexError, ValueError):
            methodology_applied_intro = strings.get('methodology_applied_intro', '')

    # PDF document metadata (WeasyPrint reads these from the template <head>):
    #   Title  -> the cover title, Author -> who generated the report,
    #   Company (custom) -> the client company, Software -> SecMatrix + version,
    #   Date   -> the generation date/time.
    cover_override = (theme.cover_title_override or '').strip()
    if cover_override:
        # The override may carry literal line breaks / HTML <br>; flatten it.
        doc_title = re.sub(r'<[^>]+>', ' ', cover_override)
        doc_title = ' '.join(doc_title.split())
    else:
        doc_title = (
            f"{strings.get('cover_title_line1', '')} "
            f"{strings.get('cover_title_line2', '')}"
        ).strip()
    app_software = f"SecMatrix v{settings.VERSION} by M4v3r1ck"
    generated_at_iso = timezone.now().isoformat(timespec='seconds')

    return {
        't': strings,
        'theme': theme_ctx,
        'doc_title': doc_title,
        'app_software': app_software,
        'generated_at_iso': generated_at_iso,
        'report_language': lang,
        'html_lang': report_i18n.get_html_lang(lang),
        'company_name': company.name,
        'consultant_company': consultant_company,
        'pentest_name': pentest.name,
        'pentest_type_display': _get_pentest_type_display(pentest),
        'classification_display': classification_display,
        'classification': report.classification,
        'report_date': report_date,
        'version': report.version,
        'version_history': version_history,
        'author_name': author_name,
        'stakeholders': stakeholders,
        'include_stakeholders': include_stakeholders,
        'findings': findings,
        'severity_chart_b64': severity_chart_b64,
        'attack_chain_b64': attack_chain_b64,
        # Kept so the PPTX can redraw the attack chain at its placeholder size
        # instead of scaling down the one laid out for the PDF page.
        'activities': list(activities),
        'overview': _md_to_html(report.overview),
        'scope': _md_to_html(report.scope),
        'scope_rows': scope_rows,
        'schedule_gantt_b64': schedule_gantt_b64,
        'has_schedule': bool(schedule_items),
        'methodology': methodology_body,
        'methodology_subitem_count': methodology_subitem_count,
        'applied_methodology_key': applied_methodology_key,
        'applied_methodology_label': applied_methodology_label,
        'methodology_applied_intro': methodology_applied_intro,
        'method_box_colors': theme.methodology_box_colors(),
        'observations': _md_to_html(report.observations),
        'final_considerations': _md_to_html(report.final_considerations),
        'overview_raw': report.overview,
        'scope_raw': report.scope,
        'methodology_raw': report.methodology,
        'observations_raw': report.observations,
        'final_considerations_raw': report.final_considerations,
        'start_date': start_date,
        'end_date': end_date,
        'risk_counts': risk_counts,
        'logo_b64': logo_b64,
        'offsec_logo_b64': offsec_logo_b64,
        's_logo_b64': s_logo_b64,
        'white_label': white_label,
        'logo_max_height_mm': logo_max_height_mm,
        'has_retest': has_retest,
        'retest_summary': retest_summary,
        'framework_sections': framework_sections,
        'multiple_frameworks': multiple_frameworks,
        'detection_data': detection_data,
        'has_detections': has_detections,
    }
