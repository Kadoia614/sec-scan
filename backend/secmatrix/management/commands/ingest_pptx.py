"""
Ingest a PPTX report template in a single step: upload, parse, and fully
auto-configure the component→layout mappings and the placeholder→data_field
links.

Usage:
    python manage.py ingest_pptx /path/to/template.pptx
    python manage.py ingest_pptx docs/samples/powerpoint/sample.pptx --name Default

This command is purpose-built for templates that follow *our* naming
convention (e.g. the sample at docs/samples/powerpoint/sample.pptx):

  * Slide LAYOUTS are named after their function ("Capa", "Conteudo - Texto",
    "Achado", ...). The LAYOUT_COMPONENTS table below says which report
    component(s) each layout serves.
  * Every placeholder is named "Rótulo (data_field)" — the data_field is read
    straight from the parenthesis. The three placeholders that are shared by
    several components ("Conteudo (texto)", "Imagem (chart/image)",
    "Texto da nota (caveat/note)") are resolved per component via the override
    tables below.

Anything that cannot be resolved is left unmapped and reported as a warning;
the command never guesses. Re-running creates a fresh template, mirroring the
admin upload flow (existing templates are deactivated unless --keep-existing).
"""
import os
import re
import traceback

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from secmatrix.models import (
    PptxTemplate, PptxComponentMapping, PptxPlaceholderMapping, PentestType,
)
from secmatrix.services.pptx_parser import (
    parse_pptx_template, generate_layout_thumbnails,
)
from secmatrix.services.pptx_generator import get_component_data_fields


# ---- our sample's convention: which component(s) each layout serves ----
# layout_name -> list of component_type
LAYOUT_COMPONENTS = {
    'Capa': ['cover'],
    'Divisor de Secao': ['findings_cover', 'timeline_cover', 'retest_cover'],
    'Encerramento': ['end'],
    'Conteudo - Texto': [
        'summary', 'scope', 'methodology', 'final_considerations', 'observations',
    ],
    'Conteudo - Imagem': [
        'severity_chart', 'attack_chain', 'timeline', 'findings_list',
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

# ---- per-component data_field for the placeholders SHARED across components ----
# 'Conteudo (texto)' in "Conteudo - Texto"
CONTENT_FIELD = {
    'summary': 'overview', 'scope': 'scope', 'methodology': 'methodology',
    'final_considerations': 'final_considerations', 'observations': 'observations',
}
# 'Imagem (chart/image)' in "Conteudo - Imagem"
IMAGE_FIELD = {
    'severity_chart': 'chart_image', 'attack_chain': 'chart_image',
    'timeline': 'timeline_image', 'findings_list': 'findings_list_image',
    'detection_chart': 'chart_image', 'detection_comparison': 'comparison_image',
    'detection_tool_efficacy': 'tool_efficacy_image',
    'detection_position_coverage': 'position_coverage_image',
}
# 'Texto da nota (caveat/note)' in "Evidencia - Nota"
NOTE_FIELD = {
    'evidence_note': 'evidence_text_content', 'caveat': 'caveat_description',
}

_PAREN = re.compile(r'\(([^)]+)\)')


def resolve_data_field(component_type, placeholder_name):
    """Return the data_field a placeholder should receive for a component.

    Generic rule: the data_field is whatever is inside the parenthesis of the
    placeholder name. The shared placeholders and the slide-number placeholder
    are special-cased.
    """
    if placeholder_name.startswith('Slide Number'):
        return ''  # the slide-number placeholder is never a data field
    if placeholder_name == 'Conteudo (texto)':
        return CONTENT_FIELD.get(component_type, '')
    if placeholder_name == 'Imagem (chart/image)':
        return IMAGE_FIELD.get(component_type, '')
    if placeholder_name == 'Texto da nota (caveat/note)':
        return NOTE_FIELD.get(component_type, '')
    m = _PAREN.search(placeholder_name or '')
    return m.group(1).strip() if m else ''


class Command(BaseCommand):
    help = (
        'Ingest a PPTX template end-to-end: upload, parse layouts/placeholders, '
        'then auto-configure component mappings and placeholder data fields.'
    )

    def add_arguments(self, parser):
        parser.add_argument('pptx_path', type=str, help='Path to the .pptx file')
        parser.add_argument(
            '--name', type=str, default='',
            help='Template name (default: the file name without extension)',
        )
        parser.add_argument(
            '--description', type=str, default='',
            help='Optional template description',
        )
        parser.add_argument(
            '--user', type=str, default='',
            help='Email of the user to record as uploader (optional)',
        )
        parser.add_argument(
            '--keep-existing', action='store_true',
            help='Do not deactivate other templates (default deactivates them)',
        )
        parser.add_argument(
            '--skip-thumbnails', action='store_true',
            help='Skip LibreOffice thumbnail generation',
        )

    def handle(self, *args, **opts):
        path = opts['pptx_path']
        if not os.path.isfile(path):
            raise CommandError(f'File not found: {path}')
        if not path.lower().endswith('.pptx'):
            raise CommandError('Only .pptx files are supported.')

        name = opts['name'] or os.path.splitext(os.path.basename(path))[0]
        self.verbosity = int(opts.get('verbosity', 1))
        uploader = self._resolve_user(opts['user'])

        size_kb = os.path.getsize(path) / 1024.0
        self._banner('PPTX INGEST')
        self._status(f'source file : {path} ({size_kb:.1f} KiB)')
        self._status(f'template    : {name!r}')
        self._status(f'uploader    : {uploader.email if uploader else "(none)"}')
        self._status(
            'other active templates: '
            + ('kept' if opts['keep_existing'] else 'will be deactivated')
        )

        # ---- 1. UPLOAD -----------------------------------------------------
        self._step(1, 'UPLOAD')
        if not opts['keep_existing']:
            n = PptxTemplate.objects.filter(enabled=True).update(enabled=False)
            self._status(f'deactivated {n} previously active template(s)')

        template = PptxTemplate.objects.create(
            name=name,
            description=opts['description'],
            uploaded_by=uploader,
        )
        with open(path, 'rb') as fh:
            template.file.save(os.path.basename(path), File(fh), save=True)
        self._ok(f'uploaded "{name}"  id={template.id}')
        self._status(f'stored at: {template.file.name}')

        # ---- 2. PARSE ------------------------------------------------------
        self._step(2, 'PARSE (layouts + placeholders)')
        try:
            # parser prints its own per-layout progress to stdout
            parse_pptx_template(template)
        except Exception as e:
            template.enabled = False
            template.save(update_fields=['enabled'])
            raise CommandError(
                f'Failed to parse template: {e}\n{traceback.format_exc()}'
            )
        layouts = list(template.slide_layouts.filter(enabled=True))
        total_ph = sum(len(L.placeholders_json or []) for L in layouts)
        self._ok(f'parsed {len(layouts)} layouts, {total_ph} placeholders total')
        if self.verbosity >= 2:
            for L in layouts:
                self._debug(
                    f'layout [{L.layout_index}] {L.layout_name!r} '
                    f'— {len(L.placeholders_json or [])} placeholders'
                )

        if opts['skip_thumbnails']:
            self._status('thumbnails: skipped (--skip-thumbnails)')
        else:
            self._status('generating thumbnails (LibreOffice)…')
            try:
                generate_layout_thumbnails(template)
                self._ok('thumbnails generated')
            except Exception as e:
                self._warn(f'thumbnails failed: {e}')

        template.parsed = True
        template.parse_stage = 'done'
        template.parse_pid = 0
        template.parse_error = ''
        template.save(update_fields=[
            'parsed', 'parse_stage', 'parse_pid', 'parse_error',
        ])

        # ---- 3 & 4. CONFIGURE LAYOUTS + PLACEHOLDERS -----------------------
        summary = self._configure(template, layouts)

        self._banner('SUMMARY')
        self._ok(f'component mappings : {summary["mappings"]}')
        self._ok(
            f'placeholder links  : {summary["placeholders"]} '
            f'({summary["mapped"]} mapped, '
            f'{summary["placeholders"] - summary["mapped"]} left blank)'
        )
        if summary['warnings']:
            self._status(f'warnings: {len(summary["warnings"])}')
            for w in summary['warnings']:
                self._warn(w)
        else:
            self._ok('no warnings — every resolved field is valid')
        self._ok(
            f'template "{template.name}" is ready'
            + ('' if opts['keep_existing'] else ' and active')
        )

    # ---- status / debug printing -------------------------------------
    def _banner(self, text):
        self.stdout.write('')
        self.stdout.write(self.style.MIGRATE_HEADING(f'=== {text} ==='))

    def _step(self, n, text):
        self.stdout.write('')
        self.stdout.write(self.style.MIGRATE_HEADING(f'[{n}/4] {text}'))

    def _status(self, text):
        self.stdout.write(f'  · {text}')

    def _ok(self, text):
        self.stdout.write(self.style.SUCCESS(f'  ✓ {text}'))

    def _warn(self, text):
        self.stdout.write(self.style.WARNING(f'  ! {text}'))

    def _debug(self, text):
        # only shown at -v 2 or higher
        self.stdout.write(f'      {text}')

    # ------------------------------------------------------------------
    def _resolve_user(self, email):
        if not email:
            return None
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.filter(email__iexact=email).first()
        if not user:
            self._warn(f'user {email!r} not found; leaving uploader empty')
        return user

    def _configure(self, template, layouts):
        """Create component mappings and placeholder data_field links."""
        layouts_by_name = {L.layout_name: L for L in layouts}
        warnings = []

        # Build the full component → layout plan, incl. dynamic pentest_type_*
        plan = []  # list of (component_type, layout_name)
        for layout_name, components in LAYOUT_COMPONENTS.items():
            for ct in components:
                plan.append((ct, layout_name))
        pentest_types = list(PentestType.objects.filter(enabled=True).order_by('name'))
        for pt in pentest_types:
            plan.append((f'pentest_type_{pt.slug}', PENTEST_TYPE_LAYOUT))

        # Warn about layouts present in the file but unknown to our convention
        known = set(LAYOUT_COMPONENTS) | {PENTEST_TYPE_LAYOUT, 'DEFAULT'}
        for name in layouts_by_name:
            if name not in known:
                warnings.append(f'layout {name!r} is not in the known convention; skipped')

        self._step(3, 'CONFIGURE component → layout mappings')
        self._status(
            f'{len(plan)} components planned '
            f'({len(plan) - len(pentest_types)} fixed + {len(pentest_types)} pentest types)'
        )

        n_cm = n_ph = n_mapped = 0
        ph_log = []  # deferred placeholder detail, printed in step 4
        with transaction.atomic():
            # fresh template, but stay idempotent if re-targeted
            PptxComponentMapping.objects.filter(template=template).delete()

            for component_type, layout_name in plan:
                layout = layouts_by_name.get(layout_name)
                if not layout:
                    self._warn(
                        f'{component_type} → layout {layout_name!r} MISSING; skipped'
                    )
                    warnings.append(
                        f'component {component_type!r} needs layout {layout_name!r}, '
                        f'which is missing from the file'
                    )
                    continue

                allowed = set(get_component_data_fields(component_type))
                cm = PptxComponentMapping.objects.create(
                    template=template, component_type=component_type,
                    slide_layout=layout, order=0,
                )
                n_cm += 1

                fields_here = []
                for ph in (layout.placeholders_json or []):
                    ph_name = ph.get('name', '')
                    field = resolve_data_field(component_type, ph_name)
                    if field and field not in allowed:
                        self._warn(
                            f'{component_type}: {field!r} (from {ph_name!r}) '
                            f'not valid for this component; left blank'
                        )
                        warnings.append(
                            f'{component_type}: field {field!r} from placeholder '
                            f'{ph_name!r} is not valid for this component; left unmapped'
                        )
                        field = ''
                    PptxPlaceholderMapping.objects.create(
                        component_mapping=cm,
                        placeholder_idx=ph['idx'],
                        placeholder_name=ph_name,
                        placeholder_type=ph.get('type', ''),
                        data_field=field,
                    )
                    n_ph += 1
                    if field:
                        n_mapped += 1
                        fields_here.append(field)
                    ph_log.append(
                        (component_type, ph['idx'], ph.get('type', ''), ph_name, field)
                    )

                self._status(
                    f'{component_type} → {layout_name!r}: '
                    f'{len(fields_here)}/{len(layout.placeholders_json or [])} fields'
                    + (f'  [{", ".join(fields_here)}]' if fields_here else '')
                )

        # Step 4: placeholder links (detailed dump at -v 2)
        self._step(4, 'CONFIGURE placeholder → data_field links')
        self._status(f'{n_ph} placeholder rows written, {n_mapped} with a data field')
        if self.verbosity >= 2:
            for ct, idx, ptype, pname, field in ph_log:
                tag = field if field else '— (blank)'
                self._debug(f'{ct:<28} idx={idx:<11} {ptype:<12} {pname!r} → {tag}')
        else:
            self._status('(run with -v 2 to list every placeholder link)')

        return {
            'mappings': n_cm, 'placeholders': n_ph, 'mapped': n_mapped,
            'warnings': warnings,
        }
