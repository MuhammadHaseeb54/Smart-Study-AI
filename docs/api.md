# SmartStudy AI — API v1 Reference

Base URL: `http://localhost:8000/api/v1`

Interactive OpenAPI documentation is automatically served at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Authentication Strategy

The API supports both Web and Mobile clients securely from the same endpoints:

| Client | Header | Access Token | Refresh Token |
|---|---|---|---|
| **Web (Next.js)** | `X-Client-Type: web` + `withCredentials: true` | HttpOnly cookie (`smartstudy_access_token`) | HttpOnly cookie (`smartstudy_refresh_token`, scoped to `/api/v1/auth`) |
| **Mobile (Expo)** | `X-Client-Type: mobile` | Returned in JSON; stored in memory and sent via `Authorization: Bearer <token>` | Returned in JSON; stored in `expo-secure-store` |

- Passwords are hashed with **Argon2id** (`argon2-cffi`).
- Refresh tokens are **single-use rotated** and hashed with SHA-256 in the `refresh_tokens` table.
- Replay of an already-rotated/revoked refresh token revokes the entire token family immediately.
- Password hashes are never returned by any endpoint.

---

## System Health

### `GET /health`
Returns service, database connectivity, and Redis status.

---

## 1. Authentication Endpoints (`/api/v1/auth`)

### `POST /api/v1/auth/register`
Registers a new `student` account (public admin registration is never allowed).

Request:
```json
{
  "full_name": "Student Name",
  "email": "student@example.com",
  "password": "StrongPassword123"
}
```
Password rules: minimum 8 characters, at least 1 uppercase letter, 1 lowercase letter, and 1 digit.

Response (`201 Created`):
```json
{
  "user": {
    "id": "uuid",
    "full_name": "Student Name",
    "email": "student@example.com",
    "role": "student",
    "is_active": true,
    "is_verified": false,
    "onboarding_completed": false,
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z"
  },
  "token_type": "cookie",
  "expires_in": 900,
  "access_token": null,
  "refresh_token": null
}
```

### `POST /api/v1/auth/login`
Authenticates a student or admin.
```json
{
  "email": "student@example.com",
  "password": "StrongPassword123",
  "remember_me": true
}
```

### `POST /api/v1/auth/refresh`
Rotates the refresh token (read from HttpOnly cookie or JSON body `{"refresh_token": "..."}`) and issues a new short-lived access token.

### `POST /api/v1/auth/logout`
Revokes the active refresh token family and clears HttpOnly auth cookies.

### `GET /api/v1/auth/me` *(Protected)*
Returns the currently authenticated user profile and `onboarding_completed` flag.

### `POST /api/v1/auth/forgot-password`
Creates a 30-minute single-use password reset token. Sends via SMTP when `SMTP_HOST` is configured; in `development` without SMTP, returns `dev_reset_token` for local verification.

### `POST /api/v1/auth/reset-password`
Consumes the reset token, updates the Argon2 password hash, and revokes existing refresh sessions.

### `POST /api/v1/auth/change-password` *(Protected)*
Verifies `current_password`, updates to `new_password`, and revokes active sessions.

---

## 2. Academic Configuration Endpoints (`/api/v1/academics`)

- `GET /api/v1/academics/boards` — Active Punjab education boards.
- `GET /api/v1/academics/classes` — Active classes ordered by `grade_number` (`Class 8`, `Class 9`, `Class 10`).
- `GET /api/v1/academics/sessions` — Active academic sessions.
- `GET /api/v1/academics/subjects?class_id={uuid}&board_id={uuid}` — Active subjects applicable to the class and optional board (returns both common curriculum subjects with `board_id=null` and board-specific subjects matching `board_id`).

---

## 3. Student Endpoints (`/api/v1/students`) — Role: `student`

### `POST /api/v1/students/onboarding`
Completes student academic onboarding with full server-side validation (verifying active board, active class, active session, and that every selected subject belongs to the selected class and board configuration).

```json
{
  "board_id": "uuid",
  "class_id": "uuid",
  "academic_session_id": "uuid",
  "medium": "english",
  "preferred_language": "roman_urdu",
  "subject_ids": ["uuid-1", "uuid-2"],
  "daily_study_minutes": 90,
  "target_marks": 510,
  "exam_date": "2027-03-15"
}
```

### `GET /api/v1/students/profile`
Returns the student's saved academic profile, board, class, session, and selected subjects.

### `PUT /api/v1/students/profile`
Updates student name, board, class, session, medium, preferred language, selected subjects, daily study time, target marks, and exam date with the same integrity validation.

### `GET /api/v1/students/dashboard`
Returns first-name greeting, academic info, daily study goal, target marks, live `days_until_exam` countdown (when `exam_date` is set), `profile_completion_percentage`, and selected subjects.

### `GET /api/v1/students/subjects`
Returns the student's selected subjects.

---

## 4. Admin Endpoints (`/api/v1/admin`) — Role: `admin`

All routes require `role == "admin"`. Student tokens receive `403 Forbidden`.

- `GET /api/v1/admin/stats` — Platform metrics (`total_students`, `active_students`, `onboarded_students`, `students_by_class`, boards/classes/sessions/subjects counts, `recent_students`).
- `GET /api/v1/admin/students?search=&class_id=&onboarding_completed=` — Filtered student directory.
- `PATCH /api/v1/admin/students/{student_user_id}/status` — Activate/deactivate a student account.
- **Boards CRUD**: `GET`, `POST`, `PUT /{id}`, `DELETE /{id}` at `/api/v1/admin/boards`
- **Classes CRUD**: `GET`, `POST`, `PUT /{id}`, `DELETE /{id}` at `/api/v1/admin/classes`
- **Sessions CRUD**: `GET`, `POST`, `PUT /{id}`, `DELETE /{id}` at `/api/v1/admin/sessions`
- **Subjects CRUD**: `GET`, `POST`, `PUT /{id}`, `DELETE /{id}` at `/api/v1/admin/subjects`

---

## 5. Phase 2: Educational CMS & Digital Library Endpoints

Students only ever receive `published` resources; attempting to open or download `draft`, `pending_review`, or `archived` resources as a student returns `404 Not Found`. Internal storage keys are never exposed in responses.

### Books & Chapters
- `GET /api/v1/books` — Paginated textbook listing with `search` (matches title, description, or chapter title), `board_id`, `class_id`, `subject_id`, `academic_session_id`, `language`, and admin-only `status` filter.
- `GET /api/v1/books/{book_id}` — Textbook details.
- `GET /api/v1/books/{book_id}/chapters` — Ordered chapters for a textbook.
- `GET /api/v1/books/{book_id}/file?download=0|1` — Authenticated PDF streaming (or S3 signed redirect). Rate-limited and visibility-checked.
- `GET /api/v1/books/{book_id}/cover` — Authenticated cover image streaming.
- `GET /api/v1/chapters?book_id=&search=` — Searchable chapter listing.
- **Admin**: `POST /api/v1/admin/books` (multipart PDF + optional cover), `PATCH /api/v1/admin/books/{book_id}`, `POST /api/v1/admin/books/{book_id}/submit-review`, `POST /api/v1/admin/books/{book_id}/publish`, `POST /api/v1/admin/books/{book_id}/archive`, `DELETE /api/v1/admin/books/{book_id}`.
- **Admin Chapters**: `POST /api/v1/admin/chapters`, `PATCH /api/v1/admin/chapters/{chapter_id}`, `PATCH /api/v1/admin/chapters/reorder`, `DELETE /api/v1/admin/chapters/{chapter_id}?force=false`.

### Learning Materials, Past Papers, Model Papers & Pairing Schemes
Each collection supports paginated read, detail, authenticated PDF streaming (`/file`), and Admin multipart upload, edit, submit-review, publish, archive, and draft/archived delete:
- `/api/v1/learning-materials` & `/api/v1/admin/learning-materials`
- `/api/v1/past-papers` & `/api/v1/admin/past-papers`
- `/api/v1/model-papers` & `/api/v1/admin/model-papers`
- `/api/v1/pairing-schemes` & `/api/v1/admin/pairing-schemes`

### Student Digital Library & Bookmarks
- `GET /api/v1/library/overview` *(Role: student)* — Profile-scoped subject cards with live DB resource counts, featured textbooks, recently published resources, and bookmark count.
- `GET /api/v1/library/search` — Server-side paginated unified search across all 5 resource types.
- `GET /api/v1/bookmarks` *(Role: student)* — Current student's saved bookmarks.
- `POST /api/v1/bookmarks` *(Role: student)* — Bookmark a published resource (prevents duplicates).
- `DELETE /api/v1/bookmarks/{bookmark_id}` *(Role: student)* — Remove current student's bookmark (IDOR-protected).

### Admin Content Statistics & Review
- `GET /api/v1/admin/content/statistics` — Live DB counts by resource type, lifecycle status, class distribution, subject distribution, and storage provider metadata.
- `GET /api/v1/admin/content/recent` — Recently uploaded, recently updated, and latest 20 content audit log events.
- `GET /api/v1/admin/content/pending-review?include_drafts=true` — Centralized review queue across all content types.

---

## 6. Phase 3: Smart Study Planner, Sessions, Progress, Analytics & Notifications — Role: `student`

All Phase 3 endpoints enforce strict student ownership (`student_id == current_student.id`). Unauthenticated requests return `401 Unauthorized`; admin accounts receive `403 Forbidden`; accessing another student's resource returns `404 Not Found`.

### Study Preferences
- `GET /api/v1/study-preferences` — Returns (or auto-initializes from profile) the student's schedule window, daily target, session/break lengths, active study days, revision frequency, timezone (`Asia/Karachi` default), exam date, streak threshold, and per-subject priorities/difficulties.
- `PUT /api/v1/study-preferences` — Validates `end_time > start_time`, `daily_target_minutes <= study_window`, valid IANA timezone, and subject membership, and keeps `student_profiles.daily_study_minutes` & `exam_date` synchronized.

### Study Plans & Tasks
- `POST /api/v1/study-plans/generate` — Generates a deterministic rule-based study plan (`rule_based_v1`), archives prior active/paused plans while preserving history and already-completed tasks, and returns priority breakdowns + optional `feasibility_warning`.
- `GET /api/v1/study-plans/active` — Current active or paused plan with priority breakdowns and ordered tasks.
- `GET /api/v1/study-plans` — Historical study plan summaries.
- `GET /api/v1/study-plans/{plan_id}` — Detailed view of a specific study plan.
- `POST /api/v1/study-plans/{plan_id}/pause` & `POST /api/v1/study-plans/{plan_id}/resume` — Pause or resume a plan.
- `POST /api/v1/study-plans/{plan_id}/regenerate-day` — Regenerates non-completed tasks for a single date without overwriting completed/in-progress work or creating time overlaps.
- `GET /api/v1/study-tasks/today` — Tasks scheduled for the student's local calendar date.
- `PATCH /api/v1/study-tasks/{task_id}` — Update task fields with overlap rejection (`409 Conflict`).
- `POST /api/v1/study-tasks/{task_id}/complete` — Mark task completed and sync daily goal.
- `POST /api/v1/study-tasks/{task_id}/skip` — Mark task skipped.
- `POST /api/v1/study-tasks/{task_id}/reschedule` — Move task to another date/slot (auto-finds next free slot if times omitted; rejects overlapping explicit slots with `409 Conflict`).

### Study Sessions (Server-Verified Timer)
- `POST /api/v1/study-sessions/start` — Starts an active session (blocks duplicate active/paused sessions with `409 Conflict`).
- `GET /api/v1/study-sessions/active` — Returns the currently active or paused session with server-computed `elapsed_active_seconds`.
- `POST /api/v1/study-sessions/{session_id}/pause` & `POST /api/v1/study-sessions/{session_id}/resume` — Freezes/resumes active accumulation so paused intervals are never counted.
- `POST /api/v1/study-sessions/{session_id}/finish` — Computes final server-side `duration_seconds`, logs notes, updates linked task actual minutes (optionally marking task complete), updates `student_daily_goals`, and increments chapter study minutes without auto-completing the chapter.
- `GET /api/v1/study-sessions` — Student's study session history.

### Daily Goals & Streaks
- `GET /api/v1/daily-goals/today` — Today's daily goal calculated from actual recorded sessions and scheduled tasks.
- `PATCH /api/v1/daily-goals/today` — Adjust today's target minutes.
- `GET /api/v1/daily-goals/history?days=30` — Historical daily goal progress.

### Academic Progress Tracking
- `GET /api/v1/progress/subjects` — Subject completion percentages computed from one canonical published textbook per subject (excluding drafts/archived/duplicate editions).
- `GET /api/v1/progress/chapters?subject_id=` — Chapter-level progress, timer minutes, and manual completion status.
- `PATCH /api/v1/progress/chapters/{chapter_id}` — Update chapter progress percentage, status, or custom planner duration estimate.
- `POST /api/v1/progress/chapters/{chapter_id}/complete` — Manually marks a chapter completed (`completed_manually=true`) and automatically schedules deduplicated spaced revision tasks in the active study plan.

### Analytics & Personalized Dashboard
- `GET /api/v1/analytics/dashboard` — Unified personalized dashboard payload (greeting, profile context, daily goal, streak, active plan/session, today/upcoming/overdue/revision tasks, subject progress, unread reminders).
- `GET /api/v1/analytics/study-time` — Last 7 days daily series, weekly/monthly totals, daily average, and subject time distribution.
- `GET /api/v1/analytics/subjects` — Subject activity, most/least studied subjects, attention flags, and transparent methodology note.
- `GET /api/v1/analytics/tasks` — Task counts and completion rate.
- `GET /api/v1/analytics/streaks` — Timezone-aware `current_streak`, `longest_streak`, `total_active_days`, and qualifying threshold.

### Notifications & Reminders
- `GET /api/v1/notifications?unread_only=false` — Refreshes deduplicated in-app reminders (upcoming task, overdue task, daily goal, due revision, approaching exam <=14 days) and returns the student's reminders.
- `POST /api/v1/notifications/{notification_id}/read` — Marks one reminder read.
- `POST /api/v1/notifications/read-all` — Marks all unread reminders read.

---

## 7. Phase 4: AI Tutor (RAG) & Admin Knowledge Base Endpoints

### Student AI Tutor (`/api/v1/ai-tutor`) — Role: `student`
All student AI endpoints enforce strict ownership (`student_id`), live Phase 2 publication checks, board/class/subject filtering from authenticated DB records, and per-user sliding-window rate limiting.
- `GET /api/v1/ai-tutor/context` — Student academic context, enrolled subjects, live indexed resource/chunk counts, and language-tailored suggested questions.
- `POST /api/v1/ai-tutor/conversations` — Create a new private conversation.
- `GET /api/v1/ai-tutor/conversations` — List current student's persistent conversations.
- `GET /api/v1/ai-tutor/conversations/{conversation_id}` — Fetch full conversation detail with messages, structured sources, and student feedback.
- `PATCH /api/v1/ai-tutor/conversations/{conversation_id}` — Rename conversation or update subject/chapter/language context.
- `DELETE /api/v1/ai-tutor/conversations/{conversation_id}` — Delete own conversation.
- `POST /api/v1/ai-tutor/conversations/{conversation_id}/messages` — Run hybrid retrieval + RAG answer generation across modes (`explain`, `beginner`, `chapter_summary`, `numerical`, `examples`, `key_terms`) and languages (`english`, `urdu`, `roman_urdu`). Returns verifiable `sources` with `/dashboard/library/books/{book_id}?page={page_start}` deep links and contextual `follow_up_suggestions`. Propagates `503 Service Unavailable` cleanly on external provider failures without fabricating answers.
- `GET /api/v1/ai-tutor/conversations/{conversation_id}/messages` — Retrieve ordered messages for a conversation.
- `POST /api/v1/ai-tutor/explain`, `POST /api/v1/ai-tutor/summarize`, `POST /api/v1/ai-tutor/numerical-explanation`, `POST /api/v1/ai-tutor/follow-up` — Specialized educational action endpoints.
- `POST /api/v1/ai-tutor/messages/{message_id}/feedback` — Upsert student rating (`helpful`, `not_helpful`, `incorrect`, `not_understandable`, `missing_textbook_reference`) + optional comment.

### Admin AI Knowledge Base (`/api/v1/admin/ai-knowledge-base`) — Role: `admin`
- `GET /api/v1/admin/ai-knowledge-base/statistics` — Indexing counts, total vector chunks, active embedding/LLM providers, last indexing activity, and aggregated student feedback counts.
- `GET /api/v1/admin/ai-knowledge-base/resources?processing_status=&include_unpublished=false` — List published educational PDFs and their indexing states.
- `GET /api/v1/admin/ai-knowledge-base/resources/{resource_id}` — Detailed inspection including extracted text preview, chapter-to-page chunk mapping, quality notes, extraction errors, and recent job history.
- `POST /api/v1/admin/ai-knowledge-base/resources/{resource_id}/index` (`202 Accepted`) — Queue non-blocking background indexing for a published PDF (rejects unpublished drafts with `400`).
- `POST /api/v1/admin/ai-knowledge-base/resources/{resource_id}/retry` (`202 Accepted`) — Retry failed indexing job in background.
- `POST /api/v1/admin/ai-knowledge-base/resources/{resource_id}/reprocess` (`202 Accepted`) — Bump document version and atomically swap chunks without creating duplicates.
- `PATCH /api/v1/admin/ai-knowledge-base/resources/{resource_id}/toggle` — Disable or re-enable AI retrieval access for a resource (`ai_enabled`).

---

## Phase 5: Past Paper Intelligence, Question Bank, Practice Quizzes, Mock Exams & Assessment Analytics

### Admin Past Paper Processing (`/api/v1/admin/past-papers`) — Role: `admin`
- `GET /api/v1/admin/past-papers/analysis-dashboard` — Overview stats, year/subject distributions, and per-paper extraction/verification status.
- `POST /api/v1/admin/past-papers/{paper_id}/process` (`202 Accepted`) — Queue background question extraction for a published past paper PDF (`400` if unpublished).
- `POST /api/v1/admin/past-papers/{paper_id}/retry-processing` (`202 Accepted`) — Retry extraction job in background.
- `GET /api/v1/admin/past-papers/{paper_id}/processing-status` — Inspect latest extraction job state (`pending`, `extracting`, `OCR_processing`, `segmenting`, `classifying`, `mapping`, `needs_review`, `verified`, `failed`), page counts, extracted/verified counts, and quality notes.
- `GET /api/v1/admin/past-papers/{paper_id}/extracted-questions` — Review extracted questions (with suggested chapter/topic mappings and diagram warnings) before verification.

### Historical Past Paper Analysis (`/api/v1/past-paper-analysis`) — Auth Required
- `GET /api/v1/past-paper-analysis/overview` — Factual historical summary strictly over published past papers & verified linked questions, including `papers_analyzed`, `year_from`/`year_to`, `data_limitation_note`, and transparent `accuracy_disclaimer`.
- `GET /api/v1/past-paper-analysis/topic-frequency` — Per-topic historical appearances, paper coverage %, years found, question types, verified marks (null when absent), and descriptive labels.
- `GET /api/v1/past-paper-analysis/chapter-distribution` — Chapter share of verified past paper questions.
- `GET /api/v1/past-paper-analysis/yearly-trends` — Year-wise paper and verified question counts.
- `GET /api/v1/past-paper-analysis/question-types` — Distribution of MCQ, short answer, long answer, and numerical questions.

### Syllabus Topics & Question Bank (`/api/v1/topics`, `/api/v1/questions`, `/api/v1/admin/questions`)
- `GET /api/v1/topics`, `GET /api/v1/topics/{topic_id}`, `GET /api/v1/subjects/{subject_id}/topics` — List/inspect syllabus topics.
- `POST /api/v1/admin/topics`, `PATCH /api/v1/admin/topics/{topic_id}`, `DELETE /api/v1/admin/topics/{topic_id}` — Admin topic CRUD.
- `GET /api/v1/questions`, `GET /api/v1/questions/{question_id}` — Student-safe verified question browser (profile-scoped; strictly strips `is_correct` and `correct_answer`).
- `GET /api/v1/admin/questions`, `GET /api/v1/admin/questions/{question_id}`, `POST /api/v1/admin/questions`, `PATCH /api/v1/admin/questions/{question_id}`, `DELETE /api/v1/admin/questions/{question_id}` — Full Admin Question Bank management.
- `POST /api/v1/admin/questions/{question_id}/verify` — Verify & publish question (enforces >=2 MCQ options and exactly 1 correct option; optional `accept_suggested_mapping`).
- `POST /api/v1/admin/questions/{question_id}/reject`, `POST /api/v1/admin/questions/{question_id}/archive`, `POST /api/v1/admin/questions/{question_id}/sources` — Verification lifecycle & multi-paper source linking.

### Quizzes, Practice Sessions & Timed Mock Examinations
- `GET /api/v1/admin/quizzes`, `POST /api/v1/admin/quizzes`, `PATCH /api/v1/admin/quizzes/{quiz_id}`, `POST /api/v1/admin/quizzes/{quiz_id}/publish` — Admin quiz & mock exam authoring and publishing.
- `GET /api/v1/quizzes`, `GET /api/v1/quizzes/{quiz_id}`, `GET /api/v1/mock-tests` — Student discovery of published syllabus quizzes and mock exams.
- `POST /api/v1/practice/start` — Start practice/quiz attempt across 8 modes (`subject`, `chapter`, `topic`, `random`, `difficult`, `previously_incorrect`, `past_paper_mcq`, `subjective_practice`) or published `quiz_id`. Never returns answer keys.
- `POST /api/v1/practice/generate` — Rate-limited RAG-grounded AI practice generation strictly from indexed published textbooks; items labeled `ai_generated` and stored `pending` admin verification.
- `GET /api/v1/practice/{attempt_id}`, `POST /api/v1/practice/{attempt_id}/answers`, `POST /api/v1/practice/{attempt_id}/submit`, `GET /api/v1/practice/{attempt_id}/result` — Active session state, answer persistence, server-side scoring (`409` on duplicate submit), and post-submission review (`400` before submit).
- `POST /api/v1/mock-tests/start`, `GET /api/v1/mock-tests/{attempt_id}`, `POST /api/v1/mock-tests/{attempt_id}/answers`, `POST /api/v1/mock-tests/{attempt_id}/submit`, `GET /api/v1/mock-tests/{attempt_id}/result` — Multi-section timed mock examinations with server-side `expires_at` enforcement.

### Student Assessment Performance & Planner Integration (`/api/v1/assessment`) — Role: `student`
- `GET /api/v1/assessment/performance` — Completed quiz/mock counts, questions practiced, average MCQ accuracy, highest percentage, and recent attempts.
- `GET /api/v1/assessment/subjects`, `GET /api/v1/assessment/chapters`, `GET /api/v1/assessment/topics` — Subject trends, chapter accuracy, and topic mastery respecting `ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS`.
- `GET /api/v1/assessment/history` — Filterable attempt history.
- `GET /api/v1/assessment/recommendations` — Actionable revision recommendations with AI Tutor prompts and planner task flags.
- `POST /api/v1/assessment/recommendations/schedule-task` — Creates a deduplicated Revision/Practice task directly inside the student's active Phase 3 Study Planner.

---

## Phase 6: Fun Learning, Flashcards, Gamification, Streaks, Leaderboards & Recommendations

### Student Fun Learning Activities & Daily Challenge (`/api/v1/activities`) — Role: `student`
- `GET /api/v1/activities` — Filterable published educational activities scoped to the student's class & subjects (`quick_quiz`, `word_challenge`, `match_following`, `true_false`, `formula_challenge`, `daily_challenge`). Strips answer keys.
- `GET /api/v1/activities/daily-challenge` — Today's deterministic Daily Challenge status and completion state (1 eligible reward/day).
- `POST /api/v1/activities/daily-challenge/start` (`201 Created`) — Start today's Daily Challenge attempt.
- `POST /api/v1/activities/quick-challenge/start` (`201 Created`) — Dynamically assemble a 5-question Quick Quiz challenge from verified Question Bank MCQs.
- `POST /api/v1/activities/{activity_id}/start` (`201 Created`) — Start an attempt for a published curated activity.
- `POST /api/v1/activities/{activity_id}/submit` — Server-side answer validation, scoring, points/streak/achievement awards, and duplicate-submit protection (`409 Conflict`). Rate limited.
- `GET /api/v1/activities/history` — Recent completed and in-progress fun activity attempts.

### Student Interactive Flashcards & Spaced Repetition (`/api/v1/flashcards`) — Role: `student`
- `GET /api/v1/flashcards/decks` — List accessible published shared decks and the student's own personal decks (strictly enforcing deck visibility ownership).
- `POST /api/v1/flashcards/decks` (`201 Created`) — Create a personal flashcard deck with initial cards.
- `POST /api/v1/flashcards/decks/generate-ai` (`201 Created`) — Rate-limited generation of a personal textbook-grounded flashcard deck reusing Phase 4 `RetrievalService`.
- `GET /api/v1/flashcards/decks/{deck_id}` — Inspect deck cards along with current student spaced-repetition progress and favorite flags.
- `GET /api/v1/flashcards/due` — Ordered queue of flashcards currently due for review.
- `GET /api/v1/flashcards/progress` — Aggregated student flashcard mastery statistics (`total_cards_tracked`, `due_now`, `mastered_count`, `learning_count`, `favorites_count`, `total_reviews`).
- `POST /api/v1/flashcards/{flashcard_id}/review` — Record spaced-repetition rating (`again`, `difficult`, `good`, `easy`), compute `next_review_at` and `mastery_status`, award daily-capped points, update streak, and evaluate achievements.
- `POST /api/v1/flashcards/{flashcard_id}/favorite` — Toggle bookmark/favorite flag on a flashcard.

### Student Gamification Summary, Points Ledger, Streaks & Achievements (`/api/v1/gamification`) — Role: `student`
- `GET /api/v1/gamification/summary` — Real totals (`total_points`, `points_today`, `points_this_week`, `points_this_month`), unlocked badge counts, due flashcards, pending recommendations, timezone-aware streak calendar, recent badges, and recent ledger entries.
- `GET /api/v1/gamification/points-history` — Student's immutable `points_transactions` history.
- `GET /api/v1/gamification/achievements` — All active platform achievements annotated with the student's real unlock state and timestamp.
- `GET /api/v1/gamification/streak` — Timezone-aware (`StudentStudyPreference.timezone` or `Asia/Karachi`) learning streak summary with 7-day calendar (login events excluded).

### Privacy-Aware Cohort Leaderboards (`/api/v1/leaderboards`) — Role: `student`
- `GET /api/v1/leaderboards/weekly`, `GET /api/v1/leaderboards/monthly`, `GET /api/v1/leaderboards/all-time` — Strictly compares students in the same `(board_id, class_id, academic_session_id)` cohort; excludes hidden profiles (`is_visible=false`); never returns email addresses; handles tied ranks consistently; returns honest `notice` when disabled or below `min_participants_to_display`.
- `PUT /api/v1/leaderboards/preferences` — Update optional display nickname and `is_visible` opt-out toggle.

### Personalized Learning Recommendations (`/api/v1/recommendations`) — Role: `student`
- `GET /api/v1/recommendations` — Refreshes deterministic rule-based recommendations from real Phase 3/5/6 signals (weak topics strictly requiring `>= ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS`, due flashcards/revisions, repeated mistake practice, declining-trend study plans, and strength reinforcement) with deduplication.
- `POST /api/v1/recommendations/{rec_id}/complete` — Mark recommendation completed.
- `POST /api/v1/recommendations/{rec_id}/dismiss` — Dismiss recommendation.
- `POST /api/v1/recommendations/{rec_id}/add-to-study-plan` — Schedule recommendation directly into the student's active Phase 3 Study Planner.

### Admin Gamification, Activities, Flashcards & Leaderboard Management (`/api/v1/admin/...`) — Role: `admin`
- `GET /api/v1/admin/gamification/overview` — Real platform engagement metrics (total points awarded, active streaks, unlocked achievements, published activities/decks, recent audit-ready transactions).
- `GET /api/v1/admin/gamification/rules`, `POST /api/v1/admin/gamification/rules`, `PUT /api/v1/admin/gamification/rules/{rule_id}` — Manage points award values, daily caps, and active flags.
- `GET /api/v1/admin/achievements`, `POST /api/v1/admin/achievements`, `PUT /api/v1/admin/achievements/{achievement_id}` — Create and configure achievement badge criteria and bonus rewards.
- `GET /api/v1/admin/points-transactions`, `POST /api/v1/admin/points-transactions/{tx_id}/reverse` — Audit points ledger and create auditable offsetting reversal entries (`admin_reversal` + `ContentAuditLog`; prevents double reversal).
- `GET /api/v1/admin/activities`, `POST /api/v1/admin/activities`, `PUT /api/v1/admin/activities/{activity_id}`, `DELETE /api/v1/admin/activities/{activity_id}` — Manage curated fun learning activities and Daily Challenges.
- `GET /api/v1/admin/flashcards/decks`, `POST /api/v1/admin/flashcards/decks`, `PUT /api/v1/admin/flashcards/decks/{deck_id}`, `POST /api/v1/admin/flashcards/decks/{deck_id}/cards` — Manage official shared flashcard decks and publication workflow.
- `GET /api/v1/admin/leaderboard-settings`, `PUT /api/v1/admin/leaderboard-settings` — Enable/disable global/periodic leaderboards and configure `min_participants_to_display`.
