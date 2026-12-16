# Backup & Restore

[🏠 Home](Home) · [🇧🇷 Português](Backup-Restore-PT)

SecMatrix has a **backup/restore engine** that exports and restores the **whole
system** in a single `.tar.gz` file. Every piece of persistent data is covered:
users, settings, themes, PPTX templates, companies, tests (with all their
content) and the reference catalogs.

![Backup & Restore](images/15-backup.png)

> 🔒 **Restricted access:** the Backup area is for **super-admins only** and
> **only from an interactive browser session** — never via the API or MCP
> (PAT-minted tokens are rejected).

## Generate a backup

In **Admin → Backup**, select what to include and click **Generate backup**. The
generation runs **in the background** and the file shows up in the **Generated
backups** list for download. Available sections:

| Section | Contents |
|---------|----------|
| **Users** | Users, with password hash, MFA secret and tokens (PAT). |
| **Settings** | General settings, password policy, ChatGPT, test types, detection tools. |
| **Report Themes** | PDF themes (colors, cover, header/footer, logos/favicon). |
| **PPTX Templates** | PPTX templates and their layout/placeholder mappings. |
| **Companies** | Companies, members and per-company password policies. |
| **Reference frameworks** | MITRE ATT&CK and OWASP catalogs. |
| **Tests** | Tests and all their content: activities, evidence, detections/responses, retests, generated reports, scope, schedule and requirements. |
| **Infrastructure secrets (.env)** ⚠️ | The server `.env` (SMTP, OIDC, URLs). The JWE private key is **not** included; `SECRET_KEY`, `EMAIL_HOST_PASSWORD` and `OIDC_CLIENT_SECRET` are obfuscated. **Sensitive bundle.** |

## Import / Restore

Upload a backup file and click **Analyze**. Analysis is **asynchronous**, with
per-stage progress (upload with % and ETA → extracting → analysing). Then a
**preview** of the conflicts is shown **before** any change is applied:

- Per-section and per-model counts (how many items are new vs updated).
- **Blockers** when there are inconsistencies — for example, importing a
  **per-test export** package with no frameworks in the backup nor in the
  destination (ingest first; see [Installation](Installation-EN)).

On confirmation, the **restore** also runs in the background (extracting →
importing → finishing).

## How conflicts are resolved

- **Same item → update** at the destination (no duplicates).
- **Reference data** (MITRE `mitre_id`, OWASP, Framework/Test-type `slug`) is
  matched by its **stable natural key** across installs, never by internal id —
  so links survive different databases.
- The **branding** (logo/favicon) and the single **default theme** are preserved.

## Per-test export

Besides the full backup, each test has an **Export** action (super-admin) that
produces a package of just that pentest, to move a test between installs. On
import, frameworks are reconciled by natural key — which is why the destination
must have the frameworks ingested.

## Best practices

1. Generate backups **regularly** and keep them off the server.
2. Treat the bundle as **sensitive** if it includes the `.env` section.
3. **Always** review the analysis preview before restoring to production.
