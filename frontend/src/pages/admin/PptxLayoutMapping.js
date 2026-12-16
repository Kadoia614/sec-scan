import React, { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate, Navigate } from "react-router-dom";
import {
  ArrowLeft,
  Save,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Image,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

export default function PptxLayoutMapping() {
  const { t, tf } = useI18n();
  const { id, componentType } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [layout, setLayout] = useState(null);
  const [componentLabel, setComponentLabel] = useState("");
  const [availableFields, setAvailableFields] = useState([]);
  const [mappings, setMappings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const fetchData = useCallback(async () => {
    try {
      const [templateRes, typesRes, placeholdersRes] = await Promise.all([
        api.get(`/api/pptx-templates/${id}/`),
        api.get("/api/pptx-component-types/"),
        api.get(`/api/pptx-templates/${id}/component-mappings/${componentType}/placeholders/`),
      ]);

      // Find the component mapping and its layout
      const cm = (templateRes.data.component_mappings || []).find(
        (m) => m.component_type === componentType
      );
      if (cm) {
        const layoutObj = (templateRes.data.slide_layouts || []).find(
          (l) => l.id === cm.slide_layout
        );
        setLayout(layoutObj || null);
      }

      const ct = typesRes.data.find((item) => item.component_type === componentType);
      setComponentLabel(ct?.label || componentType);
      setAvailableFields(ct?.available_data_fields || []);
      setMappings(placeholdersRes.data.map((m) => ({ ...m })));
    } catch {
      setError(t("pptx.loadMappingError"));
    } finally {
      setLoading(false);
    }
  }, [id, componentType, t]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleDataFieldChange = (mappingId, dataField) => {
    setMappings((prev) =>
      prev.map((m) =>
        m.id === mappingId ? { ...m, data_field: dataField } : m
      )
    );
  };

  const handleSave = async () => {
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const payload = {
        mappings: mappings.map((m) => ({
          id: m.id,
          data_field: m.data_field || "",
        })),
      };
      const res = await api.put(
        `/api/pptx-templates/${id}/component-mappings/${componentType}/placeholders/`,
        payload
      );
      setMappings(res.data.map((m) => ({ ...m })));
      setSuccess(t("pptx.mappingsSaved"));
    } catch {
      setError(t("pptx.mappingsSaveError"));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <button
          onClick={() => navigate(`/admin/pptx-templates/${id}`)}
          className="p-2 rounded-md hover:bg-muted transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <div className="flex-1">
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
            {t("pptx.placeholderMapping")}
          </h1>
          <p className="text-sm text-muted-foreground">
            {layout ? `${layout.master_name} → ${layout.layout_name}` : ""}
            <span className="ml-2 px-2 py-0.5 rounded bg-primary/10 text-primary text-xs font-medium">
              {componentLabel}
            </span>
          </p>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
        >
          {saving ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Save className="h-4 w-4" />
          )}
          {saving ? t("common.saving") : t("common.save")}
        </button>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-center gap-2">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          {error}
        </div>
      )}

      {success && (
        <div className="mb-4 p-3 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-sm flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 flex-shrink-0" />
          {success}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Thumbnail */}
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold">{t("pptx.layoutPreview")}</h2>
          </CardHeader>
          <CardContent>
            <div className="aspect-video bg-muted/50 rounded-md flex items-center justify-center overflow-hidden">
              {layout?.thumbnail_base64 ? (
                <img
                  src={layout.thumbnail_base64}
                  alt={layout.layout_name}
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="text-center">
                  <Image className="h-12 w-12 text-muted-foreground/30 mx-auto mb-2" />
                  <p className="text-xs text-muted-foreground">
                    {t("pptx.noPreview")}
                  </p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Right: Mappings Table */}
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold">
              {tf("pptx.placeholdersCount", { n: mappings.length })}
            </h2>
          </CardHeader>
          <CardContent>
            {mappings.length === 0 ? (
              <p className="text-sm text-muted-foreground text-center py-4">
                {t("pptx.noPlaceholders")}
              </p>
            ) : (
              <div className="space-y-3">
                {mappings.map((mapping) => (
                  <div
                    key={mapping.id}
                    className="flex items-center gap-3 p-3 rounded-md border border-border"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium truncate">
                        {mapping.placeholder_name || tf("pptx.placeholderN", { n: mapping.placeholder_idx })}
                      </div>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-xs text-muted-foreground">
                          IDX: {mapping.placeholder_idx}
                        </span>
                        <span className="text-xs px-1.5 py-0.5 rounded bg-muted text-muted-foreground">
                          {mapping.placeholder_type}
                        </span>
                      </div>
                    </div>
                    <div className="w-48">
                      <select
                        value={mapping.data_field || ""}
                        onChange={(e) =>
                          handleDataFieldChange(mapping.id, e.target.value)
                        }
                        className="w-full rounded-md border border-input bg-background px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-ring"
                      >
                        <option value="">{t("pptx.notMapped")}</option>
                        {availableFields.map((field) => (
                          <option key={field} value={field}>
                            {field}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
