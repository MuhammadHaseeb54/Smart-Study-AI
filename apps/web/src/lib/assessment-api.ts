import type {
  AdminPastPaperAnalysisDashboard,
  AssessmentHistoryItem,
  AssessmentPerformanceOverview,
  AssessmentRecommendationItem,
  AttemptType,
  ChapterAssessmentPerformance,
  DifficultyLevel,
  PastPaperAnalysisOverview,
  PastPaperProcessingStatusResponse,
  PreferredLanguage,
  QuestionAdminItem,
  QuestionLanguage,
  QuestionSourceType,
  QuestionType,
  QuizAttemptActiveResponse,
  QuizAttemptResultResponse,
  QuizStatus,
  QuizSummaryItem,
  QuizType,
  SubjectAssessmentPerformance,
  TopicAssessmentPerformance,
  TopicFrequencyItem,
  TopicItem,
  VerificationStatus,
} from "@smartstudy/shared-types";

import { apiClient } from "@/lib/api-client";

export interface PaginatedAdminQuestions {
  items: QuestionAdminItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface QuestionOptionPayload {
  option_label: string;
  option_text: string;
  display_order: number;
  is_correct: boolean;
}

export interface ScheduleRevisionTaskResponse {
  created: boolean;
  task_id: string;
  task_title: string;
  scheduled_date: string;
  message: string;
}

export const assessmentApi = {
  // ---------------------------------------------------------------------------
  // Topics
  // ---------------------------------------------------------------------------
  listTopics: async (params?: {
    subject_id?: string;
    chapter_id?: string;
  }): Promise<TopicItem[]> => {
    const { data } = await apiClient.get<TopicItem[]>("/topics", { params });
    return data;
  },
  listSubjectTopics: async (
    subjectId: string,
    chapterId?: string
  ): Promise<TopicItem[]> => {
    const { data } = await apiClient.get<TopicItem[]>(
      `/subjects/${subjectId}/topics`,
      { params: chapterId ? { chapter_id: chapterId } : undefined }
    );
    return data;
  },
  createTopic: async (payload: {
    subject_id: string;
    chapter_id: string;
    topic_name: string;
    description?: string | null;
    display_order?: number;
  }): Promise<TopicItem> => {
    const { data } = await apiClient.post<TopicItem>("/admin/topics", payload);
    return data;
  },
  deleteTopic: async (topicId: string): Promise<void> => {
    await apiClient.delete(`/admin/topics/${topicId}`);
  },

  // ---------------------------------------------------------------------------
  // Admin Past Paper Intelligence
  // ---------------------------------------------------------------------------
  getAdminPastPaperDashboard: async (params?: {
    board_id?: string;
    class_id?: string;
    subject_id?: string;
  }): Promise<AdminPastPaperAnalysisDashboard> => {
    const { data } = await apiClient.get<AdminPastPaperAnalysisDashboard>(
      "/admin/past-papers/analysis-dashboard",
      { params }
    );
    return data;
  },
  processPastPaper: async (
    paperId: string
  ): Promise<PastPaperProcessingStatusResponse> => {
    const { data } = await apiClient.post<PastPaperProcessingStatusResponse>(
      `/admin/past-papers/${paperId}/process`
    );
    return data;
  },
  retryPastPaperProcessing: async (
    paperId: string
  ): Promise<PastPaperProcessingStatusResponse> => {
    const { data } = await apiClient.post<PastPaperProcessingStatusResponse>(
      `/admin/past-papers/${paperId}/retry-processing`
    );
    return data;
  },
  getPastPaperExtractedQuestions: async (
    paperId: string
  ): Promise<QuestionAdminItem[]> => {
    const { data } = await apiClient.get<QuestionAdminItem[]>(
      `/admin/past-papers/${paperId}/extracted-questions`
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Admin Question Bank
  // ---------------------------------------------------------------------------
  listAdminQuestions: async (params?: {
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    chapter_id?: string;
    topic_id?: string;
    question_type?: QuestionType;
    difficulty_level?: DifficultyLevel;
    verification_status?: VerificationStatus;
    source_type?: QuestionSourceType;
    source_paper_id?: string;
    source_year?: number;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedAdminQuestions> => {
    const { data } = await apiClient.get<PaginatedAdminQuestions>("/admin/questions", {
      params,
    });
    return data;
  },
  createQuestion: async (payload: {
    board_id: string;
    class_id: string;
    subject_id: string;
    chapter_id?: string | null;
    topic_id?: string | null;
    question_text: string;
    question_type: QuestionType;
    difficulty_level: DifficultyLevel;
    marks?: number | null;
    language: QuestionLanguage;
    explanation?: string | null;
    correct_answer?: string | null;
    source_type: QuestionSourceType;
    source_paper_id?: string | null;
    source_year?: number | null;
    verification_status?: VerificationStatus;
    options?: QuestionOptionPayload[];
  }): Promise<QuestionAdminItem> => {
    const { data } = await apiClient.post<QuestionAdminItem>("/admin/questions", payload);
    return data;
  },
  updateQuestion: async (
    questionId: string,
    payload: {
      chapter_id?: string | null;
      topic_id?: string | null;
      question_text?: string;
      question_type?: QuestionType;
      difficulty_level?: DifficultyLevel;
      marks?: number | null;
      explanation?: string | null;
      correct_answer?: string | null;
      options?: QuestionOptionPayload[];
    }
  ): Promise<QuestionAdminItem> => {
    const { data } = await apiClient.patch<QuestionAdminItem>(
      `/admin/questions/${questionId}`,
      payload
    );
    return data;
  },
  verifyQuestion: async (
    questionId: string,
    payload?: {
      chapter_id?: string | null;
      topic_id?: string | null;
      accept_suggested_mapping?: boolean;
      marks?: number | null;
      explanation?: string | null;
      correct_answer?: string | null;
    }
  ): Promise<QuestionAdminItem> => {
    const { data } = await apiClient.post<QuestionAdminItem>(
      `/admin/questions/${questionId}/verify`,
      payload ?? {}
    );
    return data;
  },
  rejectQuestion: async (questionId: string): Promise<QuestionAdminItem> => {
    const { data } = await apiClient.post<QuestionAdminItem>(
      `/admin/questions/${questionId}/reject`
    );
    return data;
  },
  archiveQuestion: async (questionId: string): Promise<QuestionAdminItem> => {
    const { data } = await apiClient.post<QuestionAdminItem>(
      `/admin/questions/${questionId}/archive`
    );
    return data;
  },
  deleteQuestion: async (questionId: string): Promise<void> => {
    await apiClient.delete(`/admin/questions/${questionId}`);
  },

  // ---------------------------------------------------------------------------
  // Admin Quizzes
  // ---------------------------------------------------------------------------
  listAdminQuizzes: async (params?: {
    subject_id?: string;
    quiz_type?: QuizType;
    status?: QuizStatus;
  }): Promise<QuizSummaryItem[]> => {
    const { data } = await apiClient.get<QuizSummaryItem[]>("/admin/quizzes", { params });
    return data;
  },
  createQuiz: async (payload: {
    title: string;
    description?: string | null;
    board_id: string;
    class_id: string;
    subject_id: string;
    chapter_id?: string | null;
    topic_id?: string | null;
    quiz_type: QuizType;
    difficulty?: string;
    duration_minutes?: number | null;
    is_timed: boolean;
    questions: Array<{
      question_id: string;
      section_label?: string | null;
      display_order: number;
      marks?: number | null;
    }>;
  }): Promise<QuizSummaryItem> => {
    const { data } = await apiClient.post<QuizSummaryItem>("/admin/quizzes", payload);
    return data;
  },
  publishQuiz: async (quizId: string): Promise<QuizSummaryItem> => {
    const { data } = await apiClient.post<QuizSummaryItem>(
      `/admin/quizzes/${quizId}/publish`
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Student Historical Past Paper Analysis
  // ---------------------------------------------------------------------------
  getPastPaperOverview: async (params?: {
    subject_id?: string;
    year_from?: number;
    year_to?: number;
    question_type?: QuestionType;
  }): Promise<PastPaperAnalysisOverview> => {
    const { data } = await apiClient.get<PastPaperAnalysisOverview>(
      "/past-paper-analysis/overview",
      { params }
    );
    return data;
  },
  getTopicFrequency: async (params?: {
    subject_id?: string;
    year_from?: number;
    year_to?: number;
  }): Promise<TopicFrequencyItem[]> => {
    const { data } = await apiClient.get<TopicFrequencyItem[]>(
      "/past-paper-analysis/topic-frequency",
      { params }
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Student Quizzes, Practice & Mock Tests
  // ---------------------------------------------------------------------------
  listQuizzes: async (params?: {
    subject_id?: string;
    chapter_id?: string;
    quiz_type?: QuizType;
  }): Promise<QuizSummaryItem[]> => {
    const { data } = await apiClient.get<QuizSummaryItem[]>("/quizzes", { params });
    return data;
  },
  listMockTests: async (subjectId?: string): Promise<QuizSummaryItem[]> => {
    const { data } = await apiClient.get<QuizSummaryItem[]>("/mock-tests", {
      params: subjectId ? { subject_id: subjectId } : undefined,
    });
    return data;
  },
  startPractice: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    topic_id?: string | null;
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
    difficulty?: DifficultyLevel | null;
    language?: PreferredLanguage | null;
    is_timed?: boolean;
    duration_minutes?: number | null;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await apiClient.post<QuizAttemptActiveResponse>(
      "/practice/start",
      payload
    );
    return data;
  },
  generateAiPractice: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    topic_id?: string | null;
    question_type?: QuestionType;
    difficulty?: DifficultyLevel;
    language?: PreferredLanguage;
    question_count?: number;
    is_timed?: boolean;
    duration_minutes?: number | null;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await apiClient.post<QuizAttemptActiveResponse>(
      "/practice/generate",
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  getPracticeAttempt: async (attemptId: string): Promise<QuizAttemptActiveResponse> => {
    const { data } = await apiClient.get<QuizAttemptActiveResponse>(
      `/practice/${attemptId}`
    );
    return data;
  },
  savePracticeAnswer: async (
    attemptId: string,
    payload: {
      question_id: string;
      selected_option_id?: string | null;
      answer_text?: string | null;
      is_marked_for_review?: boolean;
      time_spent_seconds?: number;
    }
  ): Promise<{ saved: boolean; remaining_seconds: number | null }> => {
    const { data } = await apiClient.post(`/practice/${attemptId}/answers`, payload);
    return data;
  },
  submitPracticeAttempt: async (
    attemptId: string,
    requestIndicativeAiFeedback = false
  ): Promise<QuizAttemptResultResponse> => {
    const { data } = await apiClient.post<QuizAttemptResultResponse>(
      `/practice/${attemptId}/submit`,
      { request_indicative_ai_feedback: requestIndicativeAiFeedback }
    );
    return data;
  },
  getPracticeResult: async (attemptId: string): Promise<QuizAttemptResultResponse> => {
    const { data } = await apiClient.get<QuizAttemptResultResponse>(
      `/practice/${attemptId}/result`
    );
    return data;
  },

  startMockTest: async (payload: {
    quiz_id?: string | null;
    subject_id?: string | null;
    title?: string | null;
    mcq_count?: number;
    short_count?: number;
    long_count?: number;
    language?: PreferredLanguage | null;
    duration_minutes?: number;
  }): Promise<QuizAttemptActiveResponse> => {
    const { data } = await apiClient.post<QuizAttemptActiveResponse>(
      "/mock-tests/start",
      payload
    );
    return data;
  },
  getMockTestAttempt: async (attemptId: string): Promise<QuizAttemptActiveResponse> => {
    const { data } = await apiClient.get<QuizAttemptActiveResponse>(
      `/mock-tests/${attemptId}`
    );
    return data;
  },
  saveMockTestAnswer: async (
    attemptId: string,
    payload: {
      question_id: string;
      selected_option_id?: string | null;
      answer_text?: string | null;
      is_marked_for_review?: boolean;
      time_spent_seconds?: number;
    }
  ): Promise<{ saved: boolean; remaining_seconds: number | null }> => {
    const { data } = await apiClient.post(`/mock-tests/${attemptId}/answers`, payload);
    return data;
  },
  submitMockTest: async (
    attemptId: string,
    requestIndicativeAiFeedback = true
  ): Promise<QuizAttemptResultResponse> => {
    const { data } = await apiClient.post<QuizAttemptResultResponse>(
      `/mock-tests/${attemptId}/submit`,
      { request_indicative_ai_feedback: requestIndicativeAiFeedback }
    );
    return data;
  },
  getMockTestResult: async (attemptId: string): Promise<QuizAttemptResultResponse> => {
    const { data } = await apiClient.get<QuizAttemptResultResponse>(
      `/mock-tests/${attemptId}/result`
    );
    return data;
  },

  // ---------------------------------------------------------------------------
  // Performance & Recommendations
  // ---------------------------------------------------------------------------
  getPerformanceOverview: async (): Promise<AssessmentPerformanceOverview> => {
    const { data } = await apiClient.get<AssessmentPerformanceOverview>(
      "/assessment/performance"
    );
    return data;
  },
  getSubjectPerformance: async (): Promise<SubjectAssessmentPerformance[]> => {
    const { data } = await apiClient.get<SubjectAssessmentPerformance[]>(
      "/assessment/subjects"
    );
    return data;
  },
  getChapterPerformance: async (
    subjectId?: string
  ): Promise<ChapterAssessmentPerformance[]> => {
    const { data } = await apiClient.get<ChapterAssessmentPerformance[]>(
      "/assessment/chapters",
      { params: subjectId ? { subject_id: subjectId } : undefined }
    );
    return data;
  },
  getTopicPerformance: async (
    subjectId?: string
  ): Promise<TopicAssessmentPerformance[]> => {
    const { data } = await apiClient.get<TopicAssessmentPerformance[]>(
      "/assessment/topics",
      { params: subjectId ? { subject_id: subjectId } : undefined }
    );
    return data;
  },
  getHistory: async (params?: {
    subject_id?: string;
    attempt_type?: AttemptType;
    limit?: number;
  }): Promise<AssessmentHistoryItem[]> => {
    const { data } = await apiClient.get<AssessmentHistoryItem[]>(
      "/assessment/history",
      { params }
    );
    return data;
  },
  getRecommendations: async (
    subjectId?: string
  ): Promise<AssessmentRecommendationItem[]> => {
    const { data } = await apiClient.get<AssessmentRecommendationItem[]>(
      "/assessment/recommendations",
      { params: subjectId ? { subject_id: subjectId } : undefined }
    );
    return data;
  },
  scheduleRevisionTask: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    topic_name?: string | null;
    task_type?: "revision" | "practice";
    estimated_duration_minutes?: number;
  }): Promise<ScheduleRevisionTaskResponse> => {
    const { data } = await apiClient.post<ScheduleRevisionTaskResponse>(
      "/assessment/recommendations/schedule-task",
      payload
    );
    return data;
  },
};
