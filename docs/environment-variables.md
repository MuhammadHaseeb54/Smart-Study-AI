# SmartStudy AI — Environment Variables Reference

All environment templates live in the repository root with safe placeholders only:
- Development: [`.env.example`](../.env.example)
- Testing: [`.env.test.example`](../.env.test.example)
- Production: [`.env.production.example`](../.env.production.example)

> **Security Rule**: NEVER place backend secrets (`SECRET_KEY`, `DATABASE_URL`, `LLM_API_KEY`, `S3_SECRET_ACCESS_KEY`, `SMTP_PASSWORD`) inside `NEXT_PUBLIC_*` or `EXPO_PUBLIC_*` variables. Both prefixes are bundled directly into client-side JavaScript.

---

## 1. Backend Variables (`apps/backend`)

### Core Application & Security
| Variable | Required | Default | Description |
|---|---|---|---|
| `APP_ENV` | Yes | `development` | `development`, `test`, or `production`. Enables strict startup checks, JSON logs, HSTS, and disables Swagger docs when set to `production`. |
| `APP_NAME` | No | `SmartStudy AI API` | Service display name returned in `/health`. |
| `LOG_LEVEL` | No | `INFO` | Python log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `ENABLE_API_DOCS` | No | `true` | Automatically forced off when `APP_ENV=production` unless intentionally overridden in code. |
| `SECRET_KEY` | **Yes (Prod)** | dev placeholder | Minimum 32 chars. Production startup aborts if placeholder or weak value is detected. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `15` | Short-lived JWT access token lifetime in minutes. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `30` | Persistent refresh token lifetime (`remember_me=true`). |
| `COOKIE_SECURE` | **Yes (Prod)** | `false` | Must be `true` in production (HTTPS-only HttpOnly cookies). |
| `COOKIE_SAMESITE` | No | `lax` | `lax`, `strict`, or `none`. |
| `CORS_ORIGINS` | **Yes (Prod)** | localhost URLs | Comma-separated explicit origins. Wildcard `*` is rejected at startup in production. |
| `MAX_JSON_BODY_BYTES` | No | `2097152` | Max request payload size (2 MB) for non-upload API requests. |
| `SENTRY_DSN` | No | *(empty)* | Optional Sentry DSN for production error monitoring (`send_default_pii=False`). |

### Database & Redis
| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | **Yes** | local Postgres URL | PostgreSQL connection string (`postgresql+psycopg://...`). SQLite is blocked when `APP_ENV=production`. |
| `DB_POOL_SIZE` | No | `10` | SQLAlchemy connection pool size (PostgreSQL). |
| `DB_MAX_OVERFLOW` | No | `20` | SQLAlchemy max overflow connections (PostgreSQL). |
| `DB_POOL_RECYCLE_SECONDS` | No | `1800` | Pool connection recycle interval in seconds. |
| `REDIS_URL` | Yes (Prod) | `redis://localhost:6379/0` | Used for distributed multi-worker sliding-window rate limiting and coordination. |

### Admin Seed & SMTP
| Variable | Required | Default | Description |
|---|---|---|---|
| `ADMIN_FULL_NAME` | Dev Seed | `SmartStudy Admin` | Initial admin display name (`python -m app.utils.seed`). |
| `ADMIN_EMAIL` | Dev Seed | *(empty)* | Initial admin email. |
| `ADMIN_PASSWORD` | Dev Seed | *(empty)* | Initial admin password (hashed with Argon2id; never stored plaintext). |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | Optional | *(empty)* | SMTP delivery for password reset tokens. In development without SMTP, reset token is returned via `dev_reset_token` only when `APP_ENV` is development. |

### Object File Storage (Phase 2)
| Variable | Required | Default | Description |
|---|---|---|---|
| `STORAGE_PROVIDER` | Yes | `local` | `local` (development) or `s3` (production AWS S3 / Cloudflare R2 / MinIO). |
| `LOCAL_STORAGE_PATH` | When `local` | `./storage` | Local directory for PDFs and cover images. |
| `MAX_UPLOAD_SIZE_MB` | No | `50` | Maximum PDF upload size (MB). |
| `MAX_COVER_IMAGE_SIZE_MB` | No | `5` | Maximum cover image size (MB). |
| `SIGNED_URL_EXPIRE_SECONDS` | No | `300` | Signed S3 URL expiration window. |
| `S3_BUCKET_NAME`, `S3_REGION`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | When `s3` | *(empty)* | Validated on startup in production when `STORAGE_PROVIDER=s3`. |

### AI Tutor, RAG, Embeddings & OCR (Phase 4)
| Variable | Required | Default | Description |
|---|---|---|---|
| `LLM_PROVIDER` | Yes | `grounded_local` | `grounded_local`, `gemini`, `openai_compatible`, `anthropic`, or `ollama`. |
| `LLM_MODEL` | Yes | `grounded-rag-local-v1` | Target LLM model identifier. |
| `LLM_API_KEY` | When hosted LLM | *(empty)* | Backend-only secret; validated on production startup. |
| `LLM_BASE_URL` | Optional | *(empty)* | Custom endpoint for OpenAI-compatible providers or Ollama. |
| `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS` | No | `30`, `2`, `0.2`, `1200` | Generation timeout, retry count, temperature, and output token ceiling. |
| `EMBEDDING_PROVIDER` | Yes | `fastembed` | `fastembed`, `sentence_transformers`, `openai_compatible`, or `local_lexical`. |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` | Yes | `intfloat/multilingual-e5-small`, `384` | Multilingual embedding model and vector dimension (`VECTOR(384)`). |
| `RAG_CHUNK_SIZE_TOKENS`, `RAG_CHUNK_OVERLAP_TOKENS`, `RAG_TOP_K`, `RAG_SIMILARITY_THRESHOLD`, `RAG_HYBRID_SEARCH_ENABLED`, `RAG_CACHE_TTL_SECONDS` | No | `600`, `100`, `6`, `0.22`, `true`, `120` | Chunking and retrieval parameters. |
| `OCR_ENABLED`, `OCR_PROVIDER`, `OCR_LANGUAGES`, `OCR_MIN_CHARS_PER_PAGE` | No | `false`, `tesseract`, `eng+urd`, `40` | Optional Tesseract OCR pipeline for scanned PDFs. |

### Assessment & Gamification Tuning (Phases 5–6)
| Variable | Default | Description |
|---|---|---|
| `ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS` | `3` | Minimum objective attempts required before flagging a topic weak. |
| `ASSESSMENT_WEAK_TOPIC_ACCURACY_THRESHOLD` | `60.0` | Accuracy percentage cutoff for weak-topic classification. |
| `ASSESSMENT_TIMER_GRACE_SECONDS` | `10` | Server-side grace buffer for timed mock exam submission latency. |
| `FLASHCARD_INTERVAL_AGAIN_MINUTES` | `10` | Review interval for `again` rating (minutes). |
| `FLASHCARD_INTERVAL_DIFFICULT_DAYS` | `1` | Base interval for `difficult` rating (days). |
| `FLASHCARD_INTERVAL_GOOD_DAYS` | `3` | Base interval for `good` rating (days). |
| `FLASHCARD_INTERVAL_EASY_DAYS` | `7` | Base interval for `easy` rating (days). |
| `GAMIFICATION_DEFAULT_TIMEZONE` | `Asia/Karachi` | Fallback timezone for local-day streak calculations. |

---

## 2. Web & Mobile Public Variables

| App | Variable | Example | Notes |
|---|---|---|---|
| Web (`apps/web/.env.local`) | `NEXT_PUBLIC_API_URL` | `https://api.smartstudy.example.com/api/v1` | Public API base URL; never add secrets here. |
| Web Docker Build | `NEXT_OUTPUT_STANDALONE` | `true` | Enables minimal standalone Node server output in `apps/web/Dockerfile`. |
| Mobile (`apps/mobile/.env`) | `EXPO_PUBLIC_API_URL` | `https://api.smartstudy.example.com/api/v1` | Public API base URL baked into Expo bundle; never add secrets here. |
