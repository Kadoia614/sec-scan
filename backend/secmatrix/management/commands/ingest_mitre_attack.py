"""
Management command to ingest MITRE ATT&CK Enterprise data from STIX JSON.

Usage:
    python manage.py ingest_mitre_attack
    python manage.py ingest_mitre_attack --file /path/to/enterprise-attack.json
    python manage.py ingest_mitre_attack --clear
"""
import json
import re
import logging
from urllib.request import urlopen

from django.core.management.base import BaseCommand
from django.db import transaction

from secmatrix.models import (
    Activity,
    MitreTactic, MitreTechnique, MitreMitigation,
    MitreGroup, MitreSoftware, MitreDataSource, MitreDataComponent,
)

logger = logging.getLogger(__name__)

# The maintained STIX 2.1 source (per-domain). master always holds the latest
# released version (Enterprise is v20+ here; the old mitre/cti repo is frozen).
_STIX_BASE = (
    'https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/'
)

# Per-domain: STIX bundle URL and the kill_chain_name used on its techniques.
DOMAIN_SOURCES = {
    'enterprise': {
        'url': _STIX_BASE + 'enterprise-attack/enterprise-attack.json',
        'kill_chain': 'mitre-attack',
    },
    'ics': {
        'url': _STIX_BASE + 'ics-attack/ics-attack.json',
        'kill_chain': 'mitre-ics-attack',
    },
    'mobile': {
        'url': _STIX_BASE + 'mobile-attack/mobile-attack.json',
        'kill_chain': 'mitre-mobile-attack',
    },
}

# Portuguese translations for the 12 ATT&CK for ICS tactics (keyed by name).
ICS_TACTIC_TRANSLATIONS = {
    'Initial Access': 'Acesso Inicial',
    'Execution': 'Execucao',
    'Persistence': 'Persistencia',
    'Privilege Escalation': 'Escalacao de Privilegios',
    'Evasion': 'Evasao',
    'Discovery': 'Descoberta',
    'Lateral Movement': 'Movimentacao Lateral',
    'Collection': 'Coleta',
    'Command and Control': 'Comando e Controle',
    'Inhibit Response Function': 'Inibir Funcao de Resposta',
    'Impair Process Control': 'Comprometer Controle de Processo',
    'Impact': 'Impacto',
}

# ICS kill-chain tactic ordering (by x_mitre_shortname).
ICS_TACTIC_ORDER = {
    'initial-access': 1,
    'execution': 2,
    'persistence': 3,
    'privilege-escalation': 4,
    'evasion': 5,
    'discovery': 6,
    'lateral-movement': 7,
    'collection': 8,
    'command-and-control': 9,
    'inhibit-response-function': 10,
    'impair-process-control': 11,
    'impact': 12,
}

# Portuguese translations for the 15 Enterprise ATT&CK tactics (ATT&CK v20).
# v19 split the former "Defense Evasion" (TA0005) into "Stealth" (TA0005,
# keeps the ID) and "Defense Impairment" (TA0112, new).
TACTIC_TRANSLATIONS = {
    'Reconnaissance': 'Reconhecimento',
    'Resource Development': 'Desenvolvimento de Recursos',
    'Initial Access': 'Acesso Inicial',
    'Execution': 'Execucao',
    'Persistence': 'Persistencia',
    'Privilege Escalation': 'Escalacao de Privilegios',
    'Stealth': 'Furtividade',
    'Defense Impairment': 'Degradacao de Defesas',
    'Credential Access': 'Acesso a Credenciais',
    'Discovery': 'Descoberta',
    'Lateral Movement': 'Movimentacao Lateral',
    'Collection': 'Coleta',
    'Command and Control': 'Comando e Controle',
    'Exfiltration': 'Exfiltracao',
    'Impact': 'Impacto',
    # Legacy name kept so pre-v20 bundles still translate.
    'Defense Evasion': 'Evasao de Defesas',
}

# Tactic ordering (kill chain / matrix column order, ATT&CK v20).
TACTIC_ORDER = {
    'reconnaissance': 1,
    'resource-development': 2,
    'initial-access': 3,
    'execution': 4,
    'persistence': 5,
    'privilege-escalation': 6,
    'stealth': 7,
    'defense-impairment': 8,
    'credential-access': 9,
    'discovery': 10,
    'lateral-movement': 11,
    'collection': 12,
    'command-and-control': 13,
    'exfiltration': 14,
    'impact': 15,
    # Legacy shortname kept so pre-v20 bundles still order correctly.
    'defense-evasion': 7,
}


def _get_mitre_id(obj):
    """Extract MITRE ID (e.g., T1566) from external_references."""
    for ref in obj.get('external_references', []):
        if ref.get('source_name') == 'mitre-attack':
            return ref.get('external_id', '')
    return ''


def _get_url(obj):
    """Extract ATT&CK URL from external_references."""
    for ref in obj.get('external_references', []):
        if ref.get('source_name') == 'mitre-attack':
            return ref.get('url', '')
    return ''


def _clean_description(desc):
    """Remove STIX citation references like (Citation: ...) from description."""
    return re.sub(r'\(Citation:[^)]*\)', '', desc).strip()


def _is_revoked_or_deprecated(obj):
    return obj.get('revoked', False), obj.get('x_mitre_deprecated', False)


class Command(BaseCommand):
    help = 'Ingestao de dados MITRE ATT&CK Enterprise (tactics, techniques, mitigations, groups, software, data sources)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--domain',
            type=str,
            default='enterprise',
            choices=sorted(DOMAIN_SOURCES.keys()),
            help='Dominio ATT&CK a ingerir: enterprise (padrao), ics ou mobile',
        )
        parser.add_argument(
            '--file',
            type=str,
            help='Caminho para o arquivo STIX local (opcional)',
        )
        parser.add_argument(
            '--url',
            type=str,
            help='URL do bundle STIX (sobrepoe o padrao do dominio)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Limpar taticas e tecnicas do dominio antes da ingestao. Os '
                 'findings existentes sao re-vinculados automaticamente pelo '
                 'MITRE ID apos a reconstrucao; IDs revogados/removidos ficam '
                 'sem vinculo. Sem esta flag, as linhas sao atualizadas no '
                 'lugar (PKs preservados) e os vinculos nunca quebram.',
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        clear = options.get('clear', False)
        self.domain = options.get('domain', 'enterprise')
        self.kill_chain = DOMAIN_SOURCES[self.domain]['kill_chain']
        self.source_url = options.get('url') or DOMAIN_SOURCES[self.domain]['url']

        self.stdout.write(self.style.MIGRATE_HEADING(
            f'Dominio: {self.domain} (kill_chain: {self.kill_chain})'
        ))

        # When clearing, snapshot how existing findings (Activities) are
        # tagged to this domain's techniques/tactics so we can re-link them to
        # the rebuilt rows by their stable MITRE ID. Without --clear the rows
        # are upserted in place (PKs preserved) and the links never break.
        saved_links = self._snapshot_activity_links() if clear else None
        if clear:
            self._clear_data()

        data = self._load_data(file_path)
        objects = data.get('objects', [])

        self.stdout.write(f'Total de objetos STIX: {len(objects)}')

        with transaction.atomic():
            stix_index = self._build_index(objects)
            self._ingest_tactics(stix_index)
            self._ingest_data_sources(stix_index)
            self._ingest_techniques(stix_index)
            self._ingest_mitigations(stix_index, objects)
            self._ingest_software(stix_index, objects)
            self._ingest_groups(stix_index, objects)
            self._build_search_index()
            if saved_links is not None:
                self._restore_activity_links(saved_links)

        self._print_stats()

    def _snapshot_activity_links(self):
        """Capture activity -> (technique mitre_id, tactic mitre_id) for this
        domain, so the links can be restored after a clear+rebuild."""
        techniques = dict(
            Activity.objects
            .filter(technique__domain=self.domain)
            .values_list('id', 'technique__mitre_id')
        )
        tactics = dict(
            Activity.objects
            .filter(tactic__domain=self.domain)
            .values_list('id', 'tactic__mitre_id')
        )
        return {'techniques': techniques, 'tactics': tactics}

    def _restore_activity_links(self, saved):
        """Re-link activities to the rebuilt technique/tactic rows by their
        stable MITRE ID. IDs that no longer exist (revoked/removed) are left
        unlinked and reported."""
        tech_by_mid = dict(
            MitreTechnique.objects.filter(domain=self.domain)
            .values_list('mitre_id', 'id')
        )
        tac_by_mid = dict(
            MitreTactic.objects.filter(domain=self.domain)
            .values_list('mitre_id', 'id')
        )

        def _relink(saved_map, lookup, field):
            relinked = missing = 0
            for act_id, mitre_id in saved_map.items():
                new_id = lookup.get(mitre_id)
                if new_id:
                    Activity.objects.filter(id=act_id).update(**{field: new_id})
                    relinked += 1
                else:
                    missing += 1
            return relinked, missing

        t_ok, t_miss = _relink(saved['techniques'], tech_by_mid, 'technique_id')
        ta_ok, ta_miss = _relink(saved['tactics'], tac_by_mid, 'tactic_id')
        self.stdout.write(
            f'  Re-vinculos de atividades: tecnicas {t_ok} (orfaos: {t_miss}), '
            f'taticas {ta_ok} (orfaos: {ta_miss}).'
        )

    def _clear_data(self):
        """Clear only the current domain's tactics and techniques. Shared
        objects (mitigations/groups/software/data sources) are re-upserted by
        the ingest and are not domain-scoped, so they are left untouched."""
        self.stdout.write(f'Limpando taticas e tecnicas do dominio "{self.domain}"...')
        MitreTechnique.objects.filter(domain=self.domain).delete()
        MitreTactic.objects.filter(domain=self.domain).delete()
        self.stdout.write(self.style.SUCCESS('Dados do dominio limpos com sucesso.'))

    def _load_data(self, file_path=None):
        if file_path:
            self.stdout.write(f'Carregando de arquivo local: {file_path}')
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)

        self.stdout.write(f'Baixando dados do MITRE ATT&CK...')
        self.stdout.write(f'URL: {self.source_url}')
        with urlopen(self.source_url) as response:
            raw = response.read().decode('utf-8')
        self.stdout.write(self.style.SUCCESS('Download concluido.'))
        return json.loads(raw)

    def _build_index(self, objects):
        """Build an index of STIX objects by type and ID."""
        index = {
            'tactics': [],
            'techniques': [],
            'mitigations': [],
            'groups': [],
            'malware': [],
            'tool': [],
            'data_sources': [],
            'data_components': [],
            'relationships': [],
            'by_stix_id': {},
        }

        for obj in objects:
            obj_type = obj.get('type', '')
            index['by_stix_id'][obj.get('id', '')] = obj

            if obj_type == 'x-mitre-tactic':
                index['tactics'].append(obj)
            elif obj_type == 'attack-pattern':
                index['techniques'].append(obj)
            elif obj_type == 'course-of-action':
                index['mitigations'].append(obj)
            elif obj_type == 'intrusion-set':
                index['groups'].append(obj)
            elif obj_type == 'malware':
                index['malware'].append(obj)
            elif obj_type == 'tool':
                index['tool'].append(obj)
            elif obj_type == 'x-mitre-data-source':
                index['data_sources'].append(obj)
            elif obj_type == 'x-mitre-data-component':
                index['data_components'].append(obj)
            elif obj_type == 'relationship':
                index['relationships'].append(obj)

        return index

    def _ingest_tactics(self, index):
        self.stdout.write('Ingerindo taticas...')
        if self.domain == 'ics':
            translations, order_map = ICS_TACTIC_TRANSLATIONS, ICS_TACTIC_ORDER
        else:
            translations, order_map = TACTIC_TRANSLATIONS, TACTIC_ORDER
        count = 0
        for obj in index['tactics']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id:
                continue

            short_name = obj.get('x_mitre_shortname', '')
            name = obj.get('name', '')

            MitreTactic.objects.update_or_create(
                mitre_id=mitre_id,
                defaults={
                    'domain': self.domain,
                    'stix_id': obj.get('id', ''),
                    'name': name,
                    'name_pt': translations.get(name, ''),
                    'short_name': short_name,
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                    'order': order_map.get(short_name, 99),
                },
            )
            count += 1
        self.stdout.write(self.style.SUCCESS(f'  {count} taticas processadas.'))

    def _ingest_data_sources(self, index):
        self.stdout.write('Ingerindo data sources...')
        ds_count = 0
        dc_count = 0

        # Data Sources
        for obj in index['data_sources']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id:
                continue

            MitreDataSource.objects.update_or_create(
                mitre_id=mitre_id,
                defaults={
                    'stix_id': obj.get('id', ''),
                    'name': obj.get('name', ''),
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                },
            )
            ds_count += 1

        # Data Components
        for obj in index['data_components']:
            stix_id = obj.get('id', '')
            ds_stix_id = obj.get('x_mitre_data_source_ref', '')
            if not ds_stix_id:
                continue

            try:
                data_source = MitreDataSource.objects.get(stix_id=ds_stix_id)
            except MitreDataSource.DoesNotExist:
                continue

            MitreDataComponent.objects.update_or_create(
                stix_id=stix_id,
                defaults={
                    'name': obj.get('name', ''),
                    'description': _clean_description(obj.get('description', '')),
                    'data_source': data_source,
                },
            )
            dc_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'  {ds_count} data sources e {dc_count} data components processados.'
        ))

    def _ingest_techniques(self, index):
        self.stdout.write('Ingerindo tecnicas...')

        # Build tactic shortname -> DB object mapping, scoped to this domain so
        # a technique never links to a tactic from another ATT&CK domain.
        tactic_map = {}
        for t in MitreTactic.objects.filter(domain=self.domain):
            tactic_map[t.short_name] = t

        # First pass: create all techniques (without parent relationships)
        count = 0
        for obj in index['techniques']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id:
                continue

            revoked, deprecated = _is_revoked_or_deprecated(obj)
            is_sub = obj.get('x_mitre_is_subtechnique', False)

            technique, _ = MitreTechnique.objects.update_or_create(
                mitre_id=mitre_id,
                defaults={
                    'domain': self.domain,
                    'stix_id': obj.get('id', ''),
                    'name': obj.get('name', ''),
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                    'is_subtechnique': is_sub,
                    'platforms': obj.get('x_mitre_platforms', []),
                    'detection': _clean_description(obj.get('x_mitre_detection', '') or ''),
                    'deprecated': deprecated,
                    'revoked': revoked,
                },
            )

            # Link tactics via kill_chain_phases (domain-specific kill chain)
            tactic_refs = []
            for phase in obj.get('kill_chain_phases', []):
                if phase.get('kill_chain_name') == self.kill_chain:
                    tactic = tactic_map.get(phase.get('phase_name'))
                    if tactic:
                        tactic_refs.append(tactic)

            if tactic_refs:
                technique.tactics.set(tactic_refs)

            # Link data sources via x_mitre_data_sources
            ds_names = obj.get('x_mitre_data_sources', [])
            if ds_names:
                ds_objects = []
                for ds_name in ds_names:
                    # Format: "Data Source Name: Component Name"
                    ds_base = ds_name.split(':')[0].strip()
                    try:
                        ds_obj = MitreDataSource.objects.get(name=ds_base)
                        ds_objects.append(ds_obj)
                    except MitreDataSource.DoesNotExist:
                        pass
                if ds_objects:
                    technique.data_sources.set(ds_objects)

            count += 1

        # Second pass: set parent relationships for subtechniques
        sub_count = 0
        for obj in index['techniques']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id or not obj.get('x_mitre_is_subtechnique', False):
                continue

            # Parent ID: T1566.001 -> parent is T1566
            parent_id = mitre_id.rsplit('.', 1)[0] if '.' in mitre_id else None
            if parent_id:
                try:
                    parent = MitreTechnique.objects.get(mitre_id=parent_id)
                    MitreTechnique.objects.filter(mitre_id=mitre_id).update(parent=parent)
                    sub_count += 1
                except MitreTechnique.DoesNotExist:
                    pass

        self.stdout.write(self.style.SUCCESS(
            f'  {count} tecnicas processadas ({sub_count} subtecnicas vinculadas).'
        ))

    def _ingest_mitigations(self, index, objects):
        self.stdout.write('Ingerindo mitigacoes...')
        count = 0

        for obj in index['mitigations']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id:
                continue

            mitigation, _ = MitreMitigation.objects.update_or_create(
                mitre_id=mitre_id,
                defaults={
                    'stix_id': obj.get('id', ''),
                    'name': obj.get('name', ''),
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                },
            )
            count += 1

        # Link mitigations to techniques via relationships
        rel_count = 0
        for rel in index['relationships']:
            if rel.get('relationship_type') != 'mitigates':
                continue

            source_stix = rel.get('source_ref', '')
            target_stix = rel.get('target_ref', '')

            try:
                mitigation = MitreMitigation.objects.get(stix_id=source_stix)
                technique = MitreTechnique.objects.get(stix_id=target_stix)
                mitigation.techniques.add(technique)
                rel_count += 1
            except (MitreMitigation.DoesNotExist, MitreTechnique.DoesNotExist):
                pass

        self.stdout.write(self.style.SUCCESS(
            f'  {count} mitigacoes processadas ({rel_count} vinculos com tecnicas).'
        ))

    def _ingest_software(self, index, objects):
        self.stdout.write('Ingerindo software...')
        count = 0

        for sw_type in ('malware', 'tool'):
            for obj in index[sw_type]:
                mitre_id = _get_mitre_id(obj)
                if not mitre_id:
                    continue

                sw, _ = MitreSoftware.objects.update_or_create(
                    mitre_id=mitre_id,
                    defaults={
                        'stix_id': obj.get('id', ''),
                        'name': obj.get('name', ''),
                        'aliases': obj.get('x_mitre_aliases', []) or obj.get('aliases', []),
                        'description': _clean_description(obj.get('description', '')),
                        'url': _get_url(obj),
                        'software_type': sw_type,
                        'platforms': obj.get('x_mitre_platforms', []),
                    },
                )
                count += 1

        # Link software to techniques via relationships
        rel_count = 0
        for rel in index['relationships']:
            if rel.get('relationship_type') != 'uses':
                continue

            source_stix = rel.get('source_ref', '')
            target_stix = rel.get('target_ref', '')

            # Software uses technique
            if source_stix.startswith(('malware--', 'tool--')) and target_stix.startswith('attack-pattern--'):
                try:
                    sw = MitreSoftware.objects.get(stix_id=source_stix)
                    technique = MitreTechnique.objects.get(stix_id=target_stix)
                    sw.techniques.add(technique)
                    rel_count += 1
                except (MitreSoftware.DoesNotExist, MitreTechnique.DoesNotExist):
                    pass

        self.stdout.write(self.style.SUCCESS(
            f'  {count} software processados ({rel_count} vinculos com tecnicas).'
        ))

    def _ingest_groups(self, index, objects):
        self.stdout.write('Ingerindo grupos...')
        count = 0

        for obj in index['groups']:
            mitre_id = _get_mitre_id(obj)
            if not mitre_id:
                continue

            group, _ = MitreGroup.objects.update_or_create(
                mitre_id=mitre_id,
                defaults={
                    'stix_id': obj.get('id', ''),
                    'name': obj.get('name', ''),
                    'aliases': obj.get('aliases', []),
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                },
            )
            count += 1

        # Link groups to techniques and software via relationships
        tech_count = 0
        sw_count = 0
        for rel in index['relationships']:
            if rel.get('relationship_type') != 'uses':
                continue

            source_stix = rel.get('source_ref', '')
            target_stix = rel.get('target_ref', '')

            if not source_stix.startswith('intrusion-set--'):
                continue

            try:
                group = MitreGroup.objects.get(stix_id=source_stix)
            except MitreGroup.DoesNotExist:
                continue

            # Group uses technique
            if target_stix.startswith('attack-pattern--'):
                try:
                    technique = MitreTechnique.objects.get(stix_id=target_stix)
                    group.techniques.add(technique)
                    tech_count += 1
                except MitreTechnique.DoesNotExist:
                    pass
            # Group uses software
            elif target_stix.startswith(('malware--', 'tool--')):
                try:
                    sw = MitreSoftware.objects.get(stix_id=target_stix)
                    group.software.add(sw)
                    sw_count += 1
                except MitreSoftware.DoesNotExist:
                    pass

        self.stdout.write(self.style.SUCCESS(
            f'  {count} grupos processados ({tech_count} vinculos tecnicas, {sw_count} vinculos software).'
        ))

    def _build_search_index(self):
        """Aggregate each technique's own text plus the names/aliases/
        descriptions of its correlated software, groups, mitigations and data
        sources into a lowercased search_index, so the nav search can match a
        technique by complementary info (e.g. a tool name like "bloodhound")."""
        self.stdout.write('Construindo indice de busca das tecnicas...')
        qs = MitreTechnique.objects.filter(domain=self.domain).prefetch_related(
            'software', 'groups', 'mitigations', 'data_sources',
        )
        count = 0
        for tech in qs:
            parts = [
                tech.mitre_id, tech.name, tech.name_pt,
                tech.description, tech.detection,
            ]
            parts.extend(tech.platforms or [])
            for sw in tech.software.all():
                parts.append(sw.name)
                parts.extend(sw.aliases or [])
                parts.append(sw.description)
            for grp in tech.groups.all():
                parts.append(grp.name)
                parts.extend(grp.aliases or [])
                parts.append(grp.description)
            for mit in tech.mitigations.all():
                parts.append(mit.name)
                parts.append(mit.description)
            for ds in tech.data_sources.all():
                parts.append(ds.name)

            text = ' '.join(p for p in parts if p).lower()
            # Collapse whitespace to keep the field compact.
            text = ' '.join(text.split())
            MitreTechnique.objects.filter(pk=tech.pk).update(search_index=text)
            count += 1
        self.stdout.write(self.style.SUCCESS(f'  {count} indices construidos.'))

    def _print_stats(self):
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write(self.style.SUCCESS('MITRE ATT&CK - Ingestao concluida!'))
        self.stdout.write('=' * 50)
        dq = {'domain': self.domain}
        self.stdout.write(f'  Dominio:         {self.domain}')
        self.stdout.write(f'  Taticas:         {MitreTactic.objects.filter(**dq).count()}')
        self.stdout.write(f'  Tecnicas:        {MitreTechnique.objects.filter(is_subtechnique=False, **dq).count()}')
        self.stdout.write(f'  Subtecnicas:     {MitreTechnique.objects.filter(is_subtechnique=True, **dq).count()}')
        self.stdout.write(f'  Mitigacoes:      {MitreMitigation.objects.count()}')
        self.stdout.write(f'  Grupos:          {MitreGroup.objects.count()}')
        self.stdout.write(f'  Software:        {MitreSoftware.objects.count()}')
        self.stdout.write(f'  Data Sources:    {MitreDataSource.objects.count()}')
        self.stdout.write(f'  Data Components: {MitreDataComponent.objects.count()}')
        self.stdout.write('=' * 50)
