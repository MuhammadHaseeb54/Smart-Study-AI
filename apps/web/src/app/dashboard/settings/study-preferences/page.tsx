"use client";

import type {
  StudyPreferences,
  StudyPreferencesUpdateRequest,
  Subject,
} from "@smartstudy/shared-types";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { StudyPreferenceForm } from "@/components/planner/study-preference-form";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { plannerApi } from "@/lib/planner-api";

export default function StudyPreferencesPage() {
  const [preferences, setPreferences] = useState<StudyPreferences | null>(null);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [prefs, mySubjects] = await Promise.all([
        plannerApi.getPreferences(),
        studentsApi.getSubjects(),
      ]);
      setPreferences(prefs);
      setSubjects(mySubjects);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study preferences."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSave = async (payload: StudyPreferencesUpdateRequest) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await plannerApi.updatePreferences(payload);
      setPreferences(updated);
      setSuccess(
        "Study preferences saved! You can now generate or regenerate your Smart Study Plan."
      );
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to save study preferences."));
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-3xl font-extrabold text-brand-ink">Study Preferences</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Personalize your study window, breaks, revision strategy, and subject priorities.
            </p>
          </div>
          <Button variant="outline" asChild>
            <Link href="/dashboard/study-planner">Back to Planner</Link>
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? (
          <Alert variant="success">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span>{success}</span>
              <Button size="sm" variant="primary" asChild>
                <Link href="/dashboard/study-planner">Generate Study Plan</Link>
              </Button>
            </div>
          </Alert>
        ) : null}

        {loading || !preferences ? (
          <div className="py-20">
            <Spinner label="Loading study preferences..." />
          </div>
        ) : (
          <StudyPreferenceForm
            preferences={preferences}
            subjects={subjects}
            onSave={handleSave}
          />
        )}
      </div>
    </StudentShell>
  );
}
