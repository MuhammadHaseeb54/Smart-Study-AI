"use client";

import type {
  AcademicClass,
  ChapterItem,
  DifficultyLevel,
  EducationBoard,
  QuestionAdminItem,
  QuestionType,
  Subject,
  TopicItem,
  VerificationStatus,
} from "@smartstudy/shared-types";
import { Archive, CheckCircle2, Plus, Search, Trash2, XCircle } from "lucide-react";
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
import { contentApi } from "@/lib/content-api";

export default function AdminQuestionBankPage() {
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [questions, setQuestions] = useState<QuestionAdminItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Filters
  const [search, setSearch] = useState("");
  const [filterSubjectId, setFilterSubjectId] = useState("");
  const [filterStatus, setFilterStatus] = useState<VerificationStatus | "">("");
  const [filterType, setFilterType] = useState<QuestionType | "">("");

  // Create Question Form
  const [showCreate, setShowCreate] = useState(false);
  const [formBoardId, setFormBoardId] = useState("");
  const [formClassId, setFormClassId] = useState("");
  const [formSubjectId, setFormSubjectId] = useState("");
  const [formChapterId, setFormChapterId] = useState("");
  const [formTopicId, setFormTopicId] = useState("");
  const [formType, setFormType] = useState<QuestionType>("mcq");
  const [formDifficulty, setFormDifficulty] = useState<DifficultyLevel>("medium");
  const [formMarks, setFormMarks] = useState("1");
  const [formText, setFormText] = useState("");
  const [formExplanation, setFormExplanation] = useState("");
  const [formCorrectAnswer, setFormCorrectAnswer] = useState("");
  const [formOptions, setFormOptions] = useState([
    { label: "A", text: "", is_correct: true },
    { label: "B", text: "", is_correct: false },
    { label: "C", text: "", is_correct: false },
    { label: "D", text: "", is_correct: false },
  ]);
  const [saving, setSaving] = useState(false);

  // Quick Topic Creator
  const [newTopicName, setNewTopicName] = useState("");

  const loadMetadata = useCallback(async () => {
    try {
      const [bRes, cRes, sRes] = await Promise.all([
        apiClient.get<EducationBoard[]>("/academics/boards"),
        apiClient.get<AcademicClass[]>("/academics/classes"),
        apiClient.get<Subject[]>("/academics/subjects"),
      ]);
      setBoards(bRes.data);
      setClasses(cRes.data);
      setSubjects(sRes.data);
      if (bRes.data[0]) setFormBoardId((prev) => prev || bRes.data[0].id);
      if (cRes.data[0]) setFormClassId((prev) => prev || cRes.data[0].id);
      if (sRes.data[0]) setFormSubjectId((prev) => prev || sRes.data[0].id);
    } catch {
      // ignore metadata initial fallback
    }
  }, []);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await assessmentApi.listAdminQuestions({
        search: search || undefined,
        subject_id: filterSubjectId || undefined,
        verification_status: filterStatus || undefined,
        question_type: filterType || undefined,
        page_size: 40,
      });
      setQuestions(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load Question Bank."));
    } finally {
      setLoading(false);
    }
  }, [search, filterSubjectId, filterStatus, filterType]);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  useEffect(() => {
    void loadQuestions();
  }, [loadQuestions]);

  useEffect(() => {
    if (!formSubjectId) return;
    void (async () => {
      try {
        const [booksRes, topicsRes] = await Promise.all([
          contentApi.listBooks({ subject_id: formSubjectId, page_size: 10 }),
          assessmentApi.listTopics({ subject_id: formSubjectId }),
        ]);
        setTopics(topicsRes);
        if (booksRes.items[0]) {
          const chs = await contentApi.getBookChapters(booksRes.items[0].id);
          setChapters(chs);
        } else {
          setChapters([]);
        }
      } catch {
        setChapters([]);
      }
    })();
  }, [formSubjectId]);

  const handleCreateTopic = async () => {
    if (!formSubjectId || !formChapterId || !newTopicName.trim()) {
      setError("Select a subject and chapter, and enter a topic name.");
      return;
    }
    setError(null);
    try {
      const created = await assessmentApi.createTopic({
        subject_id: formSubjectId,
        chapter_id: formChapterId,
        topic_name: newTopicName.trim(),
      });
      setTopics((prev) => [...prev, created]);
      setFormTopicId(created.id);
      setNewTopicName("");
      setSuccess(`Topic "${created.topic_name}" added.`);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create topic."));
    }
  };

  const handleCreateQuestion = async () => {
    if (!formBoardId || !formClassId || !formSubjectId || formText.trim().length < 5) {
      setError("Please fill board, class, subject, and a clear question text.");
      return;
    }
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      await assessmentApi.createQuestion({
        board_id: formBoardId,
        class_id: formClassId,
        subject_id: formSubjectId,
        chapter_id: formChapterId || null,
        topic_id: formTopicId || null,
        question_text: formText.trim(),
        question_type: formType,
        difficulty_level: formDifficulty,
        marks: formMarks ? Number(formMarks) : null,
        language: "english",
        explanation: formExplanation.trim() || null,
        correct_answer: formCorrectAnswer.trim() || null,
        source_type: "admin_created",
        verification_status: "verified",
        options:
          formType === "mcq"
            ? formOptions
                .filter((o) => o.text.trim())
                .map((o, idx) => ({
                  option_label: o.label,
                  option_text: o.text.trim(),
                  display_order: idx,
                  is_correct: o.is_correct,
                }))
            : [],
      });
      setFormText("");
      setFormExplanation("");
      setFormCorrectAnswer("");
      setFormOptions([
        { label: "A", text: "", is_correct: true },
        { label: "B", text: "", is_correct: false },
        { label: "C", text: "", is_correct: false },
        { label: "D", text: "", is_correct: false },
      ]);
      setShowCreate(false);
      setSuccess("Question created and verified in the Question Bank.");
      await loadQuestions();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not create question."));
    } finally {
      setSaving(false);
    }
  };

  const handleStatusAction = async (
    id: string,
    action: "verify" | "reject" | "archive" | "delete"
  ) => {
    setError(null);
    try {
      if (action === "verify") {
        await assessmentApi.verifyQuestion(id, { accept_suggested_mapping: true });
      } else if (action === "reject") {
        await assessmentApi.rejectQuestion(id);
      } else if (action === "archive") {
        await assessmentApi.archiveQuestion(id);
      } else {
        await assessmentApi.deleteQuestion(id);
      }
      await loadQuestions();
    } catch (err) {
      setError(getApiErrorMessage(err, `Failed to ${action} question.`));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Question Bank & Syllabus Topics
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Manage verified board questions, MCQ answer keys, explanations, and chapter topics ({total}{" "}
              matching).
            </p>
          </div>
          <Button onClick={() => setShowCreate((prev) => !prev)}>
            <Plus className="h-4 w-4" />
            {showCreate ? "Close Form" : "Add Question"}
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showCreate ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">Create Verified Question</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  value={formBoardId}
                  onChange={(e) => setFormBoardId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {boards.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
                <select
                  value={formClassId}
                  onChange={(e) => setFormClassId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <select
                  value={formSubjectId}
                  onChange={(e) => setFormSubjectId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  value={formChapterId}
                  onChange={(e) => setFormChapterId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="">Optional: Select Chapter</option>
                  {chapters.map((ch) => (
                    <option key={ch.id} value={ch.id}>
                      Ch {ch.chapter_number}: {ch.title}
                    </option>
                  ))}
                </select>
                <select
                  value={formTopicId}
                  onChange={(e) => setFormTopicId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="">Optional: Select Topic</option>
                  {topics.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.topic_name}
                    </option>
                  ))}
                </select>
                <div className="flex gap-2">
                  <Input
                    value={newTopicName}
                    onChange={(e) => setNewTopicName(e.target.value)}
                    placeholder="New topic name..."
                  />
                  <Button type="button" size="sm" variant="outline" onClick={() => void handleCreateTopic()}>
                    Add Topic
                  </Button>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  value={formType}
                  onChange={(e) => setFormType(e.target.value as QuestionType)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="mcq">MCQ</option>
                  <option value="short_answer">Short Answer</option>
                  <option value="long_answer">Long Answer</option>
                  <option value="numerical">Numerical</option>
                </select>
                <select
                  value={formDifficulty}
                  onChange={(e) => setFormDifficulty(e.target.value as DifficultyLevel)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
                <Input
                  type="number"
                  min="0"
                  step="0.5"
                  value={formMarks}
                  onChange={(e) => setFormMarks(e.target.value)}
                  placeholder="Marks (e.g. 1)"
                />
              </div>

              <textarea
                rows={3}
                value={formText}
                onChange={(e) => setFormText(e.target.value)}
                placeholder="Enter exact question stem..."
                className="w-full rounded-xl border border-brand-cream-dark p-3 text-sm"
              />

              {formType === "mcq" ? (
                <div className="space-y-2">
                  <p className="text-xs font-bold uppercase text-brand-muted">
                    MCQ Options (Select the single correct option)
                  </p>
                  {formOptions.map((opt, idx) => (
                    <div key={opt.label} className="flex items-center gap-2">
                      <input
                        type="radio"
                        name="correctOpt"
                        checked={opt.is_correct}
                        onChange={() =>
                          setFormOptions((prev) =>
                            prev.map((o, i) => ({ ...o, is_correct: i === idx }))
                          )
                        }
                      />
                      <span className="w-6 text-xs font-bold">{opt.label}.</span>
                      <Input
                        value={opt.text}
                        onChange={(e) =>
                          setFormOptions((prev) =>
                            prev.map((o, i) => (i === idx ? { ...o, text: e.target.value } : o))
                          )
                        }
                        placeholder={`Option ${opt.label}`}
                      />
                    </div>
                  ))}
                </div>
              ) : (
                <textarea
                  rows={2}
                  value={formCorrectAnswer}
                  onChange={(e) => setFormCorrectAnswer(e.target.value)}
                  placeholder="Verified sample answer / marking guide..."
                  className="w-full rounded-xl border border-brand-cream-dark p-3 text-sm"
                />
              )}

              <textarea
                rows={2}
                value={formExplanation}
                onChange={(e) => setFormExplanation(e.target.value)}
                placeholder="Clear step-by-step explanation shown after quiz submission..."
                className="w-full rounded-xl border border-brand-cream-dark p-3 text-sm"
              />

              <div className="flex justify-end">
                <Button disabled={saving} onClick={() => void handleCreateQuestion()}>
                  {saving ? "Saving..." : "Save Verified Question"}
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : null}

        {/* Filters */}
        <Card>
          <CardContent className="grid gap-3 p-4 sm:grid-cols-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-brand-muted" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search questions..."
                className="pl-9"
              />
            </div>
            <select
              value={filterSubjectId}
              onChange={(e) => setFilterSubjectId(e.target.value)}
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
              value={filterType}
              onChange={(e) => setFilterType(e.target.value as QuestionType | "")}
              className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            >
              <option value="">All Types</option>
              <option value="mcq">MCQ</option>
              <option value="short_answer">Short Answer</option>
              <option value="long_answer">Long Answer</option>
              <option value="numerical">Numerical</option>
            </select>
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value as VerificationStatus | "")}
              className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            >
              <option value="">All Verification Statuses</option>
              <option value="pending">Pending Review</option>
              <option value="verified">Verified</option>
              <option value="rejected">Rejected</option>
              <option value="archived">Archived</option>
            </select>
          </CardContent>
        </Card>

        {/* Questions List */}
        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : questions.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-brand-muted">
              No questions match these filters yet.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {questions.map((q) => (
              <Card key={q.id}>
                <CardContent className="space-y-3 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant={
                          q.verification_status === "verified"
                            ? "green"
                            : q.verification_status === "pending"
                              ? "blue"
                              : "coral"
                        }
                      >
                        {q.verification_status}
                      </Badge>
                      <Badge variant="cream">{q.question_type}</Badge>
                      <Badge variant="cream">{q.difficulty_level}</Badge>
                      <Badge variant="cream">{q.source_type}</Badge>
                      <span className="text-xs text-brand-muted">
                        {q.subject_name}
                        {q.chapter_title ? ` • ${q.chapter_title}` : ""}
                        {q.topic_name ? ` • ${q.topic_name}` : ""}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {q.verification_status !== "verified" ? (
                        <Button size="sm" onClick={() => void handleStatusAction(q.id, "verify")}>
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Verify
                        </Button>
                      ) : null}
                      {q.verification_status === "pending" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleStatusAction(q.id, "reject")}
                        >
                          <XCircle className="h-3.5 w-3.5" />
                          Reject
                        </Button>
                      ) : null}
                      {q.verification_status === "verified" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleStatusAction(q.id, "archive")}
                        >
                          <Archive className="h-3.5 w-3.5" />
                          Archive
                        </Button>
                      ) : null}
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => void handleStatusAction(q.id, "delete")}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>

                  <p className="text-sm font-bold text-brand-ink">{q.question_text}</p>

                  {q.options.length > 0 ? (
                    <div className="grid gap-1.5 sm:grid-cols-2">
                      {q.options.map((o) => (
                        <div
                          key={o.id}
                          className={`rounded-xl border px-3 py-1.5 text-xs ${
                            o.is_correct
                              ? "border-brand-green bg-brand-green-soft font-bold text-brand-green-dark"
                              : "border-brand-cream-dark text-brand-muted"
                          }`}
                        >
                          {o.option_label}. {o.option_text}
                        </div>
                      ))}
                    </div>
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
