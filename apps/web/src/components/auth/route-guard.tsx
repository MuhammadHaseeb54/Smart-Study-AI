"use client";

import { useRouter } from "next/navigation";
import { type ReactNode, useEffect } from "react";

import { Spinner } from "@/components/ui/spinner";
import { getPostAuthRoute, useAuthStore } from "@/store/auth-store";

type GuardMode = "student-onboarding" | "student-app" | "admin" | "guest-only";

interface RouteGuardProps {
  mode: GuardMode;
  children: ReactNode;
}

export function RouteGuard({ mode, children }: RouteGuardProps) {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const initialized = useAuthStore((s) => s.initialized);
  const hydrate = useAuthStore((s) => s.hydrate);

  useEffect(() => {
    if (!initialized) {
      void hydrate();
    }
  }, [initialized, hydrate]);

  useEffect(() => {
    if (!initialized) return;

    if (mode === "guest-only") {
      if (user) {
        router.replace(getPostAuthRoute(user));
      }
      return;
    }

    if (mode === "admin") {
      if (!user) {
        router.replace("/admin/login");
      } else if (user.role !== "admin") {
        router.replace(getPostAuthRoute(user));
      }
      return;
    }

    if (!user) {
      router.replace("/login");
      return;
    }

    if (user.role === "admin") {
      router.replace("/admin");
      return;
    }

    if (mode === "student-app" && !user.onboarding_completed) {
      router.replace("/onboarding");
    }
  }, [initialized, mode, router, user]);

  if (!initialized) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Checking your session..." />
      </div>
    );
  }

  if (mode === "guest-only" && user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Redirecting to your dashboard..." />
      </div>
    );
  }

  if (mode === "admin" && (!user || user.role !== "admin")) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Verifying administrator access..." />
      </div>
    );
  }

  if (
    (mode === "student-app" || mode === "student-onboarding") &&
    (!user || user.role !== "student")
  ) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Redirecting..." />
      </div>
    );
  }

  if (mode === "student-app" && !user?.onboarding_completed) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Opening student onboarding..." />
      </div>
    );
  }

  return <>{children}</>;
}
