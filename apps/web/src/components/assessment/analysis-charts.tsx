"use client";

import type { TopicFrequencyItem } from "@smartstudy/shared-types";

export function TopicFrequencyChart({ items }: { items: TopicFrequencyItem[] }) {
  if (!items.length) {
    return (
      <p className="py-6 text-center text-sm text-brand-muted">
        No verified past paper topic appearances available for this filter yet.
      </p>
    );
  }
  const top = items.slice(0, 8);
  const maxAppearances = Math.max(...top.map((i) => i.appearances), 1);

  return (
    <div className="space-y-3">
      {top.map((item) => {
        const widthPct = Math.max(8, Math.round((item.appearances / maxAppearances) * 100));
        return (
          <div key={`${item.topic_id ?? item.topic_name}`} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-semibold text-brand-ink">{item.topic_name}</span>
              <span className="shrink-0 font-bold text-brand-blue">
                {item.appearances}x • {item.paper_coverage_percentage}% papers
              </span>
            </div>
            <div className="h-3 w-full overflow-hidden rounded-full bg-brand-cream">
              <div
                className="h-full rounded-full bg-gradient-to-r from-brand-blue to-brand-green transition-all duration-500"
                style={{ width: `${widthPct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function YearWiseAnalysisChart({
  trends,
}: {
  trends: Array<{ exam_year: number; paper_count: number; question_count: number }>;
}) {
  if (!trends.length) {
    return (
      <p className="py-6 text-center text-sm text-brand-muted">
        No yearly past paper trend data available yet.
      </p>
    );
  }
  const maxQ = Math.max(...trends.map((t) => t.question_count), 1);

  return (
    <div className="flex h-44 items-end gap-3 pt-4">
      {trends.map((t) => {
        const heightPct = Math.max(12, Math.round((t.question_count / maxQ) * 100));
        return (
          <div key={t.exam_year} className="flex flex-1 flex-col items-center gap-1.5">
            <span className="text-[11px] font-bold text-brand-ink">{t.question_count}</span>
            <div className="flex h-28 w-full max-w-[44px] items-end rounded-xl bg-brand-cream p-1">
              <div
                className="w-full rounded-lg bg-brand-blue transition-all duration-500"
                style={{ height: `${heightPct}%` }}
                title={`${t.exam_year}: ${t.question_count} verified questions across ${t.paper_count} paper(s)`}
              />
            </div>
            <span className="text-xs font-bold text-brand-muted">{t.exam_year}</span>
          </div>
        );
      })}
    </div>
  );
}

export function ChapterPerformanceChart({
  chapters,
}: {
  chapters: Array<{
    chapter_title: string;
    accuracy_percentage?: number;
    share_percentage?: number;
    question_count?: number;
  }>;
}) {
  if (!chapters.length) {
    return (
      <p className="py-6 text-center text-sm text-brand-muted">
        No chapter breakdown data available yet.
      </p>
    );
  }
  return (
    <div className="space-y-3">
      {chapters.slice(0, 8).map((ch) => {
        const val = ch.accuracy_percentage ?? ch.share_percentage ?? 0;
        const barColor =
          ch.accuracy_percentage !== undefined
            ? val >= 80
              ? "bg-brand-green"
              : val >= 60
                ? "bg-brand-blue"
                : "bg-brand-coral"
            : "bg-brand-blue";
        return (
          <div key={ch.chapter_title} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-semibold text-brand-ink">{ch.chapter_title}</span>
              <span className="shrink-0 font-bold text-brand-muted">
                {val.toFixed(1)}%{ch.question_count !== undefined ? ` (${ch.question_count})` : ""}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-brand-cream">
              <div
                className={`h-full rounded-full ${barColor}`}
                style={{ width: `${Math.max(4, Math.min(100, Math.round(val)))}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
