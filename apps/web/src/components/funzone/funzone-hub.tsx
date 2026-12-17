"use client";

import { motion } from "framer-motion";
import {
  Award,
  CheckCircle2,
  Clock,
  Coins,
  Flame,
  Gamepad2,
  History,
  Play,
  Sparkles,
  Star,
  Trophy,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import {
  formatSeconds,
  getFunZoneUiStrings,
} from "@/components/funzone/funzone-i18n";
import { FunZoneCardIllustration } from "@/components/funzone/funzone-illustrations";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import {
  funzoneApi,
  type FunZoneActivityCard,
  type FunZoneCategory,
  type FunZoneDashboardData,
  type FunZoneHistoryPage,
  type FunZoneInterfaceLanguage,
  type FunZoneSlug,
} from "@/lib/funzone-api";

const CARD_THEME_BY_SLUG: Record<
  FunZoneSlug,
  {
    outerBg: string;
    subtitleColor: string;
    shortEn: string;
    shortUr: string;
  }
> = {
  memory_match: {
    outerBg: "bg-[#FFE6E1] border-[#F8C6BC] hover:border-[#E65B45]",
    subtitleColor: "text-[#B84C3B]",
    shortEn: "Train your brain!",
    shortUr: "اپنا حافظہ تیز کریں!",
  },
  puzzle_master: {
    outerBg: "bg-[#E6EEFF] border-[#C3D5FF] hover:border-[#2547C7]",
    subtitleColor: "text-[#3556B8]",
    shortEn: "Solve the mystery!",
    shortUr: "دلچسپ پہیلیاں حل کریں!",
  },
  math_sprint: {
    outerBg: "bg-[#FFF2C2] border-[#F6DB82] hover:border-[#D98212]",
    subtitleColor: "text-[#9A6700]",
    shortEn: "Beat the clock!",
    shortUr: "وقت کے ساتھ ریاضی جیتیں!",
  },
  science_lab: {
    outerBg: "bg-[#E3F5E8] border-[#BCE3C8] hover:border-[#3B9D58]",
    subtitleColor: "text-[#2D6E43]",
    shortEn: "Discover science!",
    shortUr: "محفوظ سائنسی تجربات کریں!",
  },
  word_hunt: {
    outerBg: "bg-[#FFECD6] border-[#F7CE9E] hover:border-[#E67E22]",
    subtitleColor: "text-[#A8530E]",
    shortEn: "Find hidden words!",
    shortUr: "چھپے ہوئے الفاظ ڈھونڈیں!",
  },
  label_diagram: {
    outerBg: "bg-[#DFF6F4] border-[#B2E6E1] hover:border-[#0F8B8D]",
    subtitleColor: "text-[#0F6E70]",
    shortEn: "Label science visuals!",
    shortUr: "ڈایاگرام کے حصے پہچانیں!",
  },
  flashcard_arena: {
    outerBg: "bg-[#EFE7FF] border-[#D3C1FF] hover:border-[#5B44C6]",
    subtitleColor: "text-[#5B44C6]",
    shortEn: "Flip & memorize!",
    shortUr: "کارڈز پلٹ کر دہرائیں!",
  },
  treasure_hunt: {
    outerBg: "bg-[#FFE8F3] border-[#F7C2DC] hover:border-[#D9468F]",
    subtitleColor: "text-[#A62869]",
    shortEn: "Unlock the treasure!",
    shortUr: "خزانے کے مراحل جیتیں!",
  },
};

// Keep the template's iconic top 4 first (Memory Match, Puzzle Master, Math Sprint, Science Lab), then the remaining 4!
const PREFERRED_SLUG_ORDER: FunZoneSlug[] = [
  "memory_match",
  "puzzle_master",
  "math_sprint",
  "science_lab",
  "word_hunt",
  "label_diagram",
  "flashcard_arena",
  "treasure_hunt",
];

const CATEGORY_ORDER: FunZoneCategory[] = [
  "brain_games",
  "subject_challenges",
  "study_games",
  "adventure_zone",
  "science_zone",
];

export function FunZoneHub() {
  const [dashboard, setDashboard] = useState<FunZoneDashboardData | null>(null);
  const [historyPage, setHistoryPage] = useState<FunZoneHistoryPage | null>(null);
  const [uiLang, setUiLang] = useState<FunZoneInterfaceLanguage>("english");
  const [activeCategory, setActiveCategory] = useState<FunZoneCategory | "all">("all");
  const [activeTab, setActiveTab] = useState<"games" | "history">("games");
  const [histPageNum, setHistPageNum] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async (preferredUi?: FunZoneInterfaceLanguage) => {
    setLoading(true);
    setError(null);
    try {
      const data = await funzoneApi.getDashboard(preferredUi);
      setDashboard(data);
      if (!preferredUi) {
        setUiLang(data.interface_language);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load SmartStudy FunZone."));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async (page: number) => {
    try {
      const res = await funzoneApi.getHistory({ page, page_size: 10 });
      setHistoryPage(res);
    } catch {
      // Non-blocking
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (activeTab === "history") {
      void loadHistory(histPageNum);
    }
  }, [activeTab, histPageNum, loadHistory]);

  const t = getFunZoneUiStrings(uiLang);
  const isUrduUi = uiLang === "urdu";

  const sortedActivities: FunZoneActivityCard[] = [...(dashboard?.activities ?? [])]
    .sort((a, b) => {
      const ia = PREFERRED_SLUG_ORDER.indexOf(a.slug);
      const ib = PREFERRED_SLUG_ORDER.indexOf(b.slug);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    })
    .filter((a) => (activeCategory === "all" ? true : a.category === activeCategory));

  const buildActivityHref = (slug: string, extra?: Record<string, string>) => {
    const params = new URLSearchParams({ ui: uiLang, ...(extra ?? {}) });
    return `/dashboard/funzone/${slug}?${params.toString()}`;
  };

  const missionGoal = 3;
  const missionDone = Math.min(missionGoal, dashboard?.activities_completed ?? 0);
  const missionPct = Math.round((missionDone / missionGoal) * 100);

  return (
    <StudentShell>
      <div
        dir={t.dir}
        className={`mx-auto max-w-5xl space-y-5 pb-10 ${isUrduUi ? "urdu-text" : ""}`}
      >
        {/* 1. TEMPLATE HERO CARD — Soft Pastel Periwinkle Blue with Floating Zuno */}
        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="relative overflow-hidden rounded-[28px] border border-[#D4E2FF] bg-gradient-to-br from-[#EAF1FF] via-[#E5EEFF] to-[#EEF4FF] p-5 shadow-soft sm:p-7"
        >
          {/* Subtle decorative pastel orbs */}
          <div className="pointer-events-none absolute -right-10 -top-10 h-36 w-36 rounded-full bg-white/50 blur-2xl" />
          <div className="pointer-events-none absolute -bottom-12 left-10 h-32 w-32 rounded-full bg-[#D8F3DC]/45 blur-2xl" />

          {/* Top Bar: FUNZONE micro-label + Let's Play! mint pill + Interface switcher */}
          <div className="relative flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-black uppercase tracking-[0.14em] text-[#2B3553]">
              FUNZONE
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <div className="inline-flex rounded-full bg-white/80 p-0.5 ring-1 ring-[#2547C7]/15">
                {(
                  [
                    ["english", "EN"],
                    ["roman_urdu", "Roman"],
                    ["urdu", "اردو"],
                  ] as Array<[FunZoneInterfaceLanguage, string]>
                ).map(([code, label]) => (
                  <button
                    key={code}
                    type="button"
                    onClick={() => setUiLang(code)}
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold transition ${
                      uiLang === code
                        ? "bg-[#2547C7] text-white shadow-2xs"
                        : "text-[#353535] hover:bg-[#E8F0FF]"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <motion.span
                animate={{ scale: [1, 1.06, 1] }}
                transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
                className="inline-flex items-center gap-1 rounded-full bg-[#D6F3DF] px-3 py-1 text-xs font-extrabold text-[#246A41] shadow-2xs"
              >
                {isUrduUi ? "آؤ کھیلیں!" : "Let's Play!"}
              </motion.span>
            </div>
          </div>

          {/* Main Hero Row: Big Blue Headline + Floating Zuno Robot Tile */}
          <div className="relative mt-3 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
            <div className="space-y-3">
              <div>
                <h1 className="font-heading text-2xl font-black tracking-tight text-[#2547C7] sm:text-4xl">
                  {isUrduUi ? "سیکھیں۔ کھیلیں۔ دریافت کریں!" : "Learn. Play. Explore!"}
                </h1>
                <p className="mt-1 text-sm font-semibold text-[#475569]">
                  {isUrduUi
                    ? "آپ کا دلچسپ تعلیمی سفر یہاں سے شروع ہوتا ہے!"
                    : "Your learning adventure starts here!"}
                </p>
              </div>

              <div className="pt-1">
                <p className="text-xs font-bold text-[#475569]">
                  {isUrduUi
                    ? `خوش آمدید، ${dashboard?.student_name?.split(" ")[0] || "ایکسپلورر"}!`
                    : `Welcome back, ${dashboard?.student_name?.split(" ")[0] || "Explorer"}!`}
                </p>
                <p className="font-heading text-lg font-extrabold text-[#2547C7] sm:text-xl">
                  {isUrduUi ? "کھیلنے کے لیے تیار ہیں؟" : "Ready to play?"}
                </p>
                {dashboard ? (
                  <p className="mt-1 inline-block rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-bold text-[#353535]">
                    {t.contentLangNote(dashboard.student_medium, dashboard.content_language)}
                  </p>
                ) : null}
              </div>
            </div>

            {/* White Rounded Card Framing Animated Zuno Robot (Exact Template Match) */}
            <motion.div
              animate={{ y: [0, -7, 0] }}
              transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
              whileHover={{ scale: 1.06, rotate: 2 }}
              className="self-end rounded-3xl bg-white p-2.5 shadow-md ring-2 ring-white/90 sm:self-auto"
            >
              <img
                src="/images/zuno/zuno-waving.jpg"
                alt="Zuno AI Companion waving"
                className="h-24 w-24 rounded-2xl object-contain sm:h-28 sm:w-28"
              />
            </motion.div>
          </div>
        </motion.section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading || !dashboard ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : (
          <>
            {/* 2. THREE PASTEL STAT CARDS ROW (Yellow Stars, Mint Streak, Peach Won) */}
            <div className="grid grid-cols-3 gap-3 sm:gap-4">
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.06 }}
                whileHover={{ y: -3 }}
                className="flex flex-col items-center justify-center rounded-3xl border border-[#F5DE93] bg-[#FFF2C2] px-3 py-4 text-center shadow-xs sm:py-5"
              >
                <Coins className="h-5 w-5 text-[#C87D0E] sm:h-6 sm:w-6" />
                <p dir="ltr" className="mt-1.5 font-heading text-xl font-black text-[#353535] sm:text-2xl">
                  {dashboard.total_stars > 0 ? dashboard.total_stars : dashboard.total_points}
                </p>
                <p className="text-[11px] font-bold text-[#7A5908] sm:text-xs">
                  {dashboard.total_stars > 0 ? t.stars : t.points}
                </p>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.12 }}
                whileHover={{ y: -3 }}
                className="flex flex-col items-center justify-center rounded-3xl border border-[#C3E6CE] bg-[#E3F4E8] px-3 py-4 text-center shadow-xs sm:py-5"
              >
                <Flame className="h-5 w-5 text-[#E65B45] sm:h-6 sm:w-6" />
                <p dir="ltr" className="mt-1.5 font-heading text-xl font-black text-[#353535] sm:text-2xl">
                  {dashboard.current_streak} {isUrduUi ? "دن" : "Days"}
                </p>
                <p className="text-[11px] font-bold text-[#2D6E43] sm:text-xs">{t.streak}</p>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.18 }}
                whileHover={{ y: -3 }}
                className="flex flex-col items-center justify-center rounded-3xl border border-[#FAD1C6] bg-[#FFE7DF] px-3 py-4 text-center shadow-xs sm:py-5"
              >
                <Trophy className="h-5 w-5 text-[#D94F38] sm:h-6 sm:w-6" />
                <p dir="ltr" className="mt-1.5 font-heading text-xl font-black text-[#353535] sm:text-2xl">
                  {dashboard.activities_completed}
                </p>
                <p className="text-[11px] font-bold text-[#B03E2B] sm:text-xs">
                  {isUrduUi ? "جیتے گئے" : "Won"}
                </p>
              </motion.div>
            </div>

            {/* 3. CHOOSE YOUR ADVENTURE — Section Header + Category Filter Pills */}
            <div className="space-y-3.5 pt-1">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-heading text-xl font-black text-[#1F1D36] sm:text-2xl">
                  {isUrduUi ? "اپنا ایڈونچر منتخب کریں" : "Choose Your Adventure"}
                </h2>

                <div className="inline-flex rounded-2xl bg-[#EEEBFF] p-1">
                  <button
                    type="button"
                    onClick={() => setActiveTab("games")}
                    className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-extrabold transition ${
                      activeTab === "games"
                        ? "bg-[#2547C7] text-white shadow-xs"
                        : "text-[#353535] hover:bg-white/70"
                    }`}
                  >
                    <Gamepad2 className="h-3.5 w-3.5" />
                    {t.activitiesTab}
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab("history")}
                    className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-extrabold transition ${
                      activeTab === "history"
                        ? "bg-[#2547C7] text-white shadow-xs"
                        : "text-[#353535] hover:bg-white/70"
                    }`}
                  >
                    <History className="h-3.5 w-3.5" />
                    {t.historyTab}
                  </button>
                </div>
              </div>

              {activeTab === "games" ? (
                <>
                  {/* Category Filter Pills */}
                  <div className="flex flex-wrap gap-1.5">
                    <button
                      type="button"
                      onClick={() => setActiveCategory("all")}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-extrabold transition ${
                        activeCategory === "all"
                          ? "bg-[#2547C7] text-white shadow-xs"
                          : "bg-white text-[#353535] ring-1 ring-[#E2E0F0] hover:bg-[#E8EEFF]"
                      }`}
                    >
                      {t.allCategories}
                    </button>
                    {CATEGORY_ORDER.map((cat) => (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => setActiveCategory(cat)}
                        className={`rounded-full px-3.5 py-1.5 text-xs font-extrabold transition ${
                          activeCategory === cat
                            ? "bg-[#5B44C6] text-white shadow-xs"
                            : "bg-white text-[#353535] ring-1 ring-[#E2E0F0] hover:bg-[#EEEBFF]"
                        }`}
                      >
                        {t.categories[cat]}
                      </button>
                    ))}
                  </div>

                  {/* ILLUSTRATED 2-COLUMN ADVENTURE CARDS GRID (Matches Template Look & Feel!) */}
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    {sortedActivities.map((act, idx) => {
                      const theme = CARD_THEME_BY_SLUG[act.slug] ?? CARD_THEME_BY_SLUG.memory_match;
                      return (
                        <motion.div
                          key={act.id}
                          initial={{ opacity: 0, y: 18 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: idx * 0.05, duration: 0.3 }}
                          whileHover={{ y: -5, scale: 1.015 }}
                          whileTap={{ scale: 0.985 }}
                        >
                          <Link
                            href={buildActivityHref(
                              act.slug,
                              act.in_progress_session_id
                                ? { session: act.in_progress_session_id }
                                : undefined
                            )}
                            className={`group block overflow-hidden rounded-[26px] border-2 p-2.5 shadow-sm transition-shadow hover:shadow-lg ${theme.outerBg}`}
                          >
                            {/* Illustrated Colorful Banner */}
                            <div className="relative aspect-[320/170] w-full overflow-hidden rounded-[20px] bg-white shadow-inner">
                              <FunZoneCardIllustration slug={act.slug} />

                              {/* Floating top-right star & status badge */}
                              <div className="absolute right-2.5 top-2.5 flex items-center gap-1 rounded-full bg-white/90 px-2.5 py-1 shadow-xs backdrop-blur">
                                {[1, 2, 3].map((st) => (
                                  <Star
                                    key={st}
                                    className={`h-3.5 w-3.5 ${
                                      st <= act.best_stars
                                        ? "fill-[#FBB03B] text-[#FBB03B]"
                                        : "text-[#CBD5E1]"
                                    }`}
                                  />
                                ))}
                              </div>

                              {act.in_progress_session_id ? (
                                <span className="absolute bottom-2.5 left-2.5 inline-flex items-center gap-1 rounded-full bg-[#2547C7] px-2.5 py-1 text-[10px] font-extrabold text-white shadow-sm">
                                  <Play className="h-3 w-3" /> {t.resume}
                                </span>
                              ) : null}
                            </div>

                            {/* Clean Template Footer: Bold Title + Playful Subtitle + Play Pill */}
                            <div className="flex items-end justify-between gap-2 px-2 pb-1.5 pt-3">
                              <div className="min-w-0">
                                <h3 className="font-heading text-lg font-black text-[#1F1D36] transition group-hover:text-[#2547C7]">
                                  {isUrduUi ? act.title_ur : act.title_en}
                                </h3>
                                <p className={`text-xs font-bold ${theme.subtitleColor}`}>
                                  {isUrduUi ? theme.shortUr : theme.shortEn}
                                </p>
                              </div>

                              <div className="flex shrink-0 flex-col items-end gap-1">
                                <span className="rounded-full bg-white/85 px-2.5 py-0.5 text-[10px] font-extrabold text-[#353535] ring-1 ring-black/5">
                                  ⏱ {act.estimated_minutes}m · EN/اردو
                                </span>
                                {act.completed_count > 0 ? (
                                  <span className="inline-flex items-center gap-1 text-[10px] font-extrabold text-[#2D6E43]">
                                    <CheckCircle2 className="h-3 w-3" /> {act.completed_count}×
                                  </span>
                                ) : null}
                              </div>
                            </div>
                          </Link>
                        </motion.div>
                      );
                    })}
                  </div>
                </>
              ) : (
                /* Paginated Play History */
                <Card className="rounded-3xl border border-[#E2E0F0]">
                  <CardHeader>
                    <CardTitle className="text-base">{t.historyTab}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {!historyPage || historyPage.items.length === 0 ? (
                      <p className="rounded-2xl bg-[#F3F0E8] p-6 text-center text-sm text-brand-muted">
                        {t.noHistory}
                      </p>
                    ) : (
                      <>
                        <div className="divide-y divide-brand-cream-dark">
                          {historyPage.items.map((row) => (
                            <div
                              key={row.session_id}
                              className="flex flex-wrap items-center justify-between gap-3 py-3"
                            >
                              <div>
                                <p className="font-bold text-[#353535]">{row.title}</p>
                                <p className="text-xs text-brand-muted">
                                  {row.activity_slug.replace("_", " ")} · {row.difficulty} ·{" "}
                                  {row.content_language === "urdu" ? "اردو" : "English"} ·{" "}
                                  {formatSeconds(row.time_taken_seconds)}
                                </p>
                              </div>
                              <div className="flex items-center gap-3">
                                <div className="flex items-center gap-0.5">
                                  {[1, 2, 3].map((st) => (
                                    <Star
                                      key={st}
                                      className={`h-4 w-4 ${
                                        st <= row.stars_earned
                                          ? "fill-[#FBB03B] text-[#FBB03B]"
                                          : "text-brand-cream-dark"
                                      }`}
                                    />
                                  ))}
                                </div>
                                <Badge variant={row.status === "completed" ? "green" : "yellow"}>
                                  {row.accuracy}% · +{row.points_awarded} pts
                                </Badge>
                                {row.status !== "completed" ? (
                                  <Link
                                    href={buildActivityHref(row.activity_slug, {
                                      session: row.session_id,
                                    })}
                                  >
                                    <Button size="sm" variant="outline">
                                      {t.resume}
                                    </Button>
                                  </Link>
                                ) : null}
                              </div>
                            </div>
                          ))}
                        </div>
                        <div className="flex items-center justify-between pt-2">
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={histPageNum <= 1}
                            onClick={() => setHistPageNum((p) => Math.max(1, p - 1))}
                          >
                            Prev
                          </Button>
                          <span className="text-xs font-bold text-brand-muted">
                            Page {historyPage.page} ({historyPage.total} total)
                          </span>
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={!historyPage.has_more}
                            onClick={() => setHistPageNum((p) => p + 1)}
                          >
                            Next
                          </Button>
                        </div>
                      </>
                    )}
                  </CardContent>
                </Card>
              )}
            </div>

            {/* 4. TODAY'S MISSION — Soft Pastel Lavender Banner Card (Exact Template Bottom Section!) */}
            <motion.section
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="rounded-[28px] border-2 border-[#D7C9FF] bg-gradient-to-r from-[#EFE8FF] via-[#EDE6FF] to-[#F3EEFF] p-5 shadow-soft sm:p-6"
            >
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2 text-xs font-extrabold text-[#5B44C6]">
                    <Sparkles className="h-4 w-4 text-[#7C5CE6]" />
                    <span>{isUrduUi ? "آج کا مشن" : "Today's Mission"}</span>
                    <Badge variant="yellow">+{dashboard.daily_featured.bonus_points} Bonus XP</Badge>
                  </div>
                  <h2 className="font-heading text-xl font-black text-[#4B32B8]">
                    {isUrduUi
                      ? "3 برین چیلنج مکمل کریں!"
                      : "Complete 3 Brain Challenges!"}
                  </h2>
                  <p className="text-xs font-semibold text-[#5E548E] sm:text-sm">
                    {isUrduUi
                      ? `آج کا خاص چیلنج: ${dashboard.daily_featured.title_ur} — اضافی ستارے اور نیا بیج حاصل کریں۔`
                      : `Featured today: ${dashboard.daily_featured.title_en} — Earn bonus stars and unlock a new badge.`}
                  </p>
                </div>

                <Link
                  href={buildActivityHref(
                    dashboard.daily_featured.activity_slug,
                    dashboard.daily_featured.content_pack_id
                      ? { pack: dashboard.daily_featured.content_pack_id }
                      : undefined
                  )}
                  className="shrink-0"
                >
                  <Button className="w-full rounded-2xl bg-[#6B4EE6] px-5 font-extrabold text-white shadow-sm hover:bg-[#5438CC] sm:w-auto">
                    <Play className="h-4 w-4" />
                    {t.playNow}
                  </Button>
                </Link>
              </div>

              {/* Animated Lavender Progress Bar */}
              <div className="mt-4 space-y-1.5">
                <div className="h-3 w-full overflow-hidden rounded-full bg-white/90 p-0.5 shadow-inner">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.max(8, missionPct)}%` }}
                    transition={{ duration: 0.7, ease: "easeOut" }}
                    className="h-full rounded-full bg-gradient-to-r from-[#7C5CE6] to-[#5B44C6]"
                  />
                </div>
                <p className="text-xs font-bold text-[#5E548E]">
                  <span dir="ltr">
                    {missionDone} {isUrduUi ? "از" : "of"} {missionGoal}{" "}
                    {isUrduUi ? "مکمل" : "completed"}
                  </span>
                </p>
              </div>
            </motion.section>

            {/* 5. CONTINUE PLAYING + ZUNO RECOMMENDS (Clean Compact Pastel Row) */}
            {(dashboard.continue_playing.length > 0 || dashboard.recommended.length > 0) ? (
              <div className="grid gap-4 lg:grid-cols-3">
                {dashboard.continue_playing.length > 0 ? (
                  <Card className="rounded-3xl border border-[#C3D5FF] bg-[#F5F8FF]">
                    <CardHeader className="pb-2">
                      <CardTitle className="flex items-center gap-2 text-sm font-extrabold text-[#2547C7]">
                        <Clock className="h-4 w-4" />
                        {t.continuePlaying}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2">
                      {dashboard.continue_playing.slice(0, 2).map((item) => (
                        <Link
                          key={item.session_id}
                          href={buildActivityHref(item.activity_slug, {
                            session: item.session_id,
                          })}
                          className="flex items-center justify-between gap-2 rounded-2xl bg-white p-3 shadow-2xs ring-1 ring-[#2547C7]/15 transition hover:ring-[#2547C7]"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-xs font-extrabold text-[#353535]">
                              {item.title}
                            </p>
                            <p className="text-[11px] font-semibold text-brand-muted">
                              {item.current_stage}/{item.total_stages} · {item.score}/{item.max_score}
                            </p>
                          </div>
                          <span className="shrink-0 rounded-xl bg-[#2547C7] px-2.5 py-1 text-[11px] font-bold text-white">
                            {t.resume}
                          </span>
                        </Link>
                      ))}
                    </CardContent>
                  </Card>
                ) : null}

                {dashboard.recommended.length > 0 ? (
                  <div
                    className={`space-y-2.5 ${
                      dashboard.continue_playing.length > 0 ? "lg:col-span-2" : "lg:col-span-3"
                    }`}
                  >
                    <p className="flex items-center gap-1.5 text-sm font-extrabold text-[#5B44C6]">
                      <Sparkles className="h-4 w-4" />
                      {t.recommendedByZuno}
                    </p>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {dashboard.recommended.slice(0, 2).map((rec) => (
                        <Card
                          key={rec.id}
                          className="rounded-3xl border border-[#E2DCFF] bg-white shadow-xs transition hover:shadow-md"
                        >
                          <CardContent className="flex h-full flex-col justify-between gap-3 p-4">
                            <div className="space-y-1">
                              <Badge variant={rec.priority === "high" ? "yellow" : "blue"}>
                                Zuno Pick
                              </Badge>
                              <h3 className="font-heading text-sm font-extrabold text-[#353535]">
                                {isUrduUi ? rec.title_ur : rec.title_en}
                              </h3>
                              <p className="text-xs text-brand-muted">
                                {isUrduUi ? rec.reason_ur : rec.reason_en}
                              </p>
                            </div>
                            <Link
                              href={buildActivityHref(
                                rec.activity_slug,
                                rec.resume_session_id
                                  ? { session: rec.resume_session_id }
                                  : rec.subject_id
                                    ? { subject: rec.subject_id }
                                    : undefined
                              )}
                            >
                              <Button size="sm" variant="soft" className="w-full rounded-xl">
                                {isUrduUi ? rec.cta_ur : rec.cta_en}
                              </Button>
                            </Link>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  </div>
                ) : null}
              </div>
            ) : null}

            {/* 6. RECENT ACHIEVEMENTS */}
            {dashboard.recent_achievements.length > 0 ? (
              <Card className="rounded-3xl border border-[#F5DE93] bg-[#FFF8DF]/75">
                <CardHeader className="pb-2">
                  <CardTitle className="flex items-center gap-2 text-base text-[#353535]">
                    <Award className="h-5 w-5 text-[#E65B45]" />
                    {t.recentAchievements}
                  </CardTitle>
                </CardHeader>
                <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {dashboard.recent_achievements.map((ach) => (
                    <div
                      key={ach.code}
                      className="rounded-2xl bg-white p-3.5 shadow-2xs ring-1 ring-[#F5DE93]"
                    >
                      <p className="font-heading text-sm font-extrabold text-[#2547C7]">
                        🏆 {ach.name}
                      </p>
                      <p className="mt-1 text-xs text-brand-muted">{ach.description}</p>
                      <p className="mt-2 text-[11px] font-extrabold text-[#E65B45]">
                        +{ach.points_awarded} XP
                      </p>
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
