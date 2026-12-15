# Matrix / secmatrix — Project Guide

Pentest management platform. Django + DRF backend (`backend/`, project package
`stratasec`, single app `secmatrix`, models under `secmatrix/dbmodels/`), React
(CRA) frontend (`frontend/`), WeasyPrint for PDF reports, python-pptx for PPTX,
Postgres in prod (sqlite in dev), Docker Compose. Data lives in `secmatrix_data/`
(mounted at `/app/data`): `media/` uploads, `.env` app secrets, `postgres_db/`.

## MANDATORY PROJECT RULES

These are hard rules. They apply to every change, no exceptions. If a change
cannot follow one of them, stop and raise it with the user rather than working
around it.

### 1. Everything must be covered by the Backup / Restore engine

The system has a full backup/restore engine (Admin → Backup). **Any new
persistent data — a new model, a new field, a new uploaded-file location, a new
DB-stored setting, a new framework/reference link — MUST be wired into the
backup/restore engine in the same change that introduces it.** A feature is not
"done" until its data is included in export, re-created on import, and its
cross-references are remapped on import (see the engine's conflict/remap rules).

The engine lives in `backend/secmatrix/services/backup/`. It is
introspection-driven, so for a **new model** you usually only register it in
`spec.py`: add it to a section's `models` list (keeping `MASTER_ORDER` in
dependency order), and — if it is reference data ingested per-install — give it
a `NAT_LOOKUP` natural key. Fields, FKs, M2Ms and file fields are picked up
automatically. Verify an export→import round-trip (see the engine's tests).

When you add or change persistent data, in the same PR make sure:
- it is exported (lands in the backup bundle),
- it is restored (with same-item detection → update on conflict),
- its natural-key / id-remap handling is correct if it references frameworks or
  other rows whose DB ids differ between source and destination installs.

Reference-data links (MITRE `mitre_id`, OWASP `(framework slug, owasp_id)` /
`(owasp_item, test_id)`, Framework/PentestType `slug`) are matched by their
stable natural key across installs, never by raw DB id.

### 2. Never use native browser modals — always our custom ones

**Do not use `window.confirm`, `window.alert`, `window.prompt`, or any native
browser dialog, ever.** Every confirmation, warning, or prompt must use our own
in-app modal components (the `fixed inset-0 … bg-black/40` overlay pattern used
across the app, e.g. the delete/close-confirm modals). This keeps dialogs on-
brand, themeable, and consistent. New confirmations follow the same pattern.

## Versioning

The root `VERSION` file (numeric `MAJOR.MINOR.PATCH`, rolls each field at 999)
is the **single source of truth**. `stratasec.settings.VERSION` reads it (env
`APP_VERSION` overrides; display is prefixed with `v`). A `.githooks/pre-commit`
hook runs `bump-version.sh` on every commit and stages `VERSION`, so the version
always matches the commit that ships it. Activate once per clone:

```sh
git config core.hooksPath .githooks
```

`build.sh` reads the deploy target from `SERVER=user@host` in the root `.env`,
exports `APP_VERSION` from `VERSION`, and runs `docker compose up -d --build`.
The `VERSION` file is mounted into the backend container at `/app/VERSION`.
