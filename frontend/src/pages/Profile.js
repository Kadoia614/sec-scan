import React, { useState, useEffect, useCallback } from "react";
import {
  User, Key, Plus, Trash2, Copy, Check, Eye, EyeOff, Loader2, AlertTriangle,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { DateTimeInput } from "components/ui/DateTimeInput";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

function RevokeTokenModal({ token, onClose, onConfirm }) {
  const [loading, setLoading] = useState(false);
  const handleRevoke = async () => {
    setLoading(true);
    try { await onConfirm(); } catch { setLoading(false); }
  };
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-card rounded-2xl shadow-xl w-full max-w-sm mx-4 animate-fade-in border border-border">
        <div className="p-6 text-center">
          <div className="mx-auto w-12 h-12 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mb-4">
            <Trash2 className="h-5 w-5 text-red-600 dark:text-red-400" />
          </div>
          <h2 className="text-lg font-semibold mb-2">Revogar token?</h2>
          <p className="text-sm text-muted-foreground mb-6">
            Tem certeza que deseja revogar <strong>{token.name}</strong>?
            Qualquer integração que utilize este token deixará de funcionar.
          </p>
          <div className="flex justify-center gap-3">
            <Button variant="outline" onClick={onClose}>Cancelar</Button>
            <Button variant="destructive" onClick={handleRevoke} disabled={loading}>
              {loading && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
              Revogar
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Profile() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState("profile");

  // Profile fields
  const [firstName, setFirstName] = useState(user?.first_name || "");
  const [lastName, setLastName] = useState(user?.last_name || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showCurrentPw, setShowCurrentPw] = useState(false);
  const [showNewPw, setShowNewPw] = useState(false);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileSuccess, setProfileSuccess] = useState("");
  const [profileError, setProfileError] = useState("");

  // PAT
  const [tokens, setTokens] = useState([]);
  const [tokensLoading, setTokensLoading] = useState(false);
  const [newTokenName, setNewTokenName] = useState("");
  const [newTokenAccess, setNewTokenAccess] = useState("read");
  const [newTokenExpiry, setNewTokenExpiry] = useState("");
  const [creatingToken, setCreatingToken] = useState(false);
  const [tokenError, setTokenError] = useState("");
  const [createdToken, setCreatedToken] = useState(null);
  const [copied, setCopied] = useState(false);
  const [revokingToken, setRevokingToken] = useState(null);

  const fetchTokens = useCallback(async () => {
    setTokensLoading(true);
    try {
      const res = await api.get("/api/profile/tokens/");
      setTokens(res.data);
    } catch { /* ignore */ }
    finally { setTokensLoading(false); }
  }, []);

  useEffect(() => {
    if (activeTab === "tokens") fetchTokens();
  }, [activeTab, fetchTokens]);

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileError("");
    setProfileSuccess("");

    if (newPassword && !currentPassword) {
      setProfileError("Informe a senha atual para alterar a senha.");
      return;
    }
    if (newPassword && newPassword !== confirmPassword) {
      setProfileError("A nova senha e a confirmação não conferem.");
      return;
    }

    setProfileLoading(true);
    try {
      const data = { first_name: firstName, last_name: lastName };
      if (newPassword) {
        data.current_password = currentPassword;
        data.new_password = newPassword;
        data.confirm_password = confirmPassword;
      }
      await api.put("/api/profile/", data);
      setProfileSuccess("Perfil atualizado com sucesso.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setTimeout(() => setProfileSuccess(""), 5000);
    } catch (err) {
      setProfileError(err.response?.data?.detail || "Erro ao atualizar perfil.");
    } finally {
      setProfileLoading(false);
    }
  };

  const handleCreateToken = async (e) => {
    e.preventDefault();
    setTokenError("");
    setCreatedToken(null);

    if (!newTokenName.trim()) {
      setTokenError("Informe um nome para o token.");
      return;
    }
    if (!newTokenExpiry) {
      setTokenError("Informe a data de validade.");
      return;
    }

    setCreatingToken(true);
    try {
      const res = await api.post("/api/profile/tokens/", {
        name: newTokenName.trim(),
        access: newTokenAccess,
        expires_at: new Date(newTokenExpiry + "T23:59:59").toISOString(),
      });
      setCreatedToken(res.data);
      setNewTokenName("");
      setNewTokenAccess("read");
      setNewTokenExpiry("");
      fetchTokens();
    } catch (err) {
      setTokenError(err.response?.data?.detail || "Erro ao criar token.");
    } finally {
      setCreatingToken(false);
    }
  };

  const handleRevokeToken = async (tokenId) => {
    try {
      await api.post(`/api/profile/tokens/${tokenId}/revoke/`);
      setRevokingToken(null);
      fetchTokens();
    } catch { /* ignore */ }
  };

  const handleCopy = (text) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const tabs = [
    { id: "profile", label: "Perfil" },
    { id: "tokens", label: "Tokens de Acesso" },
  ];

  return (
    <div className="animate-fade-in">
      <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">Minha Conta</h1>
      <p className="text-sm text-muted-foreground mb-6">
        Gerencie seus dados pessoais e tokens de acesso.
      </p>

      {/* Tabs */}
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

      {/* Tab: Profile */}
      {activeTab === "profile" && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <User className="h-5 w-5 text-muted-foreground" />
              <h2 className="text-lg font-semibold">Dados Pessoais</h2>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleProfileSave} className="space-y-4 max-w-lg">
              <div className="space-y-2">
                <Label>E-mail</Label>
                <Input value={user?.email || ""} disabled className="bg-muted" />
                <p className="text-xs text-muted-foreground">O e-mail não pode ser alterado.</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="first-name">Nome</Label>
                  <Input
                    id="first-name"
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    placeholder="Seu nome"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="last-name">Sobrenome</Label>
                  <Input
                    id="last-name"
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    placeholder="Seu sobrenome"
                  />
                </div>
              </div>

              <div className="border-t border-border pt-4 mt-4">
                <h3 className="text-sm font-semibold mb-3">Alterar Senha</h3>
                <div className="space-y-3">
                  <div className="space-y-2">
                    <Label htmlFor="current-pw">Senha Atual</Label>
                    <div className="relative">
                      <Input
                        id="current-pw"
                        type={showCurrentPw ? "text" : "password"}
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        placeholder="Sua senha atual"
                      />
                      <button
                        type="button"
                        onClick={() => setShowCurrentPw(!showCurrentPw)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      >
                        {showCurrentPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="new-pw">Nova Senha</Label>
                    <div className="relative">
                      <Input
                        id="new-pw"
                        type={showNewPw ? "text" : "password"}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="Nova senha (mín. 8 caracteres)"
                      />
                      <button
                        type="button"
                        onClick={() => setShowNewPw(!showNewPw)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      >
                        {showNewPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="confirm-pw">Confirmar Nova Senha</Label>
                    <Input
                      id="confirm-pw"
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Confirme a nova senha"
                    />
                  </div>
                </div>
              </div>

              {profileError && <p className="text-sm text-red-500">{profileError}</p>}
              {profileSuccess && <p className="text-sm text-emerald-500">{profileSuccess}</p>}

              <div className="flex justify-end pt-2">
                <Button type="submit" disabled={profileLoading}>
                  {profileLoading && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                  Salvar
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Tab: Tokens */}
      {activeTab === "tokens" && (
        <div className="space-y-6">
          {/* Create Token */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Plus className="h-5 w-5 text-muted-foreground" />
                <h2 className="text-lg font-semibold">Novo Token de Acesso</h2>
              </div>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateToken} className="space-y-4 max-w-lg">
                <div className="space-y-2">
                  <Label htmlFor="token-name">Nome</Label>
                  <Input
                    id="token-name"
                    value={newTokenName}
                    onChange={(e) => setNewTokenName(e.target.value)}
                    placeholder="Ex: Integração CI/CD"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="token-access">Permissão</Label>
                    <select
                      id="token-access"
                      value={newTokenAccess}
                      onChange={(e) => setNewTokenAccess(e.target.value)}
                      className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                    >
                      <option value="read">Somente leitura</option>
                      <option value="write">Leitura e escrita</option>
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="token-expiry">Validade</Label>
                    <DateTimeInput
                      id="token-expiry"
                      type="date"
                      value={newTokenExpiry}
                      onChange={(e) => setNewTokenExpiry(e.target.value)}
                      min={new Date().toISOString().split("T")[0]}
                    />
                  </div>
                </div>

                {tokenError && <p className="text-sm text-red-500">{tokenError}</p>}

                <div className="flex justify-end">
                  <Button type="submit" disabled={creatingToken}>
                    {creatingToken && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                    Criar Token
                  </Button>
                </div>
              </form>

              {/* Created token display */}
              {createdToken && (
                <div className="mt-4 p-4 rounded-lg border border-amber-500/30 bg-amber-500/5">
                  <div className="flex items-start gap-2 mb-3">
                    <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-semibold text-amber-500">
                        Copie o token agora — ele não será exibido novamente!
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Client ID: <code className="px-1 py-0.5 rounded bg-muted text-xs font-mono">{user?.user_id}</code>
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <code className="flex-1 px-3 py-2 rounded bg-muted border border-border font-mono text-xs break-all">
                      {createdToken.token}
                    </code>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleCopy(createdToken.token)}
                    >
                      {copied ? <Check className="h-4 w-4 text-emerald-500" /> : <Copy className="h-4 w-4" />}
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Token List */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Key className="h-5 w-5 text-muted-foreground" />
                <h2 className="text-lg font-semibold">Tokens Cadastrados</h2>
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Client ID: <code className="px-1.5 py-0.5 rounded bg-muted border border-border font-mono text-xs">{user?.user_id}</code>
              </p>
            </CardHeader>
            <CardContent className="p-0">
              {tokensLoading ? (
                <div className="flex justify-center py-8">
                  <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
                </div>
              ) : tokens.length === 0 ? (
                <div className="text-center py-8">
                  <Key className="h-8 w-8 text-muted-foreground/40 mx-auto mb-2" />
                  <p className="text-sm text-muted-foreground">Nenhum token cadastrado.</p>
                </div>
              ) : (
                <>
                {/* Mobile card layout */}
                <div className="md:hidden divide-y divide-border">
                  {tokens.map((t) => {
                    const isRevoked = t.revoked;
                    const isExpired = t.is_expired;
                    const isActive = !isRevoked && !isExpired;
                    return (
                      <div key={t.id} className="p-4 space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <div className="font-medium text-sm">{t.name}</div>
                            <div className="text-xs text-muted-foreground font-mono mt-0.5">{t.token_prefix}...</div>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            {isRevoked ? (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-red-500/10 text-red-400">Revogado</span>
                            ) : isExpired ? (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-muted text-muted-foreground">Expirado</span>
                            ) : (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-emerald-500/10 text-emerald-400">Ativo</span>
                            )}
                            {isActive && (
                              <button
                                onClick={() => setRevokingToken(t)}
                                className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-red-400"
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            )}
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <span className={`inline-flex items-center px-2 py-0.5 font-medium rounded ${
                            t.access === "write"
                              ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                              : "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                          }`}>
                            {t.access === "write" ? "Escrita" : "Leitura"}
                          </span>
                          <span className="text-muted-foreground font-mono">
                            Validade: {new Date(t.expires_at).toLocaleDateString("pt-BR")}
                          </span>
                          {t.last_used_at && (
                            <span className="text-muted-foreground">
                              Último uso: {new Date(t.last_used_at).toLocaleString("pt-BR")}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Desktop table layout */}
                <div className="hidden md:block overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border bg-muted/50">
                        <th className="text-left px-4 py-3 font-medium text-muted-foreground">Nome</th>
                        <th className="text-left px-4 py-3 font-medium text-muted-foreground">Token</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">Permissão</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">Validade</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">Status</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">Último Uso</th>
                        <th className="text-right px-4 py-3 font-medium text-muted-foreground">Ações</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tokens.map((t) => {
                        const isRevoked = t.revoked;
                        const isExpired = t.is_expired;
                        const isActive = !isRevoked && !isExpired;
                        return (
                          <tr key={t.id} className="border-b border-border last:border-0 hover:bg-muted/30">
                            <td className="px-4 py-3 font-medium">{t.name}</td>
                            <td className="px-4 py-3 text-muted-foreground font-mono text-xs">
                              {t.token_prefix}...
                            </td>
                            <td className="px-4 py-3 text-center">
                              <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded ${
                                t.access === "write"
                                  ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                                  : "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                              }`}>
                                {t.access === "write" ? "Escrita" : "Leitura"}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-center text-muted-foreground text-xs font-mono">
                              {new Date(t.expires_at).toLocaleDateString("pt-BR")}
                            </td>
                            <td className="px-4 py-3 text-center">
                              {isRevoked ? (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-red-500/10 text-red-400">
                                  Revogado
                                </span>
                              ) : isExpired ? (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-muted text-muted-foreground">
                                  Expirado
                                </span>
                              ) : (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-emerald-500/10 text-emerald-400">
                                  Ativo
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-3 text-center text-muted-foreground text-xs">
                              {t.last_used_at
                                ? new Date(t.last_used_at).toLocaleString("pt-BR")
                                : "—"}
                            </td>
                            <td className="px-4 py-3 text-right">
                              {isActive && (
                                <button
                                  onClick={() => setRevokingToken(t)}
                                  className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-red-400"
                                  title="Revogar"
                                >
                                  <Trash2 className="h-4 w-4" />
                                </button>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                </>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Revoke Confirmation Modal */}
      {revokingToken && (
        <RevokeTokenModal
          token={revokingToken}
          onClose={() => setRevokingToken(null)}
          onConfirm={() => handleRevokeToken(revokingToken.id)}
        />
      )}
    </div>
  );
}
