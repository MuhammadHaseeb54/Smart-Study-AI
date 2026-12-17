"use client";

import type { DailyGoalItem, StreakSummary } from "@smartstudy/shared-types";
import { CalendarDays } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { GoalProgress, StreakCard } from "@/components/planner/goal-progress";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { formatMinutesCompact, plannerApi } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

export default function DailyGoalsPage() {
  const [todayGoal, setTodayGoal] = useState<DailyGoalItem | null>(null);
  const [history, setHistory] = useState<DailyGoalItem[]>([]);
  const [streak, setStreak] = useState<StreakSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadGoals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [today, hist, streakData] = await Promise.all([
        plannerApi.getTodayGoal(),
        plannerApi.getGoalHistory(30),
        plannerApi.getStreaks(),
      ]);
      setTodayGoal(today);
      setHistory(hist);
      setStreak(streakData);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load daily goals."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadGoals();
  }, [loadGoals]);

  const handleUpdateTarget = async (targetMinutes: number) => {
    setError(null);
    setNotice(null);
    try {
      const updated = await plannerApi.updateTodayGoal(targetMinutes);
      setTodayGoal(updated);
      setNotice(`Today's study target updated to ${targetMinutes} minutes.`);
      await loadGoals();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update today's study goal."));
    }
  };

  return (
    <StudentShell>
      <div className="space-y-8">
        <div>
          <h1 className="text-3xl font-extrabold text-brand-ink">Daily Study Goals &amp; Streaks</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Monitor today&apos;s study minutes, adjust daily targets, and track your study consistency.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {loading || !todayGoal || !streak ? (
          <div className="py-20">
            <Spinner label="Loading daily goals..." />
          </div>
        ) : (
          <>
            <div className="grid gap-6 lg:grid-cols-2">
              <GoalProgress goal={todayGoal} onUpdateTarget={handleUpdateTarget} />
              <StreakCard streak={streak} />
            </div>

            <Card>
              <CardHeader className="flex flex-row items-center gap-2">
                <CalendarDays className="h-5 w-5 text-brand-blue" />
                <CardTitle>Daily Goal History (Last 30 Days)</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {history.length === 0 ? (
                  <p className="text-sm text-brand-muted">No daily goal records yet.</p>
                ) : (
                  history.map((item) => (
                    <div
                      key={item.goal_date}
                      className="flex flex-col justify-between gap-2 rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-4 sm:flex-row sm:items-center"
                    >
                      <div>
                        <p className="font-bold text-brand-ink">
                          {formatDateReadable(item.goal_date)}
                        </p>
                        <p className="text-xs text-brand-muted">
                          {formatMinutesCompact(item.completed_minutes)} /{" "}
                          {formatMinutesCompact(item.target_minutes)} • {item.completed_tasks}/
                          {item.target_tasks} tasks
                        </p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-sm font-extrabold text-brand-blue">
                          {item.completion_percentage}%
                        </span>
                        <Badge
                          variant={
                            item.status === "achieved"
                              ? "green"
                              : item.status === "in_progress"
                                ? "blue"
                                : item.status === "missed"
                                  ? "coral"
                                  : "cream"
                          }
                        >
                          {item.status.replace("_", " ")}
                        </Badge>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </StudentShell>
  );
}
