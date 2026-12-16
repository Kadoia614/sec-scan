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
import { useI18n } from "i18n";
import api from "lib/api";

function RevokeTokenModal({ token, onClose, onConfirm }) {
  const { t } = useI18n();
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
          <h2 className="text-lg font-semibold mb-2">{t("profile.revokeTitle")}</h2>
          <p className="text-sm text-muted-foreground mb-6">
            {t("profile.revokeConfirmPrefix")}<strong>{token.name}</strong>{t("profile.revokeConfirmSuffix")}
          </p>
          <div className="flex justify-center gap-3">
            <Button variant="outline" onClick={onClose}>{t("common.cancel")}</Button>
            <Button variant="destructive" onClick={handleRevoke} disabled={loading}>
              {loading && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
              {t("profile.revoke")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Profile() {
  const { t } = useI18n();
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
      setProfileError(t("profile.errCurrentPwRequired"));
      return;
    }
    if (newPassword && newPassword !== confirmPassword) {
      setProfileError(t("profile.errPwMismatch"));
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
      setProfileSuccess(t("profile.saveSuccess"));
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setTimeout(() => setProfileSuccess(""), 5000);
    } catch (err) {
      setProfileError(err.response?.data?.detail || t("profile.saveError"));
    } finally {
      setProfileLoading(false);
    }
  };

  const handleCreateToken = async (e) => {
    e.preventDefault();
    setTokenError("");
    setCreatedToken(null);

    if (!newTokenName.trim()) {
      setTokenError(t("profile.errTokenName"));
      return;
    }
    if (!newTokenExpiry) {
      setTokenError(t("profile.errTokenExpiry"));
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
      setTokenError(err.response?.data?.detail || t("profile.createTokenError"));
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
    { id: "profile", label: t("profile.tabProfile") },
    { id: "tokens", label: t("profile.tabTokens") },
  ];

  return (
    <div className="animate-fade-in">
      <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">{t("profile.title")}</h1>
      <p className="text-sm text-muted-foreground mb-6">
        {t("profile.subtitle")}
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
              <h2 className="text-lg font-semibold">{t("profile.personalData")}</h2>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleProfileSave} className="space-y-4 max-w-lg">
              <div className="space-y-2">
                <Label>{t("common.email")}</Label>
                <Input value={user?.email || ""} disabled className="bg-muted" />
                <p className="text-xs text-muted-foreground">{t("profile.emailLocked")}</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="first-name">{t("common.name")}</Label>
                  <Input
                    id="first-name"
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    placeholder={t("profile.firstNamePlaceholder")}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="last-name">{t("profile.lastName")}</Label>
                  <Input
                    id="last-name"
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    placeholder={t("profile.lastNamePlaceholder")}
                  />
                </div>
              </div>

              <div className="border-t border-border pt-4 mt-4">
                <h3 className="text-sm font-semibold mb-3">{t("profile.changePassword")}</h3>
                <div className="space-y-3">
                  <div className="space-y-2">
                    <Label htmlFor="current-pw">{t("profile.currentPassword")}</Label>
                    <div className="relative">
                      <Input
                        id="current-pw"
                        type={showCurrentPw ? "text" : "password"}
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        placeholder={t("profile.currentPasswordPlaceholder")}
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
                    <Label htmlFor="new-pw">{t("profile.newPassword")}</Label>
                    <div className="relative">
                      <Input
                        id="new-pw"
                        type={showNewPw ? "text" : "password"}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder={t("profile.newPasswordPlaceholder")}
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
                    <Label htmlFor="confirm-pw">{t("profile.confirmPassword")}</Label>
                    <Input
                      id="confirm-pw"
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder={t("profile.confirmPasswordPlaceholder")}
                    />
                  </div>
                </div>
              </div>

              {profileError && <p className="text-sm text-red-500">{profileError}</p>}
              {profileSuccess && <p className="text-sm text-emerald-500">{profileSuccess}</p>}

              <div className="flex justify-end pt-2">
                <Button type="submit" disabled={profileLoading}>
                  {profileLoading && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                  {t("common.save")}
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
                <h2 className="text-lg font-semibold">{t("profile.newToken")}</h2>
              </div>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateToken} className="space-y-4 max-w-lg">
                <div className="space-y-2">
                  <Label htmlFor="token-name">{t("common.name")}</Label>
                  <Input
                    id="token-name"
                    value={newTokenName}
                    onChange={(e) => setNewTokenName(e.target.value)}
                    placeholder={t("profile.tokenNamePlaceholder")}
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="token-access">{t("profile.permission")}</Label>
                    <select
                      id="token-access"
                      value={newTokenAccess}
                      onChange={(e) => setNewTokenAccess(e.target.value)}
                      className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                    >
                      <option value="read">{t("profile.accessRead")}</option>
                      <option value="write">{t("profile.accessWrite")}</option>
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="token-expiry">{t("profile.validity")}</Label>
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
                    {t("profile.createToken")}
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
                        {t("profile.tokenCopyWarning")}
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
                <h2 className="text-lg font-semibold">{t("profile.registeredTokens")}</h2>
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
                  <p className="text-sm text-muted-foreground">{t("profile.noTokens")}</p>
                </div>
              ) : (
                <>
                {/* Mobile card layout */}
                <div className="md:hidden divide-y divide-border">
                  {tokens.map((tok) => {
                    const isRevoked = tok.revoked;
                    const isExpired = tok.is_expired;
                    const isActive = !isRevoked && !isExpired;
                    return (
                      <div key={tok.id} className="p-4 space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <div className="font-medium text-sm">{tok.name}</div>
                            <div className="text-xs text-muted-foreground font-mono mt-0.5">{tok.token_prefix}...</div>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            {isRevoked ? (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-red-500/10 text-red-400">{t("profile.statusRevoked")}</span>
                            ) : isExpired ? (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-muted text-muted-foreground">{t("profile.statusExpired")}</span>
                            ) : (
                              <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-emerald-500/10 text-emerald-400">{t("profile.statusActive")}</span>
                            )}
                            {isActive && (
                              <button
                                onClick={() => setRevokingToken(tok)}
                                className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-red-400"
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            )}
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <span className={`inline-flex items-center px-2 py-0.5 font-medium rounded ${
                            tok.access === "write"
                              ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                              : "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                          }`}>
                            {tok.access === "write" ? t("profile.accessWriteShort") : t("profile.accessReadShort")}
                          </span>
                          <span className="text-muted-foreground font-mono">
                            {t("profile.validityLabel")} {new Date(tok.expires_at).toLocaleDateString("pt-BR")}
                          </span>
                          {tok.last_used_at && (
                            <span className="text-muted-foreground">
                              {t("profile.lastUsedMobile")} {new Date(tok.last_used_at).toLocaleString("pt-BR")}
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
                        <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("common.name")}</th>
                        <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("profile.token")}</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">{t("profile.permission")}</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">{t("profile.validity")}</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">{t("common.status")}</th>
                        <th className="text-center px-4 py-3 font-medium text-muted-foreground">{t("profile.lastUsed")}</th>
                        <th className="text-right px-4 py-3 font-medium text-muted-foreground">{t("common.actions")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tokens.map((tok) => {
                        const isRevoked = tok.revoked;
                        const isExpired = tok.is_expired;
                        const isActive = !isRevoked && !isExpired;
                        return (
                          <tr key={tok.id} className="border-b border-border last:border-0 hover:bg-muted/30">
                            <td className="px-4 py-3 font-medium">{tok.name}</td>
                            <td className="px-4 py-3 text-muted-foreground font-mono text-xs">
                              {tok.token_prefix}...
                            </td>
                            <td className="px-4 py-3 text-center">
                              <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded ${
                                tok.access === "write"
                                  ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                                  : "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                              }`}>
                                {tok.access === "write" ? t("profile.accessWriteShort") : t("profile.accessReadShort")}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-center text-muted-foreground text-xs font-mono">
                              {new Date(tok.expires_at).toLocaleDateString("pt-BR")}
                            </td>
                            <td className="px-4 py-3 text-center">
                              {isRevoked ? (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-red-500/10 text-red-400">
                                  {t("profile.statusRevoked")}
                                </span>
                              ) : isExpired ? (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-muted text-muted-foreground">
                                  {t("profile.statusExpired")}
                                </span>
                              ) : (
                                <span className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded bg-emerald-500/10 text-emerald-400">
                                  {t("profile.statusActive")}
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-3 text-center text-muted-foreground text-xs">
                              {tok.last_used_at
                                ? new Date(tok.last_used_at).toLocaleString("pt-BR")
                                : "—"}
                            </td>
                            <td className="px-4 py-3 text-right">
                              {isActive && (
                                <button
                                  onClick={() => setRevokingToken(tok)}
                                  className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-red-400"
                                  title={t("profile.revoke")}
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
