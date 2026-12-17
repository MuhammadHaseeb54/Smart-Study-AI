"use client";

import type { LeaderboardResponse } from "@smartstudy/shared-types";
import { Award, Eye, EyeOff, Flame, Shield, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function LeaderboardPage() {
  const [period, setPeriod] = useState<"weekly" | "monthly" | "all-time">("weekly");
  const [data, setData] = useState<LeaderboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [nickname, setNickname] = useState("");
  const [isVisible, setIsVisible] = useState(true);
  const [savingPref, setSavingPref] = useState(false);

  const loadBoard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await gamificationApi.getLeaderboard(period);
      setData(res);
      setNickname(res.current_student_preference.display_name ?? "");
      setIsVisible(res.current_student_preference.is_visible);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load leaderboard."));
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    void loadBoard();
  }, [loadBoard]);

  const handleSavePrivacy = async () => {
    setSavingPref(true);
    setError(null);
    setNotice(null);
    try {
      await gamificationApi.updateLeaderboardPreference({
        display_name: nickname.trim() || null,
        is_visible: isVisible,
      });
      setNotice("Leaderboard privacy settings updated.");
      await loadBoard();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save leaderboard privacy settings."));
    } finally {
      setSavingPref(false);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">Academic Cohort Leaderboard</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Real learning points ranked strictly within your Board, Class, and Academic Session.
            </p>
          </div>
          <div className="flex rounded-xl border border-brand-cream-dark bg-white p-1">
            {(
              [
                ["weekly", "Weekly"],
                ["monthly", "Monthly"],
                ["all-time", "All-Time"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setPeriod(key)}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
                  period === key
                    ? "bg-brand-blue text-white"
                    : "text-brand-muted hover:text-brand-ink"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {loading || !data ? (
          <div className="flex justify-center py-14">
            <Spinner />
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="blue">{data.board_name}</Badge>
                <Badge variant="green">{data.class_name}</Badge>
                {data.session_name ? <Badge variant="cream">{data.session_name}</Badge> : null}
                <Badge variant="cream">{data.total_participants} visible participant(s)</Badge>
              </div>

              {data.notice ? <Alert variant="info">{data.notice}</Alert> : null}

              {data.current_student_entry ? (
                <Card className="border-brand-blue bg-brand-blue-soft/30">
                  <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
                    <div>
                      <p className="text-xs font-bold uppercase text-brand-blue">Your Standing</p>
                      <p className="text-lg font-extrabold text-brand-ink">
                        {data.current_student_entry.rank > 0
                          ? `Rank #${data.current_student_entry.rank}`
                          : "Private Profile"}{" "}
                        • {data.current_student_entry.display_name}
                      </p>
                    </div>
                    <div className="flex items-center gap-3 text-sm font-bold">
                      <Badge variant="blue">{data.current_student_entry.points} pts</Badge>
                      <span className="inline-flex items-center gap-1 text-xs text-brand-muted">
                        <Award className="h-3.5 w-3.5" />
                        {data.current_student_entry.achievements_count}
                      </span>
                      <span className="inline-flex items-center gap-1 text-xs text-brand-coral">
                        <Flame className="h-3.5 w-3.5" />
                        {data.current_student_entry.current_streak}d
                      </span>
                    </div>
                  </CardContent>
                </Card>
              ) : null}

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Trophy className="h-5 w-5 text-brand-blue" />
                    Rankings
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {data.entries.length === 0 ? (
                    <p className="py-8 text-center text-sm text-brand-muted">
                      No public rankings to show for this period yet. Complete quizzes, flashcards,
                      or study sessions to earn points!
                    </p>
                  ) : (
                    data.entries.map((row) => (
                      <div
                        key={row.student_id}
                        className={`flex items-center justify-between rounded-2xl border px-4 py-3 ${
                          row.is_current_student
                            ? "border-brand-blue bg-brand-blue-soft/40"
                            : "border-brand-cream-dark bg-white"
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-brand-cream text-sm font-extrabold text-brand-ink">
                            #{row.rank}
                          </span>
                          <div>
                            <p className="text-sm font-bold text-brand-ink">
                              {row.display_name}
                              {row.is_current_student ? " (You)" : ""}
                            </p>
                            <p className="text-xs text-brand-muted">
                              {row.achievements_count} badges • {row.current_streak}d streak
                            </p>
                          </div>
                        </div>
                        <Badge variant="blue">{row.points} pts</Badge>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Privacy Controls Card */}
            <Card className="h-fit">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Shield className="h-4 w-4 text-brand-green-dark" />
                  Privacy &amp; Display Name
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-xs leading-relaxed text-brand-muted">
                  Your email address and personal profile are never shown. You can set a custom
                  display nickname or hide yourself from public rankings at any time.
                </p>
                <div className="space-y-1">
                  <label className="text-xs font-bold uppercase text-brand-muted">
                    Nickname (Optional)
                  </label>
                  <Input
                    value={nickname}
                    onChange={(e) => setNickname(e.target.value)}
                    placeholder="e.g. ScienceScholar"
                  />
                </div>
                <label className="flex items-center justify-between rounded-xl border border-brand-cream-dark p-3 text-xs font-bold text-brand-ink">
                  <span className="inline-flex items-center gap-1.5">
                    {isVisible ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                    Show me on public leaderboard
                  </span>
                  <input
                    type="checkbox"
                    checked={isVisible}
                    onChange={(e) => setIsVisible(e.target.checked)}
                  />
                </label>
                <Button
                  className="w-full"
                  disabled={savingPref}
                  onClick={() => void handleSavePrivacy()}
                >
                  {savingPref ? "Saving..." : "Save Privacy Preferences"}
                </Button>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </StudentShell>
  );
}
