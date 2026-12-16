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
DEMO_TYPE_SLUG_PREFIX = "demo-"


def clean_demo():
    print("==> Limpando dados de demonstração anteriores...")
    # Pentests das empresas de demo caem em cascata (activities, evidences,
    # detections, retests, scope, schedule, requirements, reports...).
    Company.objects.filter(name__in=DEMO_COMPANY_NAMES).delete()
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
OVERVIEW_MD = (
    "Este relatório apresenta os resultados do teste de intrusão conduzido "
    "sobre os ativos no escopo. O objetivo foi identificar vulnerabilidades "
    "exploráveis e avaliar a capacidade de **detecção e resposta** da equipe "
    "de defesa."
)
SCOPE_MD = (
    "O escopo contemplou as aplicações e serviços expostos listados na tabela "
    "de escopo, em ambiente de homologação equivalente ao de produção."
)
METHOD_MD = (
    "A avaliação seguiu uma abordagem estruturada por fases: reconhecimento, "
    "enumeração, exploração, pós-exploração e reporte, mapeada ao framework de "
    "referência do tipo de teste."
)

RISKS = ["critical", "high", "medium", "low", "info"]
STATUSES = ["success", "caveat", "failure"]


def add_evidences(activity, uploader, team="red_team"):
    """Cria evidências de nota, texto e imagem para uma atividade."""
    # Nota (texto em markdown no arquivo)
    note = ActivityEvidence(
        activity=activity, name="Resumo do achado", file_name="nota.md",
        file_type="note", order=0, uploaded_by=uploader, team=team,
    )
    note.file.save("nota.md", ContentFile(
        ("## Resumo\n\nFoi possível explorar a falha e obter acesso não "
         "autorizado. Evidências anexadas.\n").encode()), save=True)

    # Texto / request bruto
    txt = ActivityEvidence(
        activity=activity, name="HTTP request/response", file_name="request.txt",
        file_type="text", order=1, uploaded_by=uploader, team=team,
    )
    txt.file.save("request.txt", ContentFile(
        ("GET /api/v1/users?id=1%20OR%201=1 HTTP/1.1\nHost: app.tests.local\n\n"
         "HTTP/1.1 200 OK\nContent-Type: application/json\n\n"
         '[{"id":1,"user":"admin"},{"id":2,"user":"jsilva"}]\n').encode()), save=True)

    # Imagem (screenshot simulado)
    png = make_evidence_png(activity.name, subtitle="./poc.sh --target app.tests.local")
    img = ActivityEvidence(
        activity=activity, name="Screenshot da PoC", file_name="poc.png",
        file_type="image", order=2, uploaded_by=uploader, team=team,
    )
    img.file.save("poc.png", ContentFile(png), save=True)
    img.thumbnail.save("poc_thumb.png", ContentFile(png), save=True)


# ---------------------------------------------------------------------------
# Construção de atividades por tipo de framework
# ---------------------------------------------------------------------------
OWASP_SAMPLE_FINDINGS = {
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
}

MITRE_SAMPLE_FINDINGS = [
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
]


def build_owasp_activities(pentest, framework, analyst):
    items = list(OwaspItem.objects.filter(framework=framework).order_by("order")[:12])
    findings = OWASP_SAMPLE_FINDINGS.get(framework.framework_type, [])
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
        add_evidences(act, analyst)
        created.append(act)
    return created


def build_mitre_activities(pentest, framework, analyst, domain="enterprise"):
    techniques = list(
        MitreTechnique.objects.filter(domain=domain, parent__isnull=True)
        .prefetch_related("tactics")
        .order_by("mitre_id")
    )
    # só técnicas que possuem ao menos uma tática
    techniques = [t for t in techniques if t.tactics.exists()][:40]
    RND.shuffle(techniques)
    created = []
    for i, (name, risk, desc, rec) in enumerate(MITRE_SAMPLE_FINDINGS):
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
        add_evidences(act, analyst)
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
         method="edr", source="EDR endpoints", tool_names=["EDR/XDR", "SIEM", "Firewall"],
         mttd_tool_h=2.0, mttd_siem_h=5.5, mttc_tool_m=3, mttc_siem_m=6,
         confidence="high", respond=True, resp_status="eradicated"),
    dict(status_tool="detected", status_siem="detected",
         method="siem", source="SIEM corporativo", tool_names=["SIEM", "EDR/XDR"],
         mttd_tool_h=4.0, mttd_siem_h=8.0, mttc_tool_m=5, mttc_siem_m=7,
         confidence="high", respond=True, resp_status="contained"),
    dict(status_tool="partial_block", status_siem="partial_detect",
         method="waf", source="WAF perimetral", tool_names=["WAF", "EDR/XDR"],
         mttd_tool_h=3.0, mttd_siem_h=10.0, mttc_tool_m=4, mttc_siem_m=9,
         confidence="medium", respond=True, resp_status="recovered"),
    dict(status_tool="detected", status_siem="not_detected",
         method="ids_ips", source="Sensor IDS/IPS", tool_names=["IDS/IPS"],
         mttd_tool_h=6.0, mttd_siem_h=None, mttc_tool_m=8, mttc_siem_m=None,
         confidence="medium", respond=True, resp_status="closed"),
    dict(status_tool="not_detected", status_siem="not_detected",
         method="manual", source="Análise manual (pós-exercício)", tool_names=[],
         mttd_tool_h=None, mttd_siem_h=None, mttc_tool_m=None, mttc_siem_m=None,
         confidence="low", respond=False, resp_status=None),
    dict(status_tool="blocked", status_siem="blocked",
         method="siem", source="SIEM corporativo", tool_names=["Firewall", "SIEM"],
         mttd_tool_h=1.0, mttd_siem_h=2.0, mttc_tool_m=1, mttc_siem_m=2,
         confidence="critical", respond=True, resp_status="closed"),
]


def build_blue_team(pentest, activities, blue_user, tools):
    for i, n in enumerate(["SOC", "NOC", "Data Center", "Perímetro"]):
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
            detection_method=prof["method"], detection_source=prof["source"],
            is_true_positive=True, confidence=prof["confidence"],
            status=prof["status_tool"],
            status_tool=prof["status_tool"], status_siem=prof["status_siem"],
            tool_detected_at=tool_det, tool_contained_at=tool_con,
            siem_detected_at=siem_det, siem_contained_at=siem_con,
            observations="Correlação de alertas entre EDR e SIEM; ticket aberto no SOC.",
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
                containment_action="Host isolado da rede e sessão encerrada.",
                eradication_action="Artefato removido e credenciais rotacionadas.",
                recovery_action="Host reimaginado e reintegrado ao domínio.",
                status=prof["resp_status"],
            )

        # Evidência de detecção só faz sentido quando houve alguma detecção.
        if seen:
            png = make_evidence_png("Alerta do SIEM — " + act.name, subtitle="rule: suspicious-auth")
            ev = DetectionEvidence(
                detection=det, response=resp, name="Alerta do SIEM",
                file_name="alerta.png", file_type="image",
            )
            ev.file.save("alerta.png", ContentFile(png), save=True)
            ev.thumbnail.save("alerta_thumb.png", ContentFile(png), save=True)


# ---------------------------------------------------------------------------
# Retest
# ---------------------------------------------------------------------------
def build_retest(pentest, activities, analyst):
    rt = Retest.objects.create(
        pentest=pentest, name="Reteste 01 — correções", analyst=analyst,
        start_date=ago(2), end_date=ago(1),
    )
    rstatus = ["mitigated", "not_fixed", "not_reproducible"]
    for i, act in enumerate(activities[:3]):
        ra = RetestActivity.objects.create(
            retest=rt, activity=act, status=rstatus[i % len(rstatus)],
            observations="Verificado após a correção aplicada pelo cliente.",
        )
        png = make_evidence_png("Reteste — " + act.name, subtitle="revalidation")
        ev = RetestEvidence(
            retest_activity=ra, name="Evidência de reteste",
            file_name="retest.png", file_type="image",
        )
        ev.file.save("retest.png", ContentFile(png), save=True)
    return rt


# ---------------------------------------------------------------------------
# Escopo / Cronograma / Requisitos
# ---------------------------------------------------------------------------
def build_scope_schedule_reqs(pentest, author):
    for i, (name, desc) in enumerate([
        ("Aplicação Web (app.tests.local)", "Portal transacional de clientes."),
        ("API REST (api.tests.local)", "API pública v1 e v2."),
        ("Rede interna (10.0.0.0/16)", "Segmento corporativo de homologação."),
    ]):
        PentestScope.objects.create(
            pentest=pentest, name=name, description=desc,
            display_order=i, created_by=author,
        )
    base = ago(14)
    schedule = [
        ("Planejamento e setup", base, base + timedelta(days=2)),
        ("Execução dos testes", base + timedelta(days=2), base + timedelta(days=9)),
        ("Reteste", base + timedelta(days=10), base + timedelta(days=11)),
        ("Entrega do relatório", base + timedelta(days=12), None),  # milestone
    ]
    for i, (name, sd, ed) in enumerate(schedule):
        PentestScheduleItem.objects.create(
            pentest=pentest, name=name, start_date=sd, end_date=ed,
            display_order=i, created_by=author,
        )
    for i, (name, rtype, details) in enumerate([
        ("Credenciais de teste", "credential", "Dois usuários (comum e admin)."),
        ("Acesso VPN", "access", "Acesso à VPN de homologação."),
        ("Lista de IPs/hosts", "other", "Inventário dos ativos no escopo."),
    ]):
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


def generate_bilingual_report(pentest, in_app_report, key, out_dir):
    """Gera o relatório do pentest em PT-BR e EN e exporta os dois PDFs.

    A versão PT-BR reaproveita o Report já existente (fica "completed" na
    listagem do app, bom para screenshots); a versão EN usa um Report
    temporário que é removido após a exportação, para não poluir a lista.
    """
    from secmatrix.services.report_generator import generate_pentest_report

    company = pentest.company
    original_lang = company.report_language

    # --- PT-BR (reaproveita o relatório da listagem) ---
    company.report_language = "pt-br"
    company.save(update_fields=["report_language"])
    generate_pentest_report(in_app_report)
    _export_report_pdf(in_app_report, out_dir, f"{key}-report-pt.pdf")

    # --- EN (relatório temporário, descartado após exportar) ---
    company.report_language = "en"
    company.save(update_fields=["report_language"])
    tmp = Report.objects.create(
        pentest=pentest, generated_by=in_app_report.generated_by,
        status="pending", classification=in_app_report.classification,
        version=in_app_report.version, format="pdf",
    )
    try:
        generate_pentest_report(tmp)
        _export_report_pdf(tmp, out_dir, f"{key}-report-en.pdf")
    finally:
        tmp.file.delete(save=False)
        tmp.delete()
        # Restaura o idioma configurado da empresa.
        company.report_language = original_lang
        company.save(update_fields=["report_language"])


# ---------------------------------------------------------------------------
# Main seed
# ---------------------------------------------------------------------------
def seed(generate_report=True):
    print("==> Criando usuários de demonstração...")
    admin = make_user(DEMO_ADMIN_EMAIL, "Demo", "Admin", is_admin=True)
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

    def fw(ftype):
        return Framework.objects.filter(framework_type=ftype).first()

    # Definição dos tipos de teste: (nome, slug, cor, blue_team, framework_type)
    type_defs = [
        ("Aplicação Web", "web", "blue", False, "owasp_web"),
        ("API", "api", "teal", False, "owasp_api"),
        ("Aplicação Mobile", "mobile", "green", False, "owasp_mobile"),
        ("Infraestrutura / Red Team", "infra", "red", True, "mitre_attack"),
        ("Purple Team", "purple", "purple", True, "mitre_attack"),
        ("OT / ICS", "ics", "orange", True, "mitre_ics"),
    ]

    company_cycle = list(companies.values())
    # Pentests cujo relatório será gerado em PT+EN e publicado em docs/reports/.
    # Chaveados por um slug estável usado no nome do arquivo exportado.
    REPORT_TARGETS = {"web": "owasp-web", "infra": "mitre-attack"}
    report_targets = {}  # export_key -> (pentest, in_app_report)

    for idx, (tname, tslug, color, blue_enabled, ftype) in enumerate(type_defs):
        framework = fw(ftype)
        if framework is None:
            print(f"   (aviso: framework '{ftype}' não ingerido; pulando tipo {tname})")
            continue
        print(f"==> Tipo de teste: {tname}  [{framework}]")
        ptype = PentestType.objects.create(
            name=tname, slug=f"{DEMO_TYPE_SLUG_PREFIX}{tslug}", color=color,
            description=f"Teste do tipo {tname} (dados de demonstração).",
            blue_team_enabled=blue_enabled,
        )
        ptype.frameworks.set([framework])

        company = company_cycle[idx % len(company_cycle)]
        pentest = Pentest.objects.create(
            name=f"{tname} — {company.name.split()[0]} 2026",
            company=company, pentest_type=ptype,
            start_date=ago(14), end_date=ago(1),
            methodology_type=RND.choice(["black_box", "gray_box", "white_box"]),
            blue_team_enabled=blue_enabled,
            overview=OVERVIEW_MD, scope=SCOPE_MD, methodology=METHOD_MD,
            observations="Não houve indisponibilidade durante os testes.",
            final_considerations="Recomenda-se a correção dos achados por "
                                 "ordem de severidade e um reteste posterior.",
        )

        PentestMember.objects.create(pentest=pentest, user=analyst1, team="red_team")
        PentestMember.objects.create(pentest=pentest, user=analyst2, team="red_team")
        if blue_enabled:
            team = "purple_team" if tslug == "purple" else "blue_team"
            PentestMember.objects.create(pentest=pentest, user=blue, team=team)

        build_scope_schedule_reqs(pentest, analyst1)

        if ftype.startswith("owasp"):
            acts = build_owasp_activities(pentest, framework, analyst1)
        else:
            domain = "ics" if ftype == "mitre_ics" else "enterprise"
            acts = build_mitre_activities(pentest, framework, analyst1, domain=domain)

        if blue_enabled and acts:
            build_blue_team(pentest, acts, blue, tools)

        if acts:
            build_retest(pentest, acts, analyst2)

        # Relatório: cada pentest ganha um Report (status "pendente" por
        # padrão, aparecendo na listagem). Os dois alvos de documentação
        # (OWASP Web e MITRE) têm o PDF gerado de verdade em PT+EN logo abaixo.
        rpt = Report.objects.create(
            pentest=pentest, generated_by=analyst1, status="pending",
            classification="tlp_red", version="v1.0", format="pdf",
        )
        if tslug in REPORT_TARGETS:
            report_targets[REPORT_TARGETS[tslug]] = (pentest, rpt)

    if generate_report and report_targets:
        os.makedirs(DEMO_REPORTS_OUT, exist_ok=True)
        print(f"==> Gerando relatórios PT+EN e exportando para {DEMO_REPORTS_OUT} ...")
        for key, (pentest, rpt) in report_targets.items():
            try:
                generate_bilingual_report(pentest, rpt, key, DEMO_REPORTS_OUT)
                print(f"   PDFs (PT+EN) gerados: {pentest.name}")
            except Exception as exc:  # noqa: BLE001
                print(f"   (aviso: falha ao gerar/exportar {key}: {exc})")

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
