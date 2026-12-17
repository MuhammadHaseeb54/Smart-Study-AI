"use client";

import type {
  AiConversationDetail,
  AiConversationSummary,
  AiFeedbackType,
  AiTutorContextResponse,
  AiTutorMode,
  AssessmentRecommendationItem,
  ChapterProgressItem,
  PreferredLanguage,
  StudyMedium,
} from "@smartstudy/shared-types";
import {
  BookOpen,
  Bot,
  Building2,
  Compass,
  GraduationCap,
  Loader2,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { ChatMessage } from "@/components/ai-tutor/chat-message";
import { ChibiAiBuddy } from "@/components/ai-tutor/chibi-ai-buddy";
import { ConversationSidebar } from "@/components/ai-tutor/conversation-sidebar";
import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { aiTutorApi } from "@/lib/ai-tutor-api";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";
import { funzoneApi, type FunZoneRecommendationItem } from "@/lib/funzone-api";
import { plannerApi } from "@/lib/planner-api";
import { speakText, startVoiceInput, stopSpeaking } from "@/lib/voice";

const TUTOR_MODES: Array<{ value: AiTutorMode; label: string }> = [
  { value: "explain", label: "Explain Topic" },
  { value: "beginner", label: "Beginner Mode" },
  { value: "chapter_summary", label: "Chapter Summary" },
  { value: "numerical", label: "Numerical Help" },
  { value: "examples", label: "Examples" },
  { value: "key_terms", label: "Key Terms" },
];

const LANGUAGES: Array<{ value: PreferredLanguage; label: string }> = [
  { value: "english", label: "English" },
  { value: "roman_urdu", label: "Roman Urdu" },
  { value: "urdu", label: "اردو (Urdu)" },
];

export default function AiTutorPage() {
  const [context, setContext] = useState<AiTutorContextResponse | null>(null);
  const [conversations, setConversations] = useState<AiConversationSummary[]>([]);
  const [activeConv, setActiveConv] = useState<AiConversationDetail | null>(null);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);
  const [studentMedium, setStudentMedium] = useState<StudyMedium>("english");
  const [recommendations, setRecommendations] = useState<AssessmentRecommendationItem[]>([]);
  const [funzoneRecs, setFunzoneRecs] = useState<FunZoneRecommendationItem[]>([]);

  const [subjectId, setSubjectId] = useState<string>("");
  const [chapterId, setChapterId] = useState<string>("");
  const [language, setLanguage] = useState<PreferredLanguage>("english");
  const [tutorMode, setTutorMode] = useState<AiTutorMode>("explain");
  const [inputText, setInputText] = useState("");

  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [autoVoice, setAutoVoice] = useState(true);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [justAnswered, setJustAnswered] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const stopListeningRef = useRef<(() => void) | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    return () => {
      stopSpeaking();
      stopListeningRef.current?.();
    };
  }, []);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ctxData, convList, chList] = await Promise.all([
        aiTutorApi.getContext(),
        aiTutorApi.listConversations(),
        plannerApi.getChapterProgress(),
      ]);
      const [profRes, recRes, fzRes] = await Promise.allSettled([
        apiClient.get<{ medium?: StudyMedium }>("/students/profile"),
        assessmentApi.getRecommendations(),
        funzoneApi.getDashboard(),
      ]);
      const mediumVal =
        profRes.status === "fulfilled" && profRes.value.data.medium
          ? profRes.value.data.medium
          : "english";
      setStudentMedium(mediumVal);
      if (recRes.status === "fulfilled") {
        setRecommendations(recRes.value.slice(0, 3));
      }
      if (fzRes.status === "fulfilled") {
        setFunzoneRecs(fzRes.value.recommended.slice(0, 2));
      }

      setContext(ctxData);
      setConversations(convList);
      setChapters(chList);
      setLanguage(mediumVal === "urdu" ? "urdu" : ctxData.preferred_language);
      if (ctxData.subjects.length > 0) {
        setSubjectId(ctxData.subjects[0].id);
      }
      if (convList.length > 0) {
        const detail = await aiTutorApi.getConversation(convList[0].id);
        setActiveConv(detail);
        if (detail.subject_id) setSubjectId(detail.subject_id);
        setChapterId(detail.chapter_id ?? "");
        setLanguage(detail.preferred_language);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load AI Tutor workspace."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConv?.messages.length, sending]);

  const subjectChapters = useMemo(
    () => chapters.filter((ch) => !subjectId || ch.subject_id === subjectId),
    [chapters, subjectId]
  );

  const handleSelectConversation = async (id: string) => {
    setError(null);
    try {
      const detail = await aiTutorApi.getConversation(id);
      setActiveConv(detail);
      setSubjectId(detail.subject_id ?? "");
      setChapterId(detail.chapter_id ?? "");
      setLanguage(detail.preferred_language);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to open conversation."));
    }
  };

  const handleNewConversation = () => {
    setActiveConv(null);
    setError(null);
    setInputText("");
  };

  const handleRenameConversation = async (id: string, title: string) => {
    try {
      const updated = await aiTutorApi.updateConversation(id, { title });
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title: updated.title } : c))
      );
      if (activeConv?.id === id) {
        setActiveConv(updated);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to rename conversation."));
    }
  };

  const handleDeleteConversation = async (id: string) => {
    try {
      await aiTutorApi.deleteConversation(id);
      const nextList = conversations.filter((c) => c.id !== id);
      setConversations(nextList);
      if (activeConv?.id === id) {
        setActiveConv(null);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to delete conversation."));
    }
  };

  const handleSend = async (
    overrideQuestion?: string,
    overrideMode?: AiTutorMode,
    overrideLang?: PreferredLanguage
  ) => {
    const question = (overrideQuestion ?? inputText).trim();
    if (question.length < 2 || sending) return;

    setSending(true);
    setError(null);
    const modeToUse = overrideMode ?? tutorMode;
    const langToUse = overrideLang ?? language;

    try {
      let convId = activeConv?.id;
      if (!convId) {
        const created = await aiTutorApi.createConversation({
          subject_id: subjectId || null,
          chapter_id: chapterId || null,
          preferred_language: langToUse,
        });
        convId = created.id;
      }

      const res = await aiTutorApi.sendMessage(convId, {
        content: question,
        tutor_mode: modeToUse,
        language: langToUse,
        subject_id: subjectId || null,
        chapter_id: chapterId || null,
      });

      const [updatedDetail, updatedList] = await Promise.all([
        aiTutorApi.getConversation(res.conversation_id),
        aiTutorApi.listConversations(),
      ]);
      setActiveConv(updatedDetail);
      setConversations(updatedList);
      setJustAnswered(true);
      setTimeout(() => setJustAnswered(false), 3800);
      if (autoVoice && res.assistant_message?.content) {
        speakText(res.assistant_message.content, {
          language: res.assistant_message.response_language,
          onStart: () => setIsSpeaking(true),
          onEnd: () => setIsSpeaking(false),
        });
      }
      if (!overrideQuestion) {
        setInputText("");
      }
    } catch (err) {
      // Preserve student's question in inputText so they can immediately retry on provider failure!
      setError(getApiErrorMessage(err, "AI Tutor request failed. Your question is preserved to retry."));
    } finally {
      setSending(false);
    }
  };

  const handleFeedback = async (
    messageId: string,
    feedbackType: AiFeedbackType,
    comment?: string
  ) => {
    try {
      const saved = await aiTutorApi.submitFeedback(messageId, {
        feedback_type: feedbackType,
        optional_comment: comment,
      });
      setActiveConv((prev) =>
        prev
          ? {
              ...prev,
              messages: prev.messages.map((m) =>
                m.id === messageId ? { ...m, student_feedback: saved } : m
              ),
            }
          : prev
      );
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save feedback."));
    }
  };

  return (
    <StudentShell>
      {loading ? (
        <div className="py-24">
          <Spinner label="Preparing your syllabus-grounded AI Tutor..." />
        </div>
      ) : !context ? (
        <Alert variant="error">{error ?? "Unable to load AI Tutor context."}</Alert>
      ) : (
        <div className="space-y-4">
          {error ? <Alert variant="error">{error}</Alert> : null}

          <div className="grid gap-5 lg:grid-cols-[260px_1fr]">
            {/* Conversation Sidebar */}
            <ConversationSidebar
              conversations={conversations}
              activeId={activeConv?.id ?? null}
              onSelect={(id) => void handleSelectConversation(id)}
              onCreateNew={handleNewConversation}
              onRename={handleRenameConversation}
              onDelete={handleDeleteConversation}
            />

            {/* Main Chat Workspace with Pinned Zuno AI Stage */}
            <Card className="flex min-h-[680px] flex-col overflow-hidden border-brand-cream-dark bg-white shadow-soft">
              {/* Top Mini Context Strip */}
              <div className="flex flex-wrap items-center justify-between gap-2 bg-brand-blue px-4 py-2.5 text-white">
                <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5">
                    <GraduationCap className="h-3.5 w-3.5 text-[#FBB03B]" />
                    {context.academic_class.name}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5">
                    <Building2 className="h-3.5 w-3.5 text-white" />
                    {context.board.name}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-[#FBB03B] px-2.5 py-0.5 text-[#1F1D36]">
                    {studentMedium === "urdu" ? "اردو میڈیم" : "English Medium"}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5">
                    <BookOpen className="h-3.5 w-3.5 text-[#FBB03B]" />
                    {context.indexed_books_count} Indexed Book(s)
                  </span>
                </div>
                <Button
                  variant="coral"
                  size="sm"
                  onClick={handleNewConversation}
                  className="h-7 rounded-lg px-2.5 text-[11px]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Clear Chat
                </Button>
              </div>

              {/* Pinned Animated Zuno AI Companion Stage */}
              <div className="border-b border-brand-cream-dark bg-brand-cream/45 p-3">
                <ChibiAiBuddy
                  isThinking={sending}
                  isSpeaking={isSpeaking}
                  isTyping={inputText.trim().length > 0}
                  justAnswered={justAnswered}
                  autoVoice={autoVoice}
                  onToggleAutoVoice={() => {
                    if (autoVoice) {
                      stopSpeaking();
                      setIsSpeaking(false);
                    }
                    setAutoVoice((prev) => !prev);
                  }}
                  onQuickPrompt={(prompt) => void handleSend(prompt)}
                />
              </div>

              {/* Context Controls Bar */}
              <div className="space-y-3 border-b border-brand-cream-dark bg-white p-3.5">
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <label htmlFor="tutor-subject" className="block text-[11px] font-bold uppercase text-brand-muted">
                      Subject
                    </label>
                    <select
                      id="tutor-subject"
                      value={subjectId}
                      onChange={(e) => {
                        setSubjectId(e.target.value);
                        setChapterId("");
                      }}
                      className="mt-1 w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-xs font-bold text-brand-ink"
                    >
                      <option value="">All My Subjects</option>
                      {context.subjects.map((subj) => (
                        <option key={subj.id} value={subj.id}>
                          {subj.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="tutor-chapter" className="block text-[11px] font-bold uppercase text-brand-muted">
                      Chapter (Optional)
                    </label>
                    <select
                      id="tutor-chapter"
                      value={chapterId}
                      onChange={(e) => setChapterId(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-xs font-bold text-brand-ink"
                    >
                      <option value="">All Chapters</option>
                      {subjectChapters.map((ch) => (
                        <option key={ch.chapter_id} value={ch.chapter_id}>
                          Ch. {ch.chapter_number}: {ch.chapter_title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="tutor-language" className="block text-[11px] font-bold uppercase text-brand-muted">
                      Explanation Language
                    </label>
                    <select
                      id="tutor-language"
                      value={language}
                      onChange={(e) => setLanguage(e.target.value as PreferredLanguage)}
                      className="mt-1 w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-xs font-bold text-brand-ink"
                    >
                      {LANGUAGES.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* Educational Mode Selector */}
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="mr-1 text-[11px] font-bold uppercase text-brand-muted">
                    Mode:
                  </span>
                  {TUTOR_MODES.map((m) => (
                    <button
                      key={m.value}
                      type="button"
                      onClick={() => setTutorMode(m.value)}
                      className={`rounded-lg px-2.5 py-1 text-xs font-bold transition-colors ${
                        tutorMode === m.value
                          ? "bg-brand-blue text-white"
                          : "border border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue"
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Message Feed */}
              <CardContent className="flex-1 space-y-4 overflow-y-auto bg-brand-cream/20 p-4 sm:p-6">
                {!activeConv || activeConv.messages.length === 0 ? (
                  <div className="mx-auto max-w-2xl space-y-5 rounded-3xl border border-brand-cream-dark bg-white p-6 text-center shadow-card">
                    <div className="flex justify-center">
                      <div className="h-32 w-32 overflow-hidden rounded-3xl border-2 border-brand-blue/20 bg-brand-blue-soft/40 p-1 shadow-sm">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src="/images/zuno/zuno-grad.jpg"
                          alt="Zuno — Your Personal AI Learning Companion"
                          className="h-full w-full rounded-2xl object-contain"
                        />
                      </div>
                    </div>
                    <div className="space-y-1">
                      <h2 className="font-heading text-xl font-extrabold text-brand-ink">
                        Hey! I&apos;m Zuno 👋 What are we learning today?
                      </h2>
                      <p className="text-sm text-brand-muted">
                        Your personal AI learning companion for Class 9 &amp; 10 — textbook
                        citations, voice input, read-aloud, and Urdu/English support.
                      </p>
                    </div>

                    {/* Interactive Zuno Quick Actions */}
                    <div className="flex flex-wrap justify-center gap-2">
                      {[
                        { label: "Explain This Topic", prompt: "Explain the main concept of my selected subject in simple steps.", mode: "explain" as AiTutorMode, lang: language, tone: "bg-[#EEEBFF] text-[#5B44C6] border-[#5B44C6]/25" },
                        { label: "Give Me an Example", prompt: "Give me a clear real-life example for this topic.", mode: "examples" as AiTutorMode, lang: language, tone: "bg-[#EBF9EF] text-[#389A56] border-[#52C072]/35" },
                        { label: "Revise This Chapter", prompt: "Help me revise this chapter with key definitions and formulas.", mode: "chapter_summary" as AiTutorMode, lang: language, tone: "bg-[#FFF6EA] text-[#C97A10] border-[#FBB03B]/45" },
                        { label: "Explain in Urdu", prompt: "اس موضوع کو آسان اردو میں مثال کے ساتھ سمجھائیں۔", mode: "beginner" as AiTutorMode, lang: "urdu" as PreferredLanguage, tone: "bg-[#EBF9EF] text-[#389A56] border-[#52C072]/35" },
                        { label: "Explain in Simple English", prompt: "Explain this concept in very simple English with steps.", mode: "beginner" as AiTutorMode, lang: "english" as PreferredLanguage, tone: "bg-[#EEEBFF] text-[#5B44C6] border-[#5B44C6]/25" },
                        { label: "Generate Practice Questions", prompt: "Give me 3 practice questions with step-by-step solutions.", mode: "key_terms" as AiTutorMode, lang: language, tone: "bg-[#FCEBFF] text-[#C438CC] border-[#E255EA]/30" },
                      ].map((act) => (
                        <button
                          key={act.label}
                          type="button"
                          disabled={sending}
                          onClick={() => {
                            setLanguage(act.lang);
                            setTutorMode(act.mode);
                            void handleSend(act.prompt, act.mode, act.lang);
                          }}
                          className={`rounded-full border px-3.5 py-1.5 text-xs font-extrabold transition hover:brightness-95 ${act.tone}`}
                        >
                          {act.label}
                        </button>
                      ))}
                      <Link
                        href="/dashboard/practice/setup?mode=ai_rag"
                        className="rounded-full border border-[#5B44C6]/25 bg-[#5B44C6] px-3.5 py-1.5 text-xs font-extrabold text-white transition hover:bg-[#4632A8]"
                      >
                        Create a Quiz →
                      </Link>
                      <Link
                        href="/dashboard/study-planner"
                        className="rounded-full border border-[#52C072]/35 bg-[#52C072] px-3.5 py-1.5 text-xs font-extrabold text-white transition hover:bg-[#389A56]"
                      >
                        Create a Study Plan →
                      </Link>
                    </div>

                    {/* Proactive "Recommended For You" Panel (Real Student Data Only) */}
                    <div className="space-y-2.5 rounded-2xl border border-[#5B44C6]/20 bg-[#F7F7FC] p-4 text-left">
                      <p className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wider text-[#5B44C6]">
                        <Compass className="h-3.5 w-3.5" />
                        Recommended For You
                      </p>
                      {recommendations.length > 0 ? (
                        <div className="space-y-2">
                          {recommendations.map((rec, idx) => (
                            <div
                              key={`${rec.subject_id}-${rec.topic_id ?? idx}`}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white p-3 shadow-2xs"
                            >
                              <div className="min-w-0 flex-1">
                                <p className="text-xs font-extrabold text-brand-ink">
                                  {rec.subject_name}: {rec.topic_name ?? rec.chapter_title ?? "Revision Focus"}
                                </p>
                                <p className="text-[11px] text-brand-muted">{rec.message}</p>
                              </div>
                              <button
                                type="button"
                                onClick={() =>
                                  void handleSend(
                                    `Help me practise ${rec.topic_name ?? rec.chapter_title ?? rec.subject_name} with a clear example.`
                                  )
                                }
                                className="rounded-xl bg-[#5B44C6] px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-[#4632A8]"
                              >
                                Practise with Zuno
                              </button>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white p-3 shadow-2xs">
                          <p className="text-xs text-brand-muted">
                            {chapters.some((c) => c.status !== "completed")
                              ? `Next unrevised chapter: ${chapters.find((c) => c.status !== "completed")?.chapter_title ?? "Chapter 1"}. Shall we start a quick revision?`
                              : "Take a short book-based quiz or open a textbook chapter so Zuno can personalize practice suggestions from your real activity."}
                          </p>
                          <Link
                            href="/dashboard/practice"
                            className="rounded-xl bg-[#52C072] px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-[#389A56]"
                          >
                            Start Quiz →
                          </Link>
                        </div>
                      )}

                      {funzoneRecs.length > 0 ? (
                        <div className="space-y-2 border-t border-[#5B44C6]/15 pt-2.5">
                          <p className="text-[11px] font-extrabold uppercase tracking-wider text-[#2547C7]">
                            {language === "urdu" ? "زونو فن زون تجاویز" : "Zuno FunZone Picks"}
                          </p>
                          {funzoneRecs.map((fz) => (
                            <div
                              key={fz.id}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white p-3 shadow-2xs"
                            >
                              <div className="min-w-0 flex-1">
                                <p className="text-xs font-extrabold text-brand-ink">
                                  {language === "urdu" ? fz.title_ur : fz.title_en}
                                </p>
                                <p className="text-[11px] text-brand-muted">
                                  {language === "urdu" ? fz.reason_ur : fz.reason_en}
                                </p>
                              </div>
                              <Link
                                href={`/dashboard/funzone/${fz.activity_slug}${
                                  fz.resume_session_id ? `?session=${fz.resume_session_id}` : ""
                                }`}
                                className="rounded-xl bg-[#2547C7] px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-[#1C38A3]"
                              >
                                {language === "urdu" ? fz.cta_ur : fz.cta_en} →
                              </Link>
                            </div>
                          ))}
                        </div>
                      ) : null}
                    </div>

                    <div className="space-y-2.5 text-left">
                      <p className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wider text-purple-700">
                        <Sparkles className="h-3.5 w-3.5 text-pink-500" />
                        Suggested Questions
                      </p>
                      <div className="grid gap-2.5 sm:grid-cols-2">
                        {context.suggested_questions.map((prompt, idx) => {
                          const accents = [
                            "border-l-4 border-l-pink-500 hover:bg-pink-50/70",
                            "border-l-4 border-l-sky-500 hover:bg-sky-50/70",
                            "border-l-4 border-l-emerald-500 hover:bg-emerald-50/70",
                            "border-l-4 border-l-amber-500 hover:bg-amber-50/70",
                          ];
                          return (
                            <button
                              key={prompt}
                              type="button"
                              onClick={() => void handleSend(prompt)}
                              className={`rounded-2xl border border-purple-100 bg-white p-3.5 text-left text-xs font-bold text-slate-800 shadow-sm transition-all hover:-translate-y-0.5 ${accents[idx % accents.length]}`}
                            >
                              {prompt}
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    {chapterId ? (
                      <Button
                        variant="green"
                        size="sm"
                        disabled={sending}
                        onClick={() =>
                          void handleSend(
                            "Summarize the key headings, definitions, and formulas of this chapter.",
                            "chapter_summary"
                          )
                        }
                      >
                        Summarize Selected Chapter
                      </Button>
                    ) : null}
                  </div>
                ) : (
                  activeConv.messages.map((msg) => (
                    <ChatMessage
                      key={msg.id}
                      message={msg}
                      onSelectFollowUp={(q) => void handleSend(q)}
                      onSubmitFeedback={handleFeedback}
                      onSpeakingChange={setIsSpeaking}
                    />
                  ))
                )}

                {sending ? (
                  <div className="flex items-center gap-2 rounded-2xl border border-brand-blue/20 bg-white px-4 py-3 text-xs font-bold text-brand-blue shadow-sm">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Searching your published Punjab syllabus &amp; preparing grounded explanation...
                  </div>
                ) : null}
                <div ref={chatEndRef} />
              </CardContent>

              {/* Composer */}
              <div className="border-t border-brand-cream-dark bg-white p-4">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void handleSend();
                  }}
                  className="flex flex-col gap-2 sm:flex-row"
                >
                  <textarea
                    rows={2}
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        void handleSend();
                      }
                    }}
                    placeholder={
                      language === "urdu"
                        ? "اپنا سوال یہاں لکھیں یا مائیک بٹن دبائیں..."
                        : language === "roman_urdu"
                          ? "Koi bhi sawal poochein — book ka ya general (ya Mic dabakar bolein)..."
                          : "Ask anything — textbook concepts, math equations, coding, or press Mic to speak..."
                    }
                    className="flex-1 resize-none rounded-2xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm text-brand-ink focus:border-brand-blue focus:bg-white focus:outline-none"
                  />
                  <div className="flex items-center gap-2 sm:self-end">
                    <Button
                      type="button"
                      variant={isListening ? "coral" : "outline"}
                      size="lg"
                      onClick={() => {
                        if (isListening) {
                          stopListeningRef.current?.();
                          setIsListening(false);
                          return;
                        }
                        setError(null);
                        setIsListening(true);
                        stopListeningRef.current = startVoiceInput({
                          language,
                          onTranscript: (spoken) => {
                            setInputText((prev) => (prev ? `${prev} ${spoken}` : spoken));
                          },
                          onEnd: () => setIsListening(false),
                          onError: (msg) => setError(msg),
                        });
                      }}
                      aria-label={isListening ? "Stop voice input" : "Speak your question"}
                      title={isListening ? "Stop listening" : "Speak your question"}
                      className={isListening ? "animate-pulse" : "border-indigo-200 text-indigo-700 hover:bg-indigo-50"}
                    >
                      {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                      {isListening ? "Listening..." : "Voice"}
                    </Button>
                    <Button
                      type="submit"
                      variant="primary"
                      size="lg"
                      disabled={sending || inputText.trim().length < 2}
                      className="bg-gradient-to-r from-blue-600 to-indigo-600 shadow-sm hover:from-blue-700 hover:to-indigo-700"
                    >
                      <Send className="h-4 w-4" />
                      {sending ? "Thinking..." : "Ask Tutor"}
                    </Button>
                  </div>
                </form>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-brand-muted">
                  <span>
                    Answers both Punjab textbook topics AND general questions — with Voice Input &amp; Auto-Read!
                  </span>
                  <Badge variant="outline" className="px-2 py-0.5 text-[10px]">
                    {language.replace("_", " ")} • {tutorMode.replace("_", " ")}
                  </Badge>
                </div>
              </div>
            </Card>
          </div>
        </div>
      )}
    </StudentShell>
  );
}
