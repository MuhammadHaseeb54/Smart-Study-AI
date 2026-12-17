# SmartStudy AI — Security Audit Report & Security Guide

This guide documents the security architecture of SmartStudy AI and records the complete **Phase 7 Security Audit** findings and resolutions.

---

## 1. Security Architecture Summary

| Domain | Implemented Controls |
|---|---|
| **Authentication** | Argon2id password hashing (`argon2-cffi`), strict password policy, short-lived HS256 JWT access tokens (`15 min`), single-use SHA-256-hashed opaque refresh tokens with rotation & replay family revocation, Web HttpOnly/SameSite cookies (`COOKIE_SECURE=true` in prod), Mobile `expo-secure-store` (zero `localStorage` tokens), `Cache-Control: no-store` on auth routes. |
| **Authorization & Privacy** | Role-based dependencies (`require_student`, `require_admin`), strict object-level ownership (`student_id == profile.id`) across conversations, study plans, quiz attempts, personal flashcard decks, bookmarks, and recommendations; unpublished drafts hidden from students; cohort leaderboards never expose email addresses and enforce `is_visible` opt-outs. |
| **API & Transport Defense** | Pydantic v2 input & output schemas, explicit `CORS_ORIGINS` allowlist, CSRF `Origin` validation for cookie-authenticated state-changing requests, request payload size guard (`MAX_JSON_BODY_BYTES=2MB` for JSON, `MAX_UPLOAD_SIZE_MB+2MB` for uploads), hardened security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, production `HSTS`), distributed Redis/in-memory IP + user sliding-window rate limits, correlation IDs (`X-Request-ID`), and safe unhandled `500` error masking. |
| **AI & RAG Security** | Retrieved textbook chunks wrapped in `<retrieved_textbook_context>` tags with explicit untrusted-data instructions, regex neutralization of closing XML tag breakouts (`sanitize_untrusted_chunk`), backend-only LLM keys, output API-key/secret redaction before persistence (`sanitize_log_text`), live publication & academic-profile enforcement at retrieval time, and zero student message body logging. |
| **File Upload Security** | Extension + MIME + magic-byte (`%PDF-`, PNG/JPEG/WEBP) + `pypdf` structural parse checks, executable signature rejection (`MZ`, ELF, `#!`, `<?php`, `<script`), UUID storage keys, path-traversal prevention (`is_relative_to`), atomic local writes, private S3 buckets with authenticated streaming or short-lived signed URLs, and orphan file cleanup on DB failure. |
| **Gamification Integrity** | Server-side scoring & points ledger (`points_transactions`), DB-level `idempotency_key`, per-rule daily caps, duplicate submission `409 Conflict`, and auditable admin reversals (`admin_reversal` + `ContentAuditLog`). |

---

## 2. Phase 7 Security Audit Findings & Resolutions

| Severity | Finding Identified During Phase 7 Audit | Resolution Implemented & Verified |
|---|---|---|
| **High** | Public authentication endpoints (`/auth/login`, `/auth/register`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/refresh`) lacked IP-based brute-force rate limiting, and rate limiting was single-process in-memory only. | Upgraded `app/core/rate_limit.py` with Redis sorted-set sliding window (with automatic thread-safe in-memory fallback) and applied `ip_rate_limit` to all 5 auth routes. Verified `429` trigger in automated tests. |
| **High** | Production startup lacked fail-fast config checks (could accidentally boot in `production` with default placeholder `SECRET_KEY`, `COOKIE_SECURE=false`, or wildcard CORS). | Added `Settings.validate_for_runtime()` invoked in FastAPI `lifespan` startup; aborts production boot on weak secrets, insecure cookies, wildcard CORS, SQLite URL, or missing S3/LLM keys. |
| **High** | Log redaction regex for `sk-...` / `AIza...` keys used a capturing group that left the matched token prefix visible (caught during Phase 7 security testing). | Replaced capturing group with non-capturing `(?:...)` in `app/core/logging_config.py`; verified full redaction in `test_phase7_integration_security.py`. |
| **Medium** | Untrusted PDF chunk text could contain literal `</retrieved_textbook_context>` or `<system>` strings attempting delimiter breakout prompt injection. | Added `sanitize_untrusted_chunk()` in `app/ai/prompts.py` + LLM output secret redaction in `app/services/tutor_service.py`. |
| **Medium** | Missing HTTP security headers, CSRF `Origin` validation on cookie-authenticated mutations, and JSON request body size limit middleware on Backend & Next.js. | Added `security_and_observability_middleware` in `app/main.py` and `headers()` + `poweredByHeader: false` in `apps/web/next.config.ts`. |
| **Medium** | Docker backend container ran as `root` and production compose did not isolate DB/Redis on an internal-only network. | Updated `apps/backend/Dockerfile` to non-root `appuser` + `HEALTHCHECK`, added non-root `apps/web/Dockerfile`, and created `infrastructure/docker-compose.prod.yml` with `internal: true` network for Postgres & Redis. |

---

## 3. Remaining Operational Recommendations (Low / Deployment-Time)

1. Terminate TLS 1.3 via an HTTPS reverse proxy (Nginx / Caddy / Cloudflare / Vercel) and ensure `COOKIE_SECURE=true` and `APP_ENV=production`.
2. Rotate `SECRET_KEY`, `POSTGRES_PASSWORD`, `S3_SECRET_ACCESS_KEY`, and `LLM_API_KEY` via your cloud secret manager prior to onboarding real students.
3. Configure `SENTRY_DSN` and log aggregation alerts for elevated `401`/`429`/`500` rates.
4. Keep `ENABLE_API_DOCS=false` in production so Swagger UI is not exposed publicly.
