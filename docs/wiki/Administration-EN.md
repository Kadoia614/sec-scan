# Administration

[🏠 Home](Home) · [🇧🇷 Português](Administracao-PT)

Administration area (super-admin): the catalog that feeds the tests (companies and
test types), the report themes and global settings.

## Companies

![Companies](images/11-companies.png)

Registry of **client companies**: name, tax id, report language, a **white-label**
option (own logo and name on the PDF) and the report **theme**.

## Test types

![Test types](images/12-pentest-types.png)

Each **test type** defines its badge color, whether it enables **Blue Team** and
which reference **frameworks** it uses (OWASP Top 10 / API / Mobile, MITRE ATT&CK /
ICS). The type determines how a test's activities are organized.

## Settings

![Settings](images/14-settings.png)

Global settings: appearance/branding (logo and favicon), helper lists (detection
tools), plus report themes and integrations.

> **Backup/Restore** (export/import the whole database) also lives under Admin and
> is restricted to super-admins in an interactive session.

## How to use

1. In **Admin → Companies**, register the client companies.
2. In **Admin → Test types**, create the types and attach the frameworks.
3. Adjust branding and lists in **Admin → Settings**; set the default theme in
   **Report themes**.
