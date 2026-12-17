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
stylesheets — so we allow only ``data:`` and reject everything else. A rejected
fetch simply makes WeasyPrint skip that one resource (no file embedded, no
request sent); it does not abort rendering.
"""

from weasyprint import default_url_fetcher


def safe_report_url_fetcher(url, *args, **kwargs):
    """WeasyPrint ``url_fetcher`` that allows only inline ``data:`` URIs."""
    if (url or '').startswith('data:'):
        return default_url_fetcher(url, *args, **kwargs)
    raise ValueError(f'Blocked non-data URL during PDF rendering: {str(url)[:80]!r}')
