"use client";

import type {
  AssessmentPerformanceOverview,
  AssessmentRecommendationItem,
  ChapterAssessmentPerformance,
  StreakSummary,
  StudyTimeAnalytics,
  SubjectAnalyticsResponse,
  TaskAnalytics,
  TopicAssessmentPerformance,
} from "@smartstudy/shared-types";
import { AlertCircle, CheckCircle2, Clock, Info, TrendingUp } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { ChapterPerformanceChart } from "@/components/assessment/analysis-charts";
import {
  RevisionRecommendation,
  TopicPerformanceCard,
} from "@/components/assessment/result-summary";
import { StudentShell } from "@/components/layout/student-shell";
import { StreakCard } from "@/components/planner/goal-progress";
import { SubjectDistributionChart, WeeklyStudyChart } from "@/components/planner/study-charts";
import { SubjectProgressCard } from "@/components/planner/subject-progress-card";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";
import { formatMinutesCompact, plannerApi } from "@/lib/planner-api";

export default function AnalyticsPage() {
  const [studyTime, setStudyTime] = useState<StudyTimeAnalytics | null>(null);
  const [subjectAnalytics, setSubjectAnalytics] = useState<SubjectAnalyticsResponse | null>(null);
  const [taskAnalytics, setTaskAnalytics] = useState<TaskAnalytics | null>(null);
  const [streak, setStreak] = useState<StreakSummary | null>(null);
  const [assessmentOverview, setAssessmentOverview] =
    useState<AssessmentPerformanceOverview | null>(null);
  const [chapterPerf, setChapterPerf] = useState<ChapterAssessmentPerformance[]>([]);
  const [topicPerf, setTopicPerf] = useState<TopicAssessmentPerformance[]>([]);
  const [recommendations, setRecommendations] = useState<AssessmentRecommendationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [timeData, subjData, taskData, streakData] = await Promise.all([
        plannerApi.getStudyTimeAnalytics(),
        plannerApi.getSubjectAnalytics(),
        plannerApi.getTaskAnalytics(),
        plannerApi.getStreaks(),
      ]);
      setStudyTime(timeData);
      setSubjectAnalytics(subjData);
      setTaskAnalytics(taskData);
      setStreak(streakData);

      const [ovRes, chRes, tpRes, recRes] = await Promise.allSettled([
        assessmentApi.getPerformanceOverview(),
        assessmentApi.getChapterPerformance(),
        assessmentApi.getTopicPerformance(),
        assessmentApi.getRecommendations(),
      ]);
      if (ovRes.status === "fulfilled") setAssessmentOverview(ovRes.value);
      if (chRes.status === "fulfilled") setChapterPerf(chRes.value);
      if (tpRes.status === "fulfilled") setTopicPerf(tpRes.value);
      if (recRes.status === "fulfilled") setRecommendations(recRes.value);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study analytics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  return (
    <StudentShell>
      <div className="space-y-8">
        <div>
          <h1 className="text-3xl font-extrabold text-brand-ink">Student Study Analytics</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Real study-time metrics, task completion rates, and syllabus coverage calculated from
            your recorded sessions.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading || !studyTime || !subjectAnalytics || !taskAnalytics || !streak ? (
          <div className="py-20">
            <Spinner label="Calculating your study analytics..." />
          </div>
        ) : (
          <>
            {/* Top KPI Cards */}
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    7-Day Study Time <Clock className="h-4 w-4 text-brand-blue" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {formatMinutesCompact(studyTime.weekly_total_minutes)}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Avg {studyTime.average_daily_minutes_7d} min / day
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    30-Day Study Time <TrendingUp className="h-4 w-4 text-brand-green" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {formatMinutesCompact(studyTime.monthly_total_minutes)}
                  </p>
                  <p className="text-xs text-brand-muted">Across all completed sessions</p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Task Completion <CheckCircle2 className="h-4 w-4 text-brand-green" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {taskAnalytics.completion_rate_percentage.toFixed(0)}%
                  </p>
                  <p className="text-xs text-brand-muted">
                    {taskAnalytics.completed_tasks} completed • {taskAnalytics.skipped_tasks} skipped
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Most Studied <AlertCircle className="h-4 w-4 text-brand-coral" />
                  </p>
                  <p className="text-xl font-extrabold text-brand-ink">
                    {subjectAnalytics.most_studied_subject ?? "None yet"}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Least studied: {subjectAnalytics.least_studied_subject ?? "—"}
                  </p>
                </CardContent>
              </Card>
            </section>

            {/* Charts */}
            <div className="grid gap-6 lg:grid-cols-2">
              <WeeklyStudyChart
                points={studyTime.last_7_days}
                weeklyTotalMinutes={studyTime.weekly_total_minutes}
                averageDailyMinutes={studyTime.average_daily_minutes_7d}
              />
              <SubjectDistributionChart items={studyTime.subject_study_time} />
            </div>

            {/* Task Breakdown & Streak */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle>Planner Task Breakdown</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <div className="rounded-2xl bg-brand-cream/50 p-3.5">
                    <p className="text-2xl font-extrabold text-brand-ink">
                      {taskAnalytics.total_tasks}
                    </p>
                    <p className="text-xs font-bold text-brand-muted">Total Tasks</p>
                  </div>
                  <div className="rounded-2xl bg-brand-green-soft/60 p-3.5">
                    <p className="text-2xl font-extrabold text-brand-green-dark">
                      {taskAnalytics.completed_tasks}
                    </p>
                    <p className="text-xs font-bold text-brand-muted">Completed</p>
                  </div>
                  <div className="rounded-2xl bg-brand-blue-soft/60 p-3.5">
                    <p className="text-2xl font-extrabold text-brand-blue">
                      {taskAnalytics.pending_tasks + taskAnalytics.in_progress_tasks}
                    </p>
                    <p className="text-xs font-bold text-brand-muted">Active / Pending</p>
                  </div>
                  <div className="rounded-2xl bg-brand-coral-soft/50 p-3.5">
                    <p className="text-2xl font-extrabold text-brand-coral">
                      {taskAnalytics.rescheduled_tasks}
                    </p>
                    <p className="text-xs font-bold text-brand-muted">Rescheduled</p>
                  </div>
                  <div className="rounded-2xl bg-brand-cream/50 p-3.5">
                    <p className="text-2xl font-extrabold text-brand-muted">
                      {taskAnalytics.skipped_tasks}
                    </p>
                    <p className="text-xs font-bold text-brand-muted">Skipped</p>
                  </div>
                </CardContent>
              </Card>

              <StreakCard streak={streak} />
            </div>

            {/* Subject Attention Section with Transparent Methodology Note */}
            <section className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xl font-extrabold text-brand-ink">
                  Subject Activity &amp; Attention Overview
                </h2>
                <Badge variant="coral">
                  {subjectAnalytics.subjects_requiring_attention.length} need attention
                </Badge>
              </div>
              <Alert variant="info">
                <span className="inline-flex items-start gap-2">
                  <Info className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{subjectAnalytics.methodology_note}</span>
                </span>
              </Alert>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {subjectAnalytics.subjects.map((subject) => (
                  <SubjectProgressCard key={subject.subject_id} subject={subject} />
                ))}
              </div>
            </section>

            {/* Phase 5 Knowledge Assessment & Topic Performance */}
            {assessmentOverview ? (
              <section className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-xl font-extrabold text-brand-ink">
                    Quiz &amp; Mock Exam Performance
                  </h2>
                  <Badge variant="blue">
                    {assessmentOverview.average_mcq_accuracy.toFixed(1)}% Avg MCQ Accuracy
                  </Badge>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <Card>
                    <CardContent className="p-4">
                      <p className="text-xs font-bold uppercase text-brand-muted">
                        Quizzes Completed
                      </p>
                      <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                        {assessmentOverview.total_quizzes_attempted}
                      </p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <p className="text-xs font-bold uppercase text-brand-muted">
                        Mock Exams Taken
                      </p>
                      <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                        {assessmentOverview.total_mock_tests_attempted}
                      </p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <p className="text-xs font-bold uppercase text-brand-muted">
                        Questions Practiced
                      </p>
                      <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                        {assessmentOverview.total_questions_practiced}
                      </p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <p className="text-xs font-bold uppercase text-brand-muted">Best Score</p>
                      <p className="mt-1 text-2xl font-extrabold text-brand-green-dark">
                        {assessmentOverview.highest_quiz_percentage.toFixed(1)}%
                      </p>
                    </CardContent>
                  </Card>
                </div>

                {chapterPerf.length > 0 ? (
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-base">Chapter Accuracy Breakdown</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <ChapterPerformanceChart chapters={chapterPerf} />
                    </CardContent>
                  </Card>
                ) : null}

                {topicPerf.length > 0 ? (
                  <div className="space-y-3">
                    <h3 className="text-base font-extrabold text-brand-ink">
                      Topic-Wise Performance
                    </h3>
                    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                      {topicPerf.map((tp) => (
                        <TopicPerformanceCard
                          key={tp.topic_id ?? `${tp.subject_id}-${tp.topic_name}`}
                          item={tp}
                        />
                      ))}
                    </div>
                  </div>
                ) : null}

                {recommendations.length > 0 ? (
                  <div className="space-y-3">
                    <h3 className="text-base font-extrabold text-brand-ink">
                      Recommended Revision Actions
                    </h3>
                    <div className="grid gap-3 md:grid-cols-2">
                      {recommendations.map((rec, idx) => (
                        <RevisionRecommendation
                          key={`${rec.topic_id ?? rec.subject_id}-${idx}`}
                          rec={rec}
                        />
                      ))}
                    </div>
                  </div>
                ) : null}
              </section>
            ) : null}
          </>
        )}
      </div>
    </StudentShell>
  );
}
