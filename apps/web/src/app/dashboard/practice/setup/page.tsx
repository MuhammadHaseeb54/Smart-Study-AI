"use client";

import type {
  ChapterItem,
  DifficultyLevel,
  PreferredLanguage,
  QuestionType,
  Subject,
  TopicItem,
} from "@smartstudy/shared-types";
import { Play, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";
import { contentApi } from "@/lib/content-api";

type SetupMode =
  | "subject"
  | "chapter"
  | "past_paper_mcq"
  | "ai_rag"
  | "subjective_practice";

export default function PracticeSetupPage() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [mode, setMode] = useState<SetupMode>("subject");
  const [subjectId, setSubjectId] = useState("");
  const [chapterId, setChapterId] = useState("");
  const [topicId, setTopicId] = useState("");
  const [questionCount, setQuestionCount] = useState(10);
  const [difficulty, setDifficulty] = useState<DifficultyLevel | "">("");
  const [isTimed, setIsTimed] = useState(false);
  const [durationMinutes, setDurationMinutes] = useState(15);
  const [aiQuestionType, setAiQuestionType] = useState<QuestionType>("mcq");
  const [aiLanguage, setAiLanguage] = useState<PreferredLanguage>("english");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const rawMode = params.get("mode");
    const urlMode = (rawMode === "ai_practice" ? "ai_rag" : rawMode) as SetupMode | null;
    const urlLang = params.get("lang") as PreferredLanguage | null;
    const urlSubject = params.get("subject_id");
    const urlChapter = params.get("chapter_id");
    const urlTopic = params.get("topic_id");
    const allowedModes: SetupMode[] = [
      "subject",
      "chapter",
      "past_paper_mcq",
      "ai_rag",
      "subjective_practice",
    ];
    if (urlMode && allowedModes.includes(urlMode)) setMode(urlMode);
    if (urlLang && ["english", "roman_urdu", "urdu"].includes(urlLang)) {
      setAiLanguage(urlLang);
    }
    if (urlSubject) setSubjectId(urlSubject);
    if (urlChapter) setChapterId(urlChapter);
    if (urlTopic) setTopicId(urlTopic);

    void (async () => {
      try {
        const res = await apiClient.get<{ subjects: Subject[]; medium?: string }>("/students/profile");
        const list = res.data.subjects || [];
        setSubjects(list);
        if (!urlLang && res.data.medium === "urdu") {
          setAiLanguage("urdu");
        }
        if (!urlSubject && list[0]) {
          setSubjectId(list[0].id);
        }
      } catch (err) {
        setError(getApiErrorMessage(err, "Unable to load your enrolled subjects."));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    if (!subjectId) return;
    void (async () => {
      try {
        const [booksRes, topicsRes] = await Promise.all([
          contentApi.listBooks({ subject_id: subjectId, page_size: 5 }),
          assessmentApi.listSubjectTopics(subjectId),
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
        setTopics([]);
      }
    })();
  }, [subjectId]);

  const filteredTopics = chapterId
    ? topics.filter((t) => t.chapter_id === chapterId)
    : topics;

  const selectedSubjectObj = subjects.find((s) => s.id === subjectId);
  const isEnglishSubject = Boolean(
    selectedSubjectObj && selectedSubjectObj.name.toLowerCase().includes("english")
  );

  useEffect(() => {
    if (isEnglishSubject && aiLanguage !== "english") {
      setAiLanguage("english");
    }
  }, [isEnglishSubject, aiLanguage]);

  const handleStart = async () => {
    if (!subjectId) {
      setError("Please select a subject first.");
      return;
    }
    const effectiveLang: PreferredLanguage = isEnglishSubject ? "english" : aiLanguage;
    setStarting(true);
    setError(null);
    try {
      if (mode === "ai_rag") {
        const attempt = await assessmentApi.generateAiPractice({
          subject_id: subjectId,
          chapter_id: chapterId || null,
          topic_id: topicId || null,
          question_type: aiQuestionType,
          difficulty: (difficulty || "medium") as DifficultyLevel,
          language: effectiveLang,
          question_count: Math.min(10, Math.max(1, questionCount)),
          is_timed: isTimed,
          duration_minutes: isTimed ? durationMinutes : null,
        });
        router.push(`/dashboard/practice/${attempt.attempt_id}`);
      } else {
        const attempt = await assessmentApi.startPractice({
          subject_id: subjectId,
          chapter_id: chapterId || null,
          topic_id: topicId || null,
          mode,
          question_count: questionCount,
          difficulty: difficulty || null,
          language: effectiveLang,
          is_timed: isTimed,
          duration_minutes: isTimed ? durationMinutes : null,
        });
        router.push(`/dashboard/practice/${attempt.attempt_id}`);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not start this practice session."));
      setStarting(false);
    }
  };

  return (
    <StudentShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink">Configure Practice Quiz</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Select your subject, syllabus scope, and practice mode to begin a focused session.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Practice Settings</CardTitle>
            </CardHeader>
            <CardContent className="space-y-5">
              <div>
                <label className="mb-2 block text-xs font-bold uppercase text-brand-muted">
                  Practice Mode
                </label>
                <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-5">
                  {(
                    [
                      ["subject", "Subject Quiz"],
                      ["chapter", "Chapter Quiz"],
                      ["past_paper_mcq", "Past Paper"],
                      ["ai_rag", "✨ AI Quiz (3 Lang)"],
                      ["subjective_practice", "Subjective"],
                    ] as Array<[SetupMode, string]>
                  ).map(([val, label]) => (
                    <button
                      key={val}
                      type="button"
                      onClick={() => setMode(val)}
                      className={`rounded-xl border px-3 py-2.5 text-left text-xs font-bold transition ${
                        mode === val
                          ? "border-brand-blue bg-brand-blue-soft text-brand-blue"
                          : "border-brand-cream-dark bg-white text-brand-ink hover:bg-brand-cream/40"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                    Subject
                  </label>
                  <select
                    value={subjectId}
                    onChange={(e) => {
                      setSubjectId(e.target.value);
                      setChapterId("");
                      setTopicId("");
                    }}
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
                    Chapter (Optional)
                  </label>
                  <select
                    value={chapterId}
                    onChange={(e) => {
                      setChapterId(e.target.value);
                      setTopicId("");
                    }}
                    className="w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                  >
                    <option value="">All Chapters</option>
                    {chapters.map((ch) => (
                      <option key={ch.id} value={ch.id}>
                        Ch {ch.chapter_number}: {ch.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                    Topic (Optional)
                  </label>
                  <select
                    value={topicId}
                    onChange={(e) => setTopicId(e.target.value)}
                    className="w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                  >
                    <option value="">All Topics</option>
                    {filteredTopics.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.topic_name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                    Questions
                  </label>
                  <Input
                    type="number"
                    min={1}
                    max={mode === "ai_rag" ? 10 : 50}
                    value={questionCount}
                    onChange={(e) => setQuestionCount(Number(e.target.value) || 5)}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-brand-muted">
                    Difficulty
                  </label>
                  <select
                    value={difficulty}
                    onChange={(e) => setDifficulty(e.target.value as DifficultyLevel | "")}
                    className="w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                  >
                    <option value="">Any Difficulty</option>
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>
                <div className="flex flex-col justify-end">
                  <label className="inline-flex items-center gap-2 text-sm font-semibold">
                    <input
                      type="checkbox"
                      checked={isTimed}
                      onChange={(e) => setIsTimed(e.target.checked)}
                    />
                    Timed Practice
                  </label>
                  {isTimed ? (
                    <Input
                      type="number"
                      min={1}
                      max={180}
                      className="mt-2"
                      value={durationMinutes}
                      onChange={(e) => setDurationMinutes(Number(e.target.value) || 15)}
                      placeholder="Minutes"
                    />
                  ) : null}
                </div>
              </div>

              {/* 3-Language Quiz Format Selector (Always Visible for ALL Modes!) */}
              <div className="space-y-3 rounded-3xl border border-brand-blue/25 bg-brand-blue-soft/60 p-4 sm:p-5">
                <div className="flex items-center gap-2 text-sm font-extrabold text-brand-blue">
                  <Sparkles className="h-4 w-4 text-brand-coral" />
                  <span>
                    {mode === "ai_rag"
                      ? "Zuno Book-Based AI Quiz Generator — Choose Language"
                      : "Quiz Language Format (English · Roman Urdu · اردو)"}
                  </span>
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
                        onClick={() => setAiLanguage(opt.value)}
                        className={`rounded-2xl border-2 px-2.5 py-2.5 text-center transition ${
                          lockedOut
                            ? "cursor-not-allowed border-brand-cream-dark bg-brand-cream/60 text-brand-muted opacity-50"
                            : aiLanguage === opt.value
                              ? "border-brand-blue bg-brand-blue text-white shadow-sm"
                              : "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue/50"
                        }`}
                      >
                        <p className="text-xs font-extrabold sm:text-sm">{opt.label}</p>
                        <p
                          className={`text-[10px] font-semibold ${
                            !lockedOut && aiLanguage === opt.value ? "text-white/85" : "text-brand-muted"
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
                    English subject quizzes are always presented in English.
                  </p>
                ) : null}

                {mode === "ai_rag" ? (
                  <div>
                    <label className="mb-1.5 block text-[11px] font-extrabold uppercase tracking-wide text-brand-blue">
                      Question Type
                    </label>
                    <div className="grid grid-cols-2 gap-2">
                      <button
                        type="button"
                        onClick={() => setAiQuestionType("mcq")}
                        className={`rounded-xl border-2 px-3 py-2 text-xs font-extrabold transition ${
                          aiQuestionType === "mcq"
                            ? "border-[#E5B84B] bg-brand-yellow text-brand-ink shadow-sm"
                            : "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue/40"
                        }`}
                      >
                        Objective MCQs
                      </button>
                      <button
                        type="button"
                        onClick={() => setAiQuestionType("short_answer")}
                        className={`rounded-xl border-2 px-3 py-2 text-xs font-extrabold transition ${
                          aiQuestionType === "short_answer"
                            ? "border-[#E5B84B] bg-brand-yellow text-brand-ink shadow-sm"
                            : "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue/40"
                        }`}
                      >
                        Short Questions
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>

              <Button
                className="w-full"
                disabled={starting}
                onClick={() => void handleStart()}
              >
                {mode === "ai_rag" ? (
                  <Sparkles className="h-4 w-4" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                {starting
                  ? "Preparing Questions..."
                  : mode === "ai_rag"
                    ? "Generate AI Practice Session"
                    : "Start Practice Now"}
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </StudentShell>
  );
}
