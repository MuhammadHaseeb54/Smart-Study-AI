"use client";

import type {
  ChapterProgressItem,
  StudyPlanTaskItem,
  StudySessionItem,
  Subject,
} from "@smartstudy/shared-types";
import { CheckSquare, Pause, Play, Square, Timer, WifiOff } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getApiErrorMessage } from "@/lib/api-client";
import { formatSecondsTimer, plannerApi } from "@/lib/planner-api";

interface StudyTimerProps {
  activeSession: StudySessionItem | null;
  subjects: Subject[];
  chapters: ChapterProgressItem[];
  todayTasks: StudyPlanTaskItem[];
  initialTaskId?: string | null;
  initialSubjectId?: string | null;
  initialChapterId?: string | null;
  onSessionChanged: (session: StudySessionItem | null, finished?: StudySessionItem) => void;
}

export function StudyTimer({
  activeSession,
  subjects,
  chapters,
  todayTasks,
  initialTaskId,
  initialSubjectId,
  initialChapterId,
  onSessionChanged,
}: StudyTimerProps) {
  const [selectedTaskId, setSelectedTaskId] = useState<string>(initialTaskId ?? "");
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>(
    initialSubjectId ?? subjects[0]?.id ?? ""
  );
  const [selectedChapterId, setSelectedChapterId] = useState<string>(initialChapterId ?? "");
  const [notes, setNotes] = useState<string>(activeSession?.notes ?? "");
  const [markTaskCompleted, setMarkTaskCompleted] = useState<boolean>(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isOffline, setIsOffline] = useState(false);

  // Sync ticking clock from server-authoritative elapsed_active_seconds
  const [syncedAtMs, setSyncedAtMs] = useState<number>(() => Date.now());
  const [displaySeconds, setDisplaySeconds] = useState<number>(
    activeSession?.elapsed_active_seconds ?? 0
  );

  useEffect(() => {
    setSyncedAtMs(Date.now());
    setDisplaySeconds(activeSession?.elapsed_active_seconds ?? 0);
    if (activeSession?.notes !== undefined && activeSession?.notes !== null) {
      setNotes(activeSession.notes);
    }
  }, [activeSession]);

  useEffect(() => {
    if (!activeSession || activeSession.status !== "active") return;
    const base = activeSession.elapsed_active_seconds;
    const tick = () => {
      const delta = Math.max(0, Math.floor((Date.now() - syncedAtMs) / 1000));
      setDisplaySeconds(base + delta);
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [activeSession, syncedAtMs]);

  useEffect(() => {
    const handleOffline = () => setIsOffline(true);
    const handleOnline = () => setIsOffline(false);
    window.addEventListener("offline", handleOffline);
    window.addEventListener("online", handleOnline);
    return () => {
      window.removeEventListener("offline", handleOffline);
      window.removeEventListener("online", handleOnline);
    };
  }, []);

  // Auto-populate subject/chapter when selecting a scheduled task
  useEffect(() => {
    if (!selectedTaskId) return;
    const matched = todayTasks.find((t) => t.id === selectedTaskId);
    if (matched) {
      setSelectedSubjectId(matched.subject_id);
      setSelectedChapterId(matched.chapter_id ?? "");
    }
  }, [selectedTaskId, todayTasks]);

  const filteredChapters = useMemo(
    () => chapters.filter((ch) => ch.subject_id === selectedSubjectId),
    [chapters, selectedSubjectId]
  );

  const handleStart = async () => {
    setBusy(true);
    setError(null);
    try {
      const created = await plannerApi.startSession({
        study_plan_task_id: selectedTaskId || null,
        subject_id: selectedSubjectId || null,
        chapter_id: selectedChapterId || null,
        notes: notes.trim() || undefined,
      });
      onSessionChanged(created);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start study session."));
    } finally {
      setBusy(false);
    }
  };

  const handlePause = async () => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await plannerApi.pauseSession(activeSession.id);
      onSessionChanged(updated);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to pause study session."));
    } finally {
      setBusy(false);
    }
  };

  const handleResume = async () => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await plannerApi.resumeSession(activeSession.id);
      onSessionChanged(updated);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to resume study session."));
    } finally {
      setBusy(false);
    }
  };

  const handleFinish = async (interrupted = false) => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const finished = await plannerApi.finishSession(activeSession.id, {
        notes: notes.trim() || undefined,
        mark_task_completed: Boolean(activeSession.study_plan_task_id && markTaskCompleted && !interrupted),
        interrupted,
      });
      setNotes("");
      onSessionChanged(null, finished);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to finish study session."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="border-brand-blue/20">
      <CardHeader className="flex flex-row items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Timer className="h-5 w-5 text-brand-blue" />
          <CardTitle>Focused Study Session Timer</CardTitle>
        </div>
        {activeSession ? (
          <Badge variant={activeSession.status === "active" ? "green" : "coral"}>
            {activeSession.status === "active" ? "Recording Active Time" : "Paused"}
          </Badge>
        ) : (
          <Badge variant="cream">Ready</Badge>
        )}
      </CardHeader>
      <CardContent className="space-y-6">
        {isOffline ? (
          <Alert variant="error">
            <span className="inline-flex items-center gap-2">
              <WifiOff className="h-4 w-4" />
              You appear offline. Your active session stays safe on the server and will sync once
              reconnected.
            </span>
          </Alert>
        ) : null}

        {error ? <Alert variant="error">{error}</Alert> : null}

        {activeSession ? (
          <div className="space-y-6">
            <div className="rounded-3xl bg-brand-blue p-8 text-center text-white shadow-soft">
              <p className="text-xs font-bold uppercase tracking-widest text-white/80">
                {activeSession.subject_name}
                {activeSession.chapter_title
                  ? ` • Ch. ${activeSession.chapter_number}: ${activeSession.chapter_title}`
                  : ""}
              </p>
              <p
                data-testid="study-timer-display"
                className="mt-2 font-mono text-5xl font-extrabold tracking-tight sm:text-6xl"
              >
                {formatSecondsTimer(displaySeconds)}
              </p>
              {activeSession.task_title ? (
                <p className="mt-2 text-sm text-white/90">Task: {activeSession.task_title}</p>
              ) : null}
              <p className="mt-2 text-xs text-white/75">
                Paused intervals are automatically excluded. Duration is verified server-side.
              </p>
            </div>

            <div className="space-y-2">
              <label htmlFor="session-notes" className="block text-sm font-bold text-brand-ink">
                Study Session Notes (optional)
              </label>
              <textarea
                id="session-notes"
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Write key formulas, questions to revisit, or exercises completed..."
                className="w-full rounded-2xl border border-brand-cream-dark bg-white p-3.5 text-sm text-brand-ink focus:border-brand-blue focus:outline-none"
              />
            </div>

            {activeSession.study_plan_task_id ? (
              <label className="flex items-center gap-2.5 text-sm font-semibold text-brand-ink">
                <input
                  type="checkbox"
                  checked={markTaskCompleted}
                  onChange={(e) => setMarkTaskCompleted(e.target.checked)}
                  className="h-4 w-4 rounded border-brand-cream-dark text-brand-blue"
                />
                <CheckSquare className="h-4 w-4 text-brand-green" />
                Mark linked study task as completed when finishing this session
              </label>
            ) : null}

            <div className="flex flex-wrap gap-3">
              {activeSession.status === "active" ? (
                <Button variant="outline" size="lg" disabled={busy} onClick={() => void handlePause()}>
                  <Pause className="h-4 w-4" />
                  Pause Timer
                </Button>
              ) : (
                <Button variant="primary" size="lg" disabled={busy} onClick={() => void handleResume()}>
                  <Play className="h-4 w-4" />
                  Resume Timer
                </Button>
              )}

              <Button
                variant="green"
                size="lg"
                disabled={busy}
                onClick={() => void handleFinish(false)}
              >
                <Square className="h-4 w-4" />
                Finish &amp; Save Session
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label htmlFor="timer-task-select" className="block text-sm font-bold text-brand-ink">
                  Scheduled Task (optional)
                </label>
                <select
                  id="timer-task-select"
                  value={selectedTaskId}
                  onChange={(e) => setSelectedTaskId(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
                >
                  <option value="">Free study session (not linked to a task)</option>
                  {todayTasks
                    .filter((t) => t.status !== "completed" && t.status !== "skipped")
                    .map((task) => (
                      <option key={task.id} value={task.id}>
                        {task.subject_name}: {task.task_title} ({task.estimated_duration_minutes} min)
                      </option>
                    ))}
                </select>
              </div>

              <div>
                <label htmlFor="timer-subject-select" className="block text-sm font-bold text-brand-ink">
                  Subject
                </label>
                <select
                  id="timer-subject-select"
                  value={selectedSubjectId}
                  disabled={Boolean(selectedTaskId)}
                  onChange={(e) => {
                    setSelectedSubjectId(e.target.value);
                    setSelectedChapterId("");
                  }}
                  className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink disabled:opacity-60"
                >
                  {subjects.map((subj) => (
                    <option key={subj.id} value={subj.id}>
                      {subj.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="timer-chapter-select" className="block text-sm font-bold text-brand-ink">
                  Chapter (optional)
                </label>
                <select
                  id="timer-chapter-select"
                  value={selectedChapterId}
                  onChange={(e) => setSelectedChapterId(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
                >
                  <option value="">General subject study</option>
                  {filteredChapters.map((ch) => (
                    <option key={ch.chapter_id} value={ch.chapter_id}>
                      Ch. {ch.chapter_number}: {ch.chapter_title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <Button
              variant="coral"
              size="lg"
              disabled={busy || !selectedSubjectId}
              onClick={() => void handleStart()}
            >
              <Play className="h-4 w-4" />
              {busy ? "Starting..." : "Start Study Session"}
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
