"""Auto-match a PPTX template's slide layouts and placeholders to our report
components, by convention name first and by *alternatives* when the exact
convention name is absent.

This is the single source of truth for the matching rules. It is used by:

  * the ``ingest_pptx`` management command (full, verbose one-shot ingest), and
  * the UI upload path (``pptx_parser.parse_pptx_template``), which calls
    :func:`auto_match` to fill in any component that has **no mapping defined
    yet**, never overwriting mappings a human (or a previous run) set up.

Matching rules
--------------
Layouts
    Each report-component group expects a layout named by the convention
    (``LAYOUT_COMPONENTS``). When that exact name is not in the file, the
    alternatives in ``LAYOUT_ALIASES`` are tried in order — plain names or
    ``*`` prefix patterns (e.g. ``"Capa"`` → ``"cover"`` / ``"cover*"``). The
    per-type layouts additionally match by a ``tipo``/``type`` + type-name
    keyword search. When several layouts match, the first in the file's listing
    wins.

Placeholders
    The ``data_field`` is read from the ``Rótulo (data_field)`` parenthesis of
    the placeholder name when present (our convention). Otherwise the label is
    matched against ``PLACEHOLDER_ALIASES`` — restricted to the fields valid for
    that component — and, failing that, a picture placeholder falls back to the
    component's sole image field.
"""
import re

from secmatrix.services.pptx_generator import get_component_data_fields


# ---- our sample's convention: which component(s) each layout serves ----
# layout_name -> list of component_type
LAYOUT_COMPONENTS = {
    'Capa': ['cover'],
    'Divisor de Secao': ['findings_cover', 'timeline_cover', 'retest_cover'],
    'Encerramento': ['end'],
    'Conteudo - Texto': [
        'summary', 'scope', 'applied_methodology', 'methodology',
        'final_considerations', 'observations',
    ],
    'Conteudo - Imagem': [
        'severity_chart', 'attack_chain', 'timeline', 'findings_list',
        'context_scope', 'schedule', 'generic_image',
        'detection_chart', 'detection_comparison', 'detection_tool_efficacy',
        'detection_position_coverage',
    ],
    'Estatisticas - Execucao': ['execution_stats'],
    'Deteccao - Tempos': ['detection_times'],
    'Deteccao - Resumo': ['detection_summary'],
    'Reteste - Resumo': ['retest_summary'],
    'Achado': ['finding'],
    'Evidencia - Imagem': ['evidence'],
    'Evidencia - Codigo': ['evidence_text'],
    'Evidencia - Nota': ['evidence_note', 'caveat'],
    'Recomendacao': ['recommendation'],
    'Reteste - Achado': ['retest_finding'],
    'Partes Interessadas': ['stakeholders'],
    # 'Tipo de Teste' serves the dynamic pentest_type_<slug> components,
    # handled separately (one mapping per enabled PentestType).
}
PENTEST_TYPE_LAYOUT = 'Tipo de Teste'

# ---- alternative layout names ------------------------------------------------
# When a template does NOT use the exact convention name above, we fall back to
# these alternatives before giving up. Each known layout maps to a list of
# extra names/patterns, tried in priority order AFTER the exact name. A pattern
# ending in '*' is a case-insensitive prefix match (e.g. 'cover*' matches
# 'cover', 'cover_dark', 'Cover Page'); everything else is a case-insensitive
# exact match. When several layouts match the same pattern, the first one in the
# file's layout order wins.
#
#   e.g. for 'Capa' we also try  ->  'cover', 'capa*', 'cover*'
LAYOUT_ALIASES = {
    'Capa': ['cover', 'capa*', 'cover*'],
    'Divisor de Secao': [
        'divisor de secao', 'section divider', 'secao divisoria',
        'divisor*', 'divider*', 'section_*', 'section*', 'secao*',
    ],
    'Encerramento': [
        'thank you', 'thank_you', 'thankyou', 'closing', 'obrigado',
        'encerramento*', 'thankyou*', 'closing*',
    ],
    'Conteudo - Texto': [
        'content - text', 'content text', 'conteudo texto',
        'conteudo - texto*', 'content - text*',
    ],
    'Conteudo - Imagem': [
        'content - image', 'content image', 'conteudo imagem',
        'conteudo - imagem*', 'content - image*',
    ],
    'Estatisticas - Execucao': [
        'execution stats', 'execution statistics',
        'estatisticas*', 'statistics*', 'execution*',
    ],
    'Deteccao - Tempos': [
        'detection - times', 'detection times', 'deteccao tempos',
    ],
    'Deteccao - Resumo': [
        'detection - summary', 'detection summary', 'deteccao resumo',
    ],
    'Reteste - Resumo': [
        'retest - summary', 'retest summary', 'reteste resumo',
    ],
    'Achado': ['finding', 'vulnerability', 'achado*', 'finding*'],
    'Evidencia - Imagem': [
        'evidence - image', 'evidence image', 'evidencia imagem',
    ],
    'Evidencia - Codigo': [
        'evidence - code', 'evidence code', 'evidencia codigo',
        'codigo*', 'code*',
    ],
    'Evidencia - Nota': [
        'evidence - note', 'evidence note', 'evidencia nota',
        'nota*', 'note*',
    ],
    'Recomendacao': [
        'recommendation', 'remediation', 'recomendacao*', 'recommendation*',
    ],
    'Reteste - Achado': ['retest - finding', 'retest finding', 'reteste achado'],
    'Partes Interessadas': [
        'stakeholders', 'stakeholder*', 'partes interessadas*',
    ],
}
# Fallbacks for the generic pentest-type layout, used only when no
# type-specific layout is found by keyword (see find_pentest_type_layout).
PENTEST_TYPE_ALIASES = ['type', 'tipo de teste*', 'tipo*', 'type*']

# ---- per-COMPONENT layout alternatives ---------------------------------------
# Some components share a single convention layout (e.g. 'Divisor de Secao'
# serves findings_cover + timeline_cover + retest_cover). A template may instead
# ship a dedicated layout per component — often with a theme suffix, e.g.
# "Retest Cover - Dark", "Findings Cover - Light". These patterns are tried for
# the specific component BEFORE falling back to its shared convention layout, so
# "Retest Cover - Dark" binds to retest_cover (not to the generic divider). Same
# '*' prefix / first-in-listing rules as the other alias tables.
COMPONENT_LAYOUT_ALIASES = {
    'findings_cover': [
        'findings cover', 'finding cover', 'findings divider', 'findings section',
        'divisor de achados', 'capa de achados',
        'findings cover*', 'finding cover*', 'findings divider*',
        'findings section*', 'divisor de achados*', 'achados*',
    ],
    'timeline_cover': [
        'timeline cover', 'timeline divider', 'timeline section',
        'cronologia cover', 'divisor de timeline', 'divisor de cronologia',
        'timeline cover*', 'timeline divider*', 'timeline section*',
        'cronologia*', 'linha do tempo*',
    ],
    'retest_cover': [
        'retest cover', 'reteste cover', 'retest divider', 'retest section',
        'divisor de reteste', 'capa de reteste',
        'retest cover*', 'reteste cover*', 'retest divider*',
        'retest section*', 'divisor de reteste*',
    ],
    # The reusable generic-image slide. A dedicated layout named (or prefixed)
    # "Generic Image" / "Imagem Genérica" wins over the shared "Conteudo -
    # Imagem" layout, so a template can style these slides on their own master.
    'generic_image': [
        'generic image', 'imagem genérica', 'imagem generica', 'generic_image',
        'generic image*', 'imagem genérica*', 'imagem generica*', 'generic_image*',
    ],
}


# ---- per-component data_field for the placeholders SHARED across components ----
# 'Conteudo (texto)' in "Conteudo - Texto"
CONTENT_FIELD = {
    'summary': 'overview', 'scope': 'scope', 'methodology': 'methodology',
    'applied_methodology': 'applied_methodology',
    'final_considerations': 'final_considerations', 'observations': 'observations',
}
# 'Imagem (chart/image)' in "Conteudo - Imagem"
IMAGE_FIELD = {
    'severity_chart': 'chart_image', 'attack_chain': 'chart_image',
    'timeline': 'timeline_image', 'findings_list': 'findings_list_image',
    'context_scope': 'context_scope_image', 'schedule': 'schedule_image',
    'generic_image': 'generic_image_image',
    'detection_chart': 'chart_image', 'detection_comparison': 'comparison_image',
    'detection_tool_efficacy': 'tool_efficacy_image',
    'detection_position_coverage': 'position_coverage_image',
}
# 'Texto da nota (caveat/note)' in "Evidencia - Nota"
NOTE_FIELD = {
    'evidence_note': 'evidence_text_content', 'caveat': 'caveat_description',
}

# ---- alternative placeholder labels -> data_field ----------------------------
# When a placeholder name does NOT carry the "Rótulo (data_field)" parenthesis,
# its label is matched against these aliases. Matching is case-insensitive and
# always RESTRICTED to the fields that are valid for the component, so the same
# human label (e.g. "Status") can safely resolve to different fields in
# different components. Patterns use the same '*' prefix convention as layouts.
# Keep sibling fields (e.g. the MTTD variants) on exact names, never on a broad
# prefix that would swallow a neighbour.
PLACEHOLDER_ALIASES = {
    # --- shared / generic text ---
    'title': [
        'title', 'titulo', 'título', 'heading', 'section title',
        'title*', 'titulo*', 'título*', 'heading*',
    ],
    'overview': [
        'overview', 'summary', 'resumo', 'sumario', 'sumário',
        'executive summary', 'resumo executivo', 'sumario executivo',
        'introduction', 'introducao', 'introdução',
        'overview*', 'summary*', 'resumo*',
    ],
    'scope': [
        'scope', 'escopo', 'in scope', 'scope of work', 'perimetro',
        'perímetro', 'targets', 'alvos', 'scope*', 'escopo*',
    ],
    'methodology': [
        'methodology', 'metodologia', 'approach', 'abordagem', 'method',
        'metodo', 'método', 'methodology*', 'metodologia*',
    ],
    'observations': [
        'observations', 'observacoes', 'observações', 'notes', 'notas',
        'remarks', 'observations*', 'observacoes*',
    ],
    'final_considerations': [
        'final considerations', 'consideracoes finais', 'considerações finais',
        'conclusion', 'conclusao', 'conclusão', 'closing remarks',
        'final considerations*', 'conclusao*',
    ],
    'start_date': [
        'start date', 'data de inicio', 'data de início', 'start', 'inicio',
        'início', 'begin date', 'start*', 'inicio*',
    ],
    'end_date': [
        'end date', 'data de fim', 'data final', 'end', 'fim', 'finish date',
        'conclusion date', 'end*', 'fim*',
    ],
    # --- cover / end / pentest-type meta ---
    'pentest_name': [
        'pentest name', 'test name', 'project name', 'nome do teste',
        'nome do projeto', 'nome do pentest', 'engagement', 'engagement name',
        'assessment name', 'report title', 'report name', 'pentest*', 'title*',
    ],
    'company_name': [
        'company', 'company name', 'client', 'cliente', 'customer', 'empresa',
        'nome da empresa', 'organization', 'organizacao', 'organização',
        'company*', 'cliente*', 'empresa*',
    ],
    'classification_display': [
        'classification', 'classificacao', 'classificação', 'confidentiality',
        'confidencialidade', 'sensitivity', 'tlp', 'classification*',
    ],
    'classification': [
        'classification key', 'classification code', 'classification value',
    ],
    'version': [
        'version', 'versao', 'versão', 'document version', 'revision',
        'revisao', 'revisão', 'version*', 'versao*',
    ],
    'report_date': [
        'date', 'data', 'report date', 'data do relatorio', 'data do relatório',
        'issue date', 'date*', 'data*',
    ],
    'consultant_company': [
        'consultant', 'consultant company', 'consultancy', 'consultoria',
        'vendor', 'fornecedor', 'provider', 'prestador', 'auditor',
        'security company', 'empresa consultora', 'consultant*', 'consultoria*',
    ],
    'pentest_type_display': [
        'test type', 'pentest type', 'tipo de teste', 'tipo do teste',
        'assessment type', 'type of test', 'type', 'tipo',
        'pentest type*', 'tipo de teste*',
    ],
    # --- finding ---
    'name': [
        'name', 'nome', 'finding', 'finding name', 'vulnerability',
        'vulnerability name', 'issue', 'issue name', 'nome do achado',
        'nome da vulnerabilidade', 'name*', 'nome*',
    ],
    'description': [
        'description', 'descricao', 'descrição', 'details', 'detalhes', 'desc',
        'description*', 'descricao*', 'descrição*',
    ],
    'recommendation': [
        'recommendation', 'recomendacao', 'recomendação', 'remediation',
        'remediacao', 'remediação', 'mitigation', 'mitigacao', 'fix',
        'solution', 'solucao', 'solução',
        'recommendation*', 'recomendacao*', 'recomendação*',
    ],
    'affected_resources': [
        'affected resources', 'affected', 'resources', 'recursos afetados',
        'assets', 'ativos afetados', 'affected assets', 'affected scope',
    ],
    'risk_display': [
        'risk', 'risco', 'severity', 'severidade', 'risk level',
        'nivel de risco', 'nível de risco', 'criticality', 'criticidade',
        'risk*', 'severity*', 'severidade*',
    ],
    'risk': ['risk key', 'risk code', 'risk value', 'risk raw'],
    'status_display': [
        'status', 'situacao', 'situação', 'state', 'estado',
        'status*', 'situacao*',
    ],
    'finding_header_image': [
        'finding header', 'header image', 'finding image', 'cabecalho',
        'cabeçalho', 'finding header image',
    ],
    'framework_ref_label': [
        'framework label', 'reference label', 'framework', 'framework ref',
        'ref label', 'framework reference',
    ],
    'framework_ref_value': [
        'framework value', 'reference value', 'ref value', 'framework id',
        'reference', 'reference id',
    ],
    'technique_name': [
        'technique', 'technique name', 'mitre technique', 'tecnica', 'técnica',
        'attack technique', 'ttp', 'technique*',
    ],
    'technique_id': [
        'technique id', 'mitre id', 'tecnica id', 'técnica id', 'ttp id',
        'attack id',
    ],
    'owasp_item_name': [
        'owasp', 'owasp item', 'owasp name', 'owasp category',
        'categoria owasp', 'owasp*',
    ],
    'owasp_item_id': ['owasp id', 'owasp item id', 'owasp code'],
    'caveat_description': [
        'caveat', 'ressalva', 'caveat description', 'caveat*', 'ressalva*',
    ],
    # --- finding children (evidence / recommendation / caveat) ---
    'finding_name': [
        'finding name', 'finding', 'vulnerability name', 'vulnerability',
        'nome do achado', 'achado', 'finding name*',
    ],
    'finding_status': [
        'finding status', 'status', 'situacao do achado', 'achado status',
        'vuln status', 'finding status*',
    ],
    'evidence_name': [
        'evidence name', 'nome da evidencia', 'nome da evidência', 'caption',
        'legenda', 'evidence title', 'evidence name*',
    ],
    'figure_number': [
        'figure', 'figure number', 'fig', 'figura', 'numero da figura',
        'número da figura', 'figure*', 'figura*',
    ],
    'evidence_image': [
        'evidence image', 'screenshot', 'print', 'imagem da evidencia',
        'imagem da evidência', 'evidence picture', 'figure image',
        'screenshot*', 'evidence image*',
    ],
    'evidence_text_content': [
        'evidence text', 'code', 'codigo', 'código', 'log', 'output',
        'command', 'comando', 'terminal', 'snippet',
        'code*', 'log*', 'evidence text*',
    ],
    # --- stakeholders ---
    'stakeholder_name': [
        'stakeholder', 'stakeholder name', 'nome', 'name', 'contact name',
        'responsavel', 'responsável', 'stakeholder*',
    ],
    'stakeholder_company': [
        'company', 'empresa', 'organization', 'organizacao',
        'stakeholder company',
    ],
    'stakeholder_contact': [
        'contact', 'contato', 'email', 'e-mail', 'phone', 'telefone',
        'contact info', 'stakeholder contact', 'contact*',
    ],
    # --- execution stats ---
    'total_scenarios': [
        'total scenarios', 'total', 'cenarios', 'cenários', 'scenarios',
        'total de cenarios', 'total scenarios*',
    ],
    'red_team_success': [
        'red team success', 'sucesso red team', 'red success',
        'successful attacks', 'ataques bem sucedidos',
    ],
    'red_team_success_pct': [
        'red team success %', 'success rate', '% sucesso', 'success percentage',
    ],
    'no_detection': [
        'no detection', 'sem deteccao', 'sem detecção', 'undetected',
        'not detected count',
    ],
    'no_detection_pct': [
        'no detection %', '% sem deteccao', 'undetected percentage',
    ],
    'red_team_failure': [
        'red team failure', 'falha red team', 'failed attacks', 'ataques falhos',
    ],
    'red_team_failure_pct': [
        'red team failure %', '% falha', 'failure rate',
    ],
    'detected': ['detected', 'detectado', 'detections', 'detectados'],
    'detected_pct': ['detected %', '% detectado', 'detection rate'],
    # --- detection summary / times ---
    'detection_coverage': [
        'detection coverage', 'cobertura de deteccao', 'cobertura', 'coverage',
        'detection coverage*',
    ],
    'mttd_formatted': ['mttd', 'mean time to detect', 'tempo medio de deteccao'],
    'mttr_formatted': ['mttr', 'mean time to respond', 'tempo medio de resposta'],
    'simulation_efficiency': [
        'simulation efficiency', 'eficiencia da simulacao', 'efficiency',
        'eficiencia',
    ],
    'fully_handled': ['fully handled', 'totalmente tratado', 'handled', 'tratados'],
    'mttd_tool_formatted': ['mttd tool', 'mttd ferramenta', 'tool mttd'],
    'mttd_siem_formatted': ['mttd siem', 'siem mttd'],
    'mttd_delta': ['mttd delta', 'delta mttd'],
    'mttc_tool_formatted': ['mttc tool', 'mttc ferramenta'],
    'mttc_siem_formatted': ['mttc siem'],
    # --- charts / images (also covered by the PICTURE type fallback) ---
    'chart_image': [
        'chart', 'grafico', 'gráfico', 'image', 'imagem', 'figure', 'diagram',
        'diagrama', 'chart*', 'grafico*', 'gráfico*', 'image*', 'imagem*',
    ],
    'timeline_image': [
        'timeline', 'linha do tempo', 'cronologia', 'timeline chart',
        'timeline*',
    ],
    'findings_list_image': [
        'findings list', 'lista de achados', 'findings table', 'findings',
        'findings list*',
    ],
    'comparison_image': [
        'comparison', 'comparacao', 'comparação', 'comparison chart',
        'comparison*',
    ],
    'tool_efficacy_image': [
        'tool efficacy', 'eficacia da ferramenta', 'tool efficacy chart',
        'efficacy',
    ],
    'position_coverage_image': [
        'position coverage', 'cobertura de posicao', 'tactical coverage',
        'position coverage chart',
    ],
    'generic_image_image': [
        'generic image', 'imagem generica', 'imagem genérica', 'generic_image',
        'image', 'imagem', 'figure', 'figura', 'diagram', 'diagrama',
        'generic image*', 'imagem generica*', 'imagem genérica*',
    ],
    # --- retest ---
    'retest_name': [
        'retest name', 'nome do reteste', 'retest', 'reteste', 'retest name*',
    ],
    'total': ['total', 'total de achados', 'total findings'],
    'mitigated': [
        'mitigated', 'mitigado', 'mitigados', 'fixed', 'corrigidos', 'resolved',
    ],
    'not_fixed': [
        'not fixed', 'nao corrigido', 'não corrigido', 'open', 'abertos',
        'unresolved',
    ],
    'not_reproducible': [
        'not reproducible', 'nao reproduzivel', 'não reproduzível',
        'cannot reproduce',
    ],
    'pending': ['pending', 'pendente', 'pendentes'],
    'retest_status_display': [
        'status', 'retest status', 'situacao', 'situação', 'status do reteste',
        'retest status*',
    ],
    'retest_observations': [
        'observations', 'observacoes', 'observações', 'retest notes',
        'notas do reteste', 'comments', 'comentarios',
    ],
}

# ---- per-COMPONENT placeholder-label alternatives ----------------------------
# Extra label aliases that only apply to a specific component, merged on top of
# the global PLACEHOLDER_ALIASES for that component's fields. Used for the
# section-cover slides, whose single title placeholder is usually named after the
# section itself (e.g. "Timeline", "Achados"/"Findings", "Reteste"), which the
# generic 'title' aliases would not catch. Kept per-component so these words do
# not hijack 'title' in other components (e.g. 'findings' means the chart in
# findings_list, not a title).
COMPONENT_PLACEHOLDER_ALIASES = {
    'timeline_cover': {
        'title': ['timeline', 'linha do tempo', 'cronologia',
                  'timeline*', 'linha do tempo*', 'cronologia*'],
    },
    'findings_cover': {
        'title': ['findings', 'finding', 'achados', 'achado',
                  'findings*', 'achados*'],
    },
    'retest_cover': {
        'title': ['retest', 'retests', 'reteste', 'retestes',
                  'retest*', 'reteste*'],
    },
}

# placeholder types that hold a picture rather than text
_IMAGE_PH_TYPES = ('picture', 'chart', 'bitmap', 'media_clip', 'object')

_PAREN = re.compile(r'\(([^)]+)\)')
_TOKEN = re.compile(r'[^0-9a-zà-ÿ]+')


def _norm(s):
    return (s or '').strip().lower()


def _name_matches(name, pattern):
    """True if a name matches a pattern (case-insensitive).

    A pattern ending in '*' is a prefix match; otherwise it is an exact match.
    """
    n = _norm(name)
    p = _norm(pattern)
    if not p:
        return False
    if p.endswith('*'):
        return n.startswith(p[:-1])
    return n == p


def find_by_patterns(layouts, patterns):
    """First layout matching the highest-priority pattern in ``patterns``.

    Patterns are tried in order; for each, the layouts are scanned in file order
    and the first match wins, so when several layouts could match, the first one
    in the file's listing is chosen. Returns (layout, pattern) or (None, None).
    """
    for pattern in patterns:
        if not pattern:
            continue
        for L in layouts:
            if _name_matches(L.layout_name, pattern):
                return L, pattern
    return None, None


def find_layout(layouts, canonical, aliases):
    """Return the layout for a canonical name, trying alternatives on miss.

    The exact canonical name is tried first, then each alias/prefix pattern.
    Returns (layout, pattern) where ``pattern`` is the canonical name on an exact
    hit or the alias that matched, or (None, None) when nothing matches.
    """
    return find_by_patterns(layouts, [canonical, *aliases])


def _significant_tokens(text):
    """Lower-cased word tokens of length > 2 (drops 'e', 'de', 'ot', …)."""
    return [t for t in _TOKEN.split(_norm(text)) if len(t) > 2]


def find_pentest_type_layout(layouts, pt):
    """Layout for a specific PentestType, matched by 'tipo'/'type' + its name.

    Looks for a layout whose name mentions 'tipo' or 'type' and contains every
    significant word of the pentest type's name (falling back to its slug), e.g.
    pentest type "Web" → 'Tipo - Web (light)'. The first such layout in the
    file's listing wins. Returns the layout, or None when there is no
    type-specific layout (the caller then falls back to the generic one).
    """
    tokens = _significant_tokens(pt.name) or _significant_tokens(pt.slug)
    if not tokens:
        return None
    for L in layouts:
        ln = _norm(L.layout_name)
        if ('tipo' not in ln) and ('type' not in ln):
            continue
        if all(tok in ln for tok in tokens):
            return L
    return None


def match_placeholder_field(ph_name, ph_type, component_type, allowed):
    """Best data_field for a non-convention placeholder, from its label/type.

    Restricted to ``allowed`` (the fields valid for the component). Name aliases
    win — exact over prefix, longer pattern over shorter, earlier field on a tie.
    Component-specific aliases (COMPONENT_PLACEHOLDER_ALIASES) are merged on top
    of the global ones. A picture/chart placeholder with no name hit falls back
    to the component's sole image field. Returns (data_field, matched_pattern) or
    ('', None).
    """
    allowed = list(allowed)
    comp_extra = COMPONENT_PLACEHOLDER_ALIASES.get(component_type, {})
    best = None  # (exact_rank, pattern_len, -field_index, field, pattern)
    for i, field in enumerate(allowed):
        patterns = list(PLACEHOLDER_ALIASES.get(field, [])) + list(comp_extra.get(field, []))
        for pattern in patterns:
            if not _name_matches(ph_name, pattern):
                continue
            p = _norm(pattern)
            exact = 0 if p.endswith('*') else 1
            cand = (exact, len(p.rstrip('*')), -i, field, pattern)
            if best is None or cand > best:
                best = cand
    if best is not None:
        return best[3], best[4]
    # Type-based fallback: a lone image placeholder -> the component's lone image.
    if _norm(ph_type) in _IMAGE_PH_TYPES:
        imgs = [f for f in allowed if f.endswith('_image')]
        if len(imgs) == 1:
            return imgs[0], f'[{ph_type} placeholder]'
    return '', None


def resolve_data_field(component_type, ph, allowed):
    """Resolve the data_field a placeholder should receive for a component.

    ``ph`` is a placeholder dict ({'name', 'type', 'idx', ...}) or a bare name
    string. Resolution order:

      1. the slide-number and the three shared placeholders are special-cased;
      2. the data_field inside the ``(…)`` parenthesis of the name, if any
         (our naming convention — returned as-is, the caller validates it);
      3. otherwise an alias/type match of the label against ``allowed``.

    Returns (data_field, via) where ``via`` is the alias pattern that matched,
    or None when the field came from the convention (parenthesis/shared/empty).
    """
    if isinstance(ph, dict):
        name = ph.get('name', '') or ''
        ph_type = ph.get('type', '') or ''
    else:
        name, ph_type = (ph or ''), ''

    if name.startswith('Slide Number'):
        return '', None  # the slide-number placeholder is never a data field
    if name == 'Conteudo (texto)':
        return CONTENT_FIELD.get(component_type, ''), None
    if name == 'Imagem (chart/image)':
        return IMAGE_FIELD.get(component_type, ''), None
    if name == 'Texto da nota (caveat/note)':
        return NOTE_FIELD.get(component_type, ''), None

    m = _PAREN.search(name)
    if m:
        return m.group(1).strip(), None  # convention field; caller validates

    # Not the convention — match the human label against known alternatives.
    return match_placeholder_field(name, ph_type, component_type, allowed)


def sync_placeholder_mappings(cm, *, fill_blanks=True, prune=True):
    """Reconcile a component mapping's placeholder rows with its layout.

    Creates a mapping row for every placeholder physically present in the
    component's layout that has none yet, auto-resolving its ``data_field`` — so a
    placeholder that the layout gained after the component was first mapped (e.g. a
    dedicated ``Titulo (title)`` on a section cover) becomes mappable in the UI and
    fillable at generation, without re-parsing the whole template. When ``prune``
    is set, rows for placeholders that are **no longer** in the layout are deleted
    — so after the component's layout is changed, placeholders carried over from
    the old layout disappear instead of lingering. When ``fill_blanks`` is set,
    the still-blank ``data_field`` of existing rows is resolved too. A row that
    already has a ``data_field`` is never overwritten. Returns the number of rows
    created, pruned or filled.
    """
    from secmatrix.models import PptxPlaceholderMapping

    if not cm.slide_layout_id:
        return 0
    allowed = set(get_component_data_fields(cm.component_type))
    layout_phs = cm.slide_layout.placeholders_json or []
    existing = {pm.placeholder_idx: pm for pm in cm.placeholder_mappings.all()}
    changed = 0

    # Drop rows for placeholders the current layout no longer has (e.g. left over
    # from a previously-assigned layout). Guarded by a non-empty layout so a
    # parsing glitch can never wipe every mapping.
    if prune and layout_phs:
        layout_idxs = {ph.get('idx') for ph in layout_phs}
        for idx, pm in list(existing.items()):
            if idx not in layout_idxs:
                pm.delete()
                del existing[idx]
                changed += 1

    for ph in layout_phs:
        idx = ph.get('idx')
        if idx is None:
            continue
        field, _via = resolve_data_field(cm.component_type, ph, allowed)
        if field and field not in allowed:
            field = ''

        pm = existing.get(idx)
        if pm is None:
            PptxPlaceholderMapping.objects.create(
                component_mapping=cm,
                placeholder_idx=idx,
                placeholder_name=ph.get('name', ''),
                placeholder_type=ph.get('type', ''),
                data_field=field,
            )
            changed += 1
            continue

        if not pm.data_field:
            if fill_blanks and field:
                pm.data_field = field
                pm.save(update_fields=['data_field'])
                changed += 1
        elif pm.data_field != field and _PAREN.search(ph.get('name', '') or ''):
            # The placeholder's name carries an explicit "(field)" convention that
            # disagrees with the stored mapping — e.g. a 'Tipo (pentest_type_display)'
            # left pointing at 'title' by old logic. Honor the author's label and
            # correct it (names without a "(field)" convention are left untouched,
            # so alias- and human-chosen mappings are preserved).
            pm.data_field = field
            pm.save(update_fields=['data_field'])
            changed += 1
    return changed


def build_plan(layouts, pentest_types=None):
    """Build the component → layout plan for a set of parsed layouts.

    Returns a list of (component_type, canonical_layout_name, layout, pattern);
    ``layout`` is None when neither the exact convention name nor any
    alternative matched. Each convention layout is resolved once even when it
    serves several components.
    """
    if pentest_types is None:
        from secmatrix.models import PentestType
        pentest_types = list(
            PentestType.objects.filter(enabled=True).order_by('name')
        )

    plan = []
    # Resolve each shared convention layout once (it may serve several
    # components); a component with its own dedicated layout overrides it.
    shared = {
        name: find_layout(layouts, name, LAYOUT_ALIASES.get(name, []))
        for name in LAYOUT_COMPONENTS
    }
    for layout_name, components in LAYOUT_COMPONENTS.items():
        for ct in components:
            layout = pattern = None
            comp_patterns = COMPONENT_LAYOUT_ALIASES.get(ct)
            if comp_patterns:
                # A component-specific layout (e.g. "Retest Cover - Dark")
                # wins over the shared convention layout.
                layout, pattern = find_by_patterns(layouts, comp_patterns)
            if layout is None:
                layout, pattern = shared[layout_name]
            plan.append((ct, layout_name, layout, pattern))

    generic_layout, generic_pattern = find_layout(
        layouts, PENTEST_TYPE_LAYOUT, PENTEST_TYPE_ALIASES
    )
    for pt in pentest_types:
        specific = find_pentest_type_layout(layouts, pt)
        if specific is not None:
            plan.append((
                f'pentest_type_{pt.slug}', PENTEST_TYPE_LAYOUT,
                specific, f"'tipo/type' + {pt.name!r}",
            ))
        else:
            plan.append((
                f'pentest_type_{pt.slug}', PENTEST_TYPE_LAYOUT,
                generic_layout, generic_pattern,
            ))
    return plan


def auto_match(template, layouts=None, *, only_missing=True, log=None):
    """Create component + placeholder mappings by auto-matching a template.

    Matches layouts and placeholder names to the convention and its
    alternatives. When ``only_missing`` is True (the UI upload default), any
    component that already has a mapping is left untouched — auto-match only
    fills the gaps and never overwrites a human's configuration.

    ``log`` is an optional callable(str) for progress lines. Returns a summary
    dict: {created, mapped, placeholders, warnings, used_layout_ids}.
    """
    from django.db import transaction
    from secmatrix.models import PptxComponentMapping, PptxPlaceholderMapping

    if layouts is None:
        layouts = list(template.slide_layouts.filter(enabled=True))

    def _log(msg):
        if log:
            log(msg)

    existing_by_type = {}
    if only_missing:
        for cm in PptxComponentMapping.objects.filter(
            template=template,
        ).prefetch_related('placeholder_mappings'):
            existing_by_type.setdefault(cm.component_type, cm)

    plan = build_plan(layouts)
    n_created = n_ph = n_mapped = 0
    warnings = []
    used_layout_ids = set()

    with transaction.atomic():
        for component_type, canonical, layout, pattern in plan:
            if only_missing and component_type in existing_by_type:
                # Component already mapped — keep its layout/config, but fill any
                # placeholder that still has no data_field (e.g. a dedicated
                # "Titulo (title)" placeholder added to a cover after the first
                # import). Existing non-blank mappings are never overwritten.
                cm_existing = existing_by_type[component_type]
                if cm_existing.slide_layout_id:
                    used_layout_ids.add(cm_existing.slide_layout_id)
                # Add rows for placeholders the layout gained since this component
                # was first mapped (e.g. a 'Titulo (title)' on a cover) and fill
                # any still-blank data_field; existing non-blank rows are kept.
                filled = sync_placeholder_mappings(cm_existing)
                if filled:
                    n_mapped += filled
                    _log(f'{component_type}: synced {filled} placeholder(s)')
                continue
            if not layout:
                warnings.append(
                    f'component {component_type!r} needs layout {canonical!r} '
                    f'(or an alternative), which is missing from the file'
                )
                continue

            used_layout_ids.add(layout.id)
            allowed = set(get_component_data_fields(component_type))
            cm = PptxComponentMapping.objects.create(
                template=template, component_type=component_type,
                slide_layout=layout, order=0,
            )
            n_created += 1

            fields_here = []
            for ph in (layout.placeholders_json or []):
                field, _via = resolve_data_field(component_type, ph, allowed)
                if field and field not in allowed:
                    warnings.append(
                        f'{component_type}: field {field!r} from placeholder '
                        f'{ph.get("name", "")!r} is not valid for this '
                        f'component; left unmapped'
                    )
                    field = ''
                PptxPlaceholderMapping.objects.create(
                    component_mapping=cm,
                    placeholder_idx=ph['idx'],
                    placeholder_name=ph.get('name', ''),
                    placeholder_type=ph.get('type', ''),
                    data_field=field,
                )
                n_ph += 1
                if field:
                    n_mapped += 1
                    fields_here.append(field)

            via = ''
            if _norm(layout.layout_name) != _norm(canonical):
                via = f' (via {pattern})' if pattern else ''
            _log(
                f'{component_type} → {layout.layout_name!r}{via}: '
                f'{len(fields_here)}/{len(layout.placeholders_json or [])} fields'
            )

    return {
        'created': n_created, 'mapped': n_mapped, 'placeholders': n_ph,
        'warnings': warnings, 'used_layout_ids': used_layout_ids,
    }
