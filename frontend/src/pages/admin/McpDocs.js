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

function CopyButton({ text }) {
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
      title="Copiar"
    >
      {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? "Copiado" : "Copiar"}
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
  const { user } = useAuth();

  const base = useMemo(() => window.location.origin, []);
  const mcpUrl = `${base}/mcp`;
  const tokenUrl = `${base}/mcp/token`;
  const clientId = user?.user_id || "<seu-user-id>";

  return (
    <div className="animate-fade-in max-w-4xl">
      <div className="mb-6">
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight flex items-center gap-2">
          <Plug className="h-6 w-6" /> MCP Docs
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Conecte agentes de IA (Claude, ChatGPT e outros) ao SecMatrix via MCP
          (Model Context Protocol). O acesso é 100% autenticado e respeita
          exatamente as permissões do seu usuário.
        </p>
      </div>

      {/* Credentials */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <KeyRound className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Suas credenciais</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            A autenticação usa as <strong>mesmas credenciais da API</strong>: o
            <code className="mx-1">client_id</code> é o seu ID de usuário e o
            <code className="mx-1">client_secret</code> é um Personal Access Token
            (PAT). Crie um token na página{" "}
            <Link to="/profile" className="text-primary underline">
              Perfil → Tokens de acesso
            </Link>{" "}
            — use um token <strong>de escrita</strong> para permitir alterações, ou
            <strong> somente leitura</strong> para apenas consultar.
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Endpoint MCP" value={mcpUrl} />
            <Field label="Token endpoint (OAuth)" value={tokenUrl} />
            <Field label="client_id (seu user id)" value={clientId} />
            <Field label="client_secret" value="<seu Personal Access Token>" />
          </div>
        </CardContent>
      </Card>

      {/* How auth works */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <ShieldCheck className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Como a autenticação funciona</h2>
          </div>
          <ul className="text-sm text-muted-foreground mt-2 space-y-2 list-disc pl-5">
            <li>
              <strong>Descoberta automática:</strong> uma chamada não autenticada
              ao endpoint MCP responde <code>401</code> com um cabeçalho
              <code className="mx-1">WWW-Authenticate</code> apontando para os
              metadados OAuth (<code>/.well-known/oauth-protected-resource</code> e
              <code className="mx-1">/.well-known/oauth-authorization-server</code>).
              Clientes compatíveis descobrem tudo sozinhos.
            </li>
            <li>
              <strong>Troca de credenciais:</strong> o cliente envia
              <code className="mx-1">client_id</code> +
              <code className="mx-1">client_secret</code> (grant
              <code className="mx-1">client_credentials</code>) ao token endpoint e
              recebe um <em>access token</em> Bearer. Sem necessidade de
              pré-registro do cliente.
            </li>
            <li>
              <strong>Atalho (header fixo):</strong> clientes que aceitam um header
              fixo podem enviar o próprio PAT como{" "}
              <code>Authorization: Bearer sm_pat_…</code> diretamente, sem o passo
              de troca.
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
            Forma mais simples — PAT como header Bearer:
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
            Em <em>Settings → Connectors → Add custom connector</em>, informe a URL
            do servidor MCP. Quando pedir autenticação OAuth, use o seu
            <code className="mx-1">client_id</code> e o PAT como
            <code className="mx-1">client_secret</code>.
          </p>
          <Field label="URL do servidor MCP" value={mcpUrl} />
          <p className="text-xs text-muted-foreground mt-3">
            Alternativamente, para configuração manual via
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
            Em <em>Settings → Connectors → Create</em> (modo desenvolvedor /
            conectores personalizados), informe a URL do MCP e selecione
            autenticação OAuth. Use o <code>client_id</code> e o PAT como
            <code className="mx-1">client_secret</code>.
          </p>
          <Field label="URL do servidor MCP" value={mcpUrl} />
        </CardContent>
      </Card>

      {/* Generic / obtain token manually */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <Terminal className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Outros clientes / token manual</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            Para obter um access token manualmente (grant client_credentials):
          </p>
          <Code>{`curl -s ${tokenUrl} \\
  -d grant_type=client_credentials \\
  -d client_id=${clientId} \\
  -d client_secret=sm_pat_SEU_TOKEN`}</Code>
          <p className="text-xs text-muted-foreground mt-2">
            A resposta traz <code>access_token</code> (Bearer) e
            <code className="mx-1">expires_in</code>. Use-o no header
            <code className="mx-1">Authorization: Bearer …</code> das chamadas ao
            endpoint MCP.
          </p>
        </CardContent>
      </Card>

      {/* What is exposed */}
      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Boxes className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">O que o agente pode acessar</h2>
          </div>
          <p className="text-sm text-muted-foreground mb-3">
            O MCP expõe as mesmas ações da API, limitado aos recursos abaixo e
            sempre com as permissões do seu usuário:
          </p>
          <div className="grid gap-2 sm:grid-cols-2 text-sm">
            <div>✅ Empresas</div>
            <div>✅ Testes</div>
            <div>✅ Apontamentos (e evidências)</div>
            <div>✅ Tipos de teste</div>
            <div>✅ Relatórios (PDF / PPTX)</div>
            <div>✅ Frameworks <span className="text-muted-foreground">(somente leitura)</span></div>
            <div>✅ Temas de relatório <span className="text-muted-foreground">(somente leitura)</span></div>
          </div>
        </CardContent>
      </Card>

      {/* Security */}
      <Card className="mb-6 border-amber-500/30">
        <CardContent className="p-5">
          <div className="flex items-center gap-2 mb-1">
            <Lock className="h-5 w-5 text-amber-500" />
            <h2 className="text-lg font-semibold">Segurança</h2>
          </div>
          <ul className="text-sm text-muted-foreground mt-2 space-y-1.5 list-disc pl-5">
            <li>
              Tokens <strong>somente leitura</strong> só enxergam ferramentas de
              leitura; ações de escrita exigem um token de escrita.
            </li>
            <li>
              O agente herda <strong>exatamente</strong> as permissões do seu
              usuário — não vê nada além do que você já vê na aplicação.
            </li>
            <li>
              <strong>Não</strong> é possível acessar gerenciamento de usuários,
              configurações do ChatGPT ou o sistema de Backup via MCP.
            </li>
            <li>Revogue um token a qualquer momento em Perfil → Tokens de acesso.</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
