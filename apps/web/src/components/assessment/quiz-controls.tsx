"use client";

import { Clock, Flag, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { Card, CardContent } from "@/components/ui/card";

export function QuizTimer({
  initialRemainingSeconds,
  onExpire,
}: {
  initialRemainingSeconds: number;
  onExpire?: () => void;
}) {
  const [secondsLeft, setSecondsLeft] = useState(Math.max(0, initialRemainingSeconds));

  useEffect(() => {
    setSecondsLeft(Math.max(0, initialRemainingSeconds));
  }, [initialRemainingSeconds]);

  useEffect(() => {
    if (secondsLeft <= 0) {
      onExpire?.();
      return;
    }
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          window.clearInterval(timer);
          onExpire?.();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [secondsLeft <= 0, onExpire]);

  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;
  const formatted = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  const isCritical = secondsLeft <= 120;

  return (
    <div
      className={`inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 font-mono text-sm font-extrabold ${
        isCritical
          ? "border-brand-coral bg-brand-coral-soft text-brand-coral animate-pulse"
          : "border-brand-blue/30 bg-brand-blue-soft text-brand-blue"
      }`}
      aria-live="polite"
    >
      <Clock className="h-4 w-4" />
      <span>{formatted}</span>
    </div>
  );
}

export function QuizProgress({
  answeredCount,
  totalCount,
  markedCount,
}: {
  answeredCount: number;
  totalCount: number;
  markedCount: number;
}) {
  const pct = totalCount > 0 ? Math.round((answeredCount / totalCount) * 100) : 0;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs font-semibold text-brand-muted">
        <span>
          Answered {answeredCount} / {totalCount} ({pct}%)
        </span>
        {markedCount > 0 ? (
          <span className="inline-flex items-center gap-1 text-amber-700">
            <Flag className="h-3 w-3" />
            {markedCount} marked
          </span>
        ) : null}
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-brand-cream-dark">
        <div
          className="h-full rounded-full bg-brand-blue transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export function QuestionNavigator({
  total,
  currentIndex,
  answeredSet,
  markedSet,
  onJump,
}: {
  total: number;
  currentIndex: number;
  answeredSet: Set<number>;
  markedSet: Set<number>;
  onJump: (index: number) => void;
}) {
  return (
    <Card className="border-brand-cream-dark">
      <CardContent className="space-y-3 p-4">
        <p className="text-xs font-bold uppercase tracking-wider text-brand-muted">
          Question Navigator
        </p>
        <div className="grid grid-cols-5 gap-2">
          {Array.from({ length: total }).map((_, idx) => {
            const isCurrent = idx === currentIndex;
            const isAnswered = answeredSet.has(idx);
            const isMarked = markedSet.has(idx);
            let cls = "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue";
            if (isCurrent) {
              cls = "border-brand-blue bg-brand-blue text-white shadow-sm";
            } else if (isMarked) {
              cls = "border-amber-400 bg-amber-50 text-amber-900";
            } else if (isAnswered) {
              cls = "border-brand-green/50 bg-brand-green-soft text-brand-green-dark";
            }
            return (
              <button
                key={idx}
                type="button"
                onClick={() => onJump(idx)}
                className={`flex h-9 items-center justify-center rounded-xl border text-xs font-bold transition-colors ${cls}`}
              >
                {idx + 1}
              </button>
            );
          })}
        </div>
        <div className="flex flex-wrap gap-3 pt-1 text-[11px] text-brand-muted">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-brand-green" /> Answered
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400" /> Marked
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full border border-brand-cream-dark bg-white" /> Unanswered
          </span>
        </div>
      </CardContent>
    </Card>
  );
}

export function MockTestInstructions({
  title,
  durationMinutes,
  totalQuestions,
  totalMarks,
}: {
  title: string;
  durationMinutes: number;
  totalQuestions: number;
  totalMarks: number;
}) {
  return (
    <div className="rounded-2xl border border-brand-blue/25 bg-brand-blue-soft/40 p-5 space-y-2.5">
      <div className="flex items-center gap-2 text-brand-blue font-bold text-sm">
        <ShieldCheck className="h-4 w-4" />
        <span>Exam Instructions — {title}</span>
      </div>
      <ul className="list-disc pl-5 text-xs leading-relaxed text-brand-ink space-y-1">
        <li>
          Duration: <strong>{durationMinutes} minutes</strong> enforced server-side. Auto-submits when time ends.
        </li>
        <li>
          Questions: <strong>{totalQuestions}</strong> • Total Marks: <strong>{totalMarks}</strong>.
        </li>
        <li>
          Answers are saved automatically as you navigate. Answer keys and explanations unlock only after submission.
        </li>
      </ul>
    </div>
  );
}
