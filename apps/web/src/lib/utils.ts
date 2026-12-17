import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import type { PreferredLanguage, StudyMedium } from "@smartstudy/shared-types";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatStudyDuration(minutes: number | null | undefined): string {
  if (!minutes || minutes <= 0) return "Not set";
  const hrs = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (hrs === 0) return `${mins} mins / day`;
  if (mins === 0) return `${hrs} ${hrs === 1 ? "hour" : "hours"} / day`;
  return `${hrs}h ${mins}m / day`;
}

export function formatMedium(medium: StudyMedium): string {
  return medium === "urdu" ? "Urdu Medium (اردو میڈیم)" : "English Medium";
}

export function formatLanguage(lang: PreferredLanguage): string {
  switch (lang) {
    case "english":
      return "English";
    case "urdu":
      return "Urdu (اردو)";
    case "roman_urdu":
      return "Roman Urdu";
  }
}

export function formatDateReadable(isoDate: string | null | undefined): string {
  if (!isoDate) return "Not set";
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return isoDate;
  return parsed.toLocaleDateString("en-PK", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
