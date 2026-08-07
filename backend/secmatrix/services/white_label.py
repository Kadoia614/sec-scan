"""White-label logo processing.

Takes whatever logo the user uploads and normalizes it into a PNG canvas that
drops cleanly onto the report cover: transparent background, no surrounding
dead space, and bounded to a size that always renders well in the PDF.
"""
import logging
from io import BytesIO

from PIL import Image

logger = logging.getLogger(__name__)

# Bounding box the normalized canvas is fitted into. The cover slot is ~250px
# wide when printed, so this is comfortably above the rendered resolution while
# keeping the embedded base64 small.
MAX_CANVAS = (1200, 400)

# Formats we accept for upload.
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

# A pixel is treated as background when every RGB channel is at least this
# value (i.e. it is near-white) and the source image has no transparency.
WHITE_THRESHOLD = 240


class LogoError(ValueError):
    """Raised when the uploaded file cannot be turned into a report logo."""


def _has_transparency(img):
    """True when the image already carries meaningful transparency."""
    if img.mode not in ('RGBA', 'LA') and not (img.mode == 'P' and 'transparency' in img.info):
        return False
    alpha = img.convert('RGBA').getchannel('A')
    return alpha.getextrema()[0] < 255


def _drop_white_background(img):
    """Make near-white pixels transparent.

    Only used for opaque uploads (JPEG, flattened PNG), where the logo almost
    always sits on a white sheet. Images that already have an alpha channel are
    left untouched so we never eat into a deliberate light-colored design.
    """
    pixels = img.load()
    width, height = img.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if r >= WHITE_THRESHOLD and g >= WHITE_THRESHOLD and b >= WHITE_THRESHOLD:
                pixels[x, y] = (r, g, b, 0)
    return img


def _trim(img):
    """Crop away fully transparent borders.

    Returns None when nothing visible is left (e.g. a blank sheet whose whole
    surface was treated as background).
    """
    bbox = img.getchannel('A').getbbox()
    if not bbox:
        return None
    return img.crop(bbox)


def normalize_logo(file_content, max_canvas=MAX_CANVAS):
    """Normalize an uploaded logo for the report.

    Returns `(png_bytes, width, height)`. Raises `LogoError` when the file is
    not a usable image.
    """
    try:
        img = Image.open(BytesIO(file_content))
        img.load()
    except Exception as e:
        logger.warning(f'Could not open uploaded logo: {e}')
        raise LogoError('Não foi possível ler a imagem enviada.')

    had_transparency = _has_transparency(img)
    img = img.convert('RGBA')

    if not had_transparency:
        img = _drop_white_background(img)

    img = _trim(img)

    if img is None or img.width == 0 or img.height == 0:
        raise LogoError(
            'A imagem enviada não tem conteúdo visível após a remoção do fundo branco.'
        )

    # Fit inside the bounding box, preserving the aspect ratio. `thumbnail`
    # only shrinks, so a small logo keeps its original resolution.
    img.thumbnail(max_canvas, Image.LANCZOS)

    # Compose onto a fresh transparent canvas of the fitted size so the result
    # is always a clean RGBA PNG regardless of what came in.
    canvas = Image.new('RGBA', img.size, (0, 0, 0, 0))
    canvas.alpha_composite(img)

    buf = BytesIO()
    canvas.save(buf, format='PNG', optimize=True)
    return buf.getvalue(), canvas.width, canvas.height
