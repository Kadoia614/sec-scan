# Reports

[🏠 Home](Home) · [🇧🇷 Português](Relatorios-PT)

SecMatrix turns a test into a **client-ready report**, in **PDF** (WeasyPrint) or
**PPTX** (python-pptx), from fully customizable **themes**.

![Reports](images/08-reports.png)

## What it shows

- The test's generated reports, with **version**, **classification** (TLP),
  **format** (PDF/PPTX) and status (pending/generating/completed).
- Version history and an optional link to a **retest**.
- Download of the generated file.

## Report themes

![Report themes](images/13-report-themes.png)

**Themes** control the PDF's visual identity: cover art, colors, logos,
header/footer and the default methodology per framework. One theme is marked as
**default** and can be assigned per company.

## How to use

1. In the test, open **Reports** and generate a new one (format, classification,
   version).
2. Choose the **theme** (or the company default). For PPTX, select the template.
3. Download the file. For re-validations, generate a report linked to the
   **retest**.

## Example reports

Full reports generated from the fictitious demo data. Each language is generated
from its own same-language test, so the reports are fully localized (content and
labels):

- **OWASP Web** — findings, no retest:
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-en.pdf) ·
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-pt.pdf)
- **OWASP Web** — with a retest (status + evidence per finding):
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-with-retest-en.pdf) ·
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-with-retest-pt.pdf)
- **MITRE ATT&CK** — full attack chain, evidence, detections & non-detections,
  timings and incident response:
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/mitre-attack-report-en.pdf) ·
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/mitre-attack-report-pt.pdf)

> Generated with **fictitious** data by `./tests/seed-demo.sh`; no real client
> data is used.
