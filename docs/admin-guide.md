# SmartStudy AI — Administrator Guide

This guide explains how platform administrators manage Punjab BISE academic catalogs, textbooks, past papers, AI Knowledge Base indexing, Question Bank verification, and Gamification rules.

---

## 1. Accessing the Admin Portal

- **URL**: `/admin/login`
- **Access Control**: Only accounts with `role = admin` can authenticate into `/admin/*`. Public admin self-registration is disabled.
- **Navigation Groups**:
  - *Overview*: `/admin` (Platform Dashboard), `/admin/students`, `/admin/settings`
  - *Academics*: `/admin/boards`, `/admin/classes`, `/admin/sessions`, `/admin/subjects`
  - *Content CMS*: `/admin/content/books`, `/admin/content/chapters`, `/admin/content/materials`, `/admin/content/past-papers`, `/admin/content/model-papers`, `/admin/content/pairing-schemes`, `/admin/content/review`
  - *AI & Exams*: `/admin/ai-knowledge-base`, `/admin/past-paper-analysis`, `/admin/question-bank`, `/admin/quizzes`
  - *Gamification*: `/admin/gamification`, `/admin/points-rules`, `/admin/achievements`, `/admin/activities`, `/admin/flashcards`, `/admin/leaderboard-settings`

---

## 2. Managing Academics (Punjab BISE Boards & Classes 8–10)

1. All 9 Punjab BISE boards (`BISE Lahore` through `BISE Sahiwal`), Classes 8–10, and base curriculum subjects are pre-seeded idempotently.
2. Class 8 subjects (e.g., *General Science*, *Social Studies*, *Computer Education*) are intentionally separate from Class 9/10 SSC subjects (*Physics*, *Chemistry*, *Biology*, *Computer Science*).
3. To add a board-specific subject, open `/admin/subjects` and select both the target Class and specific Board.

---

## 3. Content Publishing & AI Knowledge Base Workflow

1. **Upload Textbook or Notes**: Open `/admin/content/books` or `/admin/content/materials`, provide board, class, subject, session, language, source attribution, copyright status, optional cover image, and a valid `.pdf` file.
2. **Organize Chapters**: Open `/admin/content/chapters`, select the textbook, and define accurate chapter numbers, titles, and page ranges (`start_page`–`end_page`).
3. **Review & Publish**: Open `/admin/content/review`, preview the PDF, and click **Publish**. Unpublished drafts and archived documents remain invisible to students and excluded from AI retrieval.
4. **Index for AI Tutor**: Open `/admin/ai-knowledge-base`, click **Index Resource** on published books/notes. Monitor background status (`pending → extracting → chunking → embedding → indexed`). If a PDF is updated or chapter spans change, click **Reprocess** to atomically replace chunks without duplicates. Toggle **AI Access** off at any time to exclude a resource from retrieval immediately.

---

## 4. Past Paper Extraction & Question Bank Verification

1. Upload and publish a Past Paper PDF in `/admin/content/past-papers`.
2. Open `/admin/past-paper-analysis` and trigger **Process Paper** (`202 Accepted`).
3. Review segmented questions (`needs_review`), inspect suggested chapter/topic mappings and diagram warnings (`has_diagram`), correct options/explanations in `/admin/question-bank`, and click **Verify**.
4. Only **verified** questions appear in Student MCQ Practice, Mock Tests, Historical Topic Frequency Analysis, and Daily Challenges.

---

## 5. Managing Gamification, Flashcards & Audit Reversals

- **Points Rules (`/admin/points-rules`)**: Adjust points awarded and daily caps per activity type (all awards remain enforced by the backend).
- **Achievements (`/admin/achievements`)**: Create, edit, or toggle milestone badge criteria and bonus points.
- **Fun Activities (`/admin/activities`) & Flashcards (`/admin/flashcards`)**: Curate and publish official activities, daily challenges, and shared flashcard decks.
- **Leaderboard Controls (`/admin/leaderboard-settings`)**: Enable/disable global, weekly, monthly, or all-time leaderboards and set `min_participants_to_display`.
- **Auditable Points Reversal (`/admin/gamification`)**: Inspect the live `points_transactions` ledger and reverse erroneous awards with a mandatory audit reason (creates an offsetting `admin_reversal` ledger entry and logs the action in `content_audit_logs`).
