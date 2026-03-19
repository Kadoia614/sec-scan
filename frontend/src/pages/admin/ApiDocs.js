import React, { useState, useEffect, useRef } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

export default function ApiDocs() {
  const { user } = useAuth();
  const containerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const swaggerRef = useRef(false);

  const isAdmin = user?.is_admin || user?.is_company_admin;

  useEffect(() => {
    if (!isAdmin || swaggerRef.current) return;
    swaggerRef.current = true;

    const loadSwagger = async () => {
      try {
        // Fetch schema using authenticated API
        const res = await api.get("/api/docs/schema/", {
          headers: { Accept: "application/vnd.oai.openapi+json" },
        });
        const spec = res.data;

        // Load Swagger UI from CDN
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css";
        document.head.appendChild(link);

        const script = document.createElement("script");
        script.src = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js";
        script.onload = () => {
          if (containerRef.current && window.SwaggerUIBundle) {
            window.SwaggerUIBundle({
              spec,
              domNode: containerRef.current,
              deepLinking: true,
              presets: [
                window.SwaggerUIBundle.presets.apis,
                window.SwaggerUIBundle.SwaggerUIStandalonePreset,
              ],
              layout: "BaseLayout",
              defaultModelsExpandDepth: -1,
              docExpansion: "list",
              filter: true,
              tryItOutEnabled: false,
            });
          }
          setLoading(false);
        };
        script.onerror = () => {
          setError("Erro ao carregar a interface Swagger.");
          setLoading(false);
        };
        document.head.appendChild(script);
      } catch (err) {
        setError(
          err.response?.data?.detail || "Erro ao carregar a documentação da API."
        );
        setLoading(false);
      }
    };

    loadSwagger();
  }, [isAdmin]);

  if (!isAdmin) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="animate-fade-in -m-6">
      {loading && (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
        </div>
      )}
      {error && (
        <div className="p-6">
          <p className="text-sm text-red-500">{error}</p>
        </div>
      )}
      <div ref={containerRef} className="swagger-container" />
      <style>{`
        .swagger-container .swagger-ui {
          font-family: inherit;
          color: #e2e8f0;
        }
        .swagger-container .swagger-ui .topbar {
          display: none;
        }
        .swagger-container .swagger-ui .info {
          margin: 20px 0;
        }
        .swagger-container .swagger-ui .info .title,
        .swagger-container .swagger-ui .info h2,
        .swagger-container .swagger-ui .info h3,
        .swagger-container .swagger-ui .info h4 {
          color: #f1f5f9;
        }
        .swagger-container .swagger-ui .info p,
        .swagger-container .swagger-ui .info .description p {
          color: #94a3b8;
        }
        .swagger-container .swagger-ui .scheme-container {
          background: transparent;
          box-shadow: none;
        }
        .swagger-container .swagger-ui .opblock-tag {
          color: #e2e8f0 !important;
          border-bottom-color: #334155 !important;
        }
        .swagger-container .swagger-ui .opblock-tag small {
          color: #64748b !important;
        }
        .swagger-container .swagger-ui .opblock {
          border-color: #334155 !important;
          background: #1e293b !important;
        }
        .swagger-container .swagger-ui .opblock .opblock-summary {
          border-bottom-color: #334155 !important;
        }
        .swagger-container .swagger-ui .opblock .opblock-summary-path,
        .swagger-container .swagger-ui .opblock .opblock-summary-description {
          color: #cbd5e1 !important;
        }
        .swagger-container .swagger-ui .opblock.opblock-get {
          background: rgba(59,130,246,0.08) !important;
          border-color: rgba(59,130,246,0.3) !important;
        }
        .swagger-container .swagger-ui .opblock.opblock-post {
          background: rgba(34,197,94,0.08) !important;
          border-color: rgba(34,197,94,0.3) !important;
        }
        .swagger-container .swagger-ui .opblock.opblock-put {
          background: rgba(249,115,22,0.08) !important;
          border-color: rgba(249,115,22,0.3) !important;
        }
        .swagger-container .swagger-ui .opblock.opblock-delete {
          background: rgba(239,68,68,0.08) !important;
          border-color: rgba(239,68,68,0.3) !important;
        }
        .swagger-container .swagger-ui .opblock.opblock-patch {
          background: rgba(168,85,247,0.08) !important;
          border-color: rgba(168,85,247,0.3) !important;
        }
        .swagger-container .swagger-ui .opblock-body {
          background: #0f172a !important;
        }
        .swagger-container .swagger-ui .opblock-body pre,
        .swagger-container .swagger-ui .opblock-body .highlight-code {
          background: #1e293b !important;
          color: #e2e8f0 !important;
        }
        .swagger-container .swagger-ui table thead tr th,
        .swagger-container .swagger-ui table thead tr td,
        .swagger-container .swagger-ui .parameter__name,
        .swagger-container .swagger-ui .parameter__type,
        .swagger-container .swagger-ui .response-col_status,
        .swagger-container .swagger-ui .response-col_description {
          color: #cbd5e1 !important;
        }
        .swagger-container .swagger-ui table tbody tr td {
          color: #94a3b8 !important;
          border-bottom-color: #1e293b !important;
        }
        .swagger-container .swagger-ui .model-box,
        .swagger-container .swagger-ui .model {
          color: #cbd5e1 !important;
        }
        .swagger-container .swagger-ui .model-title {
          color: #e2e8f0 !important;
        }
        .swagger-container .swagger-ui input[type=text],
        .swagger-container .swagger-ui textarea,
        .swagger-container .swagger-ui select {
          background: #1e293b !important;
          color: #e2e8f0 !important;
          border-color: #334155 !important;
        }
        .swagger-container .swagger-ui .filter .operation-filter-input {
          background: #1e293b !important;
          color: #e2e8f0 !important;
          border-color: #334155 !important;
        }
        .swagger-container .swagger-ui .btn {
          color: #e2e8f0 !important;
          border-color: #475569 !important;
        }
        .swagger-container .swagger-ui .opblock-description-wrapper,
        .swagger-container .swagger-ui .opblock-description-wrapper p,
        .swagger-container .swagger-ui .opblock-external-docs-wrapper,
        .swagger-container .swagger-ui .opblock-external-docs-wrapper p {
          color: #94a3b8 !important;
        }
        .swagger-container .swagger-ui .responses-inner {
          background: transparent !important;
        }
        .swagger-container .swagger-ui .response-col_links {
          color: #94a3b8 !important;
        }
        .swagger-container .swagger-ui section.models {
          border-color: #334155 !important;
        }
        .swagger-container .swagger-ui section.models h4 {
          color: #e2e8f0 !important;
          border-bottom-color: #334155 !important;
        }
        .swagger-container .swagger-ui .model-container {
          background: #1e293b !important;
          border-color: #334155 !important;
        }
        .swagger-container .swagger-ui .prop-type {
          color: #22d3ee !important;
        }
        .swagger-container .swagger-ui .wrapper {
          padding: 0 20px;
        }
        .swagger-container .swagger-ui svg.arrow {
          fill: #94a3b8 !important;
        }
      `}</style>
    </div>
  );
}
