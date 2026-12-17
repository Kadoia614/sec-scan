"""Hardening shared by every WeasyPrint-based PDF renderer.

The PDF outputs (the pentest report, the report-theme preview, and the PPTX
methodology rasterization) all render HTML that embeds user- or theme-supplied
text coming from markdown that keeps raw HTML. Without a restricted fetcher a
plain pentest member could smuggle, for example:

* ``<link rel="attachment" href="file:///app/data/.env">`` to exfiltrate a
  server file into the generated PDF, or
* ``<img src="http://internal-host/...">`` to make the server fetch an internal
  URL (SSRF).

WeasyPrint's default fetcher follows ``file://`` and ``http(s)://``. Every
legitimate asset these documents reference is an inline ``data:`` URI — logos,
charts, the schedule gantt, severity/attack-chain/detection images, evidence
screenshots and cover images are all base64, and there are no external fonts or
stylesheets — so we restrict the fetcher to the ``data:`` protocol only and let
it reject everything else.
"""

try:
    # WeasyPrint >= 61: the fetcher is a ``URLFetcher`` that accepts an
    # ``allowed_protocols`` allowlist and raises on any other scheme. This is
    # the current API (``default_url_fetcher`` was removed in WeasyPrint 61).
    from weasyprint.urls import URLFetcher
    _HAS_URL_FETCHER = True
except ImportError:  # pragma: no cover - only very old WeasyPrint
    URLFetcher = None
    _HAS_URL_FETCHER = False
    try:
        from weasyprint import default_url_fetcher
    except ImportError:
        from weasyprint.urls import default_url_fetcher


# Only inline data: URIs may be loaded while rendering a PDF.
_ALLOWED_PROTOCOLS = {'data'}


def make_safe_url_fetcher():
    """Return a WeasyPrint ``url_fetcher`` that allows only inline ``data:`` URIs.

    A fresh fetcher is returned on every call: ``URLFetcher`` keeps per-request
    state, so reusing one instance across concurrent report renders would not be
    thread-safe.
    """
    if _HAS_URL_FETCHER:
        return URLFetcher(allowed_protocols=_ALLOWED_PROTOCOLS)

    def _fetch(url, *args, **kwargs):  # pragma: no cover - legacy WeasyPrint path
        if (url or '').startswith('data:'):
            return default_url_fetcher(url, *args, **kwargs)
        raise ValueError(
            f'Blocked non-data URL during PDF rendering: {str(url)[:80]!r}')

    return _fetch
