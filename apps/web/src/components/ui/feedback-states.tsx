"use client";

import { AlertTriangle, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";

import { BuddyMascot, type MascotMood } from "@/components/brand/study-mascot";
import { Button } from "@/components/ui/button";

export function EmptyState({
  title,
  description,
  mood = "encouraging",
  action,
}: {
  title: string;
  description: string;
  mood?: MascotMood;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-3xl border border-brand-cream-dark bg-white px-6 py-10 text-center shadow-card">
      <BuddyMascot mood={mood} size="lg" compact />
      <h3 className="font-heading text-lg font-extrabold text-brand-ink">{title}</h3>
      <p className="max-w-md text-sm text-brand-muted">{description}</p>
      {action ? <div className="pt-1">{action}</div> : null}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-3xl border border-brand-coral/35 bg-brand-coral-soft/60 px-6 py-10 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-coral text-white shadow-sm">
        <AlertTriangle className="h-6 w-6" />
      </div>
      <h3 className="font-heading text-lg font-extrabold text-brand-ink">{title}</h3>
      <p className="max-w-md text-sm text-brand-ink/80">{message}</p>
      {onRetry ? (
        <Button variant="primary" size="sm" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" />
          Try Again
        </Button>
      ) : null}
    </div>
  );
}

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading content">
      <div className="h-24 w-full animate-pulse rounded-3xl bg-brand-cream-dark/70" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div
            key={i}
            className="h-24 animate-pulse rounded-2xl bg-brand-cream-dark/60"
          />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-16 w-full animate-pulse rounded-2xl bg-brand-cream-dark/50"
        />
      ))}
    </div>
  );
}
