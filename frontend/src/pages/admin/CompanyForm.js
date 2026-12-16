import React, { useState, useEffect, useCallback } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Shield, X, Plus, Swords, Pencil, Trash2, Layers, Eye, Image as ImageIcon, Upload } from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useI18n } from "i18n";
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
  const { t } = useI18n();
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
          setError(t("company.loadError"));
        })
        .finally(() => setFetching(false));
    }
  }, [id, isEditing, t]);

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
      setError(t("company.cnpjInvalid"));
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
        setError(t("company.saveError"));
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
        .catch(() => setWlError(t("company.wlLoadError")))
        .finally(() => setWlLoading(false));
    }
  }, [activeTab, id, isEditing, loadLogoPreview, t]);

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
      setWlMsg(t("company.logoUploadSuccess"));
      setTimeout(() => setWlMsg(""), 3000);
    } catch (err) {
      setWlError(wlApiError(err, t("company.logoUploadError")));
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
      setWlError(wlApiError(err, t("company.logoRemoveError")));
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
      setWlMsg(t("company.wlSaveSuccess"));
      setTimeout(() => setWlMsg(""), 3000);
    } catch (err) {
      setWlError(wlApiError(err, t("company.wlSaveError")));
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
      setPolicyMsg(t("company.policySaveSuccess"));
      setTimeout(() => setPolicyMsg(""), 3000);
    } catch {
      setPolicyMsg(t("company.policySaveError"));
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

  const tabs = [{ id: "dados", label: t("company.tabData") }];
  if (isEditing) {
    tabs.push({ id: "pentests", label: t("company.tabPentests") });
    tabs.push({ id: "white_label", label: t("company.tabWhiteLabel") });
    tabs.push({ id: "password_policy", label: t("company.tabPasswordPolicy") });
  }

  return (
    <div className="animate-fade-in">
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-4 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        {t("common.back")}
      </button>

      <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
        {isEditing ? t("company.editTitle") : t("company.new")}
      </h1>
      <p className="text-sm text-muted-foreground mb-6">
        {isEditing
          ? t("company.editSubtitle")
          : t("company.newSubtitle")}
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
                  <Label htmlFor="company-name">{t("common.name")}</Label>
                  <Input
                    id="company-name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder={t("company.namePlaceholder")}
                    required
                    autoFocus
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-cnpj">{t("company.cnpj")}</Label>
                  <Input
                    id="company-cnpj"
                    value={cnpj}
                    onChange={(e) => setCnpj(formatCnpj(e.target.value))}
                    placeholder="00.000.000/0000-00"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-report-language">{t("company.reportLanguage")}</Label>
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
                    {t("company.reportLanguageHelp")}
                  </p>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company-report-theme">{t("company.reportTheme")}</Label>
                  <select
                    id="company-report-theme"
                    value={reportTheme}
                    onChange={(e) => setReportTheme(e.target.value)}
                    className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    <option value="">{t("company.reportThemeDefault")}</option>
                    {themeOptions.map((theme) => (
                      <option key={theme.id} value={theme.id}>
                        {theme.name}
                        {theme.is_default ? t("company.themeDefaultSuffix") : ""}
                      </option>
                    ))}
                  </select>
                  <p className="text-xs text-muted-foreground">
                    {t("company.reportThemeHelp")}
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
                  {t("common.cancel")}
                </Button>
                <Button type="submit" loading={loading}>
                  {isEditing ? t("common.save") : t("common.create")}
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
                  {t("company.noPentests")}
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border bg-muted/50">
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        {t("common.name")}
                      </th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        {t("company.pentestType")}
                      </th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                        {t("company.period")}
                      </th>
                      <th className="text-center px-4 py-3 font-medium text-muted-foreground">
                        {t("company.members")}
                      </th>
                      <th className="text-center px-4 py-3 font-medium text-muted-foreground">
                        {t("company.blueTeam")}
                      </th>
                      <th className="text-right px-4 py-3 font-medium text-muted-foreground">
                        {t("common.actions")}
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
                              {pentest.blue_team_enabled ? t("company.active") : t("company.inactive")}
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
                              title={t("company.open")}
                            >
                              <Eye className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() =>
                                navigate(`/pentests/${pentest.id}/edit`)
                              }
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                              title={t("common.edit")}
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => {
                                setMergePentest(pentest);
                                api.get("/api/pentests/").then((res) => setAllPentests(res.data)).catch(() => {});
                              }}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-blue-500"
                              title={t("company.merge")}
                            >
                              <Layers className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => setDeletePentest(pentest)}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-red-500"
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
                  <h2 className="text-lg font-semibold">{t("company.mergeTitle")}</h2>
                  <p className="text-xs text-muted-foreground">{t("company.mergeDestination")}<strong>{mergePentest.name}</strong></p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                {t("company.mergeSelectSource")}
              </p>
              <select
                value={mergeSourceId}
                onChange={(e) => setMergeSourceId(e.target.value)}
                className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring mb-4"
              >
                <option value="">{t("company.mergeSelectPlaceholder")}</option>
                {allPentests.filter((p) => p.id !== mergePentest.id && p.enabled !== false).map((p) => (
                  <option key={p.id} value={p.id}>{p.name} — {p.company_name}</option>
                ))}
              </select>
              {mergeSourceId && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 px-3 py-2 mb-4">
                  <p className="text-xs text-amber-400">
                    {t("company.mergeWarningPrefix")}<strong>{allPentests.find((p) => p.id === mergeSourceId)?.name}</strong>{t("company.mergeWarningSuffix")}
                  </p>
                </div>
              )}
              <div className="flex justify-end gap-3">
                <Button variant="outline" onClick={() => { setMergePentest(null); setMergeSourceId(""); }} disabled={mergeLoading}>{t("common.cancel")}</Button>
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
                  {mergeLoading ? t("company.merging") : t("company.mergeConfirm")}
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
              <h2 className="text-lg font-semibold mb-2">{t("company.deletePentestTitle")}</h2>
              <p className="text-sm text-muted-foreground mb-6">
                {t("company.deleteConfirmPrefix")}<strong>{deletePentest.name}</strong>{t("company.deletePentestSuffix")}
              </p>
              <div className="flex justify-center gap-3">
                <Button variant="outline" onClick={() => setDeletePentest(null)} disabled={deleteLoading}>{t("common.cancel")}</Button>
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
                  {deleteLoading ? t("company.deleting") : t("common.delete")}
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
                  <h2 className="text-lg font-semibold">{t("company.whiteLabel")}</h2>
                  <p className="text-sm text-muted-foreground">
                    {t("company.whiteLabelSubtitle")}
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
                    <Label>{t("company.reportLogo")}</Label>
                    <p className="text-xs text-muted-foreground">
                      {t("company.logoHelp")}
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
                            alt={t("company.reportLogo")}
                            className="max-h-[80px] max-w-[190px] object-contain"
                          />
                        ) : (
                          <span className="text-xs text-muted-foreground">
                            {t("company.noLogo")}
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
                            {whiteLabel.has_logo ? t("company.replaceLogo") : t("company.uploadLogo")}
                          </Button>
                          {whiteLabel.has_logo && (
                            <Button
                              type="button"
                              variant="outline"
                              disabled={wlUploading}
                              onClick={handleRemoveLogo}
                            >
                              <Trash2 className="w-4 h-4 mr-2" />
                              {t("common.remove")}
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
                            {t("company.processingImage")}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Nome no relatório */}
                  <div className="space-y-2 max-w-md">
                    <Label htmlFor="white-label-name">{t("company.reportName")}</Label>
                    <Input
                      id="white-label-name"
                      value={whiteLabel.report_company_name || ""}
                      onChange={(e) =>
                        setWhiteLabel({
                          ...whiteLabel,
                          report_company_name: e.target.value,
                        })
                      }
                      placeholder={t("company.consultancyNamePlaceholder")}
                    />
                    <p className="text-xs text-muted-foreground">
                      {t("company.reportNameHelp")}
                    </p>
                  </div>

                  <Toggle
                    checked={whiteLabel.white_label_enabled}
                    onChange={(v) =>
                      setWhiteLabel({ ...whiteLabel, white_label_enabled: v })
                    }
                    label={t("company.enableWhiteLabel")}
                    description={t("company.enableWhiteLabelDesc")}
                  />

                  <div className="flex justify-end pt-2">
                    <Button onClick={handleSaveWhiteLabel} loading={wlSaving}>
                      {t("company.saveWhiteLabel")}
                    </Button>
                  </div>

                  <div className="rounded-lg bg-blue-500/10 border border-blue-500/30 p-4">
                    <h4 className="text-sm font-medium text-blue-400 mb-2">
                      {t("company.aboutWhiteLabel")}
                    </h4>
                    <ul className="text-xs text-blue-300/80 space-y-1">
                      <li>{t("company.wlInfo1")}</li>
                      <li>{t("company.wlInfo2")}</li>
                      <li>{t("company.wlInfo3")}</li>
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
                policyMsg === t("company.policySaveSuccess")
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
                  <h2 className="text-lg font-semibold">{t("company.passwordPolicy")}</h2>
                  <p className="text-sm text-muted-foreground">
                    {t("company.passwordPolicySubtitle")}
                  </p>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-6 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="policy-min-length">{t("company.minLength")}</Label>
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
                    {t("company.minLengthHelp")}
                  </p>
                </div>
              </div>

              <div className="space-y-4">
                <Toggle
                  checked={policy.require_uppercase}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_uppercase: v })
                  }
                  label={t("company.requireUppercase")}
                  description={t("company.requireUppercaseDesc")}
                />
                <Toggle
                  checked={policy.require_lowercase}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_lowercase: v })
                  }
                  label={t("company.requireLowercase")}
                  description={t("company.requireLowercaseDesc")}
                />
                <Toggle
                  checked={policy.require_special_char}
                  onChange={(v) =>
                    setPolicy({ ...policy, require_special_char: v })
                  }
                  label={t("company.requireSpecial")}
                  description={t("company.requireSpecialDesc")}
                />
              </div>

              {/* Blacklist Words */}
              <div className="space-y-3">
                <Label>{t("company.blacklistWords")}</Label>
                <p className="text-xs text-muted-foreground">
                  {t("company.blacklistWordsHelp")}
                </p>
                <div className="flex gap-2">
                  <Input
                    placeholder={t("company.blacklistPlaceholder")}
                    value={newWord}
                    onChange={(e) => setNewWord(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && addWord()}
                    className="max-w-xs"
                  />
                  <Button variant="outline" onClick={addWord}>
                    <Plus className="w-4 h-4 mr-2" />
                    {t("common.add")}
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
                      {t("company.noBlacklist")}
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
                  {t("company.savePolicy")}
                </Button>
              </div>

              {/* Info */}
              <div className="rounded-lg bg-blue-500/10 border border-blue-500/30 p-4 mt-4">
                <h4 className="text-sm font-medium text-blue-400 mb-2">
                  {t("company.aboutPolicy")}
                </h4>
                <ul className="text-xs text-blue-300/80 space-y-1">
                  <li>{t("company.policyInfo1")}</li>
                  <li>{t("company.policyInfo2")}</li>
                  <li>{t("company.policyInfo3")}</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
