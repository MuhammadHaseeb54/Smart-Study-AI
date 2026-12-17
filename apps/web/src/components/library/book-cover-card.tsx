"use client";

import type { ContentLanguage, ResourceType } from "@smartstudy/shared-types";
import { Bookmark, BookmarkCheck, BookOpen, Download, Eye } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { getSubjectTheme } from "@/components/brand/study-mascot";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatResourceType, resolveBackendAssetUrl } from "@/lib/content-api";

export interface LibraryCoverCardProps {
  id: string;
  resourceType: ResourceType;
  title: string;
  subtitle?: string | null;
  subjectName: string;
  classNameLabel: string;
  boardName: string;
  language: ContentLanguage;
  fileUrl: string;
  coverImageUrl?: string | null;
  downloadAllowed: boolean;
  isBookmarked?: boolean;
  metaExtra?: string | null;
  viewMode?: "grid" | "list";
  onToggleBookmark: () => void;
  onPreviewPdf?: () => void;
}

const RESOURCE_HEADER_STYLE: Record<ResourceType, { bg: string; pill: string; label: string }> = {
  book: { bg: "bg-gradient-to-br from-sky-500 to-blue-600", pill: "bg-slate-900 text-white", label: "TextBook" },
  learning_material: {
    bg: "bg-gradient-to-br from-emerald-500 to-teal-600",
    pill: "bg-slate-900 text-white",
    label: "Study Notes",
  },
  past_paper: {
    bg: "bg-gradient-to-br from-rose-500 to-red-600",
    pill: "bg-slate-900 text-white",
    label: "Past Paper",
  },
  model_paper: {
    bg: "bg-gradient-to-br from-indigo-500 to-blue-700",
    pill: "bg-amber-400 text-slate-950",
    label: "Model Paper",
  },
  pairing_scheme: {
    bg: "bg-gradient-to-br from-amber-500 to-orange-600",
    pill: "bg-slate-900 text-white",
    label: "Pairing Scheme",
  },
};

export function BookCoverCard({
  id,
  resourceType,
  title,
  subtitle,
  subjectName,
  classNameLabel,
  boardName,
  language,
  fileUrl,
  coverImageUrl,
  downloadAllowed,
  isBookmarked = false,
  metaExtra,
  viewMode = "grid",
  onToggleBookmark,
  onPreviewPdf,
}: LibraryCoverCardProps) {
  const subjectTheme = getSubjectTheme(subjectName);
  const SubjectIcon = subjectTheme.icon;
  const headerStyle = RESOURCE_HEADER_STYLE[resourceType];
  const [imgFailed, setImgFailed] = useState(false);

  const showCoverImg = Boolean(coverImageUrl) && !imgFailed;

  const coverBlock = (
    <div
      className={`relative overflow-hidden ${
        viewMode === "list"
          ? "h-full min-h-[140px] w-32 shrink-0 sm:w-40"
          : "h-56 w-full"
      } ${resourceType === "book" ? subjectTheme.stripClass : headerStyle.bg}`}
    >
      {showCoverImg && coverImageUrl ? (
        <div className="relative flex h-full w-full items-center justify-center bg-gradient-to-b from-slate-900/10 to-slate-900/30 p-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={resolveBackendAssetUrl(coverImageUrl)}
            alt={`${title} cover`}
            onError={() => setImgFailed(true)}
            className="h-full max-w-full rounded-lg object-contain shadow-lg ring-1 ring-black/15 transition-transform duration-300 group-hover:scale-105"
          />
          <span
            className={`absolute left-3 top-3 inline-flex rounded-full px-2.5 py-0.5 text-[10px] font-extrabold shadow-sm ${headerStyle.pill}`}
          >
            {headerStyle.label}
          </span>
          <span className="absolute right-3 top-3 rounded-lg bg-slate-900/75 px-2 py-0.5 text-[10px] font-bold text-white backdrop-blur-sm">
            {classNameLabel}
          </span>
        </div>
      ) : (
        <div className="relative flex h-full w-full flex-col justify-between p-3.5 text-white">
          {/* Subtle textbook spine stripe on the left */}
          <div
            className="pointer-events-none absolute inset-y-0 left-0 w-2.5 bg-black/15"
            aria-hidden="true"
          />
          <div className="flex items-start justify-between gap-2 pl-2">
            <span
              className={`inline-flex rounded-full px-2.5 py-0.5 text-[10px] font-extrabold shadow-sm ${headerStyle.pill}`}
            >
              {headerStyle.label}
            </span>
            <span className="rounded-lg bg-white/15 px-2 py-0.5 text-[10px] font-bold">
              {classNameLabel}
            </span>
          </div>

          <div className="flex items-center justify-between gap-2 pl-2" aria-hidden="true">
            <div className="min-w-0">
              <p className="truncate text-[11px] font-bold uppercase tracking-wider text-white/80">
                {boardName}
              </p>
              <p className="line-clamp-2 text-sm font-extrabold leading-snug text-white">
                {subjectName}
              </p>
            </div>
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white/20 backdrop-blur-sm">
              <SubjectIcon className="h-6 w-6 text-white" />
            </div>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <article
      className={`group overflow-hidden rounded-2xl border border-brand-cream-dark bg-white shadow-sm transition-all hover:-translate-y-0.5 hover:border-brand-blue hover:shadow-soft ${
        viewMode === "list" ? "flex flex-row" : "flex flex-col"
      }`}
    >
      {coverBlock}

      <div className="flex flex-1 flex-col justify-between gap-3 p-4">
        <div className="space-y-2">
          <div className="flex items-start justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge
                variant={
                  resourceType === "book"
                    ? "blue"
                    : resourceType === "past_paper"
                      ? "coral"
                      : resourceType === "pairing_scheme"
                        ? "yellow"
                        : "green"
                }
              >
                {formatResourceType(resourceType)}
              </Badge>
              <Badge variant="cream">{subjectName}</Badge>
            </div>

            <button
              type="button"
              onClick={onToggleBookmark}
              className="rounded-lg p-1 text-brand-muted transition hover:bg-brand-cream hover:text-brand-coral"
              aria-label={isBookmarked ? "Remove bookmark" : "Bookmark resource"}
            >
              {isBookmarked ? (
                <BookmarkCheck className="h-5 w-5 text-brand-coral" />
              ) : (
                <Bookmark className="h-5 w-5" />
              )}
            </button>
          </div>

          <div>
            <h3 className="line-clamp-2 text-sm font-extrabold text-brand-ink group-hover:text-brand-blue sm:text-base">
              {title}
            </h3>
            {subtitle ? (
              <p className="mt-0.5 line-clamp-1 text-xs text-brand-muted">{subtitle}</p>
            ) : null}
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold text-brand-muted">
            <span className="rounded-md bg-brand-cream/70 px-2 py-0.5 text-brand-ink">
              {boardName}
            </span>
            <span className="rounded-md bg-brand-cream/70 px-2 py-0.5 text-brand-ink">
              {classNameLabel}
            </span>
            <span className="rounded-md bg-brand-blue-soft px-2 py-0.5 text-brand-blue">
              {language === "urdu" ? "Urdu (اردو)" : "English"}
            </span>
            {metaExtra ? <span>• {metaExtra}</span> : null}
          </div>
        </div>

        <div className="flex gap-2 pt-1">
          {resourceType === "book" ? (
            <Button size="sm" variant="primary" className="flex-1" asChild>
              <Link href={`/dashboard/library/books/${id}`}>
                <BookOpen className="h-4 w-4" />
                View Book
              </Link>
            </Button>
          ) : (
            <Button size="sm" variant="primary" className="flex-1" onClick={onPreviewPdf}>
              <Eye className="h-4 w-4" />
              Preview PDF
            </Button>
          )}
          {downloadAllowed ? (
            <Button size="sm" variant="green" asChild title="Download PDF">
              <a
                href={`${resolveBackendAssetUrl(fileUrl)}?download=1`}
                target="_blank"
                rel="noopener noreferrer"
                download
                aria-label={`Download ${title}`}
              >
                <Download className="h-4 w-4" />
              </a>
            </Button>
          ) : null}
        </div>
      </div>
    </article>
  );
}
