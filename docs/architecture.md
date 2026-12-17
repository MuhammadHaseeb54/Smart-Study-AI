# SmartStudy AI — System Architecture

SmartStudy AI is a full-stack educational platform built for Class 8, Class 9, and Class 10 students studying under Punjab, Pakistan BISE boards (`BISE Lahore`, `BISE Gujranwala`, `BISE Rawalpindi`, `BISE Faisalabad`, `BISE Multan`, `BISE Sargodha`, `BISE Bahawalpur`, `BISE Dera Ghazi Khan`, and `BISE Sahiwal`).

---

## 1. High-Level Production Architecture

```mermaid
flowchart TB
    subgraph Clients["Client Applications"]
        Web["Next.js 15 Web App<br/>(App Router, TS, Tailwind, shadcn/ui)"]
        Mobile["Expo React Native Mobile App<br/>(Expo Router, TS, SecureStore)"]
    end

    subgraph Edge["HTTPS Reverse Proxy / Edge"]
        Proxy["Nginx / Caddy / Vercel Edge<br/>(TLS 1.3, HSTS, Security Headers)"]
    end

    subgraph Backend["FastAPI Application Layer (/api/v1)"]
        API["FastAPI Routers<br/>(Auth, Academics, CMS, Planner,<br/>AI Tutor, Assessments, Gamification)"]
        Middleware["Security & Observability Middleware<br/>(X-Request-ID, CSRF Origin, Body Limits,<br/>Headers, Structured JSON Logging)"]
        Services["Domain Services<br/>(Planner Engine, RAG Retrieval, Quiz Engine,<br/>Points Ledger, Streaks, Recommendations)"]
        BG["Background Task Workers<br/>(PDF Extraction, OCR, Chunking,<br/>Batched Embeddings, Past Paper Parser)"]
    end

    subgraph Data["Data, Cache & Storage (Private Network)"]
        PG[("PostgreSQL 16 + pgvector<br/>(58 Relational Tables + VECTOR(384) HNSW)")]
        Redis[("Redis 7<br/>(Sliding-Window Rate Limiting &<br/>Background Coordination)")]
        Storage[("S3 / Cloudflare R2 / Local Storage<br/>(Private PDFs & Covers)")]
    end

    subgraph ExternalAI["Configurable AI Providers (Backend-Only Secrets)"]
        LLM["LLM Abstraction<br/>(Gemini / OpenAI-Compatible / Anthropic /<br/>Ollama / Grounded Local)"]
        Embed["Multilingual Embeddings<br/>(FastEmbed multilingual-e5-small /<br/>OpenAI-Compatible / Local Lexical)"]
        Sentry["Optional Sentry Monitoring"]
    end

    Web --> Proxy
    Mobile --> Proxy
    Proxy --> Middleware
    Middleware --> API
    API --> Services
    API --> BG
    Services --> PG
    Services --> Redis
    Services --> Storage
    BG --> PG
    BG --> Storage
    BG --> Embed
    Services --> LLM
    Services --> Embed
    API -.-> Sentry
```

---

## 2. Layered Backend Design

The FastAPI backend (`apps/backend/app/`) enforces strict separation of concerns:

| Layer | Directory | Responsibility |
|---|---|---|
| **API / Transport** | `app/api/v1/` | Versioned HTTP routes, dependency injection, RBAC guards (`require_student`, `require_admin`), rate limiters, and request/response serialization. |
| **Core & Security** | `app/core/` | Settings validation (`config.py`), SQLAlchemy 2 engine/pooling (`database.py`), Argon2id & JWT/refresh rotation (`security.py`), RBAC (`permissions.py`), Redis/in-memory sliding-window rate limits (`rate_limit.py`), and structured logging (`logging_config.py`). |
| **Domain Services** | `app/services/` | Transactional business logic: `AuthService`, `AcademicService`, `StudentService`, `ContentService`, `PlannerService`, `PlannerEngine`, `DocumentIngestionService`, `RetrievalService`, `TutorService`, `PastPaperService`, `QuestionBankService`, `QuizEngineService`, `AssessmentAnalyticsService`, `GamificationService`, `FunLearningService`, `FlashcardService`, `LeaderboardService`, `RecommendationService`. |
| **AI & NLP Modules** | `app/ai/` | Modular PDF extraction (`extraction.py`), text cleaning (`cleaning.py`), chapter-mapped chunking (`chunking.py`), multilingual embeddings (`embeddings.py`), Roman Urdu/Urdu query processing (`query_processor.py`), prompt-injection-hardened prompts (`prompts.py`), vendor-agnostic LLM clients (`llm.py`), past paper segmentation (`paper_extractor.py`), hybrid topic mapping (`topic_mapper.py`), and RAG question generation (`question_generator.py`). |
| **Repositories** | `app/repositories/` | Typed SQLAlchemy 2 query modules with eager loading (`joinedload`/`selectinload`) to avoid N+1 query patterns. |
| **Models & Migrations** | `app/models/`, `migrations/` | 58 UUID-keyed SQLAlchemy 2 entities managed strictly through 7 Alembic migrations (`0001`–`0007`). Automatic table creation on app startup is intentionally disabled. |
| **File Storage** | `app/storage/` | Provider-agnostic `StorageProvider` interface supporting `LocalStorageProvider` (development) and `S3StorageProvider` (AWS S3 / Cloudflare R2 / MinIO), with strict magic-byte validation and path-traversal prevention. |

---

## 3. Shared Monorepo Contracts

`packages/shared-types/src/index.ts` provides a single source of truth for TypeScript interfaces shared by both `apps/web` (Next.js 15) and `apps/mobile` (Expo React Native), preventing API contract drift across all 6 functional phases.

---

## 4. Cross-Module Integration Flows

1. **Textbook Upload → AI Tutor Citation**: Admin uploads PDF in CMS (`Phase 2`) → publishes resource → queues background indexing (`Phase 4`) → text extraction/OCR → chapter-mapped chunking → batched embeddings → `document_chunks` (`pgvector`) → Student asks in English, Urdu, or Roman Urdu → live publication & board/class/subject filtering → RRF hybrid ranking → grounded response with clickable `/dashboard/library/books/{book_id}?page={page_start}` deep links.
2. **Past Paper → Question Bank → Quiz → Recommendations → Study Planner**: Admin uploads & publishes past paper (`Phase 2`) → background segmentation & topic suggestions (`Phase 5`) → Admin verifies MCQs → Student attempts quiz/mock (`Phase 5`) → transactional update to `student_topic_performance` + automatic Phase 6 points/streak/achievement awards (`GamificationService`) → deterministic weak-topic recommendation (`>=3` attempts & `<60%`, `Phase 6`) → one-click scheduling into active Phase 3 `StudyPlan`.
3. **Study Timer → Daily Goals → Gamification**: Student runs server-verified Study Session (`Phase 3`, excluding paused time) → finishing updates `student_daily_goals`, `student_chapter_progress`, and automatically writes immutable `points_transactions`, `learning_activity_events`, timezone-aware `student_streaks` (`Asia/Karachi`), and milestone `student_achievements`.
