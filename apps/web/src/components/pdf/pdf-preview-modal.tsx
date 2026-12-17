"use client";

import { X } from "lucide-react";
import { useEffect } from "react";

import { PdfReader } from "@/components/pdf/pdf-reader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface PdfPreviewModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  fileUrl: string;
  downloadAllowed?: boolean;
  metaTags?: string[];
}

export function PdfPreviewModal({
  open,
  onClose,
  title,
  subtitle,
  fileUrl,
  downloadAllowed = true,
  metaTags = [],
}: PdfPreviewModalProps) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="flex max-h-[94vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl bg-brand-cream shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-brand-cream-dark bg-white px-5 py-4">
          <div className="space-y-1">
            <h2 className="text-lg font-extrabold text-brand-ink">{title}</h2>
            {subtitle ? <p className="text-xs text-brand-muted">{subtitle}</p> : null}
            {metaTags.length > 0 ? (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {metaTags.map((tag) => (
                  <Badge key={tag} variant="cream">
                    {tag}
                  </Badge>
                ))}
              </div>
            ) : null}
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close document preview">
            <X className="h-5 w-5" />
          </Button>
        </div>

        <div className="flex-1 overflow-auto p-3 sm:p-5">
          <PdfReader fileUrl={fileUrl} title={title} downloadAllowed={downloadAllowed} />
        </div>
      </div>
    </div>
  );
}
