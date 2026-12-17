"use client";

import { useParams } from "next/navigation";

import { AttemptResultView } from "@/components/assessment/attempt-result-view";
import { StudentShell } from "@/components/layout/student-shell";

export default function MockTestResultPage() {
  const params = useParams<{ testId: string }>();
  return (
    <StudentShell>
      <AttemptResultView attemptId={params.testId} variant="mock" />
    </StudentShell>
  );
}
