"""Parse PPTX template files and extract slide layouts + placeholders."""
import copy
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


def parse_pptx_template(template):
    """Parse a PPTX template and extract slide layouts and placeholders.

    Creates PptxSlideLayout and PptxPlaceholderMapping records for each
    layout found in the template's slide masters.
    """
    from secmatrix.models import PptxSlideLayout, PptxPlaceholderMapping

    # Clear existing layouts for this template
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

                placeholders_data.append({
                    'idx': ph.placeholder_format.idx,
                    'name': ph.name or '',
                    'type': ph_type,
                    'left': ph.left,
                    'top': ph.top,
                    'width': ph.width,
                    'height': ph.height,
                })

            slide_layout = PptxSlideLayout.objects.create(
                template=template,
                master_name=master_name,
                master_index=master_idx,
                layout_name=layout_name,
                layout_index=layout_idx,
                placeholder_count=len(placeholders_data),
                placeholders_json=placeholders_data,
            )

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
    _save_progress(template, parsed=True, parse_stage='done')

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

            # For picture placeholders, insert a generated placeholder image
            if ph_type == 'PICTURE':
                img_stream = _create_placeholder_image(
                    f'[{ph_idx}] {ph_name}',
                    int(ph.width / 914400 * 72) if ph.width else 400,
                    int(ph.height / 914400 * 72) if ph.height else 300,
                )
                if img_stream:
                    ph.insert_picture(img_stream)
            else:
                ph.text = f'[{ph_idx}] {ph_name}\n({ph_type})'
        except Exception:
            pass

    output = BytesIO()
    source_prs.save(output)
    return output.getvalue()


def generate_layout_thumbnails(template):
    """Generate PNG thumbnails for each slide layout.

    Strategy: for each layout, create a single-slide PPTX using that layout,
    convert it to PNG via LibreOffice headless, and save the result.
    This ensures each layout gets its own accurate thumbnail.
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

    # Read the source PPTX bytes once
    template.file.open('rb')
    source_bytes = template.file.read()
    template.file.close()

    generated = 0

    # Update progress for thumbnail stage
    _save_progress(
        template,
        parse_stage='thumbnails', parse_total_layouts=len(layouts),
        parse_current_layout=0, parsed=False,
    )

    total = len(layouts)
    for idx, layout in enumerate(layouts):
        num = idx + 1
        print(f'Thumbnail {num} de {total}: {layout.layout_name}...', flush=True)

        try:
            # Build a single-slide PPTX for this layout
            single_pptx = _build_single_slide_pptx(source_bytes, idx)
            if not single_pptx:
                print(f'  ✗ Não foi possível criar PPTX para layout {idx}', flush=True)
                logger.warning(
                    f'Could not build PPTX for layout index {idx} '
                    f'({layout.layout_name})'
                )
                continue

            with tempfile.TemporaryDirectory() as tmpdir:
                # Save single-slide PPTX
                pptx_path = os.path.join(tmpdir, 'slide.pptx')
                with open(pptx_path, 'wb') as f:
                    f.write(single_pptx)

                # Use a unique UserInstallation dir to avoid LibreOffice lock issues
                user_install_dir = os.path.join(tmpdir, 'lo_profile')
                os.makedirs(user_install_dir, exist_ok=True)

                # Convert to PNG via LibreOffice (one at a time)
                cmd = (
                    f'{lo_bin} --headless --norestore '
                    f'-env:UserInstallation=file://{user_install_dir} '
                    f'--convert-to png --outdir {tmpdir} {pptx_path}'
                )
                result = subprocess.run(
                    cmd,
                    shell=True,
                    timeout=30,
                    capture_output=True,
                )

                if result.returncode != 0:
                    stderr = result.stderr.decode().strip()
                    print(f'  ✗ LibreOffice falhou: {stderr}', flush=True)
                    logger.warning(
                        f'LibreOffice conversion failed for layout '
                        f'{layout.layout_name}: {stderr}'
                    )
                    continue

                # Find the generated PNG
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
            print(f'  ✗ Timeout (30s)', flush=True)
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

    print(f'\nThumbnails gerados: {generated}/{total}', flush=True)
    logger.info(
        f'Generated {generated}/{total} thumbnails '
        f'for template {template.id}'
    )
