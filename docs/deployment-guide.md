# SmartStudy AI — Production Deployment Guide

This guide describes how to deploy SmartStudy AI safely into production using Docker Compose, Managed PostgreSQL (`pgvector`), Redis, S3-compatible object storage, Vercel/Docker for Next.js, and EAS for Android releases.

> **Important**: No hosting accounts or production domains have been provisioned automatically by this repository. Replace all placeholder domains and inject secrets through your hosting provider's secret manager before going live.

---

## 1. Recommended Production Topology

- **Web Frontend**: Next.js 15 deployed on **Vercel** (set Root Directory to `apps/web`, configure `NEXT_PUBLIC_API_URL`) *or* self-hosted via [`apps/web/Dockerfile`](../apps/web/Dockerfile).
- **Backend API**: FastAPI containerized via [`apps/backend/Dockerfile`](../apps/backend/Dockerfile) (non-root user `appuser`, Uvicorn multi-worker, `/health` healthcheck) deployed on a VPS/Docker host, Railway, Render, or Fly.io.
- **Database**: Managed **PostgreSQL 16 with `pgvector` extension enabled** (e.g., Neon, Supabase Postgres, AWS RDS, or private Docker `pgvector/pgvector:pg16`).
- **Cache / Rate Limiting**: Managed **Redis 7** or internal Docker Redis container (never publicly exposed).
- **Object Storage**: Private **AWS S3** or **Cloudflare R2** bucket (`STORAGE_PROVIDER=s3`) with Block Public Access enabled and bucket versioning turned on.
- **TLS / Reverse Proxy**: HTTPS termination (Nginx, Caddy, or Cloudflare) with `COOKIE_SECURE=true` and strict `CORS_ORIGINS`.

---

## 2. Deploying with Production Docker Compose

1. Copy [`.env.production.example`](../.env.production.example) to `.env.production` on the server (`chmod 600 .env.production`) and populate real secrets (`SECRET_KEY`, `POSTGRES_PASSWORD`, `S3_*`, `LLM_API_KEY`, `CORS_ORIGINS`, `NEXT_PUBLIC_API_URL`).
2. Start the production stack (PostgreSQL and Redis remain strictly inside the `internal` bridge network with **zero host ports exposed**):
   ```bash
   docker compose -f infrastructure/docker-compose.prod.yml --env-file .env.production up -d --build
   ```
3. The backend container automatically executes `alembic upgrade head` before starting Uvicorn workers. To seed initial Punjab boards, classes, subjects, default gamification rules, and achievements on a fresh database:
   ```bash
   docker compose -f infrastructure/docker-compose.prod.yml exec backend python -m app.utils.seed
   ```
4. Configure your HTTPS reverse proxy (e.g., Caddy or Nginx) to forward:
   - `https://app.yourdomain.com` → `http://127.0.0.1:3000`
   - `https://api.yourdomain.com` → `http://127.0.0.1:8000`
5. Verify live health:
   ```bash
   curl -fsS https://api.yourdomain.com/health
   ```
   Expected response:
   ```json
   {"status":"ok","service":"SmartStudy AI API","version":"1.0.0","database":"connected","redis":"connected","storage":"configured"}
   ```

---

## 3. Startup Configuration Guardrails

When `APP_ENV=production`, FastAPI's lifespan handler (`apps/backend/app/main.py`) executes `Settings.validate_for_runtime()` and **refuses to boot** if any of the following are detected:
- Default or weak `SECRET_KEY` (`< 32` chars or containing `change-this`)
- `COOKIE_SECURE=false`
- Wildcard `*` or empty `CORS_ORIGINS`
- SQLite `DATABASE_URL`
- Missing S3 credentials when `STORAGE_PROVIDER=s3`
- Missing `LLM_API_KEY` when using a hosted LLM (`gemini`, `openai_compatible`, `anthropic`)

---

## 4. CI/CD Pipelines (GitHub Actions)

- **Pull Requests & `main` Push** ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)):
  1. Backend `ruff` critical lint, PostgreSQL (`pgvector:pg16`) Alembic migration + seed check, and full Pytest regression suite.
  2. Web TypeScript typecheck, Vitest suite, and Next.js production build.
  3. Mobile Expo config validation, Android Hermes export, TypeScript typecheck, and Jest suite.
- **Production Releases** ([`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml)):
  - Triggered manually (`workflow_dispatch`) or via version tags (`v*.*.*`).
  - Runs the entire CI workflow as a mandatory pre-deploy gate (untested code can never deploy).
  - Builds both Backend and Web production Docker images.
  - Safely runs `alembic upgrade head` when `PROD_DATABASE_URL` secret is configured.
  - Fires optional `BACKEND_DEPLOY_WEBHOOK_URL` / `WEB_DEPLOY_WEBHOOK_URL` hooks and polls `PROD_API_HEALTH_URL` until `status: "ok"`.

---

## 5. Preparing Mobile Android Release Builds (EAS)

The mobile app (`apps/mobile`) includes [`eas.json`](../apps/mobile/eas.json) with `development`, `preview` (`.apk`), and `production` (`.aab` Play Store bundle) profiles, `versionCode: 1`, and zero extraneous Android permissions (`permissions: []`).

To produce a signed Android release build when you are ready:
```bash
cd apps/mobile
npm install -g eas-cli
eas login
EXPO_PUBLIC_API_URL=https://api.yourdomain.com/api/v1 eas build --platform android --profile production
```
*(SmartStudy AI has **not** been uploaded or published to the Google Play Store; EAS credentials and Play Console submission remain manual steps.)*
