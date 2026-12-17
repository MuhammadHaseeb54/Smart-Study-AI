"use client";

import type {
  AssessmentRecommendationItem,
  QuizAttemptResultResponse,
  TopicAssessmentPerformance,
} from "@smartstudy/shared-types";
import {
  Bot,
  CalendarPlus,
  CheckCircle2,
  Clock,
  Target,
  Trophy,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { assessmentApi } from "@/lib/assessment-api";

export function QuizResultSummary({ result }: { result: QuizAttemptResultResponse }) {
  const mins = Math.floor(result.duration_seconds / 60);
  const secs = result.duration_seconds % 60;

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card className="border-brand-blue/30 bg-brand-blue-soft/30">
        <CardContent className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Objective Score
            </span>
            <Trophy className="h-5 w-5 text-brand-blue" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-brand-ink">
            {result.percentage.toFixed(1)}%
          </p>
          <p className="mt-1 text-xs text-brand-muted">
            {result.objective_obtained_marks} / {result.objective_total_marks} objective marks
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Correct MCQs
            </span>
            <CheckCircle2 className="h-5 w-5 text-brand-green-dark" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-brand-green-dark">
            {result.correct_answers}
          </p>
          <p className="mt-1 text-xs text-brand-muted">
            Accuracy: {result.mcq_accuracy_percentage.toFixed(1)}% (attempted)
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Incorrect / Skipped
            </span>
            <XCircle className="h-5 w-5 text-brand-coral" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-brand-coral">
            {result.incorrect_answers}{" "}
            <span className="text-base font-semibold text-brand-muted">
              / {result.unanswered_questions}
            </span>
          </p>
          <p className="mt-1 text-xs text-brand-muted">
            Out of {result.total_questions} total questions
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wide text-brand-muted">
              Time Taken
            </span>
            <Clock className="h-5 w-5 text-brand-blue" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-brand-ink">
            {mins}m {secs}s
          </p>
          <p className="mt-1 text-xs text-brand-muted capitalize">Status: {result.status}</p>
        </CardContent>
      </Card>
    </div>
  );
}

export function TopicPerformanceCard({ item }: { item: TopicAssessmentPerformance }) {
  const badgeMap = {
    weak: { label: "Needs Revision", variant: "coral" as const },
    improving: { label: "Improving", variant: "blue" as const },
    strong: { label: "Strong", variant: "green" as const },
    insufficient_attempts: {
      label: `Need ${Math.max(1, item.min_attempts_required - item.total_attempted)} more attempts`,
      variant: "cream" as const,
    },
  };
  const badge = badgeMap[item.classification];

  return (
    <div className="rounded-2xl border border-brand-cream-dark bg-white p-4 space-y-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-sm font-bold text-brand-ink">{item.topic_name}</p>
          <p className="text-xs text-brand-muted">
            {item.subject_name}
            {item.chapter_title ? ` • ${item.chapter_title}` : ""}
          </p>
        </div>
        <Badge variant={badge.variant}>{badge.label}</Badge>
      </div>
      <div className="flex items-center justify-between text-xs text-brand-muted">
        <span>
          {item.correct_answers} / {item.total_attempted} correct
        </span>
        <span className="font-bold text-brand-ink">{item.accuracy_percentage.toFixed(1)}%</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-brand-cream">
        <div
          className={`h-full rounded-full ${
            item.classification === "strong"
              ? "bg-brand-green"
              : item.classification === "weak"
                ? "bg-brand-coral"
                : "bg-brand-blue"
          }`}
          style={{ width: `${Math.max(5, Math.min(100, Math.round(item.accuracy_percentage)))}%` }}
        />
      </div>
    </div>
  );
}

export function RevisionRecommendation({
  rec,
}: {
  rec: AssessmentRecommendationItem;
}) {
  const [scheduling, setScheduling] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const handleAddToPlanner = async () => {
    setScheduling(true);
    try {
      const res = await assessmentApi.scheduleRevisionTask({
        subject_id: rec.subject_id,
        chapter_id: rec.chapter_id,
        topic_name: rec.topic_name,
        task_type: "revision",
        estimated_duration_minutes: 30,
      });
      setStatusMsg(res.message);
    } catch {
      setStatusMsg("Could not schedule task right now.");
    } finally {
      setScheduling(false);
    }
  };

  return (
    <div className="rounded-2xl border border-brand-cream-dark bg-white p-4 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Target className="h-4 w-4 text-brand-coral" />
            <p className="text-sm font-bold text-brand-ink">
              {rec.topic_name || rec.chapter_title || rec.subject_name}
            </p>
          </div>
          <p className="text-xs text-brand-ink">{rec.message}</p>
          <p className="text-xs text-brand-muted">{rec.suggested_action}</p>
        </div>
        <Badge variant={rec.recommendation_type === "weak_topic" ? "coral" : "blue"}>
          {rec.recommendation_type.replace("_", " ")}
        </Badge>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {rec.can_add_planner_task ? (
          <Button
            size="sm"
            variant="outline"
            onClick={handleAddToPlanner}
            disabled={scheduling}
          >
            <CalendarPlus className="h-3.5 w-3.5" />
            {scheduling ? "Adding..." : "Add Revision to Planner"}
          </Button>
        ) : null}
        <Link
          href={`/dashboard/ai-tutor?prompt=${encodeURIComponent(rec.ai_tutor_prompt)}`}
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand-blue-soft px-3 py-1.5 text-xs font-semibold text-brand-blue hover:bg-brand-blue hover:text-white transition-colors"
        >
          <Bot className="h-3.5 w-3.5" />
          Ask AI Tutor
        </Link>
        {statusMsg ? (
          <span className="text-xs font-semibold text-brand-green-dark">{statusMsg}</span>
        ) : null}
      </div>
    </div>
  );
}
