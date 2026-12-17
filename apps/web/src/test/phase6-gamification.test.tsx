import type { FlashcardItem, GamificationSummaryResponse } from "@smartstudy/shared-types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { FlashcardViewer } from "@/components/gamification/flashcard-viewer";
import { DashboardGamificationStrip } from "@/components/gamification/streak-and-widgets";
import { gamificationApi } from "@/lib/gamification-api";

const SAMPLE_CARD: FlashcardItem = {
  id: "fc-1",
  deck_id: "deck-1",
  question: "What is Newton's Second Law?",
  answer: "F = m * a",
  explanation: "Force equals mass times acceleration.",
  difficulty: "easy",
  source_reference: "Physics 9 PTB, Page 58",
  source_book_id: "b-1",
  source_page: 58,
  source_type: "ai_generated",
  status: "published",
  review_count: 1,
  difficulty_rating: "good",
  is_favorite: false,
  last_reviewed_at: null,
  next_review_at: null,
  mastery_status: "learning",
  is_due: true,
};

describe("Phase 6 Fun Learning, Flashcards & Gamification UI Components", () => {
  it("flips interactive FlashcardViewer, shows AI Generated badge, toggles favorite, and submits spaced repetition rating", () => {
    const onReview = vi.fn();
    const onFav = vi.fn();

    render(
      <FlashcardViewer
        card={SAMPLE_CARD}
        index={0}
        total={5}
        onReview={onReview}
        onToggleFavorite={onFav}
      />
    );

    expect(screen.getByText(/What is Newton's Second Law\?/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Generated/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText(/Flip Card to Reveal Answer/i));
    expect(screen.getByText("F = m * a")).toBeInTheDocument();
    expect(screen.getByText(/Force equals mass times acceleration/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Save favorite/i }));
    expect(onFav).toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: /Good \(3d\+\)/i }));
    expect(onReview).toHaveBeenCalledWith("good");
  });

  it("renders DashboardGamificationStrip widgets from live backend summary", async () => {
    const mockSummary: GamificationSummaryResponse = {
      total_points: 145,
      points_today: 30,
      points_this_week: 95,
      points_this_month: 145,
      unlocked_achievements_count: 3,
      total_achievements_count: 18,
      flashcards_due_count: 4,
      pending_recommendations_count: 2,
      daily_challenge_completed_today: true,
      streak: {
        current_streak: 5,
        longest_streak: 7,
        total_active_days: 12,
        last_activity_date: "2026-12-08",
        timezone: "Asia/Karachi",
        active_days_this_week: 5,
        weekly_calendar: [
          { date: "2026-12-02", day_label: "Wed", events_count: 1, is_active: true },
          { date: "2026-12-08", day_label: "Tue", events_count: 2, is_active: true },
        ],
      },
      recent_achievements: [
        {
          id: "ach-1",
          code: "streak_3",
          name: "3-Day Streak",
          description: "Learn 3 consecutive days.",
          icon: "flame",
          category: "consistency",
          criteria_type: "streak_days",
          criteria_config: { threshold: 3 },
          points_reward: 25,
          is_active: true,
          unlocked: true,
          unlocked_at: "2026-12-08T10:00:00Z",
          points_awarded: 25,
        },
      ],
      recent_transactions: [],
    };

    vi.spyOn(gamificationApi, "getSummary").mockResolvedValue(mockSummary);

    render(<DashboardGamificationStrip />);

    await waitFor(() => {
      expect(screen.getByText("145")).toBeInTheDocument();
      expect(screen.getByText("5d")).toBeInTheDocument();
      expect(screen.getByText("Completed Today")).toBeInTheDocument();
      expect(screen.getByText("3-Day Streak")).toBeInTheDocument();
    });
  });
});
