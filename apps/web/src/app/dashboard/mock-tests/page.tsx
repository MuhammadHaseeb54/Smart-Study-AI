"use client";

import type { PreferredLanguage, QuizSummaryItem, Subject } from "@smartstudy/shared-types";
import { Clock, Play, Sparkles, Trophy } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { MockTestInstructions } from "@/components/assessment/quiz-controls";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function MockTestsHubPage() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [mockTests, setMockTests] = useState<QuizSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);

  const [subjectId, setSubjectId] = useState("");
  const [language, setLanguage] = useState<PreferredLanguage>("english");
  const [mcqCount, setMcqCount] = useState(12);
  const [shortCount, setShortCount] = useState(4);
  const [longCount, setLongCount] = useState(2);
  const [durationMinutes, setDurationMinutes] = useState(45);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [profRes, mocksRes] = await Promise.all([
        apiClient.get<{ subjects: Subject[]; medium?: string }>("/students/profile"),
        assessmentApi.listMockTests(),
      ]);
      const subs = profRes.data.subjects || [];
      setSubjects(subs);
      if (profRes.data.medium === "urdu") {
        setLanguage("urdu");
      }
      if (subs[0]) setSubjectId((prev) => prev || subs[0].id);
      setMockTests(mocksRes);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load mock examinations."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const selectedSubjectName =
    subjects.find((s) => s.id === subjectId)?.name || "Selected Subject";
  const isEnglishSubject = selectedSubjectName.toLowerCase().includes("english");

  useEffect(() => {
    if (isEnglishSubject && language !== "english") {
      setLanguage("english");
    }
  }, [isEnglishSubject, language]);

  const handleStartCustomMock = async () => {
    if (!subjectId) return;
    setStarting(true);
    setError(null);
    try {
      const attempt = await assessmentApi.startMockTest({
        subject_id: subjectId,
        mcq_count: mcqCount,
        short_count: shortCount,
        long_count: longCount,
        language: isEnglishSubject ? "english" : language,
        duration_minutes: durationMinutes,
      });
      router.push(`/dashboard/mock-tests/${attempt.attempt_id}`);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to assemble mock exam."));
      setStarting(false);
    }
  };

  const handleStartPublishedMock = async (quiz: QuizSummaryItem) => {
    setStarting(true);
    setError(null);
    try {
      const attempt = await assessmentApi.startMockTest({ quiz_id: quiz.id });
      router.push(`/dashboard/mock-tests/${attempt.attempt_id}`);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to launch mock exam."));
      setStarting(false);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink">
            Timed Board Mock Examinations
          </h1>
          <p className="mt-1 text-sm text-brand-muted">
            Simulate Punjab BISE board exam timing with Section A (MCQs), Section B (Short
            Questions), and Section C (Long Questions).
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Trophy className="h-5 w-5 text-brand-coral" />
                  Assemble Timed Mock Exam
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                      Subject
                    </label>
                    <select
                      value={subjectId}
                      onChange={(e) => setSubjectId(e.target.value)}
                      className="w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                    >
                      {subjects.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                      Time Limit (Minutes)
                    </label>
                    <Input
                      type="number"
                      min={5}
                      max={180}
                      value={durationMinutes}
                      onChange={(e) => setDurationMinutes(Number(e.target.value) || 30)}
                    />
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                      Section A: MCQs
                    </label>
                    <Input
                      type="number"
                      min={0}
                      max={40}
                      value={mcqCount}
                      onChange={(e) => setMcqCount(Number(e.target.value) || 0)}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                      Section B: Short Qs
                    </label>
                    <Input
                      type="number"
                      min={0}
                      max={20}
                      value={shortCount}
                      onChange={(e) => setShortCount(Number(e.target.value) || 0)}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                      Section C: Long Qs
                    </label>
                    <Input
                      type="number"
                      min={0}
                      max={10}
                      value={longCount}
                      onChange={(e) => setLongCount(Number(e.target.value) || 0)}
                    />
                  </div>
                </div>

                {/* 3-Language Selector BEFORE Starting Mock Test */}
                <div className="space-y-2.5 rounded-2xl border border-brand-blue/25 bg-brand-blue-soft/60 p-4">
                  <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wide text-brand-blue">
                    <Sparkles className="h-4 w-4 text-brand-coral" />
                    <span>Mock Test Paper Language (English · Roman Urdu · اردو)</span>
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    {(
                      [
                        { value: "english", label: "English", sub: "Standard" },
                        { value: "roman_urdu", label: "Roman Urdu", sub: "Easy Urdu" },
                        { value: "urdu", label: "اردو", sub: "Urdu Script" },
                      ] as Array<{ value: PreferredLanguage; label: string; sub: string }>
                    ).map((opt) => {
                      const lockedOut = isEnglishSubject && opt.value !== "english";
                      return (
                        <button
                          key={opt.value}
                          type="button"
                          disabled={lockedOut}
                          onClick={() => setLanguage(opt.value)}
                          className={`rounded-2xl border-2 px-2.5 py-2 text-center transition ${
                            lockedOut
                              ? "cursor-not-allowed border-brand-cream-dark bg-brand-cream/60 text-brand-muted opacity-50"
                              : language === opt.value
                                ? "border-brand-blue bg-brand-blue text-white shadow-sm"
                                : "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue/50"
                          }`}
                        >
                          <p className="text-xs font-extrabold sm:text-sm">{opt.label}</p>
                          <p
                            className={`text-[10px] font-semibold ${
                              !lockedOut && language === opt.value ? "text-white/85" : "text-brand-muted"
                            }`}
                          >
                            {opt.sub}
                          </p>
                        </button>
                      );
                    })}
                  </div>
                  {isEnglishSubject ? (
                    <p className="text-[11px] font-bold text-brand-blue">
                      English subject mock tests are always generated in English.
                    </p>
                  ) : null}
                </div>

                <MockTestInstructions
                  title={`${selectedSubjectName} Board Mock`}
                  durationMinutes={durationMinutes}
                  totalQuestions={mcqCount + shortCount + longCount}
                  totalMarks={mcqCount + shortCount * 2 + longCount * 4}
                />

                <Button
                  className="w-full"
                  disabled={starting}
                  onClick={() => void handleStartCustomMock()}
                >
                  <Play className="h-4 w-4" />
                  {starting ? "Starting Timed Exam..." : "Start Timed Mock Exam"}
                </Button>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Published Mock Papers</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {mockTests.length === 0 ? (
                  <p className="text-sm text-brand-muted">
                    No pre-published mock exams yet. Use the timed mock builder on the left to
                    launch an exam from verified questions.
                  </p>
                ) : (
                  mockTests.map((m) => (
                    <div
                      key={m.id}
                      className="rounded-2xl border border-brand-cream-dark p-4 space-y-2"
                    >
                      <p className="font-bold text-brand-ink">{m.title}</p>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-brand-muted">
                        <Badge variant="blue">{m.subject_name}</Badge>
                        <span>{m.total_questions} Qs</span>
                        {m.duration_minutes ? (
                          <span className="inline-flex items-center gap-1">
                            <Clock className="h-3.5 w-3.5" /> {m.duration_minutes}m
                          </span>
                        ) : null}
                      </div>
                      <Button
                        size="sm"
                        className="w-full"
                        disabled={starting}
                        onClick={() => void handleStartPublishedMock(m)}
                      >
                        Begin Mock Test
                      </Button>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </StudentShell>
  );
}
