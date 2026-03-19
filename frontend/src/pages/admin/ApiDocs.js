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
        }
        .swagger-container .swagger-ui .topbar {
          display: none;
        }
        .swagger-container .swagger-ui .info {
          margin: 20px 0;
        }
        .swagger-container .swagger-ui .scheme-container {
          background: transparent;
          box-shadow: none;
        }
      `}</style>
    </div>
  );
}
