"""Resolve which ATT&CK tactic/phase a scenario belongs to.

A MITRE technique can map to several tactics; a scenario, however, represents a
single phase. When that phase is not set explicitly we derive it from the
scenario description's "Fase (MITRE ATT&CK): <x>" line (when it names a tactic
the technique actually belongs to) and otherwise fall back to the technique's
primary (lowest-order) tactic.
"""
import re
import unicodedata

# Portuguese phase label -> ATT&CK tactic mitre_id (accents stripped on lookup).
PHASE_SYNONYMS = {
    'reconhecimento': 'TA0043',
    'recon': 'TA0043',
    'desenvolvimento de recursos': 'TA0042',
    'acesso inicial': 'TA0001',
    'foothold': 'TA0001',
    'execucao': 'TA0002',
    'persistencia': 'TA0003',
    'escalonamento': 'TA0004',
    'escalacao de privilegios': 'TA0004',
    'escalonamento de privilegios': 'TA0004',
    'elevacao de privilegios': 'TA0004',
    'evasao de defesas': 'TA0005',
    'evasao': 'TA0005',
    'acesso a credenciais': 'TA0006',
    'credenciais': 'TA0006',
    'descoberta': 'TA0007',
    'movimentacao lateral': 'TA0008',
    'lateral': 'TA0008',
    'coleta': 'TA0009',
    'exfiltracao': 'TA0010',
    'comando e controle': 'TA0011',
    'c2': 'TA0011',
    'impacto': 'TA0040',
    'missao': 'TA0040',
    'missao / impacto': 'TA0040',
}


def _norm(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', s).strip().lower()


def technique_tactics(technique):
    """Ordered tactics of a technique, falling back to its parent's."""
    tactics = list(technique.tactics.all().order_by('order', 'mitre_id'))
    if not tactics and getattr(technique, 'parent_id', None):
        tactics = list(technique.parent.tactics.all().order_by('order', 'mitre_id'))
    return tactics


def resolve_tactic(technique, description=''):
    """Return the MitreTactic a scenario on `technique` belongs to, or None."""
    if technique is None:
        return None
    tactics = technique_tactics(technique)
    if not tactics:
        return None
    m = re.search(r'Fase\s*\(MITRE ATT&CK\):\**\s*([^\n*]+)', description or '')
    if m:
        tid = PHASE_SYNONYMS.get(_norm(m.group(1)))
        if tid:
            for t in tactics:
                if t.mitre_id == tid:
                    return t
    return tactics[0]
