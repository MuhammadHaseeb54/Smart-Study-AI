import type {
  AdminKbResourceDetail,
  AdminKbResourceItem,
  AdminKbStatisticsResponse,
  AiConversationDetail,
  AiConversationSummary,
  AiFeedbackType,
  AiMessageFeedbackItem,
  AiSendMessageResponse,
  AiTutorContextResponse,
  AiTutorMode,
  DocumentProcessingStatus,
  PreferredLanguage,
} from "@smartstudy/shared-types";

import { apiClient } from "@/lib/api-client";

export const aiTutorApi = {
  getContext: async (): Promise<AiTutorContextResponse> => {
    const { data } = await apiClient.get<AiTutorContextResponse>("/ai-tutor/context");
    return data;
  },
  listConversations: async (): Promise<AiConversationSummary[]> => {
    const { data } = await apiClient.get<AiConversationSummary[]>("/ai-tutor/conversations");
    return data;
  },
  createConversation: async (payload?: {
    title?: string;
    subject_id?: string | null;
    chapter_id?: string | null;
    preferred_language?: PreferredLanguage;
  }): Promise<AiConversationDetail> => {
    const { data } = await apiClient.post<AiConversationDetail>(
      "/ai-tutor/conversations",
      payload ?? {}
    );
    return data;
  },
  getConversation: async (conversationId: string): Promise<AiConversationDetail> => {
    const { data } = await apiClient.get<AiConversationDetail>(
      `/ai-tutor/conversations/${conversationId}`
    );
    return data;
  },
  updateConversation: async (
    conversationId: string,
    payload: {
      title?: string;
      subject_id?: string | null;
      chapter_id?: string | null;
      clear_chapter?: boolean;
      preferred_language?: PreferredLanguage;
    }
  ): Promise<AiConversationDetail> => {
    const { data } = await apiClient.patch<AiConversationDetail>(
      `/ai-tutor/conversations/${conversationId}`,
      payload
    );
    return data;
  },
  deleteConversation: async (conversationId: string): Promise<void> => {
    await apiClient.delete(`/ai-tutor/conversations/${conversationId}`);
  },
  sendMessage: async (
    conversationId: string,
    payload: {
      content: string;
      tutor_mode?: AiTutorMode;
      language?: PreferredLanguage;
      subject_id?: string | null;
      chapter_id?: string | null;
    }
  ): Promise<AiSendMessageResponse> => {
    const { data } = await apiClient.post<AiSendMessageResponse>(
      `/ai-tutor/conversations/${conversationId}/messages`,
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  summarizeChapter: async (payload: {
    conversation_id?: string | null;
    subject_id?: string | null;
    chapter_id?: string | null;
    language?: PreferredLanguage;
    question?: string;
  }): Promise<AiSendMessageResponse> => {
    const { data } = await apiClient.post<AiSendMessageResponse>(
      "/ai-tutor/summarize",
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  submitFeedback: async (
    messageId: string,
    payload: { feedback_type: AiFeedbackType; optional_comment?: string }
  ): Promise<AiMessageFeedbackItem> => {
    const { data } = await apiClient.post<AiMessageFeedbackItem>(
      `/ai-tutor/messages/${messageId}/feedback`,
      payload
    );
    return data;
  },
};

export const adminKbApi = {
  getStatistics: async (): Promise<AdminKbStatisticsResponse> => {
    const { data } = await apiClient.get<AdminKbStatisticsResponse>(
      "/admin/ai-knowledge-base/statistics"
    );
    return data;
  },
  listResources: async (params?: {
    processing_status?: DocumentProcessingStatus;
    include_unpublished?: boolean;
  }): Promise<AdminKbResourceItem[]> => {
    const { data } = await apiClient.get<AdminKbResourceItem[]>(
      "/admin/ai-knowledge-base/resources",
      { params }
    );
    return data;
  },
  getResourceDetail: async (
    resourceId: string,
    resourceType?: string
  ): Promise<AdminKbResourceDetail> => {
    const { data } = await apiClient.get<AdminKbResourceDetail>(
      `/admin/ai-knowledge-base/resources/${resourceId}`,
      { params: resourceType ? { resource_type: resourceType } : undefined }
    );
    return data;
  },
  triggerIndex: async (resourceId: string, resourceType?: string): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>(
      `/admin/ai-knowledge-base/resources/${resourceId}/index`,
      undefined,
      { params: resourceType ? { resource_type: resourceType } : undefined }
    );
    return data;
  },
  triggerRetry: async (resourceId: string, resourceType?: string): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>(
      `/admin/ai-knowledge-base/resources/${resourceId}/retry`,
      undefined,
      { params: resourceType ? { resource_type: resourceType } : undefined }
    );
    return data;
  },
  triggerReprocess: async (
    resourceId: string,
    resourceType?: string
  ): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>(
      `/admin/ai-knowledge-base/resources/${resourceId}/reprocess`,
      undefined,
      { params: resourceType ? { resource_type: resourceType } : undefined }
    );
    return data;
  },
  toggleAiEnabled: async (
    resourceId: string,
    ai_enabled: boolean,
    resource_type?: string
  ): Promise<AdminKbResourceDetail> => {
    const { data } = await apiClient.patch<AdminKbResourceDetail>(
      `/admin/ai-knowledge-base/resources/${resourceId}/toggle`,
      { ai_enabled, resource_type }
    );
    return data;
  },
};
