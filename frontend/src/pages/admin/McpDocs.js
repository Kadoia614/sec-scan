import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Plug,
  KeyRound,
  Copy,
  Check,
  ShieldCheck,
  Terminal,
  Bot,
  Boxes,
  Lock,
} from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";

function CopyButton({ text }) {
  const { t } = useI18n();
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* ignore */
    }
  };
  return (
    <button
      type="button"
      onClick={copy}
      className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded border border-border hover:bg-muted transition-colors"
      title={t("common.copy")}
    >
      {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? t("mcpDocs.copied") : t("common.copy")}
    </button>
  );
}

function Code({ children }) {
  const text = String(children);
  return (
    <div className="relative group">
      <pre className="text-xs sm:text-sm bg-slate-950 text-slate-100 rounded-md p-3 pr-20 overflow-x-auto border border-slate-800">
        <code>{text}</code>
      </pre>
      <div className="absolute top-2 right-2">
        <CopyButton text={text} />
      </div>
    </div>
  );
}

function Field({ label, value }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="text-xs font-medium text-muted-foreground">{label}</span>
      <div className="flex items-center gap-2">
        <code className="text-xs sm:text-sm bg-muted rounded px-2 py-1 break-all flex-1">{value}</code>
        <CopyButton text={value} />
      </div>
    </div>
  );
}

export default function McpDocs() {
  const { t } = useI18n();
  const { user } = useAuth();

  const base = useMemo(() => window.location.origin, []);
  const mcpUrl = `${base}/mcp`;
  const tokenUrl = `${base}/mcp/token`;
  const clientId = user?.user_id || "<seu-user-id>";

  return (
    <div className="animate-fade-in">
      <div className="mb-6">
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight flex items-center gap-2">
          <Plug className="h-6 w-6" /> MCP Docs
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {t("mcpDocs.subtitle")}
        </p>
      </div>

      {/* Credentials */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <KeyRound className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("mcpDocs.credentials")}</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            {t("mcpDocs.credDesc1")}<strong>{t("mcpDocs.credApiCreds")}</strong>{t("mcpDocs.credDesc2")}
            <code className="mx-1">client_id</code> {t("mcpDocs.credDesc3")}
            <code className="mx-1">client_secret</code> {t("mcpDocs.credDesc4")}{" "}
            <Link to="/profile" className="text-primary underline">
              {t("mcpDocs.credProfileLink")}
            </Link>{" "}
            {t("mcpDocs.credDesc5")}<strong>{t("mcpDocs.credWrite")}</strong>{t("mcpDocs.credDesc6")}
            <strong>{t("mcpDocs.credReadOnly")}</strong>{t("mcpDocs.credDesc7")}
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label={t("mcpDocs.endpointMcp")} value={mcpUrl} />
            <Field label={t("mcpDocs.tokenEndpoint")} value={tokenUrl} />
            <Field label={t("mcpDocs.clientIdLabel")} value={clientId} />
            <Field label="client_secret" value={t("mcpDocs.clientSecretValue")} />
          </div>
        </CardContent>
      </Card>

      {/* How auth works */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <ShieldCheck className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("mcpDocs.howAuth")}</h2>
          </div>
          <ul className="text-sm text-muted-foreground mt-2 space-y-2 list-disc pl-5">
            <li>
              <strong>{t("mcpDocs.authDiscoveryLabel")}</strong> {t("mcpDocs.authDiscovery1")}{" "}
              <code>401</code> {t("mcpDocs.authDiscovery2")}
              <code className="mx-1">WWW-Authenticate</code>{t("mcpDocs.authDiscovery3")}
              <code>/.well-known/oauth-protected-resource</code>{t("mcpDocs.authDiscovery4")}
              <code className="mx-1">/.well-known/oauth-authorization-server</code>
              {t("mcpDocs.authDiscovery5")}
            </li>
            <li>
              <strong>{t("mcpDocs.authExchangeLabel")}</strong> {t("mcpDocs.authExchange1")}
              <code className="mx-1">client_id</code> +
              <code className="mx-1">client_secret</code> (grant
              <code className="mx-1">client_credentials</code>{t("mcpDocs.authExchange3")}{" "}
              <em>access token</em> {t("mcpDocs.authExchange4")}
            </li>
            <li>
              <strong>{t("mcpDocs.authShortcutLabel")}</strong> {t("mcpDocs.authShortcut1")}{" "}
              <code>Authorization: Bearer sm_pat_…</code> {t("mcpDocs.authShortcut2")}
            </li>
          </ul>
        </CardContent>
      </Card>

      {/* Claude Code */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <Terminal className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Claude Code (CLI)</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            {t("mcpDocs.claudeCodeDesc")}
          </p>
          <Code>{`claude mcp add --transport http secmatrix ${mcpUrl} \\
  --header "Authorization: Bearer sm_pat_SEU_TOKEN"`}</Code>
        </CardContent>
      </Card>

      {/* Claude Desktop / claude.ai */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <Bot className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Claude Desktop / claude.ai</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            {t("mcpDocs.desktopDesc1")} <em>Settings → Connectors → Add custom connector</em>{t("mcpDocs.desktopDesc2")}
            <code className="mx-1">client_id</code> {t("mcpDocs.desktopDesc3")}
            <code className="mx-1">client_secret</code>.
          </p>
          <Field label={t("mcpDocs.mcpServerUrl")} value={mcpUrl} />
          <p className="text-xs text-muted-foreground mt-3">
            {t("mcpDocs.desktopManual")}
            <code className="mx-1">claude_desktop_config.json</code>:
          </p>
          <Code>{`{
  "mcpServers": {
    "secmatrix": {
      "type": "http",
      "url": "${mcpUrl}",
      "headers": { "Authorization": "Bearer sm_pat_SEU_TOKEN" }
    }
  }
}`}</Code>
        </CardContent>
      </Card>

      {/* ChatGPT */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <Bot className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">ChatGPT</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            {t("mcpDocs.chatgptDesc1")} <em>Settings → Connectors → Create</em>{t("mcpDocs.chatgptDesc2")}{" "}
            <code>client_id</code> {t("mcpDocs.chatgptDesc3")}
            <code className="mx-1">client_secret</code>.
          </p>
          <Field label={t("mcpDocs.mcpServerUrl")} value={mcpUrl} />
        </CardContent>
      </Card>

      {/* Generic / obtain token manually */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <Terminal className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("mcpDocs.otherClients")}</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            {t("mcpDocs.otherDesc")}
          </p>
          <Code>{`curl -s ${tokenUrl} \\
  -d grant_type=client_credentials \\
  -d client_id=${clientId} \\
  -d client_secret=sm_pat_SEU_TOKEN`}</Code>
          <p className="text-xs text-muted-foreground mt-2">
            {t("mcpDocs.respDesc1")} <code>access_token</code> {t("mcpDocs.respDesc2")}
            <code className="mx-1">expires_in</code>{t("mcpDocs.respDesc3")}
            <code className="mx-1">Authorization: Bearer …</code>{t("mcpDocs.respDesc4")}
          </p>
        </CardContent>
      </Card>

      {/* What is exposed */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Boxes className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">{t("mcpDocs.exposed")}</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-3">
            {t("mcpDocs.exposedDesc")}
          </p>
          <div className="grid gap-2 sm:grid-cols-2 text-sm">
            <div>{t("mcpDocs.exposedCompanies")}</div>
            <div>{t("mcpDocs.exposedTests")}</div>
            <div>{t("mcpDocs.exposedActivities")}</div>
            <div>{t("mcpDocs.exposedTestTypes")}</div>
            <div>{t("mcpDocs.exposedReports")}</div>
            <div>{t("mcpDocs.exposedFrameworks")} <span className="text-muted-foreground">{t("mcpDocs.readOnly")}</span></div>
            <div>{t("mcpDocs.exposedThemes")} <span className="text-muted-foreground">{t("mcpDocs.readOnly")}</span></div>
          </div>
        </CardContent>
      </Card>

      {/* Security */}
      <Card className="mb-6 border-amber-500/30">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Lock className="h-5 w-5 text-amber-500" />
            <h2 className="text-lg font-semibold">{t("mcpDocs.security")}</h2>
          </div>
          <ul className="text-sm text-muted-foreground mt-2 space-y-1.5 list-disc pl-5">
            <li>
              {t("mcpDocs.sec1a")}<strong>{t("mcpDocs.sec1Strong")}</strong>{t("mcpDocs.sec1b")}
            </li>
            <li>
              {t("mcpDocs.sec2a")}<strong>{t("mcpDocs.sec2Strong")}</strong>{t("mcpDocs.sec2b")}
            </li>
            <li>
              <strong>{t("mcpDocs.sec3Strong")}</strong>{t("mcpDocs.sec3b")}
            </li>
            <li>{t("mcpDocs.sec4")}</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
