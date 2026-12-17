import type {
  AchievementItem,
  DailyChallengeSummary,
  FlashcardDeckDetail,
  FlashcardDeckSummary,
  FlashcardItem,
  FlashcardProgressSummary,
  FlashcardRating,
  FlashcardReviewResponse,
  FunActivityAttemptActive,
  FunActivitySubmitResult,
  FunActivitySummaryItem,
  GamificationSummaryResponse,
  LeaderboardPreferenceItem,
  LeaderboardResponse,
  StudentRecommendationCard,
} from "@smartstudy/shared-types";

import { mobileApiClient } from "@/lib/api-client";

export const mobileGamificationApi = {
  getSummary: async (): Promise<GamificationSummaryResponse> => {
    const { data } = await mobileApiClient.get<GamificationSummaryResponse>(
      "/gamification/summary"
    );
    return data;
  },
  getAchievements: async (): Promise<AchievementItem[]> => {
    const { data } = await mobileApiClient.get<AchievementItem[]>("/gamification/achievements");
    return data;
  },
  getDailyChallenge: async (): Promise<DailyChallengeSummary> => {
    const { data } = await mobileApiClient.get<DailyChallengeSummary>(
      "/activities/daily-challenge"
    );
    return data;
  },
  listActivities: async (): Promise<FunActivitySummaryItem[]> => {
    const { data } = await mobileApiClient.get<FunActivitySummaryItem[]>("/activities");
    return data;
  },
  startDailyChallenge: async (): Promise<FunActivityAttemptActive> => {
    const { data } = await mobileApiClient.post<FunActivityAttemptActive>(
      "/activities/daily-challenge/start"
    );
    return data;
  },
  startQuickChallenge: async (subjectId?: string): Promise<FunActivityAttemptActive> => {
    const { data } = await mobileApiClient.post<FunActivityAttemptActive>(
      "/activities/quick-challenge/start",
      { subject_id: subjectId || null, question_count: 5 }
    );
    return data;
  },
  startActivity: async (activityId: string): Promise<FunActivityAttemptActive> => {
    const { data } = await mobileApiClient.post<FunActivityAttemptActive>(
      `/activities/${activityId}/start`
    );
    return data;
  },
  submitActivity: async (
    activityOrAttemptId: string,
    payload: {
      attempt_id?: string | null;
      answers: Array<{ item_id: string; answer: string | Record<string, string> | null }>;
    }
  ): Promise<FunActivitySubmitResult> => {
    const { data } = await mobileApiClient.post<FunActivitySubmitResult>(
      `/activities/${activityOrAttemptId}/submit`,
      payload
    );
    return data;
  },
  listFlashcardDecks: async (): Promise<FlashcardDeckSummary[]> => {
    const { data } = await mobileApiClient.get<FlashcardDeckSummary[]>("/flashcards/decks");
    return data;
  },
  getFlashcardDeck: async (deckId: string): Promise<FlashcardDeckDetail> => {
    const { data } = await mobileApiClient.get<FlashcardDeckDetail>(
      `/flashcards/decks/${deckId}`
    );
    return data;
  },
  listDueFlashcards: async (): Promise<FlashcardItem[]> => {
    const { data } = await mobileApiClient.get<FlashcardItem[]>("/flashcards/due");
    return data;
  },
  getFlashcardProgress: async (): Promise<FlashcardProgressSummary> => {
    const { data } = await mobileApiClient.get<FlashcardProgressSummary>("/flashcards/progress");
    return data;
  },
  reviewFlashcard: async (
    flashcardId: string,
    rating: FlashcardRating
  ): Promise<FlashcardReviewResponse> => {
    const { data } = await mobileApiClient.post<FlashcardReviewResponse>(
      `/flashcards/${flashcardId}/review`,
      { rating }
    );
    return data;
  },
  toggleFavorite: async (flashcardId: string, isFavorite: boolean): Promise<FlashcardItem> => {
    const { data } = await mobileApiClient.post<FlashcardItem>(
      `/flashcards/${flashcardId}/favorite`,
      { is_favorite: isFavorite }
    );
    return data;
  },
  getLeaderboard: async (
    period: "weekly" | "monthly" | "all-time"
  ): Promise<LeaderboardResponse> => {
    const { data } = await mobileApiClient.get<LeaderboardResponse>(`/leaderboards/${period}`);
    return data;
  },
  updateLeaderboardPreference: async (payload: {
    display_name?: string | null;
    is_visible: boolean;
  }): Promise<LeaderboardPreferenceItem> => {
    const { data } = await mobileApiClient.put<LeaderboardPreferenceItem>(
      "/leaderboards/preferences",
      payload
    );
    return data;
  },
  listRecommendations: async (): Promise<StudentRecommendationCard[]> => {
    const { data } = await mobileApiClient.get<StudentRecommendationCard[]>("/recommendations");
    return data;
  },
  completeRecommendation: async (recId: string): Promise<StudentRecommendationCard> => {
    const { data } = await mobileApiClient.post<StudentRecommendationCard>(
      `/recommendations/${recId}/complete`
    );
    return data;
  },
  dismissRecommendation: async (recId: string): Promise<StudentRecommendationCard> => {
    const { data } = await mobileApiClient.post<StudentRecommendationCard>(
      `/recommendations/${recId}/dismiss`
    );
    return data;
  },
  addRecommendationToPlan: async (
    recId: string
  ): Promise<{ created: boolean; message: string }> => {
    const { data } = await mobileApiClient.post<{ created: boolean; message: string }>(
      `/recommendations/${recId}/add-to-study-plan`
    );
    return data;
  },
};
