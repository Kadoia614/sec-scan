#!/usr/bin/env python3
"""
Captura screenshots do SecMatrix usando Chromium headless (Playwright).

Autentica via API (fluxo de 3 passos e-mail -> MFA/TOTP -> senha) usando o
usuário de demonstração criado pelo seed (tests/demo_data/seed_demo_data.py),
injeta o token no localStorage e navega pelas telas.

Pré-requisitos:
  - Stack no ar (docker compose up -d) com DADOS DE DEMONSTRAÇÃO (seed-demo.sh).
  - Playwright + Chromium (veja tests/capture-screenshots.sh).

Uso:
  python capture_screenshots.py --base-url https://localhost:10443 --out ./out
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pyotp
from playwright.sync_api import sync_playwright

# Credenciais e OTP do usuário de demonstração (devem casar com o seed).
DEMO_EMAIL = "demo@tests.local"
DEMO_PASSWORD = "Demo@2026!"
DEMO_OTP_KEY = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def login(api) -> str:
    """Executa o login de 3 passos e devolve o token JWE."""
    r = api.post("/api/auth/email/", data={"email": DEMO_EMAIL})
    if not r.ok:
        raise RuntimeError(f"email step falhou: {r.status} {r.text()}")
    code = pyotp.TOTP(DEMO_OTP_KEY).now()
    r = api.post("/api/auth/mfa/", data={"code": code})
    if not r.ok:
        raise RuntimeError(f"mfa step falhou: {r.status} {r.text()}")
    r = api.post("/api/auth/password/", data={"password": DEMO_PASSWORD})
    if not r.ok:
        raise RuntimeError(f"password step falhou: {r.status} {r.text()}")
    return r.json()["token"]


def resolve_pentests(api, token):
    """Mapa type_slug -> pentest (dict) a partir da API."""
    r = api.get("/api/pentests/", headers={"Authorization": f"Bearer {token}"})
    data = r.json()
    rows = data if isinstance(data, list) else data.get("results", [])
    by_slug = {}
    for p in rows:
        by_slug.setdefault(p.get("type_slug"), p)
    return by_slug


def _open_tokens_tab(page):
    """Na página de perfil, abre a aba 'Tokens de Acesso'."""
    page.get_by_role("button", name="Tokens de Acesso").click()
    page.wait_for_timeout(800)


def build_pages(by_slug):
    """Lista final de (slug, rota, descrição, action|None[, full_page])."""
    web = by_slug.get("demo-web") or next(iter(by_slug.values()), None)
    purple = (by_slug.get("demo-purple") or by_slug.get("demo-infra")
              or by_slug.get("demo-ics") or web)

    pages = [
        ("02-dashboard", "/dashboard", "Dashboard", None),
        ("03-pentests", "/pentests", "Lista de pentests", None),
    ]
    if web:
        wid = web["id"]
        pages += [
            ("04-pentest-dashboard", f"/pentests/{wid}", "Dashboard do pentest (heatmaps)", None),
            ("05-activities", f"/pentests/{wid}/activities", "Apontamentos (activities)", None),
            ("07-dependencies", f"/pentests/{wid}/dependencies", "Grafo de dependências", None),
            ("08-reports", f"/pentests/{wid}/reports", "Relatórios", None),
        ]
    if purple:
        pid = purple["id"]
        pages += [
            # Dashboard de um teste Purple Team: visão consolidada de detecção
            # (Ferramentas vs SIEM), MTTD/MTTC e eficácia por ferramenta.
            # Capturado em página inteira (full_page) — é a imagem principal
            # do README e da página Blue/Purple da Wiki.
            ("16-purple-dashboard", f"/pentests/{pid}", "Dashboard Purple Team (Detecção vs SIEM)", None, True),
            # Timeline em um teste com Blue Team: cenários detectados e não
            # detectados aparecem com marcações distintas na linha do tempo.
            ("06-timeline", f"/pentests/{pid}/timeline", "Linha do tempo (Blue Team)", None),
            ("09-detections", f"/pentests/{pid}/detections", "Blue/Purple — detecções e respostas", None),
            ("10-retests", f"/pentests/{pid}/retests", "Retests", None),
        ]
    pages += [
        ("11-companies", "/admin/companies", "Admin — empresas", None),
        ("12-pentest-types", "/admin/pentest-types", "Admin — tipos de pentest", None),
        ("13-report-themes", "/admin/report-themes", "Admin — temas de relatório", None),
        ("14-settings", "/admin/settings", "Admin — configurações", None),
        ("15-backup", "/admin/backup", "Admin — backup e restauração", None),
        # Configuração do MCP: criação do token (perfil) e página MCP Docs.
        ("17-profile-tokens", "/profile", "Perfil — tokens de acesso", _open_tokens_tab),
        ("18-mcp-docs", "/admin/mcp-docs", "MCP Docs", None),
    ]
    return pages


def capture(base_url, out_dir, width, height, full_page, wait_ms, only=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    only = set(only) if only else None

    with sync_playwright() as p:
        api = p.request.new_context(base_url=base_url, ignore_https_errors=True)
        token = login(api)
        by_slug = resolve_pentests(api, token)
        print(f"==> Autenticado. Pentests: {sorted(k for k in by_slug if k)}")

        pages = build_pages(by_slug)

        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=2,
            ignore_https_errors=True,
            locale="pt-BR",
        )
        # Injeta o token ANTES de qualquer JS da app rodar (api.js lê no load).
        context.add_init_script(
            f"try {{ localStorage.setItem('token', '{token}'); }} catch (e) {{}}"
        )
        page = context.new_page()

        # 01 — tela de login (contexto separado, sem token)
        if only is None or "01-login" in only:
          try:
            anon = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=2, ignore_https_errors=True, locale="pt-BR",
            )
            ap = anon.new_page()
            ap.goto(base_url.rstrip("/") + "/login", wait_until="networkidle", timeout=30000)
            ap.wait_for_timeout(1200)
            dest = out_dir / "01-login.png"
            ap.screenshot(path=str(dest), full_page=False)
            print(f"    salvo: {dest}")
            results.append(dest)
            anon.close()
          except Exception as exc:  # noqa: BLE001
            print(f"    (aviso: login screenshot falhou: {exc})")

        for slug, route, desc, action, *rest in pages:
            if only is not None and slug not in only:
                continue
            page_full = rest[0] if rest else full_page
            url = base_url.rstrip("/") + route
            print(f"==> {desc}: {url}")
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
            except Exception as exc:  # noqa: BLE001
                print(f"    (aviso: networkidle falhou: {exc})")
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(wait_ms)
            if action:
                try:
                    action(page)
                except Exception as exc:  # noqa: BLE001
                    print(f"    (aviso: interação falhou: {exc})")
            dest = out_dir / f"{slug}.png"
            page.screenshot(path=str(dest), full_page=page_full)
            print(f"    salvo: {dest}")
            results.append(dest)

        browser.close()
        api.dispose()

    return results


def main():
    ap = argparse.ArgumentParser(description="Captura screenshots do SecMatrix (Playwright).")
    ap.add_argument("--base-url", default="https://localhost:10443")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    ap.add_argument("--width", type=int, default=1680)
    ap.add_argument("--height", type=int, default=1050)
    ap.add_argument("--full-page", action="store_true", help="Captura a página inteira (scroll).")
    ap.add_argument("--wait-ms", type=int, default=2000, help="Espera extra por página (ms).")
    ap.add_argument("--only", default=None,
                    help="Captura apenas estes slugs (separados por vírgula), ex.: 16-purple-dashboard.")
    args = ap.parse_args()

    only = [s.strip() for s in args.only.split(",")] if args.only else None

    t0 = time.time()
    results = capture(args.base_url, args.out, args.width, args.height,
                      args.full_page, args.wait_ms, only=only)
    print(f"\n✅ {len(results)} screenshots em {args.out} ({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    sys.exit(main())
