"""Build a QA deck: one slide per layout, placeholders filled with realistic
sample values, so the layouts can be rendered and visually inspected."""
import io, sys
from pptx import Presentation
from pptx.util import Emu
from PIL import Image, ImageDraw

src, dst = sys.argv[1], sys.argv[2]
prs = Presentation(src)

SAMPLE = [
    ("company_name", "ACME Corporation"),
    ("pentest_name", "Teste de Intrusão — Aplicação Web"),
    ("pentest_type_display", "Web / API"),
    ("report_date", "16/12/2026"),
    ("classification", "Confidencial"),
    ("version", "1.0"),
    ("secao (title)", "Análise dos Achados"),
    ("title", "Resumo da Execução"),
    ("total_scenarios", "128"), ("total (total)", "32"),
    ("red_team_success", "74"), ("red_team_failure", "22"),
    ("detected", "61"), ("no_detection", "67"),
    ("mitigated", "18"), ("not_fixed", "6"), ("not_reproducible", "4"), ("pending", "4"),
    ("red_team_success_pct", "58%"), ("red_team_failure_pct", "17%"),
    ("detected_pct", "48%"), ("no_detection_pct", "52%"),
    ("mttd_formatted", "00:14:32"), ("mttd_tool_formatted", "00:21:05"),
    ("mttd_siem_formatted", "00:12:48"), ("mttd_delta", "-08:17"),
    ("mttc_tool_formatted", "00:33:10"), ("mttc_siem_formatted", "00:29:54"),
    ("mttr_formatted", "01:12:40"),
    ("detection_coverage", "73%"), ("simulation_efficiency", "81%"), ("fully_handled", "19"),
    ("name", "Injeção de SQL no endpoint de login"),
    ("risk_display", "Alto"), ("status_display", "Sucesso"),
    ("retest_status_display", "Mitigado"),
    ("finding_name", "Injeção de SQL no endpoint de login"),
    ("figure_number", "Figura 3"),
    ("evidence_name", "Payload refletido na resposta do servidor"),
    ("evidence_text_content",
     "$ sqlmap -u 'https://app.acme.com/login' --data='user=*&pass=1'\n"
     "[INFO] parameter 'user' is vulnerable (boolean-based blind)\n"
     "[INFO] back-end DBMS: PostgreSQL\nDatabase: acme_prod  Tables: 42"),
    ("caveat/note", "O cenário foi validado em ambiente de homologação; a "
     "exploração em produção exigiria credenciais adicionais obtidas na fase anterior."),
    ("subtitulo (title)", "RECOMENDAÇÃO"),
    ("recommendation", "Utilizar consultas parametrizadas (prepared statements) "
     "em todas as interações com o banco de dados e aplicar validação de entrada "
     "no servidor. Revisar a camada de acesso a dados em busca de concatenação "
     "dinâmica de SQL."),
    ("retest_observations", "O endpoint passou a utilizar consultas parametrizadas. "
     "Novas tentativas de injeção retornaram erro controlado, sem vazamento de dados."),
    ("stakeholder_name", "Fulano de Tal\nCiclano Souza\nBeltrano Lima"),
    ("stakeholder_company", "ACME Corporation\nACME Corporation\nSecMatrix"),
    ("stakeholder_contact", "fulano@acme.com\nciclano@acme.com\nbeltrano@secmatrix.io"),
    ("texto", "Durante o engajamento foram avaliados os ativos expostos da aplicação "
     "web da ACME Corporation, abrangendo autenticação, autorização, lógica de "
     "negócio e integrações de API.\n\nOs testes seguiram a metodologia OWASP WSTG e "
     "foram conduzidos em modelo grey-box, com credenciais de usuário comum fornecidas "
     "pela equipe do cliente. O objetivo foi identificar falhas exploráveis por um "
     "atacante autenticado e avaliar a capacidade de detecção e resposta da equipe "
     "de defesa.\n\nEste relatório consolida os achados, evidências e recomendações."),
]


def sample_for(name):
    low = (name or "").lower()
    best = ""
    for key, val in SAMPLE:
        k = key.lower()
        if k in low and len(k) > len(best):
            best = k
            chosen = val
    return chosen if best else name


def sample_image(w_emu, h_emu):
    w = max(int((w_emu or Emu(4000000)) / 9525), 320)
    h = max(int((h_emu or Emu(3000000)) / 9525), 180)
    img = Image.new("RGB", (w, h), (233, 238, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline=(180, 192, 208), width=2)
    # fake bar chart
    import random
    random.seed(7)
    n = 7
    bw = w / (n * 1.6)
    for i in range(n):
        bh = random.uniform(0.25, 0.85) * h
        x = (i + 0.4) * (w / n)
        col = [(23,195,178),(59,130,246),(242,184,75),(224,96,58)][i % 4]
        d.rectangle([x, h - bh - 20, x + bw, h - 20], fill=col)
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    return buf

count = 0
for master in prs.slide_masters:
    for layout in master.slide_layouts:
        if layout.name == "DEFAULT":
            continue
        # real names live on the LAYOUT placeholders (python-pptx renames the
        # clones on the slide), so map idx -> layout name
        idx2name = {ph.placeholder_format.idx: ph.name for ph in layout.placeholders}
        slide = prs.slides.add_slide(layout)
        for ph in list(slide.placeholders):
            try:
                t = int(ph.placeholder_format.type) if ph.placeholder_format.type is not None else -1
            except Exception:
                t = -1
            if t == 13:  # SLIDE_NUMBER — leave for auto-numbering
                continue
            name = idx2name.get(ph.placeholder_format.idx, ph.name)
            if t == 18:  # PICTURE
                try:
                    ph.insert_picture(sample_image(ph.width, ph.height))
                except Exception:
                    pass
            else:
                try:
                    ph.text = sample_for(name)
                except Exception:
                    pass
        count += 1

prs.save(dst)
print(f"QA deck: {count} slides -> {dst}")
