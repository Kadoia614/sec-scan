# Installation

[🏠 Home](Home) · [🇧🇷 Português](Instalacao-PT)

First-time **installation** of SecMatrix with Docker Compose, from zero to the
first MFA login with the reference catalogs (MITRE ATT&CK / OWASP) loaded.

> The full guide is also in [`INSTALL.md`](https://github.com/helviojunior/secmatrix/blob/main/INSTALL.md) (Portuguese).

## Requirements

- **Docker** + **Docker Compose v2** (`docker compose …`).
- **Git** and **internet access** on the server (the build pulls images; MITRE
  ingestion downloads the official STIX bundles).
- A free HTTPS port (the published default is **10443**).
- Database: **PostgreSQL** ships with Compose (SQLite is **not** supported).

## 1. Get the code

```sh
git clone https://github.com/helviojunior/secmatrix.git
cd secmatrix
```

The stack has three services: `secmatrix-postgres` (database), `secmatrix-backend`
(Django/DRF API — migrates the DB and creates the super-admin on first boot) and
`secmatrix-nginx` (React frontend + HTTPS proxy on port `10443`). Everything
persists under **`secmatrix_data/`**.

## 2. Edit `.env`

```sh
cp .env.example .env
nano .env
```

Fields you **must** review:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | **Required.** Generate a long random key and keep it fixed. |
| `COMPANY_NAME` | Brand shown across the system (login, reports, emails). |
| `SUPERADMIN_EMAIL` | Super-admin email created on first boot. |
| `SUPERADMIN_PASSWORD` | Optional. Empty = a strong random password, printed to the logs. |
| `EMAIL_*` | SMTP for invites, password reset and notifications. |
| `OIDC_*` | Optional — SSO login. |

Generate a `SECRET_KEY`: `python3 -c "import secrets; print(secrets.token_urlsafe(64))"`.
The JWE secrets (`RSA_*`) are generated automatically in `secmatrix_data/.env`.

Bring the stack up:

```sh
docker compose up -d --build
```

## 3. Admin user and MFA

The super-admin is created **only on the first boot**. The credentials, the MFA
URI and an **ASCII QR code** are printed to the backend logs:

```sh
docker compose logs backend -f | grep -A 40 "SUPER ADMIN CRIADO"
```

Save the password (shown only once), scan the QR code in a TOTP app (Google
Authenticator, Aegis, 1Password…) and change the password on first login.

## 4. Framework ingestion (MITRE / OWASP)

The catalogs are **not** bundled in the image — load them with management
commands inside the container:

```sh
docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
docker compose exec backend python manage.py ingest_mitre_attack --domain ics
docker compose exec backend python manage.py ingest_owasp
docker compose exec backend python manage.py ingest_owasp_tests
```

> ⚠️ With no frameworks loaded, restoring a **per-test export** package is
> blocked. Ingest **before** importing test packages (see
> [Backup & Restore](Backup-Restore-EN)).

## 5. Access

Open `https://YOUR_SERVER:10443`. On first run nginx generates a **self-signed**
TLS certificate (the browser warning is expected). To use your own certificate,
drop `tls.cer` + `tls.key` into `secmatrix_data/tls/` and run
`docker compose restart nginx`.

## Quick summary

```sh
git clone https://github.com/helviojunior/secmatrix.git && cd secmatrix
cp .env.example .env            # edit SECRET_KEY, COMPANY_NAME, SUPERADMIN_EMAIL, SMTP...
docker compose up -d --build
docker compose logs backend -f | grep -A 40 "SUPER ADMIN CRIADO"   # password + MFA
docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
docker compose exec backend python manage.py ingest_mitre_attack --domain ics
docker compose exec backend python manage.py ingest_owasp
docker compose exec backend python manage.py ingest_owasp_tests
# Open: https://YOUR_SERVER:10443
```
