"use client";

import { useParams } from "next/navigation";

import { AttemptRunner } from "@/components/assessment/attempt-runner";
import { StudentShell } from "@/components/layout/student-shell";

export default function PracticeAttemptPage() {
  const params = useParams<{ attemptId: string }>();
  return (
    <StudentShell>
      <AttemptRunner attemptId={params.attemptId} variant="practice" />
    </StudentShell>
  );
}
