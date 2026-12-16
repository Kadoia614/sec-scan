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
import { useI18n } from "i18n";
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

// A collapsible, dual-language (PT-BR + EN) textarea row (Markdown/HTML)
// matching the report-content accordion style, used for the per-framework
// default Methodology text. The stored value is a per-language map
// ({ "pt-br": "...", "en": "..." }); a legacy plain string is treated as PT-BR.
function MethodologyField({ label, value, onChange, defaultOpen }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(!!defaultOpen);
  const entry = typeof value === "string" ? { "pt-br": value } : value || {};
  const ptVal = entry["pt-br"] || "";
  const enVal = entry["en"] || "";
  const filled = !!(ptVal.trim() || enVal.trim());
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
        <div className="px-3 pb-3 space-y-3">
          <div className="space-y-1">
            <label className="text-xs font-medium">
              {t("theme.methodologyLangPt")}
            </label>
            <textarea
              value={ptVal}
              onChange={(e) => onChange("pt-br", e.target.value)}
              rows={12}
              spellCheck={false}
              placeholder={t("theme.methodologyPlaceholder")}
              className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm font-mono"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium">
              {t("theme.methodologyLangEn")}
            </label>
            <textarea
              value={enVal}
              onChange={(e) => onChange("en", e.target.value)}
              rows={12}
              spellCheck={false}
              placeholder={t("theme.methodologyPlaceholder")}
              className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm font-mono"
            />
          </div>
          <p className="text-xs text-muted-foreground">
            {t("theme.methodologyFieldHelp")}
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
  const { t, tf } = useI18n();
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
      .catch(() => setErr(t("theme.loadError")))
      .finally(() => setFetching(false));
  }, [id, isEditing, t]);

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
  const updateMethodology = (slug, lang, value) => {
    setForm((f) => {
      const map = { ...(f.methodology_by_framework || {}) };
      // Normalize a legacy plain-string entry to a per-language map.
      let entry = map[slug];
      if (typeof entry === "string") entry = { "pt-br": entry };
      map[slug] = { ...(entry || {}), [lang]: value };
      return { ...f, methodology_by_framework: map };
    });
    setMsg("");
  };

  /* ---------- cover images ---------- */
  const addImage = (file) => {
    if (!file) return;
    if (file.size > MAX_IMAGE_BYTES) {
      setErr(t("theme.imageTooLarge"));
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
      setErr(t("theme.pdfError"));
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
        setMsg(t("theme.imported"));
      } catch {
        setErr(t("theme.invalidJson"));
      }
    };
    reader.readAsText(file);
  }, [t]);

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
          : t("theme.saveError")
      );
      setSaving(false);
    }
  };

  const makeDefault = () => update("is_default", true);

  if (!user?.is_admin) return <Navigate to="/dashboard" replace />;
  if (fetching)
    return <div className="p-6 text-muted-foreground">{t("common.loading")}</div>;

  return (
    <div className="animate-fade-in space-y-4">
      {/* header bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            onClick={() => navigate("/admin/report-themes")}
            className="p-1.5 rounded hover:bg-muted text-muted-foreground"
            title={t("common.back")}
          >
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div className="min-w-0">
            <h1 className="text-xl font-bold tracking-tight truncate">
              {isEditing ? t("theme.editTitle") : t("theme.newTitle")}
              {form.is_default && (
                <Star className="inline w-4 h-4 ml-2 fill-current align-middle" />
              )}
            </h1>
            <p className="text-sm text-muted-foreground">
              {t("theme.formSubtitle")}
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
            <Upload className="w-4 h-4" /> {t("theme.importJson")}
          </Button>
          <Button variant="outline" size="sm" onClick={exportJson} className="gap-2">
            <FileDown className="w-4 h-4" /> {t("theme.exportJson")}
          </Button>
          <Button onClick={save} loading={saving} className="gap-2">
            <Save className="w-4 h-4" /> {t("common.save")}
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
            {THEME_TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveThemeTab(tab.id)}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  activeThemeTab === tab.id
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted"
                }`}
              >
                {t(`theme.tab.${tab.id}`)}
              </button>
            ))}
          </div>

          {activeThemeTab === "design" && (
          <>
          <Section icon={FileText} title={t("theme.sectionGeneral")}>
            <div className="space-y-2">
              <Label className="text-sm">{t("theme.themeName")}</Label>
              <Input
                value={form.name}
                onChange={(e) => update("name", e.target.value)}
              />
            </div>
            {!form.is_default && (
              <div className="pt-2">
                <Button variant="outline" size="sm" onClick={makeDefault} className="gap-2">
                  <Star className="w-4 h-4" /> {t("theme.setDefault")}
                </Button>
              </div>
            )}
            {form.is_default && (
              <p className="text-xs text-muted-foreground pt-1">
                {t("theme.isDefaultNote")}
              </p>
            )}
          </Section>

          <Section icon={Palette} title={t("theme.sectionColors")}>
            <ColorRow
              label={t("theme.colorPrimary")}
              value={form.color_primary}
              onChange={(v) => update("color_primary", v)}
            />
            <ColorRow
              label={t("theme.colorText")}
              value={form.color_text}
              onChange={(v) => update("color_text", v)}
            />
            <ColorRow
              label={t("theme.colorTableHeaderBg")}
              value={form.color_table_header_bg}
              onChange={(v) => update("color_table_header_bg", v)}
            />
            <ColorRow
              label={t("theme.colorTableHeaderText")}
              value={form.color_table_header_text}
              onChange={(v) => update("color_table_header_text", v)}
            />
            <div className="pt-2 mt-1 border-t border-border">
              <p className="text-xs font-medium text-muted-foreground mb-1">
                {t("theme.severityPalette")}
              </p>
              {RISK_KEYS.map(([k]) => (
                <ColorRow
                  key={k}
                  label={t(`theme.risk.${k}`)}
                  value={form.risk_colors?.[k] || "#000000"}
                  onChange={(v) => updateRisk(k, v)}
                />
              ))}
            </div>
          </Section>

          <Section icon={Type} title={t("theme.sectionFonts")}>
            <div className="space-y-2">
              <Label className="text-sm">{t("theme.fontFamily")}</Label>
              <Input
                value={form.font_family}
                onChange={(e) => update("font_family", e.target.value)}
                className="font-mono text-xs"
              />
              <Label className="text-sm">{t("theme.fontSizeBase")}</Label>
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
          <Section icon={PanelTop} title={t("theme.sectionHeader")}>
            <ToggleRow
              label={t("theme.showHeader")}
              checked={form.header_enabled}
              onChange={(v) => update("header_enabled", v)}
            />
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.headerTextLabel")}
              </Label>
              <Input
                value={form.header_text}
                onChange={(e) => update("header_text", e.target.value)}
                placeholder={t("theme.headerTextPlaceholder")}
              />
              <p className="text-[11px] text-muted-foreground">
                {t("theme.mdHintBefore")}{" "}
                <strong>{t("theme.mdBold")}</strong> {t("theme.mdHintMid")}{" "}
                <em>{t("theme.mdItalic")}</em>.
              </p>
            </div>
            <ColorRow
              label={t("theme.headerColor")}
              value={form.header_color}
              onChange={(v) => update("header_color", v)}
            />
            <ToggleRow
              label={t("theme.rule")}
              checked={form.header_show_rule}
              onChange={(v) => update("header_show_rule", v)}
            />
          </Section>

          <Section icon={PanelBottom} title={t("theme.sectionFooter")}>
            <ToggleRow
              label={t("theme.showFooter")}
              checked={form.footer_enabled}
              onChange={(v) => update("footer_enabled", v)}
            />
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.footerTextLabel")}
              </Label>
              <Input
                value={form.footer_left_text}
                onChange={(e) => update("footer_left_text", e.target.value)}
                placeholder={t("theme.footerTextPlaceholder")}
              />
              <p className="text-[11px] text-muted-foreground">
                {t("theme.mdHintBefore")}{" "}
                <strong>{t("theme.mdBold")}</strong> {t("theme.mdHintMid")}{" "}
                <em>{t("theme.mdItalic")}</em>.
              </p>
            </div>
            <ToggleRow
              label={t("theme.pageNumbers")}
              checked={form.footer_show_page_numbers}
              onChange={(v) => update("footer_show_page_numbers", v)}
            />
          </Section>

          </>
          )}

          {activeThemeTab === "cover" && (
          <>
          <Section icon={ImageIcon} title={t("theme.sectionCover")}>
            <ColorRow
              label={t("theme.coverBg")}
              value={form.color_cover_bg}
              onChange={(v) => update("color_cover_bg", v)}
            />
            <ColorRow
              label={t("theme.coverTitle")}
              value={form.color_cover_title}
              onChange={(v) => update("color_cover_title", v)}
            />
            <ColorRow
              label={t("theme.coverAccent")}
              value={form.color_cover_accent}
              onChange={(v) => update("color_cover_accent", v)}
            />
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.coverTitleOverride")}
              </Label>
              <textarea
                value={form.cover_title_override}
                onChange={(e) => update("cover_title_override", e.target.value)}
                rows={3}
                className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm"
              />
            </div>
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">{t("theme.coverLayoutLabel")}</Label>
              <select
                value={form.cover_layout}
                onChange={(e) => update("cover_layout", e.target.value)}
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                {COVER_LAYOUTS.map(([v]) => (
                  <option key={v} value={v}>
                    {t(`theme.coverLayout.${v}`)}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">{t("theme.logoPosLabel")}</Label>
              <select
                value={form.cover_logo_position}
                onChange={(e) => update("cover_logo_position", e.target.value)}
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                {LOGO_POSITIONS.map(([v]) => (
                  <option key={v} value={v}>
                    {t(`theme.logoPos.${v}`)}
                  </option>
                ))}
              </select>
            </div>
            <ToggleRow
              label={t("theme.watermark")}
              checked={form.cover_show_watermark}
              onChange={(v) => update("cover_show_watermark", v)}
            />

            <div className="pt-2 mt-1 border-t border-border">
              <p className="text-xs font-medium text-muted-foreground mb-1">
                {t("theme.coverBanner")}
              </p>
              <ToggleRow
                label={t("theme.hideSubtitle")}
                checked={form.cover_hide_subtitle}
                onChange={(v) => update("cover_hide_subtitle", v)}
              />
              <ToggleRow
                label={t("theme.clientAccent")}
                checked={form.cover_client_accent}
                onChange={(v) => update("cover_client_accent", v)}
              />
              <ToggleRow
                label={t("theme.showDate")}
                checked={form.cover_show_date}
                onChange={(v) => update("cover_show_date", v)}
              />
              {form.cover_show_date && (
                <div className="space-y-1 pt-1">
                  <Label className="text-xs text-muted-foreground">
                    {t("theme.coverDateLabel")}
                  </Label>
                  <Input
                    value={form.cover_date_override}
                    onChange={(e) => update("cover_date_override", e.target.value)}
                    placeholder={t("theme.coverDatePlaceholder")}
                  />
                </div>
              )}
              <div className="space-y-1 pt-1">
                <Label className="text-xs text-muted-foreground">
                  {t("theme.coverContentTop")}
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
                label={t("theme.coverRule")}
                checked={form.cover_header_rule}
                onChange={(v) => update("cover_header_rule", v)}
              />
              {form.cover_header_rule && (
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <label className="text-xs text-muted-foreground">
                    {t("theme.coverRuleMm")}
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
                      label={t("theme.color")}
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
          <Section icon={Table2} title={t("theme.sectionSeverity")}>
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.sevIntro")}
              </Label>
              <textarea
                value={form.severity_table_intro}
                onChange={(e) => update("severity_table_intro", e.target.value)}
                rows={3}
                className="w-full rounded-md border border-border bg-transparent px-2 py-1.5 text-sm"
              />
            </div>

            <ToggleRow
              label={t("theme.sevBordered")}
              checked={form.severity_table_bordered}
              onChange={(v) => update("severity_table_bordered", v)}
            />
            <ToggleRow
              label={t("theme.sevShowHeader")}
              checked={form.severity_table_show_header}
              onChange={(v) => update("severity_table_show_header", v)}
            />
            <ToggleRow
              label={t("theme.sevShowRange")}
              checked={form.severity_table_show_range}
              onChange={(v) => update("severity_table_show_range", v)}
            />

            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.sevColorMode")}
              </Label>
              <select
                value={form.severity_table_color_mode}
                onChange={(e) =>
                  update("severity_table_color_mode", e.target.value)
                }
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                <option value="background">{t("theme.sevColorModeBg")}</option>
                <option value="text">{t("theme.sevColorModeText")}</option>
              </select>
            </div>

            <div className="space-y-1 pt-1">
              <Label className="text-xs text-muted-foreground">
                {t("theme.sevOrientation")}
              </Label>
              <select
                value={form.severity_table_orientation}
                onChange={(e) =>
                  update("severity_table_orientation", e.target.value)
                }
                className="w-full h-9 rounded-md border border-border bg-transparent px-2 text-sm"
              >
                <option value="horizontal">{t("theme.sevHorizontal")}</option>
                <option value="vertical">{t("theme.sevVertical")}</option>
              </select>
            </div>

            {form.severity_table_show_range && (
              <div className="space-y-1 pt-2">
                <Label className="text-xs text-muted-foreground">
                  {t("theme.sevRanges")}
                </Label>
                {["critical", "high", "medium", "low", "info"].map((key) => (
                  <div
                    key={key}
                    className="flex items-center justify-between gap-3 py-0.5"
                  >
                    <span className="text-sm text-muted-foreground">
                      {t(`theme.severity.${key}`)}
                    </span>
                    <Input
                      value={(form.severity_table_ranges || {})[key] || ""}
                      onChange={(e) =>
                        update("severity_table_ranges", {
                          ...(form.severity_table_ranges || {}),
                          [key]: e.target.value,
                        })
                      }
                      placeholder={t("theme.sevRangeDefaultPlaceholder")}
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
          <Section icon={ImagePlus} title={t("theme.sectionCoverImages")}>
            <ToggleRow
              label={t("theme.hideDefaultArt")}
              checked={form.cover_hide_default_art}
              onChange={(v) => update("cover_hide_default_art", v)}
            />
            <p className="text-xs text-muted-foreground pb-1">
              {t("theme.imagesHelp")}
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
                      placeholder={t("theme.imageName")}
                      className="h-8"
                    />
                    <div className="flex items-center gap-2">
                      <select
                        value={im.mode}
                        onChange={(e) => updateImage(idx, "mode", e.target.value)}
                        className="h-8 rounded-md border border-border bg-transparent px-2 text-xs flex-1"
                      >
                        <option value="anchored">{t("theme.imgMode.anchored")}</option>
                        <option value="background">{t("theme.imgMode.background")}</option>
                        <option value="band">{t("theme.imgMode.band")}</option>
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
                        {t("theme.imgEnabled")}
                      </label>
                      <button
                        onClick={() => removeImage(idx)}
                        className="p-1 rounded hover:bg-red-50 dark:hover:bg-red-900/20 text-muted-foreground hover:text-red-600"
                        title={t("common.remove")}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>

                {im.mode === "band" && (
                  <div className="grid grid-cols-2 gap-2">
                    <label className="text-xs text-muted-foreground">
                      {t("theme.bandEdge")}
                      <select
                        value={im.band_edge || "bottom"}
                        onChange={(e) => updateImage(idx, "band_edge", e.target.value)}
                        className="mt-0.5 w-full h-8 rounded-md border border-border bg-transparent px-2 text-xs"
                      >
                        <option value="bottom">{t("theme.bandBottom")}</option>
                        <option value="top">{t("theme.bandTop")}</option>
                      </select>
                    </label>
                    <label className="text-xs text-muted-foreground">
                      {t("theme.heightMm")}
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
                      {t("theme.bandOffset")}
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
                      {t("theme.anchorLabel")}
                      <select
                        value={im.anchor}
                        onChange={(e) => updateImage(idx, "anchor", e.target.value)}
                        className="mt-0.5 w-full h-8 rounded-md border border-border bg-transparent px-2 text-xs"
                      >
                        {IMAGE_ANCHORS.map(([v]) => (
                          <option key={v} value={v}>
                            {t(`theme.anchor.${v}`)}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="text-xs text-muted-foreground">
                      {t("theme.offsetXMm")}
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
                      {t("theme.offsetYMm")}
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
                      {t("theme.widthMmAuto")}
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
                      {t("theme.heightMmAuto")}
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
                  {tf("theme.opacity", { value: im.opacity })}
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
              <ImagePlus className="w-4 h-4" /> {t("theme.addImage")}
            </Button>
          </Section>
          </>
          )}

          {activeThemeTab === "methodology" && (
            <Section icon={FileText} title={t("theme.sectionMethodology")}>
              <p className="text-xs text-muted-foreground">
                {t("theme.methodologyHelp")}
              </p>
              <div className="space-y-2">
                {frameworks.length === 0 && (
                  <p className="text-xs text-muted-foreground">
                    {t("theme.noFrameworks")}
                  </p>
                )}
                {frameworks.map((fw, i) => (
                  <MethodologyField
                    key={fw.slug}
                    label={`${fw.name}${fw.version ? ` ${fw.version}` : ""}`}
                    value={(form.methodology_by_framework || {})[fw.slug]}
                    onChange={(lang, v) => updateMethodology(fw.slug, lang, v)}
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
              {t("theme.preview")}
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
              {pdfLoading ? t("theme.generating") : t("theme.generatePdf")}
            </Button>
          </div>
          <div className="relative border border-border rounded-md overflow-hidden bg-white">
            {previewPdfUrl ? (
              <iframe
                title={t("theme.previewTitle")}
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
                  ? t("theme.previewError")
                  : t("theme.previewing")}
              </div>
            )}
            {previewing && previewPdfUrl && (
              <div className="absolute top-2 right-2 bg-background/80 rounded-full p-1 shadow">
                <RefreshCw className="w-4 h-4 animate-spin text-muted-foreground" />
              </div>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            {t("theme.previewHelp")}
          </p>
        </div>
      </div>
    </div>
  );
}
