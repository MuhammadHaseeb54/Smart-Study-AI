# SmartStudy AI — Complete API v1 Documentation

Base URL: `http://localhost:8000/api/v1` (Development) | `https://api.<your-domain>/api/v1` (Production)

Interactive OpenAPI schemas (enabled in development, disabled by default in production when `APP_ENV=production`):
- Swagger UI: `/docs`
- ReDoc: `/redoc`

---

## 1. Authentication & Security Headers

| Client | Header | Access Token | Refresh Token |
|---|---|---|---|
| **Web (Next.js)** | `X-Client-Type: web` + `withCredentials: true` | HttpOnly cookie (`smartstudy_access_token`) | HttpOnly cookie (`smartstudy_refresh_token`, scoped to `/api/v1/auth`) |
| **Mobile (Expo)** | `X-Client-Type: mobile` | Short-lived JWT in JSON (`Authorization: Bearer <token>`) | Opaque token stored in `expo-secure-store` |

- Every response includes `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.
- `/api/v1/auth/*` responses include `Cache-Control: no-store`.
- Cookie-authenticated state-changing requests (`POST`/`PUT`/`PATCH`/`DELETE`) validate the `Origin` header against `CORS_ORIGINS`.

---

## 2. System Health

- `GET /health` — Returns `{status, service, version, database, redis, storage}` without exposing secrets or internal URLs.

---

## 3. Authentication (`/api/v1/auth`)

- `POST /auth/register` (`201`, IP rate-limited) — Register a new `student` account (Argon2id hash, password policy enforced).
- `POST /auth/login` (IP rate-limited) — Authenticate student or admin.
- `POST /auth/refresh` (IP rate-limited) — Single-use refresh-token rotation with replay family revocation.
- `POST /auth/logout` — Revoke refresh token family and clear HttpOnly cookies.
- `GET /auth/me` *(Protected)* — Current authenticated user profile and `onboarding_completed` flag.
- `POST /auth/forgot-password` / `POST /auth/reset-password` (IP rate-limited) — 30-minute single-use password reset flow.
- `POST /auth/change-password` *(Protected)* — Change password and revoke all active sessions.

---

## 4. Punjab Academics (`/api/v1/academics`) & Student Profile (`/api/v1/students`)

- `GET /academics/boards`, `GET /academics/classes`, `GET /academics/sessions`, `GET /academics/subjects?class_id=&board_id=`
- `POST /students/onboarding`, `GET /students/profile`, `PUT /students/profile`, `GET /students/dashboard`, `GET /students/subjects`

---

## 5. Educational CMS & Student Digital Library

### Student Library (`/api/v1/library`, `/books`, `/learning-materials`, `/past-papers`, `/model-papers`, `/pairing-schemes`, `/bookmarks`)
- `GET /library/overview`, `GET /library/search`
- `GET /books`, `GET /books/{book_id}`, `GET /books/{book_id}/chapters`, `GET /books/{book_id}/file?download=false`, `GET /books/{book_id}/cover`
- `GET /chapters?book_id=`
- `GET /learning-materials`, `GET /learning-materials/{id}`, `GET /learning-materials/{id}/file`
- `GET /past-papers`, `GET /past-papers/{id}`, `GET /past-papers/{id}/file`
- `GET /model-papers`, `GET /model-papers/{id}`, `GET /model-papers/{id}/file`
- `GET /pairing-schemes`, `GET /pairing-schemes/{id}`, `GET /pairing-schemes/{id}/file`
- `GET /bookmarks`, `POST /bookmarks`, `DELETE /bookmarks/{bookmark_id}`

### Admin CMS (`/api/v1/admin/...` — Role: `admin`)
- `GET /admin/stats`, `GET /admin/students`, CRUD on `/admin/boards`, `/admin/classes`, `/admin/sessions`, `/admin/subjects`
- `GET /admin/content/statistics`, `GET /admin/content/recent`, `GET /admin/content/pending-review`
- Upload/Update/Submit-Review/Publish/Archive/Delete on `/admin/books`, `/admin/learning-materials`, `/admin/past-papers`, `/admin/model-papers`, `/admin/pairing-schemes`
- `POST /admin/chapters`, `PATCH /admin/chapters/reorder`, `PATCH /admin/chapters/{id}`, `DELETE /admin/chapters/{id}`

---

## 6. Smart Study Planner, Timer, Progress & Analytics

- `GET|PUT /study-preferences`
- `POST /study-plans/generate`, `GET /study-plans/active`, `GET /study-plans`, `GET /study-plans/{plan_id}`, `POST /study-plans/{plan_id}/{pause|resume|regenerate-day}`
- `GET /study-tasks/today`, `PATCH /study-tasks/{task_id}`, `POST /study-tasks/{task_id}/{complete|skip|reschedule}`
- `POST /study-sessions/start`, `GET /study-sessions/active`, `POST /study-sessions/{id}/{pause|resume|finish}`, `GET /study-sessions`
- `GET /progress/subjects`, `GET /progress/chapters`, `PATCH /progress/chapters/{chapter_id}`
- `GET /goals/daily/today`, `GET /goals/daily/history`
- `GET /analytics/{dashboard|study-time|subjects|tasks|streaks}`
- `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`

---

## 7. AI Tutor (RAG) & Admin Knowledge Base

- Student (`/api/v1/ai-tutor`): `GET /context`, CRUD `/conversations`, `POST|GET /conversations/{id}/messages`, `POST /explain`, `POST /summarize`, `POST /numerical-explanation`, `POST /follow-up`, `POST /messages/{id}/feedback`
- Admin (`/api/v1/admin/ai-knowledge-base`): `GET /statistics`, `GET /resources`, `GET /resources/{id}`, `POST /resources/{id}/{index|retry|reprocess}`, `PATCH /resources/{id}/toggle`

---

## 8. Past Paper Intelligence, Question Bank, Quizzes & Mock Exams

- Admin Past Papers: `GET /admin/past-papers/analysis-dashboard`, `POST /admin/past-papers/{id}/{process|retry-processing}`, `GET /admin/past-papers/{id}/{processing-status|extracted-questions}`
- Historical Analysis: `GET /past-paper-analysis/{overview|topic-frequency|chapter-distribution|yearly-trends|question-types}`
- Topics & Question Bank: `GET /topics`, `GET /subjects/{id}/topics`, Admin CRUD `/admin/topics`, Student-safe `GET /questions`, Admin CRUD `/admin/questions` + `/{id}/{verify|reject|archive|sources}`
- Quizzes & Mock Exams: Admin CRUD `/admin/quizzes` + `/publish`, Student `GET /quizzes`, `GET /mock-tests`, `POST /practice/{start|generate}`, `GET|POST /practice/{attempt_id}[/answers|/submit|/result]`, `POST /mock-tests/start`, `GET|POST /mock-tests/{attempt_id}[/answers|/submit|/result]`
- Assessment Analytics: `GET /assessment/{performance|subjects|chapters|topics|history|recommendations}`, `POST /assessment/recommendations/schedule-task`

---

## 9. Fun Learning, Flashcards, Gamification, Leaderboards & Recommendations

- Fun Learning: `GET /activities`, `GET /activities/daily-challenge`, `POST /activities/{daily-challenge|quick-challenge|{id}}/start`, `POST /activities/{id}/submit`, `GET /activities/history`
- Flashcards: `GET|POST /flashcards/decks`, `POST /flashcards/decks/generate-ai`, `GET /flashcards/decks/{id}`, `GET /flashcards/{due|progress}`, `POST /flashcards/{id}/{review|favorite}`
- Gamification & Leaderboards: `GET /gamification/{summary|points-history|achievements|streak}`, `GET /leaderboards/{weekly|monthly|all-time}`, `PUT /leaderboards/preferences`
- Recommendations: `GET /recommendations`, `POST /recommendations/{id}/{complete|dismiss|add-to-study-plan}`
- Admin Gamification: `GET /admin/gamification/overview`, CRUD `/admin/gamification/rules`, `/admin/achievements`, `/admin/activities`, `/admin/flashcards/decks` (+ `/cards`), `GET /admin/points-transactions`, `POST /admin/points-transactions/{id}/reverse`, `GET|PUT /admin/leaderboard-settings`
