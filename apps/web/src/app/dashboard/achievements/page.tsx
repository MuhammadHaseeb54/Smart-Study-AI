"use client";

import type {
  AchievementCategory,
  AchievementItem,
  GamificationSummaryResponse,
} from "@smartstudy/shared-types";
import { Award, Flame, Lock, Star, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function AchievementsPage() {
  const [summary, setSummary] = useState<GamificationSummaryResponse | null>(null);
  const [achievements, setAchievements] = useState<AchievementItem[]>([]);
  const [categoryFilter, setCategoryFilter] = useState<"all" | AchievementCategory>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sum, achs] = await Promise.all([
        gamificationApi.getSummary(),
        gamificationApi.getAchievements(),
      ]);
      setSummary(sum);
      setAchievements(achs);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load achievements and points ledger."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const filteredAchievements =
    categoryFilter === "all"
      ? achievements
      : achievements.filter((a) => a.category === categoryFilter);
  const unlocked = filteredAchievements.filter((a) => a.unlocked);
  const locked = filteredAchievements.filter((a) => !a.unlocked);

  return (
    <StudentShell>
      <div className="space-y-6">
        {/* EduPlay Achievements Banner & Category Filter Pills */}
        <section className="space-y-5 rounded-3xl border border-brand-blue/20 bg-brand-blue p-6 text-white shadow-soft sm:p-7">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <StudyMascot
                mood={achievements.some((a) => a.unlocked) ? "cheering" : "encouraging"}
                size="md"
                compact
              />
              <div>
                <h1 className="font-heading text-2xl font-extrabold tracking-tight sm:text-3xl">
                  My Achievements &amp; Badges
                </h1>
                <p className="mt-1 text-sm text-white/85">
                  Every badge and point reward is unlocked automatically from your real study
                  sessions, quizzes, flashcards, and learning streaks.
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1.5 self-start rounded-full bg-brand-yellow px-4 py-1.5 text-xs font-extrabold text-brand-ink shadow-sm sm:self-center">
              <Star className="h-3.5 w-3.5 fill-brand-coral text-brand-coral" />
              {achievements.filter((a) => a.unlocked).length} / {achievements.length} Unlocked
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(
              [
                { id: "all", label: "All Badges" },
                { id: "study", label: "Study" },
                { id: "quiz", label: "Quiz" },
                { id: "flashcard", label: "Flashcards" },
                { id: "consistency", label: "Streaks" },
                { id: "learning", label: "Challenges" },
              ] as Array<{ id: "all" | AchievementCategory; label: string }>
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setCategoryFilter(tab.id)}
                className={`rounded-full px-4 py-1.5 text-xs font-extrabold uppercase tracking-wide transition ${
                  categoryFilter === tab.id
                    ? "bg-brand-yellow text-brand-ink shadow-sm"
                    : "border border-white/25 bg-white/10 text-white/90 hover:border-white/50 hover:bg-white/20"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading || !summary ? (
          <div className="flex justify-center py-14">
            <Spinner />
          </div>
        ) : (
          <>
            {/* Points Dashboard */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card className="border-brand-blue/30 bg-brand-blue-soft/30">
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">Total Points</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-blue">
                    {summary.total_points}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">Earned Today</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-green-dark">
                    +{summary.points_today}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">This Week</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-ink">
                    +{summary.points_this_week}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">This Month</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-ink">
                    +{summary.points_this_month}
                  </p>
                </CardContent>
              </Card>
            </div>

            {/* Learning Streak Calendar */}
            <Card>
              <CardHeader>
                <CardTitle className="flex flex-wrap items-center justify-between gap-2 text-base">
                  <span className="flex items-center gap-2">
                    <Flame className="h-5 w-5 text-brand-coral" />
                    Daily &amp; Weekly Learning Streak ({summary.streak.timezone})
                  </span>
                  <div className="flex gap-2">
                    <Badge variant="coral">Current: {summary.streak.current_streak}d</Badge>
                    <Badge variant="blue">Longest: {summary.streak.longest_streak}d</Badge>
                    <Badge variant="green">Active Days: {summary.streak.total_active_days}</Badge>
                  </div>
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-7 gap-2">
                {summary.streak.weekly_calendar.map((day) => (
                  <div
                    key={day.date}
                    className={`rounded-2xl border p-3 text-center ${
                      day.is_active
                        ? "border-brand-green bg-brand-green-soft text-brand-green-dark"
                        : "border-brand-cream-dark bg-brand-cream/40 text-brand-muted"
                    }`}
                  >
                    <p className="text-xs font-bold">{day.day_label}</p>
                    <p className="mt-1 text-lg font-extrabold">{day.events_count}</p>
                    <p className="text-[10px]">{day.date.slice(5)}</p>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Unlocked Achievements */}
            <section className="space-y-3">
              <h2 className="flex items-center gap-2 text-lg font-extrabold text-brand-ink">
                <Trophy className="h-5 w-5 text-brand-green-dark" />
                Unlocked Badges ({unlocked.length})
              </h2>
              {unlocked.length === 0 ? (
                <Card>
                  <CardContent className="py-8 text-center text-sm text-brand-muted">
                    Complete a quiz, flashcard review, study session, or daily challenge to unlock
                    your first achievement!
                  </CardContent>
                </Card>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {unlocked.map((ach) => (
                    <Card
                      key={ach.id}
                      className="border-brand-yellow bg-brand-yellow-soft/35 shadow-sm"
                    >
                      <CardContent className="flex items-start gap-3 p-4">
                        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-yellow text-brand-ink shadow-sm">
                          <Award className="h-6 w-6" />
                        </div>
                        <div className="min-w-0 flex-1 space-y-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-extrabold text-brand-ink">{ach.name}</span>
                            <Badge variant="green">+{ach.points_reward} pts</Badge>
                          </div>
                          <p className="text-xs text-brand-muted">{ach.description}</p>
                          {ach.unlocked_at ? (
                            <p className="text-[11px] font-semibold text-brand-green-dark">
                              Unlocked {new Date(ach.unlocked_at).toLocaleDateString()}
                            </p>
                          ) : null}
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </section>

            {/* Locked Achievements */}
            <section className="space-y-3">
              <h2 className="flex items-center gap-2 text-lg font-extrabold text-brand-ink">
                <Lock className="h-4 w-4 text-brand-muted" />
                Locked Milestones ({locked.length})
              </h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {locked.map((ach) => (
                  <Card key={ach.id} className="opacity-80">
                    <CardContent className="space-y-1.5 p-4">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-brand-ink">{ach.name}</span>
                        <Badge variant="cream">+{ach.points_reward} pts</Badge>
                      </div>
                      <p className="text-xs text-brand-muted">{ach.description}</p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </section>

            {/* Recent Points Ledger */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Recent Points Transactions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {summary.recent_transactions.length === 0 ? (
                  <p className="text-sm text-brand-muted">No point transactions yet.</p>
                ) : (
                  summary.recent_transactions.map((tx) => (
                    <div
                      key={tx.id}
                      className="flex items-center justify-between rounded-xl bg-brand-cream/50 px-4 py-2.5 text-sm"
                    >
                      <div>
                        <p className="font-semibold text-brand-ink">{tx.description}</p>
                        <p className="text-xs text-brand-muted">
                          {new Date(tx.created_at).toLocaleString()}
                        </p>
                      </div>
                      <Badge variant={tx.points >= 0 ? "green" : "coral"}>
                        {tx.points >= 0 ? `+${tx.points}` : tx.points} pts
                      </Badge>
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
