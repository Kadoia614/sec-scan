import React, { useState, useEffect, useCallback } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Shield, X, Plus, Swords, Pencil, Trash2, Layers, Eye, Image as ImageIcon, Upload } from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import api from "lib/api";

const formatCnpj = (value) => {
  const digits = value.replace(/\D/g, "").slice(0, 14);
  return digits
    .replace(/^(\d{2})(\d)/, "$1.$2")
    .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1/$2")
    .replace(/(\d{4})(\d)/, "$1-$2");
};

const validateCnpj = (value) => {
  const digits = value.replace(/\D/g, "");
  if (digits.length !== 14) return false;
  if (/^(\d)\1{13}$/.test(digits)) return false;

  const weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
  const weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

  let total = 0;
  for (let i = 0; i < 12; i++) total += parseInt(digits[i]) * weights1[i];
  let rem = total % 11;
  if (parseInt(digits[12]) !== (rem < 2 ? 0 : 11 - rem)) return false;

  total = 0;
  for (let i = 0; i < 13; i++) total += parseInt(digits[i]) * weights2[i];
  rem = total % 11;
  if (parseInt(digits[13]) !== (rem < 2 ? 0 : 11 - rem)) return false;

  return true;
};

function Toggle({ checked, onChange, label, description }) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-border p-4">
      <div className="space-y-0.5">
        <Label>{label}</Label>
        {description && (
          <p className="text-xs text-muted-foreground">{description}</p>
        )}
      </div>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
          checked ? "bg-emerald-500" : "bg-muted"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

export default function CompanyForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const isEditing = !!id;

  const [activeTab, setActiveTab] = useState("dados");
  const [name, setName] = useState("");
  const [cnpj, setCnpj] = useState("");
  const [reportLanguage, setReportLanguage] = useState("pt-br");
  const [reportTheme, setReportTheme] = useState("");
  const [themeOptions, setThemeOptions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(isEditing);
  const [error, setError] = useState("");

  // Password policy state
  const [policy, setPolicy] = useState({
    min_length: 8,
    require_uppercase: true,
    require_lowercase: true,
    require_special_char: true,
    blacklist_words: "",
  });
  const [policyLoading, setPolicyLoading] = useState(false);
  const [policySaving, setPolicySaving] = useState(false);
  const [policyMsg, setPolicyMsg] = useState("");
  const [newWord, setNewWord] = useState("");

  // Pentests state
  const [pentests, setPentests] = useState([]);
  const [pentestsLoading, setPentestsLoading] = useState(false);

  // White-label state
  const [whiteLabel, setWhiteLabel] = useState({
    white_label_enabled: false,
    report_company_name: "",
    has_logo: false,
    report_logo_width: 0,
    report_logo_height: 0,
  });
  const [logoPreview, setLogoPreview] = useState(null);
  const [wlLoading, setWlLoading] = useState(false);
  const [wlSaving, setWlSaving] = useState(false);
  const [wlUploading, setWlUploading] = useState(false);
  const [wlMsg, setWlMsg] = useState("");
  const [wlError, setWlError] = useState("");

  // Pentest merge/delete state
  const [deletePentest, setDeletePentest] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [mergePentest, setMergePentest] = useState(null);
  const [mergeSourceId, setMergeSourceId] = useState("");
  const [mergeLoading, setMergeLoading] = useState(false);
  const [allPentests, setAllPentests] = useState([]);

  useEffect(() => {
    if (isEditing) {
      Promise.all([
        api.get(`/api/companies/${id}/`),
        api.get(`/api/companies/${id}/password-policy/`),
      ])
        .then(([companyRes, policyRes]) => {
          setName(companyRes.data.name);
          setCnpj(companyRes.data.cnpj || "");
          setReportLanguage(companyRes.data.report_language || "pt-br");
          setReportTheme(companyRes.data.report_theme || "");
          setPolicy(policyRes.data);
        })
        .catch(() => {
          setError("Erro ao carregar empresa.");
        })
        .finally(() => setFetching(false));
    }
  }, [id, isEditing]);

  useEffect(() => {
    api
      .get("/api/report-themes/")
      .then((res) => setThemeOptions(res.data || []))
      .catch(() => setThemeOptions([]));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (cnpj && !validateCnpj(cnpj)) {
      setError("CNPJ inválido.");
      return;
    }

    setLoading(true);

    try {
      const data = {
        name,
        cnpj: cnpj || null,
        report_language: reportLanguage,
        report_theme: reportTheme || null,
      };
      if (isEditing) {
        await api.put(`/api/companies/${id}/`, data);
      } else {
        await api.post("/api/companies/", data);
      }
      navigate("/admin/companies");
    } catch (err) {
      const detail = err.response?.data;
      if (typeof detail === "object") {
        const messages = Object.values(detail).flat().join(" ");
        setError(messages);
      } else {
        setError("Erro ao salvar empresa.");
      }
    } finally {
      setLoading(false);
    }
  };

  const getBlacklistWords = () => {
    const words = policy.blacklist_words || "";
    return words
      .split(",")
      .map((w) => w.trim())
      .filter((w) => w);
  };

  const addWord = () => {
    if (!newWord.trim()) return;
    const current = getBlacklistWords();
    const word = newWord.trim().toLowerCase();
    if (current.includes(word)) {
      setNewWord("");
      return;
    }
    setPolicy({
      ...policy,
      blacklist_words: [...current, word].join(","),
    });
    setNewWord("");
  };

  const removeWord = (wordToRemove) => {
    const current = getBlacklistWords();
    setPolicy({
      ...policy,
      blacklist_words: current.filter((w) => w !== wordToRemove).join(","),
    });
  };

  useEffect(() => {
    if (isEditing && activeTab === "pentests") {
      setPentestsLoading(true);
      api
        .get("/api/pentests/", { params: { company: id } })
        .then((res) => {
          setPentests(res.data);
        })
        .catch(() => {})
        .finally(() => setPentestsLoading(false));
    }
  }, [activeTab, id, isEditing]);

  // The logo is served by an authenticated endpoint, so it is fetched as a
  // blob and shown through an object URL instead of a plain media src.
  const loadLogoPreview = useCallback(async () => {
    try {
      const res = await api.get(`/api/companies/${id}/white-label/logo/`, {
        responseType: "blob",
      });
      setLogoPreview((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return URL.createObjectURL(res.data);
      });
    } catch {
      setLogoPreview((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
    }
  }, [id]);

  const clearLogoPreview = useCallback(() => {
    setLogoPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
  }, []);

  useEffect(() => {
    if (isEditing && activeTab === "white_label") {
      setWlLoading(true);
      api
        .get(`/api/companies/${id}/white-label/`)
        .then((res) => {
          setWhiteLabel(res.data);
          if (res.data.has_logo) loadLogoPreview();
        })
        .catch(() => setWlError("Erro ao carregar configuração de white-label."))
        .finally(() => setWlLoading(false));
    }
  }, [activeTab, id, isEditing, loadLogoPreview]);

  // Release the object URL when leaving the page
  useEffect(() => clearLogoPreview, [clearLogoPreview]);

  const wlApiError = (err, fallback) => {
    const data = err.response?.data;
    if (typeof data?.detail === "string") return data.detail;
    if (data && typeof data === "object") {
      const messages = Object.values(data).flat().join(" ");
      if (messages) return messages;
    }
    return fallback;
  };

  const handleUploadLogo = async (file) => {
    if (!file) return;

    setWlUploading(true);
    setWlError("");
    setWlMsg("");
    try {
      const formData = new FormData();
      formData.append("logo", file);
      const res = await api.post(
        `/api/companies/${id}/white-label/logo/`,
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      setWhiteLabel(res.data);
      await loadLogoPreview();
      setWlMsg("Logo enviada e ajustada com sucesso.");
      setTimeout(() => setWlMsg(""), 3000);
    } catch (err) {
      setWlError(wlApiError(err, "Erro ao enviar a logo."));
    } finally {
      setWlUploading(false);
    }
  };

  const handleRemoveLogo = async () => {
    setWlUploading(true);
    setWlError("");
    setWlMsg("");
    try {
      const res = await api.delete(`/api/companies/${id}/white-label/logo/`);
      setWhiteLabel(res.data);
      clearLogoPreview();
    } catch (err) {
      setWlError(wlApiError(err, "Erro ao remover a logo."));
    } finally {
      setWlUploading(false);
    }
  };

  const handleSaveWhiteLabel = async () => {
    setWlSaving(true);
    setWlError("");
    setWlMsg("");
    try {
      const res = await api.put(`/api/companies/${id}/white-label/`, {
        white_label_enabled: whiteLabel.white_label_enabled,
        report_company_name: whiteLabel.report_company_name,
      });
      setWhiteLabel(res.data);
      setWlMsg("Configuração de white-label salva com sucesso.");
      setTimeout(() => setWlMsg(""), 3000);
    } catch (err) {
      setWlError(wlApiError(err, "Erro ao salvar configuração de white-label."));
    } finally {
      setWlSaving(false);
    }
  };

  const handleSavePolicy = async () => {
    setPolicySaving(true);
    setPolicyMsg("");
    try {
      const res = await api.put(`/api/companies/${id}/password-policy/`, {
        min_length: policy.min_length,
        require_uppercase: policy.require_uppercase,
        require_lowercase: policy.require_lowercase,
        require_special_char: policy.require_special_char,
        blacklist_words: policy.blacklist_words,
      });
      setPolicy(res.data);
      setPolicyMsg("Política de senha salva com sucesso.");
      setTimeout(() => setPolicyMsg(""), 3000);
    } catch {
      setPolicyMsg("Erro ao salvar política de senha.");
    } finally {
      setPolicySaving(false);
    }
  };

  if (fetching) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  const tabs = [{ id: "dados", label: "Dados" }];
  if (isEditing) {
    tabs.push({ id: "pentests", label: "Testes" });
    tabs.push({ id: "white_label", label: "White-Label" });
    tabs.push({ id: "password_policy", label: "Política de Senha" });
  }

  return (
    <div className="animate-fade-in">
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-4 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        Voltar
      </button>

      <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
        {isEditing ? "Editar Empresa" : "Nova Empresa"}
      </h1>
      <p className="text-sm text-muted-foreground mb-6">
        {isEditing
          ? "Altere os dados e configurações da empresa."
          : "Preencha os dados para cadastrar uma nova empresa."}
      </p>

      {/* Tabs */}
      {tabs.length > 1 && (
        <div className="flex gap-1 mb-6 border-b border-border">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ${
                activeTab === tab.id
                  ? "border-primary text-foreground"
                  : "border-transparent text-muted-foreground hover:text-foreground"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      )}

      {/* Tab: Dados */}
      {activeTab === "dados" && (
        <Card>
          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="company-name">Nome</Label>
                  <Input
                    id="company-name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Nome da empresa"
                    required
                    autoFocus
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-cnpj">CNPJ</Label>
                  <Input
                    id="company-cnpj"
                    value={cnpj}
                    onChange={(e) => setCnpj(formatCnpj(e.target.value))}
                    placeholder="00.000.000/0000-00"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-report-language">Idioma do relatório</Label>
                  <select
                    id="company-report-language"
                    value={reportLanguage}
                    onChange={(e) => setReportLanguage(e.target.value)}
                    className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    <option value="pt-br">Português (Brasil)</option>
                    <option value="en">English</option>
                  </select>
                  <p className="text-xs text-muted-foreground">
                    Idioma dos textos fixos do relatório e da geração de textos por IA.
                  </p>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-report-theme">Tema do relatório (PDF)</Label>
                  <select
                    id="company-report-theme"
                    value={reportTheme}
                    onChange={(e) => setReportTheme(e.target.value)}
                    className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    <option value="">Tema padrão do sistema</option>
                    {themeOptions.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                        {t.is_default ? " (padrão)" : ""}
                      </option>
                    ))}
                  </select>
                  <p className="text-xs text-muted-foreground">
                    Aparência (cores, capa, cabeçalho) do PDF. Em branco usa o
                    tema padrão do sistema.
                  </p>
                </div>
              </div>
              {error && <p className="text-sm text-red-500">{error}</p>}
              <div className="flex justify-end gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => navigate("/admin/companies")}
                >
                  Cancelar
                </Button>
                <Button type="submit" loading={loading}>
                  {isEditing ? "Salvar" : "Criar"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Tab: Testes */}
      {activeTab === "pentests" && isEditing && (
        <Card>
          <CardContent className="p-0">
            {pentestsLoading ? (
              <div className="flex justify-center py-12">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
              </div>
            ) : pentests.length === 0 ? (
              <div className="text-center py-12">
                <Swords className="h-10 w-10 text-muted-foreground/40 mx-auto mb-3" />
                <p className="text-sm text-muted-foreground">
                  Nenhum teste de invasão cadastrado para esta empresa.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border bg-muted/50">
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        Nome
                      </th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        Tipo
                      </th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        Período
                      </th>
                      <th className="text-center px-4 py-3 font-medium text-muted-foreground">
                        Membros
                      </th>
                      <th className="text-center px-4 py-3 font-medium text-muted-foreground">
                        Blue Team
                      </th>
                      <th className="text-right px-4 py-3 font-medium text-muted-foreground">
                        Ações
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {pentests.map((pentest) => (
                      <tr
                        key={pentest.id}
                        className="border-b border-border last:border-0 hover:bg-muted/30 transition-colors"
                      >
                        <td className="px-4 py-3 font-medium">
                          <button
                            onClick={() => navigate(`/pentests/${pentest.id}/edit`)}
                            className="hover:text-primary hover:underline transition-colors text-left"
                          >
                            {pentest.name}
                          </button>
                        </td>
                        <td className="px-4 py-3">
                          <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border bg-muted text-muted-foreground">
                            {pentest.type_display || "-"}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-muted-foreground text-xs font-mono">
                          {new Date(pentest.start_date + "T00:00:00").toLocaleDateString("pt-BR")}
                          {" - "}
                          {new Date(pentest.end_date + "T00:00:00").toLocaleDateString("pt-BR")}
                        </td>
                        <td className="px-4 py-3 text-center text-muted-foreground">
                          {pentest.member_count}
                        </td>
                        <td className="px-4 py-3 text-center">
                          {pentest.type_blue_team_enabled ? (
                            <span
                              className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded ${
                                pentest.blue_team_enabled
                                  ? "bg-emerald-500/10 text-emerald-400"
                                  : "bg-muted text-muted-foreground"
                              }`}
                            >
                              {pentest.blue_team_enabled ? "Ativo" : "Inativo"}
                            </span>
                          ) : (
                            <span className="text-muted-foreground text-xs">-</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => navigate(`/pentests/${pentest.id}`)}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                              title="Abrir"
                            >
                              <Eye className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() =>
                                navigate(`/pentests/${pentest.id}/edit`)
                              }
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                              title="Editar"
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => {
                                setMergePentest(pentest);
                                api.get("/api/pentests/").then((res) => setAllPentests(res.data)).catch(() => {});
                              }}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-blue-500"
                              title="Merge"
                            >
                              <Layers className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => setDeletePentest(pentest)}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-red-500"
                              title="Excluir"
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
      )}

      {/* Merge modal */}
      {mergePentest && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-card rounded-2xl shadow-xl w-full max-w-md mx-4 animate-fade-in border border-border">
            <div className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
                  <Layers className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold">Merge de testes</h2>
                  <p className="text-xs text-muted-foreground">Destino: <strong>{mergePentest.name}</strong></p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                Selecione o teste de <strong>origem</strong>. Todos os dados serão migrados para este teste e o teste de origem será excluído.
              </p>
              <select
                value={mergeSourceId}
                onChange={(e) => setMergeSourceId(e.target.value)}
                className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring mb-4"
              >
                <option value="">Selecionar teste de origem...</option>
                {allPentests.filter((p) => p.id !== mergePentest.id && p.enabled !== false).map((p) => (
                  <option key={p.id} value={p.id}>{p.name} — {p.company_name}</option>
                ))}
              </select>
              {mergeSourceId && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 px-3 py-2 mb-4">
                  <p className="text-xs text-amber-400">
                    O teste <strong>{allPentests.find((p) => p.id === mergeSourceId)?.name}</strong> será excluído após o merge. Esta ação não pode ser desfeita.
                  </p>
                </div>
              )}
              <div className="flex justify-end gap-3">
                <Button variant="outline" onClick={() => { setMergePentest(null); setMergeSourceId(""); }} disabled={mergeLoading}>Cancelar</Button>
                <Button
                  disabled={!mergeSourceId || mergeLoading}
                  onClick={async () => {
                    setMergeLoading(true);
                    try {
                      await api.post(`/api/pentests/${mergePentest.id}/merge/`, { source_id: mergeSourceId });
                      setMergePentest(null);
                      setMergeSourceId("");
                      setMergeLoading(false);
                      // Refresh pentests list
                      const res = await api.get("/api/pentests/", { params: { company: id } });
                      setPentests(res.data);
                    } catch {
                      setMergeLoading(false);
                    }
                  }}
                >
                  {mergeLoading ? "Mesclando..." : "Confirmar merge"}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Delete pentest confirmation modal */}
      {deletePentest && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-card rounded-2xl shadow-xl w-full max-w-sm mx-4 animate-fade-in border border-border">
            <div className="p-6 text-center">
              <div className="mx-auto w-12 h-12 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mb-4">
                <Trash2 className="h-5 w-5 text-red-600 dark:text-red-400" />
              </div>
              <h2 className="text-lg font-semibold mb-2">Excluir teste?</h2>
              <p className="text-sm text-muted-foreground mb-6">
                Tem certeza que deseja excluir <strong>{deletePentest.name}</strong>? Esta ação não pode ser desfeita.
              </p>
              <div className="flex justify-center gap-3">
                <Button variant="outline" onClick={() => setDeletePentest(null)} disabled={deleteLoading}>Cancelar</Button>
                <Button
                  variant="destructive"
                  disabled={deleteLoading}
                  onClick={async () => {
                    setDeleteLoading(true);
                    try {
                      await api.delete(`/api/pentests/${deletePentest.id}/`);
                      setDeletePentest(null);
                      setDeleteLoading(false);
                      setPentests((prev) => prev.filter((p) => p.id !== deletePentest.id));
                    } catch {
                      setDeleteLoading(false);
                    }
                  }}
                >
                  {deleteLoading ? "Excluindo..." : "Excluir"}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: White-Label */}
      {activeTab === "white_label" && isEditing && (
        <div className="space-y-6">
          {wlMsg && (
            <div className="rounded-lg p-3 text-sm bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              {wlMsg}
            </div>
          )}
          {wlError && (
            <div className="rounded-lg p-3 text-sm bg-red-500/10 border border-red-500/30 text-red-400">
              {wlError}
            </div>
          )}

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <ImageIcon className="w-5 h-5 text-emerald-500" />
                <div>
                  <h2 className="text-lg font-semibold">White-Label</h2>
                  <p className="text-sm text-muted-foreground">
                    Substitui a logo e o nome da consultoria no PDF do relatório.
                  </p>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              {wlLoading ? (
                <div className="flex justify-center py-8">
                  <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
                </div>
              ) : (
                <>
                  {/* Logo */}
                  <div className="space-y-3">
                    <Label>Logo do relatório</Label>
                    <p className="text-xs text-muted-foreground">
                      A imagem é recortada, redimensionada e convertida em PNG com
                      fundo transparente no tamanho adequado para a capa. Formatos
                      aceitos: PNG, JPG, GIF, BMP ou WEBP, até 5 MB.
                    </p>

                    <div className="flex flex-wrap items-center gap-4">
                      <div
                        className="flex items-center justify-center rounded-lg border border-border p-4 min-w-[220px] min-h-[110px]"
                        style={{
                          background:
                            "repeating-conic-gradient(#8883 0% 25%, transparent 0% 50%) 50% / 16px 16px",
                        }}
                      >
                        {logoPreview ? (
                          <img
                            src={logoPreview}
                            alt="Logo do relatório"
                            className="max-h-[80px] max-w-[190px] object-contain"
                          />
                        ) : (
                          <span className="text-xs text-muted-foreground">
                            Nenhuma logo enviada
                          </span>
                        )}
                      </div>

                      <div className="space-y-2">
                        <input
                          id="white-label-logo"
                          type="file"
                          accept="image/png,image/jpeg,image/gif,image/bmp,image/webp"
                          className="hidden"
                          onChange={(e) => {
                            handleUploadLogo(e.target.files?.[0]);
                            e.target.value = "";
                          }}
                        />
                        <div className="flex gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            disabled={wlUploading}
                            onClick={() =>
                              document.getElementById("white-label-logo").click()
                            }
                          >
                            <Upload className="w-4 h-4 mr-2" />
                            {whiteLabel.has_logo ? "Substituir" : "Enviar logo"}
                          </Button>
                          {whiteLabel.has_logo && (
                            <Button
                              type="button"
                              variant="outline"
                              disabled={wlUploading}
                              onClick={handleRemoveLogo}
                            >
                              <Trash2 className="w-4 h-4 mr-2" />
                              Remover
                            </Button>
                          )}
                        </div>
                        {whiteLabel.has_logo && (
                          <p className="text-xs text-muted-foreground font-mono">
                            {whiteLabel.report_logo_width} x{" "}
                            {whiteLabel.report_logo_height} px
                          </p>
                        )}
                        {wlUploading && (
                          <p className="text-xs text-muted-foreground">
                            Processando imagem...
                          </p>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Nome no relatório */}
                  <div className="space-y-2 max-w-md">
                    <Label htmlFor="white-label-name">Nome no relatório</Label>
                    <Input
                      id="white-label-name"
                      value={whiteLabel.report_company_name || ""}
                      onChange={(e) =>
                        setWhiteLabel({
                          ...whiteLabel,
                          report_company_name: e.target.value,
                        })
                      }
                      placeholder="Nome da consultoria"
                    />
                    <p className="text-xs text-muted-foreground">
                      Aparece no rodapé de confidencialidade e nas partes
                      interessadas, no lugar do nome padrão do sistema.
                    </p>
                  </div>

                  <Toggle
                    checked={whiteLabel.white_label_enabled}
                    onChange={(v) =>
                      setWhiteLabel({ ...whiteLabel, white_label_enabled: v })
                    }
                    label="Ativar white-label"
                    description="Exige uma logo enviada e um nome preenchido."
                  />

                  <div className="flex justify-end pt-2">
                    <Button onClick={handleSaveWhiteLabel} loading={wlSaving}>
                      Salvar White-Label
                    </Button>
                  </div>

                  <div className="rounded-lg bg-blue-500/10 border border-blue-500/30 p-4">
                    <h4 className="text-sm font-medium text-blue-400 mb-2">
                      Sobre o White-Label
                    </h4>
                    <ul className="text-xs text-blue-300/80 space-y-1">
                      <li>- Aplica-se somente ao PDF gerado para esta empresa.</li>
                      <li>
                        - A logo enviada entra no rodapé da capa; o escudo e a marca
                        d'água padrão deixam de ser exibidos.
                      </li>
                      <li>
                        - Se desativado, o relatório volta a usar a marca padrão.
                      </li>
                    </ul>
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Tab: Política de Senha */}
      {activeTab === "password_policy" && isEditing && (
        <div className="space-y-6">
          {policyMsg && (
            <div
              className={`rounded-lg p-3 text-sm ${
                policyMsg.includes("sucesso")
                  ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-400"
                  : "bg-red-500/10 border border-red-500/30 text-red-400"
              }`}
            >
              {policyMsg}
            </div>
          )}

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-emerald-500" />
                <div>
                  <h2 className="text-lg font-semibold">Política de Senha</h2>
                  <p className="text-sm text-muted-foreground">
                    Configuração específica para esta empresa. Tem precedência
                    sobre a política do sistema.
                  </p>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-6 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="policy-min-length">Comprimento Mínimo</Label>
                  <Input
                    id="policy-min-length"
                    type="number"
                    min="8"
                    max="40"
                    value={policy.min_length}
                    onChange={(e) =>
                      setPolicy({
                        ...policy,
                        min_length: parseInt(e.target.value) || 8,
                      })
                    }
                  />
                  <p className="text-xs text-muted-foreground">
                    Número mínimo de caracteres (8-40).
                  </p>
                </div>
              </div>

              <div className="space-y-4">
                <Toggle
                  checked={policy.require_uppercase}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_uppercase: v })
                  }
                  label="Exigir letra maiúscula"
                  description="A senha deve conter ao menos uma letra maiúscula (A-Z)."
                />
                <Toggle
                  checked={policy.require_lowercase}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_lowercase: v })
                  }
                  label="Exigir letra minúscula"
                  description="A senha deve conter ao menos uma letra minúscula (a-z)."
                />
                <Toggle
                  checked={policy.require_special_char}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_special_char: v })
                  }
                  label="Exigir caractere especial"
                  description="A senha deve conter ao menos um caractere especial (!@#$%...)."
                />
              </div>

              {/* Blacklist Words */}
              <div className="space-y-3">
                <Label>Palavras Bloqueadas</Label>
                <p className="text-xs text-muted-foreground">
                  Palavras que não podem estar contidas na senha.
                </p>
                <div className="flex gap-2">
                  <Input
                    placeholder="Ex: admin"
                    value={newWord}
                    onChange={(e) => setNewWord(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && addWord()}
                    className="max-w-xs"
                  />
                  <Button variant="outline" onClick={addWord}>
                    <Plus className="w-4 h-4 mr-2" />
                    Adicionar
                  </Button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {getBlacklistWords().map((word) => (
                    <span
                      key={word}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-md bg-muted text-muted-foreground border border-border"
                    >
                      {word}
                      <button
                        onClick={() => removeWord(word)}
                        className="hover:bg-destructive/20 rounded-full p-0.5"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </span>
                  ))}
                  {getBlacklistWords().length === 0 && (
                    <p className="text-sm text-muted-foreground">
                      Nenhuma palavra bloqueada.
                    </p>
                  )}
                </div>
              </div>

              <div className="flex justify-end pt-2">
                <Button
                  onClick={handleSavePolicy}
                  loading={policySaving}
                  disabled={policyLoading}
                >
                  Salvar Política
                </Button>
              </div>

              {/* Info */}
              <div className="rounded-lg bg-blue-500/10 border border-blue-500/30 p-4 mt-4">
                <h4 className="text-sm font-medium text-blue-400 mb-2">
                  Sobre a Política da Empresa
                </h4>
                <ul className="text-xs text-blue-300/80 space-y-1">
                  <li>
                    - Esta política se aplica apenas a usuários vinculados a esta
                    empresa.
                  </li>
                  <li>
                    - Tem precedência sobre a política geral do sistema.
                  </li>
                  <li>
                    - Se não configurada, a política do sistema será utilizada.
                  </li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
