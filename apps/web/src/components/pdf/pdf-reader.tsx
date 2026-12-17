"use client";

import {
  ChevronLeft,
  ChevronRight,
  Download,
  Maximize2,
  Minimize2,
  RotateCcw,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { resolveBackendAssetUrl } from "@/lib/content-api";

interface PdfReaderProps {
  fileUrl: string;
  title?: string;
  targetPage?: number | null;
  downloadAllowed?: boolean;
  onPageChange?: (pageNumber: number) => void;
  onTotalPagesLoaded?: (totalPages: number) => void;
}

export function PdfReader({
  fileUrl,
  title = "PDF Document",
  targetPage,
  downloadAllowed = true,
  onPageChange,
  onTotalPagesLoaded,
}: PdfReaderProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  // Keep PDFDocumentProxy strictly in a ref so the PDF never enters React state
  const pdfDocRef = useRef<import("pdfjs-dist").PDFDocumentProxy | null>(null);
  const renderTaskRef = useRef<{ cancel: () => void } | null>(null);

  const [loadingDoc, setLoadingDoc] = useState(true);
  const [renderingPage, setRenderingPage] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [pageInput, setPageInput] = useState("1");
  const [totalPages, setTotalPages] = useState(0);
  const [scale, setScale] = useState(1.15);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [reloadNonce, setReloadNonce] = useState(0);

  const resolvedUrl = resolveBackendAssetUrl(fileUrl);

  const renderPage = useCallback(
    async (pageNum: number, currentScale: number) => {
      const pdfDoc = pdfDocRef.current;
      const canvas = canvasRef.current;
      if (!pdfDoc || !canvas) return;

      if (renderTaskRef.current) {
        try {
          renderTaskRef.current.cancel();
        } catch {
          // Ignore cancel error
        }
      }

      setRenderingPage(true);
      try {
        const page = await pdfDoc.getPage(pageNum);
        const viewport = page.getViewport({ scale: currentScale });
        const pixelRatio = typeof window !== "undefined" ? Math.min(window.devicePixelRatio || 1, 2) : 1;

        canvas.width = Math.floor(viewport.width * pixelRatio);
        canvas.height = Math.floor(viewport.height * pixelRatio);
        canvas.style.width = `${Math.floor(viewport.width)}px`;
        canvas.style.height = `${Math.floor(viewport.height)}px`;

        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

        const task = page.render({ canvasContext: ctx, viewport });
        renderTaskRef.current = task;
        await task.promise;
        renderTaskRef.current = null;
      } catch (err: unknown) {
        if ((err as { name?: string })?.name !== "RenderingCancelledException") {
          setError("Unable to render this PDF page. The document may be damaged.");
        }
      } finally {
        setRenderingPage(false);
      }
    },
    []
  );

  // Load PDF document via pdfjs-dist with HttpOnly cookie auth
  useEffect(() => {
    let cancelled = false;
    setLoadingDoc(true);
    setError(null);
    setTotalPages(0);
    setPageNumber(1);
    setPageInput("1");

    async function loadPdf() {
      try {
        const pdfjsLib = await import("pdfjs-dist");
        pdfjsLib.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";

        if (pdfDocRef.current) {
          await pdfDocRef.current.destroy();
          pdfDocRef.current = null;
        }

        const loadingTask = pdfjsLib.getDocument({
          url: resolvedUrl,
          withCredentials: true,
        });
        const doc = await loadingTask.promise;
        if (cancelled) {
          await doc.destroy();
          return;
        }
        pdfDocRef.current = doc;
        setTotalPages(doc.numPages);
        onTotalPagesLoaded?.(doc.numPages);
        setLoadingDoc(false);
      } catch {
        if (!cancelled) {
          setError(
            "Unable to load this PDF document. It may be unavailable, corrupted, or require signing in again."
          );
          setLoadingDoc(false);
        }
      }
    }

    void loadPdf();

    return () => {
      cancelled = true;
      if (renderTaskRef.current) {
        try {
          renderTaskRef.current.cancel();
        } catch {
          // ignore
        }
      }
      if (pdfDocRef.current) {
        void pdfDocRef.current.destroy();
        pdfDocRef.current = null;
      }
    };
  }, [resolvedUrl, reloadNonce, onTotalPagesLoaded]);

  // Jump to chapter start page when requested externally
  useEffect(() => {
    if (targetPage && totalPages > 0) {
      const clamped = Math.max(1, Math.min(targetPage, totalPages));
      setPageNumber(clamped);
      setPageInput(String(clamped));
    }
  }, [targetPage, totalPages]);

  // Render whenever page or zoom changes
  useEffect(() => {
    if (!loadingDoc && totalPages > 0 && !error) {
      void renderPage(pageNumber, scale);
      onPageChange?.(pageNumber);
    }
  }, [loadingDoc, totalPages, pageNumber, scale, error, renderPage, onPageChange]);

  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  const goToPage = (next: number) => {
    if (totalPages < 1) return;
    const clamped = Math.max(1, Math.min(next, totalPages));
    setPageNumber(clamped);
    setPageInput(String(clamped));
  };

  const handleToggleFullscreen = async () => {
    if (!containerRef.current) return;
    try {
      if (!document.fullscreenElement) {
        await containerRef.current.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      // Fullscreen may not be supported in some embedded browsers
    }
  };

  return (
    <div
      ref={containerRef}
      className="flex flex-col overflow-hidden rounded-2xl border border-brand-cream-dark bg-white shadow-card"
    >
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-brand-cream-dark bg-brand-cream/60 px-3 py-2.5 sm:px-4">
        {/* Page Navigation */}
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => goToPage(pageNumber - 1)}
            disabled={pageNumber <= 1 || loadingDoc}
            aria-label="Previous page"
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const parsed = Number.parseInt(pageInput, 10);
              if (!Number.isNaN(parsed)) goToPage(parsed);
            }}
            className="flex items-center gap-1.5 text-xs font-semibold text-brand-ink"
          >
            <input
              aria-label="Current page number"
              value={pageInput}
              onChange={(e) => setPageInput(e.target.value)}
              onBlur={() => {
                const parsed = Number.parseInt(pageInput, 10);
                if (!Number.isNaN(parsed)) goToPage(parsed);
                else setPageInput(String(pageNumber));
              }}
              className="h-8 w-12 rounded-lg border border-brand-cream-dark bg-white text-center text-xs font-bold text-brand-ink focus:border-brand-blue focus:outline-none"
            />
            <span className="text-brand-muted">/ {totalPages || "—"}</span>
          </form>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => goToPage(pageNumber + 1)}
            disabled={pageNumber >= totalPages || loadingDoc}
            aria-label="Next page"
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>

        {/* Zoom + Fullscreen + Download */}
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setScale((s) => Math.max(0.6, Number((s - 0.15).toFixed(2))))}
            disabled={loadingDoc}
            aria-label="Zoom out"
          >
            <ZoomOut className="h-4 w-4" />
          </Button>
          <span className="min-w-[46px] text-center text-xs font-bold text-brand-ink">
            {Math.round(scale * 100)}%
          </span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setScale((s) => Math.min(2.2, Number((s + 0.15).toFixed(2))))}
            disabled={loadingDoc}
            aria-label="Zoom in"
          >
            <ZoomIn className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setScale(1.15)}
            disabled={loadingDoc}
            title="Reset zoom"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => void handleToggleFullscreen()}
            aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
          >
            {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </Button>
          {downloadAllowed ? (
            <Button type="button" variant="soft" size="sm" asChild>
              <a
                href={`${resolvedUrl}?download=1`}
                target="_blank"
                rel="noopener noreferrer"
                download
              >
                <Download className="h-4 w-4" />
                <span className="hidden sm:inline">Download</span>
              </a>
            </Button>
          ) : null}
        </div>
      </div>

      {/* Canvas Viewport */}
      <div className="relative flex min-h-[520px] max-h-[78vh] flex-1 items-start justify-center overflow-auto bg-[#ECE8DF] p-4 sm:p-6">
        {loadingDoc ? (
          <div className="my-auto py-16">
            <Spinner label={`Loading ${title}...`} />
          </div>
        ) : error ? (
          <div className="my-auto max-w-md space-y-4 text-center">
            <Alert variant="error" title="Could not display PDF">
              {error}
            </Alert>
            <div className="flex justify-center gap-2">
              <Button variant="primary" size="sm" onClick={() => setReloadNonce((n) => n + 1)}>
                Retry
              </Button>
              {downloadAllowed ? (
                <Button variant="outline" size="sm" asChild>
                  <a href={`${resolvedUrl}?download=1`} target="_blank" rel="noopener noreferrer">
                    Download PDF Instead
                  </a>
                </Button>
              ) : null}
            </div>
          </div>
        ) : (
          <div className="relative">
            {renderingPage ? (
              <div className="absolute inset-0 z-10 flex items-center justify-center rounded-lg bg-white/60">
                <Spinner label="Rendering page..." />
              </div>
            ) : null}
            <canvas
              ref={canvasRef}
              aria-label={`${title} page ${pageNumber}`}
              className="rounded-lg bg-white shadow-soft"
            />
          </div>
        )}
      </div>
    </div>
  );
}
