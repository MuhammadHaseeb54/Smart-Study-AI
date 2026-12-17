"use client";

import type {
  AcademicClass,
  AcademicSession,
  EducationBoard,
  PreferredLanguage,
  StudentProfile,
  StudyMedium,
  Subject,
} from "@smartstudy/shared-types";
import { Check, Loader2, Save } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { useAuthStore } from "@/store/auth-store";

export default function StudentProfilePage() {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loadingSubjects, setLoadingSubjects] = useState(false);

  // Editable state
  const [fullName, setFullName] = useState("");
  const [classId, setClassId] = useState("");
  const [boardId, setBoardId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [medium, setMedium] = useState<StudyMedium>("english");
  const [preferredLanguage, setPreferredLanguage] = useState<PreferredLanguage>("roman_urdu");
  const [subjectIds, setSubjectIds] = useState<string[]>([]);
  const [dailyMinutes, setDailyMinutes] = useState("90");
  const [targetMarks, setTargetMarks] = useState("");
  const [examDate, setExamDate] = useState("");

  const populateFromProfile = (profile: StudentProfile) => {
    setFullName(profile.full_name);
    setClassId(profile.class_id);
    setBoardId(profile.board_id);
    setSessionId(profile.academic_session_id ?? "");
    setMedium(profile.medium);
    setPreferredLanguage(profile.preferred_language);
    setSubjectIds(profile.subjects.map((s) => s.id));
    setDailyMinutes(profile.daily_study_minutes ? String(profile.daily_study_minutes) : "90");
    setTargetMarks(profile.target_marks ? String(profile.target_marks) : "");
    setExamDate(profile.exam_date ?? "");
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [profile, clsList, brdList, sesList] = await Promise.all([
        studentsApi.getProfile(),
        academicsApi.getClasses(),
        academicsApi.getBoards(),
        academicsApi.getSessions(),
      ]);
      setClasses(clsList);
      setBoards(brdList);
      setSessions(sesList);
      populateFromProfile(profile);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your academic profile."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    if (!classId) return;
    let cancelled = false;
    setLoadingSubjects(true);
    academicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then((list) => {
        if (!cancelled) {
          setSubjects(list);
          const validIds = new Set(list.map((s) => s.id));
          setSubjectIds((prev) => prev.filter((id) => validIds.has(id)));
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingSubjects(false);
      });
    return () => {
      cancelled = true;
    };
  }, [classId, boardId]);

  const toggleSubject = (id: string) => {
    setSubjectIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (subjectIds.length === 0) {
      setError("Please select at least one subject.");
      return;
    }

    setSaving(true);
    try {
      const updated = await studentsApi.updateProfile({
        full_name: fullName.trim(),
        class_id: classId,
        board_id: boardId,
        academic_session_id: sessionId || null,
        medium,
        preferred_language: preferredLanguage,
        subject_ids: subjectIds,
        daily_study_minutes: dailyMinutes ? Number(dailyMinutes) : null,
        target_marks: targetMarks.trim() ? Number(targetMarks) : null,
        exam_date: examDate.trim() ? examDate : null,
      });
      populateFromProfile(updated);
      if (user) {
        setUser({ ...user, full_name: updated.full_name });
      }
      setSuccess("Your academic profile and subjects have been updated.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to save profile changes."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <StudentShell>
      {loading ? (
        <div className="py-24">
          <Spinner label="Loading your profile..." />
        </div>
      ) : (
        <form onSubmit={handleSave} className="mx-auto max-w-4xl space-y-6">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
              Academic Profile
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Update your class, Punjab education board, medium, language, subjects, or study goals anytime.
            </p>
          </div>

          {error ? <Alert variant="error">{error}</Alert> : null}
          {success ? <Alert variant="success">{success}</Alert> : null}

          <Card>
            <CardHeader>
              <CardTitle>Personal &amp; Academic Details</CardTitle>
              <CardDescription>
                Changes automatically adjust which subjects are available for your profile.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-5 sm:grid-cols-2">
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="full_name">Full Name</Label>
                <Input
                  id="full_name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="class_id">Class</Label>
                <select
                  id="class_id"
                  value={classId}
                  onChange={(e) => setClassId(e.target.value)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="board_id">Education Board</Label>
                <select
                  id="board_id"
                  value={boardId}
                  onChange={(e) => setBoardId(e.target.value)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
                >
                  {boards.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="session_id">Academic Session</Label>
                <select
                  id="session_id"
                  value={sessionId}
                  onChange={(e) => setSessionId(e.target.value)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
                >
                  {sessions.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="medium">Study Medium</Label>
                <select
                  id="medium"
                  value={medium}
                  onChange={(e) => setMedium(e.target.value as StudyMedium)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
                >
                  <option value="english">English Medium</option>
                  <option value="urdu">Urdu Medium (اردو میڈیم)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="preferred_language">Preferred Explanation Language</Label>
                <select
                  id="preferred_language"
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value as PreferredLanguage)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
                >
                  <option value="english">English</option>
                  <option value="roman_urdu">Roman Urdu</option>
                  <option value="urdu">Urdu (اردو)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="daily_minutes">Daily Study Time (minutes)</Label>
                <Input
                  id="daily_minutes"
                  type="number"
                  min={15}
                  max={720}
                  value={dailyMinutes}
                  onChange={(e) => setDailyMinutes(e.target.value)}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="target_marks">Target Marks (Optional)</Label>
                <Input
                  id="target_marks"
                  type="number"
                  min={1}
                  max={1200}
                  placeholder="e.g., 510"
                  value={targetMarks}
                  onChange={(e) => setTargetMarks(e.target.value)}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="exam_date">Exam Date (Optional)</Label>
                <Input
                  id="exam_date"
                  type="date"
                  value={examDate}
                  onChange={(e) => setExamDate(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Selected Subjects ({subjectIds.length})</CardTitle>
              <CardDescription>
                Choose the subjects you are studying for this class and board.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {loadingSubjects ? (
                <Spinner label="Updating subjects list..." />
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {subjects.map((subj) => {
                    const checked = subjectIds.includes(subj.id);
                    return (
                      <button
                        key={subj.id}
                        type="button"
                        onClick={() => toggleSubject(subj.id)}
                        className={`flex items-center justify-between rounded-xl border-2 p-3.5 text-left transition-all ${
                          checked
                            ? "border-brand-green bg-brand-green-soft/60"
                            : "border-brand-cream-dark bg-white hover:border-brand-green/50"
                        }`}
                      >
                        <div>
                          <p className="text-sm font-bold text-brand-ink">{subj.name}</p>
                          {subj.code ? (
                            <p className="text-xs text-brand-muted">{subj.code}</p>
                          ) : null}
                        </div>
                        <span
                          className={`flex h-5 w-5 items-center justify-center rounded border-2 ${
                            checked
                              ? "border-brand-green bg-brand-green text-white"
                              : "border-brand-cream-dark bg-white"
                          }`}
                        >
                          {checked ? <Check className="h-3.5 w-3.5" /> : null}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <div className="flex justify-end">
            <Button type="submit" variant="primary" size="lg" disabled={saving}>
              {saving ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Saving changes...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4" />
                  Save Academic Profile
                </>
              )}
            </Button>
          </div>
        </form>
      )}
    </StudentShell>
  );
}
