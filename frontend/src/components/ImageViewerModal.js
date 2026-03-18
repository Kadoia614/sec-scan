import React, { useState, useRef, useCallback, useEffect } from "react";
import { createPortal } from "react-dom";
import { X, Download, ZoomIn, ZoomOut, RotateCcw, Maximize } from "lucide-react";

const MIN_ZOOM = 0.1;
const MAX_ZOOM = 8;
const ZOOM_STEP = 0.25;

export default function ImageViewerModal({ src, alt, fileName, onClose, onDownload }) {
  const [zoom, setZoom] = useState(1);
  const [fitZoom, setFitZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [downloading, setDownloading] = useState(false);
  const [imageLoaded, setImageLoaded] = useState(false);
  const containerRef = useRef(null);
  const imgRef = useRef(null);

  // Calculate fit-to-screen zoom
  const calculateFitZoom = useCallback(() => {
    if (!containerRef.current || !imgRef.current) return 1;
    const container = containerRef.current.getBoundingClientRect();
    const img = imgRef.current;
    const natW = img.naturalWidth;
    const natH = img.naturalHeight;
    if (!natW || !natH) return 1;
    const padding = 32;
    const scaleX = (container.width - padding) / natW;
    const scaleY = (container.height - padding) / natH;
    return Math.min(scaleX, scaleY, 1);
  }, []);

  const fitToScreen = useCallback(() => {
    const z = calculateFitZoom();
    setFitZoom(z);
    setZoom(z);
    setOffset({ x: 0, y: 0 });
  }, [calculateFitZoom]);

  // Fit on image load
  const handleImageLoad = useCallback(() => {
    setImageLoaded(true);
    // Defer to next frame so dimensions are available
    requestAnimationFrame(() => fitToScreen());
  }, [fitToScreen]);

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
      if (e.key === "f" || e.key === "F") fitToScreen();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose, handleZoomIn, handleZoomOut, resetView, fitToScreen]);

  // Prevent body scroll
  useEffect(() => {
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = ""; };
  }, []);

  const handleDownload = async () => {
    if (!onDownload || downloading) return;
    setDownloading(true);
    try { await onDownload(); } finally { setDownloading(false); }
  };

  const zoomPercent = Math.round(zoom * 100);

  return createPortal(
    <div className="fixed inset-0 z-[200] flex flex-col bg-black/95">
      {/* Top bar */}
      <div className="flex items-center justify-between px-4 py-2 bg-black/60 text-white shrink-0">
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
            onClick={fitToScreen}
            className="p-1.5 rounded hover:bg-white/10 transition-colors"
            title="Ajustar ao tamanho da tela (F)"
          >
            <Maximize className="h-4 w-4" />
          </button>

          <button
            onClick={resetView}
            className="p-1.5 rounded hover:bg-white/10 transition-colors"
            title="Tamanho original (0)"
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

      {/* Image area — fills entire remaining space */}
      <div
        ref={containerRef}
        className="flex-1 overflow-hidden select-none"
        style={{ cursor: dragging ? "grabbing" : "grab" }}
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
            ref={imgRef}
            src={src}
            alt={alt || fileName}
            draggable={false}
            onLoad={handleImageLoad}
            className={`max-w-none pointer-events-none ${imageLoaded ? "" : "opacity-0"}`}
            style={{
              transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})`,
              transition: dragging ? "none" : "transform 0.15s ease-out",
            }}
          />
        </div>
      </div>
    </div>,
    document.body
  );
}
