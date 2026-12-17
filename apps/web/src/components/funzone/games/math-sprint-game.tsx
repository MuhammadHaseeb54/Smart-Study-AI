"use client";

import { motion } from "framer-motion";
import { ArrowRight, BookOpen, CheckCircle2, Flag, Gauge, XCircle } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface MathQuestion {
  id: string;
  question_type: string;
  prompt: string;
  options: Array<{ key: string; text: string }>;
  book_id?: string | null;
  chapter_id?: string | null;
  source_page?: number | null;
  verification_status?: string;
}

interface MathSprintGameProps {
  session: FunZoneSessionState;
  onActiveQuestionChange?: (questionId: string) => void;
  onSubmitEvent: (
    eventType: "answer",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

export function MathSprintGame({
  session,
  onActiveQuestionChange,
  onSubmitEvent,
  onAllComplete,
}: MathSprintGameProps) {
  const isUrdu = session.content_language === "urdu";
  const questions: MathQuestion[] = session.game_state.questions ?? [];
  const answeredIds: string[] = session.progress_state.answered_ids ?? [];
  const correctCount: number = session.progress_state.correct_count ?? 0;

  const firstUnanswered = Math.max(
    0,
    questions.findIndex((q) => !answeredIds.includes(q.id))
  );
  const [idx, setIdx] = useState(
    answeredIds.length >= questions.length ? Math.max(0, questions.length - 1) : firstUnanswered
  );
  const [numericInput, setNumericInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    qId: string;
    correct: boolean;
    correctAnswer: string;
    explanation: string;
  } | null>(null);

  const q = questions[idx];

  useEffect(() => {
    if (q && onActiveQuestionChange) {
      onActiveQuestionChange(q.id);
    }
    setNumericInput("");
  }, [q, onActiveQuestionChange]);

  if (!q) return null;

  const isAnswered = answeredIds.includes(q.id);
  const isLast = idx >= questions.length - 1;
  // Car moves smoothly along the track based on correct answers!
  const carProgressPct =
    questions.length > 0 ? Math.min(90, Math.round((correctCount / questions.length) * 86) + 4) : 4;
  const rivalProgressPct =
    questions.length > 0 ? Math.min(82, Math.round((answeredIds.length / questions.length) * 70) + 6) : 6;

  const submitChoice = async (opt: { key: string; text: string }) => {
    if (isAnswered || submitting) return;
    setSubmitting(true);
    const res = await onSubmitEvent(
      "answer",
      { question_id: q.id, option_key: opt.key, answer: opt.text },
      `math_${q.id}`
    );
    setSubmitting(false);
    if (res) {
      setFeedback({
        qId: q.id,
        correct: Boolean(res.is_correct),
        correctAnswer: String(res.feedback?.correct_answer ?? ""),
        explanation: String(res.feedback?.explanation ?? ""),
      });
    }
  };

  const submitNumeric = async () => {
    if (isAnswered || submitting || !numericInput.trim()) return;
    setSubmitting(true);
    const res = await onSubmitEvent(
      "answer",
      { question_id: q.id, answer: numericInput.trim() },
      `math_${q.id}`
    );
    setSubmitting(false);
    if (res) {
      setFeedback({
        qId: q.id,
        correct: Boolean(res.is_correct),
        correctAnswer: String(res.feedback?.correct_answer ?? ""),
        explanation: String(res.feedback?.explanation ?? ""),
      });
    }
  };

  const handleNext = () => {
    if (isLast || answeredIds.length >= questions.length) {
      onAllComplete();
    } else {
      setIdx((i) => Math.min(questions.length - 1, i + 1));
    }
  };

  return (
    <div
      dir={isUrdu ? "rtl" : "ltr"}
      className={`overflow-hidden rounded-[30px] border-4 border-[#2DD4BF] bg-gradient-to-b from-[#0E7490] via-[#115E59] to-[#134E4A] shadow-xl ${
        isUrdu ? "urdu-text" : ""
      }`}
    >
      {/* 1. LIVE ANIMATED MATHEMATICS RACING TRACK (Template Image 4!) */}
      <div
        dir="ltr"
        className="relative overflow-hidden border-b-4 border-[#5EEAD4]/50 bg-gradient-to-b from-[#7DD3FC] via-[#BAE6FD] to-[#86EFAC] px-4 pb-4 pt-3"
      >
        <div className="mb-2 flex items-center justify-between text-xs font-black text-[#0F172A]">
          <span className="inline-flex items-center gap-1 rounded-full bg-white/90 px-3 py-1 shadow-2xs">
            <Gauge className="h-3.5 w-3.5 text-[#E65B45]" />
            LAP {idx + 1} / {questions.length}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-[#FDE047] px-3 py-1 text-[#713F12] shadow-2xs">
            RANK #{correctCount >= answeredIds.length ? 1 : 2}
          </span>
        </div>

        {/* Road & Dual Lanes */}
        <div className="relative space-y-2 rounded-2xl border-2 border-[#475569] bg-[#334155] px-3 py-3 shadow-inner">
          {/* Checkered Finish Line on Right */}
          <div className="pointer-events-none absolute bottom-0 right-3 top-0 flex flex-col items-center justify-center border-l-4 border-dashed border-white/80 pl-1">
            <Flag className="h-5 w-5 text-[#FDE047]" />
          </div>

          {/* Lane 1: Student Turbo Car */}
          <div className="relative h-8 w-full rounded-full bg-[#475569]/70">
            <motion.div
              animate={{ left: `${carProgressPct}%` }}
              transition={{ type: "spring", stiffness: 120, damping: 16 }}
              className="absolute top-1/2 -translate-y-1/2 flex items-center gap-1"
            >
              <span className="rounded-full bg-[#F43F5E] px-2 py-0.5 text-[10px] font-black text-white shadow">
                YOU
              </span>
              <span className="text-2xl leading-none">🏎️</span>
            </motion.div>
          </div>

          {/* Dashed Highway Divider */}
          <div className="border-t-2 border-dashed border-[#FDE047]/65" />

          {/* Lane 2: Zuno Pace Car */}
          <div className="relative h-7 w-full rounded-full bg-[#475569]/50">
            <motion.div
              animate={{ left: `${rivalProgressPct}%` }}
              transition={{ type: "spring", stiffness: 100, damping: 18 }}
              className="absolute top-1/2 -translate-y-1/2 flex items-center gap-1 opacity-90"
            >
              <span className="rounded-full bg-[#38BDF8] px-2 py-0.5 text-[9px] font-black text-[#082F49]">
                ZUNO
              </span>
              <span className="text-xl leading-none">🚙</span>
            </motion.div>
          </div>
        </div>
      </div>

      {/* 2. RACING COCKPIT QUESTION & GOLDEN SPEED ANSWER PILLS */}
      <motion.div
        key={q.id}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-5 p-5 sm:p-7"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Badge variant="green">
            <BookOpen className="mr-1 inline h-3 w-3" />
            {isUrdu ? "تصدیق شدہ نصابی سوال" : "Verified Textbook"}
            {q.source_page ? ` · p.${q.source_page}` : ""}
          </Badge>
          <span className="text-xs font-extrabold text-[#99F6E4]">
            {isUrdu ? "درست جواب سے گاڑی آگے بڑھے گی!" : "Correct answers boost your racer!"}
          </span>
        </div>

        <h2 className="text-center font-heading text-lg font-black leading-relaxed text-white sm:text-2xl">
          {q.prompt}
        </h2>

        {q.options && q.options.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {q.options.map((opt) => (
              <motion.button
                key={opt.key}
                type="button"
                whileHover={!isAnswered ? { scale: 1.03, y: -2 } : undefined}
                whileTap={!isAnswered ? { scale: 0.96 } : undefined}
                disabled={isAnswered || submitting}
                onClick={() => void submitChoice(opt)}
                className="flex items-center justify-center gap-3 rounded-full border-b-4 border-[#CA8A04] bg-gradient-to-b from-[#FEF08A] to-[#FACC15] px-5 py-3.5 text-center text-sm font-black text-[#422006] shadow-md transition hover:from-[#86EFAC] hover:to-[#4ADE80] hover:border-[#15803D] hover:text-[#052E16] disabled:opacity-70"
              >
                <span
                  dir="ltr"
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white/80 text-xs font-black text-[#1E293B]"
                >
                  {opt.key}
                </span>
                <span dir="auto" className="[unicode-bidi:isolate]">
                  {opt.text}
                </span>
              </motion.button>
            ))}
          </div>
        ) : (
          <div className="mx-auto flex max-w-lg flex-col gap-3 sm:flex-row">
            <Input
              dir="ltr"
              value={numericInput}
              disabled={isAnswered || submitting}
              onChange={(e) => setNumericInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") void submitNumeric();
              }}
              placeholder={
                isUrdu
                  ? "عددی جواب درج کریں (مثلاً 5 یا 1/2)"
                  : "Type exact answer (e.g. 5, 0.5, 1/2)"
              }
              className="rounded-full border-2 border-[#5EEAD4] bg-white px-5 font-mono text-base font-bold text-[#0F172A]"
            />
            <Button
              type="button"
              disabled={isAnswered || submitting || !numericInput.trim()}
              onClick={() => void submitNumeric()}
              className="rounded-full bg-[#FACC15] px-7 font-black text-[#422006] shadow-md hover:bg-[#4ADE80] hover:text-[#052E16]"
            >
              {isUrdu ? "جواب چیک کریں" : "BOOST!"}
            </Button>
          </div>
        )}

        {feedback && feedback.qId === q.id ? (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className={`space-y-2 rounded-3xl border-2 p-4 ${
              feedback.correct
                ? "border-[#4ADE80] bg-[#14532D]/90 text-[#DCFCE7]"
                : "border-[#FB7185] bg-[#881337]/90 text-[#FFE4E6]"
            }`}
          >
            <div className="flex items-center gap-2 text-sm font-black">
              {feedback.correct ? (
                <CheckCircle2 className="h-5 w-5 text-[#4ADE80]" />
              ) : (
                <XCircle className="h-5 w-5 text-[#FDA4AF]" />
              )}
              <span>
                {feedback.correct
                  ? isUrdu
                    ? "ٹربو بوسٹ! بالکل درست حل!"
                    : "TURBO BOOST! Correct Answer!"
                  : isUrdu
                    ? `درست جواب: ${feedback.correctAnswer}`
                    : `Correct Answer: ${feedback.correctAnswer}`}
              </span>
            </div>
            {feedback.explanation ? (
              <p className="text-xs font-semibold leading-relaxed opacity-95">
                {feedback.explanation}
              </p>
            ) : null}
            <Button
              type="button"
              onClick={handleNext}
              className="mt-2 rounded-full bg-[#FACC15] px-6 font-black text-[#422006] hover:bg-[#FDE047]"
            >
              {isLast
                ? isUrdu
                  ? "ریس ختم کریں"
                  : "Cross Finish Line!"
                : isUrdu
                  ? "اگلا لیپ"
                  : "Next Lap"}
              <ArrowRight className={`h-4 w-4 ${isUrdu ? "rotate-180" : ""}`} />
            </Button>
          </motion.div>
        ) : isAnswered ? (
          <Button type="button" onClick={handleNext} className="rounded-full bg-[#FACC15] font-black text-[#422006]">
            {isLast ? (isUrdu ? "نتیجہ دیکھیں" : "Finish") : isUrdu ? "اگلا سوال" : "Next"}
          </Button>
        ) : null}
      </motion.div>
    </div>
  );
}
