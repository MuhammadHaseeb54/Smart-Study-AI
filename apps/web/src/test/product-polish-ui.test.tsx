import type {
  DailyGoalItem,
  StreakSummary,
  StudyPlanTaskItem,
  SubjectProgressItem,
} from "@smartstudy/shared-types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { MessageFeedback } from "@/components/ai-tutor/message-feedback";
import {
  StudyMascot,
  getStudentLevel,
  getSubjectTheme,
} from "@/components/brand/study-mascot";
import { StudentAnalyticsShowcase } from "@/components/dashboard/student-analytics-showcase";
import { BookCoverCard } from "@/components/library/book-cover-card";
import { SubjectProgressCard } from "@/components/planner/subject-progress-card";
import { WeeklyTimetableGrid } from "@/components/planner/weekly-timetable-grid";

const SAMPLE_SUBJECT: SubjectProgressItem = {
  subject_id: "sub-phys-9",
  subject_name: "Physics",
  subject_code: "PHY-9",
  canonical_book_id: "book-phy-9",
  canonical_book_title: "Physics Class 9 PTB",
  total_chapters: 9,
  completed_chapters: 3,
  in_progress_chapters: 1,
  pending_chapters: 5,
  completion_percentage: 33.3,
  total_study_minutes: 95,
  last_studied_at: "2026-05-05T10:00:00Z",
  needs_attention: false,
  attention_reason: null,
};

describe("Product Polish — Zuno Mascot, Subject Cards & AI Feedback UI", () => {
  it("renders Zuno mascot with speech bubble and computes student XP levels accurately", () => {
    render(
      <StudyMascot
        mood="waving"
        size="md"
        speechBubble="Assalam-o-Alaikum! Ready to master Physics today?"
      />
    );

    expect(
      screen.getByLabelText("Zuno study companion feeling waving")
    ).toBeInTheDocument();
    expect(screen.getByText(/Zuno:/)).toBeInTheDocument();
    expect(
      screen.getByText(/Assalam-o-Alaikum! Ready to master Physics today\?/)
    ).toBeInTheDocument();

    expect(getStudentLevel(0).level).toBe(1);
    expect(getStudentLevel(0).title).toBe("Curious Explorer");
    expect(getStudentLevel(320).level).toBe(3);
    expect(getStudentLevel(320).title).toBe("Concept Achiever");
    expect(getStudentLevel(1400).level).toBe(5);
    expect(getStudentLevel(1400).title).toBe("Syllabus Champion");

    expect(getSubjectTheme("Physics").stripClass).toBe("bg-brand-blue");
    expect(getSubjectTheme("Chemistry").stripClass).toBe("bg-brand-coral");
    expect(getSubjectTheme("Biology").stripClass).toBe("bg-brand-green");
  });

  it("renders colorful SubjectProgressCard with Continue Learning navigation", () => {
    render(<SubjectProgressCard subject={SAMPLE_SUBJECT} />);

    expect(screen.getByText("Physics")).toBeInTheDocument();
    expect(screen.getByText("3 / 9 chapters completed")).toBeInTheDocument();
    expect(screen.getByText("33%")).toBeInTheDocument();

    const continueLink = screen.getByRole("link", { name: /Continue Learning/i });
    expect(continueLink).toHaveAttribute(
      "href",
      "/dashboard/library/books/book-phy-9"
    );
  });

  it("exposes all Part 4.F AI Tutor feedback controls and submits irrelevant feedback", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(
      <MessageFeedback
        messageId="msg-42"
        existingFeedback={null}
        onSubmit={onSubmit}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /Report Issue/i }));
    expect(screen.getByRole("button", { name: "Not Helpful" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Incorrect Answer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Irrelevant Answer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Missing Explanation" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Missing Citation" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Irrelevant Answer" }));
    fireEvent.change(screen.getByPlaceholderText(/Optional comment/i), {
      target: { value: "Needed Ohm's Law formula explanation." },
    });
    fireEvent.click(screen.getByRole("button", { name: /Submit Feedback/i }));

    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith(
        "msg-42",
        "irrelevant",
        "Needed Ohm's Law formula explanation."
      )
    );
  });

  it("renders BookCoverCard in grid and list modes with View Book and Bookmark actions", () => {
    const onBookmark = vi.fn();
    render(
      <BookCoverCard
        id="book-math-9"
        resourceType="book"
        title="Mathematics Class 9 PTB"
        subtitle="Punjab Curriculum & Textbook Board"
        subjectName="Mathematics"
        classNameLabel="Class 9"
        boardName="BISE Lahore"
        language="english"
        fileUrl="/api/v1/books/book-math-9/file"
        downloadAllowed
        viewMode="grid"
        onToggleBookmark={onBookmark}
      />
    );

    expect(screen.getAllByText("Mathematics Class 9 PTB").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole("link", { name: /View Book/i })).toHaveAttribute(
      "href",
      "/dashboard/library/books/book-math-9"
    );
    fireEvent.click(screen.getByRole("button", { name: /Bookmark resource/i }));
    expect(onBookmark).toHaveBeenCalledTimes(1);
  });

  it("renders WeeklyTimetableGrid with color-coded task blocks and Complete/Edit/Delete controls", () => {
    const onComplete = vi.fn();
    const onEdit = vi.fn();
    const onDelete = vi.fn();
    const task: StudyPlanTaskItem = {
      id: "task-1",
      study_plan_id: "plan-1",
      subject_id: "sub-phys-9",
      subject_name: "Physics",
      chapter_id: null,
      chapter_title: null,
      chapter_number: null,
      book_id: null,
      related_materials_count: 0,
      task_title: "Revise Dynamics Numericals",
      task_description: null,
      task_type: "learning",
      scheduled_date: "2026-05-05",
      start_time: "16:00:00",
      end_time: "16:45:00",
      estimated_duration_minutes: 45,
      actual_duration_minutes: 0,
      priority_score: 75,
      priority_reason: null,
      status: "pending",
      completed_at: null,
      created_at: "2026-05-05T00:00:00Z",
      updated_at: "2026-05-05T00:00:00Z",
    };

    render(
      <WeeklyTimetableGrid
        startDateIso="2026-05-05"
        tasks={[task]}
        busyTaskId={null}
        onComplete={onComplete}
        onEdit={onEdit}
        onDelete={onDelete}
      />
    );

    expect(screen.getByText("Weekly Visual Study Timetable")).toBeInTheDocument();
    expect(screen.getByText("Revise Dynamics Numericals")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Complete Revise Dynamics Numericals/i }));
    expect(onComplete).toHaveBeenCalledWith("task-1");
    fireEvent.click(screen.getByRole("button", { name: /Edit Revise Dynamics Numericals/i }));
    expect(onEdit).toHaveBeenCalledWith(task);
    fireEvent.click(screen.getByRole("button", { name: /Delete Revise Dynamics Numericals/i }));
    expect(onDelete).toHaveBeenCalledWith("task-1");
  });

  it("renders StudentAnalyticsShowcase with real KPI metrics and honest empty focus areas", () => {
    const goal: DailyGoalItem = {
      id: "g-1",
      goal_date: "2026-05-05",
      target_minutes: 120,
      completed_minutes: 45,
      remaining_minutes: 75,
      target_tasks: 3,
      completed_tasks: 1,
      remaining_tasks: 2,
      completion_percentage: 37.5,
      status: "in_progress",
    };
    const streak: StreakSummary = {
      current_streak: 4,
      longest_streak: 7,
      total_active_days: 10,
      qualifying_threshold_minutes: 15,
      timezone: "Asia/Karachi",
      studied_today: true,
    };

    render(
      <StudentAnalyticsShowcase
        dailyGoal={goal}
        streak={streak}
        subjectProgress={[SAMPLE_SUBJECT]}
        assessmentOverview={null}
        topicPerformance={[]}
        recommendations={[]}
        studyTime={null}
      />
    );

    expect(screen.getByText("Subject Performance")).toBeInTheDocument();
    expect(screen.getByText("Focus Areas (Needs Improvement)")).toBeInTheDocument();
    expect(screen.getByText("Recommended Practice Today")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start Practice/i })).toHaveAttribute(
      "href",
      "/dashboard/practice"
    );
  });
});
