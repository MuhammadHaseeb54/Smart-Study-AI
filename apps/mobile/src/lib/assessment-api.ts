import type {
  AssessmentHistoryItem,
  AssessmentPerformanceOverview,
  AssessmentRecommendationItem,
  DifficultyLevel,
  PastPaperAnalysisOverview,
  PreferredLanguage,
  QuestionType,
  QuizAttemptActiveResponse,
  QuizAttemptResultResponse,
  QuizSummaryItem,
  TopicAssessmentPerformance,
} from "@smartstudy/shared-types";

import { mobileApiClient } from "@/lib/api-client";

export const mobileAssessmentApi = {
  getPerformanceOverview: async (): Promise<AssessmentPerformanceOverview> => {
    const { data } = await mobileApiClient.get<AssessmentPerformanceOverview>(
      "/assessment/performance"
    );
    return data;
  },
  getTopicPerformance: async (
    subjectId?: string
  ): Promise<TopicAssessmentPerformance[]> => {
    const { data } = await mobileApiClient.get<TopicAssessmentPerformance[]>(
      "/assessment/topics",
      { params: subjectId ? { subject_id: subjectId } : undefined }
    );
    return data;
  },
  getHistory: async (limit = 25): Promise<AssessmentHistoryItem[]> => {
    const { data } = await mobileApiClient.get<AssessmentHistoryItem[]>(
      "/assessment/history",
      { params: { limit } }
    );
    return data;
  },
  getRecommendations: async (): Promise<AssessmentRecommendationItem[]> => {
    const { data } = await mobileApiClient.get<AssessmentRecommendationItem[]>(
      "/assessment/recommendations"
    );
    return data;
  },
  scheduleRevisionTask: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    topic_name?: string | null;
    task_type?: "revision" | "practice";
    estimated_duration_minutes?: number;
  }): Promise<{ created: boolean; message: string }> => {
    const { data } = await mobileApiClient.post<{ created: boolean; message: string }>(
      "/assessment/recommendations/schedule-task",
      payload
    );
    return data;
  },
  listQuizzes: async (): Promise<QuizSummaryItem[]> => {
    const { data } = await mobileApiClient.get<QuizSummaryItem[]>("/quizzes");
    return data;
  },
  listMockTests: async (): Promise<QuizSummaryItem[]> => {
    const { data } = await mobileApiClient.get<QuizSummaryItem[]>("/mock-tests");
    return data;
  },
  getPastPaperOverview: async (params?: {
    subject_id?: string;
  }): Promise<PastPaperAnalysisOverview> => {
    const { data } = await mobileApiClient.get<PastPaperAnalysisOverview>(
      "/past-paper-analysis/overview",
      { params }
    );
    return data;
  },
  startPractice: async (payload: {
    subject_id: string;
    quiz_id?: string | null;
    mode?:
      | "subject"
      | "chapter"
      | "topic"
      | "random"
      | "difficult"
      | "previously_incorrect"
      | "past_paper_mcq"
      | "subjective_practice";
    question_count?: number;
    is_timed?: boolean;
    duration_minutes?: number | null;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await mobileApiClient.post<QuizAttemptActiveResponse>(
      "/practice/start",
      payload
    );
    return data;
  },
  generateAiPractice: async (payload: {
    subject_id: string;
    question_type?: QuestionType;
    difficulty?: DifficultyLevel;
    language?: PreferredLanguage;
    question_count?: number;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await mobileApiClient.post<QuizAttemptActiveResponse>(
      "/practice/generate",
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  startMockTest: async (payload: {
    quiz_id?: string | null;
    subject_id?: string | null;
    mcq_count?: number;
    short_count?: number;
    long_count?: number;
    duration_minutes?: number;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await mobileApiClient.post<QuizAttemptActiveResponse>(
      "/mock-tests/start",
      payload
    );
    return data;
  },
  getAttempt: async (
    attemptId: string,
    isMock: boolean
  ): Promise<QuizAttemptActiveResponse> => {
    const base = isMock ? "/mock-tests" : "/practice";
    const { data } = await mobileApiClient.get<QuizAttemptActiveResponse>(
      `${base}/${attemptId}`
    );
    return data;
  },
  saveAnswer: async (
    attemptId: string,
    isMock: boolean,
    payload: {
      question_id: string;
      selected_option_id?: string | null;
      answer_text?: string | null;
      is_marked_for_review?: boolean;
    }
  ): Promise<{ saved: boolean; remaining_seconds: number | null }> => {
    const base = isMock ? "/mock-tests" : "/practice";
    const { data } = await mobileApiClient.post(`${base}/${attemptId}/answers`, payload);
    return data;
  },
  submitAttempt: async (
    attemptId: string,
    isMock: boolean
  ): Promise<QuizAttemptResultResponse> => {
    const base = isMock ? "/mock-tests" : "/practice";
    const { data } = await mobileApiClient.post<QuizAttemptResultResponse>(
      `${base}/${attemptId}/submit`,
      { request_indicative_ai_feedback: true }
    );
    return data;
  },
  getResult: async (
    attemptId: string,
    isMock: boolean
  ): Promise<QuizAttemptResultResponse> => {
    const base = isMock ? "/mock-tests" : "/practice";
    const { data } = await mobileApiClient.get<QuizAttemptResultResponse>(
      `${base}/${attemptId}/result`
    );
    return data;
  },
};
