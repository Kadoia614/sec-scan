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
  const [saving, setSaving] = useState({});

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

  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleComponentTypeChange = async (layoutId, componentType) => {
    setSaving((prev) => ({ ...prev, [layoutId]: true }));
    try {
      await api.put(`/api/pptx-templates/${id}/layouts/${layoutId}/`, {
        component_type: componentType,
      });
      // Refresh
      const res = await api.get(`/api/pptx-templates/${id}/`);
      setTemplate(res.data);
    } catch {
      setError("Erro ao atualizar tipo de componente.");
    } finally {
      setSaving((prev) => ({ ...prev, [layoutId]: false }));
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

  // Group layouts by master
  const layouts = template.slide_layouts || [];
  const masters = {};
  for (const layout of layouts) {
    if (!masters[layout.master_name]) {
      masters[layout.master_name] = [];
    }
    masters[layout.master_name].push(layout);
  }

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
            Configure o mapeamento de layouts para componentes do relatório.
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

      {/* Masters & Layouts */}
      {Object.entries(masters).map(([masterName, masterLayouts]) => (
        <Card key={masterName} className="mb-6">
          <CardHeader>
            <div className="flex items-center gap-2">
              <FileSliders className="h-4 w-4 text-muted-foreground" />
              <h2 className="text-base font-semibold">{masterName}</h2>
              <span className="text-xs text-muted-foreground">
                ({masterLayouts.length} layouts)
              </span>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {masterLayouts.map((layout) => (
                <div
                  key={layout.id}
                  className="border border-border rounded-lg p-3 hover:bg-muted/30 transition-colors"
                >
                  {/* Thumbnail */}
                  <div className="aspect-video bg-muted/50 rounded-md mb-3 flex items-center justify-center overflow-hidden">
                    {layout.thumbnail_base64 ? (
                      <img
                        src={layout.thumbnail_base64}
                        alt={layout.layout_name}
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <Image className="h-8 w-8 text-muted-foreground/30" />
                    )}
                  </div>

                  {/* Layout Info */}
                  <h3 className="text-sm font-medium mb-1 truncate">
                    {layout.layout_name}
                  </h3>
                  <p className="text-xs text-muted-foreground mb-2">
                    {layout.placeholder_count} placeholders
                  </p>

                  {/* Component Type Selector */}
                  <div className="flex items-center gap-2">
                    <select
                      value={layout.component_type || ""}
                      onChange={(e) =>
                        handleComponentTypeChange(layout.id, e.target.value)
                      }
                      disabled={saving[layout.id]}
                      className="flex-1 rounded-md border border-input bg-background px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
                    >
                      <option value="">(Não mapeado)</option>
                      {componentTypes.map((ct) => (
                        <option key={ct.component_type} value={ct.component_type}>
                          {ct.label}
                        </option>
                      ))}
                    </select>
                    {saving[layout.id] && (
                      <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />
                    )}
                  </div>

                  {/* Configure Placeholders Button */}
                  {layout.component_type && (
                    <button
                      onClick={() =>
                        navigate(
                          `/admin/pptx-templates/${id}/layouts/${layout.id}/mapping`
                        )
                      }
                      className="mt-2 w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-input hover:bg-muted transition-colors"
                    >
                      <Settings className="h-3 w-3" />
                      Configurar Placeholders
                    </button>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      ))}

      {layouts.length === 0 && (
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
      )}
    </div>
  );
}
