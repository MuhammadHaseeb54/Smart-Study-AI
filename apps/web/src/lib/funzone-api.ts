import { apiClient } from "@/lib/api-client";

export type FunZoneCategory =
  | "brain_games"
  | "subject_challenges"
  | "study_games"
  | "adventure_zone"
  | "science_zone";

export type FunZoneSlug =
  | "memory_match"
  | "puzzle_master"
  | "word_hunt"
  | "math_sprint"
  | "label_diagram"
  | "flashcard_arena"
  | "treasure_hunt"
  | "science_lab";

export type FunZoneInterfaceLanguage = "english" | "urdu" | "roman_urdu";
export type FunZoneDifficulty = "easy" | "medium" | "hard";
export type FunZoneSessionStatus = "in_progress" | "paused" | "completed" | "abandoned";

export interface FunZoneActivityCard {
  id: string;
  slug: FunZoneSlug;
  category: FunZoneCategory;
  title_en: string;
  title_ur: string;
  description_en: string;
  description_ur: string;
  instructions_en: string;
  instructions_ur: string;
  icon: string;
  accent_color: string;
  default_difficulty: string;
  estimated_minutes: number;
  supports_timer: boolean;
  supports_textbook_scope: boolean;
  supported_languages: string[];
  completed_count: number;
  best_accuracy: number | null;
  best_stars: number;
  in_progress_session_id: string | null;
}

export interface FunZoneContinueItem {
  session_id: string;
  activity_slug: FunZoneSlug;
  title: string;
  status: FunZoneSessionStatus;
  current_stage: number;
  total_stages: number;
  score: number;
  max_score: number;
  content_language: string;
  started_at: string;
}

export interface FunZoneRecommendationItem {
  id: string;
  activity_slug: FunZoneSlug;
  title_en: string;
  title_ur: string;
  reason_en: string;
  reason_ur: string;
  cta_en: string;
  cta_ur: string;
  priority: "high" | "medium" | "low";
  subject_id: string | null;
  content_pack_id: string | null;
  resume_session_id: string | null;
}

export interface FunZoneAchievementItem {
  code: string;
  name: string;
  description: string;
  icon: string;
  unlocked_at: string;
  points_awarded: number;
}

export interface FunZoneDailyFeatured {
  activity_slug: FunZoneSlug;
  title_en: string;
  title_ur: string;
  description_en: string;
  description_ur: string;
  content_pack_id: string | null;
  bonus_points: number;
  completed_today: boolean;
}

export interface FunZoneDashboardData {
  student_name: string;
  student_medium: "english" | "urdu";
  interface_language: FunZoneInterfaceLanguage;
  content_language: "english" | "urdu";
  total_points: number;
  total_stars: number;
  current_streak: number;
  longest_streak: number;
  activities_completed: number;
  average_accuracy: number;
  activities: FunZoneActivityCard[];
  continue_playing: FunZoneContinueItem[];
  recommended: FunZoneRecommendationItem[];
  daily_featured: FunZoneDailyFeatured;
  recent_achievements: FunZoneAchievementItem[];
}

export interface FunZonePackOption {
  id: string;
  code: string;
  title_en: string;
  title_ur: string;
  description_en: string | null;
  description_ur: string | null;
  difficulty: string;
  is_general_brain_game: boolean;
  subject_id: string | null;
  book_id: string | null;
  chapter_id: string | null;
  source_reference: string | null;
  source_page: number | null;
}

export interface FunZoneBookOption {
  id: string;
  title: string;
  subject_id: string;
  chapters: Array<{ id: string; chapter_number: number; title: string }>;
}

export interface FunZoneActivityDetail {
  activity: FunZoneActivityCard;
  student_medium: "english" | "urdu";
  interface_language: FunZoneInterfaceLanguage;
  content_language: "english" | "urdu";
  packs: FunZonePackOption[];
  books: FunZoneBookOption[];
  flashcard_decks: Array<{
    id: string;
    title: string;
    subject_id: string;
    subject_name: string;
    total_cards: number;
    due_cards: number;
    mastered_cards: number;
  }>;
  active_session_id: string | null;
}

export interface FunZoneSessionState {
  session_id: string;
  activity_slug: FunZoneSlug;
  title: string;
  status: FunZoneSessionStatus;
  student_medium: "english" | "urdu";
  interface_language: FunZoneInterfaceLanguage;
  content_language: "english" | "urdu";
  difficulty: FunZoneDifficulty;
  is_timed: boolean;
  time_limit_seconds: number | null;
  remaining_seconds: number | null;
  time_taken_seconds: number;
  score: number;
  max_score: number;
  accuracy: number;
  stars_earned: number;
  points_awarded: number;
  hints_used: number;
  max_hints: number;
  current_stage: number;
  total_stages: number;
  is_general_brain_game: boolean;
  source_reference: string | null;
  source_book_id: string | null;
  source_chapter_id: string | null;
  source_page: number | null;
  started_at: string;
  ended_at: string | null;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  game_state: Record<string, any>;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  progress_state: Record<string, any>;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  summary: Record<string, any> | null;
}

export interface FunZoneEventResponse {
  session_id: string;
  event_key: string;
  duplicate: boolean;
  is_correct: boolean | null;
  points_delta: number;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  feedback: Record<string, any>;
  session: FunZoneSessionState;
}

export interface FunZoneCompleteResponse {
  session: FunZoneSessionState;
  already_completed: boolean;
  newly_unlocked_achievements: string[];
  total_student_points: number;
  current_streak: number;
}

export interface FunZoneHistoryItem {
  session_id: string;
  activity_slug: FunZoneSlug;
  title: string;
  status: FunZoneSessionStatus;
  difficulty: string;
  content_language: string;
  score: number;
  max_score: number;
  accuracy: number;
  stars_earned: number;
  points_awarded: number;
  time_taken_seconds: number;
  started_at: string;
  ended_at: string | null;
}

export interface FunZoneHistoryPage {
  items: FunZoneHistoryItem[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface AdminFunZonePack {
  id: string;
  activity_slug: string;
  code: string;
  title_en: string;
  title_ur: string;
  description_en: string | null;
  description_ur: string | null;
  difficulty: FunZoneDifficulty;
  is_general_brain_game: boolean;
  board_id: string | null;
  class_id: string | null;
  subject_id: string | null;
  book_id: string | null;
  chapter_id: string | null;
  source_reference: string | null;
  source_page: number | null;
  asset_url: string | null;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  content: Record<string, any>;
  verification_status: "draft" | "pending_review" | "verified" | "archived";
  is_published: boolean;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminFunZoneAnalytics {
  total_packs: number;
  verified_published_packs: number;
  total_sessions: number;
  completed_sessions: number;
  average_accuracy: number;
  activity_breakdown: Array<{
    slug: string;
    title_en: string;
    sessions: number;
    completed: number;
    avg_accuracy: number;
  }>;
}

export const funzoneApi = {
  async getDashboard(interfaceLanguage?: FunZoneInterfaceLanguage): Promise<FunZoneDashboardData> {
    const res = await apiClient.get<FunZoneDashboardData>("/funzone/dashboard", {
      params: interfaceLanguage ? { interface_language: interfaceLanguage } : undefined,
    });
    return res.data;
  },

  async getActivityDetail(
    slug: FunZoneSlug,
    interfaceLanguage?: FunZoneInterfaceLanguage
  ): Promise<FunZoneActivityDetail> {
    const res = await apiClient.get<FunZoneActivityDetail>(`/funzone/activities/${slug}`, {
      params: interfaceLanguage ? { interface_language: interfaceLanguage } : undefined,
    });
    return res.data;
  },

  async createSession(payload: {
    activity_slug: FunZoneSlug;
    content_pack_id?: string | null;
    subject_id?: string | null;
    book_id?: string | null;
    chapter_id?: string | null;
    deck_id?: string | null;
    difficulty?: FunZoneDifficulty;
    interface_language?: FunZoneInterfaceLanguage;
    content_language?: "english" | "urdu" | null;
    is_timed?: boolean;
    time_limit_seconds?: number | null;
    question_count?: number;
    review_difficult_only?: boolean;
  }): Promise<FunZoneSessionState> {
    const res = await apiClient.post<FunZoneSessionState>("/funzone/sessions", payload);
    return res.data;
  },

  async getSession(sessionId: string): Promise<FunZoneSessionState> {
    const res = await apiClient.get<FunZoneSessionState>(`/funzone/sessions/${sessionId}`);
    return res.data;
  },

  async submitEvent(
    sessionId: string,
    payload: {
      event_key: string;
      event_type:
        | "answer"
        | "card_match"
        | "word_found"
        | "diagram_label"
        | "diagram_check"
        | "flashcard_review"
        | "flashcard_favorite"
        | "checkpoint"
        | "simulation_step"
        | "hint"
        | "pause"
        | "resume";
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      payload?: Record<string, any>;
    }
  ): Promise<FunZoneEventResponse> {
    const res = await apiClient.post<FunZoneEventResponse>(
      `/funzone/sessions/${sessionId}/event`,
      {
        event_key: payload.event_key,
        event_type: payload.event_type,
        payload: payload.payload ?? {},
      }
    );
    return res.data;
  },

  async completeSession(
    sessionId: string,
    timeTakenSeconds?: number
  ): Promise<FunZoneCompleteResponse> {
    const res = await apiClient.post<FunZoneCompleteResponse>(
      `/funzone/sessions/${sessionId}/complete`,
      timeTakenSeconds !== undefined ? { time_taken_seconds: timeTakenSeconds } : {}
    );
    return res.data;
  },

  async getHistory(params?: {
    activity_slug?: string;
    page?: number;
    page_size?: number;
  }): Promise<FunZoneHistoryPage> {
    const res = await apiClient.get<FunZoneHistoryPage>("/funzone/history", { params });
    return res.data;
  },

  // Admin FunZone CMS
  async listAdminPacks(params?: {
    activity_slug?: string;
    verification_status?: string;
  }): Promise<AdminFunZonePack[]> {
    const res = await apiClient.get<AdminFunZonePack[]>("/funzone/admin/packs", { params });
    return res.data;
  },

  async createAdminPack(payload: {
    activity_slug: string;
    code: string;
    title_en: string;
    title_ur: string;
    description_en?: string;
    description_ur?: string;
    difficulty: FunZoneDifficulty;
    is_general_brain_game: boolean;
    subject_id?: string | null;
    book_id?: string | null;
    chapter_id?: string | null;
    source_reference?: string | null;
    source_page?: number | null;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    content: Record<string, any>;
    verification_status?: "draft" | "pending_review" | "verified" | "archived";
    is_published?: boolean;
  }): Promise<AdminFunZonePack> {
    const res = await apiClient.post<AdminFunZonePack>("/funzone/admin/packs", payload);
    return res.data;
  },

  async updateAdminPack(
    packId: string,
    payload: Partial<{
      title_en: string;
      title_ur: string;
      difficulty: FunZoneDifficulty;
      source_reference: string;
      verification_status: "draft" | "pending_review" | "verified" | "archived";
      is_published: boolean;
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      content: Record<string, any>;
    }>
  ): Promise<AdminFunZonePack> {
    const res = await apiClient.patch<AdminFunZonePack>(`/funzone/admin/packs/${packId}`, payload);
    return res.data;
  },

  async deleteAdminPack(packId: string): Promise<void> {
    await apiClient.delete(`/funzone/admin/packs/${packId}`);
  },

  async getAdminAnalytics(): Promise<AdminFunZoneAnalytics> {
    const res = await apiClient.get<AdminFunZoneAnalytics>("/funzone/admin/analytics");
    return res.data;
  },
};
