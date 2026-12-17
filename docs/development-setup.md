# SmartStudy AI — Development Setup Guide

This guide covers setting up SmartStudy AI locally for development across Backend (FastAPI), Web (Next.js 15), and Mobile (Expo React Native).

---

## 1. Prerequisites

- **Python** 3.12+
- **Node.js** 20+ & **npm** 10+
- **Docker Desktop & Docker Compose** *(recommended for PostgreSQL 16 + `pgvector` and Redis 7)*
  - *Note*: If Docker/PostgreSQL is unavailable locally, the backend supports `DATABASE_URL=sqlite:///./smartstudy_dev.db` for local development while maintaining full PostgreSQL migration parity.
- **Optional**: Tesseract OCR with `eng` + `urd` traineddata packs when testing scanned PDF extraction (`OCR_ENABLED=true`).

---

## 2. Clone & Configure Environment Files

```bash
cp .env.example .env
cp .env.example apps/backend/.env
```

Create `apps/web/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Create `apps/mobile/.env`:
```env
# Web/iOS simulator: http://localhost:8000/api/v1
# Android emulator:  http://10.0.2.2:8000/api/v1
# Physical phone:    http://<YOUR_LAN_IP>:8000/api/v1
EXPO_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## 3. Option A — Docker Compose (PostgreSQL + pgvector + Redis + Backend)

```bash
docker compose -f infrastructure/docker-compose.yml up --build
```

This automatically:
1. Starts `pgvector/pgvector:pg16` on port `5432` and `redis:7-alpine` on port `6379`.
2. Runs `alembic upgrade head` across all 7 migrations (`0001`–`0007`).
3. Runs idempotent seeding (`python -m app.utils.seed`) for all 9 Punjab boards, Classes 8–10, 32 subjects, 8 gamification rules, 18 achievements, and the dev admin account.
4. Launches FastAPI on `http://localhost:8000` (Swagger UI at `http://localhost:8000/docs`).

---

## 4. Option B — Native Local Setup (Windows PowerShell / macOS / Linux)

### Backend
```powershell
cd apps/backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.utils.seed
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

*(On macOS/Linux replace `.\.venv\Scripts\*.exe` with `.venv/bin/*`.)*

### Web Application (Next.js 15)
```bash
cd apps/web
npm install
npm run dev
```
Access the Web portal at `http://localhost:3000`.

### Mobile Application (Expo React Native)
```bash
cd apps/mobile
npm install --legacy-peer-deps
npx expo start
```
Press `a` to open on Android Emulator or scan the QR code in Expo Go on a physical Android/iOS device (ensure `EXPO_PUBLIC_API_URL` points to your machine's LAN IP).

---

## 5. Troubleshooting

- **Windows PowerShell blocks `npm`/`npx` scripts**: Invoke `npm.cmd` and `npx.cmd` instead.
- **SQLite vs PostgreSQL `pgvector`**: Local SQLite stores embeddings cleanly as JSON arrays and uses cosine + lexical RRF scoring; PostgreSQL production uses native `VECTOR(384)` HNSW + GIN full-text indexes automatically via migration `0004`.
- **FastEmbed missing VC++ runtime on Windows**: Set `EMBEDDING_PROVIDER=local_lexical` in local `apps/backend/.env`; Linux/Docker deployments run `EMBEDDING_PROVIDER=fastembed` (`intfloat/multilingual-e5-small`) natively.
- **Expo Router stale typed routes after adding screens**: Remove `apps/mobile/.expo/types/router.d.ts` and run `npx expo export --platform android --output-dir .expo-tmp && rm -rf .expo-tmp` before `npm run typecheck`.
