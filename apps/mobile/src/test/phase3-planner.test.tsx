import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import HomeScreen from "../../app/(tabs)/home";
import MobilePlannerScreen from "../../app/(tabs)/planner";
import MobileTimerScreen from "../../app/timer";
import { mobileStudentsApi } from "@/lib/api-client";
import { mobilePlannerApi } from "@/lib/planner-api";

const mockPush = jest.fn();
const mockBack = jest.fn();

jest.mock("expo-router", () => {
  const ReactLib = require("react");
  return {
    useRouter: () => ({ push: mockPush, back: mockBack, replace: jest.fn() }),
    useLocalSearchParams: () => ({}),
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

describe("Phase 3 Mobile Home, Study Planner & Timer", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders personalized Mobile Home with live goal, streak, and today tasks", async () => {
    jest.spyOn(mobilePlannerApi, "getDashboard").mockResolvedValue({
      greeting: "Good Evening, Haseeb! You have 1 study task(s) scheduled today.",
      first_name: "Haseeb",
      full_name: "Haseeb Ahmad",
      current_local_date: "2026-05-05",
      academic_class: { id: "c1", name: "Class 9", grade_number: 9, is_active: true },
      board: {
        id: "b1",
        name: "BISE Lahore",
        code: "BISE_LHR",
        authority_type: "BISE",
        is_active: true,
      },
      academic_session: null,
      medium: "english",
      preferred_language: "roman_urdu",
      selected_subjects: [],
      exam_date: "2026-06-20",
      days_until_exam: 46,
      daily_goal: {
        id: "g1",
        goal_date: "2026-05-05",
        target_minutes: 180,
        completed_minutes: 45,
        remaining_minutes: 135,
        target_tasks: 2,
        completed_tasks: 1,
        remaining_tasks: 1,
        completion_percentage: 25,
        status: "in_progress",
      },
      streak: {
        current_streak: 3,
        longest_streak: 5,
        total_active_days: 9,
        qualifying_threshold_minutes: 15,
        timezone: "Asia/Karachi",
        studied_today: true,
      },
      active_plan: {
        id: "p1",
        title: "Weekly Plan",
        start_date: "2026-05-05",
        end_date: "2026-05-11",
        exam_date: "2026-06-20",
        daily_target_minutes: 180,
        status: "active",
        total_tasks: 6,
        completed_tasks: 1,
        feasibility_warning: null,
        created_at: "2026-05-05T00:00:00Z",
      },
      active_session: null,
      today_tasks: [
        {
          id: "t1",
          study_plan_id: "p1",
          subject_id: "s1",
          subject_name: "Mathematics",
          chapter_id: null,
          chapter_title: null,
          chapter_number: null,
          book_id: null,
          related_materials_count: 0,
          task_title: "Study Ch. 1: Matrices",
          task_description: null,
          task_type: "learning",
          scheduled_date: "2026-05-05",
          start_time: "16:00:00",
          end_time: "16:45:00",
          estimated_duration_minutes: 45,
          actual_duration_minutes: 0,
          priority_score: 78,
          priority_reason: "Initial estimate",
          status: "pending",
          completed_at: null,
          created_at: "2026-05-05T00:00:00Z",
          updated_at: "2026-05-05T00:00:00Z",
        },
      ],
      upcoming_tasks: [],
      overdue_tasks: [],
      revision_tasks: [],
      subject_progress: [
        {
          subject_id: "s1",
          subject_name: "Mathematics",
          subject_code: "MTH-9",
          canonical_book_id: "bk1",
          canonical_book_title: "Math 9 PTB",
          total_chapters: 3,
          completed_chapters: 1,
          in_progress_chapters: 1,
          pending_chapters: 1,
          completion_percentage: 33.3,
          total_study_minutes: 45,
          last_studied_at: null,
          needs_attention: false,
          attention_reason: null,
        },
      ],
      unread_notifications_count: 2,
      recent_notifications: [],
    });

    const { getByText } = render(<HomeScreen />);

    await waitFor(() => {
      expect(getByText(/Good Evening, Haseeb!/i)).toBeTruthy();
      expect(getByText("3 days")).toBeTruthy();
      expect(getByText(/Mathematics: Study Ch. 1: Matrices/i)).toBeTruthy();
    });
  });

  it("allows generating a 7-day study plan from the Mobile Planner tab", async () => {
    jest.spyOn(mobilePlannerApi, "getActivePlan").mockResolvedValue(null);
    const genSpy = jest.spyOn(mobilePlannerApi, "generatePlan").mockResolvedValue({
      id: "p2",
      student_id: "st1",
      title: "Study Plan (May 05 – May 11)",
      start_date: "2026-05-05",
      end_date: "2026-05-11",
      exam_date: null,
      daily_target_minutes: 120,
      preferred_session_minutes: 45,
      break_duration_minutes: 10,
      generation_method: "rule_based_v1",
      status: "active",
      feasibility_warning: null,
      plan_summary: "Scheduled 6 study tasks.",
      total_tasks: 1,
      completed_tasks: 0,
      priority_breakdown: [
        {
          subject_id: "s1",
          subject_name: "Physics",
          priority_score: 70,
          weakness_score: 75,
          difficulty_score: 80,
          urgency_score: 60,
          revision_score: 30,
          is_initial_estimate: true,
          explanation: "Initial estimate (no quiz scores yet).",
        },
      ],
      tasks: [],
      created_at: "2026-05-05T00:00:00Z",
      updated_at: "2026-05-05T00:00:00Z",
    });

    const { getByText } = render(<MobilePlannerScreen />);
    await waitFor(() => expect(getByText("Generate 7-Day Plan")).toBeTruthy());

    fireEvent.press(getByText("Generate 7-Day Plan"));
    await waitFor(() => {
      expect(genSpy).toHaveBeenCalledWith({ days_count: 7 });
      expect(getByText("Study Plan (May 05 – May 11)")).toBeTruthy();
    });
  });

  it("starts and pauses a mobile study session cleanly", async () => {
    jest.spyOn(mobilePlannerApi, "getActiveSession").mockResolvedValue(null);
    jest.spyOn(mobilePlannerApi, "listSessions").mockResolvedValue([]);
    jest.spyOn(mobilePlannerApi, "getTodayTasks").mockResolvedValue([]);
    jest.spyOn(mobileStudentsApi, "getSubjects").mockResolvedValue([
      {
        id: "s1",
        class_id: "c1",
        board_id: null,
        name: "Mathematics",
        code: "MTH-9",
        is_active: true,
      },
    ]);
    const startedSession = {
      id: "sess-1",
      study_plan_task_id: null,
      task_title: null,
      subject_id: "s1",
      subject_name: "Mathematics",
      chapter_id: null,
      chapter_title: null,
      chapter_number: null,
      started_at: new Date().toISOString(),
      last_resumed_at: new Date().toISOString(),
      paused_at: null,
      ended_at: null,
      elapsed_active_seconds: 65,
      duration_seconds: 0,
      status: "active" as const,
      notes: null,
      created_at: new Date().toISOString(),
    };
    jest.spyOn(mobilePlannerApi, "startSession").mockResolvedValue(startedSession);
    const pauseSpy = jest
      .spyOn(mobilePlannerApi, "pauseSession")
      .mockResolvedValue({ ...startedSession, status: "paused" });

    const { getByText, getByTestId } = render(<MobileTimerScreen />);
    await waitFor(() => expect(getByText("Start Study Session")).toBeTruthy());

    fireEvent.press(getByText("Start Study Session"));
    await waitFor(() => expect(getByTestId("mobile-timer-display")).toBeTruthy());

    fireEvent.press(getByText("Pause"));
    await waitFor(() => expect(pauseSpy).toHaveBeenCalledWith("sess-1"));
  });
});
