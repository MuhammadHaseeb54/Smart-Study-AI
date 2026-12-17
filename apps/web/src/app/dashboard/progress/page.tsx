"use client";

import type { ChapterProgressItem, SubjectProgressItem } from "@smartstudy/shared-types";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { ChapterProgressList } from "@/components/planner/chapter-progress-list";
import { SubjectProgressCard } from "@/components/planner/subject-progress-card";
import { Alert } from "@/components/ui/alert";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { plannerApi } from "@/lib/planner-api";

function ProgressPageInner() {
  const searchParams = useSearchParams();
  const initialSubject = searchParams.get("subjectId") ?? "";

  const [subjects, setSubjects] = useState<SubjectProgressItem[]>([]);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>(initialSubject);
  const [loading, setLoading] = useState(true);
  const [busyChapterId, setBusyChapterId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadProgress = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [subjList, chList] = await Promise.all([
        plannerApi.getSubjectProgress(),
        plannerApi.getChapterProgress(selectedSubjectId || undefined),
      ]);
      setSubjects(subjList);
      setChapters(chList);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load syllabus progress."));
    } finally {
      setLoading(false);
    }
  }, [selectedSubjectId]);

  useEffect(() => {
    void loadProgress();
  }, [loadProgress]);

  const handleCompleteChapter = async (chapterId: string) => {
    setBusyChapterId(chapterId);
    setError(null);
    setNotice(null);
    try {
      const updated = await plannerApi.completeChapter(chapterId, true);
      setNotice(
        `Marked Chapter ${updated.chapter_number}: ${updated.chapter_title} as completed. Spaced revision tasks have been scheduled in your active study plan.`
      );
      await loadProgress();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not mark chapter completed."));
    } finally {
      setBusyChapterId(null);
    }
  };

  const handleUpdateProgress = async (
    chapterId: string,
    payload: {
      status?: ChapterProgressItem["status"];
      completion_percentage?: number;
      estimated_minutes_override?: number;
    }
  ) => {
    setBusyChapterId(chapterId);
    setError(null);
    setNotice(null);
    try {
      await plannerApi.updateChapterProgress(chapterId, payload);
      setNotice("Chapter progress updated.");
      await loadProgress();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not update chapter progress."));
    } finally {
      setBusyChapterId(null);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-brand-ink">Academic Progress Tracking</h1>
        <p className="mt-1 text-sm text-brand-muted">
          Track chapter-by-chapter syllabus coverage separately from timer minutes. Completing a
          chapter manually schedules spaced revision blocks automatically.
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}

      {loading ? (
        <div className="py-20">
          <Spinner label="Loading subject and chapter progress..." />
        </div>
      ) : (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {subjects.map((subject) => (
              <SubjectProgressCard key={subject.subject_id} subject={subject} />
            ))}
          </section>

          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-extrabold text-brand-ink">Chapter Checklist</h2>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedSubjectId("")}
                  className={`rounded-xl px-3.5 py-2 text-xs font-bold transition-colors ${
                    selectedSubjectId === ""
                      ? "bg-brand-blue text-white"
                      : "border border-brand-cream-dark bg-white text-brand-muted hover:text-brand-ink"
                  }`}
                >
                  All Subjects
                </button>
                {subjects.map((subj) => (
                  <button
                    key={subj.subject_id}
                    type="button"
                    onClick={() => setSelectedSubjectId(subj.subject_id)}
                    className={`rounded-xl px-3.5 py-2 text-xs font-bold transition-colors ${
                      selectedSubjectId === subj.subject_id
                        ? "bg-brand-blue text-white"
                        : "border border-brand-cream-dark bg-white text-brand-muted hover:text-brand-ink"
                    }`}
                  >
                    {subj.subject_name}
                  </button>
                ))}
              </div>
            </div>

            <ChapterProgressList
              chapters={chapters}
              busyChapterId={busyChapterId}
              onCompleteChapter={handleCompleteChapter}
              onUpdateProgress={handleUpdateProgress}
            />
          </section>
        </>
      )}
    </div>
  );
}

export default function ProgressPage() {
  return (
    <StudentShell>
      <Suspense
        fallback={
          <div className="py-20">
            <Spinner label="Loading progress..." />
          </div>
        }
      >
        <ProgressPageInner />
      </Suspense>
    </StudentShell>
  );
}
