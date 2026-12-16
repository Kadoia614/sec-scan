/* SecMatrix — sample PPTX report template.
 * One slide master ("SecMatrix") with functional, reusable LAYOUTS covering
 * every report component the generator can emit. Placeholders are named after
 * the data_field they are meant to receive, so the mapping UI is self-evident.
 * Visual style: corporate dark covers + clean light content ("sandwich"),
 * teal/amber on deep navy, a recon-reticle + hex-node motif. No accent stripes.
 */
const pptxgen = require("pptxgenjs");
const A = "/work/out/assets";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "SecMatrix";
pres.company = "SecMatrix";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Calibri" };

// ---- palette ----
const INK = "0A1326", INK2 = "0E1F3A";
const TEAL = "17C3B2", AMBER = "F2B84B";
const WHITE = "FFFFFF", MIST = "AEB9CC", MIST2 = "7F8CA6";
const PAPER = "FFFFFF", TINT = "F2F5FA", LINE = "DCE3EE";
const DARKINK = "0B1A33", MUTED = "5B6678";
const HEAD = "Arial", BODY = "Calibri", MONO = "Courier New";

const Wd = 13.333, Hd = 7.5, M = 0.6;
const CW = Wd - 2 * M;

// ===== shared pieces =====
function footerLight(extra) {
  const base = [
    { image: { x: M, y: Hd - 0.5, w: 0.26, h: 0.26, path: `${A}/logo_teal.png` } },
    { text: { text: "SecMatrix", options: { x: M + 0.32, y: Hd - 0.52, w: 2.4, h: 0.3,
        fontFace: HEAD, fontSize: 9, bold: true, color: DARKINK, valign: "middle", margin: 0 } } },
    { text: { text: "CONFIDENCIAL", options: { x: Wd - 3.2, y: Hd - 0.52, w: 2.6, h: 0.3,
        fontFace: BODY, fontSize: 8, color: MUTED, align: "right", valign: "middle",
        charSpacing: 2, margin: 0 } } },
  ];
  return extra ? base.concat(extra) : base;
}

// title header for light content slides: a small teal chip + title placeholder
function lightHeader(phName, phText, opts) {
  opts = opts || {};
  return [
    { rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
    { rect: { x: M + 0.055, y: 0.715, w: 0.17, h: 0.17, fill: { color: AMBER } } },
    { placeholder: { options: {
        name: phName, objectName: phName, type: "title", x: M + 0.42, y: 0.5, w: CW - 0.42, h: 0.62,
        fontFace: HEAD, fontSize: opts.size || 26, bold: true, color: DARKINK,
        align: "left", valign: "middle", margin: 0 }, text: phText } },
    { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
  ];
}

const LIGHT_BG = { color: PAPER };

// a metric tile (static label) with a big-number placeholder
function tile(x, y, w, h, phName, phText, label, numColor) {
  return [
    { rect: { x, y, w, h, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
    { rect: { x, y, w: 0.09, h, fill: { color: numColor || TEAL } } },
    { placeholder: { options: {
        name: phName, type: "body", x: x + 0.12, y: y + 0.18, w: w - 0.2, h: h * 0.52,
        fontFace: HEAD, fontSize: h > 1.4 ? 30 : 24, bold: true,
        color: numColor || DARKINK, align: "center", valign: "middle", margin: 0 },
        text: phText } },
    { text: { text: label, options: { x: x + 0.12, y: y + h - 0.52, w: w - 0.2, h: 0.4,
        fontFace: BODY, fontSize: 10.5, color: MUTED, align: "center", valign: "middle",
        margin: 0 } } },
  ];
}

function flat(arr) { return [].concat.apply([], arr); }

// ============================================================
// 1. CAPA (cover)
// ============================================================
pres.defineSlideMaster({
  title: "Capa",
  background: { path: `${A}/bg_cover.png` },
  objects: [
    { image: { x: M, y: 0.55, w: 0.62, h: 0.62, path: `${A}/logo_white.png` } },
    { text: { text: "SecMatrix", options: { x: M + 0.72, y: 0.55, w: 4, h: 0.62,
        fontFace: HEAD, fontSize: 20, bold: true, color: WHITE, valign: "middle", margin: 0 } } },
    { text: { text: "RELATÓRIO DE TESTE DE INTRUSÃO", options: { x: M, y: 2.5, w: 10, h: 0.4,
        fontFace: BODY, fontSize: 13, color: TEAL, charSpacing: 4, bold: true, margin: 0 } } },
    { placeholder: { options: {
        name: "Empresa (company_name)", objectName: "Empresa (company_name)", type: "title", x: M, y: 2.95, w: 11.6, h: 1.5,
        fontFace: HEAD, fontSize: 46, bold: true, color: WHITE, align: "left",
        valign: "top", margin: 0 }, text: "Nome da Empresa" } },
    { placeholder: { options: {
        name: "Titulo do teste (pentest_name)", objectName: "Titulo do teste (pentest_name)", type: "body", x: M, y: 4.5, w: 11.6, h: 0.8,
        fontFace: BODY, fontSize: 22, color: MIST, align: "left", valign: "top", margin: 0 },
        text: "Título do teste" } },
    // meta row
    { line: { x: M, y: 5.95, w: 11.6, h: 0, line: { color: "25406B", width: 1 } } },
    { text: { text: "ESCOPO", options: { x: M, y: 6.12, w: 3, h: 0.25, fontFace: BODY,
        fontSize: 9, color: MIST2, charSpacing: 2, margin: 0 } } },
    { placeholder: { options: { name: "Tipo (pentest_type_display)", objectName: "Tipo (pentest_type_display)", type: "body",
        x: M, y: 6.36, w: 3.2, h: 0.4, fontFace: HEAD, fontSize: 13, bold: true,
        color: WHITE, margin: 0 }, text: "Web / API" } },
    { text: { text: "DATA", options: { x: M + 3.6, y: 6.12, w: 3, h: 0.25, fontFace: BODY,
        fontSize: 9, color: MIST2, charSpacing: 2, margin: 0 } } },
    { placeholder: { options: { name: "Data (report_date)", objectName: "Data (report_date)", type: "body",
        x: M + 3.6, y: 6.36, w: 3.2, h: 0.4, fontFace: HEAD, fontSize: 13, bold: true,
        color: WHITE, margin: 0 }, text: "00/00/0000" } },
    { text: { text: "VERSÃO", options: { x: M + 7.2, y: 6.12, w: 2, h: 0.25, fontFace: BODY,
        fontSize: 9, color: MIST2, charSpacing: 2, margin: 0 } } },
    { placeholder: { options: { name: "Versao (version)", objectName: "Versao (version)", type: "body",
        x: M + 7.2, y: 6.36, w: 2, h: 0.4, fontFace: HEAD, fontSize: 13, bold: true,
        color: WHITE, margin: 0 }, text: "1.0" } },
    { text: { text: "CLASSIFICAÇÃO", options: { x: M + 9.2, y: 6.12, w: 2.4, h: 0.25,
        fontFace: BODY, fontSize: 9, color: MIST2, charSpacing: 2, margin: 0 } } },
    { placeholder: { options: { name: "Classificacao (classification_display)", objectName: "Classificacao (classification_display)", type: "body",
        x: M + 9.2, y: 6.36, w: 2.4, h: 0.4, fontFace: HEAD, fontSize: 13, bold: true,
        color: AMBER, margin: 0 }, text: "Confidencial" } },
  ],
});

// ============================================================
// 2. DIVISOR DE SEÇÃO (findings_cover / timeline_cover / retest_cover)
// ============================================================
pres.defineSlideMaster({
  title: "Divisor de Secao",
  background: { path: `${A}/bg_divider.png` },
  objects: [
    { image: { x: M, y: 0.55, w: 0.5, h: 0.5, path: `${A}/logo_teal.png` } },
    { text: { text: "SecMatrix", options: { x: M + 0.6, y: 0.55, w: 4, h: 0.5,
        fontFace: HEAD, fontSize: 16, bold: true, color: WHITE, valign: "middle", margin: 0 } } },
    { text: { text: "// SEÇÃO", options: { x: M, y: 3.0, w: 6, h: 0.4, fontFace: BODY,
        fontSize: 14, color: TEAL, bold: true, charSpacing: 3, margin: 0 } } },
    { placeholder: { options: {
        name: "Secao (title)", objectName: "Secao (title)", type: "title", x: M, y: 3.45, w: 11.6, h: 1.8,
        fontFace: HEAD, fontSize: 44, bold: true, color: WHITE, align: "left",
        valign: "top", margin: 0 }, text: "Título da Seção" } },
  ],
});

// ============================================================
// 3. ENCERRAMENTO (end)
// ============================================================
pres.defineSlideMaster({
  title: "Encerramento",
  background: { path: `${A}/bg_end.png` },
  objects: [
    { image: { x: Wd / 2 - 0.55, y: 1.55, w: 1.1, h: 1.1, path: `${A}/logo_white.png` } },
    { text: { text: "SecMatrix", options: { x: 0, y: 2.75, w: Wd, h: 0.6,
        fontFace: HEAD, fontSize: 30, bold: true, color: WHITE, align: "center", margin: 0 } } },
    { text: { text: "Obrigado pela confiança.", options: { x: 0, y: 3.5, w: Wd, h: 0.5,
        fontFace: BODY, fontSize: 16, color: MIST, align: "center", margin: 0 } } },
    { placeholder: { options: {
        name: "Titulo do teste (pentest_name)", objectName: "Titulo do teste (pentest_name)", type: "body", x: 0, y: 4.2, w: Wd, h: 0.5,
        fontFace: HEAD, fontSize: 14, bold: true, color: TEAL, align: "center", margin: 0 },
        text: "Título do teste" } },
    { placeholder: { options: {
        name: "Empresa (company_name)", objectName: "Empresa (company_name)", type: "body", x: 0, y: 4.65, w: Wd, h: 0.4,
        fontFace: BODY, fontSize: 12, color: MIST2, align: "center", margin: 0 },
        text: "Nome da Empresa" } },
    { text: { text: "contato@secmatrix.io   ·   www.secmatrix.io", options: {
        x: 0, y: 6.3, w: Wd, h: 0.4, fontFace: BODY, fontSize: 11, color: MIST2,
        align: "center", margin: 0 } } },
  ],
});

// ============================================================
// 4. CONTEÚDO — TEXTO (summary/scope/methodology/final_considerations/observations)
// ============================================================
pres.defineSlideMaster({
  title: "Conteudo - Texto",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    lightHeader("Titulo (title)", "Título da seção"),
    [{ placeholder: { options: {
        name: "Conteudo (texto)", objectName: "Conteudo (texto)", type: "body", x: M, y: 1.55, w: CW, h: 4.75,
        fontFace: BODY, fontSize: 15, color: DARKINK, align: "left", valign: "top",
        lineSpacingMultiple: 1.15, margin: 0 },
        text: "Conteúdo descritivo do relatório. Este bloco recebe textos longos\n(visão geral, escopo, metodologia, observações e considerações finais)\ne é paginado automaticamente quando necessário." } }],
    footerLight(),
  ]),
});

// ============================================================
// 5. CONTEÚDO — IMAGEM (severity_chart/attack_chain/timeline/findings_list/detection_*)
// ============================================================
pres.defineSlideMaster({
  title: "Conteudo - Imagem",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    lightHeader("Titulo (title)", "Título do gráfico"),
    [{ rect: { x: M, y: 1.55, w: CW, h: 4.7, fill: { color: TINT }, line: { color: LINE, width: 1 } } }],
    [{ placeholder: { options: {
        name: "Imagem (chart/image)", objectName: "Imagem (chart/image)", type: "pic", x: M + 0.2, y: 1.72, w: CW - 0.4, h: 4.36 } } }],
    footerLight(),
  ]),
});

// ============================================================
// 6. ESTATÍSTICAS — EXECUÇÃO (execution_stats)
// ============================================================
(function () {
  const y = 2.0, h = 3.3, gap = 0.3;
  const w = (CW - 4 * gap) / 5;
  const cards = [
    ["Total (total_scenarios)", "0", "Cenários", DARKINK, null, null, null],
    ["Sucesso Red Team (red_team_success)", "0", "Sucesso Red Team", TEAL,
      "Pct (red_team_success_pct)", "0%"],
    ["Falha Red Team (red_team_failure)", "0", "Falha Red Team", "E0603A",
      "Pct (red_team_failure_pct)", "0%"],
    ["Detectados (detected)", "0", "Detectados", "3B82F6", "Pct (detected_pct)", "0%"],
    ["Sem deteccao (no_detection)", "0", "Sem Detecção", AMBER, "Pct (no_detection_pct)", "0%"],
  ];
  const objs = [];
  cards.forEach(function (c, i) {
    const x = M + i * (w + gap);
    objs.push({ rect: { x, y, w, h, fill: { color: TINT }, line: { color: LINE, width: 1 } } });
    objs.push({ rect: { x: x + w / 2 - 0.08, y: y + 0.32, w: 0.16, h: 0.16, fill: { color: c[3] } } });
    objs.push({ placeholder: { options: { name: c[0], objectName: c[0], type: "body",
        x: x + 0.1, y: y + 0.62, w: w - 0.2, h: 1.0, fontFace: HEAD, fontSize: 40, bold: true,
        color: c[3], align: "center", valign: "middle", margin: 0 }, text: c[1] } });
    objs.push({ text: { text: c[2], options: { x: x + 0.1, y: y + 1.6, w: w - 0.2, h: 0.5,
        fontFace: BODY, fontSize: 11.5, bold: true, color: DARKINK, align: "center", margin: 0 } } });
    if (c[4]) {
      objs.push({ placeholder: { options: { name: c[4], objectName: c[4], type: "body",
          x: x + 0.1, y: y + 2.3, w: w - 0.2, h: 0.6, fontFace: HEAD, fontSize: 18, bold: true,
          color: MUTED, align: "center", valign: "middle", margin: 0 }, text: c[5] } });
    }
  });
  pres.defineSlideMaster({
    title: "Estatisticas - Execucao",
    background: LIGHT_BG,
    slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
      color: MUTED, align: "right" },
    objects: flat([ lightHeader("Titulo (title)", "Resumo da execução"), objs, footerLight() ]),
  });
})();

// ============================================================
// generic tiled-metrics layout builder (detection times/summary, retest summary)
// ============================================================
function tiledLayout(title, cols, rows, tiles) {
  const gap = 0.3;
  const tileH = rows === 1 ? 2.5 : 2.0;
  const y0 = rows === 1 ? 3.0 : 1.95;
  const tileW = (CW - (cols - 1) * gap) / cols;
  const objs = [];
  tiles.forEach(function (tdef, i) {
    const r = Math.floor(i / cols), c = i % cols;
    const x = M + c * (tileW + gap), y = y0 + r * (tileH + gap);
    const col = tdef[3] || DARKINK;
    objs.push({ rect: { x, y, w: tileW, h: tileH, fill: { color: TINT }, line: { color: LINE, width: 1 } } });
    // category chip (small square) + label
    objs.push({ rect: { x: x + 0.24, y: y + 0.26, w: 0.14, h: 0.14, fill: { color: col } } });
    objs.push({ text: { text: tdef[2], options: { x: x + 0.46, y: y + 0.17, w: tileW - 0.6, h: 0.4,
        fontFace: BODY, fontSize: 11, bold: true, color: MUTED, charSpacing: 1, margin: 0 } } });
    objs.push({ placeholder: { options: { name: tdef[0], objectName: tdef[0], type: "body",
        x: x + 0.24, y: y + 0.78, w: tileW - 0.4, h: tileH - 1.05,
        fontFace: HEAD, fontSize: 23, bold: true, color: col,
        align: "left", valign: "middle", margin: 0 }, text: tdef[1] } });
  });
  pres.defineSlideMaster({
    title: title,
    background: LIGHT_BG,
    slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
      color: MUTED, align: "right" },
    objects: flat([ lightHeader("Titulo (title)", title), objs, footerLight() ]),
  });
}

// 7. Detecção — Tempos (detection_times)
tiledLayout("Deteccao - Tempos", 4, 2, [
  ["MTTD (mttd_formatted)", "00:00", "MTTD CONSOLIDADO", TEAL],
  ["MTTD Ferramenta (mttd_tool_formatted)", "00:00", "MTTD FERRAMENTA", DARKINK],
  ["MTTD SIEM (mttd_siem_formatted)", "00:00", "MTTD SIEM", DARKINK],
  ["Delta MTTD (mttd_delta)", "00:00", "Δ MTTD (SIEM−FERR.)", AMBER],
  ["MTTC Ferramenta (mttc_tool_formatted)", "00:00", "MTTC FERRAMENTA", DARKINK],
  ["MTTC SIEM (mttc_siem_formatted)", "00:00", "MTTC SIEM", DARKINK],
  ["MTTR (mttr_formatted)", "00:00", "MTTR", "3B82F6"],
]);

// 8. Detecção — Resumo (detection_summary)
tiledLayout("Deteccao - Resumo", 5, 1, [
  ["Cobertura (detection_coverage)", "0%", "COBERTURA", TEAL],
  ["MTTD (mttd_formatted)", "00:00", "MTTD", DARKINK],
  ["MTTR (mttr_formatted)", "00:00", "MTTR", DARKINK],
  ["Eficiencia (simulation_efficiency)", "0%", "EFICIÊNCIA", "3B82F6"],
  ["Totalmente tratados (fully_handled)", "0", "TRATADOS", AMBER],
]);

// 9. Reteste — Resumo (retest_summary)
tiledLayout("Reteste - Resumo", 5, 1, [
  ["Total (total)", "0", "TOTAL", DARKINK],
  ["Mitigados (mitigated)", "0", "MITIGADOS", TEAL],
  ["Nao corrigidos (not_fixed)", "0", "NÃO CORRIGIDOS", "E0603A"],
  ["Nao reproduzivel (not_reproducible)", "0", "NÃO REPRODUZÍVEL", "64748B"],
  ["Pendentes (pending)", "0", "PENDENTES", AMBER],
]);

// ============================================================
// 10. ACHADO (finding)  — name + risk/status + header image
// ============================================================
pres.defineSlideMaster({
  title: "Achado",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
     { rect: { x: M + 0.055, y: 0.715, w: 0.17, h: 0.17, fill: { color: AMBER } } },
     { placeholder: { options: { name: "Nome do achado (name)", objectName: "Nome do achado (name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 3.6, h: 0.62, fontFace: HEAD, fontSize: 24, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { rect: { x: Wd - M - 3.0, y: 0.55, w: 1.4, h: 0.5, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Risco (risk_display)", objectName: "Risco (risk_display)", type: "body",
         x: Wd - M - 3.0, y: 0.55, w: 1.4, h: 0.5, fontFace: HEAD, fontSize: 13, bold: true,
         color: "E0603A", align: "center", valign: "middle", margin: 0 }, text: "Alto" } },
     { rect: { x: Wd - M - 1.5, y: 0.55, w: 1.5, h: 0.5, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Status (status_display)", objectName: "Status (status_display)", type: "body",
         x: Wd - M - 1.5, y: 0.55, w: 1.5, h: 0.5, fontFace: HEAD, fontSize: 13, bold: true,
         color: DARKINK, align: "center", valign: "middle", margin: 0 }, text: "Sucesso" } },
     { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     { rect: { x: M, y: 1.55, w: CW, h: 4.7, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Imagem do achado (finding_header_image)", objectName: "Imagem do achado (finding_header_image)", type: "pic",
         x: M + 0.2, y: 1.72, w: CW - 0.4, h: 4.36 } } }],
    footerLight(),
  ]),
});

// ============================================================
// 11. EVIDÊNCIA — IMAGEM (evidence)
// ============================================================
pres.defineSlideMaster({
  title: "Evidencia - Imagem",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
     { placeholder: { options: { name: "Achado (finding_name)", objectName: "Achado (finding_name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 2.0, h: 0.62, fontFace: HEAD, fontSize: 22, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { placeholder: { options: { name: "Figura (figure_number)", objectName: "Figura (figure_number)", type: "body",
         x: Wd - M - 1.8, y: 0.6, w: 1.8, h: 0.45, fontFace: HEAD, fontSize: 12, bold: true,
         color: TEAL, align: "right", valign: "middle", margin: 0 }, text: "Figura 1" } },
     { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     { rect: { x: M, y: 1.55, w: CW, h: 4.25, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Evidencia imagem (evidence_image)", objectName: "Evidencia imagem (evidence_image)", type: "pic",
         x: M + 0.2, y: 1.72, w: CW - 0.4, h: 3.9 } } },
     { placeholder: { options: { name: "Legenda (evidence_name)", objectName: "Legenda (evidence_name)", type: "body",
         x: M, y: 5.95, w: CW, h: 0.45, fontFace: BODY, fontSize: 12, italic: true,
         color: MUTED, align: "center", valign: "middle", margin: 0 }, text: "Descrição da evidência" } }],
    footerLight(),
  ]),
});

// ============================================================
// 12. EVIDÊNCIA — CÓDIGO (evidence_text)
// ============================================================
pres.defineSlideMaster({
  title: "Evidencia - Codigo",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
     { placeholder: { options: { name: "Achado (finding_name)", objectName: "Achado (finding_name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 0.42, h: 0.62, fontFace: HEAD, fontSize: 22, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Legenda (evidence_name)", objectName: "Legenda (evidence_name)", type: "body",
         x: M, y: 1.45, w: CW, h: 0.4, fontFace: BODY, fontSize: 12, bold: true,
         color: MUTED, valign: "middle", margin: 0 }, text: "Descrição da evidência" } },
     // dark code panel
     { rect: { x: M, y: 1.95, w: CW, h: 4.3, fill: { color: "0E1F3A" } } },
     { rect: { x: M, y: 1.95, w: CW, h: 0.34, fill: { color: "0A1326" } } },
     { text: { text: "console", options: { x: M + 0.2, y: 1.95, w: 3, h: 0.34,
         fontFace: MONO, fontSize: 9, color: TEAL, valign: "middle", margin: 0 } } },
     { placeholder: { options: { name: "Codigo/Texto (evidence_text_content)", objectName: "Codigo/Texto (evidence_text_content)", type: "body",
         x: M + 0.25, y: 2.45, w: CW - 0.5, h: 3.65, fontFace: MONO, fontSize: 12,
         color: "D6E2F0", align: "left", valign: "top", margin: 0 },
         text: "$ nmap -sV target\n# saída de ferramenta ou trecho de código" } }],
    footerLight(),
  ]),
});

// ============================================================
// 13. EVIDÊNCIA — NOTA (evidence_note / caveat)
// ============================================================
pres.defineSlideMaster({
  title: "Evidencia - Nota",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: AMBER } } },
     { placeholder: { options: { name: "Achado (finding_name)", objectName: "Achado (finding_name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 0.42, h: 0.62, fontFace: HEAD, fontSize: 22, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     // callout card (tinted background + amber label — no edge stripe)
     { rect: { x: M, y: 1.75, w: CW, h: 4.5, fill: { color: "FCF6E8" }, line: { color: "EBD9A8", width: 1 } } },
     { rect: { x: M + 0.4, y: 2.06, w: 0.15, h: 0.15, fill: { color: AMBER } } },
     { text: { text: "NOTA", options: { x: M + 0.64, y: 2.0, w: 3, h: 0.35, fontFace: HEAD,
         fontSize: 12, bold: true, color: "9A7B1E", charSpacing: 3, margin: 0 } } },
     { placeholder: { options: { name: "Texto da nota (caveat/note)", objectName: "Texto da nota (caveat/note)", type: "body",
         x: M + 0.4, y: 2.5, w: CW - 0.8, h: 3.5, fontFace: BODY, fontSize: 15,
         color: DARKINK, align: "left", valign: "top", lineSpacingMultiple: 1.15, margin: 0 },
         text: "Texto da ressalva ou nota de evidência." } }],
    footerLight(),
  ]),
});

// ============================================================
// 14. RECOMENDAÇÃO (recommendation)
// ============================================================
pres.defineSlideMaster({
  title: "Recomendacao",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
     { placeholder: { options: { name: "Achado (finding_name)", objectName: "Achado (finding_name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 0.42, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { placeholder: { options: { name: "Subtitulo (title)", objectName: "Subtitulo (title)", type: "body",
         x: M + 0.42, y: 1.0, w: CW - 0.42, h: 0.4, fontFace: BODY, fontSize: 13, bold: true,
         color: TEAL, charSpacing: 2, align: "left", valign: "middle", margin: 0 }, text: "RECOMENDAÇÃO" } },
     { line: { x: M, y: 1.5, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Recomendacao (recommendation)", objectName: "Recomendacao (recommendation)", type: "body",
         x: M, y: 1.75, w: CW, h: 4.5, fontFace: BODY, fontSize: 15, color: DARKINK,
         align: "left", valign: "top", lineSpacingMultiple: 1.15, margin: 0 },
         text: "Descrição da recomendação para mitigação do achado." } }],
    footerLight(),
  ]),
});

// ============================================================
// 15. RETESTE — ACHADO (retest_finding)
// ============================================================
pres.defineSlideMaster({
  title: "Reteste - Achado",
  background: LIGHT_BG,
  slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
    color: MUTED, align: "right" },
  objects: flat([
    [{ rect: { x: M, y: 0.66, w: 0.17, h: 0.17, fill: { color: TEAL } } },
     { placeholder: { options: { name: "Nome (name)", objectName: "Nome (name)", type: "title",
         x: M + 0.42, y: 0.5, w: CW - 3.6, h: 0.62, fontFace: HEAD, fontSize: 24, bold: true,
         color: DARKINK, align: "left", valign: "middle", margin: 0 }, text: "Nome do achado" } },
     { rect: { x: Wd - M - 3.0, y: 0.55, w: 1.4, h: 0.5, fill: { color: TINT }, line: { color: LINE, width: 1 } } },
     { placeholder: { options: { name: "Risco (risk_display)", objectName: "Risco (risk_display)", type: "body",
         x: Wd - M - 3.0, y: 0.55, w: 1.4, h: 0.5, fontFace: HEAD, fontSize: 13, bold: true,
         color: "E0603A", align: "center", valign: "middle", margin: 0 }, text: "Alto" } },
     { rect: { x: Wd - M - 1.5, y: 0.55, w: 1.5, h: 0.5, fill: { color: "E6F7F3" }, line: { color: "B9E7DE", width: 1 } } },
     { placeholder: { options: { name: "Status reteste (retest_status_display)", objectName: "Status reteste (retest_status_display)", type: "body",
         x: Wd - M - 1.5, y: 0.55, w: 1.5, h: 0.5, fontFace: HEAD, fontSize: 13, bold: true,
         color: "0E8C80", align: "center", valign: "middle", margin: 0 }, text: "Mitigado" } },
     { line: { x: M, y: 1.32, w: CW, h: 0, line: { color: LINE, width: 1 } } },
     { text: { text: "OBSERVAÇÕES DO RETESTE", options: { x: M, y: 1.5, w: 6, h: 0.35,
         fontFace: HEAD, fontSize: 11, bold: true, color: MUTED, charSpacing: 2, margin: 0 } } },
     { placeholder: { options: { name: "Observacoes (retest_observations)", objectName: "Observacoes (retest_observations)", type: "body",
         x: M, y: 1.95, w: CW, h: 4.3, fontFace: BODY, fontSize: 15, color: DARKINK,
         align: "left", valign: "top", lineSpacingMultiple: 1.15, margin: 0 },
         text: "Observações sobre o resultado do reteste." } }],
    footerLight(),
  ]),
});

// ============================================================
// 16. PARTES INTERESSADAS (stakeholders)
// ============================================================
(function () {
  const y = 2.0, h = 3.6, gap = 0.4;
  const w = (CW - 2 * gap) / 3;
  const cols = [
    ["Nomes (stakeholder_name)", "NOMES", "Fulano de Tal\nCiclano Souza"],
    ["Empresas (stakeholder_company)", "EMPRESA", "Empresa A\nEmpresa B"],
    ["Contatos (stakeholder_contact)", "CONTATO", "fulano@empresa.com\nciclano@empresa.com"],
  ];
  const objs = [];
  cols.forEach(function (c, i) {
    const x = M + i * (w + gap);
    objs.push({ rect: { x, y, w, h, fill: { color: TINT }, line: { color: LINE, width: 1 } } });
    objs.push({ rect: { x: x + 0.25, y: y + 0.32, w: 0.14, h: 0.14, fill: { color: TEAL } } });
    objs.push({ text: { text: c[1], options: { x: x + 0.47, y: y + 0.25, w: w - 0.6, h: 0.4,
        fontFace: HEAD, fontSize: 12, bold: true, color: MUTED, charSpacing: 2, margin: 0 } } });
    objs.push({ placeholder: { options: { name: c[0], objectName: c[0], type: "body",
        x: x + 0.25, y: y + 0.8, w: w - 0.5, h: h - 1.1, fontFace: BODY, fontSize: 14,
        color: DARKINK, align: "left", valign: "top", lineSpacingMultiple: 1.3, margin: 0 },
        text: c[2] } });
  });
  pres.defineSlideMaster({
    title: "Partes Interessadas",
    background: LIGHT_BG,
    slideNumber: { x: Wd - 0.9, y: Hd - 0.52, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 9,
      color: MUTED, align: "right" },
    objects: flat([ lightHeader("Titulo (title)", "Partes interessadas"), objs, footerLight() ]),
  });
})();

// ============================================================
// 17. TIPO DE TESTE (pentest_type_*)
// ============================================================
pres.defineSlideMaster({
  title: "Tipo de Teste",
  background: { path: `${A}/bg_divider.png` },
  objects: [
    { image: { x: M, y: 0.55, w: 0.5, h: 0.5, path: `${A}/logo_teal.png` } },
    { text: { text: "SecMatrix", options: { x: M + 0.6, y: 0.55, w: 4, h: 0.5,
        fontFace: HEAD, fontSize: 16, bold: true, color: WHITE, valign: "middle", margin: 0 } } },
    { text: { text: "ABORDAGEM DO ENGAJAMENTO", options: { x: M, y: 2.7, w: 8, h: 0.4,
        fontFace: BODY, fontSize: 13, color: TEAL, bold: true, charSpacing: 3, margin: 0 } } },
    { placeholder: { options: { name: "Tipo de teste (pentest_type_display)", objectName: "Tipo de teste (pentest_type_display)", type: "title",
        x: M, y: 3.15, w: 11.6, h: 1.3, fontFace: HEAD, fontSize: 40, bold: true,
        color: WHITE, align: "left", valign: "top", margin: 0 }, text: "Tipo de Teste" } },
    { line: { x: M, y: 4.7, w: 11.6, h: 0, line: { color: "25406B", width: 1 } } },
    { placeholder: { options: { name: "Titulo do teste (pentest_name)", objectName: "Titulo do teste (pentest_name)", type: "body",
        x: M, y: 4.95, w: 11.6, h: 0.5, fontFace: HEAD, fontSize: 16, bold: true,
        color: MIST, valign: "middle", margin: 0 }, text: "Título do teste" } },
    { placeholder: { options: { name: "Empresa (company_name)", objectName: "Empresa (company_name)", type: "body",
        x: M, y: 5.45, w: 11.6, h: 0.5, fontFace: BODY, fontSize: 14, color: MIST2,
        valign: "middle", margin: 0 }, text: "Nome da Empresa" } },
  ],
});

pres.writeFile({ fileName: "/work/out/sample.pptx" }).then(function (f) {
  console.log("WROTE", f);
});
