"use client";

import type { DailyGoalItem, StreakSummary } from "@smartstudy/shared-types";
import { Award, CalendarCheck2, Flame, Target } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatMinutesCompact } from "@/lib/planner-api";

interface GoalProgressProps {
  goal: DailyGoalItem;
  onUpdateTarget?: (targetMinutes: number) => Promise<void>;
}

const GOAL_BADGE: Record<
  DailyGoalItem["status"],
  { label: string; variant: "green" | "blue" | "coral" | "cream" }
> = {
  achieved: { label: "Achieved", variant: "green" },
  in_progress: { label: "In Progress", variant: "blue" },
  not_started: { label: "Not Started", variant: "cream" },
  missed: { label: "Missed", variant: "coral" },
};

export function GoalProgress({ goal, onUpdateTarget }: GoalProgressProps) {
  const [editing, setEditing] = useState(false);
  const [minutesInput, setMinutesInput] = useState(String(goal.target_minutes));
  const [saving, setSaving] = useState(false);

  const statusInfo = GOAL_BADGE[goal.status];

  const handleSave = async () => {
    const parsed = Number.parseInt(minutesInput, 10);
    if (!onUpdateTarget || Number.isNaN(parsed) || parsed < 15 || parsed > 720) return;
    setSaving(true);
    try {
      await onUpdateTarget(parsed);
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Target className="h-5 w-5 text-brand-blue" />
          <CardTitle>Daily Study Goal</CardTitle>
        </div>
        <Badge variant={statusInfo.variant}>{statusInfo.label}</Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <p className="text-3xl font-extrabold text-brand-ink">
              {formatMinutesCompact(goal.completed_minutes)}{" "}
              <span className="text-base font-semibold text-brand-muted">
                / {formatMinutesCompact(goal.target_minutes)}
              </span>
            </p>
            <p className="mt-1 text-xs text-brand-muted">
              {goal.remaining_minutes === 0
                ? "Great work! You reached today's study goal."
                : `${formatMinutesCompact(goal.remaining_minutes)} remaining today • ${goal.completed_tasks}/${goal.target_tasks} tasks completed`}
            </p>
          </div>
          <span className="text-2xl font-extrabold text-brand-blue">
            {goal.completion_percentage}%
          </span>
        </div>

        <div className="h-3.5 w-full overflow-hidden rounded-full bg-brand-cream">
          <div
            className="h-full rounded-full bg-brand-blue transition-all duration-300"
            style={{ width: `${Math.min(100, Math.max(0, goal.completion_percentage))}%` }}
          />
        </div>

        {onUpdateTarget ? (
          editing ? (
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <label htmlFor="daily-target-input" className="text-xs font-bold text-brand-ink">
                Today&apos;s target (mins):
              </label>
              <input
                id="daily-target-input"
                type="number"
                min={15}
                max={720}
                value={minutesInput}
                onChange={(e) => setMinutesInput(e.target.value)}
                className="w-24 rounded-xl border border-brand-cream-dark bg-white px-3 py-1.5 text-sm font-semibold text-brand-ink"
              />
              <Button size="sm" variant="primary" disabled={saving} onClick={() => void handleSave()}>
                {saving ? "Saving..." : "Save"}
              </Button>
              <Button size="sm" variant="outline" onClick={() => setEditing(false)}>
                Cancel
              </Button>
            </div>
          ) : (
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setMinutesInput(String(goal.target_minutes));
                setEditing(true);
              }}
            >
              Adjust Today&apos;s Target
            </Button>
          )
        ) : null}
      </CardContent>
    </Card>
  );
}

export function StreakCard({ streak }: { streak: StreakSummary }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Flame className="h-5 w-5 text-brand-coral" />
          <CardTitle>Study Streak</CardTitle>
        </div>
        <Badge variant={streak.studied_today ? "green" : "cream"}>
          {streak.studied_today ? "Active Today" : "Study Today"}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-3 gap-3">
          <div className="rounded-2xl bg-brand-coral-soft/60 p-3 text-center">
            <p className="text-2xl font-extrabold text-brand-coral">{streak.current_streak}</p>
            <p className="text-[11px] font-bold text-brand-ink">Current</p>
          </div>
          <div className="rounded-2xl bg-brand-blue-soft/70 p-3 text-center">
            <p className="flex items-center justify-center gap-1 text-2xl font-extrabold text-brand-blue">
              <Award className="h-5 w-5" />
              {streak.longest_streak}
            </p>
            <p className="text-[11px] font-bold text-brand-ink">Longest</p>
          </div>
          <div className="rounded-2xl bg-brand-green-soft/70 p-3 text-center">
            <p className="flex items-center justify-center gap-1 text-2xl font-extrabold text-brand-green-dark">
              <CalendarCheck2 className="h-5 w-5" />
              {streak.total_active_days}
            </p>
            <p className="text-[11px] font-bold text-brand-ink">Active Days</p>
          </div>
        </div>
        <p className="text-xs text-brand-muted">
          A day counts toward your streak once you log at least{" "}
          <strong>{streak.qualifying_threshold_minutes} minutes</strong> of focused study time (
          {streak.timezone}).
        </p>
      </CardContent>
    </Card>
  );
}
