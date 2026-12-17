import type {
  AchievementCategory,
  AchievementCriteriaType,
  AchievementItem,
  AdminLeaderboardSettings,
  DailyChallengeSummary,
  FlashcardDeckDetail,
  FlashcardDeckSummary,
  FlashcardItem,
  FlashcardProgressSummary,
  FlashcardRating,
  FlashcardReviewResponse,
  FlashcardStatus,
  FlashcardVisibility,
  FunActivityAttemptActive,
  FunActivityHistoryItem,
  FunActivityStatus,
  FunActivitySubmitResult,
  FunActivitySummaryItem,
  FunActivityType,
  GamificationRuleItem,
  GamificationStreakSummary,
  GamificationSummaryResponse,
  LeaderboardPreferenceItem,
  LeaderboardResponse,
  PointsTransactionItem,
  StudentRecommendationCard,
} from "@smartstudy/shared-types";

import { apiClient } from "@/lib/api-client";

export interface AdminGamificationOverview {
  total_points_awarded: number;
  total_points_reversed: number;
  active_rules_count: number;
  active_achievements_count: number;
  total_unlocks: number;
  published_activities_count: number;
  published_flashcard_decks_count: number;
  pending_ai_decks_count: number;
  recent_transactions: PointsTransactionItem[];
}

export const gamificationApi = {
  // ---------------------------------------------------------------------------
  // Student Gamification, Streaks, Points & Achievements
  // ---------------------------------------------------------------------------
  getSummary: async (): Promise<GamificationSummaryResponse> => {
    const { data } = await apiClient.get<GamificationSummaryResponse>("/gamification/summary");
    return data;
  },
  getPointsHistory: async (limit = 50): Promise<PointsTransactionItem[]> => {
    const { data } = await apiClient.get<PointsTransactionItem[]>("/gamification/points-history", {
      params: { limit },
    });
    return data;
  },
  getAchievements: async (): Promise<AchievementItem[]> => {
    const { data } = await apiClient.get<AchievementItem[]>("/gamification/achievements");
    return data;
  },
  getStreak: async (): Promise<GamificationStreakSummary> => {
    const { data } = await apiClient.get<GamificationStreakSummary>("/gamification/streak");
    return data;
  },

  // ---------------------------------------------------------------------------
  // Fun Learning Activities & Daily Challenge
  // ---------------------------------------------------------------------------
  listActivities: async (params?: {
    subject_id?: string;
    activity_type?: FunActivityType;
    difficulty?: string;
  }): Promise<FunActivitySummaryItem[]> => {
    const { data } = await apiClient.get<FunActivitySummaryItem[]>("/activities", { params });
    return data;
  },
  getDailyChallenge: async (): Promise<DailyChallengeSummary> => {
    const { data } = await apiClient.get<DailyChallengeSummary>("/activities/daily-challenge");
    return data;
  },
  startDailyChallenge: async (): Promise<FunActivityAttemptActive> => {
    const { data } = await apiClient.post<FunActivityAttemptActive>(
      "/activities/daily-challenge/start"
    );
    return data;
  },
  startQuickChallenge: async (payload?: {
    subject_id?: string | null;
    difficulty?: "easy" | "medium" | "hard" | null;
    question_count?: number;
  }): Promise<FunActivityAttemptActive> => {
    const { data } = await apiClient.post<FunActivityAttemptActive>(
      "/activities/quick-challenge/start",
      payload ?? {}
    );
    return data;
  },
  startFunZoneActivity: async (payload: {
    mode:
      | "brain_blast"
      | "memory_match"
      | "word_explorer"
      | "science_explorer"
      | "math_puzzle"
      | "quick_quiz"
      | "picture_learning";
    subject_id?: string | null;
    difficulty?: "easy" | "medium" | "hard";
    language?: "english" | "urdu";
  }): Promise<FunActivityAttemptActive> => {
    const { data } = await apiClient.post<FunActivityAttemptActive>(
      "/activities/funzone/start",
      payload
    );
    return data;
  },
  startActivity: async (activityId: string): Promise<FunActivityAttemptActive> => {
    const { data } = await apiClient.post<FunActivityAttemptActive>(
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
    const { data } = await apiClient.post<FunActivitySubmitResult>(
      `/activities/${activityOrAttemptId}/submit`,
      payload
    );
    return data;
  },
  getActivityHistory: async (limit = 30): Promise<FunActivityHistoryItem[]> => {
    const { data } = await apiClient.get<FunActivityHistoryItem[]>("/activities/history", {
      params: { limit },
    });
    return data;
  },

  // ---------------------------------------------------------------------------
  // Interactive Flashcards & Spaced Repetition
  // ---------------------------------------------------------------------------
  listFlashcardDecks: async (params?: {
    subject_id?: string;
    chapter_id?: string;
    topic_id?: string;
  }): Promise<FlashcardDeckSummary[]> => {
    const { data } = await apiClient.get<FlashcardDeckSummary[]>("/flashcards/decks", { params });
    return data;
  },
  getFlashcardDeck: async (deckId: string): Promise<FlashcardDeckDetail> => {
    const { data } = await apiClient.get<FlashcardDeckDetail>(`/flashcards/decks/${deckId}`);
    return data;
  },
  createPersonalDeck: async (payload: {
    title: string;
    description?: string | null;
    subject_id: string;
    chapter_id?: string | null;
    cards: Array<{ question: string; answer: string; explanation?: string | null }>;
  }): Promise<FlashcardDeckDetail> => {
    const { data } = await apiClient.post<FlashcardDeckDetail>("/flashcards/decks", {
      ...payload,
      visibility: "personal",
      status: "published",
    });
    return data;
  },
  generateAiDeck: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    title?: string | null;
    card_count?: number;
    visibility?: FlashcardVisibility;
  }): Promise<FlashcardDeckDetail> => {
    const { data } = await apiClient.post<FlashcardDeckDetail>(
      "/flashcards/decks/generate-ai",
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  listDueFlashcards: async (limit = 30): Promise<FlashcardItem[]> => {
    const { data } = await apiClient.get<FlashcardItem[]>("/flashcards/due", {
      params: { limit },
    });
    return data;
  },
  getFlashcardProgress: async (): Promise<FlashcardProgressSummary> => {
    const { data } = await apiClient.get<FlashcardProgressSummary>("/flashcards/progress");
    return data;
  },
  reviewFlashcard: async (
    flashcardId: string,
    rating: FlashcardRating
  ): Promise<FlashcardReviewResponse> => {
    const { data } = await apiClient.post<FlashcardReviewResponse>(
      `/flashcards/${flashcardId}/review`,
      { rating }
    );
    return data;
  },
  toggleFavoriteFlashcard: async (
    flashcardId: string,
    isFavorite: boolean
  ): Promise<FlashcardItem> => {
    const { data } = await apiClient.post<FlashcardItem>(
      `/flashcards/${flashcardId}/favorite`,
      { is_favorite: isFavorite }
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Leaderboards & Preferences
  // ---------------------------------------------------------------------------
  getLeaderboard: async (
    period: "weekly" | "monthly" | "all-time"
  ): Promise<LeaderboardResponse> => {
    const { data } = await apiClient.get<LeaderboardResponse>(`/leaderboards/${period}`);
    return data;
  },
  updateLeaderboardPreference: async (payload: {
    display_name?: string | null;
    is_visible: boolean;
  }): Promise<LeaderboardPreferenceItem> => {
    const { data } = await apiClient.put<LeaderboardPreferenceItem>(
      "/leaderboards/preferences",
      payload
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Personalized Recommendations
  // ---------------------------------------------------------------------------
  listRecommendations: async (includeResolved = false): Promise<StudentRecommendationCard[]> => {
    const { data } = await apiClient.get<StudentRecommendationCard[]>("/recommendations", {
      params: { include_resolved: includeResolved },
    });
    return data;
  },
  completeRecommendation: async (recId: string): Promise<StudentRecommendationCard> => {
    const { data } = await apiClient.post<StudentRecommendationCard>(
      `/recommendations/${recId}/complete`
    );
    return data;
  },
  dismissRecommendation: async (recId: string): Promise<StudentRecommendationCard> => {
    const { data } = await apiClient.post<StudentRecommendationCard>(
      `/recommendations/${recId}/dismiss`
    );
    return data;
  },
  addRecommendationToPlan: async (
    recId: string
  ): Promise<{ created: boolean; task_title: string; scheduled_date: string; message: string }> => {
    const { data } = await apiClient.post(`/recommendations/${recId}/add-to-study-plan`);
    return data;
  },

  // ---------------------------------------------------------------------------
  // Admin Gamification Management
  // ---------------------------------------------------------------------------
  getAdminOverview: async (): Promise<AdminGamificationOverview> => {
    const { data } = await apiClient.get<AdminGamificationOverview>("/admin/gamification/overview");
    return data;
  },
  listAdminRules: async (): Promise<GamificationRuleItem[]> => {
    const { data } = await apiClient.get<GamificationRuleItem[]>("/admin/gamification/rules");
    return data;
  },
  createAdminRule: async (payload: {
    activity_type: string;
    title: string;
    description?: string | null;
    points: number;
    daily_limit?: number | null;
    is_active?: boolean;
  }): Promise<GamificationRuleItem> => {
    const { data } = await apiClient.post<GamificationRuleItem>(
      "/admin/gamification/rules",
      payload
    );
    return data;
  },
  updateAdminRule: async (
    ruleId: string,
    payload: {
      title?: string;
      points?: number;
      daily_limit?: number | null;
      clear_daily_limit?: boolean;
      is_active?: boolean;
    }
  ): Promise<GamificationRuleItem> => {
    const { data } = await apiClient.put<GamificationRuleItem>(
      `/admin/gamification/rules/${ruleId}`,
      payload
    );
    return data;
  },
  listAdminAchievements: async (): Promise<AchievementItem[]> => {
    const { data } = await apiClient.get<AchievementItem[]>("/admin/achievements");
    return data;
  },
  createAdminAchievement: async (payload: {
    code: string;
    name: string;
    description: string;
    icon?: string;
    category: AchievementCategory;
    criteria_type: AchievementCriteriaType;
    criteria_config: Record<string, number | string>;
    points_reward: number;
    is_active?: boolean;
  }): Promise<AchievementItem> => {
    const { data } = await apiClient.post<AchievementItem>("/admin/achievements", payload);
    return data;
  },
  updateAdminAchievement: async (
    achievementId: string,
    payload: {
      name?: string;
      description?: string;
      points_reward?: number;
      is_active?: boolean;
    }
  ): Promise<AchievementItem> => {
    const { data } = await apiClient.put<AchievementItem>(
      `/admin/achievements/${achievementId}`,
      payload
    );
    return data;
  },
  listAdminTransactions: async (limit = 100): Promise<PointsTransactionItem[]> => {
    const { data } = await apiClient.get<PointsTransactionItem[]>("/admin/points-transactions", {
      params: { limit },
    });
    return data;
  },
  reverseAdminTransaction: async (
    txId: string,
    reason: string
  ): Promise<PointsTransactionItem> => {
    const { data } = await apiClient.post<PointsTransactionItem>(
      `/admin/points-transactions/${txId}/reverse`,
      { reason }
    );
    return data;
  },
  listAdminActivities: async (): Promise<FunActivitySummaryItem[]> => {
    const { data } = await apiClient.get<FunActivitySummaryItem[]>("/admin/activities");
    return data;
  },
  createAdminActivity: async (payload: {
    title: string;
    description?: string | null;
    activity_type: FunActivityType;
    class_id?: string | null;
    subject_id: string;
    difficulty: "easy" | "medium" | "hard";
    estimated_minutes: number;
    status: FunActivityStatus;
    is_daily_challenge?: boolean;
    challenge_date?: string | null;
    items: Array<{
      prompt: string;
      item_type: "mcq" | "true_false" | "word" | "match_pair" | "formula";
      options?: string[];
      pairs?: Record<string, string> | null;
      correct_answer: string | Record<string, string>;
      explanation?: string | null;
    }>;
  }): Promise<FunActivitySummaryItem> => {
    const { data } = await apiClient.post<FunActivitySummaryItem>("/admin/activities", payload);
    return data;
  },
  updateAdminActivityStatus: async (
    activityId: string,
    status: FunActivityStatus
  ): Promise<FunActivitySummaryItem> => {
    const { data } = await apiClient.put<FunActivitySummaryItem>(
      `/admin/activities/${activityId}`,
      { status }
    );
    return data;
  },
  deleteAdminActivity: async (activityId: string): Promise<void> => {
    await apiClient.delete(`/admin/activities/${activityId}`);
  },
  listAdminFlashcardDecks: async (status?: FlashcardStatus): Promise<FlashcardDeckSummary[]> => {
    const { data } = await apiClient.get<FlashcardDeckSummary[]>("/admin/flashcards/decks", {
      params: status ? { status } : undefined,
    });
    return data;
  },
  createAdminFlashcardDeck: async (payload: {
    title: string;
    description?: string | null;
    class_id: string;
    subject_id: string;
    status: FlashcardStatus;
    cards: Array<{ question: string; answer: string; explanation?: string | null }>;
  }): Promise<FlashcardDeckDetail> => {
    const { data } = await apiClient.post<FlashcardDeckDetail>("/admin/flashcards/decks", payload);
    return data;
  },
  updateAdminFlashcardDeckStatus: async (
    deckId: string,
    status: FlashcardStatus
  ): Promise<FlashcardDeckSummary> => {
    const { data } = await apiClient.put<FlashcardDeckSummary>(
      `/admin/flashcards/decks/${deckId}`,
      { status }
    );
    return data;
  },
  getAdminLeaderboardSettings: async (): Promise<AdminLeaderboardSettings> => {
    const { data } = await apiClient.get<AdminLeaderboardSettings>("/admin/leaderboard-settings");
    return data;
  },
  updateAdminLeaderboardSettings: async (
    payload: AdminLeaderboardSettings
  ): Promise<AdminLeaderboardSettings> => {
    const { data } = await apiClient.put<AdminLeaderboardSettings>(
      "/admin/leaderboard-settings",
      payload
    );
    return data;
  },
};
