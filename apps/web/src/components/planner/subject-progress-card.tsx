"use client";

import type { SubjectProgressItem } from "@smartstudy/shared-types";
import { AlertCircle, ArrowRight, BookOpen, Clock } from "lucide-react";
import Link from "next/link";

import { getSubjectTheme } from "@/components/brand/study-mascot";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { formatMinutesCompact } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

interface SubjectProgressCardProps {
  subject: SubjectProgressItem;
}

export function SubjectProgressCard({ subject }: SubjectProgressCardProps) {
  const theme = getSubjectTheme(subject.subject_name);
  const SubjectIcon = theme.icon;
  const continueHref = subject.canonical_book_id
    ? `/dashboard/library/books/${subject.canonical_book_id}`
    : `/dashboard/library?subject_id=${subject.subject_id}`;

  return (
    <Card className="group h-full overflow-hidden transition-all hover:-translate-y-0.5 hover:border-brand-blue hover:shadow-soft">
      <div className={`h-1.5 w-full ${theme.stripClass}`} />
      <CardContent className="flex h-full flex-col justify-between gap-4 p-5">
        <div className="space-y-3">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-start gap-3">
              <div
                className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl ${theme.iconBgClass} ${theme.iconTextClass}`}
              >
                <SubjectIcon className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <h3 className="font-extrabold text-brand-ink group-hover:text-brand-blue">
                  {subject.subject_name}
                </h3>
                <p className="line-clamp-1 text-xs text-brand-muted">
                  {subject.canonical_book_title ?? "Explore syllabus notes & past papers"}
                </p>
              </div>
            </div>
            {subject.needs_attention ? (
              <Badge variant="coral">Needs Focus</Badge>
            ) : (
              <Badge variant="green">On Track</Badge>
            )}
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs font-bold">
              <span className="text-brand-muted">
                {subject.total_chapters > 0
                  ? `${subject.completed_chapters} / ${subject.total_chapters} chapters completed`
                  : "Ready to start chapters"}
              </span>
              <span className="text-brand-blue">{subject.completion_percentage.toFixed(0)}%</span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-brand-cream">
              <div
                className={`h-full rounded-full transition-all ${theme.progressBarClass}`}
                style={{ width: `${Math.min(100, Math.max(0, subject.completion_percentage))}%` }}
              />
            </div>
          </div>

          {subject.attention_reason ? (
            <p className="flex items-start gap-1.5 rounded-xl bg-brand-coral-soft/60 px-2.5 py-2 text-xs font-medium text-brand-coral">
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{subject.attention_reason}</span>
            </p>
          ) : null}
        </div>

        <div className="space-y-2 border-t border-brand-cream-dark pt-3">
          <div className="flex items-center justify-between text-xs text-brand-muted">
            <span className="inline-flex items-center gap-1 font-semibold text-brand-ink">
              <Clock className="h-3.5 w-3.5 text-brand-blue" />
              {formatMinutesCompact(subject.total_study_minutes)} studied
            </span>
            <Link
              href={`/dashboard/progress?subjectId=${subject.subject_id}`}
              className="inline-flex items-center gap-1 font-bold text-brand-muted hover:text-brand-blue"
            >
              <BookOpen className="h-3.5 w-3.5" />
              Chapters
            </Link>
          </div>

          <Link
            href={continueHref}
            className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-brand-cream/80 px-3 py-2 text-xs font-extrabold text-brand-blue transition-colors hover:bg-brand-blue hover:text-white"
          >
            Continue Learning
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>

          {subject.last_studied_at ? (
            <p className="text-[11px] text-brand-muted">
              Last studied: {formatDateReadable(subject.last_studied_at)}
            </p>
          ) : null}
        </div>
      </CardContent>
    </Card>
  );
}
