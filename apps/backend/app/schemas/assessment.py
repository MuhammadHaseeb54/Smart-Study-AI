from __future__ import annotations

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.assessment import (
    AttemptStatus,
    AttemptType,
    DifficultyLevel,
    PastPaperProcessingStatus,
    QuestionLanguage,
    QuestionSourceType,
    QuestionType,
    QuizStatus,
    QuizType,
    VerificationStatus,
)
from app.models.student import PreferredLanguage


# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------


class TopicCreateRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID
    topic_name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    display_order: int = Field(default=0, ge=0, le=999)


class TopicUpdateRequest(BaseModel):
    topic_name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    display_order: int | None = Field(default=None, ge=0, le=999)
    is_active: bool | None = None


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID
    subject_name: str | None = None
    chapter_id: uuid.UUID
    chapter_title: str | None = None
    topic_name: str
    description: str | None = None
    display_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Question Bank
# ---------------------------------------------------------------------------


class QuestionOptionInput(BaseModel):
    option_label: str = Field(min_length=1, max_length=10)
    option_text: str = Field(min_length=1, max_length=1500)
    display_order: int = Field(default=0, ge=0, le=20)
    is_correct: bool = False


class QuestionOptionPublicResponse(BaseModel):
    """Student-safe option payload for active attempts — NEVER exposes is_correct."""

    id: uuid.UUID
    option_text: str
    option_label: str
    display_order: int


class QuestionOptionAdminResponse(QuestionOptionPublicResponse):
    """Admin and post-submission review option payload."""

    is_correct: bool


class QuestionSourceResponse(BaseModel):
    id: uuid.UUID
    past_paper_id: uuid.UUID
    past_paper_title: str | None = None
    exam_year: int | None = None
    source_question_number: str | None = None
    source_page: int | None = None
    source_section: str | None = None
    marks: float | None = None


class QuestionSourceAttachRequest(BaseModel):
    past_paper_id: uuid.UUID
    source_question_number: str | None = Field(default=None, max_length=40)
    source_page: int | None = Field(default=None, ge=1, le=2000)
    source_section: str | None = Field(default=None, max_length=100)
    exam_year: int | None = Field(default=None, ge=1980, le=2100)
    marks: float | None = Field(default=None, ge=0, le=100)


class QuestionCreateRequest(BaseModel):
    board_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    question_text: str = Field(min_length=5, max_length=5000)
    question_type: QuestionType = QuestionType.MCQ
    difficulty_level: DifficultyLevel = DifficultyLevel.MEDIUM
    marks: float | None = Field(default=None, ge=0, le=100)
    language: QuestionLanguage = QuestionLanguage.ENGLISH
    explanation: str | None = Field(default=None, max_length=4000)
    correct_answer: str | None = Field(default=None, max_length=4000)
    has_diagram: bool = False
    diagram_note: str | None = Field(default=None, max_length=1000)
    source_type: QuestionSourceType = QuestionSourceType.ADMIN_CREATED
    source_paper_id: uuid.UUID | None = None
    source_year: int | None = Field(default=None, ge=1980, le=2100)
    source_page: int | None = Field(default=None, ge=1, le=2000)
    source_section: str | None = Field(default=None, max_length=100)
    source_question_number: str | None = Field(default=None, max_length=40)
    source_book_id: uuid.UUID | None = None
    verification_status: VerificationStatus = VerificationStatus.PENDING
    options: list[QuestionOptionInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_source_and_options(self) -> QuestionCreateRequest:
        if self.source_type == QuestionSourceType.PAST_PAPER and self.source_paper_id is None:
            raise ValueError(
                "source_paper_id is required when source_type is 'past_paper'. Do not claim past paper origin without a real source."
            )
        if self.question_type == QuestionType.MCQ and self.options:
            if len(self.options) < 2:
                raise ValueError("MCQ questions must have at least 2 options.")
            if self.verification_status == VerificationStatus.VERIFIED:
                correct_count = sum(1 for o in self.options if o.is_correct)
                if correct_count != 1:
                    raise ValueError("Verified MCQ questions must have exactly 1 correct option.")
        return self


class QuestionUpdateRequest(BaseModel):
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    question_text: str | None = Field(default=None, min_length=5, max_length=5000)
    question_type: QuestionType | None = None
    difficulty_level: DifficultyLevel | None = None
    marks: float | None = Field(default=None, ge=0, le=100)
    language: QuestionLanguage | None = None
    explanation: str | None = Field(default=None, max_length=4000)
    correct_answer: str | None = Field(default=None, max_length=4000)
    has_diagram: bool | None = None
    diagram_note: str | None = Field(default=None, max_length=1000)
    source_year: int | None = Field(default=None, ge=1980, le=2100)
    source_page: int | None = Field(default=None, ge=1, le=2000)
    source_section: str | None = Field(default=None, max_length=100)
    source_question_number: str | None = Field(default=None, max_length=40)
    source_book_id: uuid.UUID | None = None
    is_active: bool | None = None
    options: list[QuestionOptionInput] | None = None


class QuestionVerifyRequest(BaseModel):
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    accept_suggested_mapping: bool = False
    difficulty_level: DifficultyLevel | None = None
    marks: float | None = Field(default=None, ge=0, le=100)
    explanation: str | None = None
    correct_answer: str | None = None


class QuestionAdminResponse(BaseModel):
    id: uuid.UUID
    board_id: uuid.UUID
    board_name: str
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    suggested_chapter_id: uuid.UUID | None = None
    suggested_chapter_title: str | None = None
    suggested_topic_id: uuid.UUID | None = None
    suggested_topic_name: str | None = None
    mapping_confidence: float | None = None
    mapping_method: str | None = None
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    marks: float | None = None
    language: QuestionLanguage
    explanation: str | None = None
    correct_answer: str | None = None
    has_diagram: bool
    diagram_note: str | None = None
    source_type: QuestionSourceType
    source_paper_id: uuid.UUID | None = None
    source_year: int | None = None
    source_page: int | None = None
    source_section: str | None = None
    source_question_number: str | None = None
    source_book_id: uuid.UUID | None = None
    verification_status: VerificationStatus
    is_active: bool
    options: list[QuestionOptionAdminResponse] = Field(default_factory=list)
    sources: list[QuestionSourceResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class QuestionStudentResponse(BaseModel):
    """Student-safe verified question bank browser payload (never leaks MCQ correct flag)."""

    id: uuid.UUID
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    marks: float | None = None
    language: QuestionLanguage
    has_diagram: bool
    diagram_note: str | None = None
    source_type: QuestionSourceType
    source_year: int | None = None
    source_page: int | None = None
    options: list[QuestionOptionPublicResponse] = Field(default_factory=list)
    sources: list[QuestionSourceResponse] = Field(default_factory=list)


class PaginatedQuestionsAdminResponse(BaseModel):
    items: list[QuestionAdminResponse]
    total: int
    page: int
    page_size: int


class PaginatedQuestionsStudentResponse(BaseModel):
    items: list[QuestionStudentResponse]
    total: int
    page: int
    page_size: int


# ---------------------------------------------------------------------------
# Past Paper Processing & Historical Analysis
# ---------------------------------------------------------------------------


class PastPaperProcessingStatusResponse(BaseModel):
    past_paper_id: uuid.UUID
    past_paper_title: str
    exam_year: int
    board_name: str
    class_name: str
    subject_name: str
    job_id: uuid.UUID | None = None
    status: PastPaperProcessingStatus
    total_pages: int = 0
    extracted_pages: int = 0
    ocr_pages: int = 0
    extracted_questions_count: int = 0
    verified_questions_count: int = 0
    retry_count: int = 0
    error_message: str | None = None
    quality_notes: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class SubjectQuestionDistributionItem(BaseModel):
    subject_name: str
    question_count: int


class YearQuestionDistributionItem(BaseModel):
    exam_year: int
    paper_count: int
    question_count: int


class AdminPastPaperAnalysisDashboardResponse(BaseModel):
    total_past_papers: int
    processed_papers: int
    awaiting_review_papers: int
    failed_jobs: int
    total_extracted_questions: int
    verified_questions: int
    subject_distribution: list[SubjectQuestionDistributionItem]
    year_distribution: list[YearQuestionDistributionItem]
    papers: list[PastPaperProcessingStatusResponse]


class TopicFrequencyItemResponse(BaseModel):
    topic_id: uuid.UUID | None = None
    topic_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    appearances: int
    papers_with_topic: int
    paper_coverage_percentage: float
    years_found: list[int]
    question_types: list[str]
    total_verified_marks: float | None = None
    average_marks_per_paper: float | None = None
    historical_label: str


class ChapterDistributionItemResponse(BaseModel):
    chapter_id: uuid.UUID | None = None
    chapter_title: str
    question_count: int
    share_percentage: float


class QuestionTypeDistributionItemResponse(BaseModel):
    question_type: str
    count: int
    share_percentage: float


class SupportingPaperItemResponse(BaseModel):
    id: uuid.UUID
    title: str
    exam_year: int
    exam_type: str
    verified_questions_count: int


class PastPaperAnalysisOverviewResponse(BaseModel):
    board_name: str
    class_name: str
    subject_id: uuid.UUID | None = None
    subject_name: str | None = None
    papers_analyzed: int
    verified_questions_analyzed: int
    year_from: int | None = None
    year_to: int | None = None
    data_limitation_note: str | None = None
    accuracy_disclaimer: str
    top_topics: list[TopicFrequencyItemResponse]
    chapter_distribution: list[ChapterDistributionItemResponse]
    yearly_trends: list[YearQuestionDistributionItem]
    question_types: list[QuestionTypeDistributionItemResponse]
    supporting_papers: list[SupportingPaperItemResponse]


# ---------------------------------------------------------------------------
# Quizzes, Practice Sessions & Mock Exams
# ---------------------------------------------------------------------------


class QuizQuestionInput(BaseModel):
    question_id: uuid.UUID
    section_label: str | None = Field(default=None, max_length=80)
    display_order: int = Field(default=0, ge=0)
    marks: float | None = Field(default=None, gt=0, le=100)


class QuizCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    board_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    quiz_type: QuizType = QuizType.CHAPTER_QUIZ
    exam_type: str | None = Field(default=None, max_length=60)
    difficulty: str = Field(default="medium", max_length=20)
    duration_minutes: int | None = Field(default=None, ge=1, le=300)
    is_timed: bool = False
    questions: list[QuizQuestionInput] = Field(default_factory=list)


class QuizUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    quiz_type: QuizType | None = None
    exam_type: str | None = Field(default=None, max_length=60)
    difficulty: str | None = Field(default=None, max_length=20)
    duration_minutes: int | None = Field(default=None, ge=1, le=300)
    is_timed: bool | None = None
    status: QuizStatus | None = None
    questions: list[QuizQuestionInput] | None = None


class QuizSummaryResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None = None
    board_id: uuid.UUID
    board_name: str
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    quiz_type: QuizType
    exam_type: str | None = None
    difficulty: str
    total_questions: int
    total_marks: float
    duration_minutes: int | None = None
    is_timed: bool
    status: QuizStatus
    created_at: datetime


class QuizDetailResponse(QuizSummaryResponse):
    questions: list[QuestionStudentResponse] = Field(default_factory=list)


class PracticeStartRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    quiz_id: uuid.UUID | None = None
    mode: Literal[
        "subject",
        "chapter",
        "topic",
        "random",
        "difficult",
        "previously_incorrect",
        "past_paper_mcq",
        "subjective_practice",
    ] = "subject"
    question_count: int = Field(default=10, ge=1, le=50)
    difficulty: DifficultyLevel | None = None
    language: PreferredLanguage | None = None
    is_timed: bool = False
    duration_minutes: int | None = Field(default=None, ge=1, le=240)
    shuffle_questions: bool = True
    shuffle_options: bool = True


class PracticeGenerateAiRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    question_type: QuestionType = QuestionType.MCQ
    difficulty: DifficultyLevel = DifficultyLevel.MEDIUM
    language: PreferredLanguage = PreferredLanguage.ENGLISH
    question_count: int = Field(default=5, ge=1, le=10)
    is_timed: bool = False
    duration_minutes: int | None = Field(default=None, ge=1, le=120)


class MockTestStartRequest(BaseModel):
    quiz_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    title: str | None = Field(default=None, max_length=255)
    mcq_count: int = Field(default=12, ge=0, le=50)
    short_count: int = Field(default=4, ge=0, le=30)
    long_count: int = Field(default=2, ge=0, le=10)
    language: PreferredLanguage | None = None
    duration_minutes: int = Field(default=60, ge=5, le=240)
    shuffle_questions: bool = True
    shuffle_options: bool = True


class AnswerSaveRequest(BaseModel):
    question_id: uuid.UUID
    selected_option_id: uuid.UUID | None = None
    answer_text: str | None = Field(default=None, max_length=10000)
    is_marked_for_review: bool = False
    time_spent_seconds: int = Field(default=0, ge=0, le=86400)


class AnswerSaveResponse(BaseModel):
    attempt_id: uuid.UUID
    question_id: uuid.UUID
    saved: bool
    is_marked_for_review: bool
    remaining_seconds: int | None = None
    attempt_status: AttemptStatus


class AttemptQuestionPublicResponse(BaseModel):
    """Active quiz/mock question payload — STRICTLY excludes is_correct, correct_answer, explanation."""

    question_id: uuid.UUID
    display_order: int
    section_label: str | None = None
    marks: float
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    language: QuestionLanguage
    source_type: QuestionSourceType
    source_year: int | None = None
    has_diagram: bool
    diagram_note: str | None = None
    chapter_title: str | None = None
    topic_name: str | None = None
    options: list[QuestionOptionPublicResponse] = Field(default_factory=list)
    selected_option_id: uuid.UUID | None = None
    answer_text: str | None = None
    is_marked_for_review: bool = False


class QuizAttemptActiveResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_id: uuid.UUID | None = None
    title: str
    attempt_type: AttemptType
    subject_id: uuid.UUID
    subject_name: str
    chapter_title: str | None = None
    is_timed: bool
    duration_limit_seconds: int | None = None
    remaining_seconds: int | None = None
    started_at: datetime
    expires_at: datetime | None = None
    status: AttemptStatus
    total_questions: int
    total_marks: float
    questions: list[AttemptQuestionPublicResponse]


class AttemptSubmitRequest(BaseModel):
    request_indicative_ai_feedback: bool = False


class AttemptSectionPerformanceItem(BaseModel):
    section: str
    total_questions: int
    correct: int
    obtained_marks: float
    total_marks: float


class AttemptTopicPerformanceItem(BaseModel):
    topic_id: uuid.UUID | None = None
    topic_name: str
    chapter_title: str | None = None
    attempted: int
    correct: int
    accuracy_percentage: float


class AttemptQuestionReviewResponse(BaseModel):
    question_id: uuid.UUID
    display_order: int
    section_label: str | None = None
    marks: float
    obtained_marks: float
    question_text: str
    question_type: QuestionType
    source_type: QuestionSourceType
    source_year: int | None = None
    source_book_id: uuid.UUID | None = None
    source_page: int | None = None
    chapter_title: str | None = None
    topic_name: str | None = None
    options: list[QuestionOptionAdminResponse] = Field(default_factory=list)
    selected_option_id: uuid.UUID | None = None
    correct_option_id: uuid.UUID | None = None
    answer_text: str | None = None
    correct_answer_guide: str | None = None
    explanation: str | None = None
    ai_indicative_feedback: str | None = None
    is_correct: bool | None = None


# ---------------------------------------------------------------------------
# Performance Analytics & Recommendations
# ---------------------------------------------------------------------------


class AssessmentRecommendationResponse(BaseModel):
    recommendation_type: Literal[
        "weak_topic", "insufficient_attempts", "revision_needed", "improving"
    ]
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    message: str
    suggested_action: str
    ai_tutor_prompt: str
    can_add_planner_task: bool


class QuizAttemptResultResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_id: uuid.UUID | None = None
    title: str
    attempt_type: AttemptType
    subject_id: uuid.UUID
    subject_name: str
    status: AttemptStatus
    started_at: datetime
    submitted_at: datetime | None = None
    duration_seconds: int
    total_questions: int
    correct_answers: int
    incorrect_answers: int
    unanswered_questions: int
    total_marks: float
    obtained_marks: float
    objective_total_marks: float
    objective_obtained_marks: float
    percentage: float
    mcq_accuracy_percentage: float
    has_subjective_questions: bool
    section_performance: list[AttemptSectionPerformanceItem]
    topic_performance: list[AttemptTopicPerformanceItem]
    questions: list[AttemptQuestionReviewResponse]
    recommendations: list[AssessmentRecommendationResponse]


class AssessmentHistoryItemResponse(BaseModel):
    attempt_id: uuid.UUID
    title: str
    attempt_type: AttemptType
    subject_id: uuid.UUID
    subject_name: str
    chapter_title: str | None = None
    total_questions: int
    correct_answers: int
    incorrect_answers: int
    obtained_marks: float
    total_marks: float
    percentage: float
    status: AttemptStatus
    started_at: datetime
    submitted_at: datetime | None = None


class AssessmentPerformanceOverviewResponse(BaseModel):
    total_quizzes_attempted: int
    total_mock_tests_attempted: int
    total_questions_practiced: int
    average_mcq_accuracy: float
    highest_quiz_percentage: float
    recent_attempts: list[AssessmentHistoryItemResponse]


class SubjectAssessmentPerformanceResponse(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    questions_attempted: int
    correct_answers: int
    incorrect_answers: int
    accuracy_percentage: float
    attempts_count: int
    recent_percentage: float | None = None
    trend: Literal["improving", "stable", "declining", "insufficient_data"]


class ChapterAssessmentPerformanceResponse(BaseModel):
    chapter_id: uuid.UUID
    chapter_title: str
    subject_id: uuid.UUID
    subject_name: str
    questions_attempted: int
    correct_answers: int
    accuracy_percentage: float
    weak_topics_count: int
    last_practiced_at: datetime | None = None
    recommended_action: str


class TopicAssessmentPerformanceResponse(BaseModel):
    topic_id: uuid.UUID | None = None
    topic_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    subject_id: uuid.UUID
    subject_name: str
    total_attempted: int
    correct_answers: int
    incorrect_answers: int
    accuracy_percentage: float
    classification: Literal["weak", "improving", "strong", "insufficient_attempts"]
    min_attempts_required: int
    last_attempted_at: datetime | None = None


class ScheduleRevisionTaskRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_name: str | None = Field(default=None, max_length=200)
    task_type: Literal["revision", "practice"] = "revision"
    estimated_duration_minutes: int = Field(default=30, ge=15, le=120)


class ScheduleRevisionTaskResponse(BaseModel):
    created: bool
    task_id: uuid.UUID
    task_title: str
    scheduled_date: str
    message: str
