# SmartStudy AI — Complete Full-Stack Educational Platform

> **Learn Smarter. Prepare Better. Achieve More.**
>
> A production-ready, AI-powered learning and examination preparation platform built for **Class 8, Class 9, and Class 10** students studying under all nine **Punjab, Pakistan BISE boards**.

---

## Live Deployment (Vercel)

- **Live Web App (Frontend + Backend)**: https://smart-study-ai-coral.vercel.app
- **Backend API Health Check**: https://smart-study-ai-coral.vercel.app/health
- **Deployment Architecture**: Unified full-stack deployment on **Vercel Services** (`apps/web` Next.js 15 frontend at `/` + `apps/backend` FastAPI Python backend at `/api/v1/*` and `/health`) backed by **Neon Postgres** (`pgvector`).

---

## Platform Capabilities (Phases 1–7 Complete)

- **Phase 1 — Foundation, Auth & Punjab Academics**: FastAPI REST API (`/api/v1/`), SQLAlchemy 2, Alembic migrations, PostgreSQL 16 + `pgvector`, Redis integration, Argon2id password hashing, short-lived JWTs with refresh-token rotation & reuse revocation, strict RBAC (`student` / `admin`), all 9 Punjab BISE boards (`BISE Lahore`, `BISE Gujranwala`, `BISE Rawalpindi`, `BISE Faisalabad`, `BISE Multan`, `BISE Sargodha`, `BISE Bahawalpur`, `BISE Dera Ghazi Khan`, `BISE Sahiwal`), distinct Class 8 middle-school vs. Class 9/10 SSC subjects, 8-step student onboarding, and Web + Mobile portals.
- **Phase 2 — Educational CMS & Digital Library**: Provider-agnostic local/S3 storage (`STORAGE_PROVIDER=local|s3`), strict PDF/image magic-byte validation, Admin CMS (`Draft → Pending Review → Published → Archived`) for textbooks, chapters, learning materials, past papers, model papers, and pairing schemes, interactive Web `pdfjs-dist` reader (lazy-loaded), and native Expo mobile reader/downloads.
- **Phase 3 — Personalized Dashboard, Smart Study Planner & Progress**: Deterministic rule-based planner (`0.35*W + 0.30*D + 0.20*U + 0.15*R`), server-verified study session timer (paused time strictly excluded), canonical textbook syllabus progress, daily goals, timezone-aware streaks (`Asia/Karachi`), analytics, and deduplicated reminders.
- **Phase 4 — Multilingual Textbook-Grounded AI Tutor (RAG)**: Background PDF ingestion/OCR pipeline, chapter-mapped overlapping chunking, batched multilingual embeddings (`intfloat/multilingual-e5-small`), `pgvector` HNSW + hybrid RRF retrieval with live publication filtering, prompt-injection sanitization, trilingual English / Urdu (RTL) / Roman Urdu tutoring, clickable page citations, and Admin Knowledge Base controls.
- **Phase 5 — Past Paper Intelligence, Question Bank, Quizzes & Mock Exams**: Past paper extraction & SHA-256 cross-paper deduplication, hybrid chapter/topic mapping with mandatory admin verification, factual historical topic frequency analysis (with non-guarantee disclaimers), 8 verified practice modes + RAG-grounded AI practice, server-enforced timed mock exams, and topic mastery analytics (`ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS=3`).
- **Phase 6 — Fun Learning, Flashcards, Gamification, Leaderboards & Recommendations**: Tamper-resistant backend `points_transactions` ledger with idempotency, daily caps, and auditable admin reversals; 6 fun activity types + deterministic Daily Challenge; shared, personal, and AI-assisted spaced-repetition flashcards; timezone-aware streaks & 18 automatic milestone badges; privacy-aware cohort leaderboards (zero email exposure); and deterministic rule-based recommendations integrated with the Study Planner.
- **Phase 7 — Production Hardening, Observability, CI/CD & Documentation**: Structured JSON logging with secret redaction & `X-Request-ID` correlation IDs, IP-based Redis/in-memory auth rate limits, CSRF `Origin` protection, security response headers, request body size limits, fail-fast production startup config validation, composite performance indexes (`0007`), non-root Backend & Web Dockerfiles, private-network `docker-compose.prod.yml`, GitHub Actions CI/CD pipelines, automated PostgreSQL backup/restore scripts, Expo EAS Android release configuration, and complete system documentation.

---

## Monorepo Structure

```text
smartstudy-ai/
├── .github/workflows/       # ci.yml (PR/push gate) & deploy.yml (gated production pipeline)
├── apps/
│   ├── backend/             # FastAPI + SQLAlchemy 2 + 8 Alembic migrations + Pytest
│   ├── web/                 # Next.js 15 App Router + Tailwind + shadcn/ui + Vitest (58 routes)
│   └── mobile/              # React Native + Expo Router + SecureStore + EAS Android config + Jest
├── packages/
│   └── shared-types/        # Shared TypeScript API contracts across Web & Mobile
├── infrastructure/
│   ├── docker-compose.yml       # Local development stack (pgvector, Redis, Backend)
│   ├── docker-compose.prod.yml  # Hardened production stack (internal-only DB/Redis)
│   └── scripts/                 # backup_postgres.sh, restore_postgres.sh, verify_db_lifecycle.py
├── docs/                    # Complete 12-file technical & user documentation suite
├── vercel.json              # Vercel Services config (Next.js frontend + FastAPI backend)
├── .vercelignore            # Excludes local virtualenvs, secrets, and mobile app from Vercel builds
├── .env.example             # Development environment template
├── .env.test.example        # Testing environment template
├── .env.production.example  # Production environment template
└── README.md
```

---

## Quick Start

### 1. Local Docker Development (PostgreSQL + pgvector + Redis + Backend)
```bash
cp .env.example .env
docker compose -f infrastructure/docker-compose.yml up --build
```

### 2. Local Native Services
- **Backend**: `cd apps/backend && .venv/bin/alembic upgrade head && .venv/bin/python -m app.utils.seed && .venv/bin/uvicorn app.main:app --reload --port 8000`
- **Web**: `cd apps/web && npm install && npm run dev` (`http://localhost:3000`)
- **Mobile**: `cd apps/mobile && npm install --legacy-peer-deps && npx expo start`

*(On Windows PowerShell use `.\.venv\Scripts\*.exe`, `npm.cmd`, and `npx.cmd`.)*

### 3. Deploy Full-Stack (Frontend + Backend) on Vercel
```bash
vercel link
vercel install neon            # Provision PostgreSQL + pgvector
vercel deploy --prod           # Deploys Next.js + FastAPI via vercel.json Services
```

---

## Automated Verification Commands

```bash
# Backend (Pytest — Phases 1–7)
cd apps/backend && pytest -v

# Database Migration, Backup & Restore Lifecycle
python infrastructure/scripts/verify_db_lifecycle.py

# Web (TypeScript + Vitest + Production Build)
cd apps/web && npm run typecheck && npm test && npm run build

# Mobile (Expo Android Hermes Export + TypeScript + Jest)
cd apps/mobile && npx expo export --platform android --output-dir .expo-verify && rm -rf .expo-verify && npm run typecheck && npm test -- --watchAll=false
```

---

## Documentation Index

1. [System Architecture](docs/architecture.md)
2. [Database Schema & ERD](docs/database-schema.md)
3. [Complete API v1 Documentation](docs/api-documentation.md) *(and legacy [docs/api.md](docs/api.md))*
4. [Development Setup Guide](docs/development-setup.md)
5. [Production Deployment Guide](docs/deployment-guide.md)
6. [Environment Variables Reference](docs/environment-variables.md)
7. [Testing & QA Guide](docs/testing-guide.md)
8. [Security Audit & Security Guide](docs/security-guide.md)
9. [Administrator Guide](docs/admin-guide.md)
10. [Student User Guide](docs/student-guide.md)
11. [Backup & Disaster Recovery](docs/backup-recovery.md)
12. Phase Completion Reports: [Phase 1](docs/phase-1-completion-report.md) · [Phase 2](docs/phase-2-completion-report.md) · [Phase 3](docs/phase-3-completion-report.md) · [Phase 4](docs/phase-4-completion-report.md) · [Phase 5](docs/phase-5-completion-report.md) · [Phase 6](docs/phase-6-completion-report.md) · [Phase 7 Final Delivery](docs/phase-7-audit-and-delivery-report.md)
