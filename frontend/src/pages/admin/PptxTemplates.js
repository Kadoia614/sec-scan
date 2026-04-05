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
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

export default function PptxTemplates() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [deleteModal, setDeleteModal] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [form, setForm] = useState({
    name: "",
    description: "",
    file: null,
  });
  const [updatingFile, setUpdatingFile] = useState(false);
  const fileInputRef = React.useRef(null);

  const fetchTemplates = useCallback(async () => {
    try {
      const res = await api.get("/api/pptx-templates/");
      setTemplates(res.data);
    } catch {
      setError("Erro ao carregar templates.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTemplates();
  }, [fetchTemplates]);

  // Poll while any template is not yet parsed
  const pollingRef = useRef(null);
  useEffect(() => {
    const hasPending = templates.some(
      (t) => t.enabled && !t.parsed && t.parse_stage !== "error"
    );
    if (hasPending) {
      pollingRef.current = setInterval(async () => {
        try {
          const res = await api.get("/api/pptx-templates/");
          setTemplates(res.data);
          const stillPending = res.data.some(
            (t) => t.enabled && !t.parsed && t.parse_stage !== "error"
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
      setError("Nome e arquivo são obrigatórios.");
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
      setSuccess("Template enviado com sucesso! Os layouts estão sendo extraídos...");
      await fetchTemplates();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.file?.[0] ||
        "Erro ao enviar template."
      );
    } finally {
      setUploading(false);
    }
  };

  const handleReparse = async (templateId) => {
    setError("");
    try {
      await api.post(`/api/pptx-templates/${templateId}/reparse/`);
      setSuccess("Reprocessamento iniciado...");
      await fetchTemplates();
    } catch {
      setError("Erro ao reprocessar template.");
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
      setSuccess("Arquivo atualizado! Reprocessando layouts...");
      await fetchTemplates();
    } catch (err) {
      setError(
        err.response?.data?.detail || "Erro ao atualizar arquivo do template."
      );
    } finally {
      setUpdatingFile(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleDelete = async () => {
    if (!deleteModal) return;
    try {
      await api.delete(`/api/pptx-templates/${deleteModal}/`);
      setDeleteModal(null);
      setSuccess("Template excluído.");
      await fetchTemplates();
    } catch {
      setError("Erro ao excluir template.");
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  const activeTemplate = templates.find((t) => t.enabled);

  return (
    <div className="animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
            Templates PPTX
          </h1>
          <p className="text-sm text-muted-foreground">
            Gerencie o template PPTX para geração de relatórios em apresentação.
          </p>
        </div>
        <button
          onClick={() => setShowUpload(!showUpload)}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
        >
          <Upload className="h-4 w-4" />
          Enviar Novo Template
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
            <h2 className="text-lg font-semibold">Enviar Template PPTX</h2>
            <p className="text-sm text-muted-foreground">
              O template anterior será desativado automaticamente ao enviar um novo.
            </p>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1.5">Nome</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  placeholder="Nome do template"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">
                  Descrição (opcional)
                </label>
                <textarea
                  value={form.description}
                  onChange={(e) =>
                    setForm({ ...form, description: e.target.value })
                  }
                  rows={2}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring resize-none"
                  placeholder="Descrição do template"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">
                  Arquivo PPTX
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
                  Cancelar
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
                  {uploading ? "Enviando..." : "Enviar"}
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
                    Processado
                  </span>
                ) : activeTemplate.parse_stage === "error" ? (
                  <span className="flex items-center gap-1 text-sm text-red-500">
                    <AlertCircle className="h-4 w-4" />
                    Erro no processamento
                  </span>
                ) : !activeTemplate.parse_process_alive && activeTemplate.parse_pid > 0 ? (
                  <span className="flex items-center gap-1 text-sm text-red-500">
                    <AlertCircle className="h-4 w-4" />
                    Processo interrompido
                  </span>
                ) : (
                  <span className="flex items-center gap-1 text-sm text-yellow-500">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {activeTemplate.parse_stage === "layouts" && activeTemplate.parse_total_layouts > 0
                      ? `Extraindo layouts... ${activeTemplate.parse_current_layout}/${activeTemplate.parse_total_layouts}`
                      : activeTemplate.parse_stage === "thumbnails" && activeTemplate.parse_total_layouts > 0
                        ? `Gerando thumbnails... ${activeTemplate.parse_current_layout}/${activeTemplate.parse_total_layouts}`
                        : "Processando..."}
                  </span>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
              <div className="text-sm">
                <span className="text-muted-foreground">Enviado por: </span>
                <span className="font-medium">
                  {activeTemplate.uploaded_by_name || "-"}
                </span>
              </div>
              <div className="text-sm">
                <span className="text-muted-foreground">Data: </span>
                <span className="font-medium">
                  {new Date(activeTemplate.created).toLocaleDateString("pt-BR", {
                    day: "2-digit",
                    month: "2-digit",
                    year: "numeric",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              </div>
              <div className="text-sm">
                <span className="text-muted-foreground">Dimensões: </span>
                <span className="font-medium">
                  {activeTemplate.slide_width && activeTemplate.slide_height
                    ? `${Math.round(activeTemplate.slide_width / 914400)}" x ${Math.round(activeTemplate.slide_height / 914400)}"`
                    : "-"}
                </span>
              </div>
            </div>

            {activeTemplate.parse_error && (
              <div className="mb-4 p-3 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm">
                <p className="font-medium mb-1">Erro no processamento:</p>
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
                  Configurar Layouts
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
                {updatingFile ? "Enviando..." : "Atualizar Arquivo"}
              </button>
              {(activeTemplate.parse_stage === "error" || (!activeTemplate.parse_process_alive && activeTemplate.parse_pid > 0)) && (
                <button
                  onClick={() => handleReparse(activeTemplate.id)}
                  className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium bg-yellow-500 text-black hover:bg-yellow-400 transition-colors"
                >
                  <RefreshCw className="h-4 w-4" />
                  Reprocessar
                </button>
              )}
              <button
                onClick={() => setDeleteModal(activeTemplate.id)}
                className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors"
              >
                <Trash2 className="h-4 w-4" />
                Excluir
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
                Nenhum template PPTX ativo. Envie um template para começar.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Delete Modal */}
      {deleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-background border border-border rounded-lg p-6 max-w-sm w-full mx-4 shadow-xl">
            <h3 className="text-lg font-semibold mb-2">Confirmar exclusão</h3>
            <p className="text-sm text-muted-foreground mb-6">
              Tem certeza que deseja excluir este template? Esta ação não pode ser desfeita.
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setDeleteModal(null)}
                className="px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
              >
                Cancelar
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 rounded-md text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 transition-colors"
              >
                Excluir
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
