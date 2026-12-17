"use client";

import type {
  AssessmentPerformanceOverview,
  AssessmentRecommendationItem,
  DailyGoalItem,
  StreakSummary,
  StudyTimeAnalytics,
  SubjectProgressItem,
  TopicAssessmentPerformance,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  Award,
  BarChart3,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Flame,
  Lightbulb,
  Target,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";

import { StudyMascot, getSubjectTheme } from "@/components/brand/study-mascot";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface StudentAnalyticsShowcaseProps {
  dailyGoal: DailyGoalItem;
  streak: StreakSummary;
  subjectProgress: SubjectProgressItem[];
  assessmentOverview: AssessmentPerformanceOverview | null;
  topicPerformance: TopicAssessmentPerformance[];
  recommendations: AssessmentRecommendationItem[];
  studyTime: StudyTimeAnalytics | null;
}

const BAR_COLORS = [
  { dot: "bg-[#5B44C6]", bar: "bg-[#5B44C6]" },
  { dot: "bg-[#52C072]", bar: "bg-[#52C072]" },
  { dot: "bg-[#FBB03B]", bar: "bg-[#FBB03B]" },
  { dot: "bg-[#E255EA]", bar: "bg-[#E255EA]" },
  { dot: "bg-[#3B82F6]", bar: "bg-[#3B82F6]" },
];

export function StudentAnalyticsShowcase({
  dailyGoal,
  streak,
  subjectProgress,
  assessmentOverview,
  topicPerformance,
  recommendations,
  studyTime,
}: StudentAnalyticsShowcaseProps) {
  const avgChapterProgress =
    subjectProgress.length > 0
      ? Math.round(
          subjectProgress.reduce((acc, s) => acc + s.completion_percentage, 0) /
            subjectProgress.length
        )
      : 0;

  const totalAttempts =
    (assessmentOverview?.total_quizzes_attempted ?? 0) +
    (assessmentOverview?.total_mock_tests_attempted ?? 0);
  const quizAccuracy =
    totalAttempts > 0 ? Math.round(assessmentOverview?.average_mcq_accuracy ?? 0) : null;

  const weakTopics = topicPerformance
    .filter((t) => t.classification === "weak")
    .sort((a, b) => a.accuracy_percentage - b.accuracy_percentage)
    .slice(0, 4);

  const recentQuizSeries = (assessmentOverview?.recent_attempts ?? [])
    .slice(0, 7)
    .reverse()
    .map((att, idx) => ({
      label: `Quiz ${idx + 1}`,
      value: Math.round(att.percentage),
      unit: "%",
    }));

  const studySeries = (studyTime?.last_7_days ?? []).map((pt) => ({
    label: pt.label,
    value: pt.minutes,
    unit: "m",
  }));

  const usesQuizTrend = recentQuizSeries.length >= 2;
  const chartPoints = usesQuizTrend ? recentQuizSeries : studySeries;
  const maxChartVal = Math.max(
    usesQuizTrend ? 100 : 30,
    ...chartPoints.map((p) => p.value)
  );
  const hasAnyChartActivity = chartPoints.some((p) => p.value > 0);

  return (
    <section className="space-y-5" aria-label="Student Performance Overview">
      {/* Top Action Row: 2x2 Vibrant Template Cards + KPI Strip */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left: Crisp White Progress Medal / Streak Card (Inspired by Reference XP Card) */}
        <Card className="border-brand-cream-dark bg-white shadow-card lg:col-span-6">
          <CardContent className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
            <div className="flex items-center gap-4">
              <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-3xl bg-[#EBF9EF] shadow-xs">
                <Award className="h-10 w-10 text-[#52C072]" />
              </div>
              <div>
                <p className="text-xs font-extrabold uppercase tracking-wider text-brand-muted">
                  Syllabus &amp; Streak Progress
                </p>
                <p className="font-heading text-3xl font-extrabold text-[#5B44C6]">
                  {avgChapterProgress}%{" "}
                  <span className="text-base font-bold text-brand-muted">
                    • {streak.current_streak}d Streak
                  </span>
                </p>
                <p className="mt-0.5 text-xs font-semibold text-brand-muted">
                  {dailyGoal.completed_minutes}m studied today • {totalAttempts} quiz attempt
                  {totalAttempts === 1 ? "" : "s"}
                  {quizAccuracy !== null ? ` • ${quizAccuracy}% avg` : ""}
                </p>
              </div>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2">
              <Link
                href="/dashboard/achievements"
                className="rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2 text-xs font-extrabold text-brand-ink transition hover:border-brand-blue hover:text-brand-blue"
              >
                Badges
              </Link>
              <Link
                href="/dashboard/practice/setup?mode=ai_rag&lang=english"
                className="rounded-xl bg-[#52C072] px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-[#389A56]"
              >
                AI Quiz →
              </Link>
            </div>
          </CardContent>
        </Card>

        {/* Right: Golden Mango ("Ask Buddie AI") + Vibrant Orchid Pink ("Set Target") Cards */}
        <div className="grid grid-cols-2 gap-4 lg:col-span-6">
          <Link
            href="/dashboard/ai-tutor"
            className="group relative flex flex-col justify-between overflow-hidden rounded-3xl bg-gradient-to-br from-[#FBB03B] to-[#F3961C] p-5 text-white shadow-soft transition hover:-translate-y-0.5"
          >
            <div className="flex items-start justify-between gap-2">
              <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/25 backdrop-blur-xs">
                <Bot className="h-5 w-5 text-white" />
              </span>
              <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-white/25 text-white transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5">
                <ArrowUpRight className="h-4 w-4" />
              </span>
            </div>
            <div className="mt-4">
              <p className="font-heading text-base font-extrabold leading-tight sm:text-lg">
                Ask Zuno AI
              </p>
              <p className="mt-1 text-[11px] font-medium leading-snug text-white/90">
                Your Personal AI Learning Companion — Urdu &amp; English
              </p>
            </div>
          </Link>

          <Link
            href="/dashboard/study-planner"
            className="group relative flex flex-col justify-between overflow-hidden rounded-3xl bg-gradient-to-br from-[#EC63F2] to-[#D946EF] p-5 text-white shadow-soft transition hover:-translate-y-0.5"
          >
            <div className="flex items-start justify-between gap-2">
              <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/25 backdrop-blur-xs">
                <Target className="h-5 w-5 text-white" />
              </span>
              <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-white/25 text-white transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5">
                <ArrowUpRight className="h-4 w-4" />
              </span>
            </div>
            <div className="mt-4">
              <p className="font-heading text-base font-extrabold leading-tight sm:text-lg">
                Set Target
              </p>
              <p className="mt-1 text-[11px] font-medium leading-snug text-white/90">
                Set daily goals, reminders &amp; weekly study timeline
              </p>
            </div>
          </Link>
        </div>
      </div>

      {/* Compact 4-Stat Pill Row */}
      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardContent className="flex items-center gap-3 p-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#EEEBFF] text-[#5B44C6]">
              <Target className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-bold text-brand-muted">Subjects</p>
              <p className="font-heading text-xl font-extrabold text-brand-ink">
                {subjectProgress.length}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardContent className="flex items-center gap-3 p-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#FFF6EA] text-[#F3961C]">
              <Flame className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-bold text-brand-muted">Best Streak</p>
              <p className="font-heading text-xl font-extrabold text-brand-ink">
                {streak.longest_streak} Days
              </p>
            </div>
          </CardContent>
        </Card>

        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardContent className="flex items-center gap-3 p-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#EBF9EF] text-[#389A56]">
              <CheckCircle2 className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-bold text-brand-muted">Quiz Accuracy</p>
              <p className="font-heading text-xl font-extrabold text-brand-ink">
                {quizAccuracy !== null ? `${quizAccuracy}%` : "—"}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardContent className="flex items-center gap-3 p-4">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#FCEBFF] text-[#D946EF]">
              <ClipboardCheck className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-bold text-brand-muted">Quizzes Done</p>
              <p className="font-heading text-xl font-extrabold text-brand-ink">
                {totalAttempts}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Middle 2-Column Row: Subject Performance (with Mint Green Progress Rings) & Focus Areas */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <BarChart3 className="h-4 w-4 text-[#5B44C6]" />
              Subject Performance
            </CardTitle>
            <Link
              href="/dashboard/analytics"
              className="text-xs font-extrabold text-[#5B44C6] hover:underline"
            >
              Full Report →
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {subjectProgress.length === 0 ? (
              <p className="py-6 text-center text-xs text-brand-muted">
                Select your subjects in Academic Profile to see subject-wise progress here.
              </p>
            ) : (
              subjectProgress.slice(0, 5).map((subj, idx) => {
                const barPalette = BAR_COLORS[idx % BAR_COLORS.length];
                const pct = Math.min(100, Math.round(subj.completion_percentage));
                const ringDash = Math.round((pct / 100) * 88);
                return (
                  <div
                    key={subj.subject_id}
                    className="flex items-center justify-between gap-3 rounded-2xl border border-brand-cream-dark bg-[#F9F9FD] px-3.5 py-2.5 transition hover:border-[#5B44C6]/35 hover:bg-white"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      {/* Mint-Green Circular Progress Ring (Matching Reference "Today's Course") */}
                      <div className="relative flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-white shadow-xs">
                        <svg className="h-11 w-11 -rotate-90" viewBox="0 0 36 36" aria-hidden="true">
                          <circle
                            cx="18"
                            cy="18"
                            r="14"
                            fill="none"
                            stroke="#EBF9EF"
                            strokeWidth="3.5"
                          />
                          <circle
                            cx="18"
                            cy="18"
                            r="14"
                            fill="none"
                            stroke="#52C072"
                            strokeWidth="3.5"
                            strokeDasharray={`${Math.max(4, ringDash)} 88`}
                            strokeLinecap="round"
                          />
                        </svg>
                        <span className="absolute text-[10px] font-extrabold text-[#389A56]">
                          {pct}%
                        </span>
                      </div>
                      <div className="min-w-0">
                        <p className="flex items-center gap-1.5 truncate text-xs font-extrabold text-brand-ink">
                          <span className={`h-2 w-2 shrink-0 rounded-full ${barPalette.dot}`} />
                          <span className="truncate">{subj.subject_name}</span>
                        </p>
                        <p className="text-[11px] font-semibold text-brand-muted">
                          {subj.completed_chapters}/{subj.total_chapters} chapters •{" "}
                          {subj.total_study_minutes} min
                        </p>
                      </div>
                    </div>

                    <Link
                      href={
                        subj.canonical_book_id
                          ? `/dashboard/library/books/${subj.canonical_book_id}`
                          : "/dashboard/library"
                      }
                      className="shrink-0 rounded-xl bg-[#52C072] px-3.5 py-1.5 text-[11px] font-extrabold text-white shadow-xs transition hover:bg-[#389A56]"
                    >
                      Continue
                    </Link>
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>

        <Card className="border-[#E255EA]/25 bg-[#FDF7FF] shadow-card">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <CardTitle className="flex items-center gap-2 text-base text-[#9D23A6]">
              <AlertTriangle className="h-4 w-4 text-[#D946EF]" />
              Focus Areas (Needs Improvement)
            </CardTitle>
            <Badge variant={weakTopics.length > 0 ? "coral" : "green"}>
              {weakTopics.length > 0 ? `${weakTopics.length} Topic(s)` : "Up to Date"}
            </Badge>
          </CardHeader>
          <CardContent className="space-y-3">
            {weakTopics.length === 0 ? (
              <div className="flex items-center gap-3 rounded-2xl border border-[#E255EA]/20 bg-white p-4">
                <StudyMascot mood="encouraging" size="sm" compact />
                <div className="space-y-1">
                  <p className="text-xs font-extrabold text-brand-ink">
                    {totalAttempts > 0
                      ? "No weak topics detected yet!"
                      : "Not enough quiz history yet"}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {totalAttempts > 0
                      ? "SmartStudy AI only flags weak topics after sufficient verified quiz attempts."
                      : "Complete a short chapter quiz so SmartStudy AI can pinpoint topics to improve."}
                  </p>
                </div>
              </div>
            ) : (
              weakTopics.map((topic) => {
                const pct = Math.min(100, Math.round(topic.accuracy_percentage));
                return (
                  <div
                    key={`${topic.subject_id}-${topic.topic_id ?? topic.topic_name}`}
                    className="space-y-1.5 rounded-2xl border border-[#E255EA]/20 bg-white p-3.5 shadow-xs"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs font-bold">
                      <span className="truncate text-brand-ink">
                        {topic.subject_name} — {topic.topic_name}
                      </span>
                      <span className="shrink-0 font-extrabold text-[#C438CC]">{pct}%</span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-[#FCEBFF]">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#5B44C6] to-[#E255EA]"
                        style={{ width: `${Math.max(4, pct)}%` }}
                      />
                    </div>
                    <p className="text-[11px] text-brand-muted">
                      {topic.correct_answers}/{topic.total_attempted} correct answers
                    </p>
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>
      </div>

      {/* Bottom 2-Column Row: Violet/Orchid Learning Activity Wave Chart & Soft Peach Recommended Practice */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="border-brand-cream-dark bg-white shadow-card">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="flex items-center gap-2 text-base">
              <TrendingUp className="h-4 w-4 text-[#5B44C6]" />
              {usesQuizTrend ? "Learning Activity — Recent Quizzes" : "Learning Activity — Last 7 Days"}
            </CardTitle>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-[#5B44C6]">
                <span className="h-2 w-2 rounded-full bg-[#5B44C6]" />
                {usesQuizTrend ? "Accuracy %" : "Minutes"}
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-[#E255EA]">
                <span className="h-2 w-2 rounded-full bg-[#E255EA]" />
                Trend
              </span>
            </div>
          </CardHeader>
          <CardContent>
            {!hasAnyChartActivity || chartPoints.length === 0 ? (
              <div className="flex flex-col items-center justify-center gap-2 rounded-2xl bg-[#F7F7FC] px-4 py-8 text-center">
                <p className="text-xs font-extrabold text-brand-ink">No recorded trend yet</p>
                <p className="max-w-xs text-xs text-brand-muted">
                  Complete your first study session or practice quiz to plot your real learning
                  activity curve here.
                </p>
              </div>
            ) : (
              <div className="space-y-2 pt-2">
                <svg
                  viewBox="0 0 360 128"
                  className="h-36 w-full overflow-visible"
                  role="img"
                  aria-label="Recent learning progress trend chart"
                >
                  <defs>
                    <linearGradient id="progressAreaGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#5B44C6" stopOpacity="0.28" />
                      <stop offset="65%" stopColor="#E255EA" stopOpacity="0.12" />
                      <stop offset="100%" stopColor="#E255EA" stopOpacity="0.01" />
                    </linearGradient>
                  </defs>
                  {[25, 55, 85, 110].map((y) => (
                    <line
                      key={y}
                      x1="16"
                      y1={y}
                      x2="344"
                      y2={y}
                      stroke="#ECEBF7"
                      strokeDasharray="3 3"
                      strokeWidth="1"
                    />
                  ))}
                  {(() => {
                    const count = Math.max(1, chartPoints.length - 1);
                    const coords = chartPoints.map((p, i) => {
                      const x = 24 + (i / count) * 312;
                      const y = 108 - (p.value / maxChartVal) * 86;
                      return { ...p, x, y };
                    });
                    const polyLine = coords.map((c) => `${c.x},${c.y}`).join(" ");
                    const areaPath = `M ${coords[0].x},110 L ${coords
                      .map((c) => `${c.x},${c.y}`)
                      .join(" L ")} L ${coords[coords.length - 1].x},110 Z`;
                    return (
                      <>
                        <path d={areaPath} fill="url(#progressAreaGrad)" />
                        <polyline
                          fill="none"
                          stroke="#5B44C6"
                          strokeWidth="3"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          points={polyLine}
                        />
                        {coords.map((c) => (
                          <g key={c.label}>
                            <circle
                              cx={c.x}
                              cy={c.y}
                              r="4.5"
                              fill="#5B44C6"
                              stroke="#FFFFFF"
                              strokeWidth="2"
                            />
                            <text
                              x={c.x}
                              y={Math.max(12, c.y - 10)}
                              textAnchor="middle"
                              fontSize="9.5"
                              fontWeight="700"
                              fill="#1F1D36"
                            >
                              {c.value}
                              {c.unit}
                            </text>
                            <text
                              x={c.x}
                              y="124"
                              textAnchor="middle"
                              fontSize="9.5"
                              fontWeight="600"
                              fill="#7A7894"
                            >
                              {c.label}
                            </text>
                          </g>
                        ))}
                      </>
                    );
                  })()}
                </svg>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Soft Warm Peach Recommended Practice Card (Matching Bottom-Left Reference Card) */}
        <Card className="border-[#FBB03B]/30 bg-[#FFF6EA] shadow-card">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <CardTitle className="flex items-center gap-2 text-base text-brand-ink">
              <Lightbulb className="h-4 w-4 text-[#F3961C]" />
              Recommended Practice Today
            </CardTitle>
            <Badge variant="yellow">Personalized</Badge>
          </CardHeader>
          <CardContent className="space-y-3">
            {recommendations.length > 0 ? (
              recommendations.slice(0, 3).map((rec, idx) => {
                const theme = getSubjectTheme(rec.subject_name);
                const SubjectIcon = theme.icon;
                return (
                  <div
                    key={`${rec.subject_id}-${rec.topic_id ?? idx}`}
                    className="flex items-start gap-3 rounded-2xl border border-white bg-white/95 p-3 shadow-xs"
                  >
                    <span
                      className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${theme.iconBgClass} ${theme.iconTextClass}`}
                    >
                      <SubjectIcon className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-extrabold text-brand-ink">
                        {rec.subject_name} — {rec.topic_name ?? rec.chapter_title ?? rec.suggested_action}
                      </p>
                      <p className="mt-0.5 text-[11px] text-brand-muted">{rec.message}</p>
                    </div>
                  </div>
                );
              })
            ) : subjectProgress.length > 0 ? (
              subjectProgress.slice(0, 2).map((subj) => {
                const theme = getSubjectTheme(subj.subject_name);
                const SubjectIcon = theme.icon;
                return (
                  <div
                    key={subj.subject_id}
                    className="flex items-center justify-between gap-3 rounded-2xl border border-white bg-white/95 p-3 shadow-xs"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span
                        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${theme.iconBgClass} ${theme.iconTextClass}`}
                      >
                        <SubjectIcon className="h-4 w-4" />
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-xs font-extrabold text-brand-ink">
                          {subj.subject_name} — Practice Quiz
                        </p>
                        <p className="text-[11px] text-brand-muted">
                          {subj.completed_chapters}/{subj.total_chapters} chapters completed
                        </p>
                      </div>
                    </div>
                    <Badge variant="green">Ready</Badge>
                  </div>
                );
              })
            ) : (
              <p className="rounded-2xl bg-white/90 p-4 text-xs text-brand-muted">
                Start a quick practice quiz or daily challenge to unlock tailored practice targets.
              </p>
            )}

            <Button
              variant="primary"
              className="w-full rounded-xl bg-[#5B44C6] font-extrabold text-white shadow-sm hover:bg-[#4632A8]"
              asChild
            >
              <Link href="/dashboard/practice">
                Start Practice
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
