import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import MobileFlashcardsScreen from "../../app/flashcards";
import MobileLeaderboardScreen from "../../app/leaderboard";
import { mobileGamificationApi } from "@/lib/gamification-api";

const mockPush = jest.fn();
const mockBack = jest.fn();

jest.mock("expo-router", () => ({
  useRouter: () => ({ push: mockPush, back: mockBack, replace: jest.fn() }),
}));

jest.mock("react-native-safe-area-context", () => {
  const ReactLib = require("react");
  const { View } = require("react-native");
  return {
    SafeAreaView: ({ children }: { children?: React.ReactNode }) =>
      ReactLib.createElement(View, null, children),
  };
});

describe("Phase 6 Mobile Flashcards & Privacy-Aware Leaderboard", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("opens due flashcards, flips card, and submits spaced repetition rating", async () => {
    jest.spyOn(mobileGamificationApi, "listFlashcardDecks").mockResolvedValue([
      {
        id: "deck-1",
        title: "Physics Unit 2 Kinematics",
        description: "Core formulas and definitions",
        class_id: "c9",
        class_name: "Class 9",
        subject_id: "sub-phy",
        subject_name: "Physics",
        chapter_id: null,
        chapter_title: null,
        topic_id: null,
        topic_name: null,
        visibility: "shared",
        source_type: "admin_created",
        status: "published",
        total_cards: 1,
        due_cards: 1,
        mastered_cards: 0,
        created_at: "2026-12-08T10:00:00Z",
      },
    ]);
    jest.spyOn(mobileGamificationApi, "getFlashcardProgress").mockResolvedValue({
      total_cards_tracked: 1,
      due_now: 1,
      mastered_count: 0,
      learning_count: 1,
      favorites_count: 0,
      total_reviews: 0,
    });
    jest.spyOn(mobileGamificationApi, "listDueFlashcards").mockResolvedValue([
      {
        id: "fc-1",
        deck_id: "deck-1",
        question: "State the first equation of motion.",
        answer: "vf = vi + at",
        explanation: "Derived from acceleration a = (vf - vi) / t.",
        difficulty: "easy",
        source_reference: "Punjab Physics Class 9",
        source_book_id: null,
        source_page: 36,
        source_type: "admin_created",
        status: "published",
        review_count: 0,
        difficulty_rating: null,
        is_favorite: false,
        last_reviewed_at: null,
        next_review_at: null,
        mastery_status: "new",
        is_due: true,
      },
    ]);
    const reviewSpy = jest.spyOn(mobileGamificationApi, "reviewFlashcard").mockResolvedValue({
      flashcard_id: "fc-1",
      review_count: 1,
      difficulty_rating: "good",
      interval_days: 3,
      last_reviewed_at: "2026-12-08T12:00:00Z",
      next_review_at: "2026-12-11T12:00:00Z",
      mastery_status: "reviewing",
      points_awarded: 3,
      newly_unlocked_achievements: [],
    });

    const { getByText } = render(<MobileFlashcardsScreen />);

    await waitFor(() => {
      expect(getByText("Physics Unit 2 Kinematics")).toBeTruthy();
    });

    fireEvent.press(getByText("Review Due Flashcards"));

    await waitFor(() => {
      expect(getByText("State the first equation of motion.")).toBeTruthy();
    });

    fireEvent.press(getByText("State the first equation of motion."));

    await waitFor(() => {
      expect(getByText("vf = vi + at")).toBeTruthy();
    });

    fireEvent.press(getByText("Good"));

    await waitFor(() => {
      expect(reviewSpy).toHaveBeenCalledWith("fc-1", "good");
      expect(getByText(/Marked "good" \(\+3 pts\)/)).toBeTruthy();
    });
  });

  it("renders cohort leaderboard rankings without emails and saves privacy preference", async () => {
    jest.spyOn(mobileGamificationApi, "getLeaderboard").mockResolvedValue({
      period: "weekly",
      board_name: "BISE Lahore",
      class_name: "Class 9",
      session_name: "2025-2026",
      leaderboard_enabled: true,
      total_participants: 2,
      entries: [
        {
          rank: 1,
          student_id: "stu-1",
          display_name: "Ayesha",
          points: 185,
          achievements_count: 4,
          current_streak: 5,
          is_current_student: true,
        },
        {
          rank: 2,
          student_id: "stu-2",
          display_name: "Bilal",
          points: 140,
          achievements_count: 2,
          current_streak: 3,
          is_current_student: false,
        },
      ],
      current_student_entry: {
        rank: 1,
        student_id: "stu-1",
        display_name: "Ayesha",
        points: 185,
        achievements_count: 4,
        current_streak: 5,
        is_current_student: true,
      },
      current_student_preference: {
        display_name: "Ayesha",
        is_visible: true,
      },
      notice: null,
    });
    const updatePrefSpy = jest
      .spyOn(mobileGamificationApi, "updateLeaderboardPreference")
      .mockResolvedValue({
        display_name: "Ayesha_9B",
        is_visible: true,
      });

    const { getByText, getByPlaceholderText } = render(<MobileLeaderboardScreen />);

    await waitFor(() => {
      expect(getByText("BISE Lahore • Class 9")).toBeTruthy();
      expect(getByText("Ayesha (You)")).toBeTruthy();
      expect(getByText("Bilal")).toBeTruthy();
      expect(getByText("185 pts")).toBeTruthy();
    });

    fireEvent.changeText(
      getByPlaceholderText("Leave blank to use your first name"),
      "Ayesha_9B"
    );
    fireEvent.press(getByText("Save Privacy Settings"));

    await waitFor(() => {
      expect(updatePrefSpy).toHaveBeenCalledWith({
        display_name: "Ayesha_9B",
        is_visible: true,
      });
      expect(getByText("Privacy preferences saved.")).toBeTruthy();
    });
  });
});
