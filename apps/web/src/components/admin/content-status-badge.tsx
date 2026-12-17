"use client";

import type { ContentStatus, CopyrightStatus, MaterialType } from "@smartstudy/shared-types";
import { ChevronLeft, ChevronRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatContentStatus } from "@/lib/content-api";

export const COPYRIGHT_OPTIONS: Array<{ value: CopyrightStatus; label: string }> = [
  { value: "official_open", label: "Official Open Educational Resource" },
  { value: "licensed", label: "Licensed for Platform Distribution" },
  { value: "public_domain", label: "Public Domain" },
  { value: "permission_granted", label: "Written Permission Granted" },
  { value: "pending_verification", label: "Pending Copyright Verification" },
];

export const MATERIAL_TYPE_OPTIONS: Array<{ value: MaterialType; label: string }> = [
  { value: "chapter_notes", label: "Chapter Notes" },
  { value: "study_guide", label: "Study Guide" },
  { value: "important_questions", label: "Important Questions" },
  { value: "solved_exercises", label: "Solved Exercises" },
  { value: "revision_notes", label: "Revision Notes" },
  { value: "other", label: "Other" },
];

export function ContentStatusBadge({ status }: { status: ContentStatus }) {
  const variant =
    status === "published"
      ? "green"
      : status === "pending_review"
        ? "coral"
        : status === "draft"
          ? "blue"
          : "cream";
  return <Badge variant={variant}>{formatContentStatus(status)}</Badge>;
}

export function PaginationControls({
  page,
  totalPages,
  total,
  onPageChange,
}: {
  page: number;
  totalPages: number;
  total: number;
  onPageChange: (nextPage: number) => void;
}) {
  if (totalPages <= 1) {
    return (
      <p className="pt-3 text-xs font-medium text-brand-muted">
        Showing {total} {total === 1 ? "item" : "items"}
      </p>
    );
  }
  return (
    <div className="mt-4 flex items-center justify-between border-t border-brand-cream-dark pt-4">
      <p className="text-xs font-medium text-brand-muted">
        Page {page} of {totalPages} ({total} total)
      </p>
      <div className="flex items-center gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          <ChevronLeft className="h-4 w-4" />
          Previous
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          Next
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
