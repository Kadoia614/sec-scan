"""Build a synthetic report context so a ReportTheme can be previewed without
a real pentest. Used by the theme editor's live preview (HTML and sample PDF).
"""
from django.conf import settings
from django.utils import timezone

from secmatrix.services import report_i18n
from secmatrix.services.report_data_collector import (
    _build_theme_context, _methodology_for_lang,
)
from secmatrix.services.report_generator import (
    RISK_DISPLAY, STATUS_COLORS, _generate_severity_chart,
    _md_to_html, _md_to_html_numbered,
)


# Sample company / consultant used in the preview header, footer and cover.
_SAMPLE_COMPANY = 'Empresa Exemplo Ltda'
_SAMPLE_CONSULTANT = 'SecMatrix'
_SAMPLE_PENTEST = 'Teste de Invasão — Aplicação Web'


def _sample_finding(name, risk, description, recommendation, i18n):
    """A finding dict shaped like report_generator._build_finding_data output."""
    return {
        'id': name,
        'name': name,
        'start_datetime': None,
        'end_datetime': None,
        'risk': risk,
        'risk_display': RISK_DISPLAY.get(risk, risk),
        'status': 'success',
        'status_display': i18n['status_display'].get('success', 'Sucesso'),
        'status_color': STATUS_COLORS.get('success', '#666'),
        'affected_resources': 'https://app.exemplo.com, 10.0.0.10',
        'tactical_position_name': '',
        'description': f'<p>{description}</p>',
        'caveat_description': '',
        'recommendation': f'<p>{recommendation}</p>',
        'technique_name': '', 'technique_id': '',
        'owasp_item_name': '', 'owasp_item_id': '',
        'framework_ref_label': '', 'framework_ref_value': '',
        'evidences': [],
        'retest_status': None, 'retest_status_display': None,
        'retest_status_color': None, 'retest_observations': None,
        'retest_evidences': [],
        'has_detection': False, 'detection_evidences': [],
        'has_response': False,
    }


def build_preview_context(theme):
    """Return a template context that renders a short, representative report
    exercising the themeable surfaces: cover, header/footer, headings, tables
    and the severity palette."""
    lang = report_i18n.DEFAULT_LANGUAGE
    i18n = report_i18n.get_labels(lang)
    strings = report_i18n.get_strings(
        lang,
        company_name=_SAMPLE_COMPANY,
        consultant_company=_SAMPLE_CONSULTANT,
        pentest_name=_SAMPLE_PENTEST,
        pentest_type_display='Web Application',
        start_date='Janeiro 2026',
        end_date='Fevereiro 2026',
        retest_name='',
    )

    theme_ctx = _build_theme_context(
        theme, strings, _SAMPLE_COMPANY, _SAMPLE_CONSULTANT,
        report_date='15 de fevereiro de 2026',
    )

    findings = [
        _sample_finding(
            'Injeção de SQL no formulário de login', 'critical',
            'Foi possível injetar comandos SQL através do campo de usuário, '
            'obtendo acesso não autorizado à base de dados.',
            'Utilizar consultas parametrizadas e validação de entrada.',
            i18n,
        ),
        _sample_finding(
            'Cabeçalhos de segurança ausentes', 'medium',
            'A aplicação não define cabeçalhos como Content-Security-Policy e '
            'X-Frame-Options.',
            'Configurar os cabeçalhos de segurança no servidor web.',
            i18n,
        ),
        _sample_finding(
            'Divulgação de versão do servidor', 'low',
            'O servidor expõe a versão exata do software em respostas HTTP.',
            'Suprimir ou ofuscar o banner de versão.',
            i18n,
        ),
    ]

    framework_sections = [{'name': '', 'framework_type': '', 'findings': findings}]

    from collections import Counter
    risk_counts = Counter(f['risk'] for f in findings)

    # Draw the severity chart with the theme palette so color changes show in
    # the preview too.
    try:
        severity_chart_b64 = _generate_severity_chart(
            risk_counts, lang, theme.effective_risk_colors(),
        )
    except Exception:
        severity_chart_b64 = ''

    # Methodology: show the theme's per-framework content live so authors can
    # see it rendered. Use the first framework entry that has content; number
    # its headings as 3.3 subitems just like the real report.
    methodology_preview = '<p>Metodologia de exemplo baseada em OWASP e PTES.</p>'
    methodology_subitem_count = 0
    for value in (theme.methodology_by_framework or {}).values():
        txt = _methodology_for_lang(value, lang)
        if txt and txt.strip():
            methodology_preview, methodology_subitem_count = _md_to_html_numbered(
                txt, '3.3',
            )
            break

    # Sample applied approach so the Black/Gray/White Box cards render live in
    # the theme editor preview (highlighting Gray Box as the applied one).
    _applied_key = 'gray_box'
    _applied_label = 'Gray Box'
    _applied_intro = strings.get('methodology_applied_intro', '')
    try:
        _applied_intro = _applied_intro.format(
            applied=f'<strong>{_applied_label}</strong>'
        )
    except (KeyError, IndexError, ValueError):
        pass

    cover_override = (theme.cover_title_override or '').strip()
    doc_title = ' '.join(cover_override.split()) if cover_override else (
        f"{strings.get('cover_title_line1', '')} "
        f"{strings.get('cover_title_line2', '')}"
    ).strip()

    return {
        't': strings,
        'theme': theme_ctx,
        'doc_title': doc_title,
        'app_software': f"SecMatrix v{settings.VERSION} by M4v3r1ck",
        'generated_at_iso': timezone.now().isoformat(timespec='seconds'),
        'report_language': lang,
        'html_lang': report_i18n.get_html_lang(lang),
        'company_name': _SAMPLE_COMPANY,
        'consultant_company': _SAMPLE_CONSULTANT,
        'pentest_name': _SAMPLE_PENTEST,
        'pentest_type_display': 'Web Application',
        'classification_display': 'TLP:RED - Confidential',
        'classification': 'tlp_red',
        'report_date': '15 de fevereiro de 2026',
        'version': 'v1.0',
        'version_history': [
            {'version': 'v1.0', 'date': '15/02/2026 10:00', 'author': 'Analista Exemplo'},
        ],
        'author_name': 'Analista Exemplo',
        'stakeholders': [
            {'company': _SAMPLE_CONSULTANT, 'name': 'Analista Exemplo', 'contact': 'analista@exemplo.com'},
            {'company': _SAMPLE_COMPANY, 'name': 'Gestor Cliente', 'contact': 'gestor@exemplo.com'},
        ],
        'include_stakeholders': True,
        'findings': findings,
        'severity_chart_b64': severity_chart_b64,
        'attack_chain_b64': '',
        'activities': [],
        'overview': '<p>Este é um relatório de exemplo gerado para pré-visualizar o tema.</p>',
        'scope': '<p>Aplicação web de exemplo e seus serviços de apoio.</p>',
        'methodology': methodology_preview,
        'methodology_subitem_count': methodology_subitem_count,
        'applied_methodology_key': _applied_key,
        'applied_methodology_label': _applied_label,
        'methodology_applied_intro': _applied_intro,
        'method_box_colors': theme.methodology_box_colors(),
        'observations': '',
        'final_considerations': '<p>Considerações finais de exemplo.</p>',
        'overview_raw': '', 'scope_raw': '', 'methodology_raw': '',
        'observations_raw': '', 'final_considerations_raw': '',
        'start_date': 'Janeiro 2026', 'end_date': 'Fevereiro 2026',
        'risk_counts': risk_counts,
        # No brand artwork in the preview: keep it theme-focused.
        'logo_b64': '', 'offsec_logo_b64': '', 's_logo_b64': '',
        'white_label': False, 'logo_max_height_mm': 0,
        'has_retest': False, 'retest_summary': {},
        'framework_sections': framework_sections,
        'multiple_frameworks': False,
        'detection_data': None, 'has_detections': False,
    }
