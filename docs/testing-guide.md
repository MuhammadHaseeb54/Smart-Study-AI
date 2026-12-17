# SmartStudy AI — Testing & Quality Assurance Guide

SmartStudy AI enforces automated testing across all three workspaces (Backend Pytest, Web Vitest + TypeScript + Next.js Build, Mobile Jest + TypeScript + Expo Hermes Export) plus database migration/backup lifecycle verification.

---

## 1. Running Backend Tests (Pytest)

```powershell
cd apps/backend
# Windows PowerShell
.\.venv\Scripts\pytest.exe -v

# macOS / Linux
.venv/bin/pytest -v
```

Test suites covered:
- `tests/test_auth.py` — Argon2id hashing, registration, duplicate email prevention, login, expired/invalid JWTs, refresh token rotation & replay revocation, forgot/reset password.
- `tests/test_students_and_academics.py` — Punjab BISE academic catalog, onboarding subject/class validation, profile updates.
- `tests/test_admin.py` — RBAC enforcement and Admin academic CRUD.
- `tests/test_phase2_cms_library.py` — Upload validation, executable/traversal blocking, CMS review/publish workflow, student digital library & bookmarks.
- `tests/test_phase3_planner_progress.py` — Rule-based planner scoring & non-overlap schedule, study preferences validation, timer paused-time exclusion, canonical textbook progress, streaks & notifications.
- `tests/test_phase4_ai_tutor_rag.py` — PDF extraction & OCR handling, admin KB indexing & zero-duplicate reprocessing, live publication filtering, multilingual retrieval (English/Urdu/Roman Urdu), tutor modes, citations, feedback, and 503 provider error handling.
- `tests/test_phase5_exams_question_bank.py` — Past paper extraction & deduplication, question bank verification & historical frequency analysis, MCQ quizzes & AI practice generation, timed mock exams & student isolation.
- `tests/test_phase6_fun_learning_gamification.py` — Fun activities, Daily Challenge idempotency, flashcards spaced repetition & visibility auth, timezone-aware streaks, automatic achievements, auditable admin reversals, privacy-aware leaderboards, and deterministic recommendations.
- `tests/test_phase7_integration_security.py` — Complete 17-step Admin & 27-step Student E2E workflows, multi-user isolation, security headers, CSRF Origin blocking, body limits, prompt-injection sanitization, log secret redaction, production startup config validation, and IP brute-force rate limiting.

---

## 2. Running Web Tests & Production Build

```powershell
cd apps/web
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

Covers Zod auth forms, 8-step onboarding wizard & role guards, Phase 2 Digital Library & Admin CMS review, Phase 3 Dashboard/Planner/Preferences, Phase 4 AI Tutor citations/feedback, Phase 5 QuestionCard/Mock Exam UI, and Phase 6 Flashcards & Gamification widgets.

---

## 3. Running Mobile Tests & Android Export Check

```powershell
cd apps/mobile
npx.cmd expo export --platform android --output-dir .expo-verify
# Delete .expo-verify afterward
npm.cmd run typecheck
npm.cmd test -- --watchAll=false
```

Covers Auth & Onboarding, Protected Routes, SecureStore session & API client, Library, Phase 3 Planner, Phase 4 AI Tutor, Phase 5 Practice & Past Paper Analysis, and Phase 6 Flashcards & Privacy-Aware Leaderboard.

---

## 4. Running Database Lifecycle, Backup & Restore Verification

```powershell
.\apps\backend\.venv\Scripts\python.exe infrastructure/scripts/verify_db_lifecycle.py
```

Verifies fresh Alembic `upgrade head` (`58` tables), incremental upgrades `0001` → `0007` with zero data loss, idempotent seeding, online backup + SHA-256 verification, destructive loss + full restore, and connection failure recovery.
