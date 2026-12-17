"use client";

import type { StudyPlanTaskItem } from "@smartstudy/shared-types";
import {
  BookOpen,
  CalendarClock,
  CheckCircle2,
  Clock,
  FileText,
  Play,
  SkipForward,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatClockTime } from "@/lib/planner-api";

interface StudyTaskCardProps {
  task: StudyPlanTaskItem;
  busyTaskId?: string | null;
  onComplete?: (taskId: string) => Promise<void> | void;
  onSkip?: (taskId: string) => Promise<void> | void;
  onReschedule?: (
    taskId: string,
    payload: { scheduled_date: string; start_time?: string }
  ) => Promise<void> | void;
}

const STATUS_BADGE: Record<
  StudyPlanTaskItem["status"],
  { label: string; variant: "blue" | "green" | "coral" | "cream" | "outline" }
> = {
  pending: { label: "Pending", variant: "cream" },
  in_progress: { label: "In Progress", variant: "blue" },
  completed: { label: "Completed", variant: "green" },
  skipped: { label: "Skipped", variant: "outline" },
  rescheduled: { label: "Rescheduled", variant: "coral" },
};

const TYPE_BADGE: Record<
  StudyPlanTaskItem["task_type"],
  { label: string; variant: "blue" | "green" | "coral" | "cream" }
> = {
  learning: { label: "Learning", variant: "blue" },
  revision: { label: "Revision", variant: "coral" },
  reading: { label: "Reading", variant: "green" },
  practice: { label: "Practice", variant: "cream" },
};

export function StudyTaskCard({
  task,
  busyTaskId,
  onComplete,
  onSkip,
  onReschedule,
}: StudyTaskCardProps) {
  const [rescheduling, setRescheduling] = useState(false);
  const [newDate, setNewDate] = useState(task.scheduled_date);
  const [newStart, setNewStart] = useState(task.start_time ? task.start_time.slice(0, 5) : "");
  const isBusy = busyTaskId === task.id;
  const isFinished = task.status === "completed";
  const statusInfo = STATUS_BADGE[task.status];
  const typeInfo = TYPE_BADGE[task.task_type];

  const handleSaveReschedule = async () => {
    if (!onReschedule || !newDate) return;
    await onReschedule(task.id, {
      scheduled_date: newDate,
      start_time: newStart ? `${newStart}:00` : undefined,
    });
    setRescheduling(false);
  };

  return (
    <div
      className={`rounded-2xl border p-4 transition-colors ${
        isFinished
          ? "border-brand-green/30 bg-brand-green-soft/30"
          : "border-brand-cream-dark bg-white"
      }`}
    >
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-lg bg-brand-cream px-2.5 py-1 text-xs font-bold text-brand-ink">
              <Clock className="h-3.5 w-3.5 text-brand-blue" />
              {formatClockTime(task.start_time)}
              {task.end_time ? ` – ${formatClockTime(task.end_time)}` : ""}
            </span>
            <Badge variant={typeInfo.variant}>{typeInfo.label}</Badge>
            <Badge variant={statusInfo.variant}>{statusInfo.label}</Badge>
            <span className="text-xs font-semibold text-brand-muted">
              {task.estimated_duration_minutes} min
              {task.actual_duration_minutes > 0 ? ` (${task.actual_duration_minutes}m logged)` : ""}
            </span>
          </div>

          <h3 className="text-base font-bold text-brand-ink">
            {task.subject_name}: {task.task_title}
          </h3>
          {task.task_description ? (
            <p className="text-xs text-brand-muted">{task.task_description}</p>
          ) : null}
          {task.priority_reason ? (
            <p className="text-[11px] font-medium text-brand-blue/85">
              Priority ({task.priority_score.toFixed(0)}/100): {task.priority_reason}
            </p>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:justify-end">
          {!isFinished ? (
            <Button size="sm" variant="primary" asChild>
              <Link href={`/dashboard/study-session?taskId=${task.id}`}>
                <Play className="h-3.5 w-3.5" />
                Start Session
              </Link>
            </Button>
          ) : null}

          {!isFinished && onComplete ? (
            <Button
              size="sm"
              variant="green"
              disabled={isBusy}
              onClick={() => void onComplete(task.id)}
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Complete
            </Button>
          ) : null}

          {task.book_id ? (
            <Button size="sm" variant="outline" asChild>
              <Link href={`/dashboard/library/books/${task.book_id}`}>
                <BookOpen className="h-3.5 w-3.5" />
                View Chapter
              </Link>
            </Button>
          ) : null}

          {task.related_materials_count > 0 ? (
            <Button size="sm" variant="soft" asChild>
              <Link href={`/dashboard/library?subject_id=${task.subject_id}`}>
                <FileText className="h-3.5 w-3.5" />
                Notes ({task.related_materials_count})
              </Link>
            </Button>
          ) : null}

          {!isFinished && onReschedule ? (
            <Button
              size="sm"
              variant="ghost"
              disabled={isBusy}
              onClick={() => setRescheduling((prev) => !prev)}
            >
              <CalendarClock className="h-3.5 w-3.5" />
              Reschedule
            </Button>
          ) : null}

          {!isFinished && task.status !== "skipped" && onSkip ? (
            <Button
              size="sm"
              variant="ghost"
              disabled={isBusy}
              onClick={() => void onSkip(task.id)}
            >
              <SkipForward className="h-3.5 w-3.5" />
              Skip
            </Button>
          ) : null}
        </div>
      </div>

      {rescheduling ? (
        <div className="mt-3 flex flex-wrap items-end gap-3 rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-3">
          <div>
            <label className="block text-xs font-bold text-brand-ink">New Date</label>
            <input
              type="date"
              value={newDate}
              onChange={(e) => setNewDate(e.target.value)}
              className="mt-1 rounded-lg border border-brand-cream-dark bg-white px-2.5 py-1.5 text-xs font-medium text-brand-ink"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-brand-ink">
              Start Time (optional)
            </label>
            <input
              type="time"
              value={newStart}
              onChange={(e) => setNewStart(e.target.value)}
              className="mt-1 rounded-lg border border-brand-cream-dark bg-white px-2.5 py-1.5 text-xs font-medium text-brand-ink"
            />
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant="primary" disabled={isBusy} onClick={() => void handleSaveReschedule()}>
              Save Time
            </Button>
            <Button size="sm" variant="outline" onClick={() => setRescheduling(false)}>
              Cancel
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

interface TodayScheduleProps {
  tasks: StudyPlanTaskItem[];
  hasActivePlan: boolean;
  busyTaskId?: string | null;
  onComplete: (taskId: string) => Promise<void>;
  onSkip: (taskId: string) => Promise<void>;
  onReschedule: (
    taskId: string,
    payload: { scheduled_date: string; start_time?: string }
  ) => Promise<void>;
}

export function TodaySchedule({
  tasks,
  hasActivePlan,
  busyTaskId,
  onComplete,
  onSkip,
  onReschedule,
}: TodayScheduleProps) {
  return (
    <Card>
      <CardHeader className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <CardTitle>Today&apos;s Study Plan</CardTitle>
          <p className="mt-1 text-sm text-brand-muted">
            Structured chapter-based blocks aligned with your Punjab board syllabus.
          </p>
        </div>
        <Button variant="outline" size="sm" asChild>
          <Link href="/dashboard/study-planner">Open Full Planner</Link>
        </Button>
      </CardHeader>
      <CardContent className="space-y-3">
        {!hasActivePlan ? (
          <div className="rounded-2xl border border-dashed border-brand-cream-dark bg-brand-cream/40 p-6 text-center space-y-3">
            <p className="font-bold text-brand-ink">No active study plan yet</p>
            <p className="text-sm text-brand-muted">
              Generate a personalized daily and weekly schedule based on your subjects, study
              window, and exam date.
            </p>
            <Button variant="primary" asChild>
              <Link href="/dashboard/study-planner">Generate Smart Study Plan</Link>
            </Button>
          </div>
        ) : tasks.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-brand-cream-dark bg-brand-cream/40 p-6 text-center space-y-2">
            <p className="font-bold text-brand-ink">No study tasks scheduled for today</p>
            <p className="text-sm text-brand-muted">
              Today may be a rest day in your Study Preferences, or you can open your planner to
              regenerate today&apos;s tasks.
            </p>
            <Button variant="outline" size="sm" asChild>
              <Link href="/dashboard/study-planner">Manage Schedule</Link>
            </Button>
          </div>
        ) : (
          tasks.map((task) => (
            <StudyTaskCard
              key={task.id}
              task={task}
              busyTaskId={busyTaskId}
              onComplete={onComplete}
              onSkip={onSkip}
              onReschedule={onReschedule}
            />
          ))
        )}
      </CardContent>
    </Card>
  );
}
