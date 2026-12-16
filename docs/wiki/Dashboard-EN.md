# Dashboard

[🏠 Home](Home) · [🇧🇷 Português](Dashboard-PT)

SecMatrix entry point: authentication and the landing screen with the navigation
menu to every area of the platform.

## Login

Access uses a **three-step** flow: email → **MFA (TOTP)** → password. Every user
has a mandatory second factor (authenticator-app code), hardening the platform.

![Login](images/01-login.png)

## Home screen

![Home](images/02-dashboard.png)

The side menu leads to each area:

- **Pentests** — the registered penetration tests (see [Pentests](Pentests-EN)).
- **Users** — accounts and permissions.
- **Admin** — companies, test types, report themes, settings and backup.
- **API Docs** / **MCP Docs** — integration documentation.

## How to use

1. Open `https://localhost:10443` and sign in (email, MFA code, password).
2. Use the side menu to navigate. The main content spans the full width of the
   screen.
3. Toggle light/dark theme from the top icon.
