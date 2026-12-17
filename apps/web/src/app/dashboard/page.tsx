"use client";

import type {
  AssessmentPerformanceOverview,
  AssessmentRecommendationItem,
  PersonalizedDashboardResponse,
  StudyTimeAnalytics,
  TopicAssessmentPerformance,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  ClipboardList,
  Gamepad2,
  Repeat,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentAnalyticsShowcase } from "@/components/dashboard/student-analytics-showcase";
import { DashboardGamificationStrip } from "@/components/gamification/streak-and-widgets";
import { StudentShell } from "@/components/layout/student-shell";
import { DailyOverviewCards } from "@/components/planner/daily-overview-cards";
import { SubjectProgressCard } from "@/components/planner/subject-progress-card";
import { TodaySchedule } from "@/components/planner/today-schedule";
import { WelcomeHeader } from "@/components/planner/welcome-header";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";
import { formatClockTime, plannerApi } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

const CORE_LEARNING_DOCK = [
  {
    title: "Ask Zuno (AI Tutor)",
    desc: "Textbook-grounded help in English, Urdu & Roman Urdu.",
    href: "/dashboard/ai-tutor",
    icon: Bot,
    accent: "bg-brand-blue-soft text-brand-blue",
  },
  {
    title: "Digital Library & Papers",
    desc: "Textbooks, notes, past papers, model papers & schemes.",
    href: "/dashboard/library",
    icon: BookOpen,
    accent: "bg-brand-green-soft text-brand-green-dark",
  },
  {
    title: "Quizzes & Timed Mocks",
    desc: "Verified chapter drills, past paper MCQs & board mock tests.",
    href: "/dashboard/practice",
    icon: ClipboardList,
    accent: "bg-brand-coral-soft text-brand-coral",
  },
  {
    title: "FunZone & Flashcards",
    desc: "Brain Blast, Memory Match, Math Puzzles, Science Explorer & Flashcards.",
    href: "/dashboard/funzone",
    icon: Gamepad2,
    accent: "bg-brand-blue-soft text-brand-blue",
  },
];

export default function StudentDashboardPage() {
  const [dashboard, setDashboard] = useState<PersonalizedDashboardResponse | null>(null);
  const [assessmentOverview, setAssessmentOverview] =
    useState<AssessmentPerformanceOverview | null>(null);
  const [topicPerformance, setTopicPerformance] = useState<TopicAssessmentPerformance[]>([]);
  const [recommendations, setRecommendations] = useState<AssessmentRecommendationItem[]>([]);
  const [studyTime, setStudyTime] = useState<StudyTimeAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await plannerApi.getDashboard();
      setDashboard(response);

      const [ovRes, topicRes, recRes, timeRes] = await Promise.allSettled([
        assessmentApi.getPerformanceOverview(),
        assessmentApi.getTopicPerformance(),
        assessmentApi.getRecommendations(),
        plannerApi.getStudyTimeAnalytics(),
      ]);
      if (ovRes.status === "fulfilled") setAssessmentOverview(ovRes.value);
      if (topicRes.status === "fulfilled") setTopicPerformance(topicRes.value);
      if (recRes.status === "fulfilled") setRecommendations(recRes.value);
      if (timeRes.status === "fulfilled") setStudyTime(timeRes.value);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your personalized dashboard right now."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleCompleteTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    setActionError(null);
    try {
      await plannerApi.completeTask(taskId);
      await loadDashboard();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Failed to complete task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const handleSkipTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    setActionError(null);
    try {
      await plannerApi.skipTask(taskId);
      await loadDashboard();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Failed to skip task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const handleRescheduleTask = async (
    taskId: string,
    payload: { scheduled_date: string; start_time?: string }
  ) => {
    setBusyTaskId(taskId);
    setActionError(null);
    try {
      await plannerApi.rescheduleTask(taskId, payload);
      await loadDashboard();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Failed to reschedule task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  return (
    <StudentShell>
      {loading ? (
        <div className="py-24">
          <Spinner label="Loading your personalized dashboard..." />
        </div>
      ) : error || !dashboard ? (
        <Card className="mx-auto max-w-lg">
          <CardContent className="space-y-4 p-6 text-center">
            <Alert variant="error">{error ?? "Dashboard data unavailable."}</Alert>
            <Button onClick={() => void loadDashboard()}>Retry</Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-7">
          <WelcomeHeader dashboard={dashboard} />

          {dashboard.active_session ? (
            <Alert variant="info">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  You have an active study session for{" "}
                  <strong>{dashboard.active_session.subject_name}</strong> (
                  {dashboard.active_session.status}).
                </span>
                <Button size="sm" variant="primary" asChild>
                  <Link href="/dashboard/study-session">Return to Timer</Link>
                </Button>
              </div>
            </Alert>
          ) : null}

          {actionError ? <Alert variant="error">{actionError}</Alert> : null}

          {/* EduPlay Pastel Summary Cards, Subject Performance, Weak Topics & Progress */}
          <StudentAnalyticsShowcase
            dailyGoal={dashboard.daily_goal}
            streak={dashboard.streak}
            subjectProgress={dashboard.subject_progress}
            assessmentOverview={assessmentOverview}
            topicPerformance={topicPerformance}
            recommendations={recommendations}
            studyTime={studyTime}
          />

          <DailyOverviewCards dailyGoal={dashboard.daily_goal} streak={dashboard.streak} />

          <DashboardGamificationStrip />

          {/* Continue Learning Highlight */}
          {(() => {
            const nextTask = dashboard.today_tasks.find((t) => t.status !== "completed");
            const primarySubject = dashboard.subject_progress[0];
            const continueTitle = dashboard.active_session
              ? `Resume ${dashboard.active_session.subject_name} Study Session`
              : nextTask
                ? `Next Scheduled Task: ${nextTask.subject_name} — ${nextTask.task_title}`
                : primarySubject
                  ? `Jump into ${primarySubject.subject_name} Library & AI Tutor`
                  : "Pick Your First Learning Activity Today";
            const continueHref = dashboard.active_session
              ? "/dashboard/study-session"
              : nextTask
                ? "/dashboard/study-planner"
                : primarySubject?.canonical_book_id
                  ? `/dashboard/library/books/${primarySubject.canonical_book_id}`
                  : "/dashboard/library";
            return (
              <Card className="border-brand-blue/25 bg-white">
                <CardContent className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
                  <div className="flex items-center gap-3.5">
                    <StudyMascot
                      mood={dashboard.active_session || nextTask ? "happy" : "encouraging"}
                      size="sm"
                      compact
                    />
                    <div>
                      <p className="text-[11px] font-extrabold uppercase tracking-wider text-brand-blue">
                        Continue Learning
                      </p>
                      <h2 className="text-base font-extrabold text-brand-ink">{continueTitle}</h2>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button variant="primary" size="sm" asChild>
                      <Link href={continueHref}>Continue →</Link>
                    </Button>
                    <Button variant="outline" size="sm" asChild>
                      <Link href="/dashboard/ai-tutor">Ask Zuno</Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })()}

          <TodaySchedule
            tasks={dashboard.today_tasks}
            hasActivePlan={Boolean(dashboard.active_plan)}
            busyTaskId={busyTaskId}
            onComplete={handleCompleteTask}
            onSkip={handleSkipTask}
            onReschedule={handleRescheduleTask}
          />

          {/* Focused 4-Card Learning Dock (Uncluttered & Friendly) */}
          <section className="space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xl font-extrabold text-brand-ink">Explore Your Learning Tools</h2>
              <div className="flex flex-wrap gap-3 text-xs font-bold text-brand-blue">
                <Link href="/dashboard/mock-tests" className="hover:underline">
                  Mock Exams
                </Link>
                <Link href="/dashboard/past-paper-analysis" className="hover:underline">
                  Past Paper Trends
                </Link>
                <Link href="/dashboard/study-planner" className="hover:underline">
                  Study Planner
                </Link>
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {CORE_LEARNING_DOCK.map((action) => {
                const Icon = action.icon;
                return (
                  <Link key={action.href} href={action.href} className="group block">
                    <Card className="h-full transition-all group-hover:-translate-y-0.5 group-hover:border-brand-blue group-hover:shadow-soft">
                      <CardContent className="flex items-start gap-3.5 p-4">
                        <div
                          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl ${action.accent}`}
                        >
                          <Icon className="h-5 w-5" />
                        </div>
                        <div className="min-w-0">
                          <h3 className="font-extrabold text-brand-ink group-hover:text-brand-blue">
                            {action.title}
                          </h3>
                          <p className="mt-0.5 text-xs text-brand-muted">{action.desc}</p>
                        </div>
                      </CardContent>
                    </Card>
                  </Link>
                );
              })}
            </div>
          </section>

          {/* Subject Progress Summary */}
          <section className="space-y-4">
            <div className="flex flex-wrap items-end justify-between gap-2">
              <div>
                <h2 className="text-xl font-extrabold text-brand-ink">Subject Progress Summary</h2>
                <p className="text-sm text-brand-muted">
                  Chapter completion tracked against one canonical published Punjab textbook per
                  subject.
                </p>
              </div>
              <Button variant="outline" size="sm" asChild>
                <Link href="/dashboard/progress">Manage Chapters</Link>
              </Button>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {dashboard.subject_progress.map((subject) => (
                <SubjectProgressCard key={subject.subject_id} subject={subject} />
              ))}
            </div>
          </section>

          {/* Upcoming, Overdue & Revision Highlights */}
          <section className="grid gap-5 lg:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-base">Overdue Tasks</CardTitle>
                <Badge variant={dashboard.overdue_tasks.length > 0 ? "coral" : "green"}>
                  {dashboard.overdue_tasks.length}
                </Badge>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {dashboard.overdue_tasks.length === 0 ? (
                  <p className="text-xs text-brand-muted">No overdue study tasks. Great consistency!</p>
                ) : (
                  dashboard.overdue_tasks.map((t) => (
                    <div
                      key={t.id}
                      className="rounded-xl border border-brand-coral/25 bg-brand-coral-soft/30 p-3 text-xs"
                    >
                      <p className="font-bold text-brand-ink">
                        <AlertTriangle className="mr-1 inline h-3.5 w-3.5 text-brand-coral" />
                        {t.subject_name}: {t.task_title}
                      </p>
                      <p className="mt-0.5 text-brand-muted">
                        Was scheduled for {formatDateReadable(t.scheduled_date)}
                      </p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-base">Scheduled Revisions</CardTitle>
                <Badge variant="blue">{dashboard.revision_tasks.length}</Badge>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {dashboard.revision_tasks.length === 0 ? (
                  <p className="text-xs text-brand-muted">
                    Complete a chapter to automatically schedule spaced revision blocks.
                  </p>
                ) : (
                  dashboard.revision_tasks.map((t) => (
                    <div
                      key={t.id}
                      className="rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-3 text-xs"
                    >
                      <p className="font-bold text-brand-ink">
                        <Repeat className="mr-1 inline h-3.5 w-3.5 text-brand-blue" />
                        {t.subject_name}: {t.task_title}
                      </p>
                      <p className="mt-0.5 text-brand-muted">
                        {formatDateReadable(t.scheduled_date)} • {formatClockTime(t.start_time)}
                      </p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-base">Upcoming Sessions</CardTitle>
                <Badge variant="cream">{dashboard.upcoming_tasks.length}</Badge>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {dashboard.upcoming_tasks.length === 0 ? (
                  <p className="text-xs text-brand-muted">
                    No upcoming tasks queued for the next 7 days.
                  </p>
                ) : (
                  dashboard.upcoming_tasks.slice(0, 4).map((t) => (
                    <div
                      key={t.id}
                      className="rounded-xl border border-brand-cream-dark bg-white p-3 text-xs"
                    >
                      <p className="font-bold text-brand-ink">
                        {t.subject_name}: {t.task_title}
                      </p>
                      <p className="mt-0.5 text-brand-muted">
                        {formatDateReadable(t.scheduled_date)} • {formatClockTime(t.start_time)} (
                        {t.estimated_duration_minutes}m)
                      </p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </section>
        </div>
      )}
    </StudentShell>
  );
}
