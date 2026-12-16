import React, { useState, useEffect, useCallback } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Plus, Pencil, Trash2, Copy, Star, Palette } from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

function DeleteConfirmModal({ theme, onClose, onConfirm }) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleDelete = async () => {
    setLoading(true);
    setError("");
    try {
      await api.delete(`/api/report-themes/${theme.id}/`);
      onConfirm();
    } catch (e) {
      setError(e?.response?.data?.detail || t("theme.deleteError"));
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-card rounded-2xl shadow-xl w-full max-w-sm mx-4 animate-fade-in border border-border">
        <div className="p-6 text-center">
          <div className="mx-auto w-12 h-12 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mb-4">
            <Trash2 className="h-5 w-5 text-red-600 dark:text-red-400" />
          </div>
          <h2 className="text-lg font-semibold mb-2">{t("theme.deleteTitle")}</h2>
          <p className="text-sm text-muted-foreground mb-4">
            {t("theme.deleteConfirmBefore")} <strong>{theme.name}</strong>
            {t("theme.deleteConfirmAfter")}
          </p>
          {error && <p className="text-sm text-red-500 mb-4">{error}</p>}
          <div className="flex justify-center gap-3">
            <Button variant="outline" onClick={onClose}>
              {t("common.cancel")}
            </Button>
            <Button variant="destructive" onClick={handleDelete} loading={loading}>
              {t("common.delete")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ReportThemes() {
  const { t, tf } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [themes, setThemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [deletingTheme, setDeletingTheme] = useState(null);
  const [busyId, setBusyId] = useState(null);

  const fetchThemes = useCallback(async () => {
    try {
      const res = await api.get("/api/report-themes/");
      setThemes(res.data || []);
    } catch {
      // handle error
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user?.is_admin) fetchThemes();
  }, [fetchThemes, user]);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleDeleted = () => {
    setDeletingTheme(null);
    fetchThemes();
  };

  const duplicate = async (theme) => {
    setBusyId(theme.id);
    try {
      const { id, created, updated, is_default, name, ...rest } = theme;
      await api.post("/api/report-themes/", {
        ...rest,
        name: tf("theme.copyName", { name }),
        is_default: false,
      });
      await fetchThemes();
    } catch {
      // handle error
    } finally {
      setBusyId(null);
    }
  };

  const Swatch = ({ color }) => (
    <span
      className="inline-block w-4 h-4 rounded border border-border align-middle"
      style={{ backgroundColor: color }}
      title={color}
    />
  );

  return (
    <div className="animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
            {t("theme.pageTitle")}
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            {t("theme.pageSubtitle")}
          </p>
        </div>
        <Button
          onClick={() => navigate("/admin/report-themes/new")}
          className="self-start sm:self-auto"
        >
          <Plus className="h-4 w-4 mr-2" />
          {t("theme.newTheme")}
        </Button>
      </div>

      <Card>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
            </div>
          ) : themes.length === 0 ? (
            <div className="text-center py-12">
              <Palette className="h-10 w-10 text-muted-foreground/40 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground">
                {t("theme.empty")}
              </p>
            </div>
          ) : (
            <>
              {/* Mobile card layout */}
              <div className="md:hidden divide-y divide-border">
                {themes.map((thm) => (
                  <div key={thm.id} className="p-4 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <button
                        onClick={() => navigate(`/admin/report-themes/${thm.id}/edit`)}
                        className="font-medium text-sm hover:text-primary hover:underline transition-colors text-left truncate block"
                      >
                        {thm.name}
                        {thm.is_default && (
                          <Star className="inline w-3.5 h-3.5 ml-1.5 fill-current align-middle" />
                        )}
                      </button>
                      <div className="flex items-center gap-1 mt-1.5">
                        <Swatch color={thm.color_primary} />
                        <Swatch color={thm.color_cover_bg} />
                        <Swatch color={thm.color_cover_accent} />
                      </div>
                    </div>
                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        onClick={() => duplicate(thm)}
                        disabled={busyId === thm.id}
                        className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                        title={t("theme.duplicate")}
                      >
                        <Copy className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => navigate(`/admin/report-themes/${thm.id}/edit`)}
                        className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                        title={t("common.edit")}
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                      {!thm.is_default && (
                        <button
                          onClick={() => setDeletingTheme(thm)}
                          className="p-1.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors text-muted-foreground hover:text-red-600"
                          title={t("common.delete")}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Desktop table layout */}
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border bg-muted/50">
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("common.name")}</th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("theme.colors")}</th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("theme.default")}</th>
                      <th className="text-left px-4 py-3 font-medium text-muted-foreground">{t("common.createdAt")}</th>
                      <th className="text-right px-4 py-3 font-medium text-muted-foreground">{t("common.actions")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {themes.map((thm) => (
                      <tr
                        key={thm.id}
                        className="border-b border-border last:border-0 hover:bg-muted/30 transition-colors"
                      >
                        <td className="px-4 py-3 font-medium">
                          <button
                            onClick={() => navigate(`/admin/report-themes/${thm.id}/edit`)}
                            className="hover:text-primary hover:underline transition-colors text-left"
                          >
                            {thm.name}
                          </button>
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1">
                            <Swatch color={thm.color_primary} />
                            <Swatch color={thm.color_cover_bg} />
                            <Swatch color={thm.color_cover_accent} />
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          {thm.is_default ? (
                            <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-600">
                              <Star className="w-3.5 h-3.5 fill-current" /> {t("theme.default")}
                            </span>
                          ) : (
                            <span className="text-xs text-muted-foreground">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground">
                          {thm.created
                            ? new Date(thm.created).toLocaleDateString("pt-BR")
                            : "—"}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => duplicate(thm)}
                              disabled={busyId === thm.id}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground disabled:opacity-50"
                              title={t("theme.duplicate")}
                            >
                              <Copy className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => navigate(`/admin/report-themes/${thm.id}/edit`)}
                              className="p-1.5 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                              title={t("common.edit")}
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            {!thm.is_default && (
                              <button
                                onClick={() => setDeletingTheme(thm)}
                                className="p-1.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors text-muted-foreground hover:text-red-600"
                                title={t("common.delete")}
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      {deletingTheme && (
        <DeleteConfirmModal
          theme={deletingTheme}
          onClose={() => setDeletingTheme(null)}
          onConfirm={handleDeleted}
        />
      )}
    </div>
  );
}
