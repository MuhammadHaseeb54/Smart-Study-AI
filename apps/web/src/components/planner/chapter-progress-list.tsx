"use client";

import type { ChapterProgressItem } from "@smartstudy/shared-types";
import { BookOpen, CheckCircle2, Clock, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatMinutesCompact } from "@/lib/planner-api";

interface ChapterProgressListProps {
  chapters: ChapterProgressItem[];
  busyChapterId?: string | null;
  onCompleteChapter: (chapterId: string) => Promise<void>;
  onUpdateProgress: (
    chapterId: string,
    payload: {
      status?: ChapterProgressItem["status"];
      completion_percentage?: number;
      estimated_minutes_override?: number;
    }
  ) => Promise<void>;
}

const CHAPTER_STATUS_BADGE: Record<
  ChapterProgressItem["status"],
  { label: string; variant: "green" | "blue" | "cream" }
> = {
  completed: { label: "Completed", variant: "green" },
  in_progress: { label: "In Progress", variant: "blue" },
  not_started: { label: "Not Started", variant: "cream" },
};

export function ChapterProgressList({
  chapters,
  busyChapterId,
  onCompleteChapter,
  onUpdateProgress,
}: ChapterProgressListProps) {
  const [editingEstimateId, setEditingEstimateId] = useState<string | null>(null);
  const [estimateInput, setEstimateInput] = useState<string>("");

  if (chapters.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-brand-cream-dark bg-white p-8 text-center">
        <p className="font-bold text-brand-ink">No published textbook chapters found</p>
        <p className="mt-1 text-sm text-brand-muted">
          Once your administrator publishes the official Punjab textbook for this subject and class,
          its chapters will appear here automatically.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {chapters.map((chapter) => {
        const badge = CHAPTER_STATUS_BADGE[chapter.status];
        const isBusy = busyChapterId === chapter.chapter_id;

        return (
          <div
            key={chapter.chapter_id}
            className="rounded-2xl border border-brand-cream-dark bg-white p-4 sm:p-5"
          >
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="outline">{chapter.subject_name}</Badge>
                  <Badge variant={badge.variant}>{badge.label}</Badge>
                  {chapter.start_page && chapter.end_page ? (
                    <span className="text-xs font-medium text-brand-muted">
                      Pages {chapter.start_page}–{chapter.end_page}
                    </span>
                  ) : null}
                  {chapter.completed_manually ? (
                    <span className="text-[11px] font-semibold text-brand-green-dark">
                      Verified by student
                    </span>
                  ) : null}
                </div>

                <h3 className="text-base font-extrabold text-brand-ink">
                  Chapter {chapter.chapter_number}: {chapter.chapter_title}
                </h3>

                <div className="flex flex-wrap items-center gap-4 text-xs text-brand-muted">
                  <span className="inline-flex items-center gap-1 font-semibold text-brand-ink">
                    <Clock className="h-3.5 w-3.5 text-brand-blue" />
                    Timer logged: {formatMinutesCompact(chapter.total_study_minutes)}
                  </span>
                  <span>Progress: {chapter.completion_percentage}%</span>
                  {chapter.estimated_minutes_override ? (
                    <span>Custom est.: {chapter.estimated_minutes_override}m</span>
                  ) : null}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button size="sm" variant="outline" asChild>
                  <Link href={`/dashboard/library/books/${chapter.book_id}`}>
                    <BookOpen className="h-3.5 w-3.5" />
                    Read Book
                  </Link>
                </Button>

                {chapter.status !== "completed" ? (
                  <>
                    <Button
                      size="sm"
                      variant="soft"
                      disabled={isBusy}
                      onClick={() =>
                        void onUpdateProgress(chapter.chapter_id, {
                          status: "in_progress",
                          completion_percentage: Math.min(90, Math.max(25, chapter.completion_percentage + 25)),
                        })
                      }
                    >
                      +25% Progress
                    </Button>
                    <Button
                      size="sm"
                      variant="green"
                      disabled={isBusy}
                      onClick={() => void onCompleteChapter(chapter.chapter_id)}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Mark Completed
                    </Button>
                  </>
                ) : (
                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={isBusy}
                    onClick={() =>
                      void onUpdateProgress(chapter.chapter_id, {
                        status: "in_progress",
                        completion_percentage: 50,
                      })
                    }
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Reopen
                  </Button>
                )}

                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    if (editingEstimateId === chapter.chapter_id) {
                      setEditingEstimateId(null);
                    } else {
                      setEditingEstimateId(chapter.chapter_id);
                      setEstimateInput(String(chapter.estimated_minutes_override ?? 60));
                    }
                  }}
                >
                  Est. Time
                </Button>
              </div>
            </div>

            <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-brand-cream">
              <div
                className="h-full rounded-full bg-brand-green transition-all"
                style={{ width: `${chapter.completion_percentage}%` }}
              />
            </div>

            {editingEstimateId === chapter.chapter_id ? (
              <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl bg-brand-cream/50 p-3">
                <label className="text-xs font-bold text-brand-ink">
                  Estimated study minutes for planner:
                </label>
                <input
                  type="number"
                  min={15}
                  max={600}
                  value={estimateInput}
                  onChange={(e) => setEstimateInput(e.target.value)}
                  className="w-24 rounded-lg border border-brand-cream-dark bg-white px-2.5 py-1 text-xs font-bold"
                />
                <Button
                  size="sm"
                  variant="primary"
                  disabled={isBusy}
                  onClick={async () => {
                    const parsed = Number.parseInt(estimateInput, 10);
                    if (!Number.isNaN(parsed) && parsed >= 15 && parsed <= 600) {
                      await onUpdateProgress(chapter.chapter_id, {
                        estimated_minutes_override: parsed,
                      });
                      setEditingEstimateId(null);
                    }
                  }}
                >
                  Save Estimate
                </Button>
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}
