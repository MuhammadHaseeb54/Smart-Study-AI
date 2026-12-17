"use client";

import type { PointsTransactionItem } from "@smartstudy/shared-types";
import { Award, Coins, Gamepad2, Layers, RotateCcw, SlidersHorizontal } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import {
  type AdminGamificationOverview,
  gamificationApi,
} from "@/lib/gamification-api";

export default function AdminGamificationHubPage() {
  const [overview, setOverview] = useState<AdminGamificationOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [reversingTx, setReversingTx] = useState<PointsTransactionItem | null>(null);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await gamificationApi.getAdminOverview();
      setOverview(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load gamification overview."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleConfirmReverse = async () => {
    if (!reversingTx || reason.trim().length < 5) {
      setError("Please enter a clear audit reason (at least 5 characters).");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await gamificationApi.reverseAdminTransaction(reversingTx.id, reason.trim());
      setSuccess(`Transaction reversed and logged in audit trail.`);
      setReversingTx(null);
      setReason("");
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to reverse transaction."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink">
            Gamification &amp; Learning Engagement
          </h1>
          <p className="mt-1 text-sm text-brand-muted">
            Monitor real points ledger activity, manage reward rules, review AI flashcards, and
            audit reversals.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {[
            { href: "/admin/points-rules", label: "Points Rules", icon: Coins },
            { href: "/admin/achievements", label: "Achievements", icon: Award },
            { href: "/admin/activities", label: "Fun Activities", icon: Gamepad2 },
            { href: "/admin/flashcards", label: "Flashcards Review", icon: Layers },
            { href: "/admin/leaderboard-settings", label: "Leaderboard Config", icon: SlidersHorizontal },
          ].map((nav) => {
            const Icon = nav.icon;
            return (
              <Link
                key={nav.href}
                href={nav.href}
                className="flex items-center gap-2.5 rounded-2xl border border-brand-cream-dark bg-white p-4 text-sm font-bold text-brand-ink shadow-sm transition hover:border-brand-blue hover:text-brand-blue"
              >
                <Icon className="h-4 w-4 text-brand-blue" />
                {nav.label}
              </Link>
            );
          })}
        </div>

        {loading || !overview ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Points Awarded</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                    {overview.total_points_awarded}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {overview.total_points_reversed} pts reversed
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Achievements</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                    {overview.active_achievements_count}
                  </p>
                  <p className="text-xs text-brand-muted">{overview.total_unlocks} total unlocks</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Fun Activities</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-green-dark">
                    {overview.published_activities_count}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {overview.active_rules_count} active reward rules
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Flashcard Decks</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                    {overview.published_flashcard_decks_count}
                  </p>
                  <p className="text-xs text-brand-coral">
                    {overview.pending_ai_decks_count} pending AI review
                  </p>
                </CardContent>
              </Card>
            </div>

            {reversingTx ? (
              <Card className="border-brand-coral">
                <CardHeader>
                  <CardTitle className="text-base text-brand-coral">
                    Confirm Auditable Reward Reversal
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-brand-ink">
                    Reversing <strong>+{reversingTx.points} pts</strong> for{" "}
                    <strong>{reversingTx.student_name || reversingTx.student_id}</strong> (
                    {reversingTx.description}).
                  </p>
                  <Input
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="Enter mandatory audit reason for reversal..."
                  />
                  <div className="flex gap-2">
                    <Button
                      variant="primary"
                      disabled={submitting}
                      onClick={() => void handleConfirmReverse()}
                    >
                      {submitting ? "Reversing..." : "Confirm Reversal"}
                    </Button>
                    <Button variant="outline" onClick={() => setReversingTx(null)}>
                      Cancel
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ) : null}

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Recent Points Transaction Ledger</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {overview.recent_transactions.length === 0 ? (
                  <p className="text-sm text-brand-muted">No points transactions recorded yet.</p>
                ) : (
                  overview.recent_transactions.map((tx) => (
                    <div
                      key={tx.id}
                      className="flex flex-col gap-2 rounded-2xl border border-brand-cream-dark p-3.5 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="space-y-0.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-bold text-brand-ink">
                            {tx.student_name || tx.student_id}
                          </span>
                          <Badge variant={tx.points >= 0 ? "green" : "coral"}>
                            {tx.points >= 0 ? `+${tx.points}` : tx.points} pts
                          </Badge>
                          <Badge variant="cream">{tx.transaction_type}</Badge>
                          {tx.is_reversed ? <Badge variant="coral">Reversed</Badge> : null}
                        </div>
                        <p className="text-xs text-brand-muted">
                          {tx.description} • {new Date(tx.created_at).toLocaleString()}
                        </p>
                        {tx.audit_reason ? (
                          <p className="text-xs text-brand-coral">Audit: {tx.audit_reason}</p>
                        ) : null}
                      </div>
                      {tx.points > 0 && !tx.is_reversed ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setReversingTx(tx);
                            setReason("");
                          }}
                        >
                          <RotateCcw className="h-3.5 w-3.5" />
                          Reverse
                        </Button>
                      ) : null}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </AdminShell>
  );
}
