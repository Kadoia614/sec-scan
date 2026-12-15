import re
import unicodedata

from django.db import migrations, models
import django.db.models.deletion


# Portuguese phase label (as written in scenario descriptions, "Fase (MITRE
# ATT&CK): <x>") -> ATT&CK tactic mitre_id. Accents are stripped before lookup.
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


def _tech_tactics(tech):
    """Ordered tactics of a technique, falling back to its parent's."""
    tactics = list(tech.tactics.all().order_by('order', 'mitre_id'))
    if not tactics and getattr(tech, 'parent_id', None):
        tactics = list(tech.parent.tactics.all().order_by('order', 'mitre_id'))
    return tactics


def backfill_tactic(apps, schema_editor):
    Activity = apps.get_model('secmatrix', 'Activity')
    MitreTactic = apps.get_model('secmatrix', 'MitreTactic')

    by_mitre = {t.mitre_id: t for t in MitreTactic.objects.all()}

    acts = Activity.objects.filter(
        technique__isnull=False, tactic__isnull=True,
    ).select_related('technique', 'technique__parent')

    for act in acts.iterator():
        tactics = _tech_tactics(act.technique)
        if not tactics:
            continue
        chosen = None
        # 1) Honour the explicit "Fase (MITRE ATT&CK): <x>" text when it names a
        #    tactic the technique actually belongs to.
        m = re.search(r'Fase\s*\(MITRE ATT&CK\):\**\s*([^\n*]+)', act.description or '')
        if m:
            tid = PHASE_SYNONYMS.get(_norm(m.group(1)))
            if tid:
                cand = by_mitre.get(tid)
                if cand and any(t.id == cand.id for t in tactics):
                    chosen = cand
        # 2) Otherwise, the technique's primary (lowest-order) tactic.
        if chosen is None:
            chosen = tactics[0]
        act.tactic_id = chosen.id
        act.save(update_fields=['tactic'])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0070_reporttheme_cover_primitives'),
    ]

    operations = [
        migrations.AddField(
            model_name='activity',
            name='tactic',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='activities', to='secmatrix.mitretactic',
            ),
        ),
        migrations.RunPython(backfill_tactic, noop),
    ]
