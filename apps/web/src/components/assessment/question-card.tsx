"use client";

import type {
  AttemptQuestionPublic,
  AttemptQuestionReviewItem,
  QuestionOptionPublic,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  CheckCircle2,
  Flag,
  Sparkles,
  XCircle,
} from "lucide-react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

const BRAIN_BLAST_TONES = [
  {
    idle: "border-[#FF5C5C] bg-[#FF5C5C] text-white hover:brightness-105 shadow-sm",
    selected: "border-white bg-[#E04343] text-white shadow-lg ring-4 ring-[#FF5C5C]/45 scale-[1.01]",
    badge: "bg-black/20 text-white",
    selectedBadge: "bg-white text-[#E04343]",
    text: "text-white",
  },
  {
    idle: "border-[#22C55E] bg-[#22C55E] text-white hover:brightness-105 shadow-sm",
    selected: "border-white bg-[#16A34A] text-white shadow-lg ring-4 ring-[#22C55E]/45 scale-[1.01]",
    badge: "bg-black/20 text-white",
    selectedBadge: "bg-white text-[#16A34A]",
    text: "text-white",
  },
  {
    idle: "border-[#FACC15] bg-[#FDE047] text-slate-900 hover:brightness-105 shadow-sm",
    selected: "border-slate-900 bg-[#FACC15] text-slate-950 shadow-lg ring-4 ring-[#FACC15]/50 scale-[1.01]",
    badge: "bg-black/15 text-slate-900",
    selectedBadge: "bg-slate-900 text-white",
    text: "text-slate-900",
  },
  {
    idle: "border-[#EF4444] bg-[#EF4444] text-white hover:brightness-105 shadow-sm",
    selected: "border-white bg-[#DC2626] text-white shadow-lg ring-4 ring-[#EF4444]/45 scale-[1.01]",
    badge: "bg-black/20 text-white",
    selectedBadge: "bg-white text-[#DC2626]",
    text: "text-white",
  },
];

export function MCQOption({
  option,
  optionIndex = 0,
  selected,
  onSelect,
  reviewState,
  disabled,
  isRtl = false,
}: {
  option: QuestionOptionPublic;
  optionIndex?: number;
  selected: boolean;
  onSelect?: () => void;
  reviewState?: "correct" | "incorrect" | "neutral";
  disabled?: boolean;
  isRtl?: boolean;
}) {
  const tone = BRAIN_BLAST_TONES[optionIndex % BRAIN_BLAST_TONES.length];
  let borderClass = "border-white/80 bg-white text-slate-900 hover:bg-amber-50 shadow-sm";
  let badgeClass = "bg-indigo-100 text-indigo-700";
  let textClass = "text-slate-900";

  if (reviewState === "correct") {
    borderClass = "border-emerald-500 bg-emerald-50";
    badgeClass = "bg-emerald-600 text-white";
    textClass = "text-slate-900";
  } else if (reviewState === "incorrect") {
    borderClass = "border-red-500 bg-red-50";
    badgeClass = "bg-red-600 text-white";
    textClass = "text-slate-900";
  } else if (reviewState === "neutral") {
    borderClass = "border-slate-200 bg-slate-50";
    badgeClass = "bg-slate-200 text-slate-700";
    textClass = "text-slate-800";
  } else if (selected) {
    // Purple Mobile Quiz Template (Image 4): Sunny Yellow selected pill!
    borderClass = "border-slate-900 bg-[#FDE047] text-slate-950 shadow-md ring-2 ring-amber-300";
    badgeClass = "bg-slate-900 text-white";
    textClass = "text-slate-950";
  } else if (tone) {
    // Keep subtle crisp pill look matching Image 4
    borderClass = "border-indigo-100 bg-white text-slate-900 hover:border-amber-300 hover:bg-amber-50/70 shadow-sm";
  }

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onSelect}
      dir={isRtl ? "rtl" : "ltr"}
      className={`flex min-h-[54px] w-full items-center gap-3 rounded-full border-2 px-4 py-3 text-left transition-all ${borderClass} ${
        disabled ? "cursor-default" : "cursor-pointer active:scale-[0.98]"
      }`}
    >
      <span
        className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-extrabold shadow-xs ${badgeClass}`}
      >
        {option.option_label}
      </span>
      <span
        className={`flex-1 text-sm font-bold leading-snug sm:text-base ${textClass} ${
          isRtl ? "urdu-text text-right" : ""
        }`}
      >
        {option.option_text}
      </span>
      {reviewState === "correct" ? (
        <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
      ) : reviewState === "incorrect" ? (
        <XCircle className="h-5 w-5 shrink-0 text-red-600" />
      ) : null}
    </button>
  );
}

export function QuestionCard({
  question,
  index,
  total,
  selectedOptionId,
  answerText,
  isMarkedForReview,
  onSelectOption,
  onChangeAnswerText,
  onToggleReview,
}: {
  question: AttemptQuestionPublic;
  index: number;
  total: number;
  selectedOptionId: string | null;
  answerText: string;
  isMarkedForReview: boolean;
  onSelectOption: (optionId: string) => void;
  onChangeAnswerText: (text: string) => void;
  onToggleReview: () => void;
}) {
  const isObjective =
    question.question_type === "mcq" || question.question_type === "true_false";

  const progressPct = total > 0 ? Math.round(((index + 1) / total) * 100) : 0;

  return (
    <Card className="overflow-hidden border-brand-blue/25 shadow-card">
      <div className="h-2 w-full bg-brand-cream">
        <div
          className="h-full bg-brand-blue transition-all"
          style={{ width: `${progressPct}%` }}
        />
      </div>
      <CardContent className="space-y-5 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="blue">
              Question {index + 1} of {total}
            </Badge>
            {question.section_label ? (
              <Badge variant="cream">{question.section_label}</Badge>
            ) : null}
            <Badge variant="cream">
              {question.marks} {question.marks === 1 ? "Mark" : "Marks"}
            </Badge>
            {question.source_type === "ai_generated" ? (
              <Badge variant="coral">
                <Sparkles className="mr-1 h-3 w-3" />
                AI Generated Practice
              </Badge>
            ) : question.source_type === "past_paper" && question.source_year ? (
              <Badge variant="green">Past Paper {question.source_year}</Badge>
            ) : null}
          </div>

          <button
            type="button"
            onClick={onToggleReview}
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
              isMarkedForReview
                ? "border-amber-400 bg-amber-50 text-amber-800"
                : "border-brand-cream-dark bg-white text-brand-muted hover:text-brand-ink"
            }`}
          >
            <Flag className="h-3.5 w-3.5" />
            {isMarkedForReview ? "Marked for Review" : "Mark for Review"}
          </button>
        </div>

        {(question.chapter_title || question.topic_name) && (
          <p className="text-xs font-medium text-brand-muted">
            {[question.chapter_title, question.topic_name].filter(Boolean).join(" • ")}
          </p>
        )}

        <h2
          dir={question.language === "urdu" ? "rtl" : "ltr"}
          className={`text-lg font-extrabold leading-relaxed text-brand-ink sm:text-xl ${
            question.language === "urdu" ? "urdu-text text-right" : ""
          }`}
        >
          {question.question_text}
        </h2>

        {question.has_diagram && (
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              {question.diagram_note ||
                "This question references a figure or diagram in the original board paper."}
            </span>
          </div>
        )}

        {isObjective ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {question.options.map((opt, optIdx) => (
              <MCQOption
                key={opt.id}
                option={opt}
                optionIndex={optIdx}
                isRtl={question.language === "urdu"}
                selected={selectedOptionId === opt.id}
                onSelect={() => onSelectOption(opt.id)}
              />
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            <label className="block text-xs font-semibold uppercase tracking-wide text-brand-muted">
              Your Written Answer (Self-Practice & Reference Review)
            </label>
            <textarea
              rows={6}
              value={answerText}
              onChange={(e) => onChangeAnswerText(e.target.value)}
              placeholder="Write your clear board-style answer with definitions, formulas, and steps..."
              className="w-full rounded-2xl border border-brand-cream-dark bg-white p-4 text-sm leading-relaxed text-brand-ink focus:border-brand-blue focus:outline-none focus:ring-2 focus:ring-brand-blue/20"
            />
            <p className="text-xs text-brand-muted">
              Subjective responses are saved and compared against the verified reference guide after submission.
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function QuestionExplanation({
  item,
  index,
}: {
  item: AttemptQuestionReviewItem;
  index: number;
}) {
  const isObjective =
    item.question_type === "mcq" || item.question_type === "true_false";
  const statusBadge =
    item.is_correct === true
      ? { label: "Correct", variant: "green" as const }
      : item.is_correct === false
        ? { label: "Incorrect", variant: "coral" as const }
        : isObjective
          ? { label: "Unanswered", variant: "cream" as const }
          : { label: "Subjective (Self-Check)", variant: "blue" as const };

  return (
    <Card className="border-brand-cream-dark">
      <CardContent className="space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-bold text-brand-muted">Q{index + 1}</span>
            <Badge variant={statusBadge.variant}>{statusBadge.label}</Badge>
            {item.topic_name ? <Badge variant="cream">{item.topic_name}</Badge> : null}
            {item.source_type === "ai_generated" ? (
              <Badge variant="coral">AI Generated</Badge>
            ) : item.source_year ? (
              <Badge variant="cream">Past Paper {item.source_year}</Badge>
            ) : null}
          </div>
          <span className="text-xs font-semibold text-brand-muted">
            {isObjective
              ? `${item.obtained_marks} / ${item.marks} marks`
              : `${item.marks} marks (reference review)`}
          </span>
        </div>

        <p className="text-base font-bold text-brand-ink">{item.question_text}</p>

        {isObjective && item.options.length > 0 ? (
          <div className="grid gap-2 sm:grid-cols-2">
            {item.options.map((opt) => {
              const isSelected = opt.id === item.selected_option_id;
              const state = opt.is_correct
                ? "correct"
                : isSelected && !opt.is_correct
                  ? "incorrect"
                  : "neutral";
              return (
                <MCQOption
                  key={opt.id}
                  option={opt}
                  selected={isSelected}
                  reviewState={state}
                  disabled
                />
              );
            })}
          </div>
        ) : (
          <div className="space-y-3">
            <div className="rounded-xl bg-brand-cream/70 p-3.5 text-sm">
              <p className="text-xs font-bold uppercase tracking-wide text-brand-muted">
                Your Saved Answer
              </p>
              <p className="mt-1 whitespace-pre-wrap text-brand-ink">
                {item.answer_text || "No response submitted."}
              </p>
            </div>
            {item.correct_answer_guide ? (
              <div className="rounded-xl border border-brand-green/30 bg-brand-green-soft/50 p-3.5 text-sm">
                <p className="text-xs font-bold uppercase tracking-wide text-brand-green-dark">
                  Verified Reference Answer / Marking Guide
                </p>
                <p className="mt-1 whitespace-pre-wrap text-brand-ink">
                  {item.correct_answer_guide}
                </p>
              </div>
            ) : null}
            {item.ai_indicative_feedback ? (
              <div className="rounded-xl border border-brand-blue/25 bg-brand-blue-soft/40 p-3.5 text-xs text-brand-ink">
                {item.ai_indicative_feedback}
              </div>
            ) : null}
          </div>
        )}

        {item.explanation ? (
          <div className="rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-3.5 text-sm text-brand-ink">
            <span className="font-bold">Explanation: </span>
            {item.explanation}
          </div>
        ) : null}

        <div className="flex flex-wrap items-center gap-3 pt-1">
          {item.source_book_id ? (
            <Link
              href={`/dashboard/library/books/${item.source_book_id}${
                item.source_page ? `?page=${item.source_page}` : ""
              }`}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-blue hover:underline"
            >
              <BookOpen className="h-3.5 w-3.5" />
              Open Textbook Reference{item.source_page ? ` (Page ${item.source_page})` : ""}
            </Link>
          ) : null}
          <Link
            href={`/dashboard/ai-tutor?prompt=${encodeURIComponent(
              `Explain this question step-by-step: ${item.question_text}`
            )}`}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-coral hover:underline"
          >
            <Bot className="h-3.5 w-3.5" />
            Ask AI Tutor to Explain
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
