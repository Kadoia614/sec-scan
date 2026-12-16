import React, { useState, useEffect, useCallback } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import {
  Plus,
  Pencil,
  Trash2,
  Users,
  ShieldCheck,
  Building2,
  Ban,
  Lock,
  Unlock,
} from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

function ConfirmModal({ icon: Icon, iconBg, iconColor, title, message, confirmLabel, confirmVariant, onClose, onConfirm }) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);

  const handleConfirm = async () => {
    setLoading(true);
    try {
      await onConfirm();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-card rounded-2xl shadow-xl w-full max-w-sm mx-4 animate-fade-in border border-border">
        <div className="p-6 text-center">
          <div className={`mx-auto w-12 h-12 rounded-full ${iconBg} flex items-center justify-center mb-4`}>
            <Icon className={`h-5 w-5 ${iconColor}`} />
          </div>
          <h2 className="text-lg font-semibold mb-2">{title}</h2>
          <p className="text-sm text-muted-foreground mb-6">{message}</p>
          <div className="flex justify-center gap-3">
            <Button variant="outline" onClick={onClose}>
              {t("common.cancel")}
            </Button>
            <Button
              variant={confirmVariant || "default"}
              onClick={handleConfirm}
              loading={loading}
            >
              {confirmLabel}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function UsersList() {
  const { t } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [deletingUser, setDeletingUser] = useState(null);
  const [togglingUser, setTogglingUser] = useState(null);

  const canAccess = user?.is_admin || user?.is_company_admin;

  const fetchUsers = useCallback(async () => {
    try {
      const res = await api.get("/api/users/");
      setUsers(res.data);
    } catch {
      // handle error
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (canAccess) fetchUsers();
  }, [fetchUsers, canAccess]);

  if (!canAccess) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleDeleted = () => {
    setDeletingUser(null);
    fetchUsers();
  };

  const handleToggled = () => {
    setTogglingUser(null);
    fetchUsers();
  };

  return (
    <div className="animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight">{t("users.listTitle")}</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {t("users.listSubtitle")}
          </p>
        </div>
        <Button onClick={() => navigate("/users/new")} className="self-start sm:self-auto">
          <Plus className="h-4 w-4 mr-2" />
          {t("users.new")}
        </Button>
      </div>

      <Card>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
            </div>
          ) : users.length === 0 ? (
            <div className="text-center py-12">
              <Users className="h-10 w-10 text-muted-foreground/40 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground">
                {t("users.empty")}
              </p>
            </div>
          ) : (
            <>
            {/* Mobile card layout */}
            <div className="md:hidden divide-y divide-border">
              {users.map((u) => {
                const fullName = [u.first_name, u.last_name].filter(Boolean).join(" ") || "—";
                return (
                  <div key={u.user_id} className="p-4 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-medium text-sm flex items-center gap-2">
                          {fullName}
                          {u.is_admin && <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />}
                          {u.is_company_admin && <Building2 className="h-3.5 w-3.5 text-blue-500" />}
                          {!u.is_active && <Ban className="h-3.5 w-3.5 text-red-500" />}
                        </div>
                        <div className="text-xs text-muted-foreground mt-0.5">{u.email}</div>
                        {u.company_name && (
                          <div className="text-xs text-muted-foreground mt-0.5">{u.company_name}</div>
                        )}
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <button
                          onClick={() => navigate(`/users/${u.user_id}/edit`)}
                          className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        {u.user_id !== user?.user_id && (
                          <>
                            <button
                              onClick={() => setTogglingUser(u)}
                              className={`p-1.5 rounded transition-colors ${
                                u.is_active
                                  ? "hover:bg-amber-50 dark:hover:bg-amber-900/20 text-muted-foreground hover:text-amber-600"
                                  : "hover:bg-emerald-50 dark:hover:bg-emerald-900/20 text-muted-foreground hover:text-emerald-600"
                              }`}
                            >
                              {u.is_active ? <Lock className="h-4 w-4" /> : <Unlock className="h-4 w-4" />}
                            </button>
                            <button
                              onClick={() => setDeletingUser(u)}
                              className="p-1.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors text-muted-foreground hover:text-red-600"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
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
                    <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                      {t("common.name")}
                    </th>
                    <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                      {t("common.email")}
                    </th>
                    <th className="text-left px-4 py-3 font-medium text-muted-foreground">
                      {t("users.company")}
                    </th>
                    <th className="text-center px-4 py-3 font-medium text-muted-foreground">
                      {t("users.flags")}
                    </th>
                    <th className="text-right px-4 py-3 font-medium text-muted-foreground">
                      {t("common.actions")}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => {
                    const fullName = [u.first_name, u.last_name].filter(Boolean).join(" ") || "—";
                    return (
                      <tr
                        key={u.user_id}
                        className="border-b border-border last:border-0 hover:bg-muted/30 transition-colors"
                      >
                        <td className="px-4 py-3 font-medium">{fullName}</td>
                        <td className="px-4 py-3 text-muted-foreground">
                          {u.email}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground">
                          {u.company_name || "—"}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center justify-center gap-2">
                            {u.is_admin && (
                              <span title={t("users.systemAdmin")}>
                                <ShieldCheck className="h-4 w-4 text-emerald-500" />
                              </span>
                            )}
                            {u.is_company_admin && (
                              <span title={t("users.companyAdminTitle")}>
                                <Building2 className="h-4 w-4 text-blue-500" />
                              </span>
                            )}
                            {!u.is_active && (
                              <span title={t("users.blocked")}>
                                <Ban className="h-4 w-4 text-red-500" />
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => navigate(`/users/${u.user_id}/edit`)}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                              title={t("common.edit")}
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            {u.user_id !== user?.user_id && (
                              <>
                                <button
                                  onClick={() => setTogglingUser(u)}
                                  className={`p-1.5 rounded transition-colors ${
                                    u.is_active
                                      ? "hover:bg-amber-50 dark:hover:bg-amber-900/20 text-muted-foreground hover:text-amber-600"
                                      : "hover:bg-emerald-50 dark:hover:bg-emerald-900/20 text-muted-foreground hover:text-emerald-600"
                                  }`}
                                  title={u.is_active ? t("users.block") : t("users.unblock")}
                                >
                                  {u.is_active ? (
                                    <Lock className="h-4 w-4" />
                                  ) : (
                                    <Unlock className="h-4 w-4" />
                                  )}
                                </button>
                                <button
                                  onClick={() => setDeletingUser(u)}
                                  className="p-1.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors text-muted-foreground hover:text-red-600"
                                  title={t("common.delete")}
                                >
                                  <Trash2 className="h-4 w-4" />
                                </button>
                              </>
                            )}
                          </div>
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

      {deletingUser && (
        <ConfirmModal
          icon={Trash2}
          iconBg="bg-red-100 dark:bg-red-900/30"
          iconColor="text-red-600 dark:text-red-400"
          title={t("users.deleteTitle")}
          message={
            <>
              {t("users.deleteConfirmPrefix")}<strong>{deletingUser.email}</strong>{t("users.deleteConfirmSuffix")}
            </>
          }
          confirmLabel={t("common.delete")}
          confirmVariant="destructive"
          onClose={() => setDeletingUser(null)}
          onConfirm={async () => {
            await api.delete(`/api/users/${deletingUser.user_id}/`);
            handleDeleted();
          }}
        />
      )}

      {togglingUser && (
        <ConfirmModal
          icon={togglingUser.is_active ? Lock : Unlock}
          iconBg={
            togglingUser.is_active
              ? "bg-amber-100 dark:bg-amber-900/30"
              : "bg-emerald-100 dark:bg-emerald-900/30"
          }
          iconColor={
            togglingUser.is_active
              ? "text-amber-600 dark:text-amber-400"
              : "text-emerald-600 dark:text-emerald-400"
          }
          title={togglingUser.is_active ? t("users.blockTitle") : t("users.unblockTitle")}
          message={
            togglingUser.is_active ? (
              <>
                {t("users.blockConfirmPrefix")}<strong>{togglingUser.email}</strong>{t("users.blockConfirmSuffix")}
              </>
            ) : (
              <>
                {t("users.unblockConfirmPrefix")}<strong>{togglingUser.email}</strong>{t("users.unblockConfirmSuffix")}
              </>
            )
          }
          confirmLabel={togglingUser.is_active ? t("users.block") : t("users.unblock")}
          confirmVariant={togglingUser.is_active ? "destructive" : "default"}
          onClose={() => setTogglingUser(null)}
          onConfirm={async () => {
            await api.patch(`/api/users/${togglingUser.user_id}/toggle-active/`);
            handleToggled();
          }}
        />
      )}
    </div>
  );
}
