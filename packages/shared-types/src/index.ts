export type UserRole = "student" | "admin";

export type StudyMedium = "english" | "urdu";

export type PreferredLanguage = "english" | "urdu" | "roman_urdu";

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  onboarding_completed: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  user: User;
  token_type: "cookie" | "bearer";
  expires_in: number;
  access_token?: string | null;
  refresh_token?: string | null;
}

export interface RegisterRequest {
  full_name: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface ForgotPasswordResponse {
  message: string;
  email_delivery_configured: boolean;
  dev_reset_token?: string | null;
}

export interface EducationBoard {
  id: string;
  name: string;
  code: string;
  authority_type: string;
  is_active: boolean;
}

export interface AcademicSession {
  id: string;
  name: string;
  start_date: string | null;
  end_date: string | null;
  is_active: boolean;
}

export interface AcademicClass {
  id: string;
  name: string;
  grade_number: number;
  is_active: boolean;
}

export interface Subject {
  id: string;
  class_id: string;
  board_id: string | null;
  name: string;
  code: string | null;
  is_active: boolean;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  board_id: string;
  class_id: string;
  academic_session_id: string | null;
  board: EducationBoard;
  academic_class: AcademicClass;
  academic_session: AcademicSession | null;
  medium: StudyMedium;
  preferred_language: PreferredLanguage;
  target_marks: number | null;
  daily_study_minutes: number | null;
  exam_date: string | null;
  onboarding_completed: boolean;
  subjects: Subject[];
  created_at: string;
  updated_at: string;
}

export interface StudentOnboardingRequest {
  board_id: string;
  class_id: string;
  academic_session_id: string;
  medium: StudyMedium;
  preferred_language: PreferredLanguage;
  subject_ids: string[];
  daily_study_minutes: number;
  target_marks?: number | null;
  exam_date?: string | null;
}

export interface StudentProfileUpdateRequest {
  full_name?: string;
  board_id?: string;
  class_id?: string;
  academic_session_id?: string | null;
  medium?: StudyMedium;
  preferred_language?: PreferredLanguage;
  subject_ids?: string[];
  daily_study_minutes?: number | null;
  target_marks?: number | null;
  exam_date?: string | null;
}

export interface StudentDashboardData {
  first_name: string;
  full_name: string;
  email: string;
  onboarding_completed: boolean;
  profile_completion_percentage: number;
  academic_class: AcademicClass;
  board: EducationBoard;
  academic_session: AcademicSession | null;
  medium: StudyMedium;
  preferred_language: PreferredLanguage;
  daily_study_minutes: number | null;
  target_marks: number | null;
  exam_date: string | null;
  days_until_exam: number | null;
  subjects: Subject[];
}

export interface ClassStudentCount {
  class_id: string;
  class_name: string;
  grade_number: number;
  student_count: number;
}

export interface AdminStudentSummary {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
  is_verified: boolean;
  onboarding_completed: boolean;
  class_name: string | null;
  board_name: string | null;
  session_name: string | null;
  subjects_count: number;
  created_at: string;
}

export interface AdminDashboardStats {
  total_students: number;
  active_students: number;
  onboarded_students: number;
  total_boards: number;
  active_boards: number;
  total_classes: number;
  total_sessions: number;
  total_subjects: number;
  students_by_class: ClassStudentCount[];
  recent_students: AdminStudentSummary[];
}

export interface ApiErrorPayload {
  detail?: string | Array<{ loc?: Array<string | number>; msg: string }>;
  message?: string;
}

// =============================================================================
// Phase 2: Educational CMS & Digital Library Types
// =============================================================================

export type ContentStatus = "draft" | "pending_review" | "published" | "archived";

export type ContentLanguage = "english" | "urdu";

export type CopyrightStatus =
  | "official_open"
  | "licensed"
  | "public_domain"
  | "permission_granted"
  | "pending_verification";

export type MaterialType =
  | "chapter_notes"
  | "study_guide"
  | "important_questions"
  | "solved_exercises"
  | "revision_notes"
  | "other";

export type ExamType = "annual" | "supplementary" | "other";

export type PaperType = "objective" | "subjective" | "combined";

export type ResourceType =
  | "book"
  | "learning_material"
  | "past_paper"
  | "model_paper"
  | "pairing_scheme";

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ContentMetadataBase {
  id: string;
  title: string;
  board_id: string;
  class_id: string;
  subject_id: string;
  board_name: string;
  class_name: string;
  subject_name: string;
  language: ContentLanguage;
  original_filename: string;
  file_size: number;
  mime_type: string;
  file_url: string;
  source_name: string | null;
  source_url: string | null;
  copyright_status: CopyrightStatus;
  attribution: string | null;
  download_allowed: boolean;
  status: ContentStatus;
  uploaded_by: string;
  uploaded_by_name: string | null;
  published_by: string | null;
  published_at: string | null;
  created_at: string;
  updated_at: string;
  is_bookmarked?: boolean;
  bookmark_id?: string | null;
}

export interface BookItem extends ContentMetadataBase {
  description: string | null;
  academic_session_id: string | null;
  session_name: string | null;
  edition: string | null;
  publisher: string | null;
  author: string | null;
  total_pages: number | null;
  cover_url: string | null;
  chapters_count: number;
}

export interface ChapterItem {
  id: string;
  book_id: string;
  book_title?: string | null;
  title: string;
  chapter_number: string;
  description: string | null;
  start_page: number | null;
  end_page: number | null;
  display_order: number;
  is_active: boolean;
  materials_count: number;
  created_at: string;
  updated_at: string;
}

export interface LearningMaterialItem extends ContentMetadataBase {
  description: string | null;
  material_type: MaterialType;
  chapter_id: string | null;
  chapter_title: string | null;
  chapter_number: string | null;
  book_id: string | null;
  academic_session_id: string | null;
  session_name: string | null;
}

export interface PastPaperItem extends ContentMetadataBase {
  exam_year: number;
  exam_type: ExamType;
  session: string | null;
  paper_type: PaperType;
  total_marks: number | null;
  duration_minutes: number | null;
}

export interface ModelPaperItem extends ContentMetadataBase {
  academic_session_id: string | null;
  session_name: string | null;
  paper_type: PaperType;
  total_marks: number | null;
  duration_minutes: number | null;
}

export interface PairingSchemeItem extends ContentMetadataBase {
  academic_session_id: string | null;
  session_name: string | null;
  scheme_year: number;
  description: string | null;
  is_verified: boolean;
  cover_url?: string | null;
}

export interface BookmarkItem {
  id: string;
  resource_type: ResourceType;
  resource_id: string;
  title: string;
  subtitle: string;
  subject_name: string;
  board_name: string;
  class_name: string;
  language: ContentLanguage;
  file_url: string;
  cover_url?: string | null;
  download_allowed: boolean;
  created_at: string;
}

export interface LibrarySubjectCard {
  subject_id: string;
  subject_name: string;
  subject_code: string | null;
  books_count: number;
  materials_count: number;
  past_papers_count: number;
  model_papers_count: number;
  pairing_schemes_count: number;
}

export interface LibraryResourceSummary {
  resource_type: ResourceType;
  id: string;
  title: string;
  subtitle: string;
  board_id: string;
  board_name: string;
  class_id: string;
  class_name: string;
  subject_id: string;
  subject_name: string;
  language: ContentLanguage;
  file_url: string;
  cover_url?: string | null;
  download_allowed: boolean;
  published_at: string | null;
  is_bookmarked: boolean;
  bookmark_id: string | null;
}

export interface StudentLibraryOverview {
  student_first_name: string;
  board: EducationBoard;
  academic_class: AcademicClass;
  academic_session: AcademicSession | null;
  subject_cards: LibrarySubjectCard[];
  featured_books: BookItem[];
  recent_resources: LibraryResourceSummary[];
  bookmarks_count: number;
}

export interface ContentDistributionItem {
  id: string;
  name: string;
  total_count: number;
  published_count: number;
}

export interface AdminContentStatistics {
  total_books: number;
  total_chapters: number;
  total_learning_materials: number;
  total_past_papers: number;
  total_model_papers: number;
  total_pairing_schemes: number;
  published_count: number;
  draft_count: number;
  pending_review_count: number;
  archived_count: number;
  storage_provider: string;
  max_upload_size_mb: number;
  distribution_by_class: ContentDistributionItem[];
  distribution_by_subject: ContentDistributionItem[];
}

export interface AdminContentSummaryItem {
  resource_type: ResourceType;
  id: string;
  title: string;
  board_name: string;
  class_name: string;
  subject_name: string;
  session_name: string | null;
  language: ContentLanguage;
  status: ContentStatus;
  source_name: string | null;
  copyright_status: CopyrightStatus;
  attribution: string | null;
  file_url: string;
  uploaded_by_name: string | null;
  created_at: string;
  updated_at: string;
  published_at: string | null;
}

export interface ContentAuditLogItem {
  id: string;
  resource_type: string;
  resource_id: string;
  action: string;
  actor_name: string | null;
  details: string | null;
  created_at: string;
}

export interface AdminRecentContentResponse {
  recently_uploaded: AdminContentSummaryItem[];
  recently_updated: AdminContentSummaryItem[];
  recent_audit_logs: ContentAuditLogItem[];
}

// =============================================================================
// Phase 3: Personalized Dashboard, Smart Study Planner & Progress Tracking
// =============================================================================

export type WeekdayKey = "mon" | "tue" | "wed" | "thu" | "fri" | "sat" | "sun";

export type RevisionFrequency = "spaced_1_3_7" | "daily" | "every_3_days" | "weekly";

export type StudyPlanStatus = "active" | "paused" | "completed" | "archived";

export type StudyTaskType = "learning" | "revision" | "practice" | "reading";

export type StudyTaskStatus = "pending" | "in_progress" | "completed" | "skipped" | "rescheduled";

export type StudySessionStatus = "active" | "paused" | "completed" | "interrupted";

export type ChapterProgressStatus = "not_started" | "in_progress" | "completed";

export type DailyGoalStatus = "not_started" | "in_progress" | "achieved" | "missed";

export type NotificationType =
  | "upcoming_task"
  | "overdue_task"
  | "daily_goal"
  | "revision_reminder"
  | "exam_approaching";

export interface PrioritySubjectConfig {
  subject_id: string;
  subject_name?: string;
  priority_level: number;
  self_estimated_difficulty: number;
}

export interface StudyPreferences {
  id: string;
  student_id: string;
  daily_target_minutes: number;
  preferred_start_time: string;
  preferred_end_time: string;
  preferred_session_minutes: number;
  break_duration_minutes: number;
  study_days: WeekdayKey[];
  revision_frequency: RevisionFrequency;
  timezone: string;
  exam_date: string | null;
  min_streak_minutes: number;
  notifications_enabled: boolean;
  priority_subjects: PrioritySubjectConfig[];
  created_at: string;
  updated_at: string;
}

export interface StudyPreferencesUpdateRequest {
  daily_target_minutes: number;
  preferred_start_time: string;
  preferred_end_time: string;
  preferred_session_minutes: number;
  break_duration_minutes: number;
  study_days: WeekdayKey[];
  revision_frequency: RevisionFrequency;
  timezone?: string;
  exam_date?: string | null;
  min_streak_minutes?: number;
  notifications_enabled?: boolean;
  priority_subjects: Array<{
    subject_id: string;
    priority_level: number;
    self_estimated_difficulty: number;
  }>;
}

export interface SubjectPriorityBreakdown {
  subject_id: string;
  subject_name: string;
  priority_score: number;
  weakness_score: number;
  difficulty_score: number;
  urgency_score: number;
  revision_score: number;
  is_initial_estimate: boolean;
  explanation: string;
}

export interface StudyPlanTaskItem {
  id: string;
  study_plan_id: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  chapter_number: string | null;
  book_id: string | null;
  related_materials_count: number;
  task_title: string;
  task_description: string | null;
  task_type: StudyTaskType;
  scheduled_date: string;
  start_time: string | null;
  end_time: string | null;
  estimated_duration_minutes: number;
  actual_duration_minutes: number;
  priority_score: number;
  priority_reason: string | null;
  status: StudyTaskStatus;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface StudyPlanItem {
  id: string;
  student_id: string;
  title: string;
  start_date: string;
  end_date: string;
  exam_date: string | null;
  daily_target_minutes: number;
  preferred_session_minutes: number;
  break_duration_minutes: number;
  generation_method: string;
  status: StudyPlanStatus;
  feasibility_warning: string | null;
  plan_summary: string | null;
  total_tasks: number;
  completed_tasks: number;
  priority_breakdown: SubjectPriorityBreakdown[];
  tasks: StudyPlanTaskItem[];
  created_at: string;
  updated_at: string;
}

export interface StudyPlanSummaryItem {
  id: string;
  title: string;
  start_date: string;
  end_date: string;
  exam_date: string | null;
  daily_target_minutes: number;
  status: StudyPlanStatus;
  total_tasks: number;
  completed_tasks: number;
  feasibility_warning: string | null;
  created_at: string;
}

export interface StudySessionItem {
  id: string;
  study_plan_task_id: string | null;
  task_title: string | null;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  chapter_number: string | null;
  started_at: string;
  last_resumed_at: string | null;
  paused_at: string | null;
  ended_at: string | null;
  elapsed_active_seconds: number;
  duration_seconds: number;
  status: StudySessionStatus;
  notes: string | null;
  created_at: string;
}

export interface DailyGoalItem {
  id: string | null;
  goal_date: string;
  target_minutes: number;
  completed_minutes: number;
  remaining_minutes: number;
  target_tasks: number;
  completed_tasks: number;
  remaining_tasks: number;
  completion_percentage: number;
  status: DailyGoalStatus;
}

export interface StreakSummary {
  current_streak: number;
  longest_streak: number;
  total_active_days: number;
  qualifying_threshold_minutes: number;
  timezone: string;
  studied_today: boolean;
}

export interface SubjectProgressItem {
  subject_id: string;
  subject_name: string;
  subject_code: string | null;
  canonical_book_id: string | null;
  canonical_book_title: string | null;
  total_chapters: number;
  completed_chapters: number;
  in_progress_chapters: number;
  pending_chapters: number;
  completion_percentage: number;
  total_study_minutes: number;
  last_studied_at: string | null;
  needs_attention: boolean;
  attention_reason: string | null;
}

export interface ChapterProgressItem {
  chapter_id: string;
  book_id: string;
  book_title: string;
  subject_id: string;
  subject_name: string;
  chapter_number: string;
  chapter_title: string;
  start_page: number | null;
  end_page: number | null;
  status: ChapterProgressStatus;
  completion_percentage: number;
  total_study_minutes: number;
  completed_manually: boolean;
  estimated_minutes_override: number | null;
  last_studied_at: string | null;
  completed_at: string | null;
}

export interface DailyStudyPoint {
  date: string;
  label: string;
  minutes: number;
  target_minutes: number;
  sessions_count: number;
}

export interface StudyTimeAnalytics {
  last_7_days: DailyStudyPoint[];
  weekly_total_minutes: number;
  monthly_total_minutes: number;
  average_daily_minutes_7d: number;
  subject_study_time: Array<{
    subject_id: string;
    subject_name: string;
    total_minutes: number;
    share_percentage: number;
  }>;
}

export interface TaskAnalytics {
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  in_progress_tasks: number;
  skipped_tasks: number;
  rescheduled_tasks: number;
  completion_rate_percentage: number;
}

export interface SubjectAnalyticsResponse {
  subjects: SubjectProgressItem[];
  most_studied_subject: string | null;
  least_studied_subject: string | null;
  subjects_requiring_attention: SubjectProgressItem[];
  methodology_note: string;
}

export interface StudentNotificationItem {
  id: string;
  title: string;
  message: string;
  notification_type: NotificationType;
  related_task_id: string | null;
  scheduled_at: string;
  read_at: string | null;
  created_at: string;
}

export interface PersonalizedDashboardResponse {
  greeting: string;
  first_name: string;
  full_name: string;
  current_local_date: string;
  academic_class: AcademicClass;
  board: EducationBoard;
  academic_session: AcademicSession | null;
  medium: StudyMedium;
  preferred_language: PreferredLanguage;
  selected_subjects: Subject[];
  exam_date: string | null;
  days_until_exam: number | null;
  daily_goal: DailyGoalItem;
  streak: StreakSummary;
  active_plan: StudyPlanSummaryItem | null;
  active_session: StudySessionItem | null;
  today_tasks: StudyPlanTaskItem[];
  upcoming_tasks: StudyPlanTaskItem[];
  overdue_tasks: StudyPlanTaskItem[];
  revision_tasks: StudyPlanTaskItem[];
  subject_progress: SubjectProgressItem[];
  unread_notifications_count: number;
  recent_notifications: StudentNotificationItem[];
}


// =============================================================================
// Phase 4: AI Tutor, Textbook-Based RAG, Multilingual Q&A & Knowledge Base
// =============================================================================

export type DocumentProcessingStatus =
  | "pending"
  | "extracting"
  | "OCR_processing"
  | "chunking"
  | "embedding"
  | "indexed"
  | "failed"
  | "needs_review";

export type AiMessageRole = "user" | "assistant" | "system";

export type AiResponseStatus =
  | "completed"
  | "insufficient_evidence"
  | "provider_error";

export type AiGroundingStatus =
  | "textbook_grounded"
  | "partially_grounded"
  | "general_fallback"
  | "insufficient_evidence"
  | "not_applicable";

export type AiTutorMode =
  | "explain"
  | "beginner"
  | "chapter_summary"
  | "numerical"
  | "examples"
  | "key_terms";

export type AiFeedbackType =
  | "helpful"
  | "not_helpful"
  | "incorrect"
  | "irrelevant"
  | "missing_explanation"
  | "not_understandable"
  | "missing_textbook_reference";

export interface AiMessageSourceItem {
  id: string;
  resource_type: string;
  resource_id: string;
  resource_title: string;
  book_id: string | null;
  chapter_id: string | null;
  chapter_title: string | null;
  page_start: number | null;
  page_end: number | null;
  relevance_score: number;
  snippet: string | null;
  open_url: string | null;
}

export interface AiMessageFeedbackItem {
  id: string;
  message_id: string;
  feedback_type: AiFeedbackType;
  optional_comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface AiMessageItem {
  id: string;
  conversation_id: string;
  role: AiMessageRole;
  content: string;
  tutor_mode: AiTutorMode;
  response_language: PreferredLanguage;
  grounding_status: AiGroundingStatus;
  response_status: AiResponseStatus;
  follow_up_suggestions: string[];
  token_usage: number | null;
  model_name: string | null;
  sources: AiMessageSourceItem[];
  student_feedback: AiMessageFeedbackItem | null;
  created_at: string;
}

export interface AiConversationSummary {
  id: string;
  title: string;
  subject_id: string | null;
  subject_name: string | null;
  chapter_id: string | null;
  chapter_title: string | null;
  preferred_language: PreferredLanguage;
  message_count: number;
  last_message_preview: string | null;
  last_message_at: string;
  created_at: string;
}

export interface AiConversationDetail {
  id: string;
  title: string;
  board_id: string;
  class_id: string;
  subject_id: string | null;
  subject_name: string | null;
  chapter_id: string | null;
  chapter_title: string | null;
  preferred_language: PreferredLanguage;
  messages: AiMessageItem[];
  created_at: string;
  updated_at: string;
  last_message_at: string;
}

export interface AiSendMessageResponse {
  conversation_id: string;
  user_message: AiMessageItem;
  assistant_message: AiMessageItem;
}

export interface AiTutorContextResponse {
  student_name: string;
  first_name: string;
  board: EducationBoard;
  academic_class: AcademicClass;
  preferred_language: PreferredLanguage;
  subjects: Subject[];
  indexed_books_count: number;
  indexed_chunks_count: number;
  suggested_questions: string[];
}

export interface AdminKbStatisticsResponse {
  total_published_resources: number;
  indexed_resources: number;
  pending_resources: number;
  processing_resources: number;
  failed_resources: number;
  needs_review_resources: number;
  disabled_resources: number;
  total_chunks: number;
  last_indexing_activity: string | null;
  embedding_provider: string;
  embedding_model: string;
  llm_provider: string;
  llm_model: string;
  feedback_summary: Record<string, number>;
}

export interface AdminKbResourceItem {
  resource_id: string;
  resource_type: string;
  title: string;
  board_name: string;
  class_name: string;
  subject_name: string;
  session_name: string | null;
  content_status: string;
  processing_status: DocumentProcessingStatus;
  ai_enabled: boolean;
  current_version: number;
  chunk_count: number;
  total_pages: number;
  extracted_pages: number;
  ocr_pages: number;
  last_indexed_at: string | null;
  last_error: string | null;
  quality_notes: string | null;
}

export interface AdminKbJobItem {
  id: string;
  document_version: number;
  job_status: DocumentProcessingStatus;
  error_message: string | null;
  retry_count: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface AdminKbChapterMappingItem {
  chapter_id: string | null;
  chapter_title: string;
  page_start: number | null;
  page_end: number | null;
  chunk_count: number;
}

export interface AdminKbResourceDetail extends AdminKbResourceItem {
  embedding_model: string | null;
  file_sha256: string | null;
  extracted_preview: string | null;
  chapter_mapping: AdminKbChapterMappingItem[];
  recent_jobs: AdminKbJobItem[];
}


// =============================================================================
// Phase 5: Past Paper Intelligence, Question Bank, Quizzes, Mock Exams & Performance
// =============================================================================

export type PastPaperProcessingStatus =
  | "pending"
  | "extracting"
  | "OCR_processing"
  | "segmenting"
  | "classifying"
  | "mapping"
  | "needs_review"
  | "verified"
  | "failed";

export type QuestionType =
  | "mcq"
  | "short_answer"
  | "long_answer"
  | "numerical"
  | "fill_in_blank"
  | "true_false"
  | "matching"
  | "other";

export type DifficultyLevel = "easy" | "medium" | "hard";

export type QuestionLanguage = "english" | "urdu" | "roman_urdu" | "mixed";

export type QuestionSourceType =
  | "past_paper"
  | "admin_created"
  | "ai_generated"
  | "teacher_created";

export type VerificationStatus = "pending" | "verified" | "rejected" | "archived";

export type QuizType =
  | "chapter_quiz"
  | "topic_quiz"
  | "subject_practice"
  | "past_paper_quiz"
  | "mock_exam"
  | "ai_practice";

export type QuizStatus = "draft" | "published" | "archived";

export type AttemptType =
  | "practice"
  | "chapter_quiz"
  | "topic_quiz"
  | "past_paper_mcq"
  | "ai_generated_practice"
  | "subjective_practice"
  | "mock_exam";

export type AttemptStatus = "in_progress" | "submitted" | "expired";

export interface TopicItem {
  id: string;
  subject_id: string;
  subject_name?: string | null;
  chapter_id: string;
  chapter_title?: string | null;
  topic_name: string;
  description: string | null;
  display_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface QuestionOptionPublic {
  id: string;
  option_text: string;
  option_label: string;
  display_order: number;
}

export interface QuestionOptionAdmin extends QuestionOptionPublic {
  is_correct: boolean;
}

export interface QuestionSourceItem {
  id: string;
  past_paper_id: string;
  past_paper_title: string | null;
  exam_year: number | null;
  source_question_number: string | null;
  source_page: number | null;
  source_section: string | null;
  marks: number | null;
}

export interface QuestionAdminItem {
  id: string;
  board_id: string;
  board_name: string;
  class_id: string;
  class_name: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  topic_id: string | null;
  topic_name: string | null;
  suggested_chapter_id: string | null;
  suggested_chapter_title: string | null;
  suggested_topic_id: string | null;
  suggested_topic_name: string | null;
  mapping_confidence: number | null;
  mapping_method: string | null;
  question_text: string;
  question_type: QuestionType;
  difficulty_level: DifficultyLevel;
  marks: number | null;
  language: QuestionLanguage;
  explanation: string | null;
  correct_answer: string | null;
  has_diagram: boolean;
  diagram_note: string | null;
  source_type: QuestionSourceType;
  source_paper_id: string | null;
  source_year: number | null;
  source_page: number | null;
  source_section: string | null;
  source_question_number: string | null;
  source_book_id: string | null;
  verification_status: VerificationStatus;
  is_active: boolean;
  options: QuestionOptionAdmin[];
  sources: QuestionSourceItem[];
  created_at: string;
  updated_at: string;
}

export interface PastPaperProcessingStatusResponse {
  past_paper_id: string;
  past_paper_title: string;
  exam_year: number;
  board_name: string;
  class_name: string;
  subject_name: string;
  job_id: string | null;
  status: PastPaperProcessingStatus;
  total_pages: number;
  extracted_pages: number;
  ocr_pages: number;
  extracted_questions_count: number;
  verified_questions_count: number;
  retry_count: number;
  error_message: string | null;
  quality_notes: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface AdminPastPaperAnalysisDashboard {
  total_past_papers: number;
  processed_papers: number;
  awaiting_review_papers: number;
  failed_jobs: number;
  total_extracted_questions: number;
  verified_questions: number;
  subject_distribution: Array<{ subject_name: string; question_count: number }>;
  year_distribution: Array<{ exam_year: number; paper_count: number; question_count: number }>;
  papers: PastPaperProcessingStatusResponse[];
}

export interface TopicFrequencyItem {
  topic_id: string | null;
  topic_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  appearances: number;
  papers_with_topic: number;
  paper_coverage_percentage: number;
  years_found: number[];
  question_types: string[];
  total_verified_marks: number | null;
  average_marks_per_paper: number | null;
  historical_label: string;
}

export interface PastPaperAnalysisOverview {
  board_name: string;
  class_name: string;
  subject_id: string | null;
  subject_name: string | null;
  papers_analyzed: number;
  verified_questions_analyzed: number;
  year_from: number | null;
  year_to: number | null;
  data_limitation_note: string | null;
  accuracy_disclaimer: string;
  top_topics: TopicFrequencyItem[];
  chapter_distribution: Array<{
    chapter_id: string | null;
    chapter_title: string;
    question_count: number;
    share_percentage: number;
  }>;
  yearly_trends: Array<{
    exam_year: number;
    paper_count: number;
    question_count: number;
  }>;
  question_types: Array<{
    question_type: string;
    count: number;
    share_percentage: number;
  }>;
  supporting_papers: Array<{
    id: string;
    title: string;
    exam_year: number;
    exam_type: string;
    verified_questions_count: number;
  }>;
}

export interface QuizSummaryItem {
  id: string;
  title: string;
  description: string | null;
  board_id: string;
  board_name: string;
  class_id: string;
  class_name: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  topic_id: string | null;
  topic_name: string | null;
  quiz_type: QuizType;
  exam_type: string | null;
  difficulty: string;
  total_questions: number;
  total_marks: number;
  duration_minutes: number | null;
  is_timed: boolean;
  status: QuizStatus;
  created_at: string;
}

export interface AttemptQuestionPublic {
  question_id: string;
  display_order: number;
  section_label: string | null;
  marks: number;
  question_text: string;
  question_type: QuestionType;
  difficulty_level: DifficultyLevel;
  language: QuestionLanguage;
  source_type: QuestionSourceType;
  source_year: number | null;
  has_diagram: boolean;
  diagram_note: string | null;
  chapter_title: string | null;
  topic_name: string | null;
  options: QuestionOptionPublic[];
  selected_option_id: string | null;
  answer_text: string | null;
  is_marked_for_review: boolean;
}

export interface QuizAttemptActiveResponse {
  attempt_id: string;
  quiz_id: string | null;
  title: string;
  attempt_type: AttemptType;
  subject_id: string;
  subject_name: string;
  chapter_title: string | null;
  is_timed: boolean;
  duration_limit_seconds: number | null;
  remaining_seconds: number | null;
  started_at: string;
  expires_at: string | null;
  status: AttemptStatus;
  total_questions: number;
  total_marks: number;
  questions: AttemptQuestionPublic[];
}

export interface AttemptQuestionReviewItem {
  question_id: string;
  display_order: number;
  section_label: string | null;
  marks: number;
  obtained_marks: number;
  question_text: string;
  question_type: QuestionType;
  source_type: QuestionSourceType;
  source_year: number | null;
  source_book_id: string | null;
  source_page: number | null;
  chapter_title: string | null;
  topic_name: string | null;
  options: QuestionOptionAdmin[];
  selected_option_id: string | null;
  correct_option_id: string | null;
  answer_text: string | null;
  correct_answer_guide: string | null;
  explanation: string | null;
  ai_indicative_feedback: string | null;
  is_correct: boolean | null;
}

export interface QuizAttemptResultResponse {
  attempt_id: string;
  quiz_id: string | null;
  title: string;
  attempt_type: AttemptType;
  subject_id: string;
  subject_name: string;
  status: AttemptStatus;
  started_at: string;
  submitted_at: string | null;
  duration_seconds: number;
  total_questions: number;
  correct_answers: number;
  incorrect_answers: number;
  unanswered_questions: number;
  total_marks: number;
  obtained_marks: number;
  objective_total_marks: number;
  objective_obtained_marks: number;
  percentage: number;
  mcq_accuracy_percentage: number;
  has_subjective_questions: boolean;
  section_performance: Array<{
    section: string;
    total_questions: number;
    correct: number;
    obtained_marks: number;
    total_marks: number;
  }>;
  topic_performance: Array<{
    topic_id: string | null;
    topic_name: string;
    chapter_title: string | null;
    attempted: number;
    correct: number;
    accuracy_percentage: number;
  }>;
  questions: AttemptQuestionReviewItem[];
  recommendations: AssessmentRecommendationItem[];
}

export interface AssessmentPerformanceOverview {
  total_quizzes_attempted: number;
  total_mock_tests_attempted: number;
  total_questions_practiced: number;
  average_mcq_accuracy: number;
  highest_quiz_percentage: number;
  recent_attempts: AssessmentHistoryItem[];
}

export interface AssessmentHistoryItem {
  attempt_id: string;
  title: string;
  attempt_type: AttemptType;
  subject_id: string;
  subject_name: string;
  chapter_title: string | null;
  total_questions: number;
  correct_answers: number;
  incorrect_answers: number;
  obtained_marks: number;
  total_marks: number;
  percentage: number;
  status: AttemptStatus;
  started_at: string;
  submitted_at: string | null;
}

export interface SubjectAssessmentPerformance {
  subject_id: string;
  subject_name: string;
  questions_attempted: number;
  correct_answers: number;
  incorrect_answers: number;
  accuracy_percentage: number;
  attempts_count: number;
  recent_percentage: number | null;
  trend: "improving" | "stable" | "declining" | "insufficient_data";
}

export interface ChapterAssessmentPerformance {
  chapter_id: string;
  chapter_title: string;
  subject_id: string;
  subject_name: string;
  questions_attempted: number;
  correct_answers: number;
  accuracy_percentage: number;
  weak_topics_count: number;
  last_practiced_at: string | null;
  recommended_action: string;
}

export interface TopicAssessmentPerformance {
  topic_id: string | null;
  topic_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  subject_id: string;
  subject_name: string;
  total_attempted: number;
  correct_answers: number;
  incorrect_answers: number;
  accuracy_percentage: number;
  classification: "weak" | "improving" | "strong" | "insufficient_attempts";
  min_attempts_required: number;
  last_attempted_at: string | null;
}

export interface AssessmentRecommendationItem {
  recommendation_type: "weak_topic" | "insufficient_attempts" | "revision_needed" | "improving";
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  topic_id: string | null;
  topic_name: string | null;
  message: string;
  suggested_action: string;
  ai_tutor_prompt: string;
  can_add_planner_task: boolean;
}


// =============================================================================
// Phase 6: Fun Learning, Flashcards, Gamification, Streaks, Leaderboards & Recs
// =============================================================================

export type PointsTransactionType =
  | "award"
  | "achievement_bonus"
  | "streak_bonus"
  | "admin_reversal";

export type AchievementCategory =
  | "study"
  | "quiz"
  | "flashcard"
  | "consistency"
  | "learning";

export type AchievementCriteriaType =
  | "study_sessions_count"
  | "quizzes_completed"
  | "quiz_perfect_score"
  | "flashcards_reviewed"
  | "streak_days"
  | "daily_challenges_completed"
  | "fun_activities_completed"
  | "subject_mastery";

export type FunActivityType =
  | "quick_quiz"
  | "word_challenge"
  | "match_following"
  | "true_false"
  | "formula_challenge"
  | "daily_challenge";

export type FunActivityStatus = "draft" | "published" | "archived";
export type FunAttemptStatus = "in_progress" | "completed";

export type FlashcardVisibility = "shared" | "personal";
export type FlashcardSourceType = "admin_created" | "ai_generated" | "student_created";
export type FlashcardStatus = "draft" | "pending_review" | "published" | "archived";
export type FlashcardRating = "again" | "difficult" | "good" | "easy";
export type FlashcardMasteryStatus = "new" | "learning" | "reviewing" | "mastered";

export type RecommendationType =
  | "weak_topic"
  | "revision"
  | "practice"
  | "study_plan"
  | "strength";

export type RecommendationPriority = "high" | "medium" | "low";
export type RecommendationStatus = "pending" | "completed" | "dismissed";

export interface GamificationRuleItem {
  id: string;
  activity_type: string;
  title: string;
  description: string | null;
  points: number;
  daily_limit: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PointsTransactionItem {
  id: string;
  student_id: string;
  student_name?: string | null;
  points: number;
  transaction_type: PointsTransactionType;
  source_type: string;
  source_id: string | null;
  description: string;
  reversed_transaction_id: string | null;
  is_reversed?: boolean;
  audit_reason: string | null;
  created_at: string;
}

export interface AchievementItem {
  id: string;
  code: string;
  name: string;
  description: string;
  icon: string;
  category: AchievementCategory;
  criteria_type: AchievementCriteriaType;
  criteria_config: Record<string, number | string>;
  points_reward: number;
  is_active: boolean;
  unlocked: boolean;
  unlocked_at: string | null;
  points_awarded: number | null;
}

export interface GamificationStreakSummary {
  current_streak: number;
  longest_streak: number;
  total_active_days: number;
  last_activity_date: string | null;
  timezone: string;
  active_days_this_week: number;
  weekly_calendar: Array<{
    date: string;
    day_label: string;
    events_count: number;
    is_active: boolean;
  }>;
}

export interface GamificationSummaryResponse {
  total_points: number;
  points_today: number;
  points_this_week: number;
  points_this_month: number;
  unlocked_achievements_count: number;
  total_achievements_count: number;
  flashcards_due_count: number;
  pending_recommendations_count: number;
  daily_challenge_completed_today: boolean;
  streak: GamificationStreakSummary;
  recent_achievements: AchievementItem[];
  recent_transactions: PointsTransactionItem[];
}

export interface FunActivitySummaryItem {
  id: string;
  title: string;
  description: string | null;
  activity_type: FunActivityType;
  subject_id: string;
  subject_name: string;
  class_id: string | null;
  class_name: string | null;
  topic_id: string | null;
  topic_name: string | null;
  difficulty: string;
  question_count: number;
  estimated_minutes: number;
  source_type: string;
  status: FunActivityStatus;
  is_daily_challenge: boolean;
  challenge_date: string | null;
  completed_by_student: boolean;
}

export interface FunActivityPublicItem {
  item_id: string;
  prompt: string;
  item_type: string;
  options?: string[];
  left_terms?: string[];
  right_terms?: string[];
  hint?: string | null;
  diagram_id?: string | null;
}

export interface FunActivityAttemptActive {
  attempt_id: string;
  activity_id: string | null;
  activity_type: FunActivityType;
  title: string;
  subject_id: string;
  subject_name: string;
  difficulty: string;
  language?: string;
  total_items: number;
  status: FunAttemptStatus;
  started_at: string;
  items: FunActivityPublicItem[];
}

export interface FunActivityFeedbackItem {
  item_id: string;
  prompt: string;
  student_answer: string | Record<string, string> | null;
  correct_answer: string | Record<string, string>;
  is_correct: boolean;
  explanation: string | null;
}

export interface FunActivitySubmitResult {
  attempt_id: string;
  activity_type: FunActivityType;
  title: string;
  subject_name: string;
  total_items: number;
  correct_items: number;
  score_percentage: number;
  points_awarded: number;
  newly_unlocked_achievements: AchievementItem[];
  streak: GamificationStreakSummary;
  feedback: FunActivityFeedbackItem[];
  completed_at: string;
}

export interface FunActivityHistoryItem {
  attempt_id: string;
  activity_id: string | null;
  activity_type: FunActivityType;
  title: string;
  subject_name: string;
  difficulty: string;
  total_items: number;
  correct_items: number;
  score_percentage: number;
  points_awarded: number;
  status: FunAttemptStatus;
  started_at: string;
  completed_at: string | null;
}

export interface DailyChallengeSummary {
  challenge_date: string;
  available: boolean;
  completed_today: boolean;
  title: string;
  description: string;
  language?: string;
  question_count: number;
  reward_points: number;
  activity_id: string | null;
  message: string | null;
}

export interface FlashcardItem {
  id: string;
  deck_id: string;
  question: string;
  answer: string;
  explanation: string | null;
  difficulty: string;
  source_reference: string | null;
  source_book_id: string | null;
  source_page: number | null;
  source_type: FlashcardSourceType;
  status: FlashcardStatus;
  review_count: number;
  difficulty_rating: FlashcardRating | null;
  is_favorite: boolean;
  last_reviewed_at: string | null;
  next_review_at: string | null;
  mastery_status: FlashcardMasteryStatus;
  is_due: boolean;
}

export interface FlashcardDeckSummary {
  id: string;
  title: string;
  description: string | null;
  class_id: string;
  class_name: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  topic_id: string | null;
  topic_name: string | null;
  visibility: FlashcardVisibility;
  source_type: FlashcardSourceType;
  status: FlashcardStatus;
  total_cards: number;
  due_cards: number;
  mastered_cards: number;
  created_at: string;
}

export interface FlashcardDeckDetail extends FlashcardDeckSummary {
  cards: FlashcardItem[];
}

export interface FlashcardProgressSummary {
  total_cards_tracked: number;
  due_now: number;
  mastered_count: number;
  learning_count: number;
  favorites_count: number;
  total_reviews: number;
}

export interface FlashcardReviewResponse {
  flashcard_id: string;
  review_count: number;
  difficulty_rating: FlashcardRating;
  interval_days: number;
  last_reviewed_at: string;
  next_review_at: string;
  mastery_status: FlashcardMasteryStatus;
  points_awarded: number;
  newly_unlocked_achievements: AchievementItem[];
}

export interface LeaderboardEntryItem {
  rank: number;
  student_id: string;
  display_name: string;
  points: number;
  achievements_count: number;
  current_streak: number;
  is_current_student: boolean;
}

export interface LeaderboardPreferenceItem {
  display_name: string | null;
  is_visible: boolean;
}

export interface LeaderboardResponse {
  period: "weekly" | "monthly" | "all_time";
  board_name: string;
  class_name: string;
  session_name: string | null;
  leaderboard_enabled: boolean;
  total_participants: number;
  entries: LeaderboardEntryItem[];
  current_student_entry: LeaderboardEntryItem | null;
  current_student_preference: LeaderboardPreferenceItem;
  notice: string | null;
}

export interface StudentRecommendationCard {
  id: string;
  recommendation_type: RecommendationType;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  topic_id: string | null;
  topic_name: string | null;
  title: string;
  explanation: string;
  reason: string;
  priority: RecommendationPriority;
  suggested_action: string;
  related_resource_url: string | null;
  status: RecommendationStatus;
  created_at: string;
  completed_at: string | null;
}

export interface AdminLeaderboardSettings {
  leaderboard_enabled: boolean;
  weekly_enabled: boolean;
  monthly_enabled: boolean;
  all_time_enabled: boolean;
  min_participants_to_display: number;
}

// =============================================================================
// Content Bulk Import, Coverage Analytics & Admin AI Feedback Review
// =============================================================================

export interface BulkImportRowResult {
  row_number: number;
  content_type: string;
  title: string;
  document_filename: string;
  outcome: "imported" | "duplicate" | "failed";
  resource_id: string | null;
  publication_status: string | null;
  message: string;
}

export interface BulkImportResponse {
  total_rows: number;
  imported_count: number;
  duplicate_count: number;
  failed_count: number;
  rows: BulkImportRowResult[];
}

export interface ContentCoverageGapItem {
  board_id: string;
  board_name: string;
  class_id: string;
  class_name: string;
  subject_id: string;
  subject_name: string;
  textbooks_count: number;
  past_papers_count: number;
  model_papers_count: number;
  pairing_schemes_count: number;
  missing_types: string[];
}

export interface AdminContentCoverageAnalytics {
  total_textbooks: number;
  published_textbooks: number;
  pending_verification: number;
  total_past_papers: number;
  total_model_papers: number;
  total_pairing_schemes: number;
  failed_processing_jobs: number;
  indexed_resources_count: number;
  pending_indexing_count: number;
  total_syllabus_slots: number;
  slots_missing_textbooks: number;
  slots_missing_past_papers: number;
  coverage_gaps: ContentCoverageGapItem[];
}

export interface AdminAiFeedbackItem {
  id: string;
  message_id: string;
  conversation_id: string;
  feedback_type: AiFeedbackType;
  optional_comment: string | null;
  response_language: PreferredLanguage;
  tutor_mode: AiTutorMode;
  grounding_status: AiGroundingStatus;
  assistant_preview: string;
  created_at: string;
}
