import type {
  ChapterProgressItem,
  ChapterProgressStatus,
  DailyGoalItem,
  PersonalizedDashboardResponse,
  StreakSummary,
  StudentNotificationItem,
  StudyPlanItem,
  StudyPlanSummaryItem,
  StudyPlanTaskItem,
  StudyPreferences,
  StudyPreferencesUpdateRequest,
  StudySessionItem,
  StudyTaskStatus,
  StudyTaskType,
  StudyTimeAnalytics,
  SubjectAnalyticsResponse,
  SubjectProgressItem,
  TaskAnalytics,
} from "@smartstudy/shared-types";

import { apiClient } from "@/lib/api-client";

export const plannerApi = {
  // Preferences
  getPreferences: async (): Promise<StudyPreferences> => {
    const { data } = await apiClient.get<StudyPreferences>("/study-preferences");
    return data;
  },
  updatePreferences: async (
    payload: StudyPreferencesUpdateRequest
  ): Promise<StudyPreferences> => {
    const { data } = await apiClient.put<StudyPreferences>("/study-preferences", payload);
    return data;
  },

  // Study Plans
  generatePlan: async (payload?: {
    title?: string;
    start_date?: string;
    end_date?: string;
    days_count?: number;
    exam_date?: string | null;
    daily_target_minutes?: number;
    include_revisions?: boolean;
  }): Promise<StudyPlanItem> => {
    const { data } = await apiClient.post<StudyPlanItem>(
      "/study-plans/generate",
      payload ?? {}
    );
    return data;
  },
  getActivePlan: async (): Promise<StudyPlanItem | null> => {
    const { data } = await apiClient.get<StudyPlanItem | null>("/study-plans/active");
    return data;
  },
  listPlans: async (): Promise<StudyPlanSummaryItem[]> => {
    const { data } = await apiClient.get<StudyPlanSummaryItem[]>("/study-plans");
    return data;
  },
  getPlanById: async (planId: string): Promise<StudyPlanItem> => {
    const { data } = await apiClient.get<StudyPlanItem>(`/study-plans/${planId}`);
    return data;
  },
  pausePlan: async (planId: string): Promise<StudyPlanItem> => {
    const { data } = await apiClient.post<StudyPlanItem>(`/study-plans/${planId}/pause`);
    return data;
  },
  resumePlan: async (planId: string): Promise<StudyPlanItem> => {
    const { data } = await apiClient.post<StudyPlanItem>(`/study-plans/${planId}/resume`);
    return data;
  },
  regenerateDay: async (
    planId: string,
    target_date?: string
  ): Promise<StudyPlanItem> => {
    const { data } = await apiClient.post<StudyPlanItem>(
      `/study-plans/${planId}/regenerate-day`,
      target_date ? { target_date } : {}
    );
    return data;
  },

  // Tasks
  getTodayTasks: async (): Promise<StudyPlanTaskItem[]> => {
    const { data } = await apiClient.get<StudyPlanTaskItem[]>("/study-tasks/today");
    return data;
  },
  createTask: async (payload: {
    subject_id: string;
    chapter_id?: string | null;
    task_title: string;
    task_description?: string | null;
    task_type?: StudyTaskType;
    scheduled_date: string;
    start_time?: string | null;
    end_time?: string | null;
    estimated_duration_minutes?: number;
  }): Promise<StudyPlanTaskItem> => {
    const { data } = await apiClient.post<StudyPlanTaskItem>("/study-tasks", payload);
    return data;
  },
  deleteTask: async (taskId: string): Promise<void> => {
    await apiClient.delete(`/study-tasks/${taskId}`);
  },
  updateTask: async (
    taskId: string,
    payload: Partial<{
      task_title: string;
      task_description: string | null;
      scheduled_date: string;
      start_time: string;
      end_time: string;
      estimated_duration_minutes: number;
      status: StudyTaskStatus;
    }>
  ): Promise<StudyPlanTaskItem> => {
    const { data } = await apiClient.patch<StudyPlanTaskItem>(
      `/study-tasks/${taskId}`,
      payload
    );
    return data;
  },
  completeTask: async (
    taskId: string,
    payload?: { actual_duration_minutes?: number; notes?: string }
  ): Promise<StudyPlanTaskItem> => {
    const { data } = await apiClient.post<StudyPlanTaskItem>(
      `/study-tasks/${taskId}/complete`,
      payload ?? {}
    );
    return data;
  },
  skipTask: async (taskId: string): Promise<StudyPlanTaskItem> => {
    const { data } = await apiClient.post<StudyPlanTaskItem>(`/study-tasks/${taskId}/skip`);
    return data;
  },
  rescheduleTask: async (
    taskId: string,
    payload: {
      scheduled_date: string;
      start_time?: string;
      end_time?: string;
      estimated_duration_minutes?: number;
    }
  ): Promise<StudyPlanTaskItem> => {
    const { data } = await apiClient.post<StudyPlanTaskItem>(
      `/study-tasks/${taskId}/reschedule`,
      payload
    );
    return data;
  },

  // Study Sessions
  startSession: async (payload: {
    study_plan_task_id?: string | null;
    subject_id?: string | null;
    chapter_id?: string | null;
    notes?: string;
  }): Promise<StudySessionItem> => {
    const { data } = await apiClient.post<StudySessionItem>(
      "/study-sessions/start",
      payload
    );
    return data;
  },
  getActiveSession: async (): Promise<StudySessionItem | null> => {
    const { data } = await apiClient.get<StudySessionItem | null>("/study-sessions/active");
    return data;
  },
  pauseSession: async (sessionId: string): Promise<StudySessionItem> => {
    const { data } = await apiClient.post<StudySessionItem>(
      `/study-sessions/${sessionId}/pause`
    );
    return data;
  },
  resumeSession: async (sessionId: string): Promise<StudySessionItem> => {
    const { data } = await apiClient.post<StudySessionItem>(
      `/study-sessions/${sessionId}/resume`
    );
    return data;
  },
  finishSession: async (
    sessionId: string,
    payload?: { notes?: string; mark_task_completed?: boolean; interrupted?: boolean }
  ): Promise<StudySessionItem> => {
    const { data } = await apiClient.post<StudySessionItem>(
      `/study-sessions/${sessionId}/finish`,
      payload ?? {}
    );
    return data;
  },
  listSessions: async (limit = 50): Promise<StudySessionItem[]> => {
    const { data } = await apiClient.get<StudySessionItem[]>("/study-sessions", {
      params: { limit },
    });
    return data;
  },

  // Daily Goals
  getTodayGoal: async (): Promise<DailyGoalItem> => {
    const { data } = await apiClient.get<DailyGoalItem>("/daily-goals/today");
    return data;
  },
  updateTodayGoal: async (target_minutes: number): Promise<DailyGoalItem> => {
    const { data } = await apiClient.patch<DailyGoalItem>("/daily-goals/today", {
      target_minutes,
    });
    return data;
  },
  getGoalHistory: async (days = 30): Promise<DailyGoalItem[]> => {
    const { data } = await apiClient.get<DailyGoalItem[]>("/daily-goals/history", {
      params: { days },
    });
    return data;
  },

  // Progress
  getSubjectProgress: async (): Promise<SubjectProgressItem[]> => {
    const { data } = await apiClient.get<SubjectProgressItem[]>("/progress/subjects");
    return data;
  },
  getChapterProgress: async (subject_id?: string): Promise<ChapterProgressItem[]> => {
    const { data } = await apiClient.get<ChapterProgressItem[]>("/progress/chapters", {
      params: subject_id ? { subject_id } : undefined,
    });
    return data;
  },
  updateChapterProgress: async (
    chapterId: string,
    payload: {
      status?: ChapterProgressStatus;
      completion_percentage?: number;
      estimated_minutes_override?: number;
      clear_estimated_override?: boolean;
    }
  ): Promise<ChapterProgressItem> => {
    const { data } = await apiClient.patch<ChapterProgressItem>(
      `/progress/chapters/${chapterId}`,
      payload
    );
    return data;
  },
  completeChapter: async (
    chapterId: string,
    schedule_revisions = true
  ): Promise<ChapterProgressItem> => {
    const { data } = await apiClient.post<ChapterProgressItem>(
      `/progress/chapters/${chapterId}/complete`,
      { schedule_revisions }
    );
    return data;
  },

  // Analytics & Dashboard
  getDashboard: async (): Promise<PersonalizedDashboardResponse> => {
    const { data } = await apiClient.get<PersonalizedDashboardResponse>(
      "/analytics/dashboard"
    );
    return data;
  },
  getStudyTimeAnalytics: async (): Promise<StudyTimeAnalytics> => {
    const { data } = await apiClient.get<StudyTimeAnalytics>("/analytics/study-time");
    return data;
  },
  getSubjectAnalytics: async (): Promise<SubjectAnalyticsResponse> => {
    const { data } = await apiClient.get<SubjectAnalyticsResponse>("/analytics/subjects");
    return data;
  },
  getTaskAnalytics: async (): Promise<TaskAnalytics> => {
    const { data } = await apiClient.get<TaskAnalytics>("/analytics/tasks");
    return data;
  },
  getStreaks: async (): Promise<StreakSummary> => {
    const { data } = await apiClient.get<StreakSummary>("/analytics/streaks");
    return data;
  },

  // Notifications
  listNotifications: async (unread_only = false): Promise<StudentNotificationItem[]> => {
    const { data } = await apiClient.get<StudentNotificationItem[]>("/notifications", {
      params: { unread_only },
    });
    return data;
  },
  markNotificationRead: async (notificationId: string): Promise<StudentNotificationItem> => {
    const { data } = await apiClient.post<StudentNotificationItem>(
      `/notifications/${notificationId}/read`
    );
    return data;
  },
  markAllNotificationsRead: async (): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>("/notifications/read-all");
    return data;
  },
};

export function formatClockTime(timeStr: string | null | undefined): string {
  if (!timeStr) return "Flexible";
  const [hourStr, minuteStr] = timeStr.split(":");
  const hour = Number.parseInt(hourStr ?? "0", 10);
  const minute = Number.parseInt(minuteStr ?? "0", 10);
  if (Number.isNaN(hour) || Number.isNaN(minute)) return timeStr;
  const period = hour >= 12 ? "PM" : "AM";
  const hour12 = hour % 12 === 0 ? 12 : hour % 12;
  return `${hour12}:${String(minute).padStart(2, "0")} ${period}`;
}

export function formatMinutesCompact(minutes: number): string {
  if (minutes <= 0) return "0m";
  const hrs = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (hrs === 0) return `${mins}m`;
  if (mins === 0) return `${hrs}h`;
  return `${hrs}h ${mins}m`;
}

export function formatSecondsTimer(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const hrs = Math.floor(safe / 3600);
  const mins = Math.floor((safe % 3600) / 60);
  const secs = safe % 60;
  if (hrs > 0) {
    return `${String(hrs).padStart(2, "0")}:${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}
