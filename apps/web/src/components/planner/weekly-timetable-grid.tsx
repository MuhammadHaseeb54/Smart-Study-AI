"use client";

import type { StudyPlanTaskItem } from "@smartstudy/shared-types";
import { Bell, BookOpen, Check, Clock, Pencil, Play, Trash2 } from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";

import { formatClockTime } from "@/lib/planner-api";

interface WeeklyTimetableGridProps {
  startDateIso: string;
  tasks: StudyPlanTaskItem[];
  busyTaskId: string | null;
  onComplete: (taskId: string) => void;
  onEdit: (task: StudyPlanTaskItem) => void;
  onDelete: (taskId: string) => void;
}

interface SubjectColorSpec {
  card: string;
  badge: string;
  dot: string;
  subText: string;
}

function getPlannerSubjectStyle(subjectName: string): SubjectColorSpec {
  const s = subjectName.toLowerCase();
  if (s.includes("phys")) {
    return {
      card: "bg-[#2F80ED] text-white border-[#256ED1]",
      badge: "bg-blue-100 text-blue-800 border-blue-200",
      dot: "bg-[#2F80ED]",
      subText: "text-white/85",
    };
  }
  if (s.includes("math")) {
    return {
      card: "bg-[#8B5CF6] text-white border-[#7C3AED]",
      badge: "bg-purple-100 text-purple-800 border-purple-200",
      dot: "bg-[#8B5CF6]",
      subText: "text-white/85",
    };
  }
  if (s.includes("chem")) {
    return {
      card: "bg-[#2EB872] text-white border-[#249C5F]",
      badge: "bg-emerald-100 text-emerald-800 border-emerald-200",
      dot: "bg-[#2EB872]",
      subText: "text-white/85",
    };
  }
  if (s.includes("bio")) {
    return {
      card: "bg-[#F28C38] text-white border-[#DD7622]",
      badge: "bg-orange-100 text-orange-800 border-orange-200",
      dot: "bg-[#F28C38]",
      subText: "text-white/85",
    };
  }
  if (s.includes("eng")) {
    return {
      card: "bg-[#FBB03B] text-[#1F1D36] border-[#E59B26]",
      badge: "bg-amber-100 text-amber-900 border-amber-200",
      dot: "bg-[#FBB03B]",
      subText: "text-[#1F1D36]/80",
    };
  }
  if (s.includes("urdu")) {
    return {
      card: "bg-[#E255EA] text-white border-[#C438CC]",
      badge: "bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200",
      dot: "bg-[#E255EA]",
      subText: "text-white/85",
    };
  }
  return {
    card: "bg-[#5B44C6] text-white border-[#4632A8]",
    badge: "bg-indigo-100 text-indigo-800 border-indigo-200",
    dot: "bg-[#5B44C6]",
    subText: "text-white/85",
  };
}

function addDaysIso(baseIso: string, delta: number): string {
  const [y, m, d] = baseIso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, (m || 1) - 1, (d || 1) + delta));
  return dt.toISOString().slice(0, 10);
}

function formatDayColumnHeader(iso: string): { weekday: string; dayLabel: string } {
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, (m || 1) - 1, d || 1));
  const weekday = dt.toLocaleDateString("en-US", { weekday: "short", timeZone: "UTC" });
  const dayLabel = dt.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
  return { weekday, dayLabel };
}

export function WeeklyTimetableGrid({
  startDateIso,
  tasks,
  busyTaskId,
  onComplete,
  onEdit,
  onDelete,
}: WeeklyTimetableGridProps) {
  const todayIso = new Date().toISOString().slice(0, 10);

  const weekDays = useMemo(
    () => Array.from({ length: 7 }, (_, i) => addDaysIso(startDateIso, i)),
    [startDateIso]
  );

  const uniqueSubjects = useMemo(() => {
    const seen = new Set<string>();
    const list: string[] = [];
    for (const t of tasks) {
      if (!seen.has(t.subject_name)) {
        seen.add(t.subject_name);
        list.push(t.subject_name);
      }
    }
    return list;
  }, [tasks]);

  const tasksByDay = useMemo(() => {
    const map = new Map<string, StudyPlanTaskItem[]>();
    for (const d of weekDays) map.set(d, []);
    for (const t of tasks) {
      const bucket = map.get(t.scheduled_date);
      if (bucket) bucket.push(t);
    }
    for (const list of map.values()) {
      list.sort((a, b) => (a.start_time ?? "23:59").localeCompare(b.start_time ?? "23:59"));
    }
    return map;
  }, [weekDays, tasks]);

  const completedTasks = tasks.filter((t) => t.status === "completed");
  const pendingCount = tasks.filter((t) => t.status !== "completed" && t.status !== "skipped").length;
  const weeklyGoalPct = tasks.length > 0 ? Math.round((completedTasks.length / tasks.length) * 100) : 0;

  const totalPlannedMin = tasks.reduce((s, t) => s + t.estimated_duration_minutes, 0);
  const completedMin = completedTasks.reduce(
    (s, t) => s + (t.actual_duration_minutes || t.estimated_duration_minutes),
    0
  );
  const timeSpentPct =
    totalPlannedMin > 0 ? Math.min(100, Math.round((completedMin / totalPlannedMin) * 100)) : 0;

  const coveredSubjects = new Set(completedTasks.map((t) => t.subject_name)).size;
  const subjectMasteryPct =
    uniqueSubjects.length > 0 ? Math.round((coveredSubjects / uniqueSubjects.length) * 100) : 0;

  return (
    <section className="overflow-hidden rounded-[2rem] border-2 border-[#C8D4FF] bg-gradient-to-br from-[#EEF2FF] via-[#F4F6FF] to-[#E8F1FF] p-4 shadow-soft sm:p-6">
      {/* Screenshot-Inspired Glassy Header Strip */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-[#5B44C6] shadow-sm">
            <BookOpen className="h-5 w-5" />
          </span>
          <div>
            <h2 className="font-heading text-lg font-extrabold text-[#1F1D36] sm:text-xl">
              Weekly Visual Study Timetable
            </h2>
            <p className="text-xs font-semibold text-[#646282]">
              Color-coded subjects with real-time weekly goal, mastery &amp; time tracking
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <span className="relative inline-flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-xs font-extrabold text-[#1F1D36] shadow-sm">
            <Bell className="h-4 w-4 text-[#FBB03B]" />
            {pendingCount} pending task{pendingCount === 1 ? "" : "s"}
            {pendingCount > 0 ? (
              <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#EF4444] px-1 text-[10px] font-extrabold text-white">
                {pendingCount}
              </span>
            ) : null}
          </span>
        </div>
      </div>

      {/* Subject Legend Pills */}
      {uniqueSubjects.length > 0 ? (
        <div className="mb-4 flex flex-wrap items-center gap-2">
          {uniqueSubjects.map((subj) => {
            const style = getPlannerSubjectStyle(subj);
            return (
              <span
                key={subj}
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-extrabold shadow-2xs ${style.badge}`}
              >
                <span className={`h-2 w-2 rounded-full ${style.dot}`} />
                {subj}
              </span>
            );
          })}
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-[#DCFCE7] px-3 py-1 text-[11px] font-extrabold text-emerald-800">
            <Check className="h-3 w-3" />
            Completed
          </span>
        </div>
      ) : null}

      {/* Main Screenshot Grid: 7-Day Timetable (Left) + 3 Progress Cards (Right) */}
      <div className="grid gap-5 xl:grid-cols-12">
        {/* 7-Column Weekly Timetable Grid */}
        <div className="overflow-x-auto xl:col-span-9">
          <div className="grid min-w-[740px] grid-cols-7 gap-2.5">
            {weekDays.map((dayIso) => {
              const { weekday, dayLabel } = formatDayColumnHeader(dayIso);
              const dayTasks = tasksByDay.get(dayIso) ?? [];
              const isToday = dayIso === todayIso;

              return (
                <div
                  key={dayIso}
                  className={`flex min-h-[280px] flex-col rounded-2xl p-2 transition ${
                    isToday
                      ? "bg-white shadow-soft ring-2 ring-[#5B44C6]/45"
                      : "bg-white/75 ring-1 ring-white"
                  }`}
                >
                  <div
                    className={`mb-2 rounded-xl px-2 py-1.5 text-center ${
                      isToday
                        ? "bg-[#5B44C6] text-white"
                        : "bg-[#EEF1FB] text-[#1F1D36]"
                    }`}
                  >
                    <p className="text-xs font-extrabold">{weekday}</p>
                    <p
                      className={`text-[10px] font-semibold ${
                        isToday ? "text-white/85" : "text-[#7A7894]"
                      }`}
                    >
                      {dayLabel}
                    </p>
                  </div>

                  <div className="flex flex-1 flex-col gap-2">
                    {dayTasks.length === 0 ? (
                      <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed border-[#D8DDF2] p-2 text-center text-[10px] font-semibold text-[#7A7894]">
                        Self-Review
                      </div>
                    ) : (
                      dayTasks.map((task) => {
                        const style = getPlannerSubjectStyle(task.subject_name);
                        const done = task.status === "completed";
                        const busy = busyTaskId === task.id;
                        return (
                          <div
                            key={task.id}
                            className={`rounded-2xl border p-2.5 shadow-sm transition ${
                              done
                                ? "border-[#86EFAC] bg-[#DCFCE7] text-[#166534]"
                                : style.card
                            }`}
                          >
                            <div className="flex items-start justify-between gap-1">
                              <span className="truncate text-[11px] font-extrabold leading-tight">
                                {task.subject_name}
                              </span>
                              {done ? (
                                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#2EB872] text-white">
                                  <Check className="h-3.5 w-3.5" />
                                </span>
                              ) : (
                                <Clock className="h-3.5 w-3.5 shrink-0 opacity-85" />
                              )}
                            </div>

                            <p
                              className={`mt-1 line-clamp-2 text-[11px] font-bold leading-snug ${
                                done ? "line-through opacity-80" : ""
                              }`}
                            >
                              {task.task_title}
                            </p>

                            <p
                              className={`mt-1 text-[10px] font-semibold ${
                                done ? "text-[#166534]/80" : style.subText
                              }`}
                            >
                              {formatClockTime(task.start_time)}
                              {task.end_time ? ` - ${formatClockTime(task.end_time)}` : ""}
                            </p>

                            <div className="mt-2 flex items-center justify-between gap-1 border-t border-black/10 pt-1.5">
                              {!done ? (
                                <div className="flex items-center gap-1">
                                  <button
                                    type="button"
                                    disabled={busy}
                                    onClick={() => onComplete(task.id)}
                                    title="Mark completed"
                                    aria-label={`Complete ${task.task_title}`}
                                    className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-white/95 text-[#2EB872] shadow-xs hover:bg-white"
                                  >
                                    <Check className="h-3.5 w-3.5" />
                                  </button>
                                  <Link
                                    href={`/dashboard/study-session?taskId=${task.id}`}
                                    title="Start study timer"
                                    aria-label={`Start timer for ${task.task_title}`}
                                    className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-white/95 text-[#5B44C6] shadow-xs hover:bg-white"
                                  >
                                    <Play className="h-3 w-3" />
                                  </Link>
                                </div>
                              ) : (
                                <span className="text-[10px] font-extrabold">Done ✓</span>
                              )}

                              <div className="flex items-center gap-1">
                                <button
                                  type="button"
                                  disabled={busy}
                                  onClick={() => onEdit(task)}
                                  title="Edit task"
                                  aria-label={`Edit ${task.task_title}`}
                                  className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-white/85 text-[#1F1D36] hover:bg-white"
                                >
                                  <Pencil className="h-3 w-3" />
                                </button>
                                <button
                                  type="button"
                                  disabled={busy}
                                  onClick={() => onDelete(task.id)}
                                  title="Delete task"
                                  aria-label={`Delete ${task.task_title}`}
                                  className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-white/85 text-rose-600 hover:bg-rose-600 hover:text-white"
                                >
                                  <Trash2 className="h-3 w-3" />
                                </button>
                              </div>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Exact 3 Progress Cards from Reference Screenshot */}
        <div className="grid gap-3 sm:grid-cols-3 xl:col-span-3 xl:grid-cols-1">
          {/* Card 1: Weekly Goal (Blue Bar) */}
          <div className="rounded-2xl bg-white p-4 shadow-card">
            <div className="flex items-center justify-between text-sm font-extrabold text-[#1F1D36]">
              <span>Weekly Goal</span>
              <span className="text-[#2F80ED]">{weeklyGoalPct}%</span>
            </div>
            <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-[#E8F0FF]">
              <div
                className="h-full rounded-full bg-[#2F80ED] transition-all"
                style={{ width: `${weeklyGoalPct}%` }}
              />
            </div>
            <p className="mt-2 text-xs font-semibold text-[#7A7894]">
              {completedTasks.length} of {tasks.length} tasks complete
            </p>
          </div>

          {/* Card 2: Subject Mastery (Green Bar) */}
          <div className="rounded-2xl bg-white p-4 shadow-card">
            <div className="flex items-center justify-between text-sm font-extrabold text-[#1F1D36]">
              <span>Subject Mastery</span>
              <span className="text-[#2EB872]">{subjectMasteryPct}%</span>
            </div>
            <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-[#EBF9EF]">
              <div
                className="h-full rounded-full bg-[#2EB872] transition-all"
                style={{ width: `${subjectMasteryPct}%` }}
              />
            </div>
            <p className="mt-2 text-xs font-semibold text-[#7A7894]">
              {coveredSubjects} of {uniqueSubjects.length} subjects practiced
            </p>
          </div>

          {/* Card 3: Time Spent (Orange Bar) */}
          <div className="rounded-2xl bg-white p-4 shadow-card">
            <div className="flex items-center justify-between text-sm font-extrabold text-[#1F1D36]">
              <span>Time Spent</span>
              <span className="text-[#F28C38]">{timeSpentPct}%</span>
            </div>
            <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-[#FFF6EA]">
              <div
                className="h-full rounded-full bg-[#F28C38] transition-all"
                style={{ width: `${timeSpentPct}%` }}
              />
            </div>
            <p className="mt-2 text-xs font-semibold text-[#7A7894]">
              {completedMin} / {totalPlannedMin} min completed
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
