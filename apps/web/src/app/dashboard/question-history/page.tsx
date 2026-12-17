"use client";

import type { AssessmentHistoryItem, AttemptType, Subject } from "@smartstudy/shared-types";
import { ArrowRight, History } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function QuestionHistoryPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [subjectId, setSubjectId] = useState("");
  const [attemptType, setAttemptType] = useState<AttemptType | "">("");
  const [history, setHistory] = useState<AssessmentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const res = await apiClient.get<{ subjects: Subject[] }>("/students/profile");
        setSubjects(res.data.subjects || []);
      } catch {
        // ignore
      }
    })();
  }, []);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await assessmentApi.getHistory({
        subject_id: subjectId || undefined,
        attempt_type: attemptType || undefined,
        limit: 50,
      });
      setHistory(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your quiz and mock exam history."));
    } finally {
      setLoading(false);
    }
  }, [subjectId, attemptType]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">Quiz & Mock Test History</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Revisit your past attempts, review explanations, or resume unfinished sessions.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            >
              <option value="">All Subjects</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <select
              value={attemptType}
              onChange={(e) => setAttemptType(e.target.value as AttemptType | "")}
              className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            >
              <option value="">All Types</option>
              <option value="practice">Practice</option>
              <option value="chapter_quiz">Chapter Quiz</option>
              <option value="past_paper_mcq">Past Paper MCQs</option>
              <option value="ai_generated_practice">AI Practice</option>
              <option value="mock_exam">Mock Exam</option>
            </select>
          </div>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : history.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center space-y-2">
              <History className="mx-auto h-7 w-7 text-brand-muted" />
              <p className="text-sm font-semibold text-brand-ink">No attempts recorded yet.</p>
              <Link
                href="/dashboard/practice/setup"
                className="inline-block text-xs font-bold text-brand-blue hover:underline"
              >
                Start your first practice session →
              </Link>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {history.map((item) => {
              const isMock = item.attempt_type === "mock_exam";
              const href =
                item.status === "in_progress"
                  ? isMock
                    ? `/dashboard/mock-tests/${item.attempt_id}`
                    : `/dashboard/practice/${item.attempt_id}`
                  : isMock
                    ? `/dashboard/mock-tests/${item.attempt_id}/result`
                    : `/dashboard/practice/${item.attempt_id}/result`;

              return (
                <Card key={item.attempt_id}>
                  <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-bold text-brand-ink">{item.title}</span>
                        <Badge variant="blue">{item.subject_name}</Badge>
                        <Badge
                          variant={
                            item.status === "submitted"
                              ? "green"
                              : item.status === "expired"
                                ? "coral"
                                : "cream"
                          }
                        >
                          {item.status.replace("_", " ")}
                        </Badge>
                      </div>
                      <p className="text-xs text-brand-muted">
                        {item.correct_answers} correct • {item.incorrect_answers} incorrect •{" "}
                        {item.obtained_marks}/{item.total_marks} marks ({item.percentage.toFixed(1)}
                        %) • {new Date(item.started_at).toLocaleString()}
                      </p>
                    </div>
                    <Link
                      href={href}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-brand-cream-dark px-3.5 py-2 text-xs font-bold text-brand-blue hover:bg-brand-blue-soft"
                    >
                      {item.status === "in_progress" ? "Resume" : "Review Result"}
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </StudentShell>
  );
}
