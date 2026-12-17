"use client";

import type { GamificationSummaryResponse } from "@smartstudy/shared-types";
import {
  Award,
  Compass,
  Flame,
  Gamepad2,
  Layers,
  Trophy,
  Zap,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { getStudentLevel } from "@/components/brand/study-mascot";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { gamificationApi } from "@/lib/gamification-api";

export function DashboardGamificationStrip() {
  const [summary, setSummary] = useState<GamificationSummaryResponse | null>(null);

  useEffect(() => {
    let mounted = true;
    void (async () => {
      try {
        const data = await gamificationApi.getSummary();
        if (mounted) setSummary(data);
      } catch {
        // Non-blocking compact widget
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  if (!summary) return null;
  const levelInfo = getStudentLevel(summary.total_points);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-extrabold text-brand-ink">
            Your Learning Level &amp; Momentum
          </h2>
          <Badge variant="blue">
            Level {levelInfo.level} · {levelInfo.title}
          </Badge>
        </div>
        <div className="flex flex-wrap gap-3 text-xs font-bold text-brand-blue">
          <Link href="/dashboard/achievements" className="hover:underline">
            Achievements →
          </Link>
          <Link href="/dashboard/leaderboard" className="hover:underline">
            Leaderboard →
          </Link>
          <Link href="/dashboard/recommendations" className="hover:underline">
            Recommendations →
          </Link>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Link href="/dashboard/achievements">
          <Card className="h-full border-brand-cream-dark transition hover:border-brand-coral">
            <CardContent className="p-4 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-brand-muted">
                  Learning Streak
                </span>
                <Flame className="h-4 w-4 text-brand-coral" />
              </div>
              <p className="text-2xl font-extrabold text-brand-ink">
                {summary.streak.current_streak}d
              </p>
              <div className="flex gap-1 pt-1">
                {summary.streak.weekly_calendar.map((d) => (
                  <span
                    key={d.date}
                    title={`${d.date}: ${d.events_count} activity(s)`}
                    className={`h-2 flex-1 rounded-full ${
                      d.is_active ? "bg-brand-green" : "bg-brand-cream-dark"
                    }`}
                  />
                ))}
              </div>
            </CardContent>
          </Card>
        </Link>

        <Link href="/dashboard/achievements">
          <Card className="h-full border-brand-cream-dark transition hover:border-brand-blue">
            <CardContent className="p-4 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-brand-muted">
                  Level {levelInfo.level} Points
                </span>
                <Trophy className="h-4 w-4 text-brand-blue" />
              </div>
              <p className="text-2xl font-extrabold text-brand-blue">{summary.total_points}</p>
              <div className="h-2 w-full overflow-hidden rounded-full bg-brand-cream">
                <div
                  className="h-full rounded-full bg-brand-blue transition-all"
                  style={{ width: `${levelInfo.progressPercent}%` }}
                />
              </div>
              <p className="text-[11px] text-brand-muted">
                +{summary.points_this_week} wk · {levelInfo.nextLevelPoints - levelInfo.currentPoints > 0 ? `${levelInfo.nextLevelPoints - levelInfo.currentPoints} to Lv.${levelInfo.level + 1}` : "Max tier!"}
              </p>
            </CardContent>
          </Card>
        </Link>

        <Link href="/dashboard/fun-learning">
          <Card className="h-full border-brand-cream-dark transition hover:border-brand-green">
            <CardContent className="p-4 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-brand-muted">
                  Daily Challenge
                </span>
                <Zap className="h-4 w-4 text-brand-green-dark" />
              </div>
              <p className="text-sm font-extrabold text-brand-ink">
                {summary.daily_challenge_completed_today ? "Completed Today" : "Ready to Play"}
              </p>
              <Badge variant={summary.daily_challenge_completed_today ? "green" : "blue"}>
                {summary.daily_challenge_completed_today ? "Reward Earned" : "Earn Bonus Pts"}
              </Badge>
            </CardContent>
          </Card>
        </Link>

        <Link href="/dashboard/flashcards">
          <Card className="h-full border-brand-cream-dark transition hover:border-brand-blue">
            <CardContent className="p-4 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-brand-muted">
                  Flashcards Due
                </span>
                <Layers className="h-4 w-4 text-brand-blue" />
              </div>
              <p className="text-2xl font-extrabold text-brand-ink">
                {summary.flashcards_due_count}
              </p>
              <p className="text-xs text-brand-muted">Spaced repetition queue</p>
            </CardContent>
          </Card>
        </Link>

        <Link href="/dashboard/recommendations">
          <Card className="h-full border-brand-cream-dark transition hover:border-brand-coral">
            <CardContent className="p-4 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-brand-muted">
                  Next Study Actions
                </span>
                <Compass className="h-4 w-4 text-brand-coral" />
              </div>
              <p className="text-2xl font-extrabold text-brand-ink">
                {summary.pending_recommendations_count}
              </p>
              <p className="text-xs text-brand-muted">
                {summary.unlocked_achievements_count}/{summary.total_achievements_count} badges
              </p>
            </CardContent>
          </Card>
        </Link>
      </div>

      {summary.recent_achievements.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-brand-cream-dark bg-white px-4 py-3 text-xs">
          <Award className="h-4 w-4 text-brand-blue" />
          <span className="font-bold text-brand-ink">Recent Badges:</span>
          {summary.recent_achievements.map((a) => (
            <Badge key={a.id} variant="green">
              {a.name}
            </Badge>
          ))}
        </div>
      ) : null}
    </section>
  );
}
