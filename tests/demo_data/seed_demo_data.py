#!/usr/bin/env python3
"""
Seed de DADOS DE DEMONSTRAÇÃO do SecMatrix / Seed of DEMO data for SecMatrix.

Popula o banco com um conjunto pequeno, porém representativo, de dados
FICTÍCIOS (empresa cliente "Empresa Exemplo Ltda", domínio tests.local) para
capturar screenshots do repositório público. Nenhum dado real de cliente é
utilizado.

Cria **um pentest por tipo de teste**, cobrindo as telas:
  - Lista e dashboard de pentests (heatmaps por framework)
  - Apontamentos (activities) com evidências (nota, texto, imagem)
  - Blue/Purple Team: detecções, respostas, evidências, posições táticas
  - Retests (reteste) e suas atividades/evidências
  - Escopo, Cronograma e Requisitos do pentest
  - Relatórios (um PDF realmente gerado)
  - Admin: empresas, tipos de pentest

Pré-requisito: a ingestão de frameworks já executada (ingest_mitre_attack,
ingest_owasp, ingest_owasp_tests) para que haja técnicas MITRE e itens OWASP.

Projetado para rodar DENTRO do container backend (onde há os models e acesso ao
Postgres). Veja tests/seed-demo.sh.

Uso:
    python seed_demo_data.py            # popula (limpa dados de demo antes)
    python seed_demo_data.py --keep     # não limpa antes de inserir
    python seed_demo_data.py --no-report  # não gera o PDF (mais rápido)
"""

from __future__ import annotations

import argparse
import io
import os
import random
import sys
from datetime import date, datetime, timedelta

# ---------------------------------------------------------------------------
# Bootstrap Django — funciona dentro do container (/app) e num checkout local.
# ---------------------------------------------------------------------------
for _p in ("/app", os.path.join(os.path.dirname(__file__), "..", "..", "backend")):
    _p = os.path.abspath(_p)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix.settings")

import django  # noqa: E402

django.setup()

from django.core.files.base import ContentFile  # noqa: E402
from django.utils import timezone  # noqa: E402

from secmatrix.models import (  # noqa: E402
    User,
    Company,
    Framework,
    PentestType,
    Pentest,
    PentestMember,
    PentestScope,
    PentestScheduleItem,
    PentestRequirement,
    Activity,
    ActivityEvidence,
    MitreTechnique,
    MitreTactic,
    OwaspItem,
    OwaspTestGuide,
    DetectionTool,
    DetectionLog,
    ResponseLog,
    DetectionEvidence,
    TacticalPosition,
    Retest,
    RetestActivity,
    RetestEvidence,
    Report,
)

# ---------------------------------------------------------------------------
# Constantes da demonstração
# ---------------------------------------------------------------------------
DEMO_DOMAIN = "tests.local"
# OTP fixo do usuário de demonstração — o script de captura de screenshots usa
# esta mesma chave para gerar o código TOTP e autenticar. NÃO é segredo: é só
# para a demo local.
DEMO_OTP_KEY = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"  # base32 (demo only)
DEMO_ADMIN_EMAIL = f"demo@{DEMO_DOMAIN}"
DEMO_ADMIN_PASSWORD = "Demo@2026!"

RND = random.Random(20261216)
NOW = timezone.now()


def ago(days=0):
    return (NOW - timedelta(days=days)).date()


# ---------------------------------------------------------------------------
# Imagem de evidência (PNG) — placeholder "screenshot" simples.
# ---------------------------------------------------------------------------
def make_evidence_png(title: str, subtitle: str = "") -> bytes:
    """Gera um PNG simulando um screenshot de terminal/evidência."""
    try:
        from PIL import Image, ImageDraw

        w, h = 900, 520
        img = Image.new("RGB", (w, h), (13, 17, 23))
        d = ImageDraw.Draw(img)
        # barra de título
        d.rectangle([0, 0, w, 40], fill=(30, 36, 46))
        for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
            d.ellipse([16 + i * 24, 14, 28 + i * 24, 26], fill=c)
        d.text((110, 14), title[:70], fill=(220, 226, 234))
        # "prompt" lines
        lines = [
            "$ " + subtitle if subtitle else "$ ./run-check.sh --target app.tests.local",
            "[*] Starting assessment ...",
            "[+] request: GET /api/v1/users?id=1 OR 1=1-- -",
            "[+] response: 200 OK  (anomalous: full user list returned)",
            "[!] FINDING confirmed — see details in the report.",
            "",
            "token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.DEMO.DATA",
        ]
        y = 64
        for ln in lines:
            d.text((20, y), ln, fill=(126, 231, 135) if ln.startswith("[+]")
                   else (231, 126, 126) if ln.startswith("[!]")
                   else (200, 206, 214))
            y += 28
        d.rectangle([0, h - 26, w, h], fill=(30, 36, 46))
        d.text((16, h - 22), "tests.local — fictitious demo evidence", fill=(140, 148, 158))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        # Fallback: 1x1 PNG transparente (válido).
        import base64

        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAAWgmWQ0AAAAASUVORK5CYII="
        )


# ---------------------------------------------------------------------------
# Limpeza de dados de demonstração anteriores (idempotência).
# ---------------------------------------------------------------------------
DEMO_COMPANY_NAMES = [
    "Empresa Exemplo Ltda",
    "Acme Tecnologia S.A.",
    "Banco Demonstração S.A.",
]
# Empresa de idioma inglês, usada nos testes de exemplo cujo relatório é
# exportado em EN (report_language="en").
DEMO_EN_COMPANY_NAME = "Example Corp."
DEMO_TYPE_SLUG_PREFIX = "demo-"


def clean_demo():
    print("==> Limpando dados de demonstração anteriores...")
    # Pentests das empresas de demo caem em cascata (activities, evidences,
    # detections, retests, scope, schedule, requirements, reports...).
    Company.objects.filter(
        name__in=DEMO_COMPANY_NAMES + [DEMO_EN_COMPANY_NAME]
    ).delete()
    PentestType.objects.filter(slug__startswith=DEMO_TYPE_SLUG_PREFIX).delete()
    DetectionTool.objects.filter(name__startswith="[demo] ").delete()
    User.objects.filter(email__endswith=f"@{DEMO_DOMAIN}").delete()


# ---------------------------------------------------------------------------
# Usuários
# ---------------------------------------------------------------------------
def make_user(email, first, last, is_admin=False, company_name="Sec4US"):
    u = User.objects.filter(email=email).first()
    if not u:
        u = User(email=email)
    u.first_name = first
    u.last_name = last
    u.is_admin = is_admin
    u.is_active = True
    u.company_name = company_name
    u.otp_key = DEMO_OTP_KEY
    u.set_password(DEMO_ADMIN_PASSWORD)
    u.save()
    return u


# ---------------------------------------------------------------------------
# Texto rico de apoio (markdown) para deixar as telas realistas.
# ---------------------------------------------------------------------------
# Textos de apoio por idioma (pt-br / en), mantidos simétricos para permitir
# gerar testes de exemplo completos em cada idioma.
OVERVIEW = {
    "pt-br": (
        "Este relatório apresenta os resultados do teste de intrusão conduzido "
        "sobre os ativos no escopo. O objetivo foi identificar vulnerabilidades "
        "exploráveis e avaliar a capacidade de **detecção e resposta** da equipe "
        "de defesa."
    ),
    "en": (
        "This report presents the results of the penetration test carried out "
        "against the in-scope assets. The goal was to identify exploitable "
        "vulnerabilities and assess the defense team's **detection and response** "
        "capability."
    ),
}
SCOPE = {
    "pt-br": (
        "O escopo contemplou as aplicações e serviços expostos listados na tabela "
        "de escopo, em ambiente de homologação equivalente ao de produção."
    ),
    "en": (
        "The scope covered the exposed applications and services listed in the "
        "scope table, in a staging environment equivalent to production."
    ),
}
METHOD = {
    "pt-br": (
        "A avaliação seguiu uma abordagem estruturada por fases: reconhecimento, "
        "enumeração, exploração, pós-exploração e reporte, mapeada ao framework de "
        "referência do tipo de teste."
    ),
    "en": (
        "The assessment followed a structured, phased approach — reconnaissance, "
        "enumeration, exploitation, post-exploitation and reporting — mapped to "
        "the reference framework of the test type."
    ),
}
PENTEST_OBS = {
    "pt-br": "Não houve indisponibilidade durante os testes.",
    "en": "No downtime occurred during the tests.",
}
PENTEST_FINAL = {
    "pt-br": (
        "Recomenda-se a correção dos achados por ordem de severidade e um "
        "reteste posterior."
    ),
    "en": (
        "We recommend remediating the findings in order of severity, followed "
        "by a retest."
    ),
}

RISKS = ["critical", "high", "medium", "low", "info"]
STATUSES = ["success", "caveat", "failure"]

# Rótulos de evidências por idioma.
EVIDENCE_TEXT = {
    "pt-br": {
        "note_name": "Resumo do achado",
        "note_body": "Foi possível explorar a falha e obter acesso não autorizado. Evidências anexadas.\n",
        "txt_name": "HTTP request/response",
        "img_name": "Screenshot da PoC",
    },
    "en": {
        "note_name": "Finding summary",
        "note_body": "We were able to exploit the flaw and gain unauthorized access. Evidence attached.\n",
        "txt_name": "HTTP request/response",
        "img_name": "PoC screenshot",
    },
}


def add_evidences(activity, uploader, team="red_team", lang="pt-br"):
    """Cria evidências de nota, texto e imagem para uma atividade."""
    t = EVIDENCE_TEXT.get(lang, EVIDENCE_TEXT["pt-br"])

    # Nota (texto em markdown no arquivo)
    note = ActivityEvidence(
        activity=activity, name=t["note_name"], file_name="nota.md",
        file_type="note", order=0, uploaded_by=uploader, team=team,
    )
    note.file.save("nota.md", ContentFile(t["note_body"].encode()), save=True)

    # Texto / request bruto (conteúdo HTTP é neutro de idioma)
    txt = ActivityEvidence(
        activity=activity, name=t["txt_name"], file_name="request.txt",
        file_type="text", order=1, uploaded_by=uploader, team=team,
    )
    txt.file.save("request.txt", ContentFile(
        ("GET /api/v1/users?id=1%20OR%201=1 HTTP/1.1\nHost: app.tests.local\n\n"
         "HTTP/1.1 200 OK\nContent-Type: application/json\n\n"
         '[{"id":1,"user":"admin"},{"id":2,"user":"jsilva"}]\n').encode()), save=True)

    # Imagem (screenshot simulado)
    png = make_evidence_png(activity.name, subtitle="./poc.sh --target app.tests.local")
    img = ActivityEvidence(
        activity=activity, name=t["img_name"], file_name="poc.png",
        file_type="image", order=2, uploaded_by=uploader, team=team,
    )
    img.file.save("poc.png", ContentFile(png), save=True)
    img.thumbnail.save("poc_thumb.png", ContentFile(png), save=True)


# ---------------------------------------------------------------------------
# Construção de atividades por tipo de framework
# ---------------------------------------------------------------------------
# Achados de exemplo por idioma. O inglês cobre os tipos exportados como
# relatório (owasp_web e mitre); os demais tipos (api/mobile) são apenas PT-BR,
# usados nos screenshots, e caem no fallback pt-br quando chamados em outro idioma.
OWASP_FINDINGS = {
    "pt-br": {
        "owasp_web": [
            ("SQL Injection no parâmetro id", "critical",
             "A aplicação concatena o parâmetro `id` diretamente na query SQL, "
             "permitindo injeção e leitura de toda a base de usuários.",
             "Utilizar *prepared statements* / consultas parametrizadas e validar a entrada."),
            ("Cross-Site Scripting (XSS) refletido", "high",
             "O campo de busca reflete a entrada do usuário sem codificação, "
             "permitindo execução de JavaScript arbitrário.",
             "Codificar a saída conforme o contexto (HTML/JS) e aplicar CSP."),
            ("Controle de acesso quebrado (IDOR)", "high",
             "É possível acessar recursos de outros usuários alterando o "
             "identificador na URL.",
             "Validar autorização por objeto no servidor para cada requisição."),
            ("Cabeçalhos de segurança ausentes", "low",
             "Faltam cabeçalhos como HSTS, X-Content-Type-Options e CSP.",
             "Configurar os cabeçalhos de segurança no servidor web."),
        ],
        "owasp_api": [
            ("BOLA — Broken Object Level Authorization", "critical",
             "Endpoints da API retornam objetos de outros tenants sem verificar "
             "a propriedade do recurso.",
             "Aplicar verificação de autorização por objeto em cada endpoint."),
            ("Exposição excessiva de dados", "medium",
             "A API retorna atributos sensíveis (hash de senha, tokens) no corpo "
             "da resposta.",
             "Serializar apenas os campos necessários (allow-list)."),
            ("Falta de rate limiting", "medium",
             "Endpoints de autenticação não limitam tentativas, permitindo "
             "força bruta.",
             "Implementar rate limiting e proteção contra automação."),
        ],
        "owasp_mobile": [
            ("Armazenamento inseguro de dados", "high",
             "Credenciais e tokens são gravados em claro no armazenamento local "
             "do dispositivo.",
             "Utilizar o Keystore/Keychain e criptografar dados sensíveis."),
            ("Comunicação insegura", "medium",
             "O app aceita certificados TLS inválidos, viabilizando MITM.",
             "Implementar *certificate pinning* e validar a cadeia TLS."),
            ("Engenharia reversa facilitada", "low",
             "O binário não possui ofuscação nem detecção de root/jailbreak.",
             "Aplicar ofuscação e verificações de integridade em runtime."),
        ],
    },
    "en": {
        "owasp_web": [
            ("SQL Injection in the id parameter", "critical",
             "The application concatenates the `id` parameter directly into the "
             "SQL query, allowing injection and reading the entire user database.",
             "Use *prepared statements* / parameterized queries and validate input."),
            ("Reflected Cross-Site Scripting (XSS)", "high",
             "The search field reflects user input without encoding, allowing "
             "arbitrary JavaScript execution.",
             "Apply context-aware output encoding (HTML/JS) and a CSP."),
            ("Broken Access Control (IDOR)", "high",
             "Other users' resources can be accessed by changing the identifier "
             "in the URL.",
             "Enforce per-object authorization on the server for every request."),
            ("Missing security headers", "low",
             "Headers such as HSTS, X-Content-Type-Options and CSP are missing.",
             "Configure the security headers on the web server."),
        ],
    },
}

MITRE_FINDINGS = {
    "pt-br": [
        ("Phishing com anexo malicioso", "high",
         "Foi possível obter execução inicial via e-mail de phishing com anexo.",
         "Treinamento de conscientização e filtragem avançada de e-mail."),
        ("Despejo de credenciais do LSASS", "critical",
         "Credenciais foram extraídas da memória do processo LSASS.",
         "Habilitar Credential Guard e restringir privilégios de debug."),
        ("Movimentação lateral via SMB", "high",
         "Uso de credenciais válidas para movimentação lateral por SMB.",
         "Segmentação de rede e monitoração de autenticações anômalas."),
        ("Persistência via tarefa agendada", "medium",
         "Criada tarefa agendada para manter acesso após reinício.",
         "Monitorar criação de tarefas e aplicar allow-listing."),
        ("Exfiltração sobre canal HTTPS", "medium",
         "Dados exfiltrados por canal criptografado para servidor externo.",
         "Inspeção TLS e DLP de egresso."),
    ],
    "en": [
        ("Phishing with a malicious attachment", "high",
         "Initial execution was achieved via a phishing email with an attachment.",
         "Awareness training and advanced email filtering."),
        ("LSASS credential dumping", "critical",
         "Credentials were extracted from the LSASS process memory.",
         "Enable Credential Guard and restrict debug privileges."),
        ("Lateral movement over SMB", "high",
         "Valid credentials were used for lateral movement over SMB.",
         "Network segmentation and monitoring of anomalous authentications."),
        ("Persistence via scheduled task", "medium",
         "A scheduled task was created to keep access after reboot.",
         "Monitor task creation and apply allow-listing."),
        ("Exfiltration over an HTTPS channel", "medium",
         "Data was exfiltrated over an encrypted channel to an external server.",
         "TLS inspection and egress DLP."),
    ],
}


def build_owasp_activities(pentest, framework, analyst, lang="pt-br"):
    items = list(OwaspItem.objects.filter(framework=framework).order_by("order")[:12])
    by_lang = OWASP_FINDINGS.get(lang, {})
    findings = (by_lang.get(framework.framework_type)
                or OWASP_FINDINGS["pt-br"].get(framework.framework_type, []))
    created = []
    for i, (name, risk, desc, rec) in enumerate(findings):
        item = items[i % len(items)] if items else None
        act = Activity.objects.create(
            pentest=pentest, framework=framework, owasp_item=item,
            name=name, description=desc, recommendation=rec,
            status=RND.choice(STATUSES), risk=risk, display_order=i,
            start_datetime=NOW - timedelta(days=10 - i, hours=2),
            end_datetime=NOW - timedelta(days=10 - i, hours=1),
        )
        if item:
            guides = list(OwaspTestGuide.objects.filter(owasp_item=item)[:2])
            if guides:
                act.owasp_test_guides.set(guides)
        add_evidences(act, analyst, lang=lang)
        created.append(act)
    return created


def build_mitre_activities(pentest, framework, analyst, domain="enterprise", lang="pt-br"):
    techniques = list(
        MitreTechnique.objects.filter(domain=domain, parent__isnull=True)
        .prefetch_related("tactics")
        .order_by("mitre_id")
    )
    # só técnicas que possuem ao menos uma tática
    techniques = [t for t in techniques if t.tactics.exists()][:40]
    RND.shuffle(techniques)
    findings = MITRE_FINDINGS.get(lang) or MITRE_FINDINGS["pt-br"]
    created = []
    for i, (name, risk, desc, rec) in enumerate(findings):
        tech = techniques[i] if i < len(techniques) else None
        tactic = tech.tactics.first() if tech else None
        act = Activity.objects.create(
            pentest=pentest, framework=framework, technique=tech, tactic=tactic,
            name=name, description=desc, recommendation=rec,
            status=RND.choice(STATUSES), risk=risk, display_order=i,
            start_datetime=NOW - timedelta(days=8 - i, hours=3),
            end_datetime=NOW - timedelta(days=8 - i, hours=2),
            origin=["10.0.0.5"], destination=["10.0.20.10"],
        )
        add_evidences(act, analyst, lang=lang)
        created.append(act)
    return created


# ---------------------------------------------------------------------------
# Blue/Purple Team
# ---------------------------------------------------------------------------
# Perfis realistas de detecção/resposta por cenário. Cada perfil descreve
# como a atividade do Red Team foi (ou não) vista pela(s) ferramenta(s) e pelo
# SIEM, com os tempos de detecção (MTTD) e contenção (MTTC) por canal, em horas
# e minutos relativos ao início do cenário. O painel "Detecção Consolidada —
# Ferramentas vs SIEM" é alimentado por status_tool/status_siem, pelos tempos
# por canal e pela lista de ferramentas; manter variedade deixa o gráfico
# realista (bloqueios, detecções totais/parciais e cenários não detectados).
DETECTION_PROFILES = [
    dict(status_tool="blocked", status_siem="detected",
         method="edr", src="edr", tool_names=["EDR/XDR", "SIEM", "Firewall"],
         mttd_tool_h=2.0, mttd_siem_h=5.5, mttc_tool_m=3, mttc_siem_m=6,
         confidence="high", respond=True, resp_status="eradicated"),
    dict(status_tool="detected", status_siem="detected",
         method="siem", src="siem", tool_names=["SIEM", "EDR/XDR"],
         mttd_tool_h=4.0, mttd_siem_h=8.0, mttc_tool_m=5, mttc_siem_m=7,
         confidence="high", respond=True, resp_status="contained"),
    dict(status_tool="partial_block", status_siem="partial_detect",
         method="waf", src="waf", tool_names=["WAF", "EDR/XDR"],
         mttd_tool_h=3.0, mttd_siem_h=10.0, mttc_tool_m=4, mttc_siem_m=9,
         confidence="medium", respond=True, resp_status="recovered"),
    dict(status_tool="detected", status_siem="not_detected",
         method="ids_ips", src="ids", tool_names=["IDS/IPS"],
         mttd_tool_h=6.0, mttd_siem_h=None, mttc_tool_m=8, mttc_siem_m=None,
         confidence="medium", respond=True, resp_status="closed"),
    dict(status_tool="not_detected", status_siem="not_detected",
         method="manual", src="manual", tool_names=[],
         mttd_tool_h=None, mttd_siem_h=None, mttc_tool_m=None, mttc_siem_m=None,
         confidence="low", respond=False, resp_status=None),
    dict(status_tool="blocked", status_siem="blocked",
         method="siem", src="siem", tool_names=["Firewall", "SIEM"],
         mttd_tool_h=1.0, mttd_siem_h=2.0, mttc_tool_m=1, mttc_siem_m=2,
         confidence="critical", respond=True, resp_status="closed"),
]

# Rótulos do Blue/Purple Team por idioma.
DETECTION_SOURCE_TEXT = {
    "pt-br": {"edr": "EDR endpoints", "siem": "SIEM corporativo",
              "waf": "WAF perimetral", "ids": "Sensor IDS/IPS",
              "manual": "Análise manual (pós-exercício)"},
    "en": {"edr": "EDR endpoints", "siem": "Corporate SIEM",
           "waf": "Perimeter WAF", "ids": "IDS/IPS sensor",
           "manual": "Manual analysis (post-exercise)"},
}
TACTICAL_POSITIONS = {
    "pt-br": ["SOC", "NOC", "Data Center", "Perímetro"],
    "en": ["SOC", "NOC", "Data Center", "Perimeter"],
}
BLUE_TEXT = {
    "pt-br": {
        "det_obs": "Correlação de alertas entre EDR e SIEM; ticket aberto no SOC.",
        "resp_contain": "Host isolado da rede e sessão encerrada.",
        "resp_erad": "Artefato removido e credenciais rotacionadas.",
        "resp_recover": "Host reimaginado e reintegrado ao domínio.",
        "siem_alert": "Alerta do SIEM",
        "siem_alert_prefix": "Alerta do SIEM — ",
    },
    "en": {
        "det_obs": "Alert correlation between EDR and SIEM; ticket opened with the SOC.",
        "resp_contain": "Host isolated from the network and session terminated.",
        "resp_erad": "Artifact removed and credentials rotated.",
        "resp_recover": "Host reimaged and rejoined to the domain.",
        "siem_alert": "SIEM alert",
        "siem_alert_prefix": "SIEM alert — ",
    },
}


def build_blue_team(pentest, activities, blue_user, tools, lang="pt-br"):
    sources = DETECTION_SOURCE_TEXT.get(lang, DETECTION_SOURCE_TEXT["pt-br"])
    bt = BLUE_TEXT.get(lang, BLUE_TEXT["pt-br"])
    for i, n in enumerate(TACTICAL_POSITIONS.get(lang, TACTICAL_POSITIONS["pt-br"])):
        TacticalPosition.objects.create(pentest=pentest, name=n, order=i)

    # Ferramentas indexadas pelo nome "limpo" (sem o prefixo "[demo] ").
    tool_by_name = {t.name.replace("[demo] ", ""): t for t in tools}
    hour = timedelta(hours=1)
    minute = timedelta(minutes=1)

    for i, act in enumerate(activities):
        prof = DETECTION_PROFILES[i % len(DETECTION_PROFILES)]
        base = act.start_datetime or NOW

        tool_det = base + prof["mttd_tool_h"] * hour if prof["mttd_tool_h"] is not None else None
        siem_det = base + prof["mttd_siem_h"] * hour if prof["mttd_siem_h"] is not None else None
        tool_con = tool_det + prof["mttc_tool_m"] * minute if (tool_det and prof["mttc_tool_m"]) else None
        siem_con = siem_det + prof["mttc_siem_m"] * minute if (siem_det and prof["mttc_siem_m"]) else None
        seen = [t for t in (tool_det, siem_det) if t]
        first_seen = min(seen) if seen else (act.end_datetime or NOW)

        det = DetectionLog.objects.create(
            pentest=pentest, activity=act, detected_by=blue_user,
            detected_at=first_seen,
            detection_method=prof["method"], detection_source=sources[prof["src"]],
            is_true_positive=True, confidence=prof["confidence"],
            status=prof["status_tool"],
            status_tool=prof["status_tool"], status_siem=prof["status_siem"],
            tool_detected_at=tool_det, tool_contained_at=tool_con,
            siem_detected_at=siem_det, siem_contained_at=siem_con,
            observations=bt["det_obs"],
        )
        det_tools = [tool_by_name[n] for n in prof["tool_names"] if n in tool_by_name]
        if det_tools:
            det.tools.set(det_tools)

        resp = None
        if prof["respond"]:
            r_start = first_seen + timedelta(minutes=10)
            resp = ResponseLog.objects.create(
                detection=det, responded_by=blue_user,
                response_started_at=r_start,
                response_completed_at=r_start + timedelta(hours=1),
                containment_action=bt["resp_contain"],
                eradication_action=bt["resp_erad"],
                recovery_action=bt["resp_recover"],
                status=prof["resp_status"],
            )

        # Evidência de detecção só faz sentido quando houve alguma detecção.
        if seen:
            png = make_evidence_png(bt["siem_alert_prefix"] + act.name, subtitle="rule: suspicious-auth")
            ev = DetectionEvidence(
                detection=det, response=resp, name=bt["siem_alert"],
                file_name="alerta.png", file_type="image",
            )
            ev.file.save("alerta.png", ContentFile(png), save=True)
            ev.thumbnail.save("alerta_thumb.png", ContentFile(png), save=True)


# ---------------------------------------------------------------------------
# Retest
# ---------------------------------------------------------------------------
RETEST_TEXT = {
    "pt-br": {"name": "Reteste 01 — correções",
              "obs": "Verificado após a correção aplicada pelo cliente.",
              "ev_name": "Evidência de reteste", "ev_prefix": "Reteste — "},
    "en": {"name": "Retest 01 — fixes",
           "obs": "Verified after the fix applied by the client.",
           "ev_name": "Retest evidence", "ev_prefix": "Retest — "},
}


def build_retest(pentest, activities, analyst, lang="pt-br"):
    rtx = RETEST_TEXT.get(lang, RETEST_TEXT["pt-br"])
    rt = Retest.objects.create(
        pentest=pentest, name=rtx["name"], analyst=analyst,
        start_date=ago(2), end_date=ago(1),
    )
    rstatus = ["mitigated", "not_fixed", "not_reproducible"]
    for i, act in enumerate(activities[:3]):
        ra = RetestActivity.objects.create(
            retest=rt, activity=act, status=rstatus[i % len(rstatus)],
            observations=rtx["obs"],
        )
        png = make_evidence_png(rtx["ev_prefix"] + act.name, subtitle="revalidation")
        ev = RetestEvidence(
            retest_activity=ra, name=rtx["ev_name"],
            file_name="retest.png", file_type="image",
        )
        ev.file.save("retest.png", ContentFile(png), save=True)
    return rt


# ---------------------------------------------------------------------------
# Escopo / Cronograma / Requisitos
# ---------------------------------------------------------------------------
SCOPE_TEXT = {
    "pt-br": {
        "scope": [
            ("Aplicação Web (app.tests.local)", "Portal transacional de clientes."),
            ("API REST (api.tests.local)", "API pública v1 e v2."),
            ("Rede interna (10.0.0.0/16)", "Segmento corporativo de homologação."),
        ],
        "schedule": ["Planejamento e setup", "Execução dos testes", "Reteste",
                     "Entrega do relatório"],
        "reqs": [
            ("Credenciais de teste", "credential", "Dois usuários (comum e admin)."),
            ("Acesso VPN", "access", "Acesso à VPN de homologação."),
            ("Lista de IPs/hosts", "other", "Inventário dos ativos no escopo."),
        ],
    },
    "en": {
        "scope": [
            ("Web application (app.tests.local)", "Customer transactional portal."),
            ("REST API (api.tests.local)", "Public API v1 and v2."),
            ("Internal network (10.0.0.0/16)", "Corporate staging segment."),
        ],
        "schedule": ["Planning and setup", "Test execution", "Retest",
                     "Report delivery"],
        "reqs": [
            ("Test credentials", "credential", "Two users (standard and admin)."),
            ("VPN access", "access", "Access to the staging VPN."),
            ("IP/host list", "other", "Inventory of the in-scope assets."),
        ],
    },
}


def build_scope_schedule_reqs(pentest, author, lang="pt-br"):
    sx = SCOPE_TEXT.get(lang, SCOPE_TEXT["pt-br"])
    for i, (name, desc) in enumerate(sx["scope"]):
        PentestScope.objects.create(
            pentest=pentest, name=name, description=desc,
            display_order=i, created_by=author,
        )
    base = ago(14)
    sched_dates = [
        (base, base + timedelta(days=2)),
        (base + timedelta(days=2), base + timedelta(days=9)),
        (base + timedelta(days=10), base + timedelta(days=11)),
        (base + timedelta(days=12), None),  # milestone
    ]
    for i, name in enumerate(sx["schedule"]):
        sd, ed = sched_dates[i]
        PentestScheduleItem.objects.create(
            pentest=pentest, name=name, start_date=sd, end_date=ed,
            display_order=i, created_by=author,
        )
    for i, (name, rtype, details) in enumerate(sx["reqs"]):
        PentestRequirement.objects.create(
            pentest=pentest, name=name, requirement_type=rtype, details=details,
            fulfilled=(i < 2), created_by=author,
        )


# ---------------------------------------------------------------------------
# Geração + exportação de relatórios bilíngues (EN/PT)
# ---------------------------------------------------------------------------
# Diretório (dentro do container) onde os PDFs de demonstração são exportados
# para depois serem copiados para docs/reports/. Veja tests/seed-demo.sh.
DEMO_REPORTS_OUT = os.environ.get("DEMO_REPORTS_OUT", "/app/demo_reports")


def _export_report_pdf(report, out_dir, filename):
    """Copia o PDF gerado de um Report para out_dir/filename."""
    report.file.open("rb")
    try:
        data = report.file.read()
    finally:
        report.file.close()
    path = os.path.join(out_dir, filename)
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"   Exportado: {path} ({len(data)} bytes)")


def _lang_suffix(lang):
    return "pt" if (lang or "pt-br").startswith("pt") else "en"


def generate_and_export(base_key, report, retest, out_dir):
    """Gera o relatório (no idioma da empresa do pentest) e exporta o PDF como
    ``{base_key}-{pt|en}.pdf``.

    Se ``retest`` for informado, o relatório é vinculado a ele — incluindo o
    status e as evidências do reteste em cada apontamento (mesmo seletor
    "Reteste (opcional)" da tela de Novo Relatório).
    """
    from secmatrix.services.report_generator import generate_pentest_report

    report.retest = retest
    report.save(update_fields=["retest"])
    generate_pentest_report(report)
    suffix = _lang_suffix(report.pentest.company.report_language)
    _export_report_pdf(report, out_dir, f"{base_key}-{suffix}.pdf")


# Nome em inglês dos tipos exportados (os demais ficam só em PT, p/ screenshots).
TYPE_NAME_EN = {
    "web": "Web Application",
    "infra": "Infrastructure / Red Team",
}


def build_full_pentest(*, tname, tslug, color, blue_enabled, ftype, framework,
                       company, lang, analyst1, analyst2, blue, tools,
                       pentest_type=None):
    """Cria um pentest de demonstração completo no idioma ``lang`` (membros,
    escopo/cronograma/requisitos, apontamentos + evidências, Blue/Purple Team,
    reteste e um Report pendente). Retorna (pentest, acts, retest, report).

    Se ``pentest_type`` for informado, reutiliza o tipo existente em vez de
    criar um novo — usado para que o teste EN pendure no mesmo tipo do PT e não
    duplique a lista de Tipos de Teste. O nome PT do tipo não vaza no relatório:
    o PDF não renderiza ``pentest_type_display`` (ele só alimenta narrativas
    padrão quando o conteúdo do teste está vazio, e aqui não está)."""
    if pentest_type is not None:
        ptype = pentest_type
    else:
        desc = (f"{tname} test type (demo data)." if lang == "en"
                else f"Teste do tipo {tname} (dados de demonstração).")
        ptype = PentestType.objects.create(
            name=tname, slug=f"{DEMO_TYPE_SLUG_PREFIX}{tslug}", color=color,
            description=desc, blue_team_enabled=blue_enabled,
        )
        ptype.frameworks.set([framework])

    pentest = Pentest.objects.create(
        name=f"{tname} — {company.name.split()[0]} 2026",
        company=company, pentest_type=ptype,
        start_date=ago(14), end_date=ago(1),
        methodology_type=RND.choice(["black_box", "gray_box", "white_box"]),
        blue_team_enabled=blue_enabled,
        overview=OVERVIEW[lang], scope=SCOPE[lang], methodology=METHOD[lang],
        observations=PENTEST_OBS[lang], final_considerations=PENTEST_FINAL[lang],
    )

    PentestMember.objects.create(pentest=pentest, user=analyst1, team="red_team")
    PentestMember.objects.create(pentest=pentest, user=analyst2, team="red_team")
    if blue_enabled:
        team = "purple_team" if tslug == "purple" else "blue_team"
        PentestMember.objects.create(pentest=pentest, user=blue, team=team)

    build_scope_schedule_reqs(pentest, analyst1, lang=lang)

    if ftype.startswith("owasp"):
        acts = build_owasp_activities(pentest, framework, analyst1, lang=lang)
    else:
        domain = "ics" if ftype == "mitre_ics" else "enterprise"
        acts = build_mitre_activities(pentest, framework, analyst1, domain=domain, lang=lang)

    if blue_enabled and acts:
        build_blue_team(pentest, acts, blue, tools, lang=lang)

    rt = build_retest(pentest, acts, analyst2, lang=lang) if acts else None

    # The PDF renders the narrative sections from the Report's own fields (not
    # the pentest's). Populate them per-language so the report shows authored,
    # localized text instead of the generic default narrative — the default
    # overview/scope embed {pentest_type_display} (the pentest type NAME), which
    # would otherwise leak the Portuguese type name into the English report now
    # that EN and PT tests share one pentest type.
    rpt = Report.objects.create(
        pentest=pentest, generated_by=analyst1, status="pending",
        classification="tlp_red", version="v1.0", format="pdf",
        overview=OVERVIEW[lang], scope=SCOPE[lang], methodology=METHOD[lang],
        observations=PENTEST_OBS[lang], final_considerations=PENTEST_FINAL[lang],
    )
    return pentest, acts, rt, rpt


# ---------------------------------------------------------------------------
# Main seed
# ---------------------------------------------------------------------------
def seed(generate_report=True):
    print("==> Criando usuários de demonstração...")
    make_user(DEMO_ADMIN_EMAIL, "Demo", "Admin", is_admin=True)
    analyst1 = make_user(f"ana.silva@{DEMO_DOMAIN}", "Ana", "Silva")
    analyst2 = make_user(f"bruno.costa@{DEMO_DOMAIN}", "Bruno", "Costa")
    blue = make_user(f"blue.defesa@{DEMO_DOMAIN}", "Carla", "Defesa",
                     company_name="Blue Team")

    print("==> Criando ferramentas de detecção (global)...")
    tools = [
        DetectionTool.objects.create(name=f"[demo] {n}", order=i)
        for i, n in enumerate(["Firewall", "EDR/XDR", "SIEM", "WAF", "IDS/IPS"])
    ]

    print("==> Criando empresas...")
    companies = {
        name: Company.objects.create(name=name, report_language="pt-br")
        for name in DEMO_COMPANY_NAMES
    }
    en_company = Company.objects.create(
        name=DEMO_EN_COMPANY_NAME, report_language="en",
    )

    def fw(ftype):
        return Framework.objects.filter(framework_type=ftype).first()

    # Definição dos tipos de teste: (nome PT, slug, cor, blue_team, framework_type)
    type_defs = [
        ("Aplicação Web", "web", "blue", False, "owasp_web"),
        ("API", "api", "teal", False, "owasp_api"),
        ("Aplicação Mobile", "mobile", "green", False, "owasp_mobile"),
        ("Infraestrutura / Red Team", "infra", "red", True, "mitre_attack"),
        ("Purple Team", "purple", "purple", True, "mitre_attack"),
        ("OT / ICS", "ics", "orange", True, "mitre_ics"),
    ]

    company_cycle = list(companies.values())
    pt_targets = {}  # tslug -> (pentest, acts, retest, report)

    # --- Testes PT-BR (um por tipo; alimentam os screenshots) ---
    for idx, (tname, tslug, color, blue_enabled, ftype) in enumerate(type_defs):
        framework = fw(ftype)
        if framework is None:
            print(f"   (aviso: framework '{ftype}' não ingerido; pulando tipo {tname})")
            continue
        print(f"==> Tipo de teste (PT): {tname}  [{framework}]")
        res = build_full_pentest(
            tname=tname, tslug=tslug, color=color, blue_enabled=blue_enabled,
            ftype=ftype, framework=framework,
            company=company_cycle[idx % len(company_cycle)], lang="pt-br",
            analyst1=analyst1, analyst2=analyst2, blue=blue, tools=tools,
        )
        if tslug in ("web", "infra"):
            pt_targets[tslug] = res

    # --- Testes EN separados (apenas os alvos exportados: web e infra) para que
    #     o relatório em inglês seja totalmente em inglês (dados + rótulos). ---
    en_targets = {}
    for tslug in ("web", "infra"):
        src = next((td for td in type_defs if td[1] == tslug), None)
        framework = fw(src[4]) if src else None
        pt = pt_targets.get(tslug)
        if not src or framework is None or pt is None:
            continue
        _, _, color, blue_enabled, ftype = src
        tname_en = TYPE_NAME_EN.get(tslug, src[0])
        # Reutiliza o MESMO tipo de teste do pentest PT para não duplicar a
        # lista de Tipos de Teste (demo-web / demo-infra servem os dois idiomas).
        shared_type = pt[0].pentest_type
        print(f"==> Teste (EN): {tname_en}  [reutilizando tipo {shared_type.slug}]")
        en_targets[tslug] = build_full_pentest(
            tname=tname_en, tslug=tslug, color=color, blue_enabled=blue_enabled,
            ftype=ftype, framework=framework, company=en_company, lang="en",
            analyst1=analyst1, analyst2=analyst2, blue=blue, tools=tools,
            pentest_type=shared_type,
        )

    if generate_report and (pt_targets or en_targets):
        os.makedirs(DEMO_REPORTS_OUT, exist_ok=True)
        print(f"==> Gerando e exportando relatórios para {DEMO_REPORTS_OUT} ...")

        def _specs(targets):
            # (base_key, report, retest). O arquivo sai como {base_key}-{pt|en}
            # conforme o idioma da empresa do pentest.
            if "web" in targets:
                pentest, acts, rt, rpt = targets["web"]
                yield ("owasp-web-report", rpt, None)  # SEM reteste
                if rt is not None:
                    # COM reteste: relatório adicional (v1.1), também na lista.
                    rpt2 = Report.objects.create(
                        pentest=pentest, generated_by=rpt.generated_by,
                        status="pending", classification="tlp_red",
                        version="v1.1", format="pdf", retest=rt,
                        # Carrega a mesma narrativa autoral/localizada do report
                        # base; sem isso o relatório cai na narrativa padrão, que
                        # embute o nome do tipo e vazaria PT no relatório EN.
                        overview=rpt.overview, scope=rpt.scope,
                        methodology=rpt.methodology,
                        observations=rpt.observations,
                        final_considerations=rpt.final_considerations,
                    )
                    yield ("owasp-web-report-with-retest", rpt2, rt)
            if "infra" in targets:
                pentest, acts, rt, rpt = targets["infra"]
                yield ("mitre-attack-report", rpt, None)

        specs = list(_specs(pt_targets)) + list(_specs(en_targets))
        for base_key, report, retest in specs:
            try:
                generate_and_export(base_key, report, retest, DEMO_REPORTS_OUT)
            except Exception as exc:  # noqa: BLE001
                print(f"   (aviso: falha ao gerar/exportar {base_key}: {exc})")

    print("\n✅ Seed concluído.")
    print(f"   Login de demonstração: {DEMO_ADMIN_EMAIL} / {DEMO_ADMIN_PASSWORD}")
    print(f"   (MFA/TOTP otp_key: {DEMO_OTP_KEY})")


def main():
    ap = argparse.ArgumentParser(description="Seed de dados de demonstração do SecMatrix.")
    ap.add_argument("--keep", action="store_true", help="Não limpar dados de demo antes.")
    ap.add_argument("--no-report", action="store_true", help="Não gerar o PDF de relatório.")
    args = ap.parse_args()

    if not args.keep:
        clean_demo()
    seed(generate_report=not args.no_report)


if __name__ == "__main__":
    main()
