"""
Ingest a PPTX report template in a single step: upload, parse, and fully
auto-configure the component→layout mappings and the placeholder→data_field
links.

Usage:
    python manage.py ingest_pptx /path/to/template.pptx
    python manage.py ingest_pptx docs/samples/powerpoint/sample.pptx --name Default

This command is built for templates that follow *our* naming convention
(e.g. the sample at docs/samples/powerpoint/sample.pptx):

  * Slide LAYOUTS are named after their function ("Capa", "Conteudo - Texto",
    "Achado", ...). The LAYOUT_COMPONENTS table (in services/pptx_automatch.py)
    says which report component(s) each layout serves.
    When the exact convention name is not in the file, the command falls back
    to the alternatives in LAYOUT_ALIASES (plain names or '*' prefix patterns,
    e.g. "Capa" → "cover" / "cover*") and, for the per-type layouts, to a
    "tipo"/"type" + type-name keyword search (e.g. "Tipo - Web (light)"). When
    more than one layout matches, the first one in the file's listing is used.
  * Every placeholder is named "Rótulo (data_field)" — the data_field is read
    straight from the parenthesis. When a placeholder does NOT carry that
    parenthesis, its label is matched against PLACEHOLDER_ALIASES (restricted to
    the fields valid for the component), with a picture placeholder falling back
    to the component's sole image field.

The matching rules live in secmatrix.services.pptx_automatch and are shared
with the UI upload path, so a template uploaded in the admin is auto-matched the
same way (there, only components without a mapping yet are filled in).

Re-running creates a fresh template, mirroring the admin upload flow (existing
templates are deactivated unless --keep-existing).
"""
import os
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
from secmatrix.services.pptx_automatch import (
    build_plan, resolve_data_field, _norm,
)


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
        """Create component mappings and placeholder data_field links.

        Uses the shared auto-match rules (secmatrix.services.pptx_automatch):
        layouts are matched to the expected convention name first; when that is
        absent, the alternatives in LAYOUT_ALIASES (and, for pentest types, a
        'tipo'/'type' + name keyword search) are tried, preferring the first
        matching layout in the file's listing. Placeholder data_fields come from
        the '(data_field)' parenthesis, or — when absent — from the placeholder
        label matched against PLACEHOLDER_ALIASES.
        """
        warnings = []
        used_layout_ids = set()  # layouts actually bound to a component

        pentest_types = list(
            PentestType.objects.filter(enabled=True).order_by('name')
        )
        plan = build_plan(layouts, pentest_types)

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

            for component_type, layout_name, layout, matched_pattern in plan:
                if not layout:
                    self._warn(
                        f'{component_type} → layout {layout_name!r} '
                        f'(or an alternative) MISSING; skipped'
                    )
                    warnings.append(
                        f'component {component_type!r} needs layout {layout_name!r} '
                        f'(or an alternative), which is missing from the file'
                    )
                    continue
                used_layout_ids.add(layout.id)

                allowed = set(get_component_data_fields(component_type))
                cm = PptxComponentMapping.objects.create(
                    template=template, component_type=component_type,
                    slide_layout=layout, order=0,
                )
                n_cm += 1

                fields_here = []
                for ph in (layout.placeholders_json or []):
                    ph_name = ph.get('name', '')
                    field, via = resolve_data_field(component_type, ph, allowed)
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
                        (component_type, ph['idx'], ph.get('type', ''),
                         ph_name, field, via)
                    )

                # Note when a layout was matched via an alternative name.
                via_layout = ''
                if _norm(layout.layout_name) != _norm(layout_name):
                    via_layout = f' (via {matched_pattern})' if matched_pattern else ''
                self._status(
                    f'{component_type} → {layout.layout_name!r}{via_layout}: '
                    f'{len(fields_here)}/{len(layout.placeholders_json or [])} fields'
                    + (f'  [{", ".join(fields_here)}]' if fields_here else '')
                )

        # Warn about layouts present in the file that no component ended up
        # using (neither by exact name nor by any alternative). The built-in
        # 'DEFAULT' / blank layout is never expected to map to a component.
        for L in layouts:
            if L.id in used_layout_ids:
                continue
            if _norm(L.layout_name) in ('default', ''):
                continue
            warnings.append(
                f'layout {L.layout_name!r} is not used by any component; skipped'
            )

        # Step 4: placeholder links (detailed dump at -v 2)
        self._step(4, 'CONFIGURE placeholder → data_field links')
        self._status(f'{n_ph} placeholder rows written, {n_mapped} with a data field')
        if self.verbosity >= 2:
            for ct, idx, ptype, pname, field, via in ph_log:
                tag = field if field else '— (blank)'
                note = f'  (via {via})' if (field and via) else ''
                self._debug(
                    f'{ct:<28} idx={idx:<11} {ptype:<12} {pname!r} → {tag}{note}'
                )
        else:
            self._status('(run with -v 2 to list every placeholder link)')

        return {
            'mappings': n_cm, 'placeholders': n_ph, 'mapped': n_mapped,
            'warnings': warnings,
        }
