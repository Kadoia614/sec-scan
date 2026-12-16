"""Swap the StrataSec branding of a PPTX template for a company's white label.

A PPTX template carries the consultancy branding in places the slide generator
never touches: pictures sitting on the slide masters and layouts, and the
copyright/footer text inherited by every slide. Filling placeholders leaves all
of that untouched, so a white-labelled deck would still be covered in StrataSec
logos.

This module runs as the first phase of the export and rewrites both:

* `replace_logo_images` compares every picture against the StrataSec logo files
  and swaps the ones that are visually the same image, whatever their size or
  export variant;
* `replace_brand_text` rewrites the literal "StrataSec" into the configured
  company name.

Matching is done with perceptual hashes rather than byte equality because the
same logo appears in a template re-exported at several resolutions, each with a
different checksum.
"""
import io
import logging
import os
import re
from functools import lru_cache

logger = logging.getLogger(__name__)


# Brand assets a picture is compared against. These live next to the HTML
# report templates and are the same files the PDF cover uses.
#
# `stratasec-light-mode` / `stratasec-dark-mode` are the current pair, carrying
# the tagline: light-mode is the dark-ink version for light backgrounds, and
# dark-mode the white-ink one for dark backgrounds. The remaining files are
# earlier marks, kept so templates that still embed them are recognised.
REFERENCE_LOGOS = (
    'stratasec-light-mode.png',
    'stratasec-dark-mode.png',
    'logo_strata_2.png',
    's_logo.png',
    'stratasec_light.png',
)

# Fraction of the perceptual-hash bits that must agree.
DEFAULT_THRESHOLD = 0.90

# A picture whose proportions differ from the reference by more than this is a
# different image no matter how the hashes land. It is what keeps a 16:9
# background from being scored against a wide wordmark.
ASPECT_TOLERANCE = 1.35

# `StrataSec`, `Stratasec`, `STRATASEC`, `Strata Sec`, ...
BRAND_RE = re.compile(r'strata\s*sec', re.IGNORECASE)

_HASH_SIZE = 8


def _reports_dir():
    from secmatrix.services.report_generator import REPORTS_TEMPLATE_DIR
    return REPORTS_TEMPLATE_DIR


# ---------------------------------------------------------------------------
# Perceptual hashing
# ---------------------------------------------------------------------------

def _ink(image):
    """Grayscale ink map of an image: luminance premultiplied by alpha.

    Brand logos are white lettering on a transparent background. Flattening
    them onto a solid colour would erase most of the mark, so transparency is
    folded into the signal instead: what is drawn stays bright, what is
    transparent goes to zero. A fully opaque image is unaffected.
    """
    import numpy as np

    rgba = np.asarray(image.convert('RGBA'), dtype=np.float64)
    luminance = rgba[..., :3] @ (0.299, 0.587, 0.114)
    return luminance * (rgba[..., 3] / 255.0)


def _fingerprint(image):
    """`(dhash, ahash, aspect)` for an image, both hashes as bit arrays."""
    import numpy as np
    from PIL import Image

    ink = Image.fromarray(_ink(image).astype('uint8'))

    # dHash: sign of the horizontal gradient, robust to scale and exposure.
    grad = np.asarray(
        ink.resize((_HASH_SIZE + 1, _HASH_SIZE), Image.LANCZOS), dtype=np.int16,
    )
    dhash = (grad[:, 1:] > grad[:, :-1]).ravel()

    # aHash: pixels above the mean, catches the overall mass distribution.
    flat = np.asarray(
        ink.resize((_HASH_SIZE, _HASH_SIZE), Image.LANCZOS), dtype=np.float64,
    )
    ahash = (flat > flat.mean()).ravel()

    width, height = image.size
    aspect = width / height if height else 0.0
    return dhash, ahash, aspect


def _similarity(candidate, reference):
    """Visual similarity of two fingerprints, in `0.0..1.0`.

    Returns `0.0` outright when the proportions are incompatible, so a picture
    can never match a reference it does not even have the shape of.
    """
    cand_d, cand_a, cand_aspect = candidate
    ref_d, ref_a, ref_aspect = reference

    if not cand_aspect or not ref_aspect:
        return 0.0
    ratio = cand_aspect / ref_aspect
    if not (1 / ASPECT_TOLERANCE) <= ratio <= ASPECT_TOLERANCE:
        return 0.0

    return float(((cand_d == ref_d).mean() + (cand_a == ref_a).mean()) / 2)


@lru_cache(maxsize=1)
def _reference_fingerprints():
    """Fingerprints of the StrataSec brand assets, computed once per process."""
    from PIL import Image

    prints = []
    for filename in REFERENCE_LOGOS:
        path = os.path.join(_reports_dir(), filename)
        try:
            with Image.open(path) as image:
                prints.append((filename, _fingerprint(image)))
        except Exception as e:
            logger.warning(f'Could not load reference logo {filename}: {e}')
    return tuple(prints)


def _best_match(image):
    """`(filename, score)` of the closest brand asset for an image."""
    candidate = _fingerprint(image)
    best = ('', 0.0)
    for filename, reference in _reference_fingerprints():
        score = _similarity(candidate, reference)
        if score > best[1]:
            best = (filename, score)
    return best


# ---------------------------------------------------------------------------
# Traversal
# ---------------------------------------------------------------------------

def _iter_containers(prs):
    """Every part of a deck that can carry shapes, masters and layouts first."""
    for master in prs.slide_masters:
        yield master
        for layout in master.slide_layouts:
            yield layout
    for slide in prs.slides:
        yield slide


def _iter_shapes(shapes):
    """Walk a shape tree, descending into groups."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_shapes(shape.shapes)
        else:
            yield shape


# ---------------------------------------------------------------------------
# Logo images
# ---------------------------------------------------------------------------

def _fit_within(shape, logo_size):
    """Resize a picture to the logo's proportions, centred in its old frame.

    The replacement rarely has the same proportions as the mark it stands in
    for, and stretching it to the original frame would visibly distort it. The
    frame is treated as a bounding box instead.
    """
    box_w, box_h = shape.width, shape.height
    logo_w, logo_h = logo_size
    if not (box_w and box_h and logo_w and logo_h):
        return

    scale = min(box_w / logo_w, box_h / logo_h)
    new_w, new_h = int(logo_w * scale), int(logo_h * scale)

    shape.left += (box_w - new_w) // 2
    shape.top += (box_h - new_h) // 2
    shape.width, shape.height = new_w, new_h


def replace_logo_images(prs, logo_bytes, threshold=DEFAULT_THRESHOLD):
    """Replace every picture that looks like the StrataSec logo.

    Scans the slide masters and their layouts — where the branding actually
    lives — plus the slides the template ships with. Returns the number of
    pictures replaced.
    """
    from PIL import Image

    try:
        with Image.open(io.BytesIO(logo_bytes)) as logo:
            logo_size = logo.size
    except Exception as e:
        logger.warning(f'White-label logo is not a readable image: {e}')
        return 0

    # Both caches are keyed by the image checksum: a template repeats the same
    # logo across dozens of layouts, and hashing it once is enough.
    verdicts = {}
    replaced = 0

    for container in _iter_containers(prs):
        for shape in _iter_shapes(container.shapes):
            try:
                embedded = shape.image
            except Exception:
                continue  # not a picture, or a chart/OLE object

            checksum = embedded.sha1
            if checksum not in verdicts:
                try:
                    with Image.open(io.BytesIO(embedded.blob)) as image:
                        verdicts[checksum] = _best_match(image)
                except Exception as e:
                    logger.warning(f'Could not fingerprint template image: {e}')
                    verdicts[checksum] = ('', 0.0)

            matched_on, score = verdicts[checksum]
            if score < threshold:
                continue

            try:
                _, rId = container.part.get_or_add_image_part(io.BytesIO(logo_bytes))
                shape._element.blipFill.blip.rEmbed = rId
                # The old crop belongs to the old image.
                for side in ('crop_left', 'crop_right', 'crop_top', 'crop_bottom'):
                    setattr(shape, side, 0)
                _fit_within(shape, logo_size)
            except Exception as e:
                logger.warning(f'Could not replace logo on shape {shape.name!r}: {e}')
                continue

            replaced += 1
            logger.debug(
                f'White label: replaced {shape.name!r} '
                f'(matched {matched_on} at {score:.0%})'
            )

    return replaced


# ---------------------------------------------------------------------------
# Brand text
# ---------------------------------------------------------------------------

def _branded(match, company_name):
    """Company name cased like the brand token it replaces."""
    original = match.group(0)
    if original.isupper():
        return company_name.upper()
    return company_name


def replace_brand_text(prs, company_name):
    """Rewrite the literal "StrataSec" into the company name.

    Returns the number of text runs rewritten. Replacing run by run keeps each
    run's own formatting intact; when the brand is split across runs the
    paragraph is collapsed into its first run, which is the only way to fix it
    and is rare enough not to matter.
    """
    company_name = (company_name or '').strip()
    if not company_name:
        return 0

    rewritten = 0

    for container in _iter_containers(prs):
        for shape in _iter_shapes(container.shapes):
            if not shape.has_text_frame:
                continue
            for paragraph in shape.text_frame.paragraphs:
                runs = paragraph.runs
                if not runs:
                    continue

                hit_in_run = False
                for run in runs:
                    if BRAND_RE.search(run.text):
                        run.text = BRAND_RE.sub(
                            lambda m: _branded(m, company_name), run.text,
                        )
                        rewritten += 1
                        hit_in_run = True

                if hit_in_run:
                    continue

                # Split across runs: rebuild the whole paragraph in run one.
                full = ''.join(run.text for run in runs)
                if not BRAND_RE.search(full):
                    continue
                runs[0].text = BRAND_RE.sub(
                    lambda m: _branded(m, company_name), full,
                )
                for run in runs[1:]:
                    run.text = ''
                rewritten += 1

    return rewritten


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def apply_white_label(prs, company, threshold=DEFAULT_THRESHOLD):
    """Rebrand a freshly opened template for a company. Returns a summary dict.

    Does nothing unless the company has white label enabled with a logo that
    can actually be read: the name and the logo travel together, so a logo that
    fails to load leaves the whole deck on the default branding instead of
    mixing the two — the same rule the PDF follows.
    """
    summary = {'applied': False, 'logos_replaced': 0, 'texts_replaced': 0}

    if not (company and company.white_label_enabled and company.report_logo):
        return summary

    try:
        with company.report_logo.open('rb') as f:
            logo_bytes = f.read()
    except Exception as e:
        logger.warning(
            f'Could not read white-label logo for company {company.pk}: {e}'
        )
        return summary

    if not logo_bytes:
        return summary

    from django.conf import settings

    default_name = getattr(settings, 'CONSULTANT_COMPANY_NAME', 'SecMatrix')
    company_name = company.get_report_company_name(default_name)

    summary['applied'] = True
    summary['logos_replaced'] = replace_logo_images(prs, logo_bytes, threshold)
    summary['texts_replaced'] = replace_brand_text(prs, company_name)
    return summary
