"use client";

import type { QuizAttemptActiveResponse } from "@smartstudy/shared-types";
import { ArrowLeft, ArrowRight, CheckCircle2, Send } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { QuestionCard } from "@/components/assessment/question-card";
import {
  QuestionNavigator,
  QuizProgress,
  QuizTimer,
} from "@/components/assessment/quiz-controls";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export function AttemptRunner({
  attemptId,
  variant,
}: {
  attemptId: string;
  variant: "practice" | "mock";
}) {
  const router = useRouter();
  const [attempt, setAttempt] = useState<QuizAttemptActiveResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedMap, setSelectedMap] = useState<Record<string, string | null>>({});
  const [textMap, setTextMap] = useState<Record<string, string>>({});
  const [markedMap, setMarkedMap] = useState<Record<string, boolean>>({});
  const [savingIndicator, setSavingIndicator] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const submittingRef = useRef(false);

  const resultPath =
    variant === "mock"
      ? `/dashboard/mock-tests/${attemptId}/result`
      : `/dashboard/practice/${attemptId}/result`;

  const loadAttempt = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data =
        variant === "mock"
          ? await assessmentApi.getMockTestAttempt(attemptId)
          : await assessmentApi.getPracticeAttempt(attemptId);
      if (data.status !== "in_progress") {
        router.replace(resultPath);
        return;
      }
      setAttempt(data);
      const sel: Record<string, string | null> = {};
      const txt: Record<string, string> = {};
      const mk: Record<string, boolean> = {};
      for (const q of data.questions) {
        sel[q.question_id] = q.selected_option_id;
        txt[q.question_id] = q.answer_text ?? "";
        mk[q.question_id] = q.is_marked_for_review;
      }
      setSelectedMap(sel);
      setTextMap(txt);
      setMarkedMap(mk);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load this attempt."));
    } finally {
      setLoading(false);
    }
  }, [attemptId, resultPath, router, variant]);

  useEffect(() => {
    void loadAttempt();
  }, [loadAttempt]);

  const persistAnswer = async (
    questionId: string,
    selectedOptionId: string | null,
    answerText: string,
    isMarked: boolean
  ) => {
    setSavingIndicator("Saving...");
    try {
      const payload = {
        question_id: questionId,
        selected_option_id: selectedOptionId,
        answer_text: answerText.trim() || null,
        is_marked_for_review: isMarked,
      };
      if (variant === "mock") {
        await assessmentApi.saveMockTestAnswer(attemptId, payload);
      } else {
        await assessmentApi.savePracticeAnswer(attemptId, payload);
      }
      setSavingIndicator("Saved");
    } catch (err) {
      const msg = getApiErrorMessage(err, "Could not save answer.");
      setError(msg);
      if (msg.toLowerCase().includes("expired")) {
        router.replace(resultPath);
      }
    }
  };

  const handleSubmit = useCallback(async () => {
    if (submittingRef.current) return;
    submittingRef.current = true;
    setSubmitting(true);
    setError(null);
    try {
      if (variant === "mock") {
        await assessmentApi.submitMockTest(attemptId, true);
      } else {
        await assessmentApi.submitPracticeAttempt(attemptId, true);
      }
      router.replace(resultPath);
    } catch (err) {
      setError(getApiErrorMessage(err, "Submission failed."));
      submittingRef.current = false;
      setSubmitting(false);
    }
  }, [attemptId, resultPath, router, variant]);

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner />
      </div>
    );
  }

  if (!attempt) {
    return <Alert variant="error">{error || "Attempt not found."}</Alert>;
  }

  const questions = attempt.questions;
  const currentQ = questions[currentIndex];
  const answeredSet = new Set<number>();
  const markedSet = new Set<number>();
  questions.forEach((q, idx) => {
    if (selectedMap[q.question_id] || (textMap[q.question_id] && textMap[q.question_id].trim())) {
      answeredSet.add(idx);
    }
    if (markedMap[q.question_id]) {
      markedSet.add(idx);
    }
  });

  const handleSelectOption = (optionId: string) => {
    if (!currentQ) return;
    const qId = currentQ.question_id;
    setSelectedMap((prev) => ({ ...prev, [qId]: optionId }));
    void persistAnswer(qId, optionId, textMap[qId] ?? "", markedMap[qId] ?? false);
  };

  const handleChangeText = (val: string) => {
    if (!currentQ) return;
    const qId = currentQ.question_id;
    setTextMap((prev) => ({ ...prev, [qId]: val }));
  };

  const handleSaveCurrentText = () => {
    if (!currentQ) return;
    const qId = currentQ.question_id;
    void persistAnswer(qId, selectedMap[qId] ?? null, textMap[qId] ?? "", markedMap[qId] ?? false);
  };

  const handleToggleReview = () => {
    if (!currentQ) return;
    const qId = currentQ.question_id;
    const nextVal = !markedMap[qId];
    setMarkedMap((prev) => ({ ...prev, [qId]: nextVal }));
    void persistAnswer(qId, selectedMap[qId] ?? null, textMap[qId] ?? "", nextVal);
  };

  const handleMove = (nextIdx: number) => {
    if (currentQ && currentQ.question_type !== "mcq" && currentQ.question_type !== "true_false") {
      handleSaveCurrentText();
    }
    setCurrentIndex(nextIdx);
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-brand-cream-dark bg-white p-4 shadow-sm">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-extrabold text-brand-ink sm:text-xl">{attempt.title}</h1>
            <Badge variant="blue">{attempt.subject_name}</Badge>
          </div>
          <p className="mt-0.5 text-xs text-brand-muted">
            {attempt.total_questions} questions • {attempt.total_marks} total marks
            {savingIndicator ? ` • ${savingIndicator}` : ""}
          </p>
        </div>

        <div className="flex items-center gap-3">
          {attempt.is_timed && attempt.remaining_seconds !== null ? (
            <QuizTimer
              initialRemainingSeconds={attempt.remaining_seconds}
              onExpire={() => void handleSubmit()}
            />
          ) : null}
          <Button
            variant="primary"
            disabled={submitting}
            onClick={() => setConfirmOpen(true)}
          >
            <Send className="h-4 w-4" />
            Submit
          </Button>
        </div>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}

      <QuizProgress
        answeredCount={answeredSet.size}
        totalCount={questions.length}
        markedCount={markedSet.size}
      />

      {confirmOpen ? (
        <div className="rounded-2xl border-2 border-brand-blue bg-brand-blue-soft/50 p-5 space-y-3">
          <div className="flex items-center gap-2 text-brand-ink font-bold">
            <CheckCircle2 className="h-5 w-5 text-brand-blue" />
            <span>Ready to submit your {variant === "mock" ? "mock examination" : "quiz"}?</span>
          </div>
          <p className="text-sm text-brand-muted">
            You have answered <strong>{answeredSet.size}</strong> of{" "}
            <strong>{questions.length}</strong> questions ({questions.length - answeredSet.size}{" "}
            unanswered). Once submitted, your score and verified explanations will be generated on
            the server.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button disabled={submitting} onClick={() => void handleSubmit()}>
              {submitting ? "Submitting..." : "Confirm & Submit Now"}
            </Button>
            <Button variant="outline" onClick={() => setConfirmOpen(false)}>
              Continue Reviewing
            </Button>
          </div>
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-4">
        {/* Brain Blast Quiz Canvas (Warm Dark Dotted Backdrop from Master Prompt) */}
        <div className="bg-brain-blast-canvas space-y-5 rounded-3xl p-4 shadow-soft sm:p-7 lg:col-span-3">
          <div className="flex items-center justify-between gap-3">
            <span className="inline-flex items-center gap-2 rounded-full bg-brand-blue px-3.5 py-1 text-xs font-extrabold text-white shadow-sm">
              Answered: {answeredSet.size}
            </span>
            <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-extrabold tracking-wide text-white">
              {currentIndex + 1} / {questions.length}
            </span>
          </div>

          {currentQ ? (
            <QuestionCard
              question={currentQ}
              index={currentIndex}
              total={questions.length}
              selectedOptionId={selectedMap[currentQ.question_id] ?? null}
              answerText={textMap[currentQ.question_id] ?? ""}
              isMarkedForReview={markedMap[currentQ.question_id] ?? false}
              onSelectOption={handleSelectOption}
              onChangeAnswerText={handleChangeText}
              onToggleReview={handleToggleReview}
            />
          ) : null}

          <div className="flex items-center justify-between gap-3">
            <Button
              variant="outline"
              disabled={currentIndex === 0}
              onClick={() => handleMove(Math.max(0, currentIndex - 1))}
              className="border-white/20 bg-white/10 text-white hover:border-white hover:bg-white hover:text-slate-900"
            >
              <ArrowLeft className="h-4 w-4" />
              Previous
            </Button>
            {currentQ &&
            currentQ.question_type !== "mcq" &&
            currentQ.question_type !== "true_false" ? (
              <Button variant="outline" size="sm" onClick={handleSaveCurrentText}>
                Save Draft Answer
              </Button>
            ) : null}
            {currentIndex < questions.length - 1 ? (
              <Button onClick={() => handleMove(currentIndex + 1)}>
                Next
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : (
              <Button onClick={() => setConfirmOpen(true)}>
                Finish & Submit
                <Send className="h-4 w-4" />
              </Button>
            )}
          </div>
        </div>

        <div className="lg:col-span-1">
          <QuestionNavigator
            total={questions.length}
            currentIndex={currentIndex}
            answeredSet={answeredSet}
            markedSet={markedSet}
            onJump={handleMove}
          />
        </div>
      </div>
    </div>
  );
}
