import React, { useState, useEffect, useCallback, useMemo } from "react";
import { Navigate } from "react-router-dom";
import {
  Download,
  Upload,
  Database,
  ShieldAlert,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Trash2,
  RefreshCw,
  Package,
} from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

// Catalog keys for each model, so the restore preview itemises a section
// instead of collapsing it into one misleading sum (e.g. a single test
// exported shows "Pentests: 1" plus its records, not "Testes: 155").
const MODEL_LABELS = {
  ReportTheme: "backup.model.ReportTheme",
  Company: "backup.model.Company",
  User: "backup.model.User",
  CompanyMember: "backup.model.CompanyMember",
  PasswordPolicy: "backup.model.PasswordPolicy",
  CompanyPasswordPolicy: "backup.model.CompanyPasswordPolicy",
  UiSettings: "backup.model.UiSettings",
  Framework: "backup.model.Framework",
  MitreTactic: "backup.model.MitreTactic",
  MitreTechnique: "backup.model.MitreTechnique",
  MitreMitigation: "backup.model.MitreMitigation",
  MitreGroup: "backup.model.MitreGroup",
  MitreSoftware: "backup.model.MitreSoftware",
  MitreDataSource: "backup.model.MitreDataSource",
  MitreDataComponent: "backup.model.MitreDataComponent",
  OwaspItem: "backup.model.OwaspItem",
  OwaspTestGuide: "backup.model.OwaspTestGuide",
  PentestType: "backup.model.PentestType",
  Pentest: "backup.model.Pentest",
  PentestMember: "backup.model.PentestMember",
  TacticalPosition: "backup.model.TacticalPosition",
  Activity: "backup.model.Activity",
  ActivityEvidence: "backup.model.ActivityEvidence",
  ActivityShare: "backup.model.ActivityShare",
  Retest: "backup.model.Retest",
  PptxTemplate: "backup.model.PptxTemplate",
  Report: "backup.model.Report",
  RetestActivity: "backup.model.RetestActivity",
  RetestEvidence: "backup.model.RetestEvidence",
  DetectionTool: "backup.model.DetectionTool",
  DetectionLog: "backup.model.DetectionLog",
  ResponseLog: "backup.model.ResponseLog",
  DetectionEvidence: "backup.model.DetectionEvidence",
  RefutedDetection: "backup.model.RefutedDetection",
  PentestRequirement: "backup.model.PentestRequirement",
  PentestScope: "backup.model.PentestScope",
  PentestScheduleItem: "backup.model.PentestScheduleItem",
  ChatGPTSettings: "backup.model.ChatGPTSettings",
  PersonalAccessToken: "backup.model.PersonalAccessToken",
  PptxSlideLayout: "backup.model.PptxSlideLayout",
  PptxComponentMapping: "backup.model.PptxComponentMapping",
  PptxPlaceholderMapping: "backup.model.PptxPlaceholderMapping",
};

// Catalog keys + ordered steps for the async import progress UI.
const STAGE_LABELS = {
  uploading: "backup.stage.uploading",
  extracting: "backup.stage.extracting",
  analysing: "backup.stage.analysing",
  importing: "backup.stage.importing",
  finishing: "backup.stage.finishing",
};
const PLAN_STEPS = ["uploading", "extracting", "analysing"];
const APPLY_STEPS = ["extracting", "importing", "finishing"];

const fmtEta = (sec) => {
  if (sec == null) return "";
  if (sec < 60) return `${sec}s`;
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}m ${String(s).padStart(2, "0")}s`;
};

function SectionRow({ section, checked, onToggle }) {
  const { t } = useI18n();
  return (
    <label className="flex items-start gap-3 p-3 rounded-lg border border-border hover:bg-muted/40 cursor-pointer transition-colors">
      <input
        type="checkbox"
        className="mt-1 h-4 w-4 accent-primary shrink-0"
        checked={checked}
        onChange={onToggle}
      />
      <div className="min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-medium text-sm">{section.label}</span>
          {section.sensitive && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-900/30 px-1.5 py-0.5 rounded">
              <ShieldAlert className="h-3 w-3" /> {t("backup.sensitive")}
            </span>
          )}
        </div>
        {section.description && (
          <p className="text-xs text-muted-foreground mt-0.5">{section.description}</p>
        )}
      </div>
    </label>
  );
}

const fmtBytes = (n) => {
  if (!n) return "—";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < u.length - 1) {
    v /= 1024;
    i += 1;
  }
  return `${v.toFixed(i === 0 ? 0 : 1)} ${u[i]}`;
};

const fmtDate = (s) => {
  try {
    return new Date(s).toLocaleString("pt-BR");
  } catch {
    return s;
  }
};

function StatusBadge({ status }) {
  const { t } = useI18n();
  const map = {
    pending: { icon: Clock, text: t("backup.status.pending"), cls: "text-muted-foreground" },
    running: { icon: Loader2, text: t("backup.status.running"), cls: "text-sky-600 dark:text-sky-400", spin: true },
    completed: { icon: CheckCircle2, text: t("backup.status.completed"), cls: "text-emerald-600 dark:text-emerald-400" },
    failed: { icon: XCircle, text: t("backup.status.failed"), cls: "text-red-600 dark:text-red-400" },
  };
  const s = map[status] || map.pending;
  const Icon = s.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${s.cls}`}>
      <Icon className={`h-3.5 w-3.5 ${s.spin ? "animate-spin" : ""}`} /> {s.text}
    </span>
  );
}

export default function Backup() {
  const { user } = useAuth();
  const { t, tf } = useI18n();
  const [sections, setSections] = useState([]);
  const labelOf = useMemo(() => {
    const m = {};
    sections.forEach((s) => (m[s.key] = s.label));
    return m;
  }, [sections]);

  // Export
  const [exportSel, setExportSel] = useState(() => new Set());
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  // Archives
  const [archives, setArchives] = useState([]);
  const [deleting, setDeleting] = useState(null); // archive pending delete-confirm

  // Import
  const [importFile, setImportFile] = useState(null);
  const [planning, setPlanning] = useState(false);
  const [plan, setPlan] = useState(null);
  const [importSel, setImportSel] = useState(() => new Set());
  const [applying, setApplying] = useState(false);
  const [applySummary, setApplySummary] = useState(null);
  const [importError, setImportError] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);
  // Live progress for the async analyse/restore: {phase, percent, etaSec}.
  const [importProgress, setImportProgress] = useState(null);

  const fetchSections = useCallback(async () => {
    try {
      const res = await api.get("/api/backup/sections/");
      const list = res.data?.sections || [];
      setSections(list);
      setExportSel(new Set(list.map((s) => s.key)));
    } catch {
      /* ignore */
    }
  }, []);

  const fetchArchives = useCallback(async () => {
    try {
      const res = await api.get("/api/backup/archives/");
      setArchives(res.data?.archives || []);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    if (user?.is_admin) {
      fetchSections();
      fetchArchives();
    }
  }, [fetchSections, fetchArchives, user]);

  // Poll while a backup is being generated.
  const hasActive = archives.some((a) => a.status === "pending" || a.status === "running");
  useEffect(() => {
    if (!user?.is_admin || !hasActive) return undefined;
    const timer = setInterval(fetchArchives, 3000);
    return () => clearInterval(timer);
  }, [hasActive, fetchArchives, user]);

  const sectionTotals = useMemo(() => {
    if (!plan?.report) return [];
    const by = {};
    plan.report.forEach((r) => {
      const s = (by[r.section] = by[r.section] || { section: r.section, create: 0, update: 0 });
      s.create += r.create;
      s.update += r.update;
    });
    return Object.values(by);
  }, [plan]);

  // Per-model rows grouped by section, so the preview itemises each entity
  // (e.g. "Pentests: 1" + its records) instead of one summed "Testes" count.
  const reportBySection = useMemo(() => {
    const by = {};
    (plan?.report || []).forEach((r) => {
      (by[r.section] = by[r.section] || []).push(r);
    });
    return by;
  }, [plan]);

  // Hard blockers returned by the dry-run (e.g. missing reference frameworks).
  const blockers = plan?.blockers || [];

  if (!user?.is_admin) return <Navigate to="/dashboard" replace />;

  const toggle = (setFn, set, key) => {
    const next = new Set(set);
    next.has(key) ? next.delete(key) : next.add(key);
    setFn(next);
  };

  const handleStartExport = async () => {
    setExporting(true);
    setExportError("");
    try {
      await api.post("/api/backup/export/", { sections: [...exportSel] });
      await fetchArchives();
    } catch {
      setExportError(t("backup.exportError"));
    } finally {
      setExporting(false);
    }
  };

  const handleDownload = async (a) => {
    // Backups are large (multi-GB). Mint a single-use token (authenticated),
    // then let the browser download natively from the streaming endpoint — no
    // blob, no front-end buffering, starts instantly.
    try {
      const res = await api.post(`/api/backup/archives/${a.id}/download-token/`);
      const url = `/api/backup/download/?token=${encodeURIComponent(res.data.token)}`;
      const el = document.createElement("a");
      el.href = url;
      el.rel = "noopener";
      document.body.appendChild(el);
      el.click();
      el.remove();
    } catch {
      /* ignore */
    }
  };

  const handleDelete = async () => {
    const a = deleting;
    setDeleting(null);
    if (!a) return;
    try {
      await api.delete(`/api/backup/archives/${a.id}/`);
      await fetchArchives();
    } catch {
      /* ignore */
    }
  };

  const resetImport = () => {
    setPlan(null);
    setApplySummary(null);
    setImportError("");
    setImportSel(new Set());
  };

  const handleFile = (e) => {
    setImportFile(e.target.files?.[0] || null);
    resetImport();
  };

  // Poll an async import job (analysis or restore) until it finishes. The
  // backend does the heavy work in a background thread so large bundles never
  // block the request; here we just wait for the sidecar status to settle.
  const pollImport = async (token, phase, onStage) => {
    const DELAY_MS = 1500;
    const MAX_ATTEMPTS = 2400; // ~1h ceiling
    for (let i = 0; i < MAX_ATTEMPTS; i++) {
      let d;
      try {
        const res = await api.get("/api/backup/import/status/", {
          params: { token, phase },
        });
        d = res.data || {};
      } catch (e) {
        // 404 right after start = status file not written yet; keep waiting.
        if (e?.response?.status === 404) {
          await new Promise((r) => setTimeout(r, DELAY_MS));
          continue;
        }
        throw e;
      }
      if (d.status === "completed") return d;
      if (d.status === "failed") throw new Error(d.error || t("backup.operationFailed"));
      if (d.status === "running" && d.stage && onStage) onStage(d.stage);
      await new Promise((r) => setTimeout(r, DELAY_MS));
    }
    throw new Error(t("backup.operationTimeout"));
  };

  const handlePlan = async () => {
    if (!importFile) return;
    setPlanning(true);
    resetImport();
    setImportProgress({ phase: "uploading", percent: 0, etaSec: null });
    const startedAt = Date.now();
    try {
      const fd = new FormData();
      fd.append("file", importFile);
      const start = await api.post("/api/backup/import/plan/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (ev) => {
          if (!ev.total) return;
          const percent = Math.round((ev.loaded / ev.total) * 100);
          const elapsed = (Date.now() - startedAt) / 1000;
          const rate = ev.loaded / Math.max(elapsed, 0.001);
          const etaSec =
            rate > 0 ? Math.max(0, Math.round((ev.total - ev.loaded) / rate)) : null;
          setImportProgress({ phase: "uploading", percent, etaSec });
        },
      });
      const token = start.data?.token;
      setImportProgress({ phase: "extracting", percent: null, etaSec: null });
      const done = await pollImport(token, "plan", (stage) =>
        setImportProgress({ phase: stage, percent: null, etaSec: null }),
      );
      const result = done.plan || {};
      setPlan(result);
      setImportSel(new Set(result.available_sections || []));
    } catch (e) {
      setImportError(
        e?.response?.data?.detail ||
          e?.message ||
          t("backup.invalidFile"),
      );
    } finally {
      setPlanning(false);
      setImportProgress(null);
    }
  };

  const handleApply = async () => {
    setShowConfirm(false);
    setApplying(true);
    setImportError("");
    setImportProgress({ phase: "extracting", percent: null, etaSec: null });
    try {
      await api.post("/api/backup/import/apply/", {
        token: plan.token,
        sections: [...importSel],
      });
      const done = await pollImport(plan.token, "apply", (stage) =>
        setImportProgress({ phase: stage, percent: null, etaSec: null }),
      );
      setApplySummary(done.summary || {});
    } catch (e) {
      setImportError(
        e?.response?.data?.detail || e?.message || t("backup.applyError"),
      );
    } finally {
      setApplying(false);
      setImportProgress(null);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="mb-6">
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight flex items-center gap-2">
          <Database className="h-6 w-6" /> {t("backup.title")}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {t("backup.subtitle")}
        </p>
      </div>

      {/* EXPORT */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Download className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("backup.generateBackup")}</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            {t("backup.exportDesc")}
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {sections.map((s) => (
              <SectionRow
                key={s.key}
                section={s}
                checked={exportSel.has(s.key)}
                onToggle={() => toggle(setExportSel, exportSel, s.key)}
              />
            ))}
          </div>
          {exportError && <p className="text-sm text-red-500 mt-3">{exportError}</p>}
          <div className="flex items-center gap-3 mt-4">
            <Button onClick={handleStartExport} disabled={exporting || exportSel.size === 0}>
              {exporting ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Download className="h-4 w-4 mr-2" />
              )}
              {t("backup.generateBackup")}
            </Button>
            <button
              type="button"
              className="text-xs text-muted-foreground hover:text-foreground underline"
              onClick={() =>
                setExportSel(
                  exportSel.size === sections.length
                    ? new Set()
                    : new Set(sections.map((s) => s.key)),
                )
              }
            >
              {exportSel.size === sections.length ? t("backup.clearSelection") : t("backup.selectAll")}
            </button>
          </div>
        </CardContent>
      </Card>

      {/* ARCHIVES */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center justify-between gap-2 mb-4">
            <h2 className="text-lg font-semibold">{t("backup.archivesTitle")}</h2>
            <button
              type="button"
              onClick={fetchArchives}
              className="text-muted-foreground hover:text-foreground"
              title={t("common.refresh")}
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </div>
          {archives.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("backup.noArchives")}</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-muted-foreground border-b border-border">
                    <th className="py-2 pr-4 font-medium">{t("backup.colDate")}</th>
                    <th className="py-2 pr-4 font-medium">{t("common.status")}</th>
                    <th className="py-2 pr-4 font-medium">{t("backup.colVersion")}</th>
                    <th className="py-2 pr-4 font-medium">{t("backup.colSize")}</th>
                    <th className="py-2 pr-4 font-medium text-right">{t("common.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {archives.map((a) => (
                    <tr key={a.id} className="border-b border-border/60">
                      <td className="py-2 pr-4 whitespace-nowrap">
                        {fmtDate(a.created)}
                        {a.includes_secrets && (
                          <ShieldAlert
                            className="inline h-3.5 w-3.5 ml-1 text-amber-500 align-text-top"
                            title={t("backup.includesSecrets")}
                          />
                        )}
                        {a.kind === "pentest" ? (
                          <div className="text-xs text-primary mt-0.5 max-w-xs truncate"
                               title={a.pentest_name || ""}>
                            {a.pentest_name
                              ? tf("backup.pentestExportNamed", { name: a.pentest_name })
                              : t("backup.pentestExport")}
                          </div>
                        ) : (
                          <div className="text-xs text-muted-foreground mt-0.5">
                            {t("backup.fullBackup")}
                          </div>
                        )}
                        {a.status === "failed" && a.error && (
                          <div className="text-xs text-red-500 mt-0.5 max-w-xs truncate" title={a.error}>
                            {a.error}
                          </div>
                        )}
                      </td>
                      <td className="py-2 pr-4">
                        <StatusBadge status={a.status} />
                      </td>
                      <td className="py-2 pr-4 whitespace-nowrap text-muted-foreground">
                        {a.system_version || "—"}
                      </td>
                      <td className="py-2 pr-4 whitespace-nowrap tabular-nums">
                        {a.status === "completed" ? fmtBytes(a.size_bytes) : "—"}
                      </td>
                      <td className="py-2 pr-0">
                        <div className="flex items-center justify-end gap-1">
                          {a.status === "completed" && (
                            <button
                              type="button"
                              onClick={() => handleDownload(a)}
                              className="p-1.5 rounded hover:bg-muted text-foreground"
                              title={t("backup.download")}
                            >
                              <Download className="h-4 w-4" />
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setDeleting(a)}
                            className="p-1.5 rounded hover:bg-muted text-red-500"
                            title={t("common.delete")}
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* IMPORT */}
      <Card>
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Upload className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("backup.importTitle")}</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            {t("backup.importDesc")}
          </p>

          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <input
              type="file"
              accept=".tar.gz,.gz,application/gzip"
              onChange={handleFile}
              className="block text-sm text-muted-foreground file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-muted file:text-foreground hover:file:bg-muted/70 cursor-pointer"
            />
            <Button variant="outline" onClick={handlePlan} disabled={!importFile || planning}>
              {planning ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : null}
              {t("backup.analyze")}
            </Button>
          </div>

          {importError && <p className="text-sm text-red-500 mt-3">{importError}</p>}

          {importProgress && (() => {
            const steps = applying ? APPLY_STEPS : PLAN_STEPS;
            const activeIdx = steps.indexOf(importProgress.phase);
            const isUpload = importProgress.phase === "uploading";
            return (
              <div className="mt-4 p-4 rounded-lg border border-border bg-muted/20">
                {/* Step breadcrumb */}
                <div className="flex items-center gap-2 mb-3">
                  {steps.map((s, i) => (
                    <React.Fragment key={s}>
                      <span
                        className={
                          "inline-flex items-center gap-1.5 text-xs font-medium " +
                          (i < activeIdx
                            ? "text-emerald-600 dark:text-emerald-400"
                            : i === activeIdx
                              ? "text-primary"
                              : "text-muted-foreground")
                        }
                      >
                        {i < activeIdx ? (
                          <CheckCircle2 className="h-3.5 w-3.5" />
                        ) : i === activeIdx ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <span className="h-3.5 w-3.5 rounded-full border border-current inline-block" />
                        )}
                        {t(STAGE_LABELS[s], s)}
                      </span>
                      {i < steps.length - 1 && (
                        <span className="h-px w-4 bg-border" />
                      )}
                    </React.Fragment>
                  ))}
                </div>

                {/* Current stage line + % + ETA (upload only) */}
                <div className="flex items-center text-sm">
                  <span>{t(STAGE_LABELS[importProgress.phase], importProgress.phase)}…</span>
                  {isUpload && importProgress.percent != null && (
                    <span className="ml-auto tabular-nums text-muted-foreground">
                      {importProgress.percent}%
                      {importProgress.etaSec != null
                        ? ` · ETA ${fmtEta(importProgress.etaSec)}`
                        : ""}
                    </span>
                  )}
                </div>

                {/* Progress bar: determinate for upload, indeterminate otherwise */}
                <div className="mt-2 h-2 w-full rounded-full bg-muted overflow-hidden">
                  {isUpload && importProgress.percent != null ? (
                    <div
                      className="h-full bg-primary transition-all"
                      style={{ width: `${importProgress.percent}%` }}
                    />
                  ) : (
                    <div className="h-full bg-primary/60 w-1/3 animate-pulse" />
                  )}
                </div>
              </div>
            );
          })()}

          {plan && (
            <div className="mt-5 border-t border-border pt-5">
              {plan.manifest?.system_version && (
                <p className="text-xs text-muted-foreground mb-2">
                  {t("backup.generatedByPrefix")}{" "}
                  <strong>{plan.manifest.system_version}</strong>
                  {plan.manifest.created_at
                    ? tf("backup.generatedOn", { date: fmtDate(plan.manifest.created_at) })
                    : ""}
                  .
                </p>
              )}
              {plan.manifest?.kind === "pentest" && (
                <p className="text-sm text-primary mb-2 flex items-start gap-2">
                  <Package className="h-4 w-4 mt-0.5 shrink-0" />
                  <span>
                    {t("backup.singleTestExport")}
                    {plan.manifest.pentest?.name ? `: ${plan.manifest.pentest.name}` : ""}
                    {plan.manifest.pentest?.company ? ` — ${plan.manifest.pentest.company}` : ""}.{" "}
                    {t("backup.singleTestCounts")}
                  </span>
                </p>
              )}
              {(plan.warnings || []).map((w, i) => (
                <p key={i} className="text-sm text-amber-600 dark:text-amber-400 mb-2 flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" /> {w}
                </p>
              ))}

              {blockers.map((b, i) => (
                <div
                  key={b.code || i}
                  className="mb-3 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-sm flex items-start gap-2"
                >
                  <ShieldAlert className="h-4 w-4 mt-0.5 text-red-600 dark:text-red-400 shrink-0" />
                  <span className="text-red-700 dark:text-red-300">
                    <strong>{t("backup.importBlocked")}</strong> {b.message}
                  </span>
                </div>
              ))}

              <h3 className="font-semibold text-sm mb-3">
                {t("backup.previewTitle")}
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-muted-foreground border-b border-border">
                      <th className="py-2 pr-4 font-medium">{t("backup.colRestore")}</th>
                      <th className="py-2 pr-4 font-medium">{t("backup.colSection")}</th>
                      <th className="py-2 pr-4 font-medium text-right">{t("backup.colNew")}</th>
                      <th className="py-2 pr-4 font-medium text-right">{t("backup.colUpdates")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(plan.available_sections || []).map((key) => {
                      const tot = sectionTotals.find((x) => x.section === key) || {
                        create: 0,
                        update: 0,
                      };
                      const sec = sections.find((s) => s.key === key);
                      const rows = reportBySection[key] || [];
                      return (
                        <React.Fragment key={key}>
                          {/* Section header: carries the restore checkbox and a
                              muted subtotal; the real per-entity counts are in
                              the rows below. */}
                          <tr className="border-b border-border/60 bg-muted/20">
                            <td className="py-2 pr-4">
                              <input
                                type="checkbox"
                                className="h-4 w-4 accent-primary"
                                checked={importSel.has(key)}
                                onChange={() => toggle(setImportSel, importSel, key)}
                              />
                            </td>
                            <td className="py-2 pr-4">
                              <span className="inline-flex items-center gap-2 font-semibold">
                                {labelOf[key] || key}
                                {sec?.sensitive && (
                                  <ShieldAlert className="h-3.5 w-3.5 text-amber-500" />
                                )}
                              </span>
                            </td>
                            <td className="py-2 pr-4 text-right tabular-nums text-muted-foreground">
                              {tot.create || 0}
                            </td>
                            <td className="py-2 pr-4 text-right tabular-nums text-muted-foreground">
                              {tot.update || 0}
                            </td>
                          </tr>
                          {/* One row per model, so a single exported test reads
                              as "Pentests: 1" plus its records, never "155". */}
                          {rows.map((r) => (
                            <tr key={`${key}:${r.model}`} className="border-b border-border/40">
                              <td className="py-1.5 pr-4" />
                              <td className="py-1.5 pr-4 pl-6 text-muted-foreground">
                                {t(MODEL_LABELS[r.model], r.model)}
                              </td>
                              <td className="py-1.5 pr-4 text-right tabular-nums text-emerald-600 dark:text-emerald-400">
                                {r.create || 0}
                              </td>
                              <td className="py-1.5 pr-4 text-right tabular-nums text-sky-600 dark:text-sky-400">
                                {r.update || 0}
                              </td>
                            </tr>
                          ))}
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {applySummary ? (
                <div className="mt-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-800 text-sm flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 mt-0.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>
                    {t("backup.restoreDonePrefix")} <strong>{applySummary.created}</strong>{" "}
                    {t("backup.createdWord")},{" "}
                    <strong>{applySummary.updated}</strong> {t("backup.updatedWord")}
                    {applySummary.skipped
                      ? tf("backup.skippedCount", { n: applySummary.skipped })
                      : ""}
                    .
                    {applySummary.media_restored
                      ? tf("backup.mediaRestored", { n: applySummary.media_restored })
                      : ""}
                    {applySummary.branding_restored
                      ? tf("backup.brandingRestored", { n: applySummary.branding_restored })
                      : ""}
                    {applySummary.secrets_restored ? t("backup.secretsRestored") : ""}
                  </span>
                </div>
              ) : (
                <Button
                  className="mt-4"
                  onClick={() => setShowConfirm(true)}
                  disabled={applying || importSel.size === 0 || blockers.length > 0}
                >
                  {applying ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : null}
                  {t("backup.restoreSelected")}
                </Button>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Restore confirmation modal (our own, never native) */}
      {showConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-card rounded-2xl shadow-xl w-full max-w-md mx-4 animate-fade-in border border-border">
            <div className="p-6">
              <div className="mx-auto w-12 h-12 rounded-full bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center mb-4">
                <AlertTriangle className="h-5 w-5 text-amber-600 dark:text-amber-400" />
              </div>
              <h2 className="text-lg font-semibold mb-2 text-center">{t("backup.confirmRestoreTitle")}</h2>
              <p className="text-sm text-muted-foreground mb-3 text-center">
                {t("backup.confirmRestoreText1")}{" "}
                <strong>{t("backup.overwritten")}</strong>{t("backup.confirmRestoreText2")}
              </p>
              <ul className="text-sm mb-5 list-disc pl-5 text-muted-foreground">
                {[...importSel].map((k) => (
                  <li key={k}>{labelOf[k] || k}</li>
                ))}
              </ul>
              <div className="flex justify-center gap-3">
                <Button variant="outline" onClick={() => setShowConfirm(false)}>
                  {t("common.cancel")}
                </Button>
                <Button variant="destructive" onClick={handleApply}>
                  {t("backup.restore")}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Delete archive confirmation modal */}
      {deleting && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-card rounded-2xl shadow-xl w-full max-w-sm mx-4 animate-fade-in border border-border">
            <div className="p-6 text-center">
              <div className="mx-auto w-12 h-12 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mb-4">
                <Trash2 className="h-5 w-5 text-red-600 dark:text-red-400" />
              </div>
              <h2 className="text-lg font-semibold mb-2">{t("backup.confirmDeleteTitle")}</h2>
              <p className="text-sm text-muted-foreground mb-5">
                {t("backup.confirmDeleteText1")} <strong>{deleting.filename}</strong>{" "}
                {t("backup.confirmDeleteText2")}
              </p>
              <div className="flex justify-center gap-3">
                <Button variant="outline" onClick={() => setDeleting(null)}>
                  {t("common.cancel")}
                </Button>
                <Button variant="destructive" onClick={handleDelete}>
                  {t("common.delete")}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
