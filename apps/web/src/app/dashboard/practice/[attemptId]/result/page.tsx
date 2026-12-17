"use client";

import { useParams } from "next/navigation";

import { AttemptResultView } from "@/components/assessment/attempt-result-view";
import { StudentShell } from "@/components/layout/student-shell";

export default function PracticeResultPage() {
  const params = useParams<{ attemptId: string }>();
  return (
    <StudentShell>
      <AttemptResultView attemptId={params.attemptId} variant="practice" />
    </StudentShell>
  );
}
