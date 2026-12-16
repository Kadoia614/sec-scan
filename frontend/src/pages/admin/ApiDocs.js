import React, { useState, useEffect, useRef } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

export default function ApiDocs() {
  const { t } = useI18n();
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
          setError(t("apiDocs.swaggerError"));
          setLoading(false);
        };
        document.head.appendChild(script);
      } catch (err) {
        setError(
          err.response?.data?.detail || t("apiDocs.loadError")
        );
        setLoading(false);
      }
    };

    loadSwagger();
  }, [isAdmin, t]);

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
        /* Base styles (light & dark) */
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
        .swagger-container .swagger-ui .wrapper {
          padding: 0 20px;
        }

        /* Dark mode only */
        .dark .swagger-container .swagger-ui {
          color: #e2e8f0;
        }
        .dark .swagger-container .swagger-ui .info .title,
        .dark .swagger-container .swagger-ui .info h2,
        .dark .swagger-container .swagger-ui .info h3,
        .dark .swagger-container .swagger-ui .info h4 {
          color: #f1f5f9;
        }
        .dark .swagger-container .swagger-ui .info p,
        .dark .swagger-container .swagger-ui .info .description p {
          color: #94a3b8;
        }
        .dark .swagger-container .swagger-ui .opblock-tag {
          color: #e2e8f0 !important;
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .opblock-tag small {
          color: #64748b !important;
        }
        .dark .swagger-container .swagger-ui .opblock {
          border-color: #334155 !important;
          background: #1e293b !important;
        }
        .dark .swagger-container .swagger-ui .opblock .opblock-summary {
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .opblock .opblock-summary-path,
        .dark .swagger-container .swagger-ui .opblock .opblock-summary-description {
          color: #cbd5e1 !important;
        }
        .dark .swagger-container .swagger-ui .opblock.opblock-get {
          background: rgba(59,130,246,0.04) !important;
          border-color: rgba(59,130,246,0.15) !important;
        }
        .dark .swagger-container .swagger-ui .opblock.opblock-post {
          background: rgba(34,197,94,0.04) !important;
          border-color: rgba(34,197,94,0.15) !important;
        }
        .dark .swagger-container .swagger-ui .opblock.opblock-put {
          background: rgba(249,115,22,0.04) !important;
          border-color: rgba(249,115,22,0.15) !important;
        }
        .dark .swagger-container .swagger-ui .opblock.opblock-delete {
          background: rgba(239,68,68,0.04) !important;
          border-color: rgba(239,68,68,0.15) !important;
        }
        .dark .swagger-container .swagger-ui .opblock.opblock-patch {
          background: rgba(168,85,247,0.04) !important;
          border-color: rgba(168,85,247,0.15) !important;
        }
        .dark .swagger-container .swagger-ui .opblock-body {
          background: transparent !important;
        }
        .dark .swagger-container .swagger-ui .opblock-body pre,
        .dark .swagger-container .swagger-ui .opblock-body .highlight-code,
        .dark .swagger-container .swagger-ui .opblock-body pre.microlight,
        .dark .swagger-container .swagger-ui .highlight-code > .microlight,
        .dark .swagger-container .swagger-ui pre.microlight,
        .dark .swagger-container .swagger-ui .renderedMarkdown code,
        .dark .swagger-container .swagger-ui .body-param textarea,
        .dark .swagger-container .swagger-ui .response-col_description__inner div.highlight-code,
        .dark .swagger-container .swagger-ui .response-col_description__inner pre,
        .dark .swagger-container .swagger-ui .request-body-column pre,
        .dark .swagger-container .swagger-ui .example-value-render pre {
          background: rgb(31, 31, 31) !important;
          color: #cbd5e1 !important;
          border-radius: 4px !important;
          border: 1px solid #444 !important;
        }
        /* Example Value / Schema tabs text */
        .dark .swagger-container .swagger-ui .tab li {
          color: #64748b !important;
        }
        .dark .swagger-container .swagger-ui .tab li.active {
          color: #e2e8f0 !important;
        }
        .dark .swagger-container .swagger-ui .tab-header .tab-item button,
        .dark .swagger-container .swagger-ui .opblock-body .tab-header .tab-item button {
          color: #64748b !important;
        }
        .dark .swagger-container .swagger-ui .tab-header .tab-item.active button {
          color: #e2e8f0 !important;
        }
        /* JSON syntax colors inside code blocks */
        .dark .swagger-container .swagger-ui .microlight .headerline,
        .dark .swagger-container .swagger-ui .microlight span {
          color: #cbd5e1 !important;
        }
        .dark .swagger-container .swagger-ui .microlight .string {
          color: #86efac !important;
        }
        .dark .swagger-container .swagger-ui .microlight .number {
          color: #93c5fd !important;
        }
        .dark .swagger-container .swagger-ui table thead tr th,
        .dark .swagger-container .swagger-ui table thead tr td,
        .dark .swagger-container .swagger-ui .parameter__name,
        .dark .swagger-container .swagger-ui .parameter__type,
        .dark .swagger-container .swagger-ui .response-col_status,
        .dark .swagger-container .swagger-ui .response-col_description {
          color: #cbd5e1 !important;
        }
        .dark .swagger-container .swagger-ui table tbody tr td {
          color: #94a3b8 !important;
          border-bottom-color: #1e293b !important;
        }
        .dark .swagger-container .swagger-ui .model-box,
        .dark .swagger-container .swagger-ui .model {
          color: #cbd5e1 !important;
        }
        .dark .swagger-container .swagger-ui .model-title {
          color: #e2e8f0 !important;
        }
        .dark .swagger-container .swagger-ui input[type=text],
        .dark .swagger-container .swagger-ui textarea,
        .dark .swagger-container .swagger-ui select {
          background: #1e293b !important;
          color: #e2e8f0 !important;
          border-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .filter .operation-filter-input {
          background: #1e293b !important;
          color: #e2e8f0 !important;
          border-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .btn {
          color: #e2e8f0 !important;
          border-color: #475569 !important;
        }
        .dark .swagger-container .swagger-ui .opblock-description-wrapper,
        .dark .swagger-container .swagger-ui .opblock-description-wrapper p,
        .dark .swagger-container .swagger-ui .opblock-external-docs-wrapper,
        .dark .swagger-container .swagger-ui .opblock-external-docs-wrapper p {
          color: #94a3b8 !important;
        }
        .dark .swagger-container .swagger-ui .responses-inner {
          background: transparent !important;
        }
        .dark .swagger-container .swagger-ui .response-col_links {
          color: #94a3b8 !important;
        }
        .dark .swagger-container .swagger-ui section.models {
          border-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui section.models h4 {
          color: #e2e8f0 !important;
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .model-container {
          background: #1e293b !important;
          border-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .prop-type {
          color: #22d3ee !important;
        }
        .dark .swagger-container .swagger-ui svg.arrow {
          fill: #94a3b8 !important;
        }
        /* Expanded operation sections */
        .dark .swagger-container .swagger-ui .opblock-section-header {
          background: rgba(255,255,255,0.02) !important;
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .opblock-section-header h4,
        .dark .swagger-container .swagger-ui .opblock-section-header label {
          color: #e2e8f0 !important;
        }
        .dark .swagger-container .swagger-ui .tab-header .tab-item.active h4 span::after {
          background: #3b82f6 !important;
        }
        .dark .swagger-container .swagger-ui .parameters-col_description,
        .dark .swagger-container .swagger-ui .parameters-col_name {
          color: #cbd5e1 !important;
        }
        /* Response tables */
        .dark .swagger-container .swagger-ui .responses-table thead td,
        .dark .swagger-container .swagger-ui .responses-table thead tr {
          background: transparent !important;
          color: #e2e8f0 !important;
        }
        .dark .swagger-container .swagger-ui .responses-table tbody tr td {
          background: transparent !important;
          color: #cbd5e1 !important;
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .response-col_description__inner p,
        .dark .swagger-container .swagger-ui .response-col_description__inner span {
          color: #94a3b8 !important;
        }
        /* Parameters table */
        .dark .swagger-container .swagger-ui .parameters {
          background: transparent !important;
        }
        .dark .swagger-container .swagger-ui .parameters thead tr {
          background: transparent !important;
        }
        .dark .swagger-container .swagger-ui .parameters tbody tr {
          background: transparent !important;
        }
        .dark .swagger-container .swagger-ui .parameters tbody tr td {
          background: transparent !important;
          border-bottom-color: #334155 !important;
        }
        /* No parameters text */
        .dark .swagger-container .swagger-ui .opblock-description-wrapper,
        .dark .swagger-container .swagger-ui .opblock-body .opblock-description-wrapper {
          color: #94a3b8 !important;
          background: transparent !important;
        }
        /* Try it out button */
        .dark .swagger-container .swagger-ui .btn.try-out__btn {
          background: transparent !important;
          color: #94a3b8 !important;
          border-color: #475569 !important;
        }
        .dark .swagger-container .swagger-ui .btn.try-out__btn:hover {
          color: #e2e8f0 !important;
          border-color: #64748b !important;
        }
        /* Response body / example — catch all code blocks */
        .dark .swagger-container .swagger-ui .microlight,
        .dark .swagger-container .swagger-ui .example,
        .dark .swagger-container .swagger-ui .example.microlight,
        .dark .swagger-container .swagger-ui pre[class*="microlight"],
        .dark .swagger-container .swagger-ui .highlight-code pre,
        .dark .swagger-container .swagger-ui .body-param__text,
        .dark .swagger-container .swagger-ui textarea.body-param__text {
          background: #141b2a !important;
          color: #cbd5e1 !important;
          border: 1px solid #1e293b !important;
          border-radius: 4px !important;
        }
        /* Content type selects */
        .dark .swagger-container .swagger-ui .response-control-media-type__accept-message {
          color: #64748b !important;
        }
        .dark .swagger-container .swagger-ui .response-content-type.controls-accept-header select,
        .dark .swagger-container .swagger-ui .body-param-content-type select,
        .dark .swagger-container .swagger-ui .content-type {
          background: rgb(31, 31, 31) !important;
          color: #e2e8f0 !important;
          border-color: #334155 !important;
        }
        /* Tabs in operations */
        .dark .swagger-container .swagger-ui .tab-header {
          border-bottom-color: #334155 !important;
        }
        .dark .swagger-container .swagger-ui .tab-header .tab-item button {
          color: #94a3b8 !important;
        }
        .dark .swagger-container .swagger-ui .tab-header .tab-item.active button {
          color: #e2e8f0 !important;
        }
        /* Copy button */
        .dark .swagger-container .swagger-ui .copy-to-clipboard {
          background: transparent !important;
        }
        /* Authorization lock icon */
        .dark .swagger-container .swagger-ui .authorization__btn svg {
          fill: #94a3b8 !important;
        }
        /* Loading */
        .dark .swagger-container .swagger-ui .loading-container .loading::after {
          color: #94a3b8 !important;
        }
        /* Markdown content in descriptions */
        .dark .swagger-container .swagger-ui .markdown p,
        .dark .swagger-container .swagger-ui .markdown code,
        .dark .swagger-container .swagger-ui .renderedMarkdown p {
          color: #94a3b8 !important;
        }
      `}</style>
    </div>
  );
}
