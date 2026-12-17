"use client";

import type {
  ChapterProgressItem,
  StudyPlanItem,
  StudyPlanSummaryItem,
  StudyPlanTaskItem,
  StudyTaskType,
  Subject,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  CalendarClock,
  Info,
  Pause,
  Play,
  Plus,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  X,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { StudyTaskCard } from "@/components/planner/today-schedule";
import { WeeklyTimetableGrid } from "@/components/planner/weekly-timetable-grid";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { plannerApi } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

export default function StudyPlannerPage() {
  const [activePlan, setActivePlan] = useState<StudyPlanItem | null>(null);
  const [history, setHistory] = useState<StudyPlanSummaryItem[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);
  const [viewMode, setViewMode] = useState<"timetable" | "weekly" | "daily">("timetable");
  const [daysCount, setDaysCount] = useState<number>(7);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Add / Edit Task Modal State
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<StudyPlanTaskItem | null>(null);
  const [taskSubjectId, setTaskSubjectId] = useState("");
  const [taskChapterId, setTaskChapterId] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskType, setTaskType] = useState<StudyTaskType>("learning");
  const [taskDate, setTaskDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [taskStartTime, setTaskStartTime] = useState("16:00");
  const [taskEndTime, setTaskEndTime] = useState("16:45");

  const loadPlanner = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [plan, plansList, profRes, chList] = await Promise.all([
        plannerApi.getActivePlan(),
        plannerApi.listPlans(),
        apiClient.get<{ subjects: Subject[] }>("/students/profile"),
        plannerApi.getChapterProgress(),
      ]);
      setActivePlan(plan);
      setHistory(plansList);
      const subs = profRes.data.subjects ?? [];
      setSubjects(subs);
      if (subs[0]) setTaskSubjectId((prev) => prev || subs[0].id);
      setChapters(chList);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study planner."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPlanner();
  }, [loadPlanner]);

  const handleGenerate = async () => {
    setWorking(true);
    setError(null);
    setNotice(null);
    try {
      const created = await plannerApi.generatePlan({ days_count: daysCount });
      setActivePlan(created);
      const updatedList = await plannerApi.listPlans();
      setHistory(updatedList);
      setNotice("New rule-based study plan generated successfully.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to generate study plan."));
    } finally {
      setWorking(false);
    }
  };

  const handlePauseOrResume = async () => {
    if (!activePlan) return;
    setWorking(true);
    setError(null);
    try {
      const updated =
        activePlan.status === "active"
          ? await plannerApi.pausePlan(activePlan.id)
          : await plannerApi.resumePlan(activePlan.id);
      setActivePlan(updated);
      setNotice(
        updated.status === "paused" ? "Study plan paused." : "Study plan resumed."
      );
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to update plan status."));
    } finally {
      setWorking(false);
    }
  };

  const handleRegenerateToday = async () => {
    if (!activePlan) return;
    setWorking(true);
    setError(null);
    try {
      const updated = await plannerApi.regenerateDay(activePlan.id);
      setActivePlan(updated);
      setNotice("Today's pending tasks were regenerated (completed tasks preserved).");
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to regenerate today's schedule."));
    } finally {
      setWorking(false);
    }
  };

  const handleCompleteTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    setError(null);
    try {
      await plannerApi.completeTask(taskId);
      await loadPlanner();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not complete task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const handleSkipTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    setError(null);
    try {
      await plannerApi.skipTask(taskId);
      await loadPlanner();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not skip task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const handleRescheduleTask = async (
    taskId: string,
    payload: { scheduled_date: string; start_time?: string }
  ) => {
    setBusyTaskId(taskId);
    setError(null);
    try {
      await plannerApi.rescheduleTask(taskId, payload);
      await loadPlanner();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not reschedule task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const openAddTaskModal = () => {
    setEditingTask(null);
    setTaskTitle("");
    setTaskChapterId("");
    setTaskType("learning");
    setTaskDate(new Date().toISOString().slice(0, 10));
    setTaskStartTime("16:00");
    setTaskEndTime("16:45");
    setTaskModalOpen(true);
  };

  const openEditTaskModal = (task: StudyPlanTaskItem) => {
    setEditingTask(task);
    setTaskSubjectId(task.subject_id);
    setTaskChapterId(task.chapter_id ?? "");
    setTaskTitle(task.task_title);
    setTaskType(task.task_type);
    setTaskDate(task.scheduled_date);
    setTaskStartTime((task.start_time ?? "16:00:00").slice(0, 5));
    setTaskEndTime((task.end_time ?? "16:45:00").slice(0, 5));
    setTaskModalOpen(true);
  };

  const handleSaveTaskModal = async () => {
    if (!taskTitle.trim() || (!editingTask && !taskSubjectId)) {
      setError("Please select a subject and enter a study task title.");
      return;
    }
    setWorking(true);
    setError(null);
    setNotice(null);
    try {
      if (editingTask) {
        await plannerApi.updateTask(editingTask.id, {
          task_title: taskTitle.trim(),
          scheduled_date: taskDate,
          start_time: `${taskStartTime}:00`,
          end_time: `${taskEndTime}:00`,
        });
        setNotice("Study task updated.");
      } else {
        await plannerApi.createTask({
          subject_id: taskSubjectId,
          chapter_id: taskChapterId || null,
          task_title: taskTitle.trim(),
          task_type: taskType,
          scheduled_date: taskDate,
          start_time: `${taskStartTime}:00`,
          end_time: `${taskEndTime}:00`,
        });
        setNotice("Study task added to your weekly timetable.");
      }
      setTaskModalOpen(false);
      await loadPlanner();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save study task."));
    } finally {
      setWorking(false);
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    setError(null);
    try {
      await plannerApi.deleteTask(taskId);
      setNotice("Study task deleted.");
      await loadPlanner();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to delete study task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  const subjectChapters = useMemo(
    () => chapters.filter((c) => c.subject_id === taskSubjectId),
    [chapters, taskSubjectId]
  );

  const tasksByDate = useMemo(() => {
    if (!activePlan) return [] as Array<[string, StudyPlanItem["tasks"]]>;
    const grouped = new Map<string, StudyPlanItem["tasks"]>();
    for (const task of activePlan.tasks) {
      const list = grouped.get(task.scheduled_date) ?? [];
      list.push(task);
      grouped.set(task.scheduled_date, list);
    }
    const entries = Array.from(grouped.entries()).sort(([a], [b]) => a.localeCompare(b));
    if (viewMode === "daily" && entries.length > 0) {
      const todayIso = new Date().toISOString().slice(0, 10);
      const todayEntry = entries.find(([d]) => d === todayIso);
      return todayEntry ? [todayEntry] : [entries[0]];
    }
    return entries;
  }, [activePlan, viewMode]);

  return (
    <StudentShell>
      <div className="space-y-6">
        {/* Vibrant Study Planner Banner (Inspired by Reference Screenshot) */}
        <section className="rounded-3xl bg-gradient-to-r from-[#5B44C6] via-[#6B5CE7] to-[#3B82F6] p-5 text-white shadow-soft sm:p-6">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-0.5 text-[11px] font-extrabold">
                <Sparkles className="h-3.5 w-3.5 text-[#FBB03B]" />
                Smart Study Planner · Zuno AI
              </span>
              <h1 className="mt-1.5 font-heading text-2xl font-extrabold tracking-tight sm:text-3xl">
                Study Planner &amp; Weekly Timetable
              </h1>
              <p className="mt-1 text-xs text-white/90 sm:text-sm">
                Color-coded weekly timetable synced to your Punjab Board subjects, chapters, and
                exam goals.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Plan duration in days"
                value={daysCount}
                onChange={(e) => setDaysCount(Number(e.target.value))}
                className="h-10 rounded-xl border border-white/30 bg-white/15 px-3 text-xs font-extrabold text-white backdrop-blur"
              >
                <option value={7} className="text-brand-ink">7-Day Plan</option>
                <option value={14} className="text-brand-ink">14-Day Plan</option>
                <option value={30} className="text-brand-ink">30-Day Plan</option>
              </select>
              <Button
                variant="green"
                className="h-10 rounded-xl bg-[#52C072] font-extrabold text-white hover:bg-[#389A56]"
                disabled={working}
                onClick={openAddTaskModal}
              >
                <Plus className="h-4 w-4" />
                Add Study Task
              </Button>
              <Button
                variant="primary"
                className="h-10 rounded-xl bg-white font-extrabold text-[#5B44C6] hover:bg-white/90"
                disabled={working}
                onClick={() => void handleGenerate()}
              >
                <Sparkles className="h-4 w-4" />
                {working ? "Generating..." : activePlan ? "Generate New Plan" : "Generate Plan"}
              </Button>
              <Button
                variant="outline"
                className="h-10 rounded-xl border-white/35 bg-white/10 font-bold text-white hover:bg-white/20 hover:text-white"
                asChild
              >
                <Link href="/dashboard/settings/study-preferences">
                  <SlidersHorizontal className="h-4 w-4" />
                  Preferences
                </Link>
              </Button>
            </div>
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {loading ? (
          <div className="py-20">
            <Spinner label="Loading your study plan..." />
          </div>
        ) : !activePlan ? (
          <Card>
            <CardContent className="space-y-4 p-10 text-center">
              <CalendarClock className="mx-auto h-10 w-10 text-brand-blue" />
              <h2 className="text-xl font-extrabold text-brand-ink">No Active Study Plan Yet</h2>
              <p className="mx-auto max-w-md text-sm text-brand-muted">
                First review your preferred daily study window and priority subjects, then generate
                a personalized daily and weekly schedule.
              </p>
              <div className="flex flex-wrap justify-center gap-3">
                <Button variant="primary" disabled={working} onClick={() => void handleGenerate()}>
                  Generate 7-Day Plan Now
                </Button>
                <Button variant="outline" asChild>
                  <Link href="/dashboard/settings/study-preferences">Configure Preferences</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <>
            {/* Plan Summary Bar */}
            <Card className="border-brand-blue/25">
              <CardContent className="space-y-4 p-6">
                <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-xl font-extrabold text-brand-ink">{activePlan.title}</h2>
                      <Badge variant={activePlan.status === "active" ? "green" : "coral"}>
                        {activePlan.status}
                      </Badge>
                      <Badge variant="outline">{activePlan.generation_method}</Badge>
                    </div>
                    <p className="text-sm text-brand-muted">
                      {formatDateReadable(activePlan.start_date)} –{" "}
                      {formatDateReadable(activePlan.end_date)} • Target{" "}
                      <strong>{activePlan.daily_target_minutes} min/day</strong> • Sessions{" "}
                      {activePlan.preferred_session_minutes}m + {activePlan.break_duration_minutes}m
                      breaks • {activePlan.completed_tasks}/{activePlan.total_tasks} tasks done
                    </p>
                    {activePlan.plan_summary ? (
                      <p className="text-xs text-brand-ink/80">{activePlan.plan_summary}</p>
                    ) : null}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={working}
                      onClick={() => void handleRegenerateToday()}
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Regenerate Today
                    </Button>
                    <Button
                      size="sm"
                      variant={activePlan.status === "active" ? "coral" : "green"}
                      disabled={working}
                      onClick={() => void handlePauseOrResume()}
                    >
                      {activePlan.status === "active" ? (
                        <>
                          <Pause className="h-3.5 w-3.5" />
                          Pause Plan
                        </>
                      ) : (
                        <>
                          <Play className="h-3.5 w-3.5" />
                          Resume Plan
                        </>
                      )}
                    </Button>
                  </div>
                </div>

                {activePlan.feasibility_warning ? (
                  <Alert variant="error">
                    <span className="inline-flex items-start gap-2">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                      <span>{activePlan.feasibility_warning}</span>
                    </span>
                  </Alert>
                ) : null}
              </CardContent>
            </Card>

            {/* Subject Priority Breakdown */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Info className="h-4 w-4 text-brand-blue" />
                  Rule-Based Subject Priority Breakdown
                </CardTitle>
                <p className="text-xs text-brand-muted">
                  Priority Score = 0.35 × Attention Proxy (W) + 0.30 × Difficulty (D) + 0.20 ×
                  Exam Urgency (U) + 0.15 × Revision Need (R).
                </p>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-2">
                {activePlan.priority_breakdown.map((item) => (
                  <div
                    key={item.subject_id}
                    className="rounded-2xl border border-brand-cream-dark bg-brand-cream/35 p-4 space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-extrabold text-brand-ink">{item.subject_name}</p>
                      <Badge variant="blue">{item.priority_score.toFixed(1)} / 100</Badge>
                    </div>
                    <div className="grid grid-cols-4 gap-2 text-center text-[11px] font-bold">
                      <div className="rounded-lg bg-white p-1.5">
                        W: {item.weakness_score.toFixed(0)}
                      </div>
                      <div className="rounded-lg bg-white p-1.5">
                        D: {item.difficulty_score.toFixed(0)}
                      </div>
                      <div className="rounded-lg bg-white p-1.5">
                        U: {item.urgency_score.toFixed(0)}
                      </div>
                      <div className="rounded-lg bg-white p-1.5">
                        R: {item.revision_score.toFixed(0)}
                      </div>
                    </div>
                    <p className="text-xs text-brand-muted">{item.explanation}</p>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Visual Timetable / Daily / Weekly Schedule Toggle */}
            <section className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xl font-extrabold text-brand-ink">Scheduled Study Blocks</h2>
                <div className="inline-flex rounded-xl border border-brand-cream-dark bg-white p-1">
                  <button
                    type="button"
                    onClick={() => setViewMode("timetable")}
                    className={`rounded-lg px-3.5 py-1.5 text-xs font-bold ${
                      viewMode === "timetable" ? "bg-brand-blue text-white" : "text-brand-muted"
                    }`}
                  >
                    Weekly Timetable
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode("daily")}
                    className={`rounded-lg px-3.5 py-1.5 text-xs font-bold ${
                      viewMode === "daily" ? "bg-brand-blue text-white" : "text-brand-muted"
                    }`}
                  >
                    Daily View
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode("weekly")}
                    className={`rounded-lg px-3.5 py-1.5 text-xs font-bold ${
                      viewMode === "weekly" ? "bg-brand-blue text-white" : "text-brand-muted"
                    }`}
                  >
                    List View
                  </button>
                </div>
              </div>

              {viewMode === "timetable" ? (
                <WeeklyTimetableGrid
                  startDateIso={activePlan.start_date}
                  tasks={activePlan.tasks}
                  busyTaskId={busyTaskId}
                  onComplete={(id) => void handleCompleteTask(id)}
                  onEdit={openEditTaskModal}
                  onDelete={(id) => void handleDeleteTask(id)}
                />
              ) : (
                <div className="space-y-6">
                  {tasksByDate.map(([dayIso, dayTasks]) => (
                    <Card key={dayIso}>
                      <CardHeader className="flex flex-row items-center justify-between py-4">
                        <CardTitle className="text-base">{formatDateReadable(dayIso)}</CardTitle>
                        <Badge variant="cream">
                          {dayTasks.length} {dayTasks.length === 1 ? "task" : "tasks"} •{" "}
                          {dayTasks.reduce((sum, t) => sum + t.estimated_duration_minutes, 0)} min
                        </Badge>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        {dayTasks.map((task) => (
                          <StudyTaskCard
                            key={task.id}
                            task={task}
                            busyTaskId={busyTaskId}
                            onComplete={handleCompleteTask}
                            onSkip={handleSkipTask}
                            onReschedule={handleRescheduleTask}
                          />
                        ))}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {/* Historical Study Plans */}
        {history.length > 0 ? (
          <Card>
            <CardHeader>
              <CardTitle>Study Plan History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {history.map((plan) => (
                <div
                  key={plan.id}
                  className="flex flex-col justify-between gap-2 rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-4 sm:flex-row sm:items-center"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-bold text-brand-ink">{plan.title}</p>
                      <Badge
                        variant={
                          plan.status === "active"
                            ? "green"
                            : plan.status === "paused"
                              ? "coral"
                              : "outline"
                        }
                      >
                        {plan.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-brand-muted">
                      {formatDateReadable(plan.start_date)} – {formatDateReadable(plan.end_date)} •{" "}
                      {plan.completed_tasks}/{plan.total_tasks} tasks completed
                    </p>
                  </div>
                  <Button size="sm" variant="outline" asChild>
                    <Link href={`/dashboard/study-planner/${plan.id}`}>View Details</Link>
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        ) : null}
        {/* Add / Edit Study Task Modal */}
        {taskModalOpen ? (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4"
            role="dialog"
            aria-modal="true"
            aria-label={editingTask ? "Edit Study Task" : "Add Study Task"}
          >
            <Card className="w-full max-w-lg shadow-2xl">
              <CardHeader className="flex flex-row items-center justify-between border-b border-brand-cream-dark">
                <CardTitle>{editingTask ? "Edit Study Task" : "Add Custom Study Task"}</CardTitle>
                <button
                  type="button"
                  onClick={() => setTaskModalOpen(false)}
                  aria-label="Close modal"
                  className="rounded-lg p-1 text-brand-muted hover:bg-brand-cream"
                >
                  <X className="h-5 w-5" />
                </button>
              </CardHeader>
              <CardContent className="space-y-4 p-5">
                {!editingTask ? (
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <label className="text-xs font-bold text-brand-muted">Subject</label>
                      <select
                        value={taskSubjectId}
                        onChange={(e) => {
                          setTaskSubjectId(e.target.value);
                          setTaskChapterId("");
                        }}
                        className="mt-1 h-10 w-full rounded-xl border border-brand-cream-dark bg-white px-3 text-sm font-semibold"
                      >
                        {subjects.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="text-xs font-bold text-brand-muted">
                        Chapter (Optional)
                      </label>
                      <select
                        value={taskChapterId}
                        onChange={(e) => setTaskChapterId(e.target.value)}
                        className="mt-1 h-10 w-full rounded-xl border border-brand-cream-dark bg-white px-3 text-sm font-semibold"
                      >
                        <option value="">General / Any Chapter</option>
                        {subjectChapters.map((ch) => (
                          <option key={ch.chapter_id} value={ch.chapter_id}>
                            Ch. {ch.chapter_number}: {ch.chapter_title}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                ) : null}

                <div>
                  <label className="text-xs font-bold text-brand-muted">Task Title</label>
                  <Input
                    value={taskTitle}
                    onChange={(e) => setTaskTitle(e.target.value)}
                    placeholder="e.g. Revise Newton's Laws & Numericals"
                    className="mt-1"
                  />
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <label className="text-xs font-bold text-brand-muted">Date</label>
                    <Input
                      type="date"
                      value={taskDate}
                      onChange={(e) => setTaskDate(e.target.value)}
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-bold text-brand-muted">Start Time</label>
                    <Input
                      type="time"
                      value={taskStartTime}
                      onChange={(e) => setTaskStartTime(e.target.value)}
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-bold text-brand-muted">End Time</label>
                    <Input
                      type="time"
                      value={taskEndTime}
                      onChange={(e) => setTaskEndTime(e.target.value)}
                      className="mt-1"
                    />
                  </div>
                </div>

                {!editingTask ? (
                  <div>
                    <label className="text-xs font-bold text-brand-muted">Task Type</label>
                    <div className="mt-1.5 flex gap-2">
                      {(["learning", "revision", "practice"] as const).map((t) => (
                        <button
                          key={t}
                          type="button"
                          onClick={() => setTaskType(t)}
                          className={`rounded-xl px-3.5 py-1.5 text-xs font-bold capitalize transition ${
                            taskType === t
                              ? "bg-brand-blue text-white"
                              : "bg-brand-cream text-brand-ink hover:bg-brand-cream-dark"
                          }`}
                        >
                          {t}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}

                <div className="flex justify-end gap-2 pt-2">
                  <Button variant="outline" onClick={() => setTaskModalOpen(false)}>
                    Cancel
                  </Button>
                  <Button disabled={working} onClick={() => void handleSaveTaskModal()}>
                    {working ? "Saving..." : editingTask ? "Save Changes" : "Add to Timetable"}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        ) : null}
      </div>
    </StudentShell>
  );
}
