"use client";

import type { StudyPlanItem } from "@smartstudy/shared-types";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { StudyTaskCard } from "@/components/planner/today-schedule";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { plannerApi } from "@/lib/planner-api";
import { formatDateReadable } from "@/lib/utils";

export default function StudyPlanDetailPage() {
  const params = useParams<{ planId: string }>();
  const planId = params?.planId;
  const [plan, setPlan] = useState<StudyPlanItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPlan = useCallback(async () => {
    if (!planId) return;
    setLoading(true);
    setError(null);
    try {
      const response = await plannerApi.getPlanById(planId);
      setPlan(response);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study plan details."));
    } finally {
      setLoading(false);
    }
  }, [planId]);

  useEffect(() => {
    void loadPlan();
  }, [loadPlan]);

  return (
    <StudentShell>
      <div className="space-y-6">
        <Button variant="outline" size="sm" asChild>
          <Link href="/dashboard/study-planner">
            <ArrowLeft className="h-4 w-4" />
            Back to Study Planner
          </Link>
        </Button>

        {loading ? (
          <div className="py-20">
            <Spinner label="Loading plan details..." />
          </div>
        ) : error || !plan ? (
          <Alert variant="error">{error ?? "Study plan not found."}</Alert>
        ) : (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center gap-2">
                  <CardTitle>{plan.title}</CardTitle>
                  <Badge variant={plan.status === "active" ? "green" : "outline"}>
                    {plan.status}
                  </Badge>
                </div>
                <p className="text-sm text-brand-muted">
                  {formatDateReadable(plan.start_date)} – {formatDateReadable(plan.end_date)} •{" "}
                  {plan.completed_tasks}/{plan.total_tasks} tasks completed • Daily target{" "}
                  {plan.daily_target_minutes} min
                </p>
              </CardHeader>
              {plan.plan_summary || plan.feasibility_warning ? (
                <CardContent className="space-y-3">
                  {plan.plan_summary ? (
                    <p className="text-sm text-brand-ink">{plan.plan_summary}</p>
                  ) : null}
                  {plan.feasibility_warning ? (
                    <Alert variant="error">{plan.feasibility_warning}</Alert>
                  ) : null}
                </CardContent>
              ) : null}
            </Card>

            <div className="space-y-3">
              {plan.tasks.map((task) => (
                <StudyTaskCard key={task.id} task={task} />
              ))}
            </div>
          </>
        )}
      </div>
    </StudentShell>
  );
}
