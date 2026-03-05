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
    MitreTactic, MitreTechnique, MitreMitigation,
    MitreGroup, MitreSoftware, MitreDataSource, MitreDataComponent,
)

logger = logging.getLogger(__name__)

MITRE_ATTACK_URL = (
    'https://raw.githubusercontent.com/mitre/cti/master/'
    'enterprise-attack/enterprise-attack.json'
)

# Portuguese translations for the 14 Enterprise ATT&CK tactics
TACTIC_TRANSLATIONS = {
    'Reconnaissance': 'Reconhecimento',
    'Resource Development': 'Desenvolvimento de Recursos',
    'Initial Access': 'Acesso Inicial',
    'Execution': 'Execucao',
    'Persistence': 'Persistencia',
    'Privilege Escalation': 'Escalacao de Privilegios',
    'Defense Evasion': 'Evasao de Defesas',
    'Credential Access': 'Acesso a Credenciais',
    'Discovery': 'Descoberta',
    'Lateral Movement': 'Movimentacao Lateral',
    'Collection': 'Coleta',
    'Command and Control': 'Comando e Controle',
    'Exfiltration': 'Exfiltracao',
    'Impact': 'Impacto',
}

# Tactic ordering (kill chain order)
TACTIC_ORDER = {
    'reconnaissance': 1,
    'resource-development': 2,
    'initial-access': 3,
    'execution': 4,
    'persistence': 5,
    'privilege-escalation': 6,
    'defense-evasion': 7,
    'credential-access': 8,
    'discovery': 9,
    'lateral-movement': 10,
    'collection': 11,
    'command-and-control': 12,
    'exfiltration': 13,
    'impact': 14,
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
            '--file',
            type=str,
            help='Caminho para o arquivo enterprise-attack.json local (opcional)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Limpar todos os dados MITRE existentes antes da ingestao',
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        clear = options.get('clear', False)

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

        self._print_stats()

    def _clear_data(self):
        self.stdout.write('Limpando dados MITRE existentes...')
        MitreDataComponent.objects.all().delete()
        MitreDataSource.objects.all().delete()
        MitreGroup.objects.all().delete()
        MitreSoftware.objects.all().delete()
        MitreMitigation.objects.all().delete()
        MitreTechnique.objects.all().delete()
        MitreTactic.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('Dados limpos com sucesso.'))

    def _load_data(self, file_path=None):
        if file_path:
            self.stdout.write(f'Carregando de arquivo local: {file_path}')
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)

        self.stdout.write(f'Baixando dados do MITRE ATT&CK...')
        self.stdout.write(f'URL: {MITRE_ATTACK_URL}')
        with urlopen(MITRE_ATTACK_URL) as response:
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
                    'stix_id': obj.get('id', ''),
                    'name': name,
                    'name_pt': TACTIC_TRANSLATIONS.get(name, ''),
                    'short_name': short_name,
                    'description': _clean_description(obj.get('description', '')),
                    'url': _get_url(obj),
                    'order': TACTIC_ORDER.get(short_name, 99),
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

        # Build tactic shortname -> DB object mapping
        tactic_map = {}
        for t in MitreTactic.objects.all():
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

            # Link tactics via kill_chain_phases
            tactic_refs = []
            for phase in obj.get('kill_chain_phases', []):
                if phase.get('kill_chain_name') == 'mitre-attack':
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

    def _print_stats(self):
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write(self.style.SUCCESS('MITRE ATT&CK - Ingestao concluida!'))
        self.stdout.write('=' * 50)
        self.stdout.write(f'  Taticas:         {MitreTactic.objects.count()}')
        self.stdout.write(f'  Tecnicas:        {MitreTechnique.objects.filter(is_subtechnique=False).count()}')
        self.stdout.write(f'  Subtecnicas:     {MitreTechnique.objects.filter(is_subtechnique=True).count()}')
        self.stdout.write(f'  Mitigacoes:      {MitreMitigation.objects.count()}')
        self.stdout.write(f'  Grupos:          {MitreGroup.objects.count()}')
        self.stdout.write(f'  Software:        {MitreSoftware.objects.count()}')
        self.stdout.write(f'  Data Sources:    {MitreDataSource.objects.count()}')
        self.stdout.write(f'  Data Components: {MitreDataComponent.objects.count()}')
        self.stdout.write('=' * 50)
