"use client";

import type {
  AcademicClass,
  EducationBoard,
  QuestionAdminItem,
  QuizSummaryItem,
  QuizType,
  Subject,
} from "@smartstudy/shared-types";
import { CheckCircle2, Clock, Plus, Send } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function AdminQuizzesPage() {
  const [quizzes, setQuizzes] = useState<QuizSummaryItem[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [verifiedPool, setVerifiedPool] = useState<QuestionAdminItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showBuilder, setShowBuilder] = useState(false);
  const [title, setTitle] = useState("");
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [quizType, setQuizType] = useState<QuizType>("chapter_quiz");
  const [isTimed, setIsTimed] = useState(false);
  const [durationMinutes, setDurationMinutes] = useState("20");
  const [selectedQuestionIds, setSelectedQuestionIds] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [qRes, bRes, cRes, sRes] = await Promise.all([
        assessmentApi.listAdminQuizzes(),
        apiClient.get<EducationBoard[]>("/academics/boards"),
        apiClient.get<AcademicClass[]>("/academics/classes"),
        apiClient.get<Subject[]>("/academics/subjects"),
      ]);
      setQuizzes(qRes);
      setBoards(bRes.data);
      setClasses(cRes.data);
      setSubjects(sRes.data);
      if (bRes.data[0]) setBoardId((prev) => prev || bRes.data[0].id);
      if (cRes.data[0]) setClassId((prev) => prev || cRes.data[0].id);
      if (sRes.data[0]) setSubjectId((prev) => prev || sRes.data[0].id);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load quizzes."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!showBuilder || !boardId || !classId || !subjectId) return;
    void (async () => {
      try {
        const res = await assessmentApi.listAdminQuestions({
          board_id: boardId,
          class_id: classId,
          subject_id: subjectId,
          verification_status: "verified",
          page_size: 50,
        });
        setVerifiedPool(res.items);
      } catch {
        setVerifiedPool([]);
      }
    })();
  }, [showBuilder, boardId, classId, subjectId]);

  const toggleQuestion = (qId: string) => {
    setSelectedQuestionIds((prev) =>
      prev.includes(qId) ? prev.filter((id) => id !== qId) : [...prev, qId]
    );
  };

  const handleCreateQuiz = async () => {
    if (!title.trim() || selectedQuestionIds.length === 0) {
      setError("Enter a title and select at least one verified question.");
      return;
    }
    setCreating(true);
    setError(null);
    setSuccess(null);
    try {
      await assessmentApi.createQuiz({
        title: title.trim(),
        board_id: boardId,
        class_id: classId,
        subject_id: subjectId,
        quiz_type: quizType,
        is_timed: isTimed || quizType === "mock_exam",
        duration_minutes:
          isTimed || quizType === "mock_exam" ? Number(durationMinutes || 30) : null,
        questions: selectedQuestionIds.map((qId, idx) => ({
          question_id: qId,
          display_order: idx,
        })),
      });
      setTitle("");
      setSelectedQuestionIds([]);
      setShowBuilder(false);
      setSuccess("Quiz created in Draft status. Click Publish when ready for students.");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to create quiz."));
    } finally {
      setCreating(false);
    }
  };

  const handlePublish = async (quizId: string) => {
    setError(null);
    try {
      await assessmentApi.publishQuiz(quizId);
      setSuccess("Quiz published to students!");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to publish quiz."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Quizzes & Mock Examinations
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Assemble verified chapter quizzes, past paper drills, and timed board mock tests.
            </p>
          </div>
          <Button onClick={() => setShowBuilder((prev) => !prev)}>
            <Plus className="h-4 w-4" />
            {showBuilder ? "Close Builder" : "New Quiz / Mock Exam"}
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showBuilder ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">Quiz & Mock Test Builder</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Quiz title (e.g. Class 9 Mathematics — Chapter 1 MCQ Assessment)"
              />
              <div className="grid gap-3 sm:grid-cols-4">
                <select
                  value={boardId}
                  onChange={(e) => setBoardId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {boards.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
                <select
                  value={classId}
                  onChange={(e) => setClassId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <select
                  value={subjectId}
                  onChange={(e) => setSubjectId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
                <select
                  value={quizType}
                  onChange={(e) => setQuizType(e.target.value as QuizType)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="chapter_quiz">Chapter Quiz</option>
                  <option value="topic_quiz">Topic Quiz</option>
                  <option value="past_paper_quiz">Past Paper Quiz</option>
                  <option value="mock_exam">Timed Mock Exam</option>
                </select>
              </div>

              <div className="flex flex-wrap items-center gap-4">
                <label className="inline-flex items-center gap-2 text-sm font-semibold">
                  <input
                    type="checkbox"
                    checked={isTimed || quizType === "mock_exam"}
                    onChange={(e) => setIsTimed(e.target.checked)}
                  />
                  Timed Assessment
                </label>
                {(isTimed || quizType === "mock_exam") && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-brand-muted">Duration (min):</span>
                    <Input
                      type="number"
                      min="1"
                      max="240"
                      className="w-24"
                      value={durationMinutes}
                      onChange={(e) => setDurationMinutes(e.target.value)}
                    />
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <p className="text-xs font-bold uppercase text-brand-muted">
                  Select Verified Questions ({selectedQuestionIds.length} selected)
                </p>
                {verifiedPool.length === 0 ? (
                  <p className="rounded-xl bg-brand-cream/60 p-3 text-xs text-brand-muted">
                    No verified questions found for this board/class/subject. Add or verify
                    questions in Question Bank first.
                  </p>
                ) : (
                  <div className="max-h-64 space-y-2 overflow-y-auto rounded-xl border border-brand-cream-dark p-3">
                    {verifiedPool.map((q) => {
                      const picked = selectedQuestionIds.includes(q.id);
                      return (
                        <button
                          key={q.id}
                          type="button"
                          onClick={() => toggleQuestion(q.id)}
                          className={`flex w-full items-start gap-2.5 rounded-xl border p-2.5 text-left text-xs ${
                            picked
                              ? "border-brand-blue bg-brand-blue-soft/60 font-semibold"
                              : "border-brand-cream-dark bg-white hover:bg-brand-cream/40"
                          }`}
                        >
                          <CheckCircle2
                            className={`mt-0.5 h-4 w-4 shrink-0 ${
                              picked ? "text-brand-blue" : "text-brand-cream-dark"
                            }`}
                          />
                          <span className="flex-1 text-brand-ink">{q.question_text}</span>
                          <Badge variant="cream">{q.question_type}</Badge>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              <div className="flex justify-end">
                <Button disabled={creating} onClick={() => void handleCreateQuiz()}>
                  {creating ? "Creating..." : "Create Draft Quiz"}
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : quizzes.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-brand-muted">
              No quizzes created yet.
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {quizzes.map((q) => (
              <Card key={q.id}>
                <CardContent className="space-y-3 p-5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-brand-ink">{q.title}</h3>
                      <p className="text-xs text-brand-muted">
                        {q.board_name} • {q.class_name} • {q.subject_name}
                      </p>
                    </div>
                    <Badge variant={q.status === "published" ? "green" : "blue"}>
                      {q.status}
                    </Badge>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-xs text-brand-muted">
                    <Badge variant="cream">{q.quiz_type.replace("_", " ")}</Badge>
                    <span>{q.total_questions} questions</span>
                    <span>• {q.total_marks} marks</span>
                    {q.is_timed && q.duration_minutes ? (
                      <span className="inline-flex items-center gap-1">
                        • <Clock className="h-3.5 w-3.5" /> {q.duration_minutes}m
                      </span>
                    ) : null}
                  </div>
                  {q.status === "draft" ? (
                    <Button size="sm" onClick={() => void handlePublish(q.id)}>
                      <Send className="h-3.5 w-3.5" />
                      Publish Quiz
                    </Button>
                  ) : null}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AdminShell>
  );
}
