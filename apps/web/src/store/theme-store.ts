"use client";

import { create } from "zustand";

export type AppThemeMode = "light" | "dark" | "colorful";

const STORAGE_KEY = "smartstudy_theme_mode";

function applyThemeToDom(mode: AppThemeMode): void {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  root.setAttribute("data-theme", mode);
  if (mode === "dark") {
    root.classList.add("dark");
  } else {
    root.classList.remove("dark");
  }
}

interface ThemeState {
  mode: AppThemeMode;
  hydrated: boolean;
  setMode: (mode: AppThemeMode) => void;
  hydrate: () => void;
}

export const useThemeStore = create<ThemeState>((set) => ({
  mode: "colorful",
  hydrated: false,
  setMode: (mode) => {
    applyThemeToDom(mode);
    try {
      window.localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      // Ignore storage errors in private mode
    }
    set({ mode, hydrated: true });
  },
  hydrate: () => {
    let saved: AppThemeMode = "colorful";
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw === "light" || raw === "dark" || raw === "colorful") {
        saved = raw;
      }
    } catch {
      // Ignore storage errors
    }
    applyThemeToDom(saved);
    set({ mode: saved, hydrated: true });
  },
}));
