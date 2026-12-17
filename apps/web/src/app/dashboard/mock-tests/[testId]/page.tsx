"use client";

import { useParams } from "next/navigation";

import { AttemptRunner } from "@/components/assessment/attempt-runner";
import { StudentShell } from "@/components/layout/student-shell";

export default function MockTestAttemptPage() {
  const params = useParams<{ testId: string }>();
  return (
    <StudentShell>
      <AttemptRunner attemptId={params.testId} variant="mock" />
    </StudentShell>
  );
}
