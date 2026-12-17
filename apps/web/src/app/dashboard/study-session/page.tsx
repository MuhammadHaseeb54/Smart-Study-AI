"use client";

import type {
  ChapterProgressItem,
  StudyPlanTaskItem,
  StudySessionItem,
  Subject,
} from "@smartstudy/shared-types";
import { History } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { StudyTimer } from "@/components/planner/study-timer";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { formatSecondsTimer, plannerApi } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

function StudySessionInner() {
  const searchParams = useSearchParams();
  const initialTaskId = searchParams.get("taskId");
  const initialSubjectId = searchParams.get("subjectId");
  const initialChapterId = searchParams.get("chapterId");

  const [activeSession, setActiveSession] = useState<StudySessionItem | null>(null);
  const [history, setHistory] = useState<StudySessionItem[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);
  const [todayTasks, setTodayTasks] = useState<StudyPlanTaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [active, sessions, mySubjects, myChapters, tasks] = await Promise.all([
        plannerApi.getActiveSession(),
        plannerApi.listSessions(30),
        studentsApi.getSubjects(),
        plannerApi.getChapterProgress(),
        plannerApi.getTodayTasks(),
      ]);
      setActiveSession(active);
      setHistory(sessions);
      setSubjects(mySubjects);
      setChapters(myChapters);
      setTodayTasks(tasks);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study session workspace."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSessionChanged = (
    nextActive: StudySessionItem | null,
    finished?: StudySessionItem
  ) => {
    setActiveSession(nextActive);
    if (finished) {
      setSavedNotice(
        `Session saved for ${finished.subject_name} (${formatSecondsTimer(finished.duration_seconds)} active time). Daily goal and chapter study minutes updated.`
      );
      void loadData();
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-brand-ink">Study Session Timer</h1>
        <p className="mt-1 text-sm text-brand-muted">
          Track real focused study time. Sessions survive browser refreshes and exclude paused
          breaks automatically.
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {savedNotice ? <Alert variant="success">{savedNotice}</Alert> : null}

      {loading ? (
        <div className="py-20">
          <Spinner label="Loading study timer..." />
        </div>
      ) : (
        <>
          <StudyTimer
            activeSession={activeSession}
            subjects={subjects}
            chapters={chapters}
            todayTasks={todayTasks}
            initialTaskId={initialTaskId}
            initialSubjectId={initialSubjectId}
            initialChapterId={initialChapterId}
            onSessionChanged={handleSessionChanged}
          />

          <Card>
            <CardHeader className="flex flex-row items-center gap-2">
              <History className="h-5 w-5 text-brand-blue" />
              <CardTitle>Recent Study History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {history.length === 0 ? (
                <p className="text-sm text-brand-muted">
                  No study sessions recorded yet. Start your first session above!
                </p>
              ) : (
                history.map((sess) => (
                  <div
                    key={sess.id}
                    className="flex flex-col justify-between gap-2 rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-4 sm:flex-row sm:items-center"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="font-bold text-brand-ink">{sess.subject_name}</p>
                        {sess.chapter_title ? (
                          <span className="text-xs font-semibold text-brand-muted">
                            Ch. {sess.chapter_number}: {sess.chapter_title}
                          </span>
                        ) : null}
                        <Badge
                          variant={
                            sess.status === "completed"
                              ? "green"
                              : sess.status === "active"
                                ? "blue"
                                : "coral"
                          }
                        >
                          {sess.status}
                        </Badge>
                      </div>
                      {sess.notes ? (
                        <p className="text-xs text-brand-ink/85">{sess.notes}</p>
                      ) : null}
                      <p className="text-[11px] text-brand-muted">
                        Started {formatDateReadable(sess.started_at)}
                      </p>
                    </div>
                    <div className="text-right font-mono text-base font-extrabold text-brand-blue">
                      {formatSecondsTimer(sess.duration_seconds || sess.elapsed_active_seconds)}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

export default function StudySessionPage() {
  return (
    <StudentShell>
      <Suspense
        fallback={
          <div className="py-20">
            <Spinner label="Loading study session..." />
          </div>
        }
      >
        <StudySessionInner />
      </Suspense>
    </StudentShell>
  );
}
