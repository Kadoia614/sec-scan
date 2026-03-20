"""Parse PPTX template files and extract slide layouts + placeholders."""
import logging
import os
import subprocess
import tempfile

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

    template.parsed = True
    template.save()

    logger.info(
        f'Parsed PPTX template {template.id}: '
        f'{template.slide_layouts.count()} layouts extracted'
    )
    return template


def generate_layout_thumbnails(template):
    """Generate PNG thumbnails for each slide layout using LibreOffice.

    Uses LibreOffice headless to convert the PPTX to images, then maps
    each image to the corresponding slide layout.
    """
    from secmatrix.models import PptxSlideLayout

    layouts = list(
        PptxSlideLayout.objects.filter(template=template, enabled=True)
        .order_by('master_index', 'layout_index')
    )

    if not layouts:
        logger.warning(f'No layouts found for template {template.id}')
        return

    # Create a temporary PPTX with one slide per layout
    template.file.open('rb')
    source_prs = Presentation(template.file)
    template.file.close()

    # Build a new presentation with one slide per layout for thumbnails
    temp_prs = Presentation()
    temp_prs.slide_width = source_prs.slide_width
    temp_prs.slide_height = source_prs.slide_height

    layout_order = []
    for master in source_prs.slide_masters:
        for layout in master.slide_layouts:
            temp_prs.slides.add_slide(layout)
            layout_order.append(layout.name)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Save temp PPTX
        temp_pptx_path = os.path.join(tmpdir, 'layouts.pptx')
        temp_prs.save(temp_pptx_path)

        # Convert to PNG using LibreOffice
        try:
            subprocess.run(
                [
                    'libreoffice', '--headless', '--convert-to', 'png',
                    '--outdir', tmpdir, temp_pptx_path,
                ],
                check=True, timeout=120,
                capture_output=True,
            )
        except FileNotFoundError:
            logger.warning(
                'LibreOffice not found — skipping thumbnail generation. '
                'Install libreoffice-impress for thumbnail support.'
            )
            return
        except subprocess.CalledProcessError as e:
            logger.error(f'LibreOffice conversion failed: {e.stderr.decode()}')
            return

        # LibreOffice generates either a single PNG (1 slide) or numbered PNGs
        # For multi-slide: layouts-1.png, layouts-2.png, etc.
        # For single slide: layouts.png
        png_files = sorted([
            f for f in os.listdir(tmpdir)
            if f.endswith('.png')
        ])

        # Map PNGs to layouts
        for idx, layout in enumerate(layouts):
            if idx < len(png_files):
                png_path = os.path.join(tmpdir, png_files[idx])
                with open(png_path, 'rb') as f:
                    png_data = f.read()
                filename = f'layout_{template.id}_{layout.id}.png'
                layout.thumbnail.save(filename, ContentFile(png_data), save=True)

    logger.info(
        f'Generated {len(png_files)} thumbnails for template {template.id}'
    )
