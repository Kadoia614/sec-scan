"""Parse PPTX template files and extract slide layouts + placeholders."""
import copy
import hashlib
import logging
import os
import shutil
import subprocess
import tempfile
import zipfile
from io import BytesIO
from lxml import etree

from pptx import Presentation
from pptx.util import Emu

from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)

# Map python-pptx placeholder type enum values to readable strings
PLACEHOLDER_TYPE_MAP = {
    0: 'TITLE',
    1: 'BODY',
    2: 'CENTER_TITLE',
    3: 'SUBTITLE',
    4: 'DATE',
    5: 'SLIDE_NUMBER',
    6: 'FOOTER',
    7: 'HEADER',
    8: 'OBJECT',
    9: 'CHART',
    10: 'TABLE',
    11: 'CLIP_ART',
    12: 'ORG_CHART',
    13: 'MEDIA_CLIP',
    14: 'MIXED',
    15: 'BITMAP',
    18: 'PICTURE',
}


_PROGRESS_FIELDS = {
    'parse_stage', 'parse_total_layouts', 'parse_current_layout',
    'parse_pid', 'parse_error',
}


def _save_progress(template, **kwargs):
    """Save progress fields, falling back gracefully if columns don't exist yet."""
    for k, v in kwargs.items():
        setattr(template, k, v)
    try:
        template.save(update_fields=list(kwargs.keys()))
    except Exception:
        fallback = {k: v for k, v in kwargs.items() if k not in _PROGRESS_FIELDS}
        if fallback:
            try:
                template.save(update_fields=list(fallback.keys()))
            except Exception:
                pass


def _measure_text_capacity(ph):
    """Measure a text placeholder's capacity using its actual font properties.

    Reads font size, line spacing, and internal margins from the placeholder,
    then calculates how many lines and characters per line fit.

    Returns dict with: font_size_pt, line_spacing_pt, chars_per_line, max_lines
    """
    from pptx.util import Pt, Emu
    from lxml import etree

    result = {
        'font_size_pt': 0,
        'line_spacing_pt': 0,
        'chars_per_line': 0,
        'max_lines': 0,
    }

    if not ph.width or not ph.height:
        return result

    # --- Extract font size ---
    # Try from first run, then first paragraph default, then placeholder default
    font_size_emu = 0

    # Check runs in existing paragraphs
    if ph.has_text_frame:
        tf = ph.text_frame

        # Try first paragraph's first run
        for para in tf.paragraphs:
            for run in para.runs:
                if run.font.size:
                    font_size_emu = run.font.size
                    break
            if font_size_emu:
                break

        # Try paragraph-level default (defRPr)
        if not font_size_emu:
            for para in tf.paragraphs:
                p_xml = para._p
                defRPr = p_xml.find(
                    './/{http://schemas.openxmlformats.org/drawingml/2006/main}defRPr'
                )
                if defRPr is not None:
                    sz = defRPr.get('sz')
                    if sz:
                        font_size_emu = int(sz) * 12700 // 100  # hundredths of pt to EMU
                        break

    # Try placeholder-level default from XML (lstStyle or bodyPr)
    if not font_size_emu:
        try:
            sp_xml = ph._element
            for rpr in sp_xml.iter(
                '{http://schemas.openxmlformats.org/drawingml/2006/main}defRPr'
            ):
                sz = rpr.get('sz')
                if sz:
                    font_size_emu = int(sz) * 12700 // 100
                    break
        except Exception:
            pass

    # Fallback: 18pt (common PPTX body default)
    if not font_size_emu:
        font_size_emu = Pt(18)

    font_size_pt = font_size_emu / 12700
    result['font_size_pt'] = round(font_size_pt, 1)

    # --- Extract line spacing ---
    line_spacing_factor = 1.15  # default PowerPoint line spacing

    if ph.has_text_frame:
        for para in ph.text_frame.paragraphs:
            pf = para._p.find(
                '{http://schemas.openxmlformats.org/drawingml/2006/main}pPr'
            )
            if pf is not None:
                lnSpc = pf.find(
                    '{http://schemas.openxmlformats.org/drawingml/2006/main}lnSpc'
                )
                if lnSpc is not None:
                    spcPct = lnSpc.find(
                        '{http://schemas.openxmlformats.org/drawingml/2006/main}spcPct'
                    )
                    if spcPct is not None:
                        val = spcPct.get('val')
                        if val:
                            line_spacing_factor = int(val) / 100000.0
                            break
                    spcPts = lnSpc.find(
                        '{http://schemas.openxmlformats.org/drawingml/2006/main}spcPts'
                    )
                    if spcPts is not None:
                        val = spcPts.get('val')
                        if val:
                            # Absolute spacing in hundredths of a point
                            line_spacing_factor = (int(val) / 100.0) / font_size_pt
                            break

    line_height_pt = font_size_pt * line_spacing_factor
    result['line_spacing_pt'] = round(line_height_pt, 1)

    # --- Extract internal margins ---
    # bodyPr has lIns, tIns, rIns, bIns (in EMU)
    l_ins = 91440   # default ~0.1 inch
    r_ins = 91440
    t_ins = 45720   # default ~0.05 inch
    b_ins = 45720

    if ph.has_text_frame:
        try:
            bodyPr = ph.text_frame._txBody.find(
                '{http://schemas.openxmlformats.org/drawingml/2006/main}bodyPr'
            )
            if bodyPr is not None:
                if bodyPr.get('lIns') is not None:
                    l_ins = int(bodyPr.get('lIns'))
                if bodyPr.get('rIns') is not None:
                    r_ins = int(bodyPr.get('rIns'))
                if bodyPr.get('tIns') is not None:
                    t_ins = int(bodyPr.get('tIns'))
                if bodyPr.get('bIns') is not None:
                    b_ins = int(bodyPr.get('bIns'))
        except Exception:
            pass

    # --- Calculate capacity ---
    usable_width_emu = ph.width - l_ins - r_ins
    usable_height_emu = ph.height - t_ins - b_ins

    # Apply safety margins: 80% height (paragraph spacing, bullet wrapping, etc.), 85% width
    safe_width_emu = int(usable_width_emu * 0.85)
    safe_height_emu = int(usable_height_emu * 0.80)

    # Average character width: ~60% of font size for proportional fonts
    # (accounts for bullet prefixes, inline code with monospace, wider chars)
    avg_char_width_pt = font_size_pt * 0.60
    avg_char_width_emu = int(avg_char_width_pt * 12700)

    if avg_char_width_emu > 0 and safe_width_emu > 0:
        result['chars_per_line'] = max(int(safe_width_emu / avg_char_width_emu), 10)

    line_height_emu = int(line_height_pt * 12700)
    if line_height_emu > 0 and safe_height_emu > 0:
        result['max_lines'] = max(int(safe_height_emu / line_height_emu), 2)

    return result


def parse_pptx_template(template):
    """Parse a PPTX template and extract slide layouts and placeholders.

    Creates PptxSlideLayout and PptxPlaceholderMapping records for each
    layout found in the template's slide masters.

    Preserves existing component mapping configurations by matching
    layouts by name and restoring data_field assignments by placeholder_idx.
    """
    from secmatrix.models import PptxSlideLayout, PptxComponentMapping, PptxPlaceholderMapping

    # --- Save existing configuration before deleting ---
    saved_configs = {}  # component_type → {layout_name, mappings: {ph_idx: data_field}}
    for cm in PptxComponentMapping.objects.filter(
        template=template, enabled=True,
    ).select_related('slide_layout').prefetch_related('placeholder_mappings'):
        ph_map = {}
        for pm in cm.placeholder_mappings.filter(enabled=True):
            if pm.data_field:
                ph_map[pm.placeholder_idx] = pm.data_field
        saved_configs[cm.component_type] = {
            'layout_name': cm.slide_layout.layout_name,
            'placeholder_fields': ph_map,
        }

    if saved_configs:
        print(f'Configurações salvas para restauração: {list(saved_configs.keys())}', flush=True)

    # Save existing layout hashes + thumbnails for change detection
    saved_hashes = {}  # layout_name → {hash, thumbnail}
    for sl in PptxSlideLayout.objects.filter(template=template, enabled=True):
        if sl.layout_hash:
            saved_hashes[sl.layout_name] = {
                'hash': sl.layout_hash,
                'thumbnail': sl.thumbnail.name if sl.thumbnail else '',
            }

    # Clear existing layouts and mappings for this template
    PptxComponentMapping.objects.filter(template=template).delete()
    PptxSlideLayout.objects.filter(template=template).delete()

    template.file.open('rb')
    prs = Presentation(template.file)
    template.file.close()

    # Extract slide dimensions
    template.slide_width = prs.slide_width
    template.slide_height = prs.slide_height

    # Count total layouts for progress tracking
    total_layouts = sum(
        len(list(master.slide_layouts)) for master in prs.slide_masters
    )
    _save_progress(
        template,
        slide_width=prs.slide_width, slide_height=prs.slide_height,
        parse_stage='layouts', parse_total_layouts=total_layouts, parse_current_layout=0,
    )

    print(f'Extraindo {total_layouts} layouts...', flush=True)
    current = 0
    for master_idx, master in enumerate(prs.slide_masters):
        master_name = master.name or f'Slide Master {master_idx + 1}'

        for layout_idx, layout in enumerate(master.slide_layouts):
            layout_name = layout.name or f'Layout {layout_idx + 1}'

            # Extract placeholder info
            placeholders_data = []
            for ph in layout.placeholders:
                ph_type_int = ph.placeholder_format.type
                ph_type = PLACEHOLDER_TYPE_MAP.get(
                    ph_type_int, f'UNKNOWN_{ph_type_int}'
                ) if ph_type_int is not None else 'UNKNOWN'

                ph_data = {
                    'idx': ph.placeholder_format.idx,
                    'name': ph.name or '',
                    'type': ph_type,
                    'left': ph.left,
                    'top': ph.top,
                    'width': ph.width,
                    'height': ph.height,
                }

                # For text placeholders, measure actual text capacity
                if ph_type not in ('PICTURE', 'CHART', 'TABLE', 'MEDIA_CLIP'):
                    capacity = _measure_text_capacity(ph)
                    ph_data.update(capacity)

                placeholders_data.append(ph_data)

            # Compute SHA256 fingerprint from layout XML
            layout_xml = etree.tostring(layout._element, method='c14n2')
            layout_hash = hashlib.sha256(layout_xml).hexdigest()

            slide_layout = PptxSlideLayout.objects.create(
                template=template,
                master_name=master_name,
                master_index=master_idx,
                layout_name=layout_name,
                layout_index=layout_idx,
                placeholder_count=len(placeholders_data),
                placeholders_json=placeholders_data,
                layout_hash=layout_hash,
            )

            # Restore thumbnail if layout hash unchanged
            old = saved_hashes.get(layout_name)
            if old and old['hash'] == layout_hash and old['thumbnail']:
                slide_layout.thumbnail.name = old['thumbnail']
                slide_layout.save(update_fields=['thumbnail'])

            # Create placeholder mapping records
            for ph_data in placeholders_data:
                PptxPlaceholderMapping.objects.create(
                    slide_layout=slide_layout,
                    placeholder_idx=ph_data['idx'],
                    placeholder_name=ph_data['name'],
                    placeholder_type=ph_data['type'],
                )

            current += 1
            print(f'  Layout {current} de {total_layouts}: {layout_name}', flush=True)
            _save_progress(template, parse_current_layout=current)

    print(f'Layouts extraídos: {current}/{total_layouts}', flush=True)

    # --- Restore saved component mapping configurations ---
    if saved_configs:
        # Build layout lookup by name
        new_layouts_by_name = {}
        for sl in PptxSlideLayout.objects.filter(template=template, enabled=True):
            new_layouts_by_name[sl.layout_name] = sl

        restored = 0
        for comp_type, config in saved_configs.items():
            layout = new_layouts_by_name.get(config['layout_name'])
            if not layout:
                print(f'  ⚠ Layout "{config["layout_name"]}" não encontrado para {comp_type}', flush=True)
                continue

            # Recreate component mapping
            cm = PptxComponentMapping.objects.create(
                template=template,
                component_type=comp_type,
                slide_layout=layout,
            )

            # Create placeholder mappings and restore data_field assignments
            for ph in layout.placeholders_json or []:
                data_field = config['placeholder_fields'].get(ph['idx'], '')
                PptxPlaceholderMapping.objects.create(
                    component_mapping=cm,
                    placeholder_idx=ph['idx'],
                    placeholder_name=ph.get('name', ''),
                    placeholder_type=ph.get('type', ''),
                    data_field=data_field,
                )

            restored += 1
            print(f'  ✓ Restaurado: {comp_type} → {config["layout_name"]}', flush=True)

        print(f'Configurações restauradas: {restored}/{len(saved_configs)}', flush=True)

    # --- Auto-match any component that still has no mapping defined ---
    # Fills gaps only (only_missing=True), so restored/manual configurations are
    # never overwritten. On a fresh upload this maps the whole template; on a
    # re-parse it just completes the components left unconfigured.
    try:
        from secmatrix.services.pptx_automatch import auto_match
        auto = auto_match(
            template, only_missing=True,
            log=lambda m: print(f'  ⟲ auto-match: {m}', flush=True),
        )
        if auto['created']:
            print(
                f'Auto-match: {auto["created"]} component(s) mapped '
                f'({auto["mapped"]} placeholder field(s) filled)',
                flush=True,
            )
        for w in auto['warnings']:
            print(f'  ⚠ auto-match: {w}', flush=True)
    except Exception as e:
        # Auto-match is best-effort; never fail the parse because of it.
        print(f'  ⚠ auto-match skipped: {e}', flush=True)
        logger.warning('PPTX auto-match failed for template %s: %s', template.id, e)

    _save_progress(template, parsed=True, parse_stage='done', parse_error='')

    logger.info(
        f'Parsed PPTX template {template.id}: '
        f'{template.slide_layouts.count()} layouts extracted'
    )
    return template


def _find_libreoffice():
    """Find the LibreOffice binary path."""
    for candidate in ['libreoffice', 'soffice', '/usr/bin/libreoffice',
                       '/usr/bin/soffice', '/opt/libreoffice/program/soffice']:
        if shutil.which(candidate):
            return candidate
    return None


def _create_placeholder_image(label, width=400, height=300):
    """Create a simple PNG placeholder image with a label text."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None

    width = max(width, 100)
    height = max(height, 80)
    img = Image.new('RGB', (width, height), color=(45, 45, 55))
    draw = ImageDraw.Draw(img)

    # Draw border
    draw.rectangle(
        [(2, 2), (width - 3, height - 3)],
        outline=(100, 100, 120), width=2,
    )

    # Draw diagonal cross
    draw.line([(2, 2), (width - 3, height - 3)], fill=(70, 70, 85), width=1)
    draw.line([(width - 3, 2), (2, height - 3)], fill=(70, 70, 85), width=1)

    # Draw text
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (width - tw) // 2
    y = (height - th) // 2

    # Background for text
    draw.rectangle(
        [(x - 6, y - 4), (x + tw + 6, y + th + 4)],
        fill=(30, 30, 40),
    )
    draw.text((x, y), label, fill=(180, 180, 200), font=font)

    buf = BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf


def _build_single_slide_pptx(source_pptx_bytes, layout_index):
    """Build a PPTX with a single slide using the given layout index.

    Manipulates the PPTX XML directly to create a presentation with
    exactly one slide based on the specified layout from the source.
    """
    source_prs = Presentation(BytesIO(source_pptx_bytes))

    # Flatten all layouts across masters in order
    all_layouts = []
    for master in source_prs.slide_masters:
        for layout in master.slide_layouts:
            all_layouts.append(layout)

    if layout_index >= len(all_layouts):
        return None

    target_layout = all_layouts[layout_index]

    # Remove all existing slides from the source presentation
    # and add a single slide with the target layout
    while len(source_prs.slides) > 0:
        rId = source_prs.slides._sldIdLst[0].rId
        source_prs.part.drop_rel(rId)
        del source_prs.slides._sldIdLst[0]

    # Add single slide with the target layout
    slide = source_prs.slides.add_slide(target_layout)

    # Fill each placeholder with its name for visual identification
    for ph in slide.placeholders:
        try:
            ph_name = ph.name or f'Placeholder {ph.placeholder_format.idx}'
            ph_idx = ph.placeholder_format.idx
            ph_type_int = ph.placeholder_format.type
            ph_type = PLACEHOLDER_TYPE_MAP.get(ph_type_int, 'UNKNOWN')

            # For image-capable placeholders, insert a generated placeholder image
            if ph_type in ('PICTURE', 'CHART', 'OBJECT', 'CLIP_ART', 'BITMAP'):
                img_stream = _create_placeholder_image(
                    f'[{ph_idx}] {ph_name}',
                    int(ph.width / 914400 * 72) if ph.width else 400,
                    int(ph.height / 914400 * 72) if ph.height else 300,
                )
                if img_stream:
                    ph.insert_picture(img_stream)
            else:
                # Small placeholders: show only index
                # Threshold: width < 2 inches or height < 0.5 inches
                w_inches = (ph.width or 0) / 914400
                h_inches = (ph.height or 0) / 914400
                if w_inches < 2 or h_inches < 0.5:
                    ph.text = f'[{ph_idx}]'
                else:
                    ph.text = f'[{ph_idx}] {ph_name} ({ph_type})'
        except Exception:
            pass

    output = BytesIO()
    source_prs.save(output)
    return output.getvalue()


def generate_layout_thumbnails(template):
    """Generate PNG thumbnails for each slide layout.

    Strategy: for each layout, create a single-slide PPTX using that layout,
    convert it to PNG via LibreOffice headless, and save the result.
    """
    from secmatrix.models import PptxSlideLayout

    lo_bin = _find_libreoffice()
    if not lo_bin:
        logger.warning(
            'LibreOffice not found — skipping thumbnail generation. '
            'Install libreoffice-impress for thumbnail support.'
        )
        return

    layouts = list(
        PptxSlideLayout.objects.filter(template=template, enabled=True)
        .order_by('master_index', 'layout_index')
    )

    if not layouts:
        logger.warning(f'No layouts found for template {template.id}')
        return

    template.file.open('rb')
    source_bytes = template.file.read()
    template.file.close()

    generated = 0

    _save_progress(
        template,
        parse_stage='thumbnails', parse_total_layouts=len(layouts),
        parse_current_layout=0, parsed=False,
    )

    total = len(layouts)
    skipped = 0
    for idx, layout in enumerate(layouts):
        num = idx + 1

        # Skip if layout hash unchanged and thumbnail already exists
        if layout.layout_hash and layout.thumbnail:
            print(f'Thumbnail {num} de {total}: {layout.layout_name}... ✓ sem alteração', flush=True)
            skipped += 1
            _save_progress(template, parse_current_layout=num)
            continue

        print(f'Thumbnail {num} de {total}: {layout.layout_name}...', flush=True)

        try:
            single_pptx = _build_single_slide_pptx(source_bytes, idx)
            if not single_pptx:
                print(f'  ✗ Não foi possível criar PPTX para layout {idx}', flush=True)
                logger.warning(
                    f'Could not build PPTX for layout index {idx} '
                    f'({layout.layout_name})'
                )
                continue

            with tempfile.TemporaryDirectory() as tmpdir:
                pptx_path = os.path.join(tmpdir, 'slide.pptx')
                with open(pptx_path, 'wb') as f:
                    f.write(single_pptx)

                user_install_dir = os.path.join(tmpdir, 'lo_profile')
                os.makedirs(user_install_dir, exist_ok=True)

                cmd = (
                    f'{lo_bin} --headless --norestore '
                    f'-env:UserInstallation=file://{user_install_dir} '
                    f'--convert-to png --outdir {tmpdir} {pptx_path}'
                )
                result = subprocess.run(
                    cmd, shell=True, timeout=60, capture_output=True,
                )

                if result.returncode != 0:
                    stderr = result.stderr.decode().strip()
                    print(f'  ✗ LibreOffice falhou: {stderr}', flush=True)
                    logger.warning(
                        f'LibreOffice conversion failed for layout '
                        f'{layout.layout_name}: {stderr}'
                    )
                    continue

                png_files = [
                    f for f in os.listdir(tmpdir) if f.endswith('.png')
                ]
                if not png_files:
                    print(f'  ✗ Nenhum PNG gerado', flush=True)
                    logger.warning(
                        f'No PNG generated for layout {layout.layout_name}'
                    )
                    continue

                png_path = os.path.join(tmpdir, png_files[0])
                with open(png_path, 'rb') as f:
                    png_data = f.read()

                filename = f'layout_{template.id}_{layout.id}.png'
                layout.thumbnail.save(
                    filename, ContentFile(png_data), save=True,
                )
                generated += 1
                print(f'  ✓ OK', flush=True)

        except subprocess.TimeoutExpired:
            print(f'  ✗ Timeout (60s)', flush=True)
            logger.warning(
                f'LibreOffice timed out for layout {layout.layout_name}'
            )
        except Exception as e:
            print(f'  ✗ Erro: {e}', flush=True)
            logger.warning(
                f'Failed to generate thumbnail for layout '
                f'{layout.layout_name}: {e}'
            )
        finally:
            _save_progress(template, parse_current_layout=num)

    print(f'\nThumbnails gerados: {generated}/{total} (reutilizados: {skipped})', flush=True)
    logger.info(
        f'Generated {generated}/{total} thumbnails '
        f'for template {template.id}'
    )
