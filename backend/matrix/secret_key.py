"""Resolution and validation of the Django ``SECRET_KEY``.

Kept free of Django imports so the rules can be unit-tested without booting
the whole project (settings, database, ...). ``matrix.settings`` wraps the
``ValueError`` raised here in ``ImproperlyConfigured``.
"""

# Values that have shipped publicly (the old hardcoded fallback in
# settings.py and the placeholder in .env.example). Anyone can read them, so
# an install using one of them has a publicly known secret: sessions and
# JWE tokens derived from it can be forged.
KNOWN_INSECURE_SECRET_KEYS = frozenset(
    {
        "django-insecure-pk+@s=gxiu_v_z!a@8(b0d6l!j28amk_@)jg54f8le^ma99pfy",
        "troque-por-uma-chave-secreta-longa-e-aleatoria",
    }
)

# Same bar as Django's own security.W009 check: at least 50 characters and
# at least 5 unique characters.
MIN_SECRET_KEY_LENGTH = 50
MIN_SECRET_KEY_UNIQUE_CHARS = 5

_ERROR = (
    "SECRET_KEY ausente ou insegura. Defina uma chave longa e aleatória "
    "no .env (ex.: python3 -c \"import secrets; "
    "print(secrets.token_urlsafe(64))\"). A aplicação se recusa a iniciar "
    "sem ela: com uma chave pública ou fraca, sessões e tokens podem ser "
    "forjados."
)


def resolve_secret_key(*candidates):
    """Return the first configured candidate after validating it.

    Candidates are tried in order (OS environment first, then the project
    ``.env``); ``None``/blank candidates count as "not configured" and fall
    through to the next one. A configured-but-insecure value is an error,
    never a silent fallback to another source, so a placeholder left in the
    winning source cannot be masked by a valid value elsewhere.
    """
    for candidate in candidates:
        if candidate is None:
            continue
        value = str(candidate).strip()
        if not value:
            continue
        if (
            value in KNOWN_INSECURE_SECRET_KEYS
            or value.startswith("django-insecure-")
            or len(value) < MIN_SECRET_KEY_LENGTH
            or len(set(value)) < MIN_SECRET_KEY_UNIQUE_CHARS
        ):
            raise ValueError(_ERROR)
        return value
    raise ValueError(_ERROR)
