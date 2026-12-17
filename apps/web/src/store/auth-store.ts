import { create } from "zustand";
import type { User } from "@smartstudy/shared-types";

import { authApi, registerSessionExpiredHandler } from "@/lib/api-client";

interface AuthState {
  user: User | null;
  initialized: boolean;
  isLoading: boolean;
  hydrate: () => Promise<void>;
  setUser: (user: User | null) => void;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  initialized: false,
  isLoading: false,

  hydrate: async () => {
    if (get().isLoading) return;
    set({ isLoading: true });
    try {
      const user = await authApi.me();
      set({ user, initialized: true, isLoading: false });
    } catch {
      set({ user: null, initialized: true, isLoading: false });
    }
  },

  setUser: (user) => {
    set({ user, initialized: true, isLoading: false });
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      set({ user: null, initialized: true, isLoading: false });
    }
  },
}));

registerSessionExpiredHandler(() => {
  useAuthStore.setState({ user: null, initialized: true, isLoading: false });
});

export function getPostAuthRoute(user: User): string {
  if (user.role === "admin") {
    return "/admin";
  }
  return user.onboarding_completed ? "/dashboard" : "/onboarding";
}
