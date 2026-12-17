"use client";

import type { QuizAttemptResultResponse } from "@smartstudy/shared-types";
import { ArrowLeft, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { QuestionExplanation } from "@/components/assessment/question-card";
import {
  QuizResultSummary,
  RevisionRecommendation,
} from "@/components/assessment/result-summary";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export function AttemptResultView({
  attemptId,
  variant,
}: {
  attemptId: string;
  variant: "practice" | "mock";
}) {
  const [result, setResult] = useState<QuizAttemptResultResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadResult = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data =
        variant === "mock"
          ? await assessmentApi.getMockTestResult(attemptId)
          : await assessmentApi.getPracticeResult(attemptId);
      setResult(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load result breakdown."));
    } finally {
      setLoading(false);
    }
  }, [attemptId, variant]);

  useEffect(() => {
    void loadResult();
  }, [loadResult]);

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner />
      </div>
    );
  }
  if (!result) {
    return <Alert variant="error">{error || "Result not available."}</Alert>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-extrabold text-brand-ink">{result.title}</h1>
            <Badge variant="blue">{result.subject_name}</Badge>
          </div>
          <p className="mt-1 text-sm text-brand-muted">
            Server-verified score breakdown, topic performance, and step-by-step explanations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            href={variant === "mock" ? "/dashboard/mock-tests" : "/dashboard/practice"}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-cream-dark bg-white px-4 py-2 text-sm font-semibold text-brand-ink hover:bg-brand-cream"
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Link>
          <Link
            href="/dashboard/practice/setup"
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-blue/90"
          >
            <RotateCcw className="h-4 w-4" />
            New Practice
          </Link>
        </div>
      </div>

      {result.has_subjective_questions ? (
        <Alert variant="info">
          This assessment includes subjective questions. Objective MCQ marks are scored
          automatically; subjective responses are saved with verified reference marking guides for
          your self-review (not authoritative board marking).
        </Alert>
      ) : null}

      <QuizResultSummary result={result} />

      <div className="grid gap-6 lg:grid-cols-2">
        {result.section_performance.length > 0 ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Section Breakdown</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {result.section_performance.map((sec) => (
                <div
                  key={sec.section}
                  className="flex items-center justify-between rounded-xl bg-brand-cream/60 px-4 py-2.5 text-sm"
                >
                  <span className="font-semibold text-brand-ink">{sec.section}</span>
                  <span className="font-bold text-brand-blue">
                    {sec.correct}/{sec.total_questions} ({sec.obtained_marks}/{sec.total_marks} marks)
                  </span>
                </div>
              ))}
            </CardContent>
          </Card>
        ) : null}

        {result.topic_performance.length > 0 ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Topic Accuracy (This Attempt)</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {result.topic_performance.map((tp) => (
                <div
                  key={tp.topic_name}
                  className="flex items-center justify-between rounded-xl bg-brand-cream/60 px-4 py-2.5 text-sm"
                >
                  <div>
                    <p className="font-semibold text-brand-ink">{tp.topic_name}</p>
                    {tp.chapter_title ? (
                      <p className="text-xs text-brand-muted">{tp.chapter_title}</p>
                    ) : null}
                  </div>
                  <Badge
                    variant={
                      tp.accuracy_percentage >= 80
                        ? "green"
                        : tp.accuracy_percentage >= 60
                          ? "blue"
                          : "coral"
                    }
                  >
                    {tp.correct}/{tp.attempted} ({tp.accuracy_percentage.toFixed(0)}%)
                  </Badge>
                </div>
              ))}
            </CardContent>
          </Card>
        ) : null}
      </div>

      {result.recommendations.length > 0 ? (
        <div className="space-y-3">
          <h2 className="text-lg font-extrabold text-brand-ink">Recommended Next Steps</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {result.recommendations.map((rec, idx) => (
              <RevisionRecommendation key={`${rec.topic_id ?? rec.subject_id}-${idx}`} rec={rec} />
            ))}
          </div>
        </div>
      ) : null}

      <div className="space-y-4">
        <h2 className="text-lg font-extrabold text-brand-ink">Question-by-Question Review</h2>
        {result.questions.map((item, idx) => (
          <QuestionExplanation key={item.question_id} item={item} index={idx} />
        ))}
      </div>
    </div>
  );
}
