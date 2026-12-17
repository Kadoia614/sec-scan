import React, { useState, useEffect, useCallback, useRef } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import {
  Upload,
  FileSliders,
  Trash2,
  Settings,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Clock,
  RefreshCw,
  Download,
  Power,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

export default function PptxTemplates() {
  const { t, tf, fmtDateTime } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [deleteModal, setDeleteModal] = useState(null);
  const [reactivateModal, setReactivateModal] = useState(null);
  const [reactivating, setReactivating] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [form, setForm] = useState({
    name: "",
    description: "",
    file: null,
  });
  const [updatingFile, setUpdatingFile] = useState(false);
  const [downloadingId, setDownloadingId] = useState(null);
  const fileInputRef = React.useRef(null);

  const fetchTemplates = useCallback(async () => {
    try {
      const res = await api.get("/api/pptx-templates/");
      setTemplates(res.data);
    } catch {
      setError(t("pptx.loadTemplatesError"));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    fetchTemplates();
  }, [fetchTemplates]);

  // Poll while any template is not yet parsed
  const pollingRef = useRef(null);
  useEffect(() => {
    const hasPending = templates.some(
      (tpl) => tpl.enabled && !tpl.parsed && tpl.parse_stage !== "error"
    );
    if (hasPending) {
      pollingRef.current = setInterval(async () => {
        try {
          const res = await api.get("/api/pptx-templates/");
          setTemplates(res.data);
          const stillPending = res.data.some(
            (tpl) => tpl.enabled && !tpl.parsed && tpl.parse_stage !== "error"
          );
          if (!stillPending && pollingRef.current) {
            clearInterval(pollingRef.current);
            pollingRef.current = null;
          }
        } catch {
          // ignore polling errors
        }
      }, 3000);
    }
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
        pollingRef.current = null;
      }
    };
  }, [templates]);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleUpload = async () => {
    if (!form.file || !form.name.trim()) {
      setError(t("pptx.nameFileRequired"));
      return;
    }
    setUploading(true);
    setError("");
    setSuccess("");
    try {
      const formData = new FormData();
      formData.append("name", form.name);
      formData.append("description", form.description);
      formData.append("file", form.file);

      await api.post("/api/pptx-templates/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setShowUpload(false);
      setForm({ name: "", description: "", file: null });
      setSuccess(t("pptx.uploadSuccess"));
      await fetchTemplates();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.file?.[0] ||
        t("pptx.uploadError")
      );
    } finally {
      setUploading(false);
    }
  };

  const handleReparse = async (templateId) => {
    setError("");
    try {
      await api.post(`/api/pptx-templates/${templateId}/reparse/`);
      setSuccess(t("pptx.reparseStarted"));
      await fetchTemplates();
    } catch {
      setError(t("pptx.reparseError"));
    }
  };

  const handleUpdateFile = async (templateId, file) => {
    if (!file) return;
    setUpdatingFile(true);
    setError("");
    setSuccess("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      await api.post(`/api/pptx-templates/${templateId}/upload-file/`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setSuccess(t("pptx.fileUpdated"));
      await fetchTemplates();
    } catch (err) {
      setError(
        err.response?.data?.detail || t("pptx.updateFileError")
      );
    } finally {
      setUpdatingFile(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleDownload = async (template) => {
    setDownloadingId(template.id);
    setError("");
    try {
      const res = await api.get(
        `/api/pptx-templates/${template.id}/download/`,
        { responseType: "blob" }
      );
      const contentDisposition = res.headers["content-disposition"];
      let filename = `${(template.name || "template").replace(/[^\w\-. ]/g, "_")}.pptx`;
      if (contentDisposition) {
        const match = contentDisposition.match(/filename="?(.+?)"?$/);
        if (match) filename = match[1];
      }
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setError(t("pptx.downloadError"));
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async () => {
    if (!deleteModal) return;
    try {
      await api.delete(`/api/pptx-templates/${deleteModal}/`);
      setDeleteModal(null);
      setSuccess(t("pptx.deleted"));
      await fetchTemplates();
    } catch {
      setError(t("pptx.deleteError"));
    }
  };

  const handleReactivate = async () => {
    if (!reactivateModal) return;
    setReactivating(true);
    setError("");
    setSuccess("");
    try {
      await api.post(`/api/pptx-templates/${reactivateModal}/reactivate/`);
      setReactivateModal(null);
      setSuccess(t("pptx.reactivated"));
      await fetchTemplates();
    } catch {
      setError(t("pptx.reactivateError"));
    } finally {
      setReactivating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  const activeTemplate = templates.find((tpl) => tpl.enabled);
  const disabledTemplates = templates.filter((tpl) => !tpl.enabled);

  return (
    <div className="animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
            {t("pptx.title")}
          </h1>
          <p className="text-sm text-muted-foreground">
            {t("pptx.subtitle")}
          </p>
        </div>
        <button
          onClick={() => setShowUpload(!showUpload)}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
        >
          <Upload className="h-4 w-4" />
          {t("pptx.uploadNew")}
        </button>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-center gap-2">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          {error}
        </div>
      )}

      {success && (
        <div className="mb-4 p-3 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-sm flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 flex-shrink-0" />
          {success}
        </div>
      )}

      {/* Upload Form */}
      {showUpload && (
        <Card className="mb-6">
          <CardHeader>
            <h2 className="text-lg font-semibold">{t("pptx.uploadHeading")}</h2>
            <p className="text-sm text-muted-foreground">
              {t("pptx.uploadHelp")}
            </p>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1.5">{t("common.name")}</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  placeholder={t("pptx.namePlaceholder")}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">
                  {t("pptx.descriptionOptional")}
                </label>
                <textarea
                  value={form.description}
                  onChange={(e) =>
                    setForm({ ...form, description: e.target.value })
                  }
                  rows={2}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring resize-none"
                  placeholder={t("pptx.descriptionPlaceholder")}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">
                  {t("pptx.fileLabel")}
                </label>
                <input
                  type="file"
                  accept=".pptx"
                  onChange={(e) =>
                    setForm({ ...form, file: e.target.files[0] || null })
                  }
                  className="w-full text-sm file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-primary file:text-primary-foreground hover:file:bg-primary/90"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  onClick={() => setShowUpload(false)}
                  className="px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
                >
                  {t("common.cancel")}
                </button>
                <button
                  onClick={handleUpload}
                  disabled={uploading}
                  className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
                >
                  {uploading ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Upload className="h-4 w-4" />
                  )}
                  {uploading ? t("pptx.uploading") : t("pptx.upload")}
                </button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Active Template */}
      {activeTemplate ? (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <FileSliders className="h-5 w-5 text-primary" />
                <div>
                  <h2 className="text-lg font-semibold">{activeTemplate.name}</h2>
                  {activeTemplate.description && (
                    <p className="text-sm text-muted-foreground mt-0.5">
                      {activeTemplate.description}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2">
                {activeTemplate.parsed ? (
                  <span className="flex items-center gap-1 text-sm text-emerald-500">
                    <CheckCircle2 className="h-4 w-4" />
                    {t("pptx.processed")}
                  </span>
                ) : activeTemplate.parse_stage === "error" ? (
                  <span className="flex items-center gap-1 text-sm text-red-500">
                    <AlertCircle className="h-4 w-4" />
                    {t("pptx.processingError")}
                  </span>
                ) : !activeTemplate.parse_process_alive && activeTemplate.parse_pid > 0 ? (
                  <span className="flex items-center gap-1 text-sm text-red-500">
                    <AlertCircle className="h-4 w-4" />
                    {t("pptx.processInterrupted")}
                  </span>
                ) : (
                  <span className="flex items-center gap-1 text-sm text-yellow-500">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {activeTemplate.parse_stage === "layouts" && activeTemplate.parse_total_layouts > 0
                      ? tf("pptx.extractingLayouts", { current: activeTemplate.parse_current_layout, total: activeTemplate.parse_total_layouts })
                      : activeTemplate.parse_stage === "thumbnails" && activeTemplate.parse_total_layouts > 0
                        ? tf("pptx.generatingThumbnails", { current: activeTemplate.parse_current_layout, total: activeTemplate.parse_total_layouts })
                        : t("pptx.processing")}
                  </span>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
              <div className="text-sm">
                <span className="text-muted-foreground">{t("pptx.uploadedBy")}</span>
                <span className="font-medium">
                  {activeTemplate.uploaded_by_name || "-"}
                </span>
              </div>
              <div className="text-sm">
                <span className="text-muted-foreground">{t("pptx.date")}</span>
                <span className="font-medium">
                  {fmtDateTime(activeTemplate.created)}
                </span>
              </div>
              <div className="text-sm">
                <span className="text-muted-foreground">{t("pptx.dimensions")}</span>
                <span className="font-medium">
                  {activeTemplate.slide_width && activeTemplate.slide_height
                    ? `${Math.round(activeTemplate.slide_width / 914400)}" x ${Math.round(activeTemplate.slide_height / 914400)}"`
                    : "-"}
                </span>
              </div>
            </div>

            {activeTemplate.parse_error && (
              <div className="mb-4 p-3 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm">
                <p className="font-medium mb-1">{t("pptx.processingErrorLabel")}</p>
                <p className="text-xs font-mono opacity-80">{activeTemplate.parse_error}</p>
              </div>
            )}

            <div className="flex gap-2 flex-wrap">
              {activeTemplate.parsed && (
                <button
                  onClick={() =>
                    navigate(`/admin/pptx-templates/${activeTemplate.id}`)
                  }
                  className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
                >
                  <Settings className="h-4 w-4" />
                  {t("pptx.configureLayouts")}
                </button>
              )}
              {/* Update file */}
              <input
                ref={fileInputRef}
                type="file"
                accept=".pptx"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files[0];
                  if (file) handleUpdateFile(activeTemplate.id, file);
                }}
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={updatingFile}
                className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors disabled:opacity-50"
              >
                {updatingFile ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4" />
                )}
                {updatingFile ? t("pptx.uploading") : t("pptx.updateFile")}
              </button>
              {(activeTemplate.parse_stage === "error" || (!activeTemplate.parse_process_alive && activeTemplate.parse_pid > 0)) && (
                <button
                  onClick={() => handleReparse(activeTemplate.id)}
                  className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium bg-yellow-500 text-black hover:bg-yellow-400 transition-colors"
                >
                  <RefreshCw className="h-4 w-4" />
                  {t("pptx.reparse")}
                </button>
              )}
              <button
                onClick={() => handleDownload(activeTemplate)}
                disabled={downloadingId === activeTemplate.id}
                className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors disabled:opacity-50"
              >
                {downloadingId === activeTemplate.id ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Download className="h-4 w-4" />
                )}
                {t("pptx.download")}
              </button>
              <button
                onClick={() => setDeleteModal(activeTemplate.id)}
                className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors"
              >
                <Trash2 className="h-4 w-4" />
                {t("common.delete")}
              </button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center">
              <FileSliders className="h-10 w-10 text-muted-foreground/30 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground">
                {t("pptx.noActive")}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Disabled templates */}
      {disabledTemplates.length > 0 && (
        <div className="mt-8">
          <div className="mb-3">
            <h2 className="text-lg font-semibold">{t("pptx.disabledHeading")}</h2>
            <p className="text-sm text-muted-foreground">
              {t("pptx.disabledSubtitle")}
            </p>
          </div>
          <div className="space-y-3">
            {disabledTemplates.map((tpl) => (
              <Card key={tpl.id}>
                <CardContent className="py-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <FileSliders className="h-5 w-5 text-muted-foreground flex-shrink-0" />
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <h3 className="font-medium truncate">{tpl.name}</h3>
                          <span className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground border border-border flex-shrink-0">
                            {t("pptx.inactiveBadge")}
                          </span>
                        </div>
                        {tpl.description && (
                          <p className="text-sm text-muted-foreground truncate">
                            {tpl.description}
                          </p>
                        )}
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {t("pptx.uploadedBy")}
                          {tpl.uploaded_by_name || "-"} · {fmtDateTime(tpl.created)}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <button
                        onClick={() => setReactivateModal(tpl.id)}
                        className="flex items-center gap-2 px-3 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
                      >
                        <Power className="h-4 w-4" />
                        {t("pptx.reactivate")}
                      </button>
                      <button
                        onClick={() => handleDownload(tpl)}
                        disabled={downloadingId === tpl.id}
                        title={t("pptx.download")}
                        className="flex items-center justify-center px-3 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors disabled:opacity-50"
                      >
                        {downloadingId === tpl.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Download className="h-4 w-4" />
                        )}
                      </button>
                      <button
                        onClick={() => setDeleteModal(tpl.id)}
                        title={t("common.delete")}
                        className="flex items-center justify-center px-3 py-2 rounded-md text-sm font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Reactivate Modal */}
      {reactivateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-background border border-border rounded-lg p-6 max-w-sm w-full mx-4 shadow-xl">
            <h3 className="text-lg font-semibold mb-2">
              {t("pptx.reactivateConfirmTitle")}
            </h3>
            <p className="text-sm text-muted-foreground mb-6">
              {t("pptx.reactivateConfirmText")}
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setReactivateModal(null)}
                className="px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
              >
                {t("common.cancel")}
              </button>
              <button
                onClick={handleReactivate}
                disabled={reactivating}
                className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors disabled:opacity-50"
              >
                {reactivating ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Power className="h-4 w-4" />
                )}
                {t("pptx.reactivate")}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Modal */}
      {deleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-background border border-border rounded-lg p-6 max-w-sm w-full mx-4 shadow-xl">
            <h3 className="text-lg font-semibold mb-2">{t("pptx.confirmDeleteTitle")}</h3>
            <p className="text-sm text-muted-foreground mb-6">
              {t("pptx.confirmDeleteText")}
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setDeleteModal(null)}
                className="px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
              >
                {t("common.cancel")}
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 rounded-md text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 transition-colors"
              >
                {t("common.delete")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
