import React, { useState, useEffect } from "react";
import { Navigate } from "react-router-dom";
import {
  Save,
  Bot,
  Key,
  Settings,
  MessageSquare,
  RefreshCw,
  Eye,
  EyeOff,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

const modelOptions = [
  { value: "gpt-4o", label: "GPT-4o" },
  { value: "gpt-4o-mini", label: "GPT-4o Mini" },
  { value: "gpt-4-turbo", label: "GPT-4 Turbo" },
  { value: "gpt-4", label: "GPT-4" },
  { value: "gpt-3.5-turbo", label: "GPT-3.5 Turbo" },
];

export default function ChatGPTSettings() {
  const { user } = useAuth();
  const [settings, setSettings] = useState({
    api_key: "",
    model: "gpt-4o",
    temperature: 0.7,
    max_tokens: 4096,
    prompt: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState("");
  const [showApiKey, setShowApiKey] = useState(false);

  useEffect(() => {
    api
      .get("/api/chatgpt-settings/")
      .then((res) => setSettings(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSave = async () => {
    setSaving(true);
    setSaveMsg("");
    try {
      const res = await api.put("/api/chatgpt-settings/", settings);
      setSettings(res.data);
      setSaveMsg("Configurações salvas com sucesso.");
      setTimeout(() => setSaveMsg(""), 3000);
    } catch {
      setSaveMsg("Erro ao salvar configurações.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">ChatGPT</h1>
          <p className="text-muted-foreground mt-2 flex items-center gap-2">
            Configure a integração com a API do ChatGPT para geração de textos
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

      {/* API Configuration */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Key className="w-5 h-5 text-emerald-500" />
            <div>
              <h2 className="text-lg font-semibold">Configuração da API</h2>
              <p className="text-sm text-muted-foreground">
                Dados de conexão com a API do OpenAI
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* API Key */}
          <div className="space-y-2">
            <Label htmlFor="api_key">Chave da API (API Key)</Label>
            <div className="relative">
              <Input
                id="api_key"
                type={showApiKey ? "text" : "password"}
                value={settings.api_key}
                onChange={(e) =>
                  setSettings({ ...settings, api_key: e.target.value })
                }
                placeholder="sk-..."
                className="pr-10"
              />
              <button
                type="button"
                onClick={() => setShowApiKey(!showApiKey)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                {showApiKey ? (
                  <EyeOff className="w-4 h-4" />
                ) : (
                  <Eye className="w-4 h-4" />
                )}
              </button>
            </div>
            <p className="text-xs text-muted-foreground">
              Sua chave de API do OpenAI. Obtenha em platform.openai.com
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            {/* Model */}
            <div className="space-y-2">
              <Label htmlFor="model">Modelo</Label>
              <select
                id="model"
                value={settings.model}
                onChange={(e) =>
                  setSettings({ ...settings, model: e.target.value })
                }
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {modelOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <p className="text-xs text-muted-foreground">
                Modelo do ChatGPT a ser utilizado.
              </p>
            </div>

            {/* Temperature */}
            <div className="space-y-2">
              <Label htmlFor="temperature">Temperatura</Label>
              <Input
                id="temperature"
                type="number"
                min="0"
                max="2"
                step="0.1"
                value={settings.temperature}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    temperature: parseFloat(e.target.value) || 0.7,
                  })
                }
              />
              <p className="text-xs text-muted-foreground">
                Criatividade da resposta (0 = preciso, 2 = criativo).
              </p>
            </div>

            {/* Max Tokens */}
            <div className="space-y-2">
              <Label htmlFor="max_tokens">Máximo de Tokens</Label>
              <Input
                id="max_tokens"
                type="number"
                min="256"
                max="16384"
                step="256"
                value={settings.max_tokens}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    max_tokens: parseInt(e.target.value) || 4096,
                  })
                }
              />
              <p className="text-xs text-muted-foreground">
                Limite de tokens na resposta (256-16384).
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Prompt */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-emerald-500" />
            <div>
              <h2 className="text-lg font-semibold">Prompt</h2>
              <p className="text-sm text-muted-foreground">
                Instrução enviada à IA para geração dos textos do relatório
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="prompt">Prompt do Sistema</Label>
            <textarea
              id="prompt"
              value={settings.prompt}
              onChange={(e) =>
                setSettings({ ...settings, prompt: e.target.value })
              }
              rows={12}
              className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring resize-y font-mono"
              placeholder="Instrução para a IA..."
            />
            <p className="text-xs text-muted-foreground">
              Este prompt é enviado como instrução de sistema. Os dados do teste
              (atividades, evidências, textos atuais) são enviados
              automaticamente como conteúdo do usuário.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Info Box */}
      <div className="rounded-lg bg-blue-500/10 border border-blue-500/30 p-4">
        <h4 className="text-sm font-medium text-blue-400 mb-2 flex items-center gap-2">
          <Bot className="w-4 h-4" />
          Como funciona
        </h4>
        <ul className="text-xs text-blue-300/80 space-y-1">
          <li>
            - O botão <strong>"Gerar textos por IA"</strong> na tela de edição
            do teste envia os dados do teste para a API do ChatGPT.
          </li>
          <li>
            - A IA analisa as atividades, apontamentos e textos existentes e
            gera/melhora os textos das seções do relatório.
          </li>
          <li>
            - Os textos gerados são salvos automaticamente nos campos Overview,
            Contexto e Escopo, Metodologia, Observações de Melhoria e
            Considerações Finais.
          </li>
          <li>
            - Após a geração, você pode revisar e ajustar os textos antes de
            gerar o relatório final.
          </li>
          <li>
            - A API Key é armazenada de forma segura e utilizada apenas para
            comunicação com a OpenAI.
          </li>
        </ul>
      </div>
    </div>
  );
}
