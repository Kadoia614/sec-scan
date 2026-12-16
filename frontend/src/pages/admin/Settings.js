import React, { useState, useEffect } from "react";
import { Navigate } from "react-router-dom";
import {
  Save,
  Shield,
  X,
  Plus,
  RefreshCw,
  Palette,
  Image as ImageIcon,
  AlignCenter,
  Upload,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import { useUiSettings, resolveBrandingUrl } from "contexts/UiSettingsContext";
import { useI18n } from "i18n";
import api from "lib/api";

export default function Settings() {
  const { t, tf } = useI18n();
  const { user } = useAuth();
  const { reloadUiSettings } = useUiSettings();
  const [policy, setPolicy] = useState({
    min_length: 12,
    require_uppercase: true,
    require_lowercase: true,
    require_special_char: true,
    blacklist_words: "",
  });
  const [ui, setUi] = useState({
    logo_url: "",
    logo_alignment: "center",
    sidebar_active_color: "#34d399",
    favicon_url: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [uploadingFavicon, setUploadingFavicon] = useState(false);
  const [newWord, setNewWord] = useState("");
  const [saveMsg, setSaveMsg] = useState("");
  const [saveOk, setSaveOk] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get("/api/password-policy/").then((res) => setPolicy(res.data)),
      api.get("/api/ui-settings/").then((res) => setUi(res.data)),
    ])
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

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

  const handleSave = async () => {
    setSaving(true);
    setSaveMsg("");
    try {
      const [policyRes, uiRes] = await Promise.all([
        api.put("/api/password-policy/", policy),
        api.put("/api/ui-settings/", ui),
      ]);
      setPolicy(policyRes.data);
      setUi(uiRes.data);
      // Apply logo/favicon/color/alignment to the interface immediately.
      reloadUiSettings();
      setSaveOk(true);
      setSaveMsg(t("settings.saveSuccess"));
      setTimeout(() => setSaveMsg(""), 3000);
    } catch {
      setSaveOk(false);
      setSaveMsg(t("settings.saveError"));
    } finally {
      setSaving(false);
    }
  };

  const handleUiChange = (key, value) => {
    setUi((prev) => ({ ...prev, [key]: value }));
  };

  // Upload logo/favicon — the file is stored under ./secmatrix_data/branding.
  const handleBrandingUpload = async (kind, file) => {
    if (!file) return;
    const setUploading = kind === "logo" ? setUploadingLogo : setUploadingFavicon;
    const settingKey = kind === "logo" ? "logo_url" : "favicon_url";
    setUploading(true);
    setSaveMsg("");
    try {
      const form = new FormData();
      form.append("file", file);
      const { data } = await api.post(`/api/branding/${kind}/`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      // The backend already updated the setting; reflect it in the form and UI.
      handleUiChange(settingKey, data.url);
      reloadUiSettings();
      setSaveOk(true);
      setSaveMsg(
        tf("settings.uploadSuccess", {
          name: kind === "logo" ? "Logo" : "Favicon",
        })
      );
      setTimeout(() => setSaveMsg(""), 3000);
    } catch (error) {
      const msg = error.response?.data?.detail || t("settings.uploadError");
      setSaveOk(false);
      setSaveMsg(typeof msg === "string" ? msg : t("settings.uploadError"));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            {t("settings.title")}
          </h1>
          <p className="text-muted-foreground mt-2 flex items-center gap-2">
            {t("settings.subtitle")}
            {loading && (
              <span className="flex items-center gap-1 text-xs">
                <RefreshCw className="w-3 h-3 animate-spin" />
                {t("settings.loading")}
              </span>
            )}
          </p>
        </div>
        <Button onClick={handleSave} disabled={saving || loading}>
          <Save className="w-4 h-4 mr-2" />
          {saving ? t("settings.saving") : t("settings.saveButton")}
        </Button>
      </div>

      {saveMsg && (
        <div
          className={`rounded-lg p-3 text-sm ${
            saveOk
              ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-400"
              : "bg-red-500/10 border border-red-500/30 text-red-400"
          }`}
        >
          {saveMsg}
        </div>
      )}

      {/* Aparência / Branding */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Palette className="w-5 h-5 text-pink-500" />
            <div>
              <h2 className="text-lg font-semibold">{t("settings.appearance")}</h2>
              <p className="text-sm text-muted-foreground">
                {t("settings.appearanceDesc")}
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Logo */}
          <div className="space-y-3">
            <Label className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-muted-foreground" />
              {t("settings.logoLabel")}
            </Label>
            <div className="flex items-center gap-4">
              <div className="h-12 w-40 flex items-center justify-center rounded border border-border bg-muted/30 overflow-hidden">
                {ui.logo_url ? (
                  <img
                    src={resolveBrandingUrl(ui.logo_url)}
                    alt={t("settings.logoPreviewAlt")}
                    className="max-h-10 max-w-full object-contain"
                  />
                ) : (
                  <span className="text-xs text-muted-foreground">{t("settings.noLogo")}</span>
                )}
              </div>
              <div className="flex-1 space-y-2">
                <Input
                  placeholder="https://.../logo.svg"
                  value={ui.logo_url}
                  onChange={(e) => handleUiChange("logo_url", e.target.value)}
                />
                <div className="flex items-center gap-2">
                  <input
                    id="logo-file-input"
                    type="file"
                    accept="image/svg+xml,image/png,image/jpeg,image/gif,image/webp,image/x-icon"
                    className="hidden"
                    onChange={(e) => {
                      handleBrandingUpload("logo", e.target.files?.[0]);
                      e.target.value = "";
                    }}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={uploadingLogo}
                    onClick={() =>
                      document.getElementById("logo-file-input").click()
                    }
                  >
                    {uploadingLogo ? (
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                    ) : (
                      <Upload className="w-4 h-4 mr-2" />
                    )}
                    {t("settings.uploadFile")}
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    {t("settings.logoFormats")}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Alinhamento da logo */}
          <div className="space-y-2 max-w-xs">
            <Label className="flex items-center gap-2">
              <AlignCenter className="w-4 h-4 text-muted-foreground" />
              {t("settings.logoAlignment")}
            </Label>
            <select
              value={ui.logo_alignment}
              onChange={(e) => handleUiChange("logo_alignment", e.target.value)}
              className="flex h-10 w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            >
              <option value="left">{t("settings.alignLeft")}</option>
              <option value="center">{t("settings.alignCenter")}</option>
              <option value="right">{t("settings.alignRight")}</option>
            </select>
          </div>

          {/* Cor do item selecionado */}
          <div className="space-y-2 max-w-xs">
            <Label className="flex items-center gap-2">
              <Palette className="w-4 h-4 text-muted-foreground" />
              {t("settings.activeColor")}
            </Label>
            <div className="flex items-center gap-3">
              <input
                type="color"
                value={
                  /^#[0-9a-fA-F]{6}$/.test(ui.sidebar_active_color)
                    ? ui.sidebar_active_color
                    : "#34d399"
                }
                onChange={(e) =>
                  handleUiChange("sidebar_active_color", e.target.value)
                }
                className="h-9 w-12 rounded border border-border bg-transparent cursor-pointer"
              />
              <Input
                value={ui.sidebar_active_color}
                onChange={(e) =>
                  handleUiChange("sidebar_active_color", e.target.value)
                }
                placeholder="#34d399"
                className="font-mono w-32"
              />
            </div>
            <p className="text-xs text-muted-foreground">
              {t("settings.activeColorHint")}
            </p>
          </div>

          {/* Favicon */}
          <div className="space-y-3">
            <Label className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-muted-foreground" />
              {t("settings.faviconLabel")}
            </Label>
            <div className="flex items-center gap-4">
              <div className="h-12 w-12 flex items-center justify-center rounded border border-border bg-muted/30 overflow-hidden">
                {ui.favicon_url ? (
                  <img
                    src={resolveBrandingUrl(ui.favicon_url)}
                    alt={t("settings.faviconPreviewAlt")}
                    className="max-h-8 max-w-full object-contain"
                  />
                ) : (
                  <span className="text-[10px] text-muted-foreground">{t("settings.faviconNone")}</span>
                )}
              </div>
              <div className="flex-1 space-y-2">
                <Input
                  placeholder="https://.../favicon.ico"
                  value={ui.favicon_url}
                  onChange={(e) => handleUiChange("favicon_url", e.target.value)}
                />
                <div className="flex items-center gap-2">
                  <input
                    id="favicon-file-input"
                    type="file"
                    accept="image/x-icon,image/png,image/svg+xml,image/gif"
                    className="hidden"
                    onChange={(e) => {
                      handleBrandingUpload("favicon", e.target.files?.[0]);
                      e.target.value = "";
                    }}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={uploadingFavicon}
                    onClick={() =>
                      document.getElementById("favicon-file-input").click()
                    }
                  >
                    {uploadingFavicon ? (
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                    ) : (
                      <Upload className="w-4 h-4 mr-2" />
                    )}
                    {t("settings.uploadFile")}
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    {t("settings.faviconFormats")}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-lg bg-pink-500/10 border border-pink-500/30 p-4">
            <ul className="text-xs text-pink-300/80 space-y-1">
              <li>
                {t("settings.infoFilesPrefix")}{" "}
                <code className="bg-pink-500/20 px-1 rounded">
                  ./secmatrix_data/branding
                </code>{" "}
                {t("settings.infoFilesSuffix")}
              </li>
              <li>
                {t("settings.infoUrl")}
              </li>
              <li>
                {t("settings.infoApplyPrefix")}{" "}
                <strong>{t("settings.saveButton")}</strong>{t("settings.infoApplySuffix")}
              </li>
            </ul>
          </div>
        </CardContent>
      </Card>

      {/* Password Policy */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-emerald-500" />
            <div>
              <h2 className="text-lg font-semibold">{t("settings.passwordPolicy")}</h2>
              <p className="text-sm text-muted-foreground">
                {t("settings.passwordPolicyDesc")}
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            {/* Min Length */}
            <div className="space-y-2">
              <Label htmlFor="min_length">{t("settings.minLength")}</Label>
              <Input
                id="min_length"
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
                {t("settings.minLengthHint")}
              </p>
            </div>
          </div>

          {/* Toggles */}
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg border border-border p-4">
              <div className="space-y-0.5">
                <Label>{t("settings.requireUppercase")}</Label>
                <p className="text-xs text-muted-foreground">
                  {t("settings.requireUppercaseHint")}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  setPolicy({
                    ...policy,
                    require_uppercase: !policy.require_uppercase,
                  })
                }
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                  policy.require_uppercase ? "bg-emerald-500" : "bg-muted"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    policy.require_uppercase
                      ? "translate-x-6"
                      : "translate-x-1"
                  }`}
                />
              </button>
            </div>

            <div className="flex items-center justify-between rounded-lg border border-border p-4">
              <div className="space-y-0.5">
                <Label>{t("settings.requireLowercase")}</Label>
                <p className="text-xs text-muted-foreground">
                  {t("settings.requireLowercaseHint")}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  setPolicy({
                    ...policy,
                    require_lowercase: !policy.require_lowercase,
                  })
                }
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                  policy.require_lowercase ? "bg-emerald-500" : "bg-muted"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    policy.require_lowercase
                      ? "translate-x-6"
                      : "translate-x-1"
                  }`}
                />
              </button>
            </div>

            <div className="flex items-center justify-between rounded-lg border border-border p-4">
              <div className="space-y-0.5">
                <Label>{t("settings.requireSpecial")}</Label>
                <p className="text-xs text-muted-foreground">
                  {t("settings.requireSpecialHint")}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  setPolicy({
                    ...policy,
                    require_special_char: !policy.require_special_char,
                  })
                }
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                  policy.require_special_char ? "bg-emerald-500" : "bg-muted"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    policy.require_special_char
                      ? "translate-x-6"
                      : "translate-x-1"
                  }`}
                />
              </button>
            </div>
          </div>

          {/* Blacklist Words */}
          <div className="space-y-3">
            <Label>{t("settings.blacklistWords")}</Label>
            <p className="text-xs text-muted-foreground">
              {t("settings.blacklistHint")}
            </p>
            <div className="flex gap-2">
              <Input
                placeholder={t("settings.blacklistPlaceholder")}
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
                  {t("settings.noBlockedWords")}
                </p>
              )}
            </div>
          </div>

          {/* Info Box */}
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-4 mt-4">
            <h4 className="text-sm font-medium text-emerald-400 mb-2">
              {t("settings.aboutPolicy")}
            </h4>
            <ul className="text-xs text-emerald-300/80 space-y-1">
              <li>{t("settings.aboutPolicy1")}</li>
              <li>{t("settings.aboutPolicy2")}</li>
              <li>{t("settings.aboutPolicy3")}</li>
              <li>{t("settings.aboutPolicy4")}</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
