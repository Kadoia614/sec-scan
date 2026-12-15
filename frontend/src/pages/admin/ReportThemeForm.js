import React, { useState, useEffect, useRef, useCallback } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import {
  Save,
  ArrowLeft,
  Star,
  FileText,
  Palette,
  Type,
  PanelTop,
  PanelBottom,
  Image as ImageIcon,
  ImagePlus,
  Trash2,
  Download,
  Upload,
  FileDown,
  RefreshCw,
  Table2,
  ChevronDown,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

const HEX = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;

const RISK_KEYS = [
  ["critical", "Crítico"],
  ["high", "Alto"],
  ["medium", "Médio"],
  ["low", "Baixo"],
  ["info", "Informativo"],
];

const COVER_LAYOUTS = [
  ["classic", "Clássico (barra lateral)"],
  ["centered", "Centralizado"],
  ["left_bar", "Barra à esquerda"],
  ["minimal", "Minimalista"],
];

const LOGO_POSITIONS = [
  ["bottom_right", "Inferior direita"],
  ["bottom_center", "Inferior centro"],
  ["bottom_left", "Inferior esquerda"],
  ["top_right", "Superior direita"],
];

export const EMPTY_THEME = {
  name: "Novo tema",
  is_default: false,
  color_primary: "#dc3545",
  color_text: "#333333",
  color_cover_bg: "#1a1a1a",
  color_cover_title: "#ffffff",
  color_cover_accent: "#dc3545",
  color_table_header_bg: "#1a1a1a",
  color_table_header_text: "#ffffff",
  risk_colors: {
    critical: "#dc3545",
    high: "#fd7e14",
    medium: "#ffc107",
    low: "#28a745",
    info: "#17a2b8",
  },
  font_family: '"Helvetica Neue", Helvetica, Arial, sans-serif',
  font_size_base: 10,
  header_enabled: true,
  header_text: "",
  header_color: "#dc3545",
  header_show_rule: true,
  footer_enabled: true,
  footer_left_text: "",
  footer_show_page_numbers: true,
  cover_layout: "classic",
  cover_title_override: "",
  cover_show_watermark: true,
  cover_logo_position: "bottom_right",
  cover_hide_default_art: false,
  cover_hide_subtitle: false,
  cover_client_accent: false,
  cover_show_date: false,
  cover_date_override: "",
  cover_header_rule: false,
  cover_header_rule_mm: 48,
  cover_header_rule_color: "#cccccc",
  cover_content_top_override_mm: 0,
  severity_table_intro: "",
  severity_table_bordered: true,
  severity_table_show_header: true,
  severity_table_color_mode: "background",
  severity_table_orientation: "horizontal",
  severity_table_show_range: false,
  severity_table_ranges: {},
  methodology_by_framework: {},
  images: [],
  extra: {},
};

const IMAGE_ANCHORS = [
  ["top_left", "Sup. esquerda"],
  ["top_center", "Sup. centro"],
  ["top_right", "Sup. direita"],
  ["middle_left", "Meio esquerda"],
  ["middle_center", "Centro"],
  ["middle_right", "Meio direita"],
  ["bottom_left", "Inf. esquerda"],
  ["bottom_center", "Inf. centro"],
  ["bottom_right", "Inf. direita"],
];

const MAX_IMAGE_BYTES = 4 * 1024 * 1024;

const NEW_IMAGE = {
  name: "",
  data: "",
  mode: "anchored",
  anchor: "bottom_right",
  offset_x_mm: 15,
  offset_y_mm: 15,
  width_mm: 40,
  height_mm: 0,
  opacity: 100,
  z_index: 2,
  enabled: true,
};

// Fields that make up a portable theme (everything but server-managed keys).
const THEME_KEYS = Object.keys(EMPTY_THEME);

// Left-panel editing tabs that group the theme sections.
const THEME_TABS = [
  { id: "design", label: "Design e Cores" },
  { id: "header_footer", label: "Cabeçalho e Rodapé" },
  { id: "cover", label: "Capa" },
  { id: "severity", label: "Tabela de Severidade" },
  { id: "methodology", label: "Metodologia" },
];

/* ---------- small field components ---------- */

// A collapsible textarea row (Markdown/HTML) matching the report-content
// accordion style, used for the per-methodology default text.
function MethodologyField({ label, value, onChange, defaultOpen }) {
  const [open, setOpen] = useState(!!defaultOpen);
  const filled = !!(value && value.trim());
  return (
    <div className="rounded-md border border-border">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-3 py-2 text-sm font-medium"
      >
        <span className="flex items-center gap-2">
          {label}
          {filled && <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />}
        </span>
        <ChevronDown
          className={`w-4 h-4 transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && (
        <div className="px-3 pb-3 space-y-1">
          <textarea
            value={value || ""}
            onChange={(e) => onChange(e.target.value)}
            rows={14}
            spellCheck={false}
            placeholder={
              "Texto padrão da metodologia (Markdown e/ou HTML)...\n\n" +
              "## 2.1 Abordagem\nTexto...\n\n" +
              "<table style=\"width:100%\">...</table>\n\n" +
              "<img src=\"https://.../kill-chain.png\" style=\"width:100%\">"
            }
            className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm font-mono"
          />
          <p className="text-xs text-muted-foreground">
            Suporta Markdown e HTML. Use HTML para subitens, imagens
            (&lt;img src="https://..." /&gt; ou data URI) e tabelas com layout
            personalizado. Veja o resultado na pré-visualização ao lado.
          </p>
        </div>
      )}
    </div>
  );
}

function ColorRow({ label, value, onChange }) {
  const safe = HEX.test(value) ? value.slice(0, 7) : "#000000";
  return (
    <div className="flex items-center justify-between gap-3 py-1">
      <Label className="text-sm text-muted-foreground">{label}</Label>
      <div className="flex items-center gap-2">
        <input
          type="color"
          value={safe}
          onChange={(e) => onChange(e.target.value)}
          className="h-8 w-10 rounded border border-border bg-transparent cursor-pointer"
        />
        <Input
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="font-mono w-28 h-8"
        />
      </div>
    </div>
  );
}

function ToggleRow({ label, checked, onChange }) {
  return (
    <label className="flex items-center justify-between gap-3 py-1.5 cursor-pointer">
      <span className="text-sm text-muted-foreground">{label}</span>
      <input
        type="checkbox"
        checked={!!checked}
        onChange={(e) => onChange(e.target.checked)}
        className="h-4 w-4 cursor-pointer accent-current"
      />
    </label>
  );
}

function Section({ icon: Icon, title, children }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <h3 className="flex items-center gap-2 text-sm font-semibold">
          <Icon className="w-4 h-4 text-muted-foreground" />
          {title}
        </h3>
      </CardHeader>
      <CardContent className="pt-0 space-y-1">{children}</CardContent>
    </Card>
  );
}

/* ---------- form page ---------- */

export default function ReportThemeForm() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { id } = useParams();
  const isEditing = !!id;

  const [form, setForm] = useState(EMPTY_THEME);
  const [fetching, setFetching] = useState(isEditing);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [activeThemeTab, setActiveThemeTab] = useState("design");
  const [previewPdfUrl, setPreviewPdfUrl] = useState("");
  const [previewing, setPreviewing] = useState(false);
  const [previewError, setPreviewError] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [frameworks, setFrameworks] = useState([]);
  const debounceRef = useRef(null);
  const pdfUrlRef = useRef("");
  const reqSeqRef = useRef(0);
  const fileInputRef = useRef(null);
  const imageInputRef = useRef(null);

  useEffect(() => {
    if (!isEditing) return;
    api
      .get(`/api/report-themes/${id}/`)
      .then((res) => setForm({ ...EMPTY_THEME, ...res.data }))
      .catch(() => setErr("Falha ao carregar o tema."))
      .finally(() => setFetching(false));
  }, [id, isEditing]);

  useEffect(() => {
    api
      .get("/api/frameworks/")
      .then((res) => setFrameworks(res.data))
      .catch(() => {});
  }, []);

  const update = (key, value) => {
    setForm((f) => ({ ...f, [key]: value }));
    setMsg("");
  };
  const updateRisk = (key, value) =>
    setForm((f) => ({ ...f, risk_colors: { ...f.risk_colors, [key]: value } }));
  const updateMethodology = (slug, value) => {
    setForm((f) => ({
      ...f,
      methodology_by_framework: { ...(f.methodology_by_framework || {}), [slug]: value },
    }));
    setMsg("");
  };

  /* ---------- cover images ---------- */
  const addImage = (file) => {
    if (!file) return;
    if (file.size > MAX_IMAGE_BYTES) {
      setErr("A imagem deve ter no máximo 4 MB.");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      setForm((f) => ({
        ...f,
        images: [
          ...(f.images || []),
          { ...NEW_IMAGE, name: file.name, data: reader.result },
        ],
      }));
      setMsg("");
    };
    reader.readAsDataURL(file);
  };
  const updateImage = (idx, key, value) =>
    setForm((f) => ({
      ...f,
      images: (f.images || []).map((im, i) =>
        i === idx ? { ...im, [key]: value } : im
      ),
    }));
  const removeImage = (idx) =>
    setForm((f) => ({
      ...f,
      images: (f.images || []).filter((_, i) => i !== idx),
    }));

  /* ---------- live PDF preview (debounced, rendered on the fly) ---------- */
  useEffect(() => {
    if (fetching) return;
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      const seq = ++reqSeqRef.current;
      setPreviewing(true);
      try {
        const res = await api.post(
          "/api/report-themes/preview/?output=pdf",
          form,
          { responseType: "blob" }
        );
        // Ignore stale responses that arrive after a newer request.
        if (seq !== reqSeqRef.current) return;
        const url = URL.createObjectURL(
          new Blob([res.data], { type: "application/pdf" })
        );
        if (pdfUrlRef.current) URL.revokeObjectURL(pdfUrlRef.current);
        pdfUrlRef.current = url;
        setPreviewPdfUrl(url);
        setPreviewError(false);
      } catch {
        if (seq === reqSeqRef.current) setPreviewError(true);
      } finally {
        if (seq === reqSeqRef.current) setPreviewing(false);
      }
    }, 700);
    return () => debounceRef.current && clearTimeout(debounceRef.current);
  }, [form, fetching]);

  // Revoke the last preview blob URL when leaving the editor.
  useEffect(() => {
    return () => {
      if (pdfUrlRef.current) URL.revokeObjectURL(pdfUrlRef.current);
    };
  }, []);

  const generatePdf = async () => {
    setPdfLoading(true);
    try {
      const res = await api.post("/api/report-themes/preview/?output=pdf", form, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(
        new Blob([res.data], { type: "application/pdf" })
      );
      window.open(url, "_blank");
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch {
      setErr("Falha ao gerar o PDF de amostra.");
    } finally {
      setPdfLoading(false);
    }
  };

  /* ---------- export / import JSON ---------- */
  const exportJson = () => {
    const payload = {};
    THEME_KEYS.forEach((k) => (payload[k] = form[k]));
    payload.is_default = false; // a portable theme is never "the default"
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `tema-${(form.name || "relatorio")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  };

  const importJson = useCallback((file) => {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result);
        if (typeof data !== "object" || Array.isArray(data))
          throw new Error("formato");
        const next = {};
        THEME_KEYS.forEach((k) => {
          if (data[k] !== undefined) next[k] = data[k];
        });
        // Keep the current name and never import the default flag.
        setForm((f) => ({ ...f, ...next, is_default: f.is_default }));
        setErr("");
        setMsg("Tema importado do arquivo. Revise e salve para aplicar.");
      } catch {
        setErr("Arquivo JSON inválido.");
      }
    };
    reader.readAsText(file);
  }, []);

  const onImportChange = (e) => {
    const file = e.target.files?.[0];
    if (file) importJson(file);
    e.target.value = "";
  };

  /* ---------- save ---------- */
  const save = async () => {
    setSaving(true);
    setErr("");
    setMsg("");
    try {
      if (isEditing) {
        await api.put(`/api/report-themes/${id}/`, form);
      } else {
        await api.post("/api/report-themes/", form);
      }
      navigate("/admin/report-themes");
    } catch (e) {
      const data = e?.response?.data;
      setErr(
        typeof data === "object"
          ? Object.entries(data)
              .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(" ") : v}`)
              .join(" | ")
          : "Falha ao salvar o tema."
      );
      setSaving(false);
    }
  };

  const makeDefault = () => update("is_default", true);

  if (!user?.is_admin) return <Navigate to="/dashboard" replace />;
  if (fetching)
    return <div className="p-6 text-muted-foreground">Carregando…</div>;

  return (
    <div className="animate-fade-in space-y-4">
      {/* header bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            onClick={() => navigate("/admin/report-themes")}
            className="p-1.5 rounded hover:bg-muted text-muted-foreground"
            title="Voltar"
          >
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div className="min-w-0">
            <h1 className="text-xl font-bold tracking-tight truncate">
              {isEditing ? "Editar tema" : "Novo tema"}
              {form.is_default && (
                <Star className="inline w-4 h-4 ml-2 fill-current align-middle" />
              )}
            </h1>
            <p className="text-sm text-muted-foreground">
              Aparência do relatório PDF: cores, fontes, cabeçalho, rodapé e capa.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept="application/json,.json"
            onChange={onImportChange}
            className="hidden"
          />
          <Button
            variant="outline"
            size="sm"
            onClick={() => fileInputRef.current?.click()}
            className="gap-2"
          >
            <Upload className="w-4 h-4" /> Importar JSON
          </Button>
          <Button variant="outline" size="sm" onClick={exportJson} className="gap-2">
            <FileDown className="w-4 h-4" /> Exportar JSON
          </Button>
          <Button onClick={save} loading={saving} className="gap-2">
            <Save className="w-4 h-4" /> Salvar
          </Button>
        </div>
      </div>

      {(msg || err) && (
        <div
          className={`text-sm rounded-md px-3 py-2 ${
            err
              ? "bg-red-500/10 text-red-600"
              : "bg-emerald-500/10 text-emerald-600"
          }`}
        >
          {err || msg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* ---- controls ---- */}
        <div className="space-y-3">
          {/* Editing tabs */}
          <div className="flex flex-wrap gap-1 border-b border-border pb-2">
            {THEME_TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveThemeTab(t.id)}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  activeThemeTab === t.id
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {activeThemeTab === "design" && (
          <>
          <Section icon={FileText} title="Geral">
            <div className="space-y-2">
              <Label className="text-sm">Nome do tema</Label>
              <Input
                value={form.name}
                onChange={(e) => update("name", e.target.value)}
              />
            </div>
            {!form.is_default && (
              <div className="pt-2">
                <Button variant="outline" size="sm" onClick={makeDefault} className="gap-2">
                  <Star className="w-4 h-4" /> Definir como padrão do sistema
                </Button>
              </div>
            )}
            {form.is_default && (
              <p className="text-xs text-muted-foreground pt-1">
                Este é o tema padrão do sistema.
              </p>
            )}
          </Section>

          <Section icon={Palette} title="Cores">
            <ColorRow
              label="Destaque (títulos, separadores)"
              value={form.color_primary}
              onChange={(v) => update("color_primary", v)}
            />
            <ColorRow
              label="Texto do corpo"
              value={form.color_text}
              onChange={(v) => update("color_text", v)}
            />
            <ColorRow
              label="Cabeçalho da tabela (fundo)"
              value={form.color_table_header_bg}
              onChange={(v) => update("color_table_header_bg", v)}
            />
            <ColorRow
              label="Cabeçalho da tabela (texto)"
              value={form.color_table_header_text}
              onChange={(v) => update("color_table_header_text", v)}
            />
            <div className="pt-2 mt-1 border-t border-border">
              <p className="text-xs font-medium text-muted-foreground mb-1">
                Paleta de severidade
              </p>
              {RISK_KEYS.map(([k, label]) => (
                <ColorRow
                  key={k}
                  label={label}
                  value={form.risk_colors?.[k] || "#000000"}
                  onChange={(v) => updateRisk(k, v)}
                />
              ))}
            </div>
          </Section>

          <Section icon={Type} title="Fontes">
            <div className="space-y-2">
              <Label className="text-sm">Família (CSS font-family)</Label>
              <Input
                value={form.font_family}
                onChange={(e) => update("font_family", e.target.value)}
                className="font-mono text-xs"
              />
              <Label className="text-sm">Tamanho base (pt)</Label>
              <Input
                type="number"
                min={6}
                max={16}
                step={0.5}
                value={form.font_size_base}
                onChange={(e) =>
                  update("font_size_base", parseFloat(e.target.value) || 10)
                }
                className="w-24"
              />
            </div>
          </Section>

          </>
          )}

          {activeThemeTab === "header_footer" && (
          <>
          <Section icon={PanelTop} title="Cabeçalho">
            <ToggleRow
              label="Exibir cabeçalho"
              checked={form.header_enabled}
              onChange={(v) => update("header_enabled", v)}
            />
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                Texto (tags: {"{company}"}, {"{consultant}"}, {"{year}"}, {"{date}"}; vazio = padrão)
              </Label>
              <Input
                value={form.header_text}
                onChange={(e) => update("header_text", e.target.value)}
                placeholder="Relatório técnico – **{company}**"
              />
              <p className="text-[11px] text-muted-foreground">
                Aceita <strong>**negrito**</strong> (usa a cor de Destaque) e{" "}
                <em>*itálico*</em>.
              </p>
            </div>
            <ColorRow
              label="Cor do cabeçalho"
              value={form.header_color}
              onChange={(v) => update("header_color", v)}
            />
            <ToggleRow
              label="Linha divisória"
              checked={form.header_show_rule}
              onChange={(v) => update("header_show_rule", v)}
            />
          </Section>

          <Section icon={PanelBottom} title="Rodapé">
            <ToggleRow
              label="Exibir rodapé"
              checked={form.footer_enabled}
              onChange={(v) => update("footer_enabled", v)}
            />
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                Texto à esquerda (tags: {"{company}"}, {"{consultant}"}, {"{year}"}, {"{date}"}; vazio = padrão)
              </Label>
              <Input
                value={form.footer_left_text}
                onChange={(e) => update("footer_left_text", e.target.value)}
                placeholder="© {year} {consultant}"
              />
              <p className="text-[11px] text-muted-foreground">
                Aceita <strong>**negrito**</strong> (usa a cor de Destaque) e{" "}
                <em>*itálico*</em>.
              </p>
            </div>
            <ToggleRow
              label="Numeração de páginas"
              checked={form.footer_show_page_numbers}
              onChange={(v) => update("footer_show_page_numbers", v)}
            />
          </Section>

          </>
          )}

          {activeThemeTab === "cover" && (
          <>
          <Section icon={ImageIcon} title="Capa">
            <ColorRow
              label="Fundo da capa"
              value={form.color_cover_bg}
              onChange={(v) => update("color_cover_bg", v)}
            />
            <ColorRow
              label="Título da capa"
              value={form.color_cover_title}
              onChange={(v) => update("color_cover_title", v)}
            />
            <ColorRow
              label="Destaque da capa"
              value={form.color_cover_accent}
              onChange={(v) => update("color_cover_accent", v)}
            />
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                Título customizado (vazio = padrão por idioma; use Enter para
                quebrar linhas)
              </Label>
              <textarea
                value={form.cover_title_override}
                onChange={(e) => update("cover_title_override", e.target.value)}
                rows={3}
                className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm"
              />
            </div>
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">Layout da capa</Label>
              <select
                value={form.cover_layout}
                onChange={(e) => update("cover_layout", e.target.value)}
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                {COVER_LAYOUTS.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">Posição do logo</Label>
              <select
                value={form.cover_logo_position}
                onChange={(e) => update("cover_logo_position", e.target.value)}
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                {LOGO_POSITIONS.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </div>
            <ToggleRow
              label="Marca d'água"
              checked={form.cover_show_watermark}
              onChange={(v) => update("cover_show_watermark", v)}
            />

            <div className="pt-2 mt-1 border-t border-border">
              <p className="text-xs font-medium text-muted-foreground mb-1">
                Capa banner
              </p>
              <ToggleRow
                label="Ocultar subtítulo/tipo (só título, cliente e data)"
                checked={form.cover_hide_subtitle}
                onChange={(v) => update("cover_hide_subtitle", v)}
              />
              <ToggleRow
                label="Nome do cliente em cor de destaque"
                checked={form.cover_client_accent}
                onChange={(v) => update("cover_client_accent", v)}
              />
              <ToggleRow
                label="Exibir data na capa"
                checked={form.cover_show_date}
                onChange={(v) => update("cover_show_date", v)}
              />
              {form.cover_show_date && (
                <div className="space-y-1 pt-1">
                  <Label className="text-xs text-muted-foreground">
                    Data da capa (vazio = data do relatório)
                  </Label>
                  <Input
                    value={form.cover_date_override}
                    onChange={(e) => update("cover_date_override", e.target.value)}
                    placeholder="22/10/2026"
                  />
                </div>
              )}
              <div className="space-y-1 pt-1">
                <Label className="text-xs text-muted-foreground">
                  Início do texto a partir do topo (mm; 0 = automático)
                </Label>
                <Input
                  type="number"
                  value={form.cover_content_top_override_mm}
                  onChange={(e) =>
                    update(
                      "cover_content_top_override_mm",
                      parseFloat(e.target.value) || 0
                    )
                  }
                  className="w-24"
                />
              </div>
            </div>

            <div className="pt-2 mt-1 border-t border-border">
              <ToggleRow
                label="Linha divisória na capa (sob logo)"
                checked={form.cover_header_rule}
                onChange={(v) => update("cover_header_rule", v)}
              />
              {form.cover_header_rule && (
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <label className="text-xs text-muted-foreground">
                    Posição (mm do topo)
                    <Input
                      type="number"
                      value={form.cover_header_rule_mm}
                      onChange={(e) =>
                        update(
                          "cover_header_rule_mm",
                          parseFloat(e.target.value) || 0
                        )
                      }
                      className="h-8 mt-0.5"
                    />
                  </label>
                  <div className="self-end">
                    <ColorRow
                      label="Cor"
                      value={form.cover_header_rule_color}
                      onChange={(v) => update("cover_header_rule_color", v)}
                    />
                  </div>
                </div>
              )}
            </div>
          </Section>

          </>
          )}

          {activeThemeTab === "severity" && (
          <>
          <Section icon={Table2} title="Tabela de classificação por severidade">
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                Texto antes da tabela (opcional; use Enter para quebrar linhas)
              </Label>
              <textarea
                value={form.severity_table_intro}
                onChange={(e) => update("severity_table_intro", e.target.value)}
                rows={3}
                className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm"
              />
            </div>

            <ToggleRow
              label="Com borda"
              checked={form.severity_table_bordered}
              onChange={(v) => update("severity_table_bordered", v)}
            />
            <ToggleRow
              label="Mostrar título das colunas"
              checked={form.severity_table_show_header}
              onChange={(v) => update("severity_table_show_header", v)}
            />
            <ToggleRow
              label="Mostrar range numérico (ex.: 9.0 – 10)"
              checked={form.severity_table_show_range}
              onChange={(v) => update("severity_table_show_range", v)}
            />

            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                Aplicação da cor da severidade
              </Label>
              <select
                value={form.severity_table_color_mode}
                onChange={(e) =>
                  update("severity_table_color_mode", e.target.value)
                }
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                <option value="background">Cor no fundo da célula</option>
                <option value="text">Cor no texto</option>
              </select>
            </div>

            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                Orientação do texto da severidade
              </Label>
              <select
                value={form.severity_table_orientation}
                onChange={(e) =>
                  update("severity_table_orientation", e.target.value)
                }
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                <option value="horizontal">Horizontal</option>
                <option value="vertical">Vertical</option>
              </select>
            </div>

            {form.severity_table_show_range && (
              <div className="space-y-1 pt-2">
                <Label className="text-xs text-muted-foreground">
                  Ranges numéricos (vazio = padrão CVSS)
                </Label>
                {[
                  ["critical", "Crítica"],
                  ["high", "Alta"],
                  ["medium", "Média"],
                  ["low", "Baixa"],
                  ["info", "Informacional"],
                ].map(([key, label]) => (
                  <div
                    key={key}
                    className="flex items-center justify-between gap-3 py-0.5"
                  >
                    <span className="text-sm text-muted-foreground">{label}</span>
                    <Input
                      value={(form.severity_table_ranges || {})[key] || ""}
                      onChange={(e) =>
                        update("severity_table_ranges", {
                          ...(form.severity_table_ranges || {}),
                          [key]: e.target.value,
                        })
                      }
                      placeholder="padrão"
                      className="w-32 h-8"
                    />
                  </div>
                ))}
              </div>
            )}
          </Section>

          </>
          )}

          {activeThemeTab === "cover" && (
          <>
          <Section icon={ImagePlus} title="Imagens da capa">
            <ToggleRow
              label="Ocultar arte padrão da capa"
              checked={form.cover_hide_default_art}
              onChange={(v) => update("cover_hide_default_art", v)}
            />
            <p className="text-xs text-muted-foreground pb-1">
              Imagens ficam embutidas no tema (viajam no export/import JSON).
              Use “fundo” para preencher a capa inteira, ou “ancorado” para
              posicionar (logo, marca d'água) por canto, deslocamento e tamanho.
            </p>

            {(form.images || []).map((im, idx) => (
              <div
                key={idx}
                className="rounded-md border border-border p-2 mb-2 space-y-2"
              >
                <div className="flex items-start gap-2">
                  <img
                    src={im.data}
                    alt=""
                    className="w-14 h-14 object-contain rounded border border-border bg-muted/40 shrink-0"
                  />
                  <div className="flex-1 min-w-0 space-y-1">
                    <Input
                      value={im.name || ""}
                      onChange={(e) => updateImage(idx, "name", e.target.value)}
                      placeholder="Nome da imagem"
                      className="h-8"
                    />
                    <div className="flex items-center gap-2">
                      <select
                        value={im.mode}
                        onChange={(e) => updateImage(idx, "mode", e.target.value)}
                        className="h-8 rounded-md border border-border bg-transparent px-2 text-xs flex-1"
                      >
                        <option value="anchored">Ancorado</option>
                        <option value="background">Fundo (capa inteira)</option>
                        <option value="band">Faixa (largura total)</option>
                      </select>
                      <label className="flex items-center gap-1 text-xs text-muted-foreground">
                        <input
                          type="checkbox"
                          checked={im.enabled !== false}
                          onChange={(e) =>
                            updateImage(idx, "enabled", e.target.checked)
                          }
                          className="h-3.5 w-3.5"
                        />
                        Ativa
                      </label>
                      <button
                        onClick={() => removeImage(idx)}
                        className="p-1 rounded hover:bg-red-50 dark:hover:bg-red-900/20 text-muted-foreground hover:text-red-600"
                        title="Remover"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>

                {im.mode === "band" && (
                  <div className="grid grid-cols-2 gap-2">
                    <label className="text-xs text-muted-foreground">
                      Borda
                      <select
                        value={im.band_edge || "bottom"}
                        onChange={(e) => updateImage(idx, "band_edge", e.target.value)}
                        className="mt-0.5 w-full h-8 rounded-md border border-border bg-transparent px-2 text-xs"
                      >
                        <option value="bottom">Inferior</option>
                        <option value="top">Superior</option>
                      </select>
                    </label>
                    <label className="text-xs text-muted-foreground">
                      Altura (mm)
                      <Input
                        type="number"
                        value={im.height_mm}
                        onChange={(e) =>
                          updateImage(idx, "height_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                    <label className="text-xs text-muted-foreground col-span-2">
                      Afastamento da borda (mm)
                      <Input
                        type="number"
                        value={im.offset_y_mm}
                        onChange={(e) =>
                          updateImage(idx, "offset_y_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                  </div>
                )}

                {im.mode === "anchored" && (
                  <div className="grid grid-cols-2 gap-2">
                    <label className="text-xs text-muted-foreground col-span-2">
                      Âncora
                      <select
                        value={im.anchor}
                        onChange={(e) => updateImage(idx, "anchor", e.target.value)}
                        className="mt-0.5 w-full h-8 rounded-md border border-border bg-transparent px-2 text-xs"
                      >
                        {IMAGE_ANCHORS.map(([v, l]) => (
                          <option key={v} value={v}>
                            {l}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="text-xs text-muted-foreground">
                      Desloc. X (mm)
                      <Input
                        type="number"
                        value={im.offset_x_mm}
                        onChange={(e) =>
                          updateImage(idx, "offset_x_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                    <label className="text-xs text-muted-foreground">
                      Desloc. Y (mm)
                      <Input
                        type="number"
                        value={im.offset_y_mm}
                        onChange={(e) =>
                          updateImage(idx, "offset_y_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                    <label className="text-xs text-muted-foreground">
                      Largura (mm, 0=auto)
                      <Input
                        type="number"
                        value={im.width_mm}
                        onChange={(e) =>
                          updateImage(idx, "width_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                    <label className="text-xs text-muted-foreground">
                      Altura (mm, 0=auto)
                      <Input
                        type="number"
                        value={im.height_mm}
                        onChange={(e) =>
                          updateImage(idx, "height_mm", parseFloat(e.target.value) || 0)
                        }
                        className="h-8 mt-0.5"
                      />
                    </label>
                  </div>
                )}

                <label className="block text-xs text-muted-foreground">
                  Opacidade: {im.opacity}%
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={im.opacity}
                    onChange={(e) =>
                      updateImage(idx, "opacity", parseInt(e.target.value, 10))
                    }
                    className="w-full mt-0.5"
                  />
                </label>
              </div>
            ))}

            <input
              ref={imageInputRef}
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) addImage(file);
                e.target.value = "";
              }}
              className="hidden"
            />
            <Button
              variant="outline"
              size="sm"
              onClick={() => imageInputRef.current?.click()}
              className="gap-2 w-full"
            >
              <ImagePlus className="w-4 h-4" /> Adicionar imagem
            </Button>
          </Section>
          </>
          )}

          {activeThemeTab === "methodology" && (
            <Section icon={FileText} title="Metodologia por framework">
              <p className="text-xs text-muted-foreground">
                Defina o texto padrão da seção "Metodologia" do relatório para
                cada framework. Ele é usado quando o teste utiliza o framework
                correspondente e não possui um texto de metodologia próprio (aba
                Conteúdo do teste). Quando o teste tem mais de um framework, é
                usado o de maior prioridade com conteúdo preenchido. A
                pré-visualização ao lado mostra o primeiro framework preenchido.
              </p>
              <div className="space-y-2">
                {frameworks.length === 0 && (
                  <p className="text-xs text-muted-foreground">
                    Nenhum framework disponível.
                  </p>
                )}
                {frameworks.map((fw, i) => (
                  <MethodologyField
                    key={fw.slug}
                    label={`${fw.name}${fw.version ? ` ${fw.version}` : ""}`}
                    value={(form.methodology_by_framework || {})[fw.slug]}
                    onChange={(v) => updateMethodology(fw.slug, v)}
                    defaultOpen={i === 0}
                  />
                ))}
              </div>
            </Section>
          )}
        </div>

        {/* ---- preview ---- */}
        <div className="space-y-2 lg:sticky lg:top-4 self-start">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium flex items-center gap-2">
              Pré-visualização
              {previewing && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
            </span>
            <Button
              size="sm"
              variant="outline"
              onClick={generatePdf}
              disabled={pdfLoading}
              className="gap-2"
            >
              <Download className="w-4 h-4" />
              {pdfLoading ? "Gerando…" : "Gerar PDF"}
            </Button>
          </div>
          <div className="relative border border-border rounded-md overflow-hidden bg-white">
            {previewPdfUrl ? (
              <iframe
                title="Pré-visualização do tema"
                src={`${previewPdfUrl}#toolbar=0&navpanes=0&view=FitH`}
                className="w-full"
                style={{ height: "80vh", border: "none" }}
              />
            ) : (
              <div
                className="w-full flex items-center justify-center text-sm text-muted-foreground"
                style={{ height: "80vh" }}
              >
                {previewError
                  ? "Falha ao gerar a pré-visualização."
                  : "Gerando pré-visualização…"}
              </div>
            )}
            {previewing && previewPdfUrl && (
              <div className="absolute top-2 right-2 bg-background/80 rounded-full p-1 shadow">
                <RefreshCw className="w-4 h-4 animate-spin text-muted-foreground" />
              </div>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            A pré-visualização é o PDF real, gerado a cada alteração (com um
            pequeno atraso), então cabeçalho, rodapé, capa, numeração e quebras
            de página aparecem exatamente como no relatório final.
          </p>
        </div>
      </div>
    </div>
  );
}
