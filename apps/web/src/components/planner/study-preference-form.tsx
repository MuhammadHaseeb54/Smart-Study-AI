"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import type {
  RevisionFrequency,
  StudyPreferences,
  StudyPreferencesUpdateRequest,
  Subject,
  WeekdayKey,
} from "@smartstudy/shared-types";
import { Save } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const ALL_DAYS: Array<{ key: WeekdayKey; label: string }> = [
  { key: "mon", label: "Mon" },
  { key: "tue", label: "Tue" },
  { key: "wed", label: "Wed" },
  { key: "thu", label: "Thu" },
  { key: "fri", label: "Fri" },
  { key: "sat", label: "Sat" },
  { key: "sun", label: "Sun" },
];

const REVISION_OPTIONS: Array<{ value: RevisionFrequency; label: string }> = [
  { value: "spaced_1_3_7", label: "Spaced Repetition (+1, +3, +7 days)" },
  { value: "daily", label: "Daily Intensive (+1, +2, +3 days)" },
  { value: "every_3_days", label: "Every 3 Days (+3, +6, +9 days)" },
  { value: "weekly", label: "Weekly Review (+7, +14, +21 days)" },
];

const preferencesSchema = z
  .object({
    daily_target_minutes: z.coerce.number().int().min(15).max(720),
    preferred_start_time: z.string().min(4),
    preferred_end_time: z.string().min(4),
    preferred_session_minutes: z.coerce.number().int().min(15).max(180),
    break_duration_minutes: z.coerce.number().int().min(0).max(60),
    revision_frequency: z.enum(["spaced_1_3_7", "daily", "every_3_days", "weekly"]),
    timezone: z.string().min(2),
    exam_date: z.string(),
    min_streak_minutes: z.coerce.number().int().min(5).max(180),
    notifications_enabled: z.boolean(),
  })
  .refine(
    (data) => {
      const [sh, sm] = data.preferred_start_time.split(":").map(Number);
      const [eh, em] = data.preferred_end_time.split(":").map(Number);
      return eh * 60 + em > sh * 60 + sm;
    },
    {
      message: "Preferred end time must be later than preferred start time.",
      path: ["preferred_end_time"],
    }
  )
  .refine(
    (data) => {
      const [sh, sm] = data.preferred_start_time.split(":").map(Number);
      const [eh, em] = data.preferred_end_time.split(":").map(Number);
      const windowMins = eh * 60 + em - (sh * 60 + sm);
      return data.daily_target_minutes <= windowMins;
    },
    {
      message: "Daily study target cannot exceed your preferred study time window.",
      path: ["daily_target_minutes"],
    }
  );

type PreferencesFormValues = z.infer<typeof preferencesSchema>;

interface StudyPreferenceFormProps {
  preferences: StudyPreferences;
  subjects: Subject[];
  onSave: (payload: StudyPreferencesUpdateRequest) => Promise<void>;
}

export function StudyPreferenceForm({
  preferences,
  subjects,
  onSave,
}: StudyPreferenceFormProps) {
  const [studyDays, setStudyDays] = useState<WeekdayKey[]>(preferences.study_days);
  const [priorityState, setPriorityState] = useState<
    Record<string, { priority_level: number; self_estimated_difficulty: number }>
  >(() => {
    const initial: Record<string, { priority_level: number; self_estimated_difficulty: number }> = {};
    for (const subj of subjects) {
      const existing = preferences.priority_subjects.find((p) => p.subject_id === subj.id);
      initial[subj.id] = {
        priority_level: existing?.priority_level ?? 1,
        self_estimated_difficulty: existing?.self_estimated_difficulty ?? 3,
      };
    }
    return initial;
  });
  const [daysError, setDaysError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<PreferencesFormValues>({
    resolver: zodResolver(preferencesSchema),
    defaultValues: {
      daily_target_minutes: preferences.daily_target_minutes,
      preferred_start_time: preferences.preferred_start_time.slice(0, 5),
      preferred_end_time: preferences.preferred_end_time.slice(0, 5),
      preferred_session_minutes: preferences.preferred_session_minutes,
      break_duration_minutes: preferences.break_duration_minutes,
      revision_frequency: preferences.revision_frequency,
      timezone: preferences.timezone || "Asia/Karachi",
      exam_date: preferences.exam_date ?? "",
      min_streak_minutes: preferences.min_streak_minutes,
      notifications_enabled: preferences.notifications_enabled,
    },
  });

  const toggleDay = (day: WeekdayKey) => {
    setDaysError(null);
    setStudyDays((prev) =>
      prev.includes(day) ? prev.filter((d) => d !== day) : [...prev, day]
    );
  };

  const onSubmit = async (values: PreferencesFormValues) => {
    if (studyDays.length === 0) {
      setDaysError("Please select at least one study day.");
      return;
    }
    setSaving(true);
    try {
      await onSave({
        daily_target_minutes: values.daily_target_minutes,
        preferred_start_time: `${values.preferred_start_time}:00`,
        preferred_end_time: `${values.preferred_end_time}:00`,
        preferred_session_minutes: values.preferred_session_minutes,
        break_duration_minutes: values.break_duration_minutes,
        study_days: studyDays,
        revision_frequency: values.revision_frequency,
        timezone: values.timezone,
        exam_date: values.exam_date ? values.exam_date : null,
        min_streak_minutes: values.min_streak_minutes,
        notifications_enabled: values.notifications_enabled,
        priority_subjects: subjects.map((subj) => ({
          subject_id: subj.id,
          priority_level: priorityState[subj.id]?.priority_level ?? 1,
          self_estimated_difficulty: priorityState[subj.id]?.self_estimated_difficulty ?? 3,
        })),
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Daily Schedule &amp; Session Settings</CardTitle>
          <p className="mt-1 text-sm text-brand-muted">
            Configure when and how long you prefer to study. The rule-based planner uses these
            settings to create realistic, break-separated study blocks.
          </p>
        </CardHeader>
        <CardContent className="grid gap-5 sm:grid-cols-2">
          <div>
            <label htmlFor="pref-daily-target" className="block text-sm font-bold text-brand-ink">
              Daily Study Target (minutes)
            </label>
            <input
              id="pref-daily-target"
              type="number"
              {...register("daily_target_minutes")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
            {errors.daily_target_minutes ? (
              <p className="mt-1 text-xs font-semibold text-brand-coral">
                {errors.daily_target_minutes.message}
              </p>
            ) : null}
          </div>

          <div>
            <label htmlFor="pref-exam-date" className="block text-sm font-bold text-brand-ink">
              Target Exam Date (optional)
            </label>
            <input
              id="pref-exam-date"
              type="date"
              {...register("exam_date")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
          </div>

          <div>
            <label htmlFor="pref-start-time" className="block text-sm font-bold text-brand-ink">
              Preferred Start Time
            </label>
            <input
              id="pref-start-time"
              type="time"
              {...register("preferred_start_time")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
          </div>

          <div>
            <label htmlFor="pref-end-time" className="block text-sm font-bold text-brand-ink">
              Preferred End Time
            </label>
            <input
              id="pref-end-time"
              type="time"
              {...register("preferred_end_time")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
            {errors.preferred_end_time ? (
              <p className="mt-1 text-xs font-semibold text-brand-coral">
                {errors.preferred_end_time.message}
              </p>
            ) : null}
          </div>

          <div>
            <label htmlFor="pref-session-len" className="block text-sm font-bold text-brand-ink">
              Preferred Session Length (minutes)
            </label>
            <input
              id="pref-session-len"
              type="number"
              {...register("preferred_session_minutes")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
          </div>

          <div>
            <label htmlFor="pref-break-len" className="block text-sm font-bold text-brand-ink">
              Break Duration Between Sessions (minutes)
            </label>
            <input
              id="pref-break-len"
              type="number"
              {...register("break_duration_minutes")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
          </div>

          <div>
            <label htmlFor="pref-revision-freq" className="block text-sm font-bold text-brand-ink">
              Revision Schedule Strategy
            </label>
            <select
              id="pref-revision-freq"
              {...register("revision_frequency")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            >
              {REVISION_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="pref-streak-min" className="block text-sm font-bold text-brand-ink">
              Minimum Daily Minutes for Streak
            </label>
            <input
              id="pref-streak-min"
              type="number"
              {...register("min_streak_minutes")}
              className="mt-1.5 w-full rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm font-medium text-brand-ink"
            />
          </div>

          <div className="sm:col-span-2">
            <span className="block text-sm font-bold text-brand-ink">Weekly Study Days</span>
            <div className="mt-2 flex flex-wrap gap-2">
              {ALL_DAYS.map((day) => {
                const active = studyDays.includes(day.key);
                return (
                  <button
                    key={day.key}
                    type="button"
                    onClick={() => toggleDay(day.key)}
                    className={`rounded-xl px-4 py-2 text-xs font-bold transition-colors ${
                      active
                        ? "bg-brand-blue text-white"
                        : "border border-brand-cream-dark bg-white text-brand-muted hover:text-brand-ink"
                    }`}
                  >
                    {day.label}
                  </button>
                );
              })}
            </div>
            {daysError ? (
              <p className="mt-1 text-xs font-semibold text-brand-coral">{daysError}</p>
            ) : null}
          </div>

          <div className="sm:col-span-2 flex items-center justify-between gap-4 rounded-2xl bg-brand-cream/50 p-4">
            <div>
              <p className="text-sm font-bold text-brand-ink">In-App Study Reminders</p>
              <p className="text-xs text-brand-muted">
                Show reminders for upcoming tasks, overdue blocks, revisions, and daily goals.
              </p>
            </div>
            <input
              type="checkbox"
              {...register("notifications_enabled")}
              className="h-5 w-5 rounded border-brand-cream-dark text-brand-blue"
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Subject Priorities &amp; Self-Rated Difficulty</CardTitle>
          <p className="mt-1 text-sm text-brand-muted">
            Tell the planner which subjects deserve more frequent sessions. Because quiz scores are
            not active yet, your selections guide initial priority estimates.
          </p>
        </CardHeader>
        <CardContent className="space-y-3">
          {subjects.length === 0 ? (
            <Alert variant="info">
              No subjects found in your academic profile. Update your profile first.
            </Alert>
          ) : (
            subjects.map((subj) => {
              const cfg = priorityState[subj.id] ?? {
                priority_level: 1,
                self_estimated_difficulty: 3,
              };
              return (
                <div
                  key={subj.id}
                  className="flex flex-col justify-between gap-3 rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-4 sm:flex-row sm:items-center"
                >
                  <div>
                    <p className="font-extrabold text-brand-ink">{subj.name}</p>
                    {subj.code ? (
                      <p className="text-xs text-brand-muted">{subj.code}</p>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap items-center gap-4">
                    <label className="text-xs font-bold text-brand-ink">
                      Priority:
                      <select
                        value={cfg.priority_level}
                        onChange={(e) =>
                          setPriorityState((prev) => ({
                            ...prev,
                            [subj.id]: {
                              ...cfg,
                              priority_level: Number(e.target.value),
                            },
                          }))
                        }
                        className="ml-2 rounded-lg border border-brand-cream-dark bg-white px-2.5 py-1.5 text-xs font-semibold"
                      >
                        <option value={1}>1 — Standard</option>
                        <option value={2}>2 — Elevated</option>
                        <option value={3}>3 — High Priority</option>
                      </select>
                    </label>
                    <label className="text-xs font-bold text-brand-ink">
                      Difficulty:
                      <select
                        value={cfg.self_estimated_difficulty}
                        onChange={(e) =>
                          setPriorityState((prev) => ({
                            ...prev,
                            [subj.id]: {
                              ...cfg,
                              self_estimated_difficulty: Number(e.target.value),
                            },
                          }))
                        }
                        className="ml-2 rounded-lg border border-brand-cream-dark bg-white px-2.5 py-1.5 text-xs font-semibold"
                      >
                        <option value={1}>1 — Easy</option>
                        <option value={2}>2 — Moderate</option>
                        <option value={3}>3 — Balanced</option>
                        <option value={4}>4 — Challenging</option>
                        <option value={5}>5 — Very Hard</option>
                      </select>
                    </label>
                  </div>
                </div>
              );
            })
          )}
        </CardContent>
      </Card>

      <div className="flex justify-end">
        <Button type="submit" variant="primary" size="lg" disabled={saving}>
          <Save className="h-4 w-4" />
          {saving ? "Saving Preferences..." : "Save Study Preferences"}
        </Button>
      </div>
    </form>
  );
}
