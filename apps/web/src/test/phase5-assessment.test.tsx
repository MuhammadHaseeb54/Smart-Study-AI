import type {
  AttemptQuestionPublic,
  AttemptQuestionReviewItem,
  TopicAssessmentPerformance,
  TopicFrequencyItem,
} from "@smartstudy/shared-types";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  TopicFrequencyChart,
  YearWiseAnalysisChart,
} from "@/components/assessment/analysis-charts";
import {
  QuestionCard,
  QuestionExplanation,
} from "@/components/assessment/question-card";
import { QuestionNavigator, QuizProgress } from "@/components/assessment/quiz-controls";
import { TopicPerformanceCard } from "@/components/assessment/result-summary";

const SAMPLE_PUBLIC_Q: AttemptQuestionPublic = {
  question_id: "q-1",
  display_order: 0,
  section_label: "Section A - Objective (MCQs)",
  marks: 1,
  question_text: "What is the discriminant of ax^2 + bx + c = 0?",
  question_type: "mcq",
  difficulty_level: "medium",
  language: "english",
  source_type: "ai_generated",
  source_year: null,
  has_diagram: false,
  diagram_note: null,
  chapter_title: "Chapter 1: Quadratic Equations",
  topic_name: "Quadratic Formula",
  options: [
    { id: "opt-a", option_label: "A", option_text: "b^2 - 4ac", display_order: 0 },
    { id: "opt-b", option_label: "B", option_text: "b^2 + 4ac", display_order: 1 },
  ],
  selected_option_id: null,
  answer_text: null,
  is_marked_for_review: false,
};

const SAMPLE_REVIEW_Q: AttemptQuestionReviewItem = {
  question_id: "q-2",
  display_order: 1,
  section_label: "Section B - Short Questions",
  marks: 2,
  obtained_marks: 0,
  question_text: "Define quadratic equation in standard form.",
  question_type: "short_answer",
  source_type: "past_paper",
  source_year: 2024,
  source_book_id: "book-1",
  source_page: 4,
  chapter_title: "Chapter 1: Quadratic Equations",
  topic_name: "Quadratic Equations",
  options: [],
  selected_option_id: null,
  correct_option_id: null,
  answer_text: "An equation of degree 2 written as ax^2 + bx + c = 0.",
  correct_answer_guide: "ax^2 + bx + c = 0 where a != 0.",
  explanation: "See Chapter 1, Page 4 of Punjab Textbook.",
  ai_indicative_feedback: "Indicative self-check feedback (not authoritative board marking): Covers key terms.",
  is_correct: null,
};

describe("Phase 5 Exam, Quiz, and Past Paper Intelligence UI Components", () => {
  it("renders QuestionCard with AI Generated label, option selection, and mark-for-review toggle", () => {
    const onSelect = vi.fn();
    const onToggle = vi.fn();

    render(
      <QuestionCard
        question={SAMPLE_PUBLIC_Q}
        index={0}
        total={10}
        selectedOptionId={null}
        answerText=""
        isMarkedForReview={false}
        onSelectOption={onSelect}
        onChangeAnswerText={vi.fn()}
        onToggleReview={onToggle}
      />
    );

    expect(screen.getByText(/AI Generated Practice/i)).toBeInTheDocument();
    expect(screen.getByText(/What is the discriminant/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText("b^2 - 4ac"));
    expect(onSelect).toHaveBeenCalledWith("opt-a");

    fireEvent.click(screen.getByRole("button", { name: /Mark for Review/i }));
    expect(onToggle).toHaveBeenCalled();
  });

  it("renders subjective QuestionExplanation with saved response, verified guide, textbook deep-link, and indicative feedback", () => {
    render(<QuestionExplanation item={SAMPLE_REVIEW_Q} index={1} />);

    expect(screen.getByText(/Subjective \(Self-Check\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Verified Reference Answer/i)).toBeInTheDocument();
    expect(screen.getByText(/not authoritative board marking/i)).toBeInTheDocument();
    const link = screen.getByRole("link", { name: /Open Textbook Reference \(Page 4\)/i });
    expect(link).toHaveAttribute("href", "/dashboard/library/books/book-1?page=4");
  });

  it("renders TopicPerformanceCard respecting minimum attempt threshold honestly", () => {
    const insufficient: TopicAssessmentPerformance = {
      topic_id: "t-1",
      topic_name: "Matrix Determinants",
      chapter_id: "ch-2",
      chapter_title: "Chapter 2: Matrices",
      subject_id: "s-1",
      subject_name: "Mathematics",
      total_attempted: 1,
      correct_answers: 0,
      incorrect_answers: 1,
      accuracy_percentage: 0,
      classification: "insufficient_attempts",
      min_attempts_required: 3,
      last_attempted_at: null,
    };
    render(<TopicPerformanceCard item={insufficient} />);
    expect(screen.getByText(/Need 2 more attempts/i)).toBeInTheDocument();
    expect(screen.queryByText(/Needs Revision/i)).not.toBeInTheDocument();
  });

  it("renders TopicFrequencyChart, YearWiseAnalysisChart, QuizProgress, and QuestionNavigator", () => {
    const topics: TopicFrequencyItem[] = [
      {
        topic_id: "t-1",
        topic_name: "Quadratic Formula",
        chapter_id: "ch-1",
        chapter_title: "Chapter 1",
        appearances: 5,
        papers_with_topic: 3,
        paper_coverage_percentage: 100,
        years_found: [2022, 2023, 2024],
        question_types: ["mcq", "short_answer"],
        total_verified_marks: 10,
        average_marks_per_paper: 3.33,
        historical_label: "Frequently appeared in analyzed papers",
      },
    ];
    const onJump = vi.fn();
    render(
      <div>
        <TopicFrequencyChart items={topics} />
        <YearWiseAnalysisChart
          trends={[
            { exam_year: 2023, paper_count: 1, question_count: 12 },
            { exam_year: 2024, paper_count: 1, question_count: 15 },
          ]}
        />
        <QuizProgress answeredCount={3} totalCount={10} markedCount={1} />
        <QuestionNavigator
          total={4}
          currentIndex={0}
          answeredSet={new Set([0, 1])}
          markedSet={new Set([2])}
          onJump={onJump}
        />
      </div>
    );

    expect(screen.getByText(/5x • 100% papers/i)).toBeInTheDocument();
    expect(screen.getByText("2024")).toBeInTheDocument();
    expect(screen.getByText(/Answered 3 \/ 10 \(30%\)/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "3" }));
    expect(onJump).toHaveBeenCalledWith(2);
  });
});
