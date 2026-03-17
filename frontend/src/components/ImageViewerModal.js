import React, { useState, useRef, useCallback, useEffect } from "react";
import { X, Download, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";

const MIN_ZOOM = 0.25;
const MAX_ZOOM = 8;
const ZOOM_STEP = 0.25;

export default function ImageViewerModal({ src, alt, fileName, onClose, onDownload }) {
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [downloading, setDownloading] = useState(false);
  const containerRef = useRef(null);

  const resetView = useCallback(() => {
    setZoom(1);
    setOffset({ x: 0, y: 0 });
  }, []);

  const handleZoomIn = useCallback(() => {
    setZoom((z) => Math.min(z + ZOOM_STEP, MAX_ZOOM));
  }, []);

  const handleZoomOut = useCallback(() => {
    setZoom((z) => Math.max(z - ZOOM_STEP, MIN_ZOOM));
  }, []);

  const handleWheel = useCallback((e) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? -ZOOM_STEP : ZOOM_STEP;
    setZoom((z) => Math.min(Math.max(z + delta, MIN_ZOOM), MAX_ZOOM));
  }, []);

  const handleMouseDown = useCallback(
    (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      setDragging(true);
      setDragStart({ x: e.clientX - offset.x, y: e.clientY - offset.y });
    },
    [offset]
  );

  const handleMouseMove = useCallback(
    (e) => {
      if (!dragging) return;
      setOffset({ x: e.clientX - dragStart.x, y: e.clientY - dragStart.y });
    },
    [dragging, dragStart]
  );

  const handleMouseUp = useCallback(() => {
    setDragging(false);
  }, []);

  // Touch support
  const handleTouchStart = useCallback(
    (e) => {
      if (e.touches.length === 1) {
        const t = e.touches[0];
        setDragging(true);
        setDragStart({ x: t.clientX - offset.x, y: t.clientY - offset.y });
      }
    },
    [offset]
  );

  const handleTouchMove = useCallback(
    (e) => {
      if (!dragging || e.touches.length !== 1) return;
      e.preventDefault();
      const t = e.touches[0];
      setOffset({ x: t.clientX - dragStart.x, y: t.clientY - dragStart.y });
    },
    [dragging, dragStart]
  );

  const handleTouchEnd = useCallback(() => {
    setDragging(false);
  }, []);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === "Escape") onClose();
      if (e.key === "+" || e.key === "=") handleZoomIn();
      if (e.key === "-") handleZoomOut();
      if (e.key === "0") resetView();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose, handleZoomIn, handleZoomOut, resetView]);

  // Prevent body scroll
  useEffect(() => {
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, []);

  const handleDownload = async () => {
    if (!onDownload || downloading) return;
    setDownloading(true);
    try {
      await onDownload();
    } finally {
      setDownloading(false);
    }
  };

  const zoomPercent = Math.round(zoom * 100);

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black/90" onClick={onClose}>
      {/* Top bar */}
      <div
        className="flex items-center justify-between px-4 py-2 bg-black/60 text-white shrink-0"
        onClick={(e) => e.stopPropagation()}
      >
        <p className="text-sm font-medium truncate max-w-[40%]" title={fileName}>
          {fileName || alt}
        </p>

        <div className="flex items-center gap-1">
          <button
            onClick={handleZoomOut}
            disabled={zoom <= MIN_ZOOM}
            className="p-1.5 rounded hover:bg-white/10 disabled:opacity-30 transition-colors"
            title="Diminuir zoom (-)"
          >
            <ZoomOut className="h-4 w-4" />
          </button>

          <span className="text-xs font-mono w-12 text-center select-none">{zoomPercent}%</span>

          <button
            onClick={handleZoomIn}
            disabled={zoom >= MAX_ZOOM}
            className="p-1.5 rounded hover:bg-white/10 disabled:opacity-30 transition-colors"
            title="Aumentar zoom (+)"
          >
            <ZoomIn className="h-4 w-4" />
          </button>

          <button
            onClick={resetView}
            className="p-1.5 rounded hover:bg-white/10 transition-colors"
            title="Resetar visualizacao (0)"
          >
            <RotateCcw className="h-4 w-4" />
          </button>

          <div className="w-px h-5 bg-white/20 mx-1" />

          {onDownload && (
            <button
              onClick={handleDownload}
              disabled={downloading}
              className="p-1.5 rounded hover:bg-white/10 disabled:opacity-50 transition-colors"
              title="Download"
            >
              <Download className={`h-4 w-4 ${downloading ? "animate-pulse" : ""}`} />
            </button>
          )}

          <button
            onClick={onClose}
            className="p-1.5 rounded hover:bg-white/10 transition-colors"
            title="Fechar (Esc)"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Image area */}
      <div
        ref={containerRef}
        className="flex-1 overflow-hidden select-none"
        style={{ cursor: dragging ? "grabbing" : "grab" }}
        onClick={(e) => {
          if (e.target === containerRef.current) onClose();
        }}
        onWheel={handleWheel}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
      >
        <div className="w-full h-full flex items-center justify-center">
          <img
            src={src}
            alt={alt || fileName}
            draggable={false}
            className="max-w-none pointer-events-none"
            style={{
              transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})`,
              transition: dragging ? "none" : "transform 0.15s ease-out",
            }}
          />
        </div>
      </div>
    </div>
  );
}
