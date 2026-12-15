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
import api from "lib/api";

export default function Settings() {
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
      setSaveMsg("Configurações salvas com sucesso.");
      setTimeout(() => setSaveMsg(""), 3000);
    } catch {
      setSaveMsg("Erro ao salvar configurações.");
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
      setSaveMsg(
        `${kind === "logo" ? "Logo" : "Favicon"} enviado com sucesso.`
      );
      setTimeout(() => setSaveMsg(""), 3000);
    } catch (error) {
      const msg = error.response?.data?.detail || "Erro ao enviar arquivo.";
      setSaveMsg(typeof msg === "string" ? msg : "Erro ao enviar arquivo.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Configurações Gerais
          </h1>
          <p className="text-muted-foreground mt-2 flex items-center gap-2">
            Configure os parâmetros gerais do sistema
            {loading && (
              <span className="flex items-center gap-1 text-xs">
                <RefreshCw className="w-3 h-3 animate-spin" />
                Carregando...
              </span>
            )}
          </p>
        </div>
        <Button onClick={handleSave} disabled={saving || loading}>
          <Save className="w-4 h-4 mr-2" />
          {saving ? "Salvando..." : "Salvar Configurações"}
        </Button>
      </div>

      {saveMsg && (
        <div
          className={`rounded-lg p-3 text-sm ${
            saveMsg.includes("sucesso")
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
              <h2 className="text-lg font-semibold">Aparência</h2>
              <p className="text-sm text-muted-foreground">
                Personalize a logo, o favicon, o alinhamento da logo e a cor do
                item selecionado no menu lateral
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Logo */}
          <div className="space-y-3">
            <Label className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-muted-foreground" />
              Logo do sistema
            </Label>
            <div className="flex items-center gap-4">
              <div className="h-12 w-40 flex items-center justify-center rounded border border-border bg-muted/30 overflow-hidden">
                {ui.logo_url ? (
                  <img
                    src={resolveBrandingUrl(ui.logo_url)}
                    alt="Prévia da logo"
                    className="max-h-10 max-w-full object-contain"
                  />
                ) : (
                  <span className="text-xs text-muted-foreground">Sem logo</span>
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
                    Enviar arquivo
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    SVG, PNG, JPG, GIF ou WEBP. Salvo no servidor.
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Alinhamento da logo */}
          <div className="space-y-2 max-w-xs">
            <Label className="flex items-center gap-2">
              <AlignCenter className="w-4 h-4 text-muted-foreground" />
              Alinhamento da logo
            </Label>
            <select
              value={ui.logo_alignment}
              onChange={(e) => handleUiChange("logo_alignment", e.target.value)}
              className="flex h-10 w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            >
              <option value="left">Esquerda</option>
              <option value="center">Centralizada</option>
              <option value="right">Direita</option>
            </select>
          </div>

          {/* Cor do item selecionado */}
          <div className="space-y-2 max-w-xs">
            <Label className="flex items-center gap-2">
              <Palette className="w-4 h-4 text-muted-foreground" />
              Cor do item selecionado (menu lateral)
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
              Aplica-se somente ao item selecionado da barra lateral.
            </p>
          </div>

          {/* Favicon */}
          <div className="space-y-3">
            <Label className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-muted-foreground" />
              Favicon (ícone da aba)
            </Label>
            <div className="flex items-center gap-4">
              <div className="h-12 w-12 flex items-center justify-center rounded border border-border bg-muted/30 overflow-hidden">
                {ui.favicon_url ? (
                  <img
                    src={resolveBrandingUrl(ui.favicon_url)}
                    alt="Prévia do favicon"
                    className="max-h-8 max-w-full object-contain"
                  />
                ) : (
                  <span className="text-[10px] text-muted-foreground">Sem</span>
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
                    Enviar arquivo
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    ICO, PNG, SVG ou GIF. Salvo no servidor.
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-lg bg-pink-500/10 border border-pink-500/30 p-4">
            <ul className="text-xs text-pink-300/80 space-y-1">
              <li>
                • Arquivos enviados ficam em{" "}
                <code className="bg-pink-500/20 px-1 rounded">
                  ./secmatrix_data/branding
                </code>{" "}
                no servidor.
              </li>
              <li>
                • Você pode informar uma URL externa ou enviar um arquivo — o
                upload tem precedência.
              </li>
              <li>
                • As alterações de URL/cor/alinhamento são aplicadas ao clicar em{" "}
                <strong>Salvar Configurações</strong>; uploads são aplicados na
                hora.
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
              <h2 className="text-lg font-semibold">Política de Senha</h2>
              <p className="text-sm text-muted-foreground">
                Configure os requisitos mínimos de senha para todos os usuários
                do sistema
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            {/* Min Length */}
            <div className="space-y-2">
              <Label htmlFor="min_length">Comprimento Mínimo</Label>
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
                Número mínimo de caracteres (8-40).
              </p>
            </div>
          </div>

          {/* Toggles */}
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg border border-border p-4">
              <div className="space-y-0.5">
                <Label>Exigir letra maiúscula</Label>
                <p className="text-xs text-muted-foreground">
                  A senha deve conter ao menos uma letra maiúscula (A-Z).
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
                <Label>Exigir letra minúscula</Label>
                <p className="text-xs text-muted-foreground">
                  A senha deve conter ao menos uma letra minúscula (a-z).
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
                <Label>Exigir caractere especial</Label>
                <p className="text-xs text-muted-foreground">
                  A senha deve conter ao menos um caractere especial (!@#$%...).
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
            <Label>Palavras Bloqueadas</Label>
            <p className="text-xs text-muted-foreground">
              Palavras que não podem estar contidas na senha (verificação
              case-insensitive).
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

          {/* Info Box */}
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-4 mt-4">
            <h4 className="text-sm font-medium text-emerald-400 mb-2">
              Sobre a Política de Senha
            </h4>
            <ul className="text-xs text-emerald-300/80 space-y-1">
              <li>
                - Esta é a política padrão do sistema, aplicada a todos os
                usuários.
              </li>
              <li>
                - Empresas podem configurar políticas próprias que têm
                precedência sobre esta.
              </li>
              <li>
                - A verificação de blacklist é case-insensitive (admin = Admin =
                ADMIN).
              </li>
              <li>
                - Alterações se aplicam apenas a novas senhas; senhas existentes
                não são afetadas.
              </li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
