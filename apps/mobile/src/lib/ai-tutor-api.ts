import type {
  AiConversationDetail,
  AiConversationSummary,
  AiFeedbackType,
  AiMessageFeedbackItem,
  AiSendMessageResponse,
  AiTutorContextResponse,
  AiTutorMode,
  PreferredLanguage,
} from "@smartstudy/shared-types";

import { mobileApiClient } from "@/lib/api-client";

export const mobileAiTutorApi = {
  getContext: async (): Promise<AiTutorContextResponse> => {
    const { data } = await mobileApiClient.get<AiTutorContextResponse>("/ai-tutor/context");
    return data;
  },
  listConversations: async (): Promise<AiConversationSummary[]> => {
    const { data } = await mobileApiClient.get<AiConversationSummary[]>("/ai-tutor/conversations");
    return data;
  },
  createConversation: async (payload?: {
    title?: string;
    subject_id?: string | null;
    chapter_id?: string | null;
    preferred_language?: PreferredLanguage;
  }): Promise<AiConversationDetail> => {
    const { data } = await mobileApiClient.post<AiConversationDetail>(
      "/ai-tutor/conversations",
      payload ?? {}
    );
    return data;
  },
  getConversation: async (conversationId: string): Promise<AiConversationDetail> => {
    const { data } = await mobileApiClient.get<AiConversationDetail>(
      `/ai-tutor/conversations/${conversationId}`
    );
    return data;
  },
  deleteConversation: async (conversationId: string): Promise<void> => {
    await mobileApiClient.delete(`/ai-tutor/conversations/${conversationId}`);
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
    const { data } = await mobileApiClient.post<AiSendMessageResponse>(
      `/ai-tutor/conversations/${conversationId}/messages`,
      payload,
      { timeout: 45000 }
    );
    return data;
  },
  submitFeedback: async (
    messageId: string,
    payload: { feedback_type: AiFeedbackType; optional_comment?: string }
  ): Promise<AiMessageFeedbackItem> => {
    const { data } = await mobileApiClient.post<AiMessageFeedbackItem>(
      `/ai-tutor/messages/${messageId}/feedback`,
      payload
    );
    return data;
  },
};
