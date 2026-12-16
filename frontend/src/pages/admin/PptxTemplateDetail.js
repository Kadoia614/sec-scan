import React, { useState, useEffect, useCallback, useRef } from "react";
import { createPortal } from "react-dom";
import { useParams, useNavigate, Navigate } from "react-router-dom";
import {
  ArrowLeft,
  FileSliders,
  Settings,
  RefreshCw,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Image,
  Check,
  X,
  Save,
  Plus,
  Trash2,
  GripVertical,
  ArrowUp,
  ArrowDown,
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

export default function PptxTemplateDetail() {
  const { t, tf } = useI18n();
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [template, setTemplate] = useState(null);
  const [componentTypes, setComponentTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [activeComponent, setActiveComponent] = useState(null);

  // Placeholder mapping modal state
  const [phModal, setPhModal] = useState(null); // { componentType, label, layout }
  const [phMappings, setPhMappings] = useState([]);
  const [phFields, setPhFields] = useState([]);
  const [phLoading, setPhLoading] = useState(false);
  const [phSaving, setPhSaving] = useState(false);
  const [phSuccess, setPhSuccess] = useState("");

  const fetchData = useCallback(async () => {
    try {
      const [templateRes, typesRes] = await Promise.all([
        api.get(`/api/pptx-templates/${id}/`),
        api.get("/api/pptx-component-types/"),
      ]);
      setTemplate(templateRes.data);
      setComponentTypes(typesRes.data);
    } catch {
      setError(t("pptx.loadTemplateError"));
    } finally {
      setLoading(false);
    }
  }, [id, t]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Poll while template is not yet parsed
  const pollingRef = useRef(null);
  useEffect(() => {
    if (template && !template.parsed) {
      pollingRef.current = setInterval(async () => {
        try {
          const res = await api.get(`/api/pptx-templates/${id}/`);
          setTemplate(res.data);
          if (res.data.parsed) {
            clearInterval(pollingRef.current);
            pollingRef.current = null;
          }
        } catch {
          // ignore polling errors
        }
      }, 3000);
    }
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
        pollingRef.current = null;
      }
    };
  }, [template?.parsed, id]);

  // Auto-select first component on load
  useEffect(() => {
    if (componentTypes.length > 0 && !activeComponent) {
      setActiveComponent(componentTypes[0].component_type);
    }
  }, [componentTypes, activeComponent]);

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSelectLayout = async (layoutId) => {
    setSaving(true);
    setError("");
    try {
      const isMulti = activeComponent?.startsWith("pentest_type_");
      const currentMulti = assignedMultiMap[activeComponent] || [];
      await api.post(`/api/pptx-templates/${id}/component-mappings/`, {
        component_type: activeComponent,
        slide_layout_id: layoutId,
        order: isMulti ? currentMulti.length : 0,
      });
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError(t("pptx.assignLayoutError"));
    } finally {
      setSaving(false);
    }
  };

  const handleClearLayout = async (mappingId) => {
    setSaving(true);
    setError("");
    try {
      const url = mappingId
        ? `/api/pptx-templates/${id}/component-mappings/${activeComponent}/?mapping_id=${mappingId}`
        : `/api/pptx-templates/${id}/component-mappings/${activeComponent}/`;
      await api.delete(url);
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError(t("pptx.removeAssignError"));
    } finally {
      setSaving(false);
    }
  };

  const handleReorderMapping = async (mappingId, direction) => {
    const items = [...(assignedMultiMap[activeComponent] || [])];
    const idx = items.findIndex((m) => m.id === mappingId);
    if (idx < 0) return;
    const newIdx = direction === "up" ? idx - 1 : idx + 1;
    if (newIdx < 0 || newIdx >= items.length) return;

    // Swap orders
    [items[idx], items[newIdx]] = [items[newIdx], items[idx]];
    setSaving(true);
    try {
      await Promise.all(
        items.map((m, i) =>
          api.post(`/api/pptx-templates/${id}/component-mappings/`, {
            component_type: activeComponent,
            slide_layout_id: m.slide_layout,
            order: i,
          })
        )
      );
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError(t("pptx.reorderError"));
    } finally {
      setSaving(false);
    }
  };

  const handleReparse = async () => {
    setError("");
    try {
      await api.post(`/api/pptx-templates/${id}/reparse/`);
      navigate("/admin/pptx-templates");
    } catch {
      setError(t("pptx.reprocessError"));
    }
  };

  const openPlaceholderModal = async (compType) => {
    const ct = componentTypes.find((c) => c.component_type === compType);
    const layouts = template.slide_layouts || [];
    const cm = (template.component_mappings || []).find(
      (m) => m.component_type === compType
    );
    const layout = cm ? layouts.find((l) => l.id === cm.slide_layout) : null;

    setPhModal({ componentType: compType, label: ct?.label || compType, layout });
    setPhFields(ct?.available_data_fields || []);
    setPhLoading(true);
    setPhSuccess("");

    try {
      const res = await api.get(
        `/api/pptx-templates/${id}/component-mappings/${compType}/placeholders/`
      );
      setPhMappings(res.data.map((m) => ({ ...m })));
    } catch {
      setPhMappings([]);
    } finally {
      setPhLoading(false);
    }
  };

  const handlePhFieldChange = (mappingId, dataField) => {
    setPhMappings((prev) =>
      prev.map((m) => (m.id === mappingId ? { ...m, data_field: dataField } : m))
    );
  };

  const handlePhSave = async () => {
    setPhSaving(true);
    setPhSuccess("");
    try {
      const res = await api.put(
        `/api/pptx-templates/${id}/component-mappings/${phModal.componentType}/placeholders/`,
        { mappings: phMappings.map((m) => ({ id: m.id, data_field: m.data_field || "" })) }
      );
      setPhMappings(res.data.map((m) => ({ ...m })));
      setPhSuccess(t("pptx.mappingsSaved"));
    } catch {
      setError(t("pptx.mappingsSaveError"));
    } finally {
      setPhSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  if (!template) {
    return (
      <div className="animate-fade-in text-center py-12">
        <p className="text-sm text-muted-foreground">{t("pptx.notFound")}</p>
      </div>
    );
  }

  const layouts = template.slide_layouts || [];

  // Build map: component_type -> component mapping(s) (with layout info)
  const componentMappings = template.component_mappings || [];
  const assignedMap = {};       // single mapping per component (legacy)
  const assignedMultiMap = {};  // array of mappings for multi-slide components
  componentMappings.forEach((cm) => {
    const layout = layouts.find((l) => l.id === cm.slide_layout);
    const entry = { ...cm, layout };
    // For pentest_type_* components, accumulate multiple
    if (cm.component_type.startsWith("pentest_type_")) {
      if (!assignedMultiMap[cm.component_type]) {
        assignedMultiMap[cm.component_type] = [];
      }
      assignedMultiMap[cm.component_type].push(entry);
      assignedMultiMap[cm.component_type].sort((a, b) => (a.order || 0) - (b.order || 0));
    }
    assignedMap[cm.component_type] = entry;
  });

  const isMultiSlide = activeComponent?.startsWith("pentest_type_");
  const multiMappings = isMultiSlide ? (assignedMultiMap[activeComponent] || []) : [];

  // Currently assigned mapping for active component (single-slide)
  const assignedMapping = activeComponent ? assignedMap[activeComponent] : null;
  const assignedLayout = assignedMapping?.layout || null;

  // Active component info
  const activeComponentInfo = componentTypes.find(
    (ct) => ct.component_type === activeComponent
  );

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <button
          onClick={() => navigate("/admin/pptx-templates")}
          className="p-2 rounded-md hover:bg-muted transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <div className="flex-1">
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight mb-1">
            {template.name}
          </h1>
          <p className="text-sm text-muted-foreground">
            {t("pptx.detailSubtitle")}
          </p>
        </div>
        <button
          onClick={handleReparse}
          className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
        >
          <RefreshCw className="h-4 w-4" />
          {t("pptx.reprocess")}
        </button>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-center gap-2">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          {error}
        </div>
      )}

      {layouts.length === 0 ? (
        <Card>
          <CardContent className="py-12">
            <div className="text-center">
              <FileSliders className="h-10 w-10 text-muted-foreground/30 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground">
                {t("pptx.noLayouts")}
              </p>
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="flex gap-6">
          {/* Left sidebar — Component types */}
          <div className="w-64 shrink-0">
            <div className="sticky top-6 space-y-1">
              <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground mb-3 px-2">
                {t("pptx.reportComponents")}
              </p>
              {componentTypes.map((ct) => {
                const isActive = activeComponent === ct.component_type;
                const isAssigned = !!assignedMap[ct.component_type];
                const multiCount = (assignedMultiMap[ct.component_type] || []).length;
                const isMulti = ct.component_type.startsWith("pentest_type_");

                return (
                  <button
                    key={ct.component_type}
                    onClick={() => setActiveComponent(ct.component_type)}
                    className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs transition-colors ${
                      isActive
                        ? "bg-primary text-primary-foreground"
                        : "hover:bg-muted text-foreground"
                    }`}
                  >
                    <span className="truncate">{ct.label}</span>
                    <div className="flex items-center gap-1 ml-2">
                      {isMulti && multiCount > 0 && (
                        <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                          isActive ? "bg-primary-foreground/20 text-primary-foreground" : "bg-emerald-500/10 text-emerald-500"
                        }`}>
                          {multiCount}
                        </span>
                      )}
                      {isAssigned && (
                        <CheckCircle2
                          className={`h-3.5 w-3.5 shrink-0 ${
                            isActive ? "text-primary-foreground" : "text-emerald-500"
                          }`}
                        />
                      )}
                    </div>
                  </button>
                );
              })}

              {/* Summary */}
              <div className="mt-4 pt-4 border-t border-border px-2">
                <p className="text-[10px] text-muted-foreground">
                  {tf("pptx.configuredCount", { done: Object.keys(assignedMap).length, total: componentTypes.length })}
                </p>
              </div>
            </div>
          </div>

          {/* Right content — Layout selection */}
          <div className="flex-1 min-w-0">
            {activeComponentInfo && (
              <>
                {/* Active component header */}
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-lg font-semibold">
                      {activeComponentInfo.label}
                    </h2>
                    <p className="text-xs text-muted-foreground">
                      {isMultiSlide
                        ? tf("pptx.slidesConfigured", { n: multiMappings.length })
                        : assignedLayout
                        ? tf("pptx.layoutAssigned", { name: assignedLayout.layout_name })
                        : t("pptx.noLayoutAssigned")}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {!isMultiSlide && assignedLayout && (
                      <>
                        <button
                          onClick={() => openPlaceholderModal(activeComponent)}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors"
                        >
                          <Settings className="h-3 w-3" />
                          {t("pptx.placeholders")}
                        </button>
                        <button
                          onClick={() => handleClearLayout()}
                          disabled={saving}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
                        >
                          <X className="h-3 w-3" />
                          {t("common.remove")}
                        </button>
                      </>
                    )}
                    {isMultiSlide && multiMappings.length > 0 && (
                      <button
                        onClick={() => handleClearLayout()}
                        disabled={saving}
                        className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
                      >
                        <Trash2 className="h-3 w-3" />
                        {t("pptx.removeAll")}
                      </button>
                    )}
                  </div>
                </div>

                {/* Multi-slide list (for pentest_type_*) */}
                {isMultiSlide && multiMappings.length > 0 && (
                  <div className="space-y-2 mb-6">
                    {multiMappings.map((mm, idx) => (
                      <Card key={mm.id} className="border-emerald-500/30 bg-emerald-500/5">
                        <CardContent className="py-3">
                          <div className="flex items-center gap-3">
                            <div className="flex flex-col gap-0.5">
                              <button
                                onClick={() => handleReorderMapping(mm.id, "up")}
                                disabled={idx === 0 || saving}
                                className="p-0.5 rounded hover:bg-muted disabled:opacity-20 transition-colors"
                              >
                                <ArrowUp className="h-3 w-3" />
                              </button>
                              <button
                                onClick={() => handleReorderMapping(mm.id, "down")}
                                disabled={idx === multiMappings.length - 1 || saving}
                                className="p-0.5 rounded hover:bg-muted disabled:opacity-20 transition-colors"
                              >
                                <ArrowDown className="h-3 w-3" />
                              </button>
                            </div>
                            <span className="text-xs font-bold text-muted-foreground w-6 text-center">
                              {idx + 1}
                            </span>
                            <div className="w-32 shrink-0 aspect-video bg-muted/50 rounded-md overflow-hidden flex items-center justify-center">
                              {mm.layout?.thumbnail_base64 ? (
                                <img
                                  src={mm.layout.thumbnail_base64}
                                  alt={mm.layout?.layout_name}
                                  className="w-full h-full object-contain"
                                />
                              ) : (
                                <Image className="h-4 w-4 text-muted-foreground/30" />
                              )}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium truncate">
                                {mm.layout?.layout_name || t("pptx.layoutFallback")}
                              </p>
                              <p className="text-[10px] text-muted-foreground">
                                {tf("pptx.placeholderCount", { n: mm.layout?.placeholder_count || 0 })}
                              </p>
                            </div>
                            <button
                              onClick={() => openPlaceholderModal(activeComponent)}
                              className="p-1.5 rounded-md hover:bg-muted transition-colors"
                              title={t("pptx.placeholders")}
                            >
                              <Settings className="h-3.5 w-3.5" />
                            </button>
                            <button
                              onClick={() => handleClearLayout(mm.id)}
                              disabled={saving}
                              className="p-1.5 rounded-md hover:bg-destructive/10 text-destructive transition-colors disabled:opacity-50"
                              title={t("common.remove")}
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                )}

                {/* Single-slide assigned layout preview */}
                {!isMultiSlide && assignedLayout && (
                  <Card className="mb-6 border-emerald-500/30 bg-emerald-500/5">
                    <CardContent className="py-4">
                      <div className="flex items-center gap-4">
                        <div className="w-48 shrink-0 aspect-video bg-muted/50 rounded-md overflow-hidden flex items-center justify-center">
                          {assignedLayout.thumbnail_base64 ? (
                            <img
                              src={assignedLayout.thumbnail_base64}
                              alt={assignedLayout.layout_name}
                              className="w-full h-full object-contain"
                            />
                          ) : (
                            <Image className="h-6 w-6 text-muted-foreground/30" />
                          )}
                        </div>
                        <div>
                          <div className="flex items-center gap-2 mb-1">
                            <Check className="h-4 w-4 text-emerald-500" />
                            <span className="text-sm font-semibold">
                              {assignedLayout.layout_name}
                            </span>
                          </div>
                          <p className="text-xs text-muted-foreground">
                            {tf("pptx.masterPlaceholders", { master: assignedLayout.master_name, n: assignedLayout.placeholder_count })}
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Available layouts grid */}
                <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground mb-3">
                  {isMultiSlide
                    ? t("pptx.addSlide")
                    : assignedLayout
                    ? t("pptx.changeLayout")
                    : t("pptx.selectLayout")}
                </p>
                <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
                  {layouts.map((layout) => {
                    const isSelected = assignedLayout?.id === layout.id;
                    // Find other components using this layout
                    const usedBy = componentMappings
                      .filter((cm) => cm.slide_layout === layout.id && cm.component_type !== activeComponent)
                      .map((cm) => componentTypes.find((ct) => ct.component_type === cm.component_type)?.label)
                      .filter(Boolean);

                    return (
                      <button
                        key={layout.id}
                        onClick={() => {
                          if (!isSelected && !saving) {
                            handleSelectLayout(layout.id);
                          }
                        }}
                        disabled={saving}
                        className={`text-left border rounded-lg p-3 transition-colors ${
                          isSelected
                            ? "border-emerald-500 bg-emerald-500/10"
                            : "border-border hover:border-primary/50 hover:bg-muted/30 cursor-pointer"
                        }`}
                      >
                        {/* Thumbnail */}
                        <div className="aspect-video bg-muted/50 rounded-md mb-2 flex items-center justify-center overflow-hidden">
                          {layout.thumbnail_base64 ? (
                            <img
                              src={layout.thumbnail_base64}
                              alt={layout.layout_name}
                              className="w-full h-full object-contain"
                            />
                          ) : (
                            <Image className="h-6 w-6 text-muted-foreground/30" />
                          )}
                        </div>

                        {/* Layout info */}
                        <p className="text-xs font-medium truncate">
                          {layout.layout_name}
                        </p>
                        <p className="text-[10px] text-muted-foreground truncate">
                          {tf("pptx.masterPh", { master: layout.master_name, n: layout.placeholder_count })}
                        </p>

                        {/* Status */}
                        {isSelected && (
                          <span className="flex items-center gap-1 mt-1.5 text-[10px] text-emerald-500 font-medium">
                            <Check className="h-3 w-3" />
                            {t("pptx.selected")}
                          </span>
                        )}
                        {usedBy.length > 0 && (
                          <span className="mt-1.5 text-[10px] text-blue-400 block truncate">
                            {tf("pptx.alsoIn", { list: usedBy.join(", ") })}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>

                {saving && (
                  <div className="flex items-center gap-2 mt-4 text-sm text-muted-foreground">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {t("common.saving")}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* Placeholder Mapping Modal — rendered via portal to escape overflow containers */}
      {phModal && createPortal(
        <div className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/60">
          <div className="bg-background border border-border rounded-xl shadow-xl w-full max-w-3xl mx-4 max-h-[85vh] flex flex-col animate-fade-in">
            {/* Modal header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-border">
              <div>
                <h2 className="text-lg font-semibold">{t("pptx.placeholderMapping")}</h2>
                <p className="text-xs text-muted-foreground">
                  {phModal.layout ? `${phModal.layout.master_name} → ${phModal.layout.layout_name}` : ""}
                  <span className="ml-2 px-2 py-0.5 rounded bg-primary/10 text-primary text-xs font-medium">
                    {phModal.label}
                  </span>
                </p>
              </div>
              <button
                onClick={() => setPhModal(null)}
                className="p-1.5 rounded-md hover:bg-muted transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Modal body */}
            <div className="flex-1 overflow-y-auto px-6 py-4">
              {phLoading ? (
                <div className="flex justify-center py-8">
                  <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                </div>
              ) : phMappings.length === 0 ? (
                <p className="text-sm text-muted-foreground text-center py-8">
                  {t("pptx.noPlaceholders")}
                </p>
              ) : (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {/* Thumbnail */}
                  {phModal.layout?.thumbnail_base64 && (
                    <div className="lg:col-span-2 mb-2">
                      <div className="aspect-video max-w-md mx-auto bg-muted/50 rounded-md overflow-hidden flex items-center justify-center">
                        <img
                          src={phModal.layout.thumbnail_base64}
                          alt={phModal.layout.layout_name}
                          className="w-full h-full object-contain"
                        />
                      </div>
                    </div>
                  )}

                  {/* Placeholder mappings */}
                  {phMappings.map((mapping) => (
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
                      <div className="w-44 shrink-0">
                        <select
                          value={mapping.data_field || ""}
                          onChange={(e) => handlePhFieldChange(mapping.id, e.target.value)}
                          className="w-full rounded-md border border-input bg-background px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-ring"
                        >
                          <option value="">{t("pptx.notMapped")}</option>
                          {phFields.map((field) => (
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

              {phSuccess && (
                <div className="mt-4 p-3 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-sm flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 flex-shrink-0" />
                  {phSuccess}
                </div>
              )}
            </div>

            {/* Modal footer */}
            <div className="flex justify-end gap-3 px-6 py-4 border-t border-border">
              <button
                onClick={() => setPhModal(null)}
                className="px-4 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
              >
                {t("common.close")}
              </button>
              <button
                onClick={handlePhSave}
                disabled={phSaving || phMappings.length === 0}
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
              >
                {phSaving ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                {phSaving ? t("common.saving") : t("common.save")}
              </button>
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
}
