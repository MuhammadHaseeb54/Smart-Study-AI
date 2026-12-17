# SmartStudy AI — Database Schema & Entity Relationships

SmartStudy AI uses **PostgreSQL 16 with `pgvector`** in production (and supports SQLite locally for development/unit tests) via **SQLAlchemy 2** and **Alembic**.

- **Total Tables**: **58** (57 application tables + `alembic_version`)
- **Primary Keys**: UUID across all domain entities
- **Timestamps**: UTC timezone-aware (`DateTime(timezone=True)`)
- **Migrations**: 7 sequential, non-destructive Alembic revisions (`0001_initial_phase1` → `0007_phase7_performance_indexes`)
- **Rule**: Tables are never auto-created at application startup (`alembic upgrade head` is mandatory).

---

## 1. Entity Relationship Overview

```mermaid
erDiagram
    users ||--o| student_profiles : "has profile"
    users ||--o{ refresh_tokens : "sessions"
    users ||--o{ password_reset_tokens : "resets"

    education_boards ||--o{ student_profiles : "board"
    classes ||--o{ student_profiles : "class"
    academic_sessions ||--o{ student_profiles : "session"
    classes ||--o{ subjects : "curriculum"
    education_boards ||--o{ subjects : "optional board override"

    student_profiles ||--o{ student_subjects : "enrolls"
    subjects ||--o{ student_subjects : "enrolled in"

    books ||--o{ chapters : "contains"
    chapters ||--o{ topics : "organizes"
    books ||--o{ learning_materials : "optional ref"
    chapters ||--o{ learning_materials : "optional ref"
    education_boards ||--o{ books : "board"
    classes ||--o{ books : "class"
    subjects ||--o{ books : "subject"
    education_boards ||--o{ past_papers : "board"
    education_boards ||--o{ model_papers : "board"
    education_boards ||--o{ pairing_schemes : "board"

    ai_indexed_resources ||--o{ document_processing_jobs : "runs"
    ai_indexed_resources ||--o{ document_chunks : "stores VECTOR(384)"
    student_profiles ||--o{ ai_conversations : "owns"
    ai_conversations ||--o{ ai_messages : "contains"
    ai_messages ||--o{ ai_message_sources : "cites"
    ai_messages ||--o{ ai_message_feedback : "rated"

    student_profiles ||--o| student_study_preferences : "configures"
    student_profiles ||--o{ study_plans : "generates"
    study_plans ||--o{ study_plan_tasks : "schedules"
    student_profiles ||--o{ study_sessions : "tracks"
    student_profiles ||--o{ student_chapter_progress : "mastery"
    student_profiles ||--o{ student_daily_goals : "daily targets"
    student_profiles ||--o{ student_notifications : "reminders"

    past_papers ||--o{ past_paper_processing_jobs : "extracts"
    questions ||--o{ question_options : "choices"
    questions ||--o{ question_sources : "appears in"
    past_papers ||--o{ question_sources : "source"
    quizzes ||--o{ quiz_questions : "includes"
    student_profiles ||--o{ quiz_attempts : "attempts"
    quiz_attempts ||--o{ student_answers : "submits"
    student_profiles ||--o{ student_topic_performance : "topic accuracy"

    student_profiles ||--o{ points_transactions : "immutable ledger"
    student_profiles ||--o{ student_achievements : "unlocks"
    achievements ||--o{ student_achievements : "awarded"
    student_profiles ||--o{ learning_activity_events : "qualifying days"
    student_profiles ||--o| student_streaks : "streak"
    student_profiles ||--o| leaderboard_preferences : "privacy"
    fun_learning_activities ||--o{ fun_activity_attempts : "played"
    flashcard_decks ||--o{ flashcards : "contains"
    student_profiles ||--o{ student_flashcard_progress : "spaced repetition"
    student_profiles ||--o{ student_recommendations : "next steps"
```

---

## 2. Table Inventory by Migration Phase

| Migration | Tables Added | Key Constraints & Indexes |
|---|---|---|
| `0001_initial_phase1` | `users`, `refresh_tokens`, `password_reset_tokens`, `education_boards`, `academic_sessions`, `classes`, `subjects`, `student_profiles`, `student_subjects` | Unique `users.email`, unique `student_subjects(student_id, subject_id)`, SHA-256 `token_hash` unique indexes, FK cascades. |
| `0002_phase2_cms_library` | `books`, `chapters`, `learning_materials`, `past_papers`, `model_papers`, `pairing_schemes`, `student_bookmarks`, `content_audit_logs` | Composite academic filter indexes `(board_id, class_id, subject_id, status)`, unique `(student_id, resource_type, resource_id)` bookmarks, audit log index. |
| `0003_phase3_planner_progress` | `student_study_preferences`, `student_priority_subjects`, `study_plans`, `study_plan_tasks`, `study_sessions`, `student_chapter_progress`, `student_daily_goals`, `student_notifications` | Check constraints on study minutes (`15..720`), session length (`15..180`), unique daily goals `(student_id, goal_date)`, unique chapter progress `(student_id, chapter_id)`, deduplicated notifications. |
| `0004_phase4_ai_tutor_rag` | `ai_indexed_resources`, `document_processing_jobs`, `document_chunks`, `ai_conversations`, `ai_messages`, `ai_message_sources`, `ai_message_feedback` | PostgreSQL `CREATE EXTENSION IF NOT EXISTS vector`, `VECTOR(384)` HNSW cosine index, PostgreSQL GIN full-text search index, unique `(resource_type, resource_id)`. |
| `0005_phase5_past_paper_quiz_mock` | `topics`, `past_paper_processing_jobs`, `questions`, `question_options`, `question_sources`, `quizzes`, `quiz_questions`, `quiz_attempts`, `quiz_attempt_questions`, `student_answers`, `student_topic_performance` | SHA-256 `questions.content_hash` dedupe index, unique `question_sources(question_id, past_paper_id)`, unique `student_answers(attempt_id, question_id)`, unique `student_topic_performance(student_id, topic_id)`. |
| `0006_phase6_fun_learning_gamification` | `gamification_rules`, `points_transactions`, `achievements`, `student_achievements`, `learning_activity_events`, `student_streaks`, `fun_learning_activities`, `fun_activity_attempts`, `flashcard_decks`, `flashcards`, `student_flashcard_progress`, `student_recommendations`, `leaderboard_preferences`, `platform_gamification_settings` | Unique `points_transactions.idempotency_key`, unique `student_achievements(student_id, achievement_id)`, unique `student_flashcard_progress(student_id, flashcard_id)`, due-date index `(student_id, next_review_at)`, recommendation dedupe index. |
| `0007_phase7_performance_indexes` | Performance composite indexes only (non-destructive) | `ix_student_profiles_cohort(board_id, class_id, academic_session_id)` for fast cohort leaderboard scoping; `ix_refresh_tokens_user_revoked(user_id, revoked_at)` for session revocation queries. |
