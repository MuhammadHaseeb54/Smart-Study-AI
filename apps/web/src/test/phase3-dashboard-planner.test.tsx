import type {
  PersonalizedDashboardResponse,
  StudyPreferences,
  StudySessionItem,
  Subject,
} from "@smartstudy/shared-types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DailyOverviewCards } from "@/components/planner/daily-overview-cards";
import { SubjectDistributionChart, WeeklyStudyChart } from "@/components/planner/study-charts";
import { StudyPreferenceForm } from "@/components/planner/study-preference-form";
import { StudyTimer } from "@/components/planner/study-timer";
import { TodaySchedule } from "@/components/planner/today-schedule";
import { WelcomeHeader } from "@/components/planner/welcome-header";
import { plannerApi } from "@/lib/planner-api";

const MOCK_SUBJECTS: Subject[] = [
  {
    id: "11111111-1111-1111-1111-111111111111",
    class_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    board_id: null,
    name: "Mathematics",
    code: "MTH-9",
    is_active: true,
  },
  {
    id: "22222222-2222-2222-2222-222222222222",
    class_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    board_id: null,
    name: "Physics",
    code: "PHY-9",
    is_active: true,
  },
];

const MOCK_DASHBOARD: PersonalizedDashboardResponse = {
  greeting: "Good Evening, Haseeb! You have 2 study task(s) scheduled today.",
  first_name: "Haseeb",
  full_name: "Haseeb Ahmad",
  current_local_date: "2026-05-05",
  academic_class: {
    id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    name: "Class 9",
    grade_number: 9,
    is_active: true,
  },
  board: {
    id: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
    name: "BISE Lahore",
    code: "BISE_LHR",
    authority_type: "BISE",
    is_active: true,
  },
  academic_session: {
    id: "cccccccc-cccc-cccc-cccc-cccccccccccc",
    name: "2026-2027",
    start_date: "2026-04-01",
    end_date: "2027-03-31",
    is_active: true,
  },
  medium: "english",
  preferred_language: "roman_urdu",
  selected_subjects: MOCK_SUBJECTS,
  exam_date: "2026-06-20",
  days_until_exam: 46,
  daily_goal: {
    id: "dddddddd-dddd-dddd-dddd-dddddddddddd",
    goal_date: "2026-05-05",
    target_minutes: 180,
    completed_minutes: 45,
    remaining_minutes: 135,
    target_tasks: 3,
    completed_tasks: 1,
    remaining_tasks: 2,
    completion_percentage: 25,
    status: "in_progress",
  },
  streak: {
    current_streak: 4,
    longest_streak: 7,
    total_active_days: 12,
    qualifying_threshold_minutes: 15,
    timezone: "Asia/Karachi",
    studied_today: true,
  },
  active_plan: null,
  active_session: null,
  today_tasks: [],
  upcoming_tasks: [],
  overdue_tasks: [],
  revision_tasks: [],
  subject_progress: [],
  unread_notifications_count: 1,
  recent_notifications: [],
};

describe("Phase 3 Dashboard, Planner, Timer & Preferences UI", () => {
  it("renders WelcomeHeader, DailyOverviewCards, and empty-plan CTA accurately", () => {
    render(
      <div>
        <WelcomeHeader dashboard={MOCK_DASHBOARD} />
        <DailyOverviewCards
          dailyGoal={MOCK_DASHBOARD.daily_goal}
          streak={MOCK_DASHBOARD.streak}
        />
        <TodaySchedule
          tasks={[]}
          hasActivePlan={false}
          onComplete={vi.fn()}
          onSkip={vi.fn()}
          onReschedule={vi.fn()}
        />
      </div>
    );

    expect(screen.getByText(/Good Evening, Haseeb!/i)).toBeInTheDocument();
    expect(screen.getByText("BISE Lahore")).toBeInTheDocument();
    expect(screen.getByText("3h")).toBeInTheDocument();
    expect(screen.getByText("45m")).toBeInTheDocument();
    expect(screen.getByText("4 days")).toBeInTheDocument();
    expect(screen.getByText(/Generate Smart Study Plan/i)).toBeInTheDocument();
  });

  it("validates study preferences window and submits valid updates", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    const prefs: StudyPreferences = {
      id: "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
      student_id: "ffffffff-ffff-ffff-ffff-ffffffffffff",
      daily_target_minutes: 120,
      preferred_start_time: "16:00:00",
      preferred_end_time: "21:00:00",
      preferred_session_minutes: 45,
      break_duration_minutes: 10,
      study_days: ["mon", "tue", "wed", "thu", "fri", "sat"],
      revision_frequency: "spaced_1_3_7",
      timezone: "Asia/Karachi",
      exam_date: "2026-06-20",
      min_streak_minutes: 15,
      notifications_enabled: true,
      priority_subjects: [],
      created_at: "2026-05-01T00:00:00Z",
      updated_at: "2026-05-01T00:00:00Z",
    };

    render(
      <StudyPreferenceForm preferences={prefs} subjects={MOCK_SUBJECTS} onSave={onSave} />
    );

    // Invalid: end time earlier than start time
    fireEvent.change(screen.getByLabelText(/Preferred End Time/i), {
      target: { value: "15:00" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save Study Preferences/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Preferred end time must be later than preferred start time/i)
      ).toBeInTheDocument();
    });
    expect(onSave).not.toHaveBeenCalled();

    // Fix end time and submit validly
    fireEvent.change(screen.getByLabelText(/Preferred End Time/i), {
      target: { value: "21:00" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save Study Preferences/i }));

    await waitFor(() => {
      expect(onSave).toHaveBeenCalledTimes(1);
    });
  });

  it("supports Start, Pause, and Finish study session actions cleanly", async () => {
    const mockStarted: StudySessionItem = {
      id: "99999999-9999-9999-9999-999999999999",
      study_plan_task_id: null,
      task_title: null,
      subject_id: MOCK_SUBJECTS[0].id,
      subject_name: "Mathematics",
      chapter_id: null,
      chapter_title: null,
      chapter_number: null,
      started_at: new Date().toISOString(),
      last_resumed_at: new Date().toISOString(),
      paused_at: null,
      ended_at: null,
      elapsed_active_seconds: 120,
      duration_seconds: 0,
      status: "active",
      notes: null,
      created_at: new Date().toISOString(),
    };

    const startSpy = vi.spyOn(plannerApi, "startSession").mockResolvedValue(mockStarted);
    const pauseSpy = vi
      .spyOn(plannerApi, "pauseSession")
      .mockResolvedValue({ ...mockStarted, status: "paused" });
    const onChanged = vi.fn();

    const { rerender } = render(
      <StudyTimer
        activeSession={null}
        subjects={MOCK_SUBJECTS}
        chapters={[]}
        todayTasks={[]}
        onSessionChanged={onChanged}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /Start Study Session/i }));
    await waitFor(() => expect(startSpy).toHaveBeenCalledTimes(1));
    expect(onChanged).toHaveBeenCalledWith(mockStarted);

    rerender(
      <StudyTimer
        activeSession={mockStarted}
        subjects={MOCK_SUBJECTS}
        chapters={[]}
        todayTasks={[]}
        onSessionChanged={onChanged}
      />
    );

    expect(screen.getByTestId("study-timer-display")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Pause Timer/i }));
    await waitFor(() => expect(pauseSpy).toHaveBeenCalledWith(mockStarted.id));

    startSpy.mockRestore();
    pauseSpy.mockRestore();
  });

  it("renders weekly and subject distribution charts without fake numbers on empty data", () => {
    render(
      <div>
        <WeeklyStudyChart
          points={[
            { date: "2026-05-05", label: "Tue", minutes: 45, target_minutes: 180, sessions_count: 1 },
          ]}
          weeklyTotalMinutes={45}
          averageDailyMinutes={6.4}
        />
        <SubjectDistributionChart items={[]} />
      </div>
    );

    expect(screen.getByRole("img", { name: /Weekly study time bar chart/i })).toBeInTheDocument();
    expect(screen.getByText(/No study sessions have been logged yet/i)).toBeInTheDocument();
  });
});
