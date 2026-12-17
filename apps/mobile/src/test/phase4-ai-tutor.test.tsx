import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import AiTutorTabScreen from "../../app/(tabs)/ai-tutor";
import { mobileAiTutorApi } from "@/lib/ai-tutor-api";
import { mobilePlannerApi } from "@/lib/planner-api";

const mockPush = jest.fn();

jest.mock("expo-router", () => {
  const ReactLib = require("react");
  return {
    useRouter: () => ({ push: mockPush, back: jest.fn(), replace: jest.fn() }),
    useFocusEffect: (cb: () => void) => {
      ReactLib.useEffect(() => {
        cb();
      }, [cb]);
    },
  };
});

jest.mock("react-native-safe-area-context", () => {
  const ReactLib = require("react");
  const { View } = require("react-native");
  return {
    SafeAreaView: ({ children }: { children?: React.ReactNode }) =>
      ReactLib.createElement(View, null, children),
  };
});

describe("Phase 4 Mobile AI Tutor", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("loads tutor context, sends Roman Urdu question, shows citations, and submits feedback", async () => {
    jest.spyOn(mobileAiTutorApi, "getContext").mockResolvedValue({
      student_name: "Haseeb Ahmad",
      first_name: "Haseeb",
      board: {
        id: "b1",
        name: "BISE Lahore",
        code: "BISE_LHR",
        authority_type: "BISE",
        is_active: true,
      },
      academic_class: { id: "c1", name: "Class 9", grade_number: 9, is_active: true },
      preferred_language: "roman_urdu",
      subjects: [
        {
          id: "s1",
          class_id: "c1",
          board_id: null,
          name: "Physics",
          code: "PHY-9",
          is_active: true,
        },
      ],
      indexed_books_count: 1,
      indexed_chunks_count: 14,
      suggested_questions: ["Newton ka second law asaan alfaaz mein samjhao."],
    });
    jest.spyOn(mobileAiTutorApi, "listConversations").mockResolvedValue([]);
    jest.spyOn(mobilePlannerApi, "getChapterProgress").mockResolvedValue([]);

    jest.spyOn(mobileAiTutorApi, "createConversation").mockResolvedValue({
      id: "conv-1",
      title: "New AI Tutor Chat",
      board_id: "b1",
      class_id: "c1",
      subject_id: "s1",
      subject_name: "Physics",
      chapter_id: null,
      chapter_title: null,
      preferred_language: "roman_urdu",
      messages: [],
      created_at: "2026-05-05T10:00:00Z",
      updated_at: "2026-05-05T10:00:00Z",
      last_message_at: "2026-05-05T10:00:00Z",
    });

    const userMsg = {
      id: "m-user",
      conversation_id: "conv-1",
      role: "user" as const,
      content: "Newton ka second law asaan alfaaz mein samjhao.",
      tutor_mode: "explain" as const,
      response_language: "roman_urdu" as const,
      grounding_status: "not_applicable" as const,
      response_status: "completed" as const,
      follow_up_suggestions: [],
      token_usage: null,
      model_name: null,
      sources: [],
      student_feedback: null,
      created_at: "2026-05-05T10:00:01Z",
    };
    const asstMsg = {
      id: "m-asst",
      conversation_id: "conv-1",
      role: "assistant" as const,
      content: "Newton ka Second Law batata hai ke F = m * a [Source 1].",
      tutor_mode: "explain" as const,
      response_language: "roman_urdu" as const,
      grounding_status: "textbook_grounded" as const,
      response_status: "completed" as const,
      follow_up_suggestions: ["Iski ek aasaan example do."],
      token_usage: 80,
      model_name: "grounded-rag-local-v1",
      sources: [
        {
          id: "src-1",
          resource_type: "book",
          resource_id: "bk-1",
          resource_title: "Physics Class 9 PTB",
          book_id: "bk-1",
          chapter_id: "ch-3",
          chapter_title: "Chapter 3: Dynamics",
          page_start: 1,
          page_end: 1,
          relevance_score: 0.91,
          snippet: "F = m * a",
          open_url: "/dashboard/library/books/bk-1?page=1",
        },
      ],
      student_feedback: null,
      created_at: "2026-05-05T10:00:02Z",
    };

    jest.spyOn(mobileAiTutorApi, "sendMessage").mockResolvedValue({
      conversation_id: "conv-1",
      user_message: userMsg,
      assistant_message: asstMsg,
    });
    jest.spyOn(mobileAiTutorApi, "getConversation").mockResolvedValue({
      id: "conv-1",
      title: "Newton ka second law",
      board_id: "b1",
      class_id: "c1",
      subject_id: "s1",
      subject_name: "Physics",
      chapter_id: null,
      chapter_title: null,
      preferred_language: "roman_urdu",
      messages: [userMsg, asstMsg],
      created_at: "2026-05-05T10:00:00Z",
      updated_at: "2026-05-05T10:00:02Z",
      last_message_at: "2026-05-05T10:00:02Z",
    });
    const fbSpy = jest.spyOn(mobileAiTutorApi, "submitFeedback").mockResolvedValue({
      id: "fb-1",
      message_id: "m-asst",
      feedback_type: "helpful",
      optional_comment: null,
      created_at: "2026-05-05T10:01:00Z",
      updated_at: "2026-05-05T10:01:00Z",
    });

    const { getByText } = render(<AiTutorTabScreen />);
    await waitFor(() =>
      expect(getByText("Newton ka second law asaan alfaaz mein samjhao.")).toBeTruthy()
    );

    fireEvent.press(getByText("Newton ka second law asaan alfaaz mein samjhao."));

    await waitFor(() => {
      expect(getByText("Textbook Grounded")).toBeTruthy();
      expect(getByText(/Physics Class 9 PTB — Page 1/i)).toBeTruthy();
      expect(getByText("Iski ek aasaan example do.")).toBeTruthy();
    });

    fireEvent.press(getByText("Helpful"));
    await waitFor(() =>
      expect(fbSpy).toHaveBeenCalledWith("m-asst", { feedback_type: "helpful" })
    );
  });
});
