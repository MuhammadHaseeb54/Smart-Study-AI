"use client";

import type {
  AssessmentPerformanceOverview,
  QuizSummaryItem,
} from "@smartstudy/shared-types";
import {
  ArrowRight,
  BookOpen,
  ClipboardCheck,
  FileSearch,
  History,
  Play,
  Sparkles,
  Trophy,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function PracticeHubPage() {
  const router = useRouter();
  const [overview, setOverview] = useState<AssessmentPerformanceOverview | null>(null);
  const [quizzes, setQuizzes] = useState<QuizSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [startingQuizId, setStartingQuizId] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, qz] = await Promise.all([
        assessmentApi.getPerformanceOverview(),
        assessmentApi.listQuizzes(),
      ]);
      setOverview(ov);
      setQuizzes(qz);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your practice center."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleStartPublishedQuiz = async (quiz: QuizSummaryItem) => {
    setStartingQuizId(quiz.id);
    setError(null);
    try {
      if (quiz.quiz_type === "mock_exam") {
        const attempt = await assessmentApi.startMockTest({ quiz_id: quiz.id });
        router.push(`/dashboard/mock-tests/${attempt.attempt_id}`);
      } else {
        const attempt = await assessmentApi.startPractice({
          subject_id: quiz.subject_id,
          quiz_id: quiz.id,
        });
        router.push(`/dashboard/practice/${attempt.attempt_id}`);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start quiz."));
      setStartingQuizId(null);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        {/* Brain Blast Practice Header with 3-Language AI Quiz Launchers */}
        <section className="rounded-3xl bg-brand-blue p-5 text-white shadow-soft sm:p-6">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-yellow-soft px-3 py-1 text-xs font-extrabold text-brand-ink shadow-xs">
                <Sparkles className="h-3.5 w-3.5 text-brand-coral" />
                Brain Blast AI Quizzes · English · Roman Urdu · اردو
              </span>
              <h1 className="mt-2.5 font-heading text-2xl font-extrabold tracking-tight sm:text-3xl">
                Practice Center &amp; Question Bank
              </h1>
              <p className="mt-1 max-w-2xl text-sm text-white/85">
                Choose your language format to generate an instant Brain Blast quiz or practice
                verified Punjab board questions.
              </p>
            </div>
            <div className="grid grid-cols-3 gap-2 sm:flex sm:flex-wrap">
              <Link
                href="/dashboard/practice/setup?mode=ai_rag&lang=english"
                className="inline-flex items-center justify-center gap-1.5 rounded-2xl bg-brand-yellow-soft px-3 py-2.5 text-xs font-extrabold text-brand-ink shadow-sm transition hover:bg-brand-yellow sm:px-4 sm:text-sm"
              >
                <Sparkles className="h-3.5 w-3.5 shrink-0 text-brand-coral" />
                English AI
              </Link>
              <Link
                href="/dashboard/practice/setup?mode=ai_rag&lang=roman_urdu"
                className="inline-flex items-center justify-center gap-1.5 rounded-2xl bg-white px-3 py-2.5 text-xs font-extrabold text-brand-blue shadow-sm transition hover:bg-brand-blue-soft sm:px-4 sm:text-sm"
              >
                Roman Urdu
              </Link>
              <Link
                href="/dashboard/practice/setup?mode=ai_rag&lang=urdu"
                className="inline-flex items-center justify-center gap-1.5 rounded-2xl bg-brand-green-soft px-3 py-2.5 text-xs font-extrabold text-brand-green-dark shadow-sm transition hover:bg-white sm:px-4 sm:text-sm"
              >
                اردو کوئز
              </Link>
            </div>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <Link
              href="/dashboard/practice/setup"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3.5 py-1.5 text-xs font-bold text-white ring-1 ring-white/25 transition hover:bg-white/25"
            >
              <Play className="h-3.5 w-3.5" />
              Custom Practice
            </Link>
            <Link
              href="/dashboard/question-history"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3.5 py-1.5 text-xs font-bold text-white ring-1 ring-white/25 transition hover:bg-white/25"
            >
              <History className="h-3.5 w-3.5" />
              Attempt History
            </Link>
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {/* Practice Mode Cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Link
            href="/dashboard/practice/setup?mode=chapter"
            className="group rounded-2xl border border-brand-cream-dark bg-white p-5 shadow-sm transition hover:border-brand-blue"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-blue-soft text-brand-blue">
              <ClipboardCheck className="h-5 w-5" />
            </div>
            <h2 className="mt-3 font-bold text-brand-ink group-hover:text-brand-blue">
              Chapter & Topic MCQs
            </h2>
            <p className="mt-1 text-xs text-brand-muted">
              Verified objective drills scoped to your board and class syllabus.
            </p>
          </Link>

          <Link
            href="/dashboard/practice/setup?mode=past_paper_mcq"
            className="group rounded-2xl border border-brand-cream-dark bg-white p-5 shadow-sm transition hover:border-brand-green"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-green-soft text-brand-green-dark">
              <FileSearch className="h-5 w-5" />
            </div>
            <h2 className="mt-3 font-bold text-brand-ink group-hover:text-brand-green-dark">
              Past Paper Practice
            </h2>
            <p className="mt-1 text-xs text-brand-muted">
              Practice verified questions extracted from real BISE board papers.
            </p>
          </Link>

          <Link
            href="/dashboard/practice/setup?mode=ai_rag"
            className="group rounded-2xl border border-brand-cream-dark bg-white p-5 shadow-sm transition hover:border-brand-coral"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-coral-soft text-brand-coral">
              <Sparkles className="h-5 w-5" />
            </div>
            <h2 className="mt-3 font-bold text-brand-ink group-hover:text-brand-coral">
              AI Textbook Practice
            </h2>
            <p className="mt-1 text-xs text-brand-muted">
              Generate fresh practice questions strictly grounded in indexed textbooks.
            </p>
          </Link>

          <Link
            href="/dashboard/mock-tests"
            className="group rounded-2xl border border-brand-cream-dark bg-white p-5 shadow-sm transition hover:border-brand-blue"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-blue-soft text-brand-blue">
              <Trophy className="h-5 w-5" />
            </div>
            <h2 className="mt-3 font-bold text-brand-ink group-hover:text-brand-blue">
              Timed Mock Exams
            </h2>
            <p className="mt-1 text-xs text-brand-muted">
              Board-style timed mock papers with server countdown & full review.
            </p>
          </Link>
        </div>

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <>
            {/* Real Assessment Stats */}
            {overview ? (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs font-bold uppercase text-brand-muted">Quizzes Completed</p>
                    <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                      {overview.total_quizzes_attempted}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs font-bold uppercase text-brand-muted">Mock Tests Taken</p>
                    <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                      {overview.total_mock_tests_attempted}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs font-bold uppercase text-brand-muted">
                      Questions Practiced
                    </p>
                    <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                      {overview.total_questions_practiced}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs font-bold uppercase text-brand-muted">
                      Average MCQ Accuracy
                    </p>
                    <p className="mt-1 text-2xl font-extrabold text-brand-green-dark">
                      {overview.average_mcq_accuracy.toFixed(1)}%
                    </p>
                  </CardContent>
                </Card>
              </div>
            ) : null}

            {/* Published Quizzes */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-base">Published Syllabus Quizzes</CardTitle>
                <Link
                  href="/dashboard/past-paper-analysis"
                  className="inline-flex items-center gap-1 text-xs font-bold text-brand-blue hover:underline"
                >
                  View Historical Past Paper Analysis <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </CardHeader>
              <CardContent>
                {quizzes.length === 0 ? (
                  <div className="rounded-2xl bg-brand-cream/50 p-6 text-center space-y-2">
                    <BookOpen className="mx-auto h-7 w-7 text-brand-muted" />
                    <p className="text-sm font-semibold text-brand-ink">
                      No published pre-built quizzes for your subjects yet.
                    </p>
                    <p className="text-xs text-brand-muted">
                      Use Custom Practice Setup or AI Textbook Practice to generate a tailored quiz
                      right now.
                    </p>
                  </div>
                ) : (
                  <div className="grid gap-3 md:grid-cols-2">
                    {quizzes.map((q) => (
                      <div
                        key={q.id}
                        className="flex items-center justify-between gap-3 rounded-2xl border border-brand-cream-dark p-4"
                      >
                        <div className="space-y-1">
                          <p className="font-bold text-brand-ink">{q.title}</p>
                          <div className="flex flex-wrap items-center gap-1.5 text-xs text-brand-muted">
                            <Badge variant="blue">{q.subject_name}</Badge>
                            <span>{q.total_questions} Qs</span>
                            <span>• {q.total_marks} marks</span>
                            {q.is_timed && q.duration_minutes ? (
                              <span>• {q.duration_minutes}m</span>
                            ) : null}
                          </div>
                        </div>
                        <Button
                          size="sm"
                          disabled={startingQuizId === q.id}
                          onClick={() => void handleStartPublishedQuiz(q)}
                        >
                          {startingQuizId === q.id ? "Starting..." : "Start"}
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </StudentShell>
  );
}
