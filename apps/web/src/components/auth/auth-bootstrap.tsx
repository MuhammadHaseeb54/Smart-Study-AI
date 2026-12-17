"use client";

import { useEffect } from "react";
import { useAuthStore } from "@/store/auth-store";

export function AuthBootstrap() {
  const initialized = useAuthStore((s) => s.initialized);
  const hydrate = useAuthStore((s) => s.hydrate);

  useEffect(() => {
    if (!initialized) {
      void hydrate();
    }
  }, [initialized, hydrate]);

  return null;
}
