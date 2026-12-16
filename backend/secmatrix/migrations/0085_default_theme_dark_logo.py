"""Update the built-in "Logo SecMatrix" cover image to the dark-mode logo.

Fresh installs already get the new logo via ``DEFAULT_COVER_IMAGES`` (seeded in
startup). This migration brings existing installs in line, but only for cover
images named ``Logo SecMatrix`` whose data still matches the *previous* default
logo — a user who replaced the logo with their own is left untouched.
"""

import hashlib

from django.db import migrations

# sha256 of the previous default "Logo SecMatrix" data URI. Only images whose
# current data hashes to this are replaced (unmodified defaults).
_OLD_LOGO_SHA = "a23aba38d1b5fe1d5df6885c97a106f10e9c6a055bcffe9fe515811178518d99"


def _new_logo_data():
    from secmatrix.services.default_cover import DEFAULT_COVER_IMAGES
    for img in DEFAULT_COVER_IMAGES:
        if img.get("name") == "Logo SecMatrix":
            return img.get("data")
    return None


def forward(apps, schema_editor):
    ReportTheme = apps.get_model("secmatrix", "ReportTheme")
    new_data = _new_logo_data()
    if not new_data:
        return
    for theme in ReportTheme.objects.all():
        images = theme.images or []
        changed = False
        for img in images:
            if not isinstance(img, dict) or img.get("name") != "Logo SecMatrix":
                continue
            cur = img.get("data") or ""
            if hashlib.sha256(cur.encode("utf-8")).hexdigest() == _OLD_LOGO_SHA:
                img["data"] = new_data
                changed = True
        if changed:
            theme.images = images
            theme.save(update_fields=["images"])


def backward(apps, schema_editor):
    # One-way data fix; nothing to undo.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("secmatrix", "0084_rebrand_sec4us_defaults"),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
