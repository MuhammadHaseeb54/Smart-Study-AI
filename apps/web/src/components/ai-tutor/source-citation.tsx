"use client";

import type { AiMessageSourceItem } from "@smartstudy/shared-types";
import { BookOpen, ExternalLink } from "lucide-react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";

interface SourceCitationListProps {
  sources: AiMessageSourceItem[];
}

export function SourceCitationList({ sources }: SourceCitationListProps) {
  if (sources.length === 0) return null;

  return (
    <div className="mt-4 space-y-2 border-t border-brand-cream-dark pt-3">
      <p className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wider text-brand-muted">
        <BookOpen className="h-3.5 w-3.5 text-brand-blue" />
        Verified Textbook Sources ({sources.length})
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {sources.map((src, idx) => {
          const pageLabel =
            src.page_start && src.page_end && src.page_end !== src.page_start
              ? `Pages ${src.page_start}–${src.page_end}`
              : src.page_start
                ? `Page ${src.page_start}`
                : "Page unavailable";

          return (
            <div
              key={src.id}
              className="rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-3 text-xs space-y-1.5"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="space-y-0.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge variant="green" className="px-2 py-0.5 text-[10px]">
                      Source {idx + 1}
                    </Badge>
                    <Badge variant="outline" className="px-2 py-0.5 text-[10px]">
                      {pageLabel}
                    </Badge>
                  </div>
                  <p className="font-extrabold text-brand-ink">{src.resource_title}</p>
                  {src.chapter_title ? (
                    <p className="font-semibold text-brand-blue">{src.chapter_title}</p>
                  ) : null}
                </div>
              </div>

              {src.snippet ? (
                <p className="line-clamp-2 text-[11px] leading-relaxed text-brand-muted">
                  “{src.snippet}”
                </p>
              ) : null}

              {src.open_url ? (
                <Link
                  href={src.open_url}
                  className="inline-flex items-center gap-1 pt-0.5 text-[11px] font-bold text-brand-blue hover:underline"
                >
                  Open Cited Textbook {src.page_start ? `(p. ${src.page_start})` : ""}
                  <ExternalLink className="h-3 w-3" />
                </Link>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
}
