import React, { useState, useEffect, useCallback, useRef } from "react";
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
} from "lucide-react";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

export default function PptxTemplateDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [template, setTemplate] = useState(null);
  const [componentTypes, setComponentTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [activeComponent, setActiveComponent] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      const [templateRes, typesRes] = await Promise.all([
        api.get(`/api/pptx-templates/${id}/`),
        api.get("/api/pptx-component-types/"),
      ]);
      setTemplate(templateRes.data);
      setComponentTypes(typesRes.data);
    } catch {
      setError("Erro ao carregar template.");
    } finally {
      setLoading(false);
    }
  }, [id]);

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
      await api.post(`/api/pptx-templates/${id}/component-mappings/`, {
        component_type: activeComponent,
        slide_layout_id: layoutId,
      });
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError("Erro ao atribuir layout.");
    } finally {
      setSaving(false);
    }
  };

  const handleClearLayout = async () => {
    setSaving(true);
    setError("");
    try {
      await api.delete(
        `/api/pptx-templates/${id}/component-mappings/${activeComponent}/`
      );
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError("Erro ao remover atribuição.");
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
      setError("Erro ao re-processar template.");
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
        <p className="text-sm text-muted-foreground">Template não encontrado.</p>
      </div>
    );
  }

  const layouts = template.slide_layouts || [];

  // Build map: component_type -> component mapping (with layout info)
  const componentMappings = template.component_mappings || [];
  const assignedMap = {};
  componentMappings.forEach((cm) => {
    // Find the full layout object for thumbnail display
    const layout = layouts.find((l) => l.id === cm.slide_layout);
    assignedMap[cm.component_type] = { ...cm, layout };
  });

  // Currently assigned mapping for active component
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
          <h1 className="text-2xl font-bold tracking-tight mb-1">
            {template.name}
          </h1>
          <p className="text-sm text-muted-foreground">
            Selecione um componente e atribua o layout desejado.
          </p>
        </div>
        <button
          onClick={handleReparse}
          className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium border border-input hover:bg-muted transition-colors"
        >
          <RefreshCw className="h-4 w-4" />
          Re-processar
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
                Nenhum layout encontrado. Tente re-processar o template.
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
                Componentes do Relatório
              </p>
              {componentTypes.map((ct) => {
                const isActive = activeComponent === ct.component_type;
                const isAssigned = !!assignedMap[ct.component_type];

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
                    {isAssigned && (
                      <CheckCircle2
                        className={`h-3.5 w-3.5 shrink-0 ml-2 ${
                          isActive ? "text-primary-foreground" : "text-emerald-500"
                        }`}
                      />
                    )}
                  </button>
                );
              })}

              {/* Summary */}
              <div className="mt-4 pt-4 border-t border-border px-2">
                <p className="text-[10px] text-muted-foreground">
                  {Object.keys(assignedMap).length} de {componentTypes.length} configurados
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
                      {assignedLayout
                        ? `Layout atribuído: ${assignedLayout.layout_name}`
                        : "Nenhum layout atribuído"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {assignedLayout && (
                      <>
                        <button
                          onClick={() =>
                            navigate(
                              `/admin/pptx-templates/${id}/component/${activeComponent}/mapping`
                            )
                          }
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors"
                        >
                          <Settings className="h-3 w-3" />
                          Placeholders
                        </button>
                        <button
                          onClick={handleClearLayout}
                          disabled={saving}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-destructive text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
                        >
                          <X className="h-3 w-3" />
                          Remover
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* Assigned layout preview */}
                {assignedLayout && (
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
                            {assignedLayout.master_name} — {assignedLayout.placeholder_count} placeholders
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Available layouts grid */}
                <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground mb-3">
                  {assignedLayout ? "Alterar para outro layout" : "Selecionar layout"}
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
                          {layout.master_name} — {layout.placeholder_count} ph
                        </p>

                        {/* Status */}
                        {isSelected && (
                          <span className="flex items-center gap-1 mt-1.5 text-[10px] text-emerald-500 font-medium">
                            <Check className="h-3 w-3" />
                            Selecionado
                          </span>
                        )}
                        {usedBy.length > 0 && (
                          <span className="mt-1.5 text-[10px] text-blue-400 block truncate">
                            Também em: {usedBy.join(", ")}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>

                {saving && (
                  <div className="flex items-center gap-2 mt-4 text-sm text-muted-foreground">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Salvando...
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
