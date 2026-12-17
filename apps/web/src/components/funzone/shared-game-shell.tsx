"use client";

import { motion } from "framer-motion";
import {
  ArrowLeft,
  Award,
  BookOpen,
  Clock,
  Flame,
  Lightbulb,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  Star,
  Trophy,
} from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { StudyMascot } from "@/components/brand/study-mascot";
import {
  formatSeconds,
  getFunZoneUiStrings,
} from "@/components/funzone/funzone-i18n";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type {
  FunZoneCompleteResponse,
  FunZoneInterfaceLanguage,
  FunZoneSessionState,
} from "@/lib/funzone-api";

interface SharedGameShellProps {
  session: FunZoneSessionState;
  uiLang: FunZoneInterfaceLanguage;
  elapsedSeconds: number;
  remainingSeconds: number | null;
  paused: boolean;
  hintText: string | null;
  hintLoading?: boolean;
  completing?: boolean;
  completedResult: FunZoneCompleteResponse | null;
  onRequestHint?: () => void;
  onTogglePause?: () => void;
  onRestart?: () => void;
  onFinish?: () => void;
  children: ReactNode;
}

export function SharedGameShell({
  session,
  uiLang,
  elapsedSeconds,
  remainingSeconds,
  paused,
  hintText,
  hintLoading,
  completing,
  completedResult,
  onRequestHint,
  onTogglePause,
  onRestart,
  onFinish,
  children,
}: SharedGameShellProps) {
  const t = getFunZoneUiStrings(uiLang);
  const isContentUrdu = session.content_language === "urdu";
  const hintsLeft = Math.max(0, session.max_hints - session.hints_used);
  const progressPct =
    session.total_stages > 0
      ? Math.min(100, Math.round((session.current_stage / session.total_stages) * 100))
      : 0;

  return (
    <div dir={t.dir} className={`space-y-5 ${t.isUrduUi ? "urdu-text" : ""}`}>
      {/* Colorful Pastel Game HUD */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-[28px] border-2 border-[#D4E2FF] bg-gradient-to-r from-[#EAF1FF] via-white to-[#F2ECFF] p-4 shadow-soft sm:p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Link
              href="/dashboard/funzone"
              className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-[#2547C7] shadow-xs ring-2 ring-[#D4E2FF] transition hover:scale-105 hover:bg-[#2547C7] hover:text-white"
              aria-label={t.backToFunzone}
            >
              <ArrowLeft className={`h-4 w-4 ${t.isUrduUi ? "rotate-180" : ""}`} />
            </Link>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1
                  dir={isContentUrdu ? "rtl" : "ltr"}
                  className={`font-heading text-lg font-black text-[#1F1D36] sm:text-xl ${
                    isContentUrdu ? "urdu-text" : ""
                  }`}
                >
                  {session.title}
                </h1>
                <Badge variant={session.is_general_brain_game ? "yellow" : "green"}>
                  <BookOpen className="mr-1 inline h-3 w-3" />
                  {session.is_general_brain_game
                    ? t.generalBrainGameBadge
                    : t.verifiedTextbookBadge}
                </Badge>
              </div>
              {session.source_reference ? (
                <p className="mt-0.5 text-[11px] font-semibold text-[#5E647A]">
                  {session.source_reference}
                  {session.source_page ? ` · p.${session.source_page}` : ""}
                </p>
              ) : null}
            </div>
          </div>

          {/* Pastel HUD Stat Pills & Controls */}
          <div className="flex flex-wrap items-center gap-2">
            <motion.div
              key={session.score}
              initial={{ scale: 0.92 }}
              animate={{ scale: 1 }}
              className="inline-flex items-center gap-1.5 rounded-2xl border border-[#C3D5FF] bg-[#E6EEFF] px-3.5 py-2 text-xs font-black text-[#2547C7] shadow-2xs"
            >
              <Trophy className="h-3.5 w-3.5 text-[#2547C7]" />
              <span dir="ltr">
                {session.score} / {session.max_score}
              </span>
            </motion.div>

            <div className="inline-flex items-center gap-1.5 rounded-2xl border border-[#F5DE93] bg-[#FFF2C2] px-3.5 py-2 text-xs font-black text-[#7A5400] shadow-2xs">
              <Clock className="h-3.5 w-3.5 text-[#E65B45]" />
              <span dir="ltr">
                {session.is_timed && remainingSeconds !== null
                  ? formatSeconds(remainingSeconds)
                  : formatSeconds(elapsedSeconds)}
              </span>
            </div>

            {!completedResult && onRequestHint ? (
              <Button
                type="button"
                size="sm"
                variant="soft"
                disabled={hintLoading || hintsLeft <= 0 || paused}
                onClick={onRequestHint}
                className="rounded-2xl border border-[#FAD1C6] bg-[#FFE7DF] font-extrabold text-[#C43E29] hover:bg-[#FFD5C7]"
              >
                <Lightbulb className="h-3.5 w-3.5 text-[#E65B45]" />
                <span>
                  {t.hint} ({hintsLeft})
                </span>
              </Button>
            ) : null}

            {!completedResult && onTogglePause ? (
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={onTogglePause}
                className="rounded-2xl border-[#D4E2FF] bg-white font-extrabold text-[#2547C7] hover:bg-[#E8EEFF]"
              >
                {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
                <span>{paused ? t.resumeBtn : t.pause}</span>
              </Button>
            ) : null}

            {onRestart ? (
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={onRestart}
                className="rounded-2xl border-[#D4E2FF] bg-white text-[#353535] hover:bg-[#F3F0E8]"
                aria-label={t.restart}
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </Button>
            ) : null}
          </div>
        </div>

        {/* Animated Rainbow Pastel Progress Bar */}
        <div className="mt-3.5 space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-bold text-[#5E647A]">
            <span>
              {t.stage}:{" "}
              <span dir="ltr" className="font-black text-[#2547C7]">
                {session.current_stage} / {session.total_stages}
              </span>
            </span>
            <span className="rounded-full bg-white/90 px-3 py-0.5 text-[10px] font-extrabold text-[#353535] ring-1 ring-[#D4E2FF]">
              {t.contentLangNote(session.student_medium, session.content_language)}
            </span>
          </div>
          <div className="h-3 w-full overflow-hidden rounded-full bg-white p-0.5 shadow-inner ring-1 ring-[#D4E2FF]">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${Math.max(4, progressPct)}%` }}
              transition={{ duration: 0.45, ease: "easeOut" }}
              className="h-full rounded-full bg-gradient-to-r from-[#2547C7] via-[#7C5CE6] to-[#52C072]"
            />
          </div>
        </div>
      </motion.div>

      {/* Animated Zuno Hint Banner */}
      {hintText ? (
        <motion.div
          initial={{ opacity: 0, y: -8, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          dir={isContentUrdu ? "rtl" : "ltr"}
          className={`flex items-start gap-3 rounded-3xl border-2 border-[#F5DE93] bg-gradient-to-r from-[#FFF2C2] to-[#FFF8DF] p-4 text-sm font-bold text-[#353535] shadow-sm ${
            isContentUrdu ? "urdu-text" : ""
          }`}
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-2xl bg-white shadow-2xs">
            <Sparkles className="h-5 w-5 text-[#E65B45]" />
          </div>
          <div>
            <p className="text-xs font-black uppercase tracking-wide text-[#C43E29]">
              Zuno Hint
            </p>
            <p className="mt-0.5">{hintText}</p>
          </div>
        </motion.div>
      ) : null}

      {/* Celebratory Animated Result Card */}
      {completedResult ? (
        <motion.div
          initial={{ opacity: 0, scale: 0.94 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.35 }}
        >
          <Card className="overflow-hidden rounded-[30px] border-2 border-[#BCE3C8] bg-gradient-to-br from-[#FFF8DF] via-white to-[#E3F5E8] shadow-lg">
            <CardContent className="p-6 text-center sm:p-9">
              <motion.div
                animate={{ y: [0, -6, 0] }}
                transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
                className="mx-auto flex justify-center"
              >
                <StudyMascot mood="cheering" size="md" />
              </motion.div>
              <h2 className="mt-3 font-heading text-2xl font-black text-[#2547C7] sm:text-3xl">
                {t.sessionComplete}
              </h2>

              {/* Bouncing Stars Row */}
              <div className="mt-4 flex items-center justify-center gap-3">
                {[1, 2, 3].map((s, idx) => (
                  <motion.div
                    key={s}
                    initial={{ scale: 0, rotate: -25 }}
                    animate={{ scale: 1, rotate: 0 }}
                    transition={{ delay: 0.1 + idx * 0.12, type: "spring", stiffness: 260 }}
                  >
                    <Star
                      className={`h-11 w-11 ${
                        s <= completedResult.session.stars_earned
                          ? "fill-[#FBB03B] text-[#E89B1E] drop-shadow-sm"
                          : "text-[#CBD5E1]"
                      }`}
                    />
                  </motion.div>
                ))}
              </div>

              <div className="mx-auto mt-6 grid max-w-2xl grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-3xl border border-[#C3D5FF] bg-[#E6EEFF] p-3.5 shadow-2xs">
                  <p className="text-[11px] font-bold text-[#3556B8]">{t.score}</p>
                  <p dir="ltr" className="mt-1 font-heading text-xl font-black text-[#2547C7]">
                    {completedResult.session.score}/{completedResult.session.max_score}
                  </p>
                </div>
                <div className="rounded-3xl border border-[#BCE3C8] bg-[#E3F5E8] p-3.5 shadow-2xs">
                  <p className="text-[11px] font-bold text-[#2D6E43]">{t.accuracy}</p>
                  <p dir="ltr" className="mt-1 font-heading text-xl font-black text-[#266B3B]">
                    {completedResult.session.accuracy}%
                  </p>
                </div>
                <div className="rounded-3xl border border-[#F5DE93] bg-[#FFF2C2] p-3.5 shadow-2xs">
                  <p className="text-[11px] font-bold text-[#9A6700]">{t.earnedPoints}</p>
                  <p dir="ltr" className="mt-1 font-heading text-xl font-black text-[#C87D0E]">
                    +{completedResult.session.points_awarded}
                  </p>
                </div>
                <div className="rounded-3xl border border-[#FAD1C6] bg-[#FFE7DF] p-3.5 shadow-2xs">
                  <p className="text-[11px] font-bold text-[#B03E2B]">{t.streak}</p>
                  <p dir="ltr" className="mt-1 flex items-center justify-center gap-1 font-heading text-xl font-black text-[#D94F38]">
                    <Flame className="h-4 w-4" />
                    {completedResult.current_streak}d
                  </p>
                </div>
              </div>

              {completedResult.newly_unlocked_achievements.length > 0 ? (
                <div className="mx-auto mt-5 flex max-w-lg flex-wrap items-center justify-center gap-2 rounded-2xl border border-[#F5DE93] bg-[#FFF2C2] p-3.5">
                  <Award className="h-4 w-4 text-[#E65B45]" />
                  {completedResult.newly_unlocked_achievements.map((name) => (
                    <Badge key={name} variant="blue">
                      🏆 {name}
                    </Badge>
                  ))}
                </div>
              ) : null}

              <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                {onRestart ? (
                  <Button
                    type="button"
                    onClick={onRestart}
                    className="rounded-2xl bg-[#2547C7] px-6 font-extrabold shadow-sm hover:bg-[#1C38A3]"
                  >
                    <RotateCcw className="h-4 w-4" />
                    {t.playAgain}
                  </Button>
                ) : null}
                <Link href="/dashboard/funzone">
                  <Button
                    type="button"
                    variant="outline"
                    className="rounded-2xl border-2 border-[#D4E2FF] bg-white px-6 font-extrabold text-[#2547C7] hover:bg-[#E8EEFF]"
                  >
                    <ArrowLeft className={`h-4 w-4 ${t.isUrduUi ? "rotate-180" : ""}`} />
                    {t.backToFunzone}
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ) : paused ? (
        <Card className="rounded-[28px] border-2 border-[#D4E2FF] bg-gradient-to-br from-[#EAF1FF] to-[#EFE8FF] p-10 text-center shadow-soft">
          <div className="mx-auto max-w-md space-y-4">
            <StudyMascot mood="thinking" size="sm" />
            <h2 className="font-heading text-xl font-black text-[#2547C7]">
              {t.isUrduUi ? "گیم روک دی گئی ہے" : "Game Paused"}
            </h2>
            <p className="text-sm font-semibold text-[#5E647A]">
              {t.isUrduUi
                ? "آپ کی پیش رفت محفوظ ہے۔ جب تیار ہوں تو دوبارہ شروع کریں!"
                : "Your progress is saved safely. Resume whenever you are ready!"}
            </p>
            {onTogglePause ? (
              <Button
                type="button"
                onClick={onTogglePause}
                className="rounded-2xl bg-[#2547C7] px-6 font-extrabold"
              >
                <Play className="h-4 w-4" />
                {t.resumeBtn}
              </Button>
            ) : null}
          </div>
        </Card>
      ) : (
        <>
          {children}
          {onFinish ? (
            <div className="flex justify-end pt-2">
              <Button
                type="button"
                disabled={completing}
                onClick={onFinish}
                className="rounded-2xl bg-gradient-to-r from-[#52C072] to-[#3EA35C] px-7 font-extrabold text-white shadow-md transition hover:brightness-105"
              >
                <Trophy className="h-4 w-4" />
                {completing ? "..." : t.finish}
              </Button>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
