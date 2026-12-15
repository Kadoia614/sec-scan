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
} from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

function SectionRow({ section, checked, onToggle }) {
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
              <ShieldAlert className="h-3 w-3" /> Sensível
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

export default function Backup() {
  const { user } = useAuth();
  const [sections, setSections] = useState([]);
  const labelOf = useMemo(() => {
    const m = {};
    sections.forEach((s) => (m[s.key] = s.label));
    return m;
  }, [sections]);

  // Export state
  const [exportSel, setExportSel] = useState(() => new Set());
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  // Import state
  const [importFile, setImportFile] = useState(null);
  const [planning, setPlanning] = useState(false);
  const [plan, setPlan] = useState(null);
  const [importSel, setImportSel] = useState(() => new Set());
  const [applying, setApplying] = useState(false);
  const [applySummary, setApplySummary] = useState(null);
  const [importError, setImportError] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);

  const fetchSections = useCallback(async () => {
    try {
      const res = await api.get("/api/backup/sections/");
      const list = res.data?.sections || [];
      setSections(list);
      setExportSel(new Set(list.map((s) => s.key)));
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    if (user?.is_admin) fetchSections();
  }, [fetchSections, user]);

  // Aggregate the plan report per section. (Declared before any early return
  // so hooks run in a stable order.)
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

  if (!user?.is_admin) return <Navigate to="/dashboard" replace />;

  const toggle = (setFn, set, key) => {
    const next = new Set(set);
    next.has(key) ? next.delete(key) : next.add(key);
    setFn(next);
  };

  const handleExport = async () => {
    setExporting(true);
    setExportError("");
    try {
      const res = await api.post(
        "/api/backup/export/",
        { sections: [...exportSel] },
        { responseType: "blob" },
      );
      const cd = res.headers["content-disposition"] || "";
      const m = /filename="?([^"]+)"?/.exec(cd);
      const fname = m ? m[1] : "secmatrix-backup.tar.gz";
      const url = URL.createObjectURL(new Blob([res.data], { type: "application/gzip" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    } catch (e) {
      setExportError("Falha ao gerar o backup.");
    } finally {
      setExporting(false);
    }
  };

  const resetImport = () => {
    setPlan(null);
    setApplySummary(null);
    setImportError("");
    setImportSel(new Set());
  };

  const handleFile = (e) => {
    const f = e.target.files?.[0] || null;
    setImportFile(f);
    resetImport();
  };

  const handlePlan = async () => {
    if (!importFile) return;
    setPlanning(true);
    resetImport();
    try {
      const fd = new FormData();
      fd.append("file", importFile);
      const res = await api.post("/api/backup/import/plan/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setPlan(res.data);
      setImportSel(new Set(res.data.available_sections || []));
    } catch (e) {
      setImportError(
        e?.response?.data?.detail || "Arquivo de backup inválido ou corrompido.",
      );
    } finally {
      setPlanning(false);
    }
  };

  const handleApply = async () => {
    setShowConfirm(false);
    setApplying(true);
    setImportError("");
    try {
      const res = await api.post("/api/backup/import/apply/", {
        token: plan.token,
        sections: [...importSel],
      });
      setApplySummary(res.data);
    } catch (e) {
      setImportError(
        e?.response?.data?.detail || "Falha ao aplicar o backup.",
      );
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="mb-6">
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight flex items-center gap-2">
          <Database className="h-6 w-6" /> Backup e Restauração
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Exporte e restaure todo o sistema (usuários, configurações, temas,
          templates, empresas, testes e frameworks) em um único arquivo .tar.gz.
          Na importação, itens iguais são atualizados e os vínculos de frameworks
          são reconciliados pelo nome entre origem e destino.
        </p>
      </div>

      {/* EXPORT */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Download className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Exportar</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            Selecione o que incluir no backup.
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
          {exportError && (
            <p className="text-sm text-red-500 mt-3">{exportError}</p>
          )}
          <div className="flex items-center gap-3 mt-4">
            <Button onClick={handleExport} disabled={exporting || exportSel.size === 0}>
              {exporting ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Download className="h-4 w-4 mr-2" />
              )}
              Exportar backup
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
              {exportSel.size === sections.length ? "Limpar seleção" : "Selecionar tudo"}
            </button>
          </div>
        </CardContent>
      </Card>

      {/* IMPORT */}
      <Card>
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Upload className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Importar / Restaurar</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            Envie um arquivo de backup. Será mostrada uma prévia dos conflitos
            antes de aplicar qualquer alteração.
          </p>

          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <input
              type="file"
              accept=".tar.gz,.gz,application/gzip"
              onChange={handleFile}
              className="block text-sm text-muted-foreground file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-muted file:text-foreground hover:file:bg-muted/70 cursor-pointer"
            />
            <Button
              variant="outline"
              onClick={handlePlan}
              disabled={!importFile || planning}
            >
              {planning ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : null}
              Analisar
            </Button>
          </div>

          {importError && (
            <p className="text-sm text-red-500 mt-3">{importError}</p>
          )}

          {plan && (
            <div className="mt-5 border-t border-border pt-5">
              {(plan.warnings || []).map((w, i) => (
                <p key={i} className="text-sm text-amber-600 dark:text-amber-400 mb-2 flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" /> {w}
                </p>
              ))}

              <h3 className="font-semibold text-sm mb-3">
                Prévia — selecione as seções a restaurar
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-muted-foreground border-b border-border">
                      <th className="py-2 pr-4 font-medium">Restaurar</th>
                      <th className="py-2 pr-4 font-medium">Seção</th>
                      <th className="py-2 pr-4 font-medium text-right">Novos</th>
                      <th className="py-2 pr-4 font-medium text-right">Atualizações</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(plan.available_sections || []).map((key) => {
                      const t = sectionTotals.find((x) => x.section === key) || {
                        create: 0,
                        update: 0,
                      };
                      const sec = sections.find((s) => s.key === key);
                      return (
                        <tr key={key} className="border-b border-border/60">
                          <td className="py-2 pr-4">
                            <input
                              type="checkbox"
                              className="h-4 w-4 accent-primary"
                              checked={importSel.has(key)}
                              onChange={() => toggle(setImportSel, importSel, key)}
                            />
                          </td>
                          <td className="py-2 pr-4">
                            <span className="inline-flex items-center gap-2">
                              {labelOf[key] || key}
                              {sec?.sensitive && (
                                <ShieldAlert className="h-3.5 w-3.5 text-amber-500" />
                              )}
                            </span>
                          </td>
                          <td className="py-2 pr-4 text-right tabular-nums text-emerald-600 dark:text-emerald-400">
                            {t.create || 0}
                          </td>
                          <td className="py-2 pr-4 text-right tabular-nums text-sky-600 dark:text-sky-400">
                            {t.update || 0}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {applySummary ? (
                <div className="mt-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-800 text-sm flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 mt-0.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>
                    Restauração concluída: <strong>{applySummary.created}</strong> criados,{" "}
                    <strong>{applySummary.updated}</strong> atualizados
                    {applySummary.skipped ? `, ${applySummary.skipped} ignorados` : ""}.
                    {applySummary.media_restored
                      ? ` ${applySummary.media_restored} arquivo(s) de mídia.`
                      : ""}
                    {applySummary.secrets_restored ? " Segredos (.env) atualizados." : ""}
                  </span>
                </div>
              ) : (
                <Button
                  className="mt-4"
                  onClick={() => setShowConfirm(true)}
                  disabled={applying || importSel.size === 0}
                >
                  {applying ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : null}
                  Restaurar selecionados
                </Button>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Confirmation modal (our own, never a native dialog) */}
      {showConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-card rounded-2xl shadow-xl w-full max-w-md mx-4 animate-fade-in border border-border">
            <div className="p-6">
              <div className="mx-auto w-12 h-12 rounded-full bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center mb-4">
                <AlertTriangle className="h-5 w-5 text-amber-600 dark:text-amber-400" />
              </div>
              <h2 className="text-lg font-semibold mb-2 text-center">Restaurar backup?</h2>
              <p className="text-sm text-muted-foreground mb-3 text-center">
                Itens existentes com o mesmo identificador serão{" "}
                <strong>sobrescritos</strong>. Esta ação não pode ser desfeita.
                Faça um backup atual antes de prosseguir.
              </p>
              <ul className="text-sm mb-5 list-disc pl-5 text-muted-foreground">
                {[...importSel].map((k) => (
                  <li key={k}>{labelOf[k] || k}</li>
                ))}
              </ul>
              <div className="flex justify-center gap-3">
                <Button variant="outline" onClick={() => setShowConfirm(false)}>
                  Cancelar
                </Button>
                <Button variant="destructive" onClick={handleApply}>
                  Restaurar
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
