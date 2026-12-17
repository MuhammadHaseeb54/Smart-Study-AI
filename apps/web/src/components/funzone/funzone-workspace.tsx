"use client";

import type {
  DailyChallengeSummary,
  FunActivityAttemptActive,
  FunActivityHistoryItem,
  FunActivitySubmitResult,
  FunActivitySummaryItem,
  StudyMedium,
  Subject,
} from "@smartstudy/shared-types";
import {
  Award,
  BookOpen,
  Brain,
  Calculator,
  CheckCircle2,
  Clock,
  FlaskConical,
  Gamepad2,
  HelpCircle,
  Image as ImageIcon,
  Layers,
  Play,
  Puzzle,
  Sparkles,
  Star,
  Type,
  XCircle,
  Zap,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

type FunZoneMode =
  | "brain_blast"
  | "memory_match"
  | "word_explorer"
  | "science_explorer"
  | "math_puzzle"
  | "quick_quiz"
  | "picture_learning";

function EducationalDiagram({ diagramId }: { diagramId: string }) {
  if (diagramId === "right_triangle") {
    return (
      <div className="mx-auto flex max-w-md flex-col items-center rounded-2xl border border-brand-blue/20 bg-[#F8F8FD] p-4">
        <svg viewBox="0 0 260 150" className="h-36 w-full" role="img" aria-label="Right angled triangle diagram">
          <polygon points="45,125 215,125 45,25" fill="#EEEBFF" stroke="#5B44C6" strokeWidth="3" />
          <rect x="45" y="107" width="18" height="18" fill="none" stroke="#E255EA" strokeWidth="2.5" />
          <text x="20" y="80" fontSize="13" fontWeight="700" fill="#1F1D36">a</text>
          <text x="125" y="143" fontSize="13" fontWeight="700" fill="#1F1D36">b (Base)</text>
          <text x="138" y="68" fontSize="13" fontWeight="800" fill="#5B44C6">c = ?</text>
          <text x="68" y="118" fontSize="11" fontWeight="700" fill="#C438CC">90°</text>
        </svg>
        <p className="text-[11px] font-bold text-brand-muted">Pythagoras Theorem: c² = a² + b²</p>
      </div>
    );
  }
  if (diagramId === "ohms_circuit") {
    return (
      <div className="mx-auto flex max-w-md flex-col items-center rounded-2xl border border-brand-yellow/40 bg-[#FFF6EA] p-4">
        <svg viewBox="0 0 280 140" className="h-36 w-full" role="img" aria-label="Ohm's Law electric circuit diagram">
          <rect x="40" y="30" width="200" height="80" rx="10" fill="none" stroke="#5B44C6" strokeWidth="3" />
          <rect x="105" y="18" width="70" height="24" rx="6" fill="#52C072" />
          <text x="140" y="34" textAnchor="middle" fontSize="11" fontWeight="800" fill="#FFFFFF">R = 5 Ω</text>
          <rect x="105" y="98" width="70" height="24" rx="6" fill="#FBB03B" />
          <text x="140" y="114" textAnchor="middle" fontSize="11" fontWeight="800" fill="#1F1D36">V = 10 V</text>
          <text x="250" y="74" fontSize="12" fontWeight="800" fill="#E255EA">I = ?</text>
        </svg>
        <p className="text-[11px] font-bold text-brand-muted">Ohm&apos;s Law: V = I × R</p>
      </div>
    );
  }
  return (
    <div className="mx-auto flex max-w-md flex-col items-center rounded-2xl border border-brand-green/35 bg-[#EBF9EF] p-4">
      <svg viewBox="0 0 280 140" className="h-36 w-full" role="img" aria-label="Leaf photosynthesis diagram">
        <circle cx="42" cy="34" r="18" fill="#FBB03B" />
        <text x="42" y="38" textAnchor="middle" fontSize="10" fontWeight="800" fill="#1F1D36">Sun</text>
        <ellipse cx="155" cy="76" rx="68" ry="34" fill="#52C072" stroke="#389A56" strokeWidth="3" />
        <line x1="92" y1="76" x2="215" y2="76" stroke="#EBF9EF" strokeWidth="2" />
        <text x="155" y="72" textAnchor="middle" fontSize="11" fontWeight="800" fill="#FFFFFF">Chlorophyll</text>
        <text x="155" y="88" textAnchor="middle" fontSize="10" fontWeight="700" fill="#EBF9EF">Glucose + O₂</text>
        <text x="22" y="112" fontSize="11" fontWeight="800" fill="#5B44C6">H₂O + ? →</text>
      </svg>
      <p className="text-[11px] font-bold text-brand-muted">Photosynthesis: 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂</p>
    </div>
  );
}

const FUNZONE_CARDS: Array<{
  id: FunZoneMode | "flashcard_arena";
  titleEn: string;
  titleUr: string;
  descEn: string;
  descUr: string;
  est: string;
  diffEn: string;
  diffUr: string;
  icon: typeof Brain;
  cardBg: string;
  iconBg: string;
  btnBg: string;
  href?: string;
}> = [
  {
    id: "brain_blast",
    titleEn: "Brain Blast",
    titleUr: "برین بلاسٹ (Brain Blast)",
    descEn: "Fast-paced syllabus sprint mixing Math & Science concepts.",
    descUr: "ریاضی اور سائنس کے تیز رفتار نصابی سوالات حل کریں۔",
    est: "4 min",
    diffEn: "Medium",
    diffUr: "درمیانہ",
    icon: Zap,
    cardBg: "bg-[#EEEBFF] border-[#5B44C6]/25",
    iconBg: "bg-[#5B44C6] text-white",
    btnBg: "bg-[#5B44C6] hover:bg-[#4632A8]",
  },
  {
    id: "memory_match",
    titleEn: "Memory Match",
    titleUr: "میموری میچ (کلیے اور تعریفیں)",
    descEn: "Match formulas, laws, chemical compounds & definitions.",
    descUr: "طبیعیات کے کلیے، کیمیائی فارمولے اور تعریفیں ملائیں۔",
    est: "3 min",
    diffEn: "Easy",
    diffUr: "آسان",
    icon: Puzzle,
    cardBg: "bg-[#EBF9EF] border-[#52C072]/35",
    iconBg: "bg-[#52C072] text-white",
    btnBg: "bg-[#52C072] hover:bg-[#389A56]",
  },
  {
    id: "word_explorer",
    titleEn: "Word Explorer",
    titleUr: "ورڈ ایکسپلورر (سائنسی اصطلاحات)",
    descEn: "Master key scientific vocabulary & textbook terminology.",
    descUr: "اہم سائنسی اصطلاحات اور تعریفوں کی دلچسپ مشق کریں۔",
    est: "3 min",
    diffEn: "Easy",
    diffUr: "آسان",
    icon: Type,
    cardBg: "bg-[#FFF6EA] border-[#FBB03B]/45",
    iconBg: "bg-[#FBB03B] text-brand-ink",
    btnBg: "bg-[#F3961C] hover:bg-[#D98212]",
  },
  {
    id: "science_explorer",
    titleEn: "Science Explorer",
    titleUr: "سائنس ایکسپلورر",
    descEn: "Physics, Chemistry & Biology concept & numerical challenges.",
    descUr: "فزکس، کیمسٹری اور بیالوجی کے اہم تصورات پر عبور حاصل کریں۔",
    est: "5 min",
    diffEn: "Medium",
    diffUr: "درمیانہ",
    icon: FlaskConical,
    cardBg: "bg-[#FCEBFF] border-[#E255EA]/30",
    iconBg: "bg-[#E255EA] text-white",
    btnBg: "bg-[#D946EF] hover:bg-[#C438CC]",
  },
  {
    id: "math_puzzle",
    titleEn: "Math Puzzle Zone",
    titleUr: "ریاضی پزل زون (Math Challenge)",
    descEn: "Class 9 & 10 algebra, quadratic equations, matrices & geometry.",
    descUr: "دو درجی مساوات، قالب اور فیثاغورث کے سوالات مرحلہ وار حل کے ساتھ۔",
    est: "5 min",
    diffEn: "Adaptive",
    diffUr: "درجہ بندی",
    icon: Calculator,
    cardBg: "bg-[#EEEBFF] border-[#5B44C6]/25",
    iconBg: "bg-[#5B44C6] text-white",
    btnBg: "bg-[#5B44C6] hover:bg-[#4632A8]",
  },
  {
    id: "flashcard_arena",
    titleEn: "Flashcard Arena",
    titleUr: "فلیش کارڈ ایرینا",
    descEn: "Flip interactive definitions, formulas & chapter key concepts.",
    descUr: "اہم تعریفیں، کلیے اور ابواب کے نکات فلیش کارڈز سے دہرائیں۔",
    est: "4 min",
    diffEn: "Self-Paced",
    diffUr: "اپنی رفتار سے",
    icon: Layers,
    cardBg: "bg-[#EBF9EF] border-[#52C072]/35",
    iconBg: "bg-[#52C072] text-white",
    btnBg: "bg-[#52C072] hover:bg-[#389A56]",
    href: "/dashboard/flashcards",
  },
  {
    id: "quick_quiz",
    titleEn: "Quick Textbook Quiz",
    titleUr: "فوری نصابی کوئز",
    descEn: "Short verified MCQs from your enrolled Punjab Board subjects.",
    descUr: "آپ کے منتخب مضامین سے تصدیق شدہ مختصر کثیر الانتخابی سوالات۔",
    est: "4 min",
    diffEn: "Syllabus",
    diffUr: "نصابی",
    icon: BookOpen,
    cardBg: "bg-[#FFF6EA] border-[#FBB03B]/45",
    iconBg: "bg-[#FBB03B] text-brand-ink",
    btnBg: "bg-[#F3961C] hover:bg-[#D98212]",
  },
  {
    id: "picture_learning",
    titleEn: "Picture-Based Learning",
    titleUr: "تصویری تعلیم (ڈایاگرام)",
    descEn: "Study real geometric & science diagrams and answer questions.",
    descUr: "سائنسی اور ریاضیاتی ڈایاگرام دیکھ کر درست جواب منتخب کریں۔",
    est: "4 min",
    diffEn: "Visual",
    diffUr: "بصری",
    icon: ImageIcon,
    cardBg: "bg-[#FCEBFF] border-[#E255EA]/30",
    iconBg: "bg-[#E255EA] text-white",
    btnBg: "bg-[#D946EF] hover:bg-[#C438CC]",
  },
];

export function FunZoneWorkspace({ initialMode }: { initialMode?: "math_challenge" | "funzone" }) {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [studentMedium, setStudentMedium] = useState<StudyMedium>("english");
  const [activityLanguage, setActivityLanguage] = useState<"english" | "urdu">("english");
  const hasInitializedLangRef = useRef(false);
  const [selectedSubject, setSelectedSubject] = useState("");
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard">("medium");
  const [daily, setDaily] = useState<DailyChallengeSummary | null>(null);
  const [activities, setActivities] = useState<FunActivitySummaryItem[]>([]);
  const [history, setHistory] = useState<FunActivityHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [startingMode, setStartingMode] = useState<string | null>(null);

  const [activeAttempt, setActiveAttempt] = useState<FunActivityAttemptActive | null>(null);
  const [answers, setAnswers] = useState<Record<string, string | Record<string, string>>>({});
  const [revealedHints, setRevealedHints] = useState<Record<string, boolean>>({});
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<FunActivitySubmitResult | null>(null);

  const isUrduMedium = activityLanguage === "urdu";

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [profRes, dc, acts, hist] = await Promise.all([
        apiClient.get<{ subjects: Subject[]; medium?: StudyMedium }>("/students/profile"),
        gamificationApi.getDailyChallenge(),
        gamificationApi.listActivities(),
        gamificationApi.getActivityHistory(20),
      ]);
      const subs = profRes.data.subjects || [];
      setSubjects(subs);
      if (profRes.data.medium) {
        setStudentMedium(profRes.data.medium);
        if (!hasInitializedLangRef.current) {
          hasInitializedLangRef.current = true;
          setActivityLanguage(profRes.data.medium === "urdu" ? "urdu" : "english");
        }
      }
      if (subs[0]) setSelectedSubject((p) => p || subs[0].id);
      setDaily(dc);
      setActivities(acts);
      setHistory(hist);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load FunZone right now."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const beginAttempt = (att: FunActivityAttemptActive) => {
    setActiveAttempt(att);
    setAnswers({});
    setRevealedHints({});
    setResult(null);
    setError(null);
  };

  const handleStartDaily = async () => {
    setStartingMode("daily");
    setError(null);
    try {
      const att = await gamificationApi.startDailyChallenge();
      beginAttempt(att);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start today's Daily Challenge."));
    } finally {
      setStartingMode(null);
    }
  };

  const handleStartFunZone = async (mode: FunZoneMode) => {
    setStartingMode(mode);
    setError(null);
    try {
      const att = await gamificationApi.startFunZoneActivity({
        mode,
        subject_id: mode === "quick_quiz" ? selectedSubject || null : null,
        difficulty,
        language: activityLanguage,
      });
      beginAttempt(att);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start this FunZone activity."));
    } finally {
      setStartingMode(null);
    }
  };

  const handleStartPublished = async (activityId: string) => {
    setStartingMode(activityId);
    setError(null);
    try {
      const att = await gamificationApi.startActivity(activityId);
      beginAttempt(att);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start published activity."));
    } finally {
      setStartingMode(null);
    }
  };

  const handleSubmitAttempt = async () => {
    if (!activeAttempt) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await gamificationApi.submitActivity(
        activeAttempt.activity_id || activeAttempt.attempt_id,
        {
          attempt_id: activeAttempt.attempt_id,
          answers: activeAttempt.items.map((it) => ({
            item_id: it.item_id,
            answer: answers[it.item_id] ?? null,
          })),
        }
      );
      setResult(res);
      setActiveAttempt(null);
      await loadWorkspace();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to submit activity."));
    } finally {
      setSubmitting(false);
    }
  };

  const activeIsUrdu = activeAttempt?.language === "urdu" || isUrduMedium;
  const answeredCount = activeAttempt
    ? activeAttempt.items.filter((it) => {
        const val = answers[it.item_id];
        if (!val) return false;
        if (typeof val === "string") return val.trim().length > 0;
        return Object.keys(val).length > 0;
      }).length
    : 0;

  return (
    <StudentShell>
      <div className="space-y-6">
        {/* Vibrant Zuno FunZone Hero */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#5B44C6] via-[#6D52E5] to-[#E255EA] p-6 text-white shadow-soft">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <StudyMascot mood="cheering" size="md" compact />
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/20 px-3 py-0.5 text-[11px] font-extrabold">
                    <Gamepad2 className="h-3.5 w-3.5" />
                    {initialMode === "math_challenge" ? "Math Challenge & FunZone" : "SmartStudy FunZone"}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-[#FBB03B] px-3 py-0.5 text-[11px] font-extrabold text-brand-ink">
                    {isUrduMedium ? "اردو موڈ (Urdu Mode)" : "English Mode"}
                  </span>
                </div>
                <h1 className="mt-1.5 font-heading text-2xl font-extrabold tracking-tight sm:text-3xl">
                  {isUrduMedium ? "فن زون — کھیلیں اور سیکھیں!" : "FunZone — Play Smart, Learn More!"}
                </h1>
                <p
                  dir={isUrduMedium ? "rtl" : "ltr"}
                  className={`mt-1 text-sm text-white/90 ${isUrduMedium ? "urdu-text text-right" : ""}`}
                >
                  {isUrduMedium
                    ? "زونو کے ساتھ روزانہ چیلنج، ریاضی پزل، میموری میچ اور تصویری سوالات اردو میں حل کریں اور پوائنٹس جیتیں!"
                    : "Challenge yourself with Brain Blast, Memory Match, Math Puzzles, Science Explorer, Picture Learning & Daily Challenges!"}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {/* English / Urdu Mode Toggle */}
              <div
                className="inline-flex rounded-xl border border-white/30 bg-white/15 p-1 backdrop-blur"
                role="group"
                aria-label="Math Challenge Language Mode"
              >
                <button
                  type="button"
                  onClick={() => setActivityLanguage("english")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-extrabold transition ${
                    activityLanguage === "english"
                      ? "bg-[#FBB03B] text-brand-ink shadow-xs"
                      : "text-white hover:bg-white/15"
                  }`}
                >
                  English
                </button>
                <button
                  type="button"
                  onClick={() => setActivityLanguage("urdu")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-extrabold transition ${
                    activityLanguage === "urdu"
                      ? "bg-[#FBB03B] text-brand-ink shadow-xs"
                      : "text-white hover:bg-white/15"
                  }`}
                >
                  اردو (Urdu)
                </button>
              </div>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as "easy" | "medium" | "hard")}
                aria-label="Select difficulty"
                className="h-10 rounded-xl border border-white/30 bg-white/15 px-3 text-xs font-extrabold text-white backdrop-blur focus:outline-none"
              >
                <option value="easy" className="text-brand-ink">Easy</option>
                <option value="medium" className="text-brand-ink">Medium</option>
                <option value="hard" className="text-brand-ink">Hard</option>
              </select>
              <Button variant="green" size="sm" className="h-10 rounded-xl bg-[#52C072] font-extrabold hover:bg-[#389A56]" asChild>
                <Link href="/dashboard/flashcards">Flashcards →</Link>
              </Button>
            </div>
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {/* Post-Submission Celebration & Detailed Explanations */}
        {result ? (
          <Card
            className={
              result.score_percentage >= 70
                ? "border-[#52C072] bg-[#EBF9EF]/60 shadow-card"
                : "border-[#FBB03B] bg-[#FFF6EA]/70 shadow-card"
            }
          >
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <StudyMascot
                    mood={result.score_percentage >= 70 ? "cheering" : "encouraging"}
                    size="sm"
                    compact
                  />
                  <div>
                    <CardTitle className="text-lg">{result.title} — Completed!</CardTitle>
                    <p
                      dir={isUrduMedium ? "rtl" : "ltr"}
                      className={`text-xs font-semibold text-brand-muted ${isUrduMedium ? "urdu-text text-right" : ""}`}
                    >
                      {result.score_percentage >= 70
                        ? isUrduMedium
                          ? "شاباش! زونو آپ کی کارکردگی پر بہت خوش ہے!"
                          : "Great job! Zuno is cheering for your streak and mastery!"
                        : isUrduMedium
                          ? "بہت اچھی کوشش! نیچے دی گئی وضاحتیں پڑھ کر مزید بہتر بنائیں۔"
                          : "Great effort! Reviewing the explanations below turns mistakes into board marks."}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="green">
                    {result.correct_items}/{result.total_items} ({result.score_percentage}%)
                  </Badge>
                  <Badge variant="yellow">
                    <Star className="h-3 w-3" /> +{result.points_awarded} pts
                  </Badge>
                  <Badge variant="blue">Streak: {result.streak.current_streak}d</Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {result.feedback.map((fb, idx) => (
                <div
                  key={fb.item_id}
                  className={`rounded-2xl border p-3.5 text-sm ${
                    fb.is_correct
                      ? "border-[#52C072]/40 bg-white"
                      : "border-[#E255EA]/35 bg-white"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p
                      dir={isUrduMedium ? "rtl" : "ltr"}
                      className={`font-bold text-brand-ink ${isUrduMedium ? "urdu-text text-right flex-1" : ""}`}
                    >
                      {idx + 1}. {fb.prompt}
                    </p>
                    {fb.is_correct ? (
                      <CheckCircle2 className="h-5 w-5 shrink-0 text-[#52C072]" />
                    ) : (
                      <XCircle className="h-5 w-5 shrink-0 text-[#E255EA]" />
                    )}
                  </div>
                  {fb.explanation ? (
                    <p
                      dir={isUrduMedium ? "rtl" : "ltr"}
                      className={`mt-1.5 rounded-xl bg-brand-cream/80 px-3 py-2 text-xs text-brand-ink/85 ${isUrduMedium ? "urdu-text text-right" : ""}`}
                    >
                      {fb.explanation}
                    </p>
                  ) : null}
                </div>
              ))}
              <Button variant="primary" size="sm" onClick={() => setResult(null)}>
                Play Another FunZone Activity
              </Button>
            </CardContent>
          </Card>
        ) : null}

        {/* Active Interactive Activity Player */}
        {activeAttempt ? (
          <Card className="border-2 border-[#5B44C6]/30 bg-white shadow-soft">
            <CardHeader className="border-b border-brand-cream-dark">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Sparkles className="h-5 w-5 text-[#5B44C6]" />
                    {activeAttempt.title}
                  </CardTitle>
                  <p className="mt-0.5 text-xs font-semibold text-brand-muted">
                    {activeAttempt.subject_name} • {activeAttempt.difficulty} • {answeredCount}/
                    {activeAttempt.total_items} answered
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="blue">
                    {activeIsUrdu ? "اردو" : activeAttempt.language ?? "English"}
                  </Badge>
                  <Button variant="outline" size="sm" onClick={() => setActiveAttempt(null)}>
                    Exit
                  </Button>
                </div>
              </div>
              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-brand-cream">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#5B44C6] to-[#52C072] transition-all"
                  style={{
                    width: `${Math.round((answeredCount / Math.max(1, activeAttempt.total_items)) * 100)}%`,
                  }}
                />
              </div>
            </CardHeader>

            <CardContent className="space-y-5 p-5">
              {activeAttempt.items.map((item, idx) => (
                <div
                  key={item.item_id}
                  className="space-y-3 rounded-2xl border border-brand-cream-dark bg-[#F9F9FD] p-4"
                >
                  {item.diagram_id ? <EducationalDiagram diagramId={item.diagram_id} /> : null}

                  <div className="flex items-start justify-between gap-2">
                    <p
                      dir={activeIsUrdu ? "rtl" : "ltr"}
                      className={`text-sm font-extrabold text-brand-ink ${activeIsUrdu ? "urdu-text flex-1 text-right text-base" : ""}`}
                    >
                      {idx + 1}. {item.prompt}
                    </p>
                    {item.hint ? (
                      <button
                        type="button"
                        onClick={() =>
                          setRevealedHints((prev) => ({
                            ...prev,
                            [item.item_id]: !prev[item.item_id],
                          }))
                        }
                        className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#FFF6EA] px-2.5 py-1 text-[11px] font-extrabold text-[#C97A10]"
                      >
                        <HelpCircle className="h-3.5 w-3.5" />
                        Hint
                      </button>
                    ) : null}
                  </div>

                  {item.hint && revealedHints[item.item_id] ? (
                    <p
                      dir={activeIsUrdu ? "rtl" : "ltr"}
                      className={`rounded-xl border border-[#FBB03B]/40 bg-[#FFF6EA] px-3 py-2 text-xs font-semibold text-[#C97A10] ${activeIsUrdu ? "urdu-text text-right" : ""}`}
                    >
                      💡 {item.hint}
                    </p>
                  ) : null}

                  {item.item_type === "match_pair" && item.left_terms?.length ? (
                    <div className="space-y-2.5">
                      {item.left_terms.map((leftTerm) => {
                        const pairMap =
                          typeof answers[item.item_id] === "object" &&
                          answers[item.item_id] !== null
                            ? (answers[item.item_id] as Record<string, string>)
                            : {};
                        return (
                          <div
                            key={leftTerm}
                            className="grid items-center gap-2 rounded-xl bg-white p-2.5 sm:grid-cols-2"
                          >
                            <span
                              dir={activeIsUrdu ? "rtl" : "ltr"}
                              className={`text-xs font-extrabold text-brand-ink ${activeIsUrdu ? "urdu-text text-right" : ""}`}
                            >
                              {leftTerm}
                            </span>
                            <select
                              value={pairMap[leftTerm] ?? ""}
                              onChange={(e) =>
                                setAnswers((prev) => ({
                                  ...prev,
                                  [item.item_id]: {
                                    ...pairMap,
                                    [leftTerm]: e.target.value,
                                  },
                                }))
                              }
                              className="h-10 rounded-xl border border-brand-cream-dark bg-[#F7F7FC] px-3 text-xs font-bold text-brand-ink"
                            >
                              <option value="">
                                {activeIsUrdu ? "درست جواب منتخب کریں..." : "Select match..."}
                              </option>
                              {(item.right_terms ?? []).map((rt) => (
                                <option key={rt} value={rt}>
                                  {rt}
                                </option>
                              ))}
                            </select>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="grid gap-2 sm:grid-cols-2">
                      {(item.options ?? []).map((opt) => {
                        const selected = answers[item.item_id] === opt;
                        return (
                          <button
                            key={opt}
                            type="button"
                            onClick={() =>
                              setAnswers((prev) => ({ ...prev, [item.item_id]: opt }))
                            }
                            dir={activeIsUrdu ? "rtl" : "ltr"}
                            className={`rounded-2xl border-2 px-4 py-3 text-left text-xs font-extrabold transition ${
                              activeIsUrdu ? "urdu-text text-right text-sm" : ""
                            } ${
                              selected
                                ? "border-[#5B44C6] bg-[#5B44C6] text-white shadow-sm"
                                : "border-brand-cream-dark bg-white text-brand-ink hover:border-[#5B44C6]/45"
                            }`}
                          >
                            {opt}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              ))}

              <Button
                variant="green"
                size="lg"
                className="w-full rounded-2xl bg-[#52C072] font-extrabold text-white hover:bg-[#389A56]"
                disabled={submitting}
                onClick={() => void handleSubmitAttempt()}
              >
                {submitting
                  ? activeIsUrdu
                    ? "جوابات چیک ہو رہے ہیں..."
                    : "Checking Answers..."
                  : activeIsUrdu
                    ? "جوابات جمع کروائیں اور پوائنٹس حاصل کریں"
                    : "Submit & Claim Points"}
              </Button>
            </CardContent>
          </Card>
        ) : loading ? (
          <div className="flex justify-center py-16">
            <Spinner label="Loading FunZone..." />
          </div>
        ) : (
          <>
            {/* Daily Challenge Feature Card (Medium-Adapted!) */}
            {daily ? (
              <Card className="overflow-hidden border-2 border-[#FBB03B]/55 bg-gradient-to-r from-[#FFF6EA] via-white to-[#EEEBFF] shadow-card">
                <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-start gap-3.5">
                    <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#FBB03B] text-white shadow-sm">
                      <Award className="h-6 w-6" />
                    </span>
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="yellow">+{daily.reward_points} Bonus Points</Badge>
                        <Badge variant="blue">{daily.question_count} Questions</Badge>
                        {daily.completed_today ? <Badge variant="green">Completed Today ✓</Badge> : null}
                      </div>
                      <h2
                        dir={isUrduMedium ? "rtl" : "ltr"}
                        className={`font-heading text-lg font-extrabold text-brand-ink ${isUrduMedium ? "urdu-text text-right" : ""}`}
                      >
                        {daily.title}
                      </h2>
                      <p
                        dir={isUrduMedium ? "rtl" : "ltr"}
                        className={`text-xs font-semibold text-brand-muted ${isUrduMedium ? "urdu-text text-right" : ""}`}
                      >
                        {daily.message || daily.description}
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="primary"
                    size="md"
                    disabled={!daily.available || startingMode !== null}
                    onClick={() => void handleStartDaily()}
                    className="shrink-0 rounded-2xl bg-[#5B44C6] font-extrabold hover:bg-[#4632A8]"
                  >
                    <Play className="h-4 w-4" />
                    {startingMode === "daily"
                      ? "Starting..."
                      : isUrduMedium
                        ? "چیلنج شروع کریں"
                        : "Start Daily Challenge"}
                  </Button>
                </CardContent>
              </Card>
            ) : null}

            {/* 8 Interactive FunZone Activity Cards */}
            <section className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 font-heading text-lg font-extrabold text-brand-ink">
                  <Brain className="h-5 w-5 text-[#5B44C6]" />
                  {isUrduMedium ? "فن زون سرگرمیاں (8 گیمز)" : "FunZone Interactive Activities"}
                </h2>
                {subjects.length > 0 ? (
                  <select
                    value={selectedSubject}
                    onChange={(e) => setSelectedSubject(e.target.value)}
                    aria-label="Filter Quick Quiz subject"
                    className="h-9 rounded-xl border border-brand-cream-dark bg-white px-3 text-xs font-bold text-brand-ink"
                  >
                    <option value="">All Enrolled Subjects</option>
                    {subjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                ) : null}
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {FUNZONE_CARDS.map((card) => {
                  const Icon = card.icon;
                  const title = isUrduMedium ? card.titleUr : card.titleEn;
                  const desc = isUrduMedium ? card.descUr : card.descEn;
                  const diff = isUrduMedium ? card.diffUr : card.diffEn;
                  return (
                    <div
                      key={card.id}
                      className={`flex flex-col justify-between rounded-3xl border-2 p-5 shadow-card transition hover:-translate-y-1 ${card.cardBg}`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`flex h-11 w-11 items-center justify-center rounded-2xl shadow-xs ${card.iconBg}`}
                          >
                            <Icon className="h-5 w-5" />
                          </span>
                          <div className="flex items-center gap-1.5 text-[10px] font-extrabold text-brand-muted">
                            <span className="rounded-full bg-white px-2.5 py-0.5 text-brand-ink shadow-xs">
                              {diff}
                            </span>
                            <span className="inline-flex items-center gap-0.5 rounded-full bg-white/80 px-2 py-0.5">
                              <Clock className="h-3 w-3" /> {card.est}
                            </span>
                          </div>
                        </div>

                        <h3
                          dir={isUrduMedium ? "rtl" : "ltr"}
                          className={`mt-3.5 font-heading text-base font-extrabold text-brand-ink ${isUrduMedium ? "urdu-text text-right" : ""}`}
                        >
                          {title}
                        </h3>
                        <p
                          dir={isUrduMedium ? "rtl" : "ltr"}
                          className={`mt-1 text-xs leading-relaxed text-brand-ink/80 ${isUrduMedium ? "urdu-text text-right" : ""}`}
                        >
                          {desc}
                        </p>
                      </div>

                      {card.href ? (
                        <Link
                          href={card.href}
                          className={`mt-4 inline-flex h-10 w-full items-center justify-center gap-1.5 rounded-2xl text-xs font-extrabold text-white shadow-xs transition ${card.btnBg}`}
                        >
                          <Play className="h-3.5 w-3.5" />
                          {isUrduMedium ? "شروع کریں" : "Open Arena"}
                        </Link>
                      ) : (
                        <button
                          type="button"
                          disabled={startingMode !== null}
                          onClick={() => void handleStartFunZone(card.id as FunZoneMode)}
                          className={`mt-4 inline-flex h-10 w-full items-center justify-center gap-1.5 rounded-2xl text-xs font-extrabold text-white shadow-xs transition disabled:opacity-60 ${card.btnBg}`}
                        >
                          <Play className="h-3.5 w-3.5" />
                          {startingMode === card.id
                            ? "Loading..."
                            : isUrduMedium
                              ? "شروع کریں"
                              : "Start"}
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Admin-Published Syllabus Activities (if any) */}
            {activities.length > 0 ? (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Published Syllabus Activities</CardTitle>
                </CardHeader>
                <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {activities.map((act) => (
                    <div
                      key={act.id}
                      className="flex flex-col justify-between rounded-2xl border border-brand-cream-dark bg-[#F9F9FD] p-4"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant="blue">{act.subject_name}</Badge>
                          <Badge variant={act.completed_by_student ? "green" : "cream"}>
                            {act.completed_by_student ? "Done ✓" : act.difficulty}
                          </Badge>
                        </div>
                        <p className="mt-2 font-bold text-brand-ink">{act.title}</p>
                        <p className="mt-0.5 text-xs text-brand-muted">
                          {act.question_count} items • ~{act.estimated_minutes} min
                        </p>
                      </div>
                      <Button
                        size="sm"
                        className="mt-3 w-full"
                        disabled={startingMode !== null}
                        onClick={() => void handleStartPublished(act.id)}
                      >
                        Start Activity
                      </Button>
                    </div>
                  ))}
                </CardContent>
              </Card>
            ) : null}

            {/* Real Activity History */}
            {history.length > 0 ? (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Recent FunZone Attempts</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {history.slice(0, 6).map((h) => (
                    <div
                      key={h.attempt_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-brand-cream/70 px-4 py-2.5 text-xs"
                    >
                      <div>
                        <p className="font-extrabold text-brand-ink">{h.title}</p>
                        <p className="text-brand-muted">
                          {h.subject_name} • {h.correct_items}/{h.total_items} correct
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="green">{h.score_percentage}%</Badge>
                        <Badge variant="yellow">+{h.points_awarded} pts</Badge>
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            ) : null}
          </>
        )}
      </div>
    </StudentShell>
  );
}
