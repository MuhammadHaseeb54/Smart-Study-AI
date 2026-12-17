"use client";

import type { StudentRecommendationCard } from "@smartstudy/shared-types";
import {
  ArrowRight,
  CalendarPlus,
  CheckCircle2,
  Compass,
  X,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function RecommendationsPage() {
  const [recs, setRecs] = useState<StudentRecommendationCard[]>([]);
  const [includeResolved, setIncludeResolved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadRecs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await gamificationApi.listRecommendations(includeResolved);
      setRecs(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load personalized recommendations."));
    } finally {
      setLoading(false);
    }
  }, [includeResolved]);

  useEffect(() => {
    void loadRecs();
  }, [loadRecs]);

  const handleAction = async (
    recId: string,
    action: "complete" | "dismiss" | "plan"
  ) => {
    setBusyId(recId);
    setError(null);
    setNotice(null);
    try {
      if (action === "plan") {
        const res = await gamificationApi.addRecommendationToPlan(recId);
        setNotice(res.message);
      } else if (action === "complete") {
        await gamificationApi.completeRecommendation(recId);
        setNotice("Recommendation marked completed.");
        await loadRecs();
      } else {
        await gamificationApi.dismissRecommendation(recId);
        setNotice("Recommendation dismissed.");
        await loadRecs();
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Action failed."));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Personalized Learning Recommendations
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Deterministic next-step guidance derived strictly from your real quiz accuracy,
              flashcard mastery, and study history.
            </p>
          </div>
          <label className="inline-flex items-center gap-2 rounded-xl border border-brand-cream-dark bg-white px-3.5 py-2 text-xs font-bold text-brand-ink">
            <input
              type="checkbox"
              checked={includeResolved}
              onChange={(e) => setIncludeResolved(e.target.checked)}
            />
            Show Completed / Dismissed
          </label>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {loading ? (
          <div className="flex justify-center py-14">
            <Spinner />
          </div>
        ) : recs.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center space-y-2">
              <Compass className="mx-auto h-8 w-8 text-brand-muted" />
              <p className="font-bold text-brand-ink">
                No pending recommendations right now.
              </p>
              <p className="text-xs text-brand-muted">
                Complete at least 3 questions in a topic or review flashcards so SmartStudy AI can
                generate reliable performance recommendations.
              </p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {recs.map((rec) => (
              <Card key={rec.id}>
                <CardContent className="space-y-3 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant={
                          rec.priority === "high"
                            ? "coral"
                            : rec.priority === "medium"
                              ? "blue"
                              : "green"
                        }
                      >
                        {rec.priority} priority
                      </Badge>
                      <Badge variant="cream">{rec.recommendation_type.replace("_", " ")}</Badge>
                      <Badge variant="blue">{rec.subject_name}</Badge>
                      {rec.status !== "pending" ? (
                        <Badge variant="cream">{rec.status}</Badge>
                      ) : null}
                    </div>
                    <span className="text-xs text-brand-muted">{rec.reason}</span>
                  </div>

                  <div>
                    <h2 className="text-base font-extrabold text-brand-ink">{rec.title}</h2>
                    <p className="mt-1 text-sm text-brand-ink">{rec.explanation}</p>
                    <p className="mt-1 text-xs text-brand-muted">
                      Suggested Action: {rec.suggested_action}
                    </p>
                  </div>

                  {rec.status === "pending" ? (
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      {rec.related_resource_url ? (
                        <Link
                          href={rec.related_resource_url}
                          className="inline-flex items-center gap-1 rounded-xl bg-brand-blue px-3.5 py-2 text-xs font-bold text-white hover:bg-brand-blue/90"
                        >
                          Start Activity
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Link>
                      ) : null}
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busyId === rec.id}
                        onClick={() => void handleAction(rec.id, "plan")}
                      >
                        <CalendarPlus className="h-3.5 w-3.5" />
                        Add to Study Planner
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busyId === rec.id}
                        onClick={() => void handleAction(rec.id, "complete")}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Complete
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busyId === rec.id}
                        onClick={() => void handleAction(rec.id, "dismiss")}
                      >
                        <X className="h-3.5 w-3.5" />
                        Dismiss
                      </Button>
                    </div>
                  ) : null}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </StudentShell>
  );
}
