# SecMatrix

> **Penetration Test Management Platform** — plan, execute, document and report
> offensive security engagements, with first-class **Blue/Purple Team** tracking
> and automated, fully branded **PDF/PPTX reports**.

[![License: BSD-2-Clause](https://img.shields.io/badge/License-BSD_2--Clause-blue.svg)](LICENSE)
[![Backend](https://img.shields.io/badge/backend-Django%20%2B%20DRF-092E20.svg)](#-tech-stack)
[![Frontend](https://img.shields.io/badge/frontend-React-61DAFB.svg)](#-tech-stack)

SecMatrix is a single web platform where a security team runs an entire
penetration test: it organizes **companies** and **test types**, tracks every
**finding/scenario** against a reference framework (**MITRE ATT&CK** or **OWASP
Top 10 / API / Mobile**), records **evidence**, follows up with **retests**, and
turns all of it into a client-ready **report** — PDF or PPTX — from customizable
themes. It also tracks the defensive side of the engagement (**detections and
responses**) so Red and Blue work from the same source of truth.

## 📖 Documentation

The full usage guide — one page per feature, in **English** and **Português** —
lives in the **[Project Wiki »](https://github.com/helviojunior/secmatrix/wiki)**.
First-time install (Docker Compose, `.env`, framework ingestion, admin + MFA) is
in **[INSTALL.md](INSTALL.md)**.

## ✨ Main Features

- **Pentests by type** — one workflow per engagement type (Web, API, Mobile,
  Infrastructure / Red Team, Purple Team, OT/ICS), each mapped to its reference
  framework. A per-test **dashboard** shows severity breakdown, scenario status,
  framework heatmaps (OWASP Top 10 / ATT&CK) and a remediation tracker.
- **Findings & evidence** — record each scenario (*apontamento*) with severity,
  status, description and recommendation, and attach **evidence**: notes, raw
  text, source code, **images** and **PDFs**. Model **dependencies** between
  scenarios and view the engagement **timeline**.
- **Blue / Purple Team** — log **detections** (per tool and SIEM, with
  confidence and status) and **responses** (containment → eradication →
  recovery), with their own evidence and configurable **tactical positions**.
- **Retests** — re-validate findings after remediation and track status
  (mitigated / not fixed / not reproducible) with fresh evidence.
- **Scope, schedule & requirements** — named scope items, a Gantt-style
  **schedule** (phases and milestones) and engagement **requirements** checklist.
- **Reports** — generate branded **PDF** (WeasyPrint) and **PPTX**
  (python-pptx) reports from customizable **report themes** (cover art, colors,
  logos, methodology), classified by TLP, with version history.
- **Reference frameworks** — ingest **MITRE ATT&CK** (Enterprise & ICS) and
  **OWASP** Top 10 / API / Mobile plus the OWASP testing guides.
- **Administration & integrations** — companies, test-type catalog, users with
  **MFA (TOTP)**, a full **Backup/Restore** engine, a **REST API** and an
  **MCP server** that mirrors the API for AI assistants.

## 📸 Screenshots

![Purple Team dashboard — tools vs SIEM detection, MTTD/MTTC and per-tool efficacy](docs/wiki/images/16-purple-dashboard.png)

| Pentests by type | Findings | Blue/Purple detections | Reports |
|---|---|---|---|
| ![Pentests](docs/wiki/images/03-pentests.png) | ![Findings](docs/wiki/images/05-activities.png) | ![Detections](docs/wiki/images/09-detections.png) | ![Reports](docs/wiki/images/08-reports.png) |

> More screenshots and walkthroughs are in the
> [Wiki](https://github.com/helviojunior/secmatrix/wiki). All screens use
> **fictitious** demo data (`tests.local` / "Empresa Exemplo Ltda").

## 🚀 Getting Started (Docker)

```bash
git clone https://github.com/helviojunior/secmatrix.git
cd secmatrix
cp .env.example .env            # edit SECRET_KEY, COMPANY_NAME, SMTP…
docker compose up -d --build
```

- Web UI: `https://localhost:10443` (self-signed TLS is generated on first run)
- The initial **super-admin** credentials, MFA URI and an ASCII QR code are
  printed to the backend logs on first start:

```bash
docker compose logs backend -f | grep -A 40 "SUPER ADMIN CRIADO"
```

Then ingest the reference frameworks (one-time):

```bash
docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
docker compose exec backend python manage.py ingest_mitre_attack --domain ics
docker compose exec backend python manage.py ingest_owasp
docker compose exec backend python manage.py ingest_owasp_tests
```

See **[INSTALL.md](INSTALL.md)** for the full first-install guide.

## 🧪 Demo data & screenshots

To explore every screen without a real engagement, populate the database with
**fictitious demo data** — one pentest per test type, with findings, evidence,
Blue/Purple detections, retests, scope/schedule/requirements and generated
reports:

```bash
docker compose up -d
# (ingest the frameworks once, as above)
./tests/seed-demo.sh            # seed fictitious data
./tests/capture-screenshots.sh  # capture the Wiki/README screenshots
# copy tests/screenshots/out/*.png -> docs/wiki/images/
```

The demo login is `demo@tests.local` / `Demo@2026!`. See
[`tests/demo_data/`](tests/demo_data/) and
[`tests/screenshots/`](tests/screenshots/).

## 🧰 Tech Stack

- **Backend:** Django · Django REST Framework · PostgreSQL · uWSGI · Python 3.11
- **Reporting:** WeasyPrint (PDF) · python-pptx (PPTX) · Matplotlib (charts)
- **Frontend:** React (CRA) · Tailwind CSS · Axios · Lucide Icons
- **Infra:** Docker Compose · Nginx (serves the built SPA + TLS)
- **Integrations:** REST API · MCP server · MFA (TOTP) · optional OIDC SSO

## ⚠️ Disclaimer

SecMatrix is intended for **authorized security assessments only** (penetration
tests, red/blue/purple team exercises and internal audits you are explicitly
permitted to perform). You are solely responsible for ensuring you have proper
authorization for any system you document with it. The authors and contributors
accept **no liability** for misuse.

## 📄 License

Licensed under the **BSD 2-Clause License**. See [LICENSE](LICENSE) for details.

© 2025-2026 Helvio Junior
