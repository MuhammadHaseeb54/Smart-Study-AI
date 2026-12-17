"use client";

import type { DailyGoalItem, StreakSummary } from "@smartstudy/shared-types";
import {
  CheckCircle2,
  Clock,
  Flame,
  Hourglass,
  ListTodo,
  Target,
} from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { formatMinutesCompact } from "@/lib/planner-api";

interface DailyOverviewCardsProps {
  dailyGoal: DailyGoalItem;
  streak: StreakSummary;
}

export function DailyOverviewCards({ dailyGoal, streak }: DailyOverviewCardsProps) {
  const cards = [
    {
      label: "Today's Study Goal",
      value: formatMinutesCompact(dailyGoal.target_minutes),
      sub: `${dailyGoal.completion_percentage}% achieved`,
      icon: Target,
      accent: "text-brand-blue bg-brand-blue-soft",
    },
    {
      label: "Completed Study Time",
      value: formatMinutesCompact(dailyGoal.completed_minutes),
      sub: "Logged via study timer",
      icon: Clock,
      accent: "text-brand-green-dark bg-brand-green-soft",
    },
    {
      label: "Remaining Study Time",
      value: formatMinutesCompact(dailyGoal.remaining_minutes),
      sub:
        dailyGoal.remaining_minutes === 0
          ? "Daily goal achieved!"
          : "Left to hit today's target",
      icon: Hourglass,
      accent: "text-brand-coral bg-brand-coral-soft",
    },
    {
      label: "Tasks Completed",
      value: `${dailyGoal.completed_tasks}`,
      sub: `of ${dailyGoal.target_tasks} scheduled today`,
      icon: CheckCircle2,
      accent: "text-brand-green-dark bg-brand-green-soft",
    },
    {
      label: "Pending Tasks",
      value: `${dailyGoal.remaining_tasks}`,
      sub: dailyGoal.remaining_tasks === 0 ? "All caught up today" : "Scheduled for today",
      icon: ListTodo,
      accent: "text-brand-blue bg-brand-blue-soft",
    },
    {
      label: "Current Study Streak",
      value: `${streak.current_streak} ${streak.current_streak === 1 ? "day" : "days"}`,
      sub: `Best: ${streak.longest_streak}d (≥${streak.qualifying_threshold_minutes}m/day)`,
      icon: Flame,
      accent: "text-brand-coral bg-brand-coral-soft",
    },
  ];

  return (
    <section aria-label="Today's study overview" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {cards.map((item) => {
        const Icon = item.icon;
        return (
          <Card key={item.label}>
            <CardContent className="flex items-start justify-between gap-3 p-5">
              <div className="space-y-1">
                <p className="text-xs font-bold uppercase tracking-wider text-brand-muted">
                  {item.label}
                </p>
                <p className="text-2xl font-extrabold text-brand-ink">{item.value}</p>
                <p className="text-xs text-brand-muted">{item.sub}</p>
              </div>
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${item.accent}`}
              >
                <Icon className="h-5 w-5" />
              </div>
            </CardContent>
          </Card>
        );
      })}
    </section>
  );
}
