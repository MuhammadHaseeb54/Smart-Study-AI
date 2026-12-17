"use client";

import type { PersonalizedDashboardResponse } from "@smartstudy/shared-types";
import {
  Building2,
  CalendarDays,
  GraduationCap,
  Play,
  SlidersHorizontal,
  Target,
} from "lucide-react";
import Link from "next/link";

import { StudyMascot } from "@/components/brand/study-mascot";
import { Button } from "@/components/ui/button";
import { formatDateReadable, formatLanguage, formatMedium } from "@/lib/utils";

interface WelcomeHeaderProps {
  dashboard: PersonalizedDashboardResponse;
}

function pickMascotTip(dashboard: PersonalizedDashboardResponse): {
  mood: "waving" | "cheering" | "encouraging";
  tip: string;
} {
  if (dashboard.active_session) {
    return {
      mood: "cheering",
      tip: `You're on a roll in ${dashboard.active_session.subject_name}! Jump back into your timer to lock in today's points.`,
    };
  }
  if (dashboard.daily_goal.completed_minutes >= dashboard.daily_goal.target_minutes && dashboard.daily_goal.target_minutes > 0) {
    return {
      mood: "cheering",
      tip: "Daily goal crushed! Try a quick Fun Learning challenge or flip a few flashcards to keep your streak glowing.",
    };
  }
  if (dashboard.today_tasks.length > 0) {
    return {
      mood: "waving",
      tip: `Short 25–45 minute focus blocks beat long cramming. Let's tackle ${dashboard.today_tasks[0].subject_name} first!`,
    };
  }
  return {
    mood: "encouraging",
    tip: "Start small today: ask me a textbook question, take a 5-question quiz, or generate your weekly study plan!",
  };
}

export function WelcomeHeader({ dashboard }: WelcomeHeaderProps) {
  const { mood, tip } = pickMascotTip(dashboard);

  return (
    <section className="rounded-3xl border border-brand-cream-dark bg-white p-6 text-brand-ink shadow-card sm:p-7">
      <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          <div className="shrink-0">
            <StudyMascot mood={mood} size="lg" compact />
          </div>

          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-blue-soft px-3 py-1 text-xs font-extrabold text-brand-blue">
                <GraduationCap className="h-3.5 w-3.5" />
                {dashboard.academic_class.name}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-green-soft px-3 py-1 text-xs font-extrabold text-brand-green-dark">
                <Building2 className="h-3.5 w-3.5" />
                {dashboard.board.name}
              </span>
              {dashboard.academic_session ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-yellow-soft px-3 py-1 text-xs font-extrabold text-brand-yellow-dark">
                  <CalendarDays className="h-3.5 w-3.5" />
                  Session {dashboard.academic_session.name}
                </span>
              ) : null}
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-cream px-3 py-1 text-xs font-bold text-brand-muted">
                {formatDateReadable(dashboard.current_local_date)}
              </span>
            </div>

            <p className="text-xs font-extrabold uppercase tracking-wider text-brand-blue">
              Assalam-o-Alaikum, {dashboard.first_name}! Ready for today&apos;s learning adventure?
            </p>
            <h1 className="font-heading text-2xl font-extrabold tracking-tight text-brand-ink sm:text-4xl">
              {dashboard.greeting} 👋
            </h1>

            {dashboard.preferred_language === "urdu" ? (
              <p dir="rtl" className="urdu-text text-right text-base text-brand-ink">
                آج کا مطالعہ شروع کریں اور اپنے مقررہ ہدف کو مکمل کریں۔
              </p>
            ) : (
              <p className="max-w-2xl text-sm text-brand-muted sm:text-base">
                {formatMedium(dashboard.medium)} • Language:{" "}
                <strong className="text-brand-ink">{formatLanguage(dashboard.preferred_language)}</strong>
                {dashboard.days_until_exam !== null ? (
                  <>
                    {" "}
                    •{" "}
                    <span className="inline-flex items-center gap-1 font-bold text-brand-blue">
                      <Target className="h-3.5 w-3.5" />
                      {dashboard.days_until_exam >= 0
                        ? `${dashboard.days_until_exam} day(s) until exam (${formatDateReadable(dashboard.exam_date)})`
                        : `Exam date (${formatDateReadable(dashboard.exam_date)}) has passed`}
                    </span>
                  </>
                ) : null}
              </p>
            )}

            <div className="max-w-2xl rounded-2xl border border-[#FBB03B]/35 bg-[#FFF6EA] px-3.5 py-2 text-xs font-semibold text-brand-ink">
              <span className="font-extrabold text-[#C97A10]">Zuno&apos;s Tip: </span>
              {tip}
            </div>

            {dashboard.selected_subjects.length > 0 ? (
              <div className="flex flex-wrap gap-1.5 pt-0.5">
                {dashboard.selected_subjects.map((subject) => (
                  <span
                    key={subject.id}
                    className="rounded-lg bg-brand-cream px-2.5 py-1 text-xs font-bold text-brand-ink"
                  >
                    {subject.name}
                  </span>
                ))}
              </div>
            ) : null}
          </div>
        </div>

        <div className="flex shrink-0 flex-wrap gap-2.5">
          <Button
            variant="green"
            size="md"
            className="rounded-xl bg-[#52C072] font-extrabold text-white shadow-sm hover:bg-[#389A56]"
            asChild
          >
            <Link href="/dashboard/study-session">
              <Play className="h-4 w-4" />
              {dashboard.active_session ? "Resume Active Session" : "Start Study Session"}
            </Link>
          </Button>
          <Button
            variant="outline"
            size="md"
            className="rounded-xl border-brand-cream-dark bg-white font-bold text-brand-ink hover:border-brand-blue hover:text-brand-blue"
            asChild
          >
            <Link href="/dashboard/settings/study-preferences">
              <SlidersHorizontal className="h-4 w-4" />
              Study Preferences
            </Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
