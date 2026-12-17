import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import PracticeTabScreen from "../../app/(tabs)/practice";
import MobilePastPaperAnalysisScreen from "../../app/past-paper-analysis";
import { mobileApiClient } from "@/lib/api-client";
import { mobileAssessmentApi } from "@/lib/assessment-api";

const mockPush = jest.fn();

jest.mock("expo-router", () => {
  const ReactLib = require("react");
  return {
    useRouter: () => ({ push: mockPush, back: jest.fn(), replace: jest.fn() }),
    useLocalSearchParams: () => ({ subjectId: "sub-math" }),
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

describe("Phase 5 Mobile Practice, Mock Exams & Past Paper Analysis", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("loads Practice hub with real stats, quizzes, and starts MCQ Practice cleanly", async () => {
    jest.spyOn(mobileApiClient, "get").mockResolvedValue({
      data: {
        subjects: [
          {
            id: "sub-math",
            class_id: "c9",
            board_id: null,
            name: "Mathematics",
            code: "MATH-9",
            is_active: true,
          },
        ],
      },
    } as never);

    jest.spyOn(mobileAssessmentApi, "getPerformanceOverview").mockResolvedValue({
      total_quizzes_attempted: 3,
      total_mock_tests_attempted: 1,
      total_questions_practiced: 28,
      average_mcq_accuracy: 82.5,
      highest_quiz_percentage: 90,
      recent_attempts: [],
    });
    jest.spyOn(mobileAssessmentApi, "listQuizzes").mockResolvedValue([]);
    const startSpy = jest.spyOn(mobileAssessmentApi, "startPractice").mockResolvedValue({
      attempt_id: "att-101",
      quiz_id: null,
      title: "Mathematics Practice Quiz",
      attempt_type: "practice",
      subject_id: "sub-math",
      subject_name: "Mathematics",
      chapter_title: null,
      is_timed: false,
      duration_limit_seconds: null,
      remaining_seconds: null,
      started_at: "2026-12-08T10:00:00Z",
      expires_at: null,
      status: "in_progress",
      total_questions: 10,
      total_marks: 10,
      questions: [],
    });

    const { getByText } = render(<PracticeTabScreen />);

    await waitFor(() => {
      expect(getByText("Practice & Mock Exams")).toBeTruthy();
      expect(getByText("83%")).toBeTruthy();
      expect(getByText("Mathematics")).toBeTruthy();
    });

    fireEvent.press(getByText("Quick MCQ Practice"));

    await waitFor(() => {
      expect(startSpy).toHaveBeenCalledWith(
        expect.objectContaining({ subject_id: "sub-math", mode: "subject" })
      );
      expect(mockPush).toHaveBeenCalledWith({
        pathname: "/practice-attempt",
        params: { attemptId: "att-101", isMock: "0" },
      });
    });
  });

  it("renders Past Paper Intelligence with historical disclaimer and real topic coverage", async () => {
    jest.spyOn(mobileAssessmentApi, "getPastPaperOverview").mockResolvedValue({
      board_name: "BISE Lahore",
      class_name: "Class 9",
      subject_id: "sub-math",
      subject_name: "Mathematics",
      papers_analyzed: 2,
      verified_questions_analyzed: 14,
      year_from: 2023,
      year_to: 2024,
      data_limitation_note: "Limited historical sample: only 2 verified past paper(s) analyzed.",
      accuracy_disclaimer:
        "This analysis is based on the verified past papers available in SmartStudy AI. It describes historical patterns and does not guarantee future examination questions.",
      top_topics: [
        {
          topic_id: "t-quad",
          topic_name: "Quadratic Formula",
          chapter_id: "ch-1",
          chapter_title: "Chapter 1: Quadratic Equations",
          appearances: 4,
          papers_with_topic: 2,
          paper_coverage_percentage: 100,
          years_found: [2023, 2024],
          question_types: ["mcq", "short_answer"],
          total_verified_marks: 6,
          average_marks_per_paper: 3,
          historical_label: "Frequently appeared in analyzed papers",
        },
      ],
      chapter_distribution: [],
      yearly_trends: [],
      question_types: [],
      supporting_papers: [],
    });

    const { getByText } = render(<MobilePastPaperAnalysisScreen />);

    await waitFor(() => {
      expect(getByText("Historical Trend Disclaimer")).toBeTruthy();
      expect(getByText(/does not guarantee future examination questions/i)).toBeTruthy();
      expect(getByText("Quadratic Formula")).toBeTruthy();
      expect(getByText("100% papers")).toBeTruthy();
    });
  });
});
