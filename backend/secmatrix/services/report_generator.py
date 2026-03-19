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
    'success': 'Executado com sucesso',
    'failure': 'Executado sem sucesso',
    'caveat': 'Executado com ressalvas',
}

STATUS_COLORS = {
    'running': '#9ca3af',     # gray-400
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


DETECTION_STATUS_ORDER = [
    'blocked', 'partial_block', 'not_detected', 'detected',
    'partial_detect', 'not_applicable', 'not_integrated',
]

DETECTION_STATUS_COLORS = {
    'blocked': '#10b981',
    'partial_block': '#eab308',
    'not_detected': '#ef4444',
    'detected': '#3b82f6',
    'partial_detect': '#f97316',
    'not_applicable': '#6b7280',
    'not_integrated': '#374151',
}

DETECTION_STATUS_LABELS = {
    'blocked': 'Bloqueado',
    'partial_block': 'Bloqueado parcial',
    'not_detected': 'Não detectado',
    'detected': 'Detectado',
    'partial_detect': 'Detectado parcial',
    'not_applicable': 'Não aplicável',
    'not_integrated': 'Não integrado',
}


def _generate_detection_donuts(by_status_tool, by_status_siem, tool_rate, siem_rate):
    """Generate a single image with two donut charts side by side + legends, matching dashboard."""
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch as FBP

    fig = plt.figure(figsize=(8, 7))

    # ── Title bar with dark background ──
    title_ax = fig.add_axes([0, 0.93, 1, 0.07])
    title_ax.set_xlim(0, 1)
    title_ax.set_ylim(0, 1)
    title_ax.add_patch(FBP((0, 0), 1, 1, boxstyle='square,pad=0',
                            facecolor='#1a1a1a', edgecolor='none'))
    title_ax.text(0.5, 0.5, 'Detecção Consolidada — Ferramentas vs SIEM',
                  ha='center', va='center', fontsize=11, fontweight='bold', color='#fff')
    title_ax.axis('off')

    # 2 columns x 2 rows (donut + legend)
    gs = fig.add_gridspec(2, 2, height_ratios=[3, 2.2],
                          hspace=0.05, wspace=0.25,
                          top=0.88, bottom=0.03, left=0.05, right=0.95)

    def _draw_donut(ax, by_status, title, rate):
        pie_sizes = []
        pie_colors = []
        for st in DETECTION_STATUS_ORDER:
            count = by_status.get(st, 0)
            if count > 0:
                pie_sizes.append(count)
                pie_colors.append(DETECTION_STATUS_COLORS.get(st, '#999'))

        if not pie_sizes:
            pie_sizes = [1]
            pie_colors = ['#e5e7eb']

        ax.pie(
            pie_sizes, colors=pie_colors, startangle=90,
            wedgeprops=dict(width=0.32, edgecolor='#fff', linewidth=1.5),
        )
        ax.set_aspect('equal')
        ax.text(0, 0.06, f'{rate:.2f}%', ha='center', va='center',
                fontsize=16, fontweight='bold', color='#333')
        ax.text(0, -0.18, 'Taxa de Detecção', ha='center', va='center',
                fontsize=7, color='#888')
        ax.set_title(title, fontsize=9, fontweight='bold', pad=6)

    def _draw_legend(ax, by_status):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, len(DETECTION_STATUS_ORDER) + 0.2)
        ax.axis('off')

        for i, st in enumerate(DETECTION_STATUS_ORDER):
            y = len(DETECTION_STATUS_ORDER) - i - 0.5
            color = DETECTION_STATUS_COLORS.get(st, '#999')
            label = DETECTION_STATUS_LABELS.get(st, st)
            count = by_status.get(st, 0)

            ax.add_patch(mpatches.FancyBboxPatch(
                (0.3, y - 0.12), 0.3, 0.3, boxstyle='round,pad=0.04',
                facecolor=color, edgecolor='none',
            ))
            ax.text(0.9, y, label, ha='left', va='center', fontsize=8, color='#333')
            ax.text(9.7, y, str(count), ha='right', va='center',
                    fontsize=8, fontweight='bold', color='#333')

    # Left: Ferramentas
    _draw_donut(fig.add_subplot(gs[0, 0]), by_status_tool, 'Ferramentas de Segurança', tool_rate)
    _draw_legend(fig.add_subplot(gs[1, 0]), by_status_tool)

    # Right: SIEM
    _draw_donut(fig.add_subplot(gs[0, 1]), by_status_siem, 'SIEM', siem_rate)
    _draw_legend(fig.add_subplot(gs[1, 1]), by_status_siem)

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


DETECTION_METHOD_LABELS = {
    'siem': 'SIEM',
    'edr': 'EDR',
    'ids_ips': 'IDS/IPS',
    'ndr': 'NDR',
    'waf': 'WAF',
    'dlp': 'DLP',
    'av': 'Antivírus',
    'email_gateway': 'Email Gateway',
    'manual': 'Análise manual',
    'threat_hunting': 'Threat Hunting',
    'log_analysis': 'Análise de logs',
    'user_report': 'Reporte de usuário',
    'other': 'Outro',
    'sem_apontamento': 'Sem apontamento',
}

CONFIDENCE_LABELS = {
    'critical': 'Crítica',
    'high': 'Alta',
    'medium': 'Média',
    'low': 'Baixa',
    'sem_apontamento': 'Sem apontamento',
}

CONFIDENCE_COLORS = {
    'critical': '#7e22ce',
    'high': '#ef4444',
    'medium': '#f97316',
    'low': '#eab308',
    'sem_apontamento': '#6b7280',
}

RESPONSE_STATUS_LABELS = {
    'no_incident': 'Não gerou incidente',
    'responding': 'Respondendo',
    'contained': 'Contido',
    'eradicated': 'Erradicado',
    'recovered': 'Recuperado',
    'closed': 'Encerrado',
}

RESPONSE_STATUS_ORDER = ['no_incident', 'responding', 'contained', 'eradicated', 'recovered', 'closed']


def _generate_confidence_chart(by_confidence):
    """Generate a horizontal bar chart for confidence levels, return base64 PNG."""
    order = ['critical', 'high', 'medium', 'low', 'sem_apontamento']
    labels = []
    values = []
    colors = []

    for conf in order:
        count = by_confidence.get(conf, 0)
        labels.append(CONFIDENCE_LABELS.get(conf, conf))
        values.append(count)
        colors.append(CONFIDENCE_COLORS.get(conf, '#999'))

    if not any(values):
        return ''

    fig, ax = plt.subplots(figsize=(8, 2.5))
    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1],
                   edgecolor='#333', linewidth=0.5, height=0.6)

    for bar, val in zip(bars, values[::-1]):
        if val > 0:
            ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2,
                    str(val), ha='left', va='center', fontweight='bold', fontsize=9)

    ax.set_title('Confiança das Detecções', fontsize=11, fontweight='bold')
    ax.set_xlim(0, max(values + [1]) + 1.5)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_method_chart(by_method):
    """Generate a horizontal bar chart for detection methods, return base64 PNG."""
    # Sort by count descending, exclude sem_apontamento
    items = sorted(
        [(k, v) for k, v in by_method.items() if k != 'sem_apontamento' and v > 0],
        key=lambda x: x[1], reverse=True,
    )
    if not items:
        return ''

    labels = [DETECTION_METHOD_LABELS.get(k, k) for k, _ in items]
    values = [v for _, v in items]

    fig, ax = plt.subplots(figsize=(8, max(2, len(items) * 0.5 + 1)))
    bars = ax.barh(labels[::-1], values[::-1], color='#3b82f6',
                   edgecolor='#333', linewidth=0.5, height=0.6)

    for bar, val in zip(bars, values[::-1]):
        if val > 0:
            ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2,
                    str(val), ha='left', va='center', fontweight='bold', fontsize=9)

    ax.set_title('Detecções por Método', fontsize=11, fontweight='bold')
    ax.set_xlim(0, max(values + [1]) + 1.5)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _generate_attack_chain_chart(activities, pentest_name):
    """Generate a dependency graph (attack chain) as a landscape base64 PNG.

    Root node = pentest name.
    Activities with no depends_on link directly to root.
    Others follow their depends_on chain.
    """
    from matplotlib.patches import FancyBboxPatch
    import matplotlib.patheffects as pe

    act_list = list(activities)
    if not act_list:
        return ''

    by_id = {str(a.pk): a for a in act_list}

    # Build graph (M2M: each activity can depend on multiple parents)
    # Pre-fetch M2M dependencies
    dep_map = {}  # activity_id -> [parent_id, ...]
    for a in act_list:
        dep_map[str(a.pk)] = [str(d.pk) for d in a.depends_on_activities.all() if str(d.pk) in by_id]

    children_map = {}  # parent_id -> [activity] (tree: each child under first parent)
    extra_edges = []   # (parent_id, child_id) for additional parents
    roots = []
    for a in act_list:
        parents = dep_map.get(str(a.pk), [])
        if not parents:
            roots.append(a)
        else:
            # Place under first parent for tree layout
            children_map.setdefault(parents[0], []).append(a)
            for parent_id in parents[1:]:
                extra_edges.append((parent_id, str(a.pk)))

    # Handle orphans
    visited = set()
    def _visit(a):
        if str(a.pk) in visited:
            return
        visited.add(str(a.pk))
        for c in children_map.get(str(a.pk), []):
            _visit(c)
    for r in roots:
        _visit(r)
    for a in act_list:
        if str(a.pk) not in visited:
            roots.append(a)
            _visit(a)

    # Layout constants (in data coords)
    NODE_W = 3.0
    NODE_H = 0.65
    H_GAP = 0.5
    V_GAP = 1.2

    # Memoised subtree widths
    _sw_cache = {}
    def subtree_w(aid):
        if aid in _sw_cache:
            return _sw_cache[aid]
        ch = children_map.get(aid, [])
        if not ch:
            _sw_cache[aid] = NODE_W
            return NODE_W
        w = sum(subtree_w(str(c.pk)) for c in ch) + H_GAP * (len(ch) - 1)
        _sw_cache[aid] = max(NODE_W, w)
        return _sw_cache[aid]

    # Position nodes
    positions = {}  # aid -> (cx, cy)  center of node
    max_y = [0]

    def position_subtree(aid, left, top):
        sw = subtree_w(aid)
        cx = left + sw / 2
        cy = top
        positions[aid] = (cx, cy)
        max_y[0] = max(max_y[0], top)
        ch = children_map.get(aid, [])
        child_left = left
        for c in ch:
            csw = subtree_w(str(c.pk))
            position_subtree(str(c.pk), child_left, top + NODE_H + V_GAP)
            child_left += csw + H_GAP

    # Total width for all root trees
    total_roots_w = sum(subtree_w(str(r.pk)) for r in roots) + H_GAP * max(len(roots) - 1, 0)

    # Root pentest node
    ROOT_H = 0.55
    root_y = 0.0
    first_level_y = ROOT_H + V_GAP

    start_x = 0.0
    for r in roots:
        position_subtree(str(r.pk), start_x, first_level_y)
        start_x += subtree_w(str(r.pk)) + H_GAP

    total_w = max(total_roots_w, NODE_W) + 1.0
    total_h = max_y[0] + NODE_H + 0.8

    # Root center
    root_cx = total_w / 2
    root_cy = root_y

    risk_colors = {
        'critical': '#a855f7', 'high': '#ef4444', 'medium': '#f97316',
        'low': '#eab308', 'info': '#3b82f6',
    }
    status_labels = {
        'running': 'Em execução', 'success': 'Sucesso',
        'failure': 'Sem sucesso', 'caveat': 'Com ressalvas',
    }

    # Create figure (landscape)
    fig_w = max(total_w * 1.1, 8)
    fig_h = max(total_h * 1.1, 4)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(-0.5, total_w + 0.5)
    ax.set_ylim(total_h + 0.4, -0.8)  # inverted y (top-down)
    ax.set_aspect('equal')
    ax.axis('off')
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    # Draw edges
    def draw_edge(x1, y1, x2, y2):
        mid_y = (y1 + y2) / 2
        ax.plot([x1, x1, x2, x2], [y1, mid_y, mid_y, y2],
                color='#999', linewidth=1.2, solid_capstyle='round')
        # Arrowhead
        arrow_size = 0.08
        ax.plot([x2 - arrow_size, x2, x2 + arrow_size],
                [y2 - arrow_size * 1.5, y2, y2 - arrow_size * 1.5],
                color='#999', linewidth=1.2, solid_capstyle='round')

    # Root → first level edges
    for r in roots:
        pos = positions[str(r.pk)]
        draw_edge(root_cx, root_cy + ROOT_H / 2, pos[0], pos[1] - NODE_H / 2)

    # Parent → children edges
    def draw_children_edges(aid):
        ch = children_map.get(aid, [])
        if not ch:
            return
        px, py = positions[aid]
        for c in ch:
            cid = str(c.pk)
            cx, cy = positions[cid]
            draw_edge(px, py + NODE_H / 2, cx, cy - NODE_H / 2)
            draw_children_edges(cid)
    for r in roots:
        draw_children_edges(str(r.pk))

    # Extra edges (additional M2M parents) — dashed
    for parent_id, child_id in extra_edges:
        if parent_id in positions and child_id in positions:
            px, py = positions[parent_id]
            cx, cy = positions[child_id]
            mid_y = (py + NODE_H / 2 + cy - NODE_H / 2) / 2
            ax.plot([px, px, cx, cx],
                    [py + NODE_H / 2, mid_y, mid_y, cy - NODE_H / 2],
                    color='#999', linewidth=1.0, linestyle='dashed', solid_capstyle='round')

    # Draw root node
    root_w_half = min(len(pentest_name) * 0.085 + 0.5, 4.0)
    root_box = FancyBboxPatch(
        (root_cx - root_w_half, root_cy - ROOT_H / 2), root_w_half * 2, ROOT_H,
        boxstyle="round,pad=0.1", facecolor='#059669', edgecolor='#047857', linewidth=1.5,
    )
    ax.add_patch(root_box)
    ax.text(root_cx, root_cy, pentest_name, ha='center', va='center',
            fontsize=9, fontweight='bold', color='white',
            path_effects=[pe.withStroke(linewidth=2, foreground='#047857')])

    # Draw activity nodes
    def truncate(s, mx):
        return (s[:mx - 1] + '…') if s and len(s) > mx else (s or '')

    for a in act_list:
        aid = str(a.pk)
        if aid not in positions:
            continue
        cx, cy = positions[aid]
        risk_color = risk_colors.get(a.risk, '#999')

        # Node box
        box = FancyBboxPatch(
            (cx - NODE_W / 2, cy - NODE_H / 2), NODE_W, NODE_H,
            boxstyle="round,pad=0.08", facecolor='#f8f8f8', edgecolor='#ccc', linewidth=0.8,
        )
        ax.add_patch(box)

        # Risk accent bar (top)
        ax.plot([cx - NODE_W / 2 + 0.1, cx + NODE_W / 2 - 0.1],
                [cy - NODE_H / 2, cy - NODE_H / 2],
                color=risk_color, linewidth=3, solid_capstyle='round')

        # Activity name
        name = truncate(a.name, 30)
        ax.text(cx, cy - 0.08, name, ha='center', va='center',
                fontsize=7, fontweight='600', color='#222')

        # Status label
        status_text = status_labels.get(a.status, a.status or '')
        ax.text(cx, cy + 0.2, status_text, ha='center', va='center',
                fontsize=5.5, color='#666')

    plt.tight_layout(pad=0.3)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=200, bbox_inches='tight', facecolor='#ffffff')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def _compute_blue_team_data(pentest, activities):
    """Compute all blue team data for the PDF report using stats_service."""
    from secmatrix.stats_service import get_or_compute_stats

    total_items = len(activities)
    if total_items == 0:
        return None

    stats = get_or_compute_stats(pentest)

    det = stats.get('detection_summary', {})
    met = stats.get('metrics', {})
    resp = stats.get('response_summary', {})

    by_status_tool = det.get('by_status_tool', {})
    by_status_siem = det.get('by_status_siem', {})

    def calc_rate(by_st):
        detected = (
            by_st.get('blocked', 0) + by_st.get('partial_block', 0) +
            by_st.get('detected', 0) + by_st.get('partial_detect', 0)
        )
        if total_items == 0:
            return 0
        return round((detected / total_items) * 10000) / 100

    tool_rate = calc_rate(by_status_tool)
    siem_rate = calc_rate(by_status_siem)
    gap = round((tool_rate - siem_rate) * 100) / 100

    # Generate combined donut chart (single image with both donuts)
    detection_donuts_b64 = _generate_detection_donuts(
        by_status_tool, by_status_siem, tool_rate, siem_rate,
    )

    # Build comparison table rows
    comparison_rows = []
    for st in DETECTION_STATUS_ORDER:
        comparison_rows.append({
            'status': st,
            'label': DETECTION_STATUS_LABELS.get(st, st),
            'tool_count': by_status_tool.get(st, 0),
            'siem_count': by_status_siem.get(st, 0),
        })

    # MTTD delta
    mttd_tool_s = det.get('mttd_tool_seconds')
    mttd_siem_s = det.get('mttd_siem_seconds')
    mttd_delta = None
    if mttd_tool_s and mttd_siem_s and mttd_tool_s > 0:
        mttd_delta = f'{(mttd_siem_s / mttd_tool_s):.1f}x'

    # Detection method chart
    by_method = det.get('by_method', {})
    method_chart_b64 = _generate_method_chart(by_method)

    # Method table rows (sorted by count desc, for table fallback)
    method_rows = sorted(
        [
            {'method': DETECTION_METHOD_LABELS.get(k, k), 'count': v}
            for k, v in by_method.items() if v > 0
        ],
        key=lambda x: x['count'], reverse=True,
    )

    # Confidence chart
    by_confidence = det.get('by_confidence', {})
    confidence_chart_b64 = _generate_confidence_chart(by_confidence)

    # Confidence rows
    confidence_order = ['critical', 'high', 'medium', 'low', 'sem_apontamento']
    confidence_rows = [
        {
            'label': CONFIDENCE_LABELS.get(c, c),
            'count': by_confidence.get(c, 0),
            'color': CONFIDENCE_COLORS.get(c, '#999'),
        }
        for c in confidence_order
    ]

    # Response summary — "no_incident" = total findings minus those with other statuses
    resp_by_status = resp.get('by_status', {})
    other_response_count = sum(
        resp_by_status.get(st, 0)
        for st in RESPONSE_STATUS_ORDER if st != 'no_incident'
    )
    no_incident_count = max(total_items - other_response_count, 0)
    response_rows = []
    for st in RESPONSE_STATUS_ORDER:
        if st == 'no_incident':
            response_rows.append({'label': RESPONSE_STATUS_LABELS[st], 'count': no_incident_count})
        else:
            response_rows.append({'label': RESPONSE_STATUS_LABELS.get(st, st), 'count': resp_by_status.get(st, 0)})
    has_responses = resp.get('total', 0) > 0

    return {
        # KPI cards
        'detection_coverage': f'{met.get("detection_coverage", 0):.2f}',
        'mttd_formatted': met.get('mttd_formatted') or '—',
        'mttr_formatted': met.get('mttr_formatted') or '—',
        'simulation_efficiency': f'{met.get("simulation_efficiency", 0):.2f}',
        'fully_handled': met.get('fully_handled_activities', 0),
        # Donuts (single combined image)
        'donuts_b64': detection_donuts_b64,
        'tool_rate': f'{tool_rate:.2f}',
        'siem_rate': f'{siem_rate:.2f}',
        'gap': gap,
        'gap_formatted': f'{gap:+.2f}' if gap != 0 else '',
        'comparison_rows': comparison_rows,
        # MTTD & MTTC
        'mttd_tool_formatted': det.get('mttd_tool_formatted') or '—',
        'mttd_siem_formatted': det.get('mttd_siem_formatted') or '—',
        'mttd_delta': mttd_delta or '—',
        'mttc_tool_formatted': det.get('mttc_tool_formatted') or '—',
        'mttc_siem_formatted': det.get('mttc_siem_formatted') or '—',
        # Detection method
        'method_chart_b64': method_chart_b64,
        'method_rows': method_rows,
        # Confidence
        'confidence_chart_b64': confidence_chart_b64,
        'confidence_rows': confidence_rows,
        # Tool efficacy heatmap
        'tool_heatmap_rows': stats.get('tool_heatmap', {}).get('rows', []),
        # Metrics
        'false_positive_rate': f'{met.get("false_positive_rate", 0):.2f}',
        'true_positives': det.get('true_positives', 0),
        'refuted': det.get('refuted', 0),
        # Response
        'has_responses': has_responses,
        'response_total': resp.get('total', 0),
        'response_rows': response_rows,
    }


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
            raw = data.decode('utf-8', errors='replace')
            result['text_content'] = _md_to_html(raw) if is_note else raw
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
        # Detection fields (populated later if blue_team_enabled)
        'has_detection': False,
        'detection_detected_by': None,
        'detection_method': None,
        'detection_source': None,
        'detection_confidence': None,
        'detection_is_tp': None,
        'detection_status_tool': None,
        'detection_status_siem': None,
        'detection_tools': None,
        'detection_tool_other': None,
        'detection_tool_detected_at': None,
        'detection_tool_contained_at': None,
        'detection_siem_detected_at': None,
        'detection_siem_contained_at': None,
        'detection_observations': None,
        'detection_evidences': [],
        # Response fields
        'has_response': False,
        'response_status': None,
        'response_responded_by': None,
        'response_started_at': None,
        'response_completed_at': None,
        'response_containment': None,
        'response_eradication': None,
        'response_recovery': None,
        'response_observations': None,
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

            # Track refuted detections to suppress section entirely
            refuted_activity_ids = set(
                DetectionLog.objects.filter(
                    pentest=pentest, enabled=True, refuted=True,
                    activity__isnull=False,
                ).values_list('activity_id', flat=True)
            )

            def _fmt_dt(dt):
                return dt.strftime('%d/%m/%Y %H:%M') if dt else None

            for idx, act in enumerate(activities):
                if idx < len(findings) and act.pk in refuted_activity_ids:
                    findings[idx]['detection_refuted'] = True
                d = det_map.get(str(act.pk))
                if d and idx < len(findings):
                    has_detections = True
                    f = findings[idx]
                    f['has_detection'] = True

                    # Detection info
                    detected_by = d.detected_by
                    f['detection_detected_by'] = (
                        f'{detected_by.first_name} {detected_by.last_name}'.strip()
                        or detected_by.email
                    ) if detected_by else None
                    # True when blue team actually registered a detection action
                    has_action = d.status_tool != 'not_detected' or d.status_siem != 'not_detected'
                    f['detection_has_action'] = has_action
                    f['detection_method'] = d.get_detection_method_display()
                    f['detection_source'] = d.detection_source or None
                    f['detection_confidence'] = d.get_confidence_display()
                    f['detection_is_tp'] = 'Sim' if d.is_true_positive else 'Não'

                    # Status
                    f['detection_status_tool'] = DETECTION_STATUS_LABELS.get(
                        d.status_tool, d.status_tool
                    )
                    f['detection_status_siem'] = DETECTION_STATUS_LABELS.get(
                        d.status_siem, d.status_siem
                    )

                    # Tools
                    tool_names = [t.name for t in d.tools.all()]
                    if d.tool_other:
                        tool_names.append(d.tool_other)
                    f['detection_tools'] = ', '.join(tool_names) if tool_names else None

                    # Timestamps
                    f['detection_tool_detected_at'] = _fmt_dt(d.tool_detected_at)
                    f['detection_tool_contained_at'] = _fmt_dt(d.tool_contained_at)
                    f['detection_siem_detected_at'] = _fmt_dt(d.siem_detected_at)
                    f['detection_siem_contained_at'] = _fmt_dt(d.siem_contained_at)

                    f['detection_observations'] = _md_to_html(d.observations)

                    # Detection evidences
                    det_evs = []
                    for ev in DetectionEvidence.objects.filter(
                        detection=d, enabled=True,
                        file_type__in=['image', 'source_code', 'text', 'note'],
                    ).order_by('order', 'created'):
                        figure_counter += 1
                        det_evs.append(_get_evidence_data(ev, figure_counter))
                    f['detection_evidences'] = det_evs

                    # Response data
                    resp = ResponseLog.objects.filter(
                        detection=d, enabled=True,
                    ).select_related('responded_by').order_by('-response_started_at').first()
                    if resp:
                        f['has_response'] = True
                        f['response_status'] = resp.get_status_display()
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
        severity_chart_b64 = _generate_severity_chart(risk_counts)

        # Generate attack chain (dependency graph)
        attack_chain_b64 = _generate_attack_chain_chart(activities, pentest.name)

        # Blue team data (only if blue team enabled)
        detection_data = None
        if pentest.blue_team_enabled:
            detection_data = _compute_blue_team_data(pentest, list(activities))

        # Build stakeholders list (deduped, ordered by group then name)
        def _user_entry(user, fallback_company):
            return {
                'company': user.company_name or fallback_company,
                'name': f'{user.first_name} {user.last_name}'.strip() or user.email,
                'contact': user.email,
            }

        stakeholders_raw = []
        seen_user_ids = set()
        consultant_company_name = getattr(settings, 'CONSULTANT_COMPANY_NAME', 'StrataSec')
        target_company_name = company.name
        consultant_names = {'stratasec', 'sec4us'}

        def _add_user(user, fallback):
            if user.pk in seen_user_ids:
                return
            seen_user_ids.add(user.pk)
            stakeholders_raw.append(_user_entry(user, fallback))

        # Collect all relevant users (no ordering yet)
        system_admins = User.objects.filter(
            is_admin=True, is_active=True,
        )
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

        # Sort: 1) StrataSec/Sec4US, 2) target company, 3) others — then by name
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
            'attack_chain_b64': attack_chain_b64,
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
            'detection_data': detection_data,
            'has_detections': has_detections,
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
