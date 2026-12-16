# Integrations

[🏠 Home](Home) · [🇧🇷 Português](Integracoes-PT)

Beyond the web UI, SecMatrix exposes its data via a **REST API** and an **MCP
server**, and ingests the **reference frameworks** used in the tests.

## REST API

The whole platform is built on a documented **REST API (DRF)**, browsable under
**API Docs** (OpenAPI/Swagger) in the menu. Automation authenticates with
**Personal Access Tokens (PAT)**. Serializers and permissions are enforced in one
place — the API is the source of truth.

## MCP server

The **MCP server** (menu **MCP Docs**, endpoint `/mcp`) is a thin projection of
the API: each MCP tool dispatches to the **same DRF view**, so permissions and
business rules apply equally. It provides **UI parity** for a test and its
findings (pentests, activities with evidence, Blue/Purple Team, retests, scope,
schedule, requirements) plus companies, test types, reports and read-only
frameworks. MCP **never** exposes user management, ChatGPT settings or Backup.

> 📘 Full step-by-step (create the token and connect Claude/ChatGPT/Cursor):
> **[Configure the MCP](Configure-MCP-EN)**.

## Framework ingestion

Reference data is loaded by management commands (one-time):

```bash
docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
docker compose exec backend python manage.py ingest_mitre_attack --domain ics
docker compose exec backend python manage.py ingest_owasp
docker compose exec backend python manage.py ingest_owasp_tests
```

This populates **MITRE ATT&CK** (Enterprise and ICS) and **OWASP** Top 10 / API /
Mobile with their testing guides, which then become available to test types and
activities.

## How to use

1. In **API Docs**, create a **PAT** and explore the endpoints.
2. Point your MCP client at `/mcp` (see **MCP Docs**) to operate via AI.
3. Run the ingestion on a fresh database before creating test types.
