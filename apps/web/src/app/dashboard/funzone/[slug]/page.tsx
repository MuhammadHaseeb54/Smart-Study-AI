"use client";

import { motion } from "framer-motion";
import { ArrowLeft, BookOpen, Clock, Play, Sparkles } from "lucide-react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { getFunZoneUiStrings } from "@/components/funzone/funzone-i18n";
import { FunZoneCardIllustration } from "@/components/funzone/funzone-illustrations";
import { FlashcardArenaGame } from "@/components/funzone/games/flashcard-arena-game";
import { LabelDiagramGame } from "@/components/funzone/games/label-diagram-game";
import { MathSprintGame } from "@/components/funzone/games/math-sprint-game";
import { MemoryMatchGame } from "@/components/funzone/games/memory-match-game";
import { PuzzleMasterGame } from "@/components/funzone/games/puzzle-master-game";
import { ScienceLabGame } from "@/components/funzone/games/science-lab-game";
import { TreasureHuntGame } from "@/components/funzone/games/treasure-hunt-game";
import { WordHuntGame } from "@/components/funzone/games/word-hunt-game";
import { SharedGameShell } from "@/components/funzone/shared-game-shell";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import {
  funzoneApi,
  type FunZoneActivityDetail,
  type FunZoneCompleteResponse,
  type FunZoneDifficulty,
  type FunZoneEventResponse,
  type FunZoneInterfaceLanguage,
  type FunZoneSessionState,
  type FunZoneSlug,
} from "@/lib/funzone-api";

export default function FunZoneActivityRunnerPage() {
  const params = useParams<{ slug: string }>();
  const searchParams = useSearchParams();
  const slug = params.slug as FunZoneSlug;
  const urlSessionId = searchParams.get("session");
  const urlPackId = searchParams.get("pack");
  const urlSubjectId = searchParams.get("subject");
  const urlUi = searchParams.get("ui") as FunZoneInterfaceLanguage | null;

  const [detail, setDetail] = useState<FunZoneActivityDetail | null>(null);
  const [uiLang, setUiLang] = useState<FunZoneInterfaceLanguage>(urlUi || "english");
  const [contentLang, setContentLang] = useState<"english" | "urdu">("english");
  const [selectedPackId, setSelectedPackId] = useState<string>(urlPackId || "");
  const [selectedBookId, setSelectedBookId] = useState<string>("");
  const [selectedChapterId, setSelectedChapterId] = useState<string>("");
  const [selectedDeckId, setSelectedDeckId] = useState<string>("");
  const [reviewDifficultOnly, setReviewDifficultOnly] = useState(false);
  const [difficulty, setDifficulty] = useState<FunZoneDifficulty>("medium");
  const [isTimed, setIsTimed] = useState(false);

  const [session, setSession] = useState<FunZoneSessionState | null>(null);
  const [completedResult, setCompletedResult] = useState<FunZoneCompleteResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Live HUD state
  const [paused, setPaused] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [remainingSeconds, setRemainingSeconds] = useState<number | null>(null);
  const [hintText, setHintText] = useState<string | null>(null);
  const [hintLoading, setHintLoading] = useState(false);
  const [highlightCardIds, setHighlightCardIds] = useState<string[]>([]);
  const [highlightCell, setHighlightCell] = useState<[number, number] | null>(null);
  const [highlightMarkerId, setHighlightMarkerId] = useState<string | null>(null);

  // Active sub-item context for Zuno hints
  const activeItemRef = useRef<{ puzzleId?: string; questionId?: string; stageNumber?: number }>({});

  const loadDetailAndMaybeResume = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const info = await funzoneApi.getActivityDetail(slug, urlUi || undefined);
      setDetail(info);
      if (!urlUi) setUiLang(info.interface_language);
      setContentLang(info.content_language);
      if (!urlPackId && info.packs[0]) setSelectedPackId(info.packs[0].id);
      if (info.books[0]) setSelectedBookId(info.books[0].id);
      if (info.flashcard_decks[0]) setSelectedDeckId(info.flashcard_decks[0].id);
      setDifficulty((info.activity.default_difficulty as FunZoneDifficulty) || "medium");

      if (urlSessionId) {
        const resumed = await funzoneApi.getSession(urlSessionId);
        setSession(resumed);
        setPaused(resumed.status === "paused");
        setElapsedSeconds(resumed.time_taken_seconds || 0);
        setRemainingSeconds(resumed.remaining_seconds);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load this FunZone activity."));
    } finally {
      setLoading(false);
    }
  }, [slug, urlPackId, urlSessionId, urlUi]);

  useEffect(() => {
    void loadDetailAndMaybeResume();
  }, [loadDetailAndMaybeResume]);

  // Live client timer (synchronized with server-authoritative elapsed/remaining)
  useEffect(() => {
    if (!session || paused || completedResult || session.status === "completed") return;
    const timer = window.setInterval(() => {
      setElapsedSeconds((e) => e + 1);
      setRemainingSeconds((rem) => {
        if (rem === null) return null;
        return Math.max(0, rem - 1);
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [session, paused, completedResult]);

  const handleFinishSession = useCallback(async () => {
    if (!session || completing || completedResult) return;
    setCompleting(true);
    setError(null);
    try {
      const res = await funzoneApi.completeSession(session.session_id, elapsedSeconds);
      setSession(res.session);
      setCompletedResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to finalize this session."));
    } finally {
      setCompleting(false);
    }
  }, [session, completing, completedResult, elapsedSeconds]);

  // Auto-complete when timed sprint hits 0
  useEffect(() => {
    if (session?.is_timed && remainingSeconds === 0 && !completedResult && !completing) {
      void handleFinishSession();
    }
  }, [session?.is_timed, remainingSeconds, completedResult, completing, handleFinishSession]);

  const handleStartNewSession = async () => {
    setStarting(true);
    setError(null);
    setHintText(null);
    setCompletedResult(null);
    setHighlightCardIds([]);
    setHighlightCell(null);
    setHighlightMarkerId(null);
    try {
      const chosenBook = detail?.books.find((b) => b.id === selectedBookId);
      const chosenDeck = detail?.flashcard_decks.find((d) => d.id === selectedDeckId);
      const resolvedSubjectId =
        slug === "flashcard_arena"
          ? chosenDeck?.subject_id || null
          : urlSubjectId || (slug === "math_sprint" ? chosenBook?.subject_id || null : null);
      const created = await funzoneApi.createSession({
        activity_slug: slug,
        content_pack_id: selectedPackId || null,
        subject_id: resolvedSubjectId,
        book_id: slug === "math_sprint" ? selectedBookId || null : null,
        chapter_id: slug === "math_sprint" ? selectedChapterId || null : null,
        deck_id: slug === "flashcard_arena" ? selectedDeckId || null : null,
        difficulty,
        interface_language: uiLang,
        content_language: contentLang,
        is_timed: isTimed,
        review_difficult_only: reviewDifficultOnly,
      });
      setSession(created);
      setPaused(false);
      setElapsedSeconds(0);
      setRemainingSeconds(created.remaining_seconds);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start this FunZone activity."));
    } finally {
      setStarting(false);
    }
  };

  const handleResumeExisting = async (existingSessionId: string) => {
    setStarting(true);
    setError(null);
    try {
      const resumed = await funzoneApi.getSession(existingSessionId);
      setSession(resumed);
      setPaused(resumed.status === "paused");
      setElapsedSeconds(resumed.time_taken_seconds || 0);
      setRemainingSeconds(resumed.remaining_seconds);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to resume session."));
    } finally {
      setStarting(false);
    }
  };

  const handleSubmitEvent = async (
    eventType:
      | "answer"
      | "card_match"
      | "word_found"
      | "diagram_label"
      | "diagram_check"
      | "flashcard_review"
      | "flashcard_favorite"
      | "checkpoint"
      | "simulation_step",
    payload: Record<string, unknown>,
    eventKey: string
  ): Promise<FunZoneEventResponse | null> => {
    if (!session) return null;
    setError(null);
    try {
      const res = await funzoneApi.submitEvent(session.session_id, {
        event_key: eventKey,
        event_type: eventType,
        payload,
      });
      setSession(res.session);
      setHintText(null);
      setHighlightCardIds([]);
      setHighlightCell(null);
      setHighlightMarkerId(null);
      return res;
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to submit move."));
      return null;
    }
  };

  const handleRequestHint = async () => {
    if (!session || hintLoading) return;
    setHintLoading(true);
    setError(null);
    try {
      const res = await funzoneApi.submitEvent(session.session_id, {
        event_key: `hint_${session.hints_used + 1}_${Date.now()}`,
        event_type: "hint",
        payload: {
          puzzle_id: activeItemRef.current.puzzleId,
          question_id: activeItemRef.current.questionId,
          stage_number: activeItemRef.current.stageNumber,
        },
      });
      setSession(res.session);
      setHintText(String(res.feedback?.hint || ""));
      if (Array.isArray(res.feedback?.highlight_card_ids)) {
        setHighlightCardIds(res.feedback.highlight_card_ids);
      }
      if (Array.isArray(res.feedback?.highlight_cell)) {
        setHighlightCell(res.feedback.highlight_cell as [number, number]);
      }
      if (typeof res.feedback?.marker_id === "string") {
        setHighlightMarkerId(res.feedback.marker_id);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "No hints remaining."));
    } finally {
      setHintLoading(false);
    }
  };

  const handleTogglePause = async () => {
    if (!session) return;
    const nextPaused = !paused;
    setPaused(nextPaused);
    try {
      const res = await funzoneApi.submitEvent(session.session_id, {
        event_key: `${nextPaused ? "pause" : "resume"}_${Date.now()}`,
        event_type: nextPaused ? "pause" : "resume",
      });
      setSession(res.session);
    } catch {
      // Keep local pause UI smooth
    }
  };

  const t = getFunZoneUiStrings(uiLang);
  const isUrduUi = uiLang === "urdu";
  const selectedBook = detail?.books.find((b) => b.id === selectedBookId);

  return (
    <StudentShell>
      <div className="mx-auto max-w-5xl pb-8">
        {loading ? (
          <div className="flex justify-center py-20">
            <Spinner />
          </div>
        ) : !detail ? (
          <div className="space-y-4">
            <Alert variant="error">{error || "Activity not found."}</Alert>
            <Link href="/dashboard/funzone">
              <Button variant="outline">{t.backToFunzone}</Button>
            </Link>
          </div>
        ) : !session ? (
          /* Setup Screen before Starting Session */
          <div dir={t.dir} className={`space-y-6 ${isUrduUi ? "urdu-text" : ""}`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Link
                href="/dashboard/funzone"
                className="inline-flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-xs font-extrabold text-[#2547C7] shadow-xs ring-1 ring-[#2547C7]/20 hover:bg-[#E8F0FF]"
              >
                <ArrowLeft className={`h-4 w-4 ${isUrduUi ? "rotate-180" : ""}`} />
                {t.backToFunzone}
              </Link>

              <div className="flex items-center gap-1.5">
                {(
                  [
                    ["english", "English UI"],
                    ["roman_urdu", "Roman Urdu"],
                    ["urdu", "اردو"],
                  ] as Array<[FunZoneInterfaceLanguage, string]>
                ).map(([code, lbl]) => (
                  <button
                    key={code}
                    type="button"
                    onClick={() => setUiLang(code)}
                    className={`rounded-full px-3 py-1 text-xs font-extrabold transition ${
                      uiLang === code
                        ? "bg-[#2547C7] text-white"
                        : "bg-white text-[#353535] ring-1 ring-brand-cream-dark"
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            </div>

            {error ? <Alert variant="error">{error}</Alert> : null}

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="overflow-hidden rounded-[28px] border-2 border-[#D4E2FF] bg-gradient-to-br from-[#EAF1FF] via-white to-[#EFE8FF] p-5 shadow-soft sm:p-6"
            >
              <div className="grid items-center gap-5 md:grid-cols-5">
                <div className="space-y-2.5 md:col-span-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="blue">{t.categories[detail.activity.category]}</Badge>
                    <Badge variant="green">
                      {t.contentLangNote(detail.student_medium, detail.content_language)}
                    </Badge>
                  </div>
                  <h1 className="font-heading text-2xl font-black text-[#2547C7] sm:text-3xl">
                    {isUrduUi ? detail.activity.title_ur : detail.activity.title_en}
                  </h1>
                  <p className="text-sm font-semibold text-[#475569]">
                    {isUrduUi ? detail.activity.instructions_ur : detail.activity.instructions_en}
                  </p>
                </div>
                <div className="overflow-hidden rounded-3xl border-2 border-white bg-white p-1.5 shadow-md md:col-span-2">
                  <div className="aspect-[320/170] w-full overflow-hidden rounded-2xl">
                    <FunZoneCardIllustration slug={slug} />
                  </div>
                </div>
              </div>
            </motion.div>

            {detail.active_session_id ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-[#FBB03B] bg-[#FFF1BD]/75 p-4">
                <div className="flex items-center gap-2 text-sm font-extrabold text-[#353535]">
                  <Sparkles className="h-5 w-5 text-[#E65B45]" />
                  <span>
                    {isUrduUi
                      ? "آپ کا ایک ادھورا سیشن محفوظ ہے۔ وہیں سے جاری رکھیں!"
                      : "You have an unfinished session saved. Resume right where you left off!"}
                  </span>
                </div>
                <Button
                  type="button"
                  disabled={starting}
                  onClick={() => void handleResumeExisting(detail.active_session_id!)}
                  className="rounded-2xl bg-[#E65B45] text-white hover:bg-[#CC4732]"
                >
                  <Play className="h-4 w-4" />
                  {t.resume}
                </Button>
              </div>
            ) : null}

            <Card className="border border-[#2547C7]/15 bg-white">
              <CardHeader>
                <CardTitle className="text-base">
                  {isUrduUi ? "گیم کی ترتیبات منتخب کریں" : "Configure Your Activity"}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-5">
                {/* Pack / Diagram / Experiment / Mission Selector */}
                {detail.packs.length > 0 ? (
                  <div className="space-y-2">
                    <label className="block text-xs font-extrabold uppercase text-brand-muted">
                      {isUrduUi ? "موضوع / تجربہ منتخب کریں" : "Select Verified Pack / Experiment"}
                    </label>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {detail.packs.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => setSelectedPackId(p.id)}
                          className={`rounded-2xl border-2 p-4 text-left transition ${
                            selectedPackId === p.id
                              ? "border-[#2547C7] bg-[#E8F0FF]/70 shadow-xs"
                              : "border-brand-cream-dark bg-[#F8F8FD] hover:border-[#2547C7]/50"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <p className="font-heading text-sm font-extrabold text-[#353535]">
                              {detail.content_language === "urdu" ? p.title_ur : p.title_en}
                            </p>
                            <Badge variant={p.is_general_brain_game ? "yellow" : "green"}>
                              {p.is_general_brain_game ? "Brain Game" : "Syllabus"}
                            </Badge>
                          </div>
                          {(detail.content_language === "urdu"
                            ? p.description_ur
                            : p.description_en) ? (
                            <p className="mt-1 text-xs text-brand-muted">
                              {detail.content_language === "urdu"
                                ? p.description_ur
                                : p.description_en}
                            </p>
                          ) : null}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}

                {/* Math Sprint: Approved Book & Chapter Scope + English / Urdu Question Mode */}
                {slug === "math_sprint" ? (
                  <div className="space-y-4">
                    <div>
                      <label className="mb-1.5 block text-xs font-extrabold uppercase text-brand-muted">
                        {isUrduUi ? "سوالات کی زبان (English / اردو)" : "Question Language Mode (English / اردو)"}
                      </label>
                      <div className="grid grid-cols-2 gap-2 sm:max-w-sm">
                        <button
                          type="button"
                          onClick={() => setContentLang("english")}
                          className={`rounded-2xl border-2 py-2.5 text-xs font-extrabold transition ${
                            contentLang === "english"
                              ? "border-[#2547C7] bg-[#2547C7] text-white shadow-xs"
                              : "border-brand-cream-dark bg-white text-[#353535] hover:border-[#2547C7]/50"
                          }`}
                        >
                          English Mode
                        </button>
                        <button
                          type="button"
                          onClick={() => setContentLang("urdu")}
                          className={`rounded-2xl border-2 py-2.5 text-xs font-extrabold transition ${
                            contentLang === "urdu"
                              ? "border-[#2547C7] bg-[#2547C7] text-white shadow-xs"
                              : "border-brand-cream-dark bg-white text-[#353535] hover:border-[#2547C7]/50"
                          }`}
                        >
                          اردو موڈ (Urdu Mode)
                        </button>
                      </div>
                    </div>
                    <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-extrabold uppercase text-brand-muted">
                        <BookOpen className="mr-1 inline h-3.5 w-3.5" />
                        {isUrduUi ? "تصدیق شدہ ریاضی کی کتاب" : "Approved Mathematics Textbook"}
                      </label>
                      <select
                        value={selectedBookId}
                        onChange={(e) => {
                          setSelectedBookId(e.target.value);
                          setSelectedChapterId("");
                        }}
                        className="w-full rounded-2xl border border-brand-cream-dark bg-white px-3 py-2.5 text-sm font-semibold"
                      >
                        <option value="">
                          {isUrduUi ? "تمام تصدیق شدہ ریاضی سوالات" : "All Approved Math Syllabus"}
                        </option>
                        {detail.books.map((b) => (
                          <option key={b.id} value={b.id}>
                            {b.title}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-extrabold uppercase text-brand-muted">
                        {isUrduUi ? "باب (اختیاری)" : "Chapter (Optional)"}
                      </label>
                      <select
                        value={selectedChapterId}
                        onChange={(e) => setSelectedChapterId(e.target.value)}
                        className="w-full rounded-2xl border border-brand-cream-dark bg-white px-3 py-2.5 text-sm font-semibold"
                      >
                        <option value="">{isUrduUi ? "تمام ابواب" : "All Chapters"}</option>
                        {(selectedBook?.chapters ?? []).map((ch) => (
                          <option key={ch.id} value={ch.id}>
                            Ch {ch.chapter_number}: {ch.title}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                  </div>
                ) : null}

                {/* Flashcard Arena: Verified Deck Selector */}
                {slug === "flashcard_arena" ? (
                  <div className="space-y-3">
                    <label className="block text-xs font-extrabold uppercase text-brand-muted">
                      {isUrduUi ? "فلیش کارڈ ڈیک منتخب کریں" : "Choose Verified Flashcard Deck"}
                    </label>
                    {detail.flashcard_decks.length === 0 ? (
                      <Alert variant="error">
                        {isUrduUi
                          ? "ابھی کوئی تصدیق شدہ فلیش کارڈ ڈیک دستیاب نہیں۔"
                          : "No published flashcard decks exist for your subjects yet."}
                      </Alert>
                    ) : (
                      <div className="grid gap-3 sm:grid-cols-2">
                        {detail.flashcard_decks.map((d) => (
                          <button
                            key={d.id}
                            type="button"
                            onClick={() => setSelectedDeckId(d.id)}
                            className={`rounded-2xl border-2 p-4 text-left transition ${
                              selectedDeckId === d.id
                                ? "border-[#52C072] bg-[#E4F1E7]/75"
                                : "border-brand-cream-dark bg-[#F8F8FD]"
                            }`}
                          >
                            <p className="font-heading text-sm font-extrabold text-[#353535]">
                              {d.title}
                            </p>
                            <p className="mt-1 text-xs text-brand-muted">
                              {d.subject_name} · {d.total_cards} cards · {d.mastered_cards} mastered
                            </p>
                          </button>
                        ))}
                      </div>
                    )}
                    <label className="inline-flex items-center gap-2 text-xs font-bold text-[#353535]">
                      <input
                        type="checkbox"
                        checked={reviewDifficultOnly}
                        onChange={(e) => setReviewDifficultOnly(e.target.checked)}
                        className="h-4 w-4 rounded accent-[#2547C7]"
                      />
                      {isUrduUi
                        ? "صرف مشکل اور نئے کارڈز دہرائیں"
                        : "Prioritize difficult & unmastered cards only"}
                    </label>
                  </div>
                ) : null}

                {/* Difficulty & Timer Settings */}
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1.5 block text-xs font-extrabold uppercase text-brand-muted">
                      {t.difficulty}
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {(["easy", "medium", "hard"] as FunZoneDifficulty[]).map((d) => (
                        <button
                          key={d}
                          type="button"
                          onClick={() => setDifficulty(d)}
                          className={`rounded-2xl border-2 py-2 text-xs font-extrabold transition ${
                            difficulty === d
                              ? "border-[#2547C7] bg-[#2547C7] text-white"
                              : "border-brand-cream-dark bg-white text-[#353535]"
                          }`}
                        >
                          {d === "easy" ? t.easy : d === "medium" ? t.medium : t.hard}
                        </button>
                      ))}
                    </div>
                  </div>

                  {detail.activity.supports_timer ? (
                    <div>
                      <label className="mb-1.5 block text-xs font-extrabold uppercase text-brand-muted">
                        <Clock className="mr-1 inline h-3.5 w-3.5" />
                        {isUrduUi ? "وقت کا انتخاب" : "Timer Mode"}
                      </label>
                      <div className="grid grid-cols-2 gap-2">
                        <button
                          type="button"
                          onClick={() => setIsTimed(false)}
                          className={`rounded-2xl border-2 py-2 text-xs font-extrabold transition ${
                            !isTimed
                              ? "border-[#52C072] bg-[#E4F1E7] text-[#1F5E32]"
                              : "border-brand-cream-dark bg-white text-[#353535]"
                          }`}
                        >
                          {t.untimedMode}
                        </button>
                        <button
                          type="button"
                          onClick={() => setIsTimed(true)}
                          className={`rounded-2xl border-2 py-2 text-xs font-extrabold transition ${
                            isTimed
                              ? "border-[#E65B45] bg-[#FFE5DF] text-[#B83B26]"
                              : "border-brand-cream-dark bg-white text-[#353535]"
                          }`}
                        >
                          {t.timedMode} ({detail.activity.estimated_minutes}m)
                        </button>
                      </div>
                    </div>
                  ) : null}
                </div>

                <Button
                  type="button"
                  disabled={starting}
                  onClick={() => void handleStartNewSession()}
                  className="w-full rounded-2xl bg-[#2547C7] py-6 text-base font-extrabold text-white shadow-soft hover:bg-[#1C38A3]"
                >
                  <Play className="h-5 w-5" />
                  {starting ? "..." : t.startGame}
                </Button>
              </CardContent>
            </Card>
          </div>
        ) : (
          /* Active Game Play Shell + Mounted Game Engine */
          <>
            {error ? (
              <div className="mb-4">
                <Alert variant="error">{error}</Alert>
              </div>
            ) : null}

            <SharedGameShell
              session={session}
              uiLang={uiLang}
              elapsedSeconds={elapsedSeconds}
              remainingSeconds={remainingSeconds}
              paused={paused}
              hintText={hintText}
              hintLoading={hintLoading}
              completing={completing}
              completedResult={completedResult}
              onRequestHint={slug !== "flashcard_arena" ? () => void handleRequestHint() : undefined}
              onTogglePause={() => void handleTogglePause()}
              onRestart={() => void handleStartNewSession()}
              onFinish={() => void handleFinishSession()}
            >
              {slug === "memory_match" ? (
                <MemoryMatchGame
                  session={session}
                  highlightCardIds={highlightCardIds}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "puzzle_master" ? (
                <PuzzleMasterGame
                  session={session}
                  onActivePuzzleChange={(id) => {
                    activeItemRef.current.puzzleId = id;
                  }}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "word_hunt" ? (
                <WordHuntGame
                  session={session}
                  highlightCell={highlightCell}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "math_sprint" ? (
                <MathSprintGame
                  session={session}
                  onActiveQuestionChange={(id) => {
                    activeItemRef.current.questionId = id;
                  }}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "label_diagram" ? (
                <LabelDiagramGame
                  session={session}
                  highlightMarkerId={highlightMarkerId}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "flashcard_arena" ? (
                <FlashcardArenaGame
                  session={session}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "treasure_hunt" ? (
                <TreasureHuntGame
                  session={session}
                  onActiveStageChange={(n) => {
                    activeItemRef.current.stageNumber = n;
                  }}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}

              {slug === "science_lab" ? (
                <ScienceLabGame
                  session={session}
                  onSubmitEvent={handleSubmitEvent}
                  onAllComplete={() => void handleFinishSession()}
                />
              ) : null}
            </SharedGameShell>
          </>
        )}
      </div>
    </StudentShell>
  );
}
