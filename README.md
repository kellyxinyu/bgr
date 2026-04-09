# Board Game Rule Assistant

AI-powered board game rules assistant that scrapes rule PDFs, indexes them with vector embeddings, and answers natural language questions with cited sources.

## Architecture

```
┌────────────┐    ┌────────────┐    ┌──────────────┐
│  Frontend   │───▶│  Backend   │───▶│  PostgreSQL  │
│  (Next.js)  │    │  (FastAPI) │    │  + pgvector  │
└────────────┘    └─────┬──────┘    └──────────────┘
                        │
                        ▼
                  ┌────────────┐    ┌──────────────┐
                  │   Redis    │    │   Scraper    │
                  │  (Cache)   │    │  (Playwright)│
                  └────────────┘    └──────────────┘
```

### Services

- **Backend** — FastAPI with 3-tier RAG inference (Direct → Inference → Ambiguity), session context, OCR card lookup
- **Frontend** — Next.js with permanent dark/night mode, camera capture, game/version selector
- **Scraper** — Playwright crawler targeting 1jour-1jeu.com, PDF extraction via Unstructured.io with image preservation
- **PostgreSQL** — pgvector for semantic search over rule chunks
- **Redis** — Caches frequent rule lookups to avoid redundant LLM calls

## Features

- **3-Level Confidence System**: Direct citation → Logic chain inference → House rule suggestion + coin flip
- **Session Context**: Remembers last 3 questions for pronoun resolution
- **OCR Camera Support**: Snap a photo of a card/board section to look up related rules
- **Night Mode**: Dark, low-glare UI optimized for game night
- **Version Locking**: Select game + specific version/expansion before querying
- **Redis Caching**: Common questions served instantly without hitting the LLM

## Local Test Deploy (Docker Compose)

Everything runs locally via Docker Compose — no Railway account needed.

### Prerequisites

- **Docker Desktop** (includes Docker Compose) — [install](https://www.docker.com/products/docker-desktop/)
- **An OpenAI API key** — [get one](https://platform.openai.com/api-keys)

### Step-by-step

```bash
# 1. Clone the repo
git clone https://github.com/kellyxinyu/bgr.git
cd bgr

# 2. Create your .env from the example
cp .env.example .env
```

Edit `.env` and set **at minimum**:
```
OPENAI_API_KEY=sk-your-key-here
```

```bash
# 3. Build and start all 5 services (postgres, redis, backend, frontend, scraper)
docker compose up --build
```

Wait for the logs to settle (the backend will print `Uvicorn running on 0.0.0.0:8000`).

```bash
# 4. Verify the backend is healthy
curl http://localhost:8000/health
# → {"status":"ok"}

# 5. Open the frontend
open http://localhost:3000
```

The scraper runs automatically on startup and will begin indexing the default game list. You can also trigger a one-shot scrape:

```bash
# Scrape a specific game manually
docker compose run --rm scraper python -m scraper.main --once "Catan"
```

### Run services individually (without Docker)

If you prefer running outside Docker, you need PostgreSQL (with pgvector) and Redis running locally.

```bash
# Terminal 1 — Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev

# Terminal 3 — Scraper (one-shot)
cd scraper
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python -m scraper.main --once "Root"
```

### Stopping

```bash
# Stop all containers
docker compose down

# Stop and delete all data (fresh start)
docker compose down -v
```

---

## Deploy to Railway (Production)

### Prerequisites

- A [Railway](https://railway.app/) account (free tier works for testing)
- The [Railway CLI](https://docs.railway.app/guides/cli) installed (`npm i -g @railway/cli`)

### Step-by-step

#### 1. Login to Railway CLI

```bash
railway login
```

#### 2. Create a new Railway project

```bash
railway init
# Pick a project name, e.g. "board-game-rule-assistant"
```

#### 3. Provision PostgreSQL and Redis

Go to your project at [railway.app](https://railway.app/dashboard), then:

1. Click **"+ New"** → **"Database"** → **"PostgreSQL"**
   - Railway's PostgreSQL includes pgvector by default
2. Click **"+ New"** → **"Database"** → **"Redis"**

Or via CLI:
```bash
railway add --plugin postgresql
railway add --plugin redis
```

#### 4. Set environment variables

In the Railway dashboard, go to **Project Settings** → **Variables** → **Shared Variables**:

| Variable | Value |
|----------|-------|
| `OPENAI_API_KEY` | `sk-your-key-here` |

The `railway.json` file wires `DATABASE_URL` and `REDIS_URL` automatically from the provisioned databases.

#### 5. Deploy

```bash
# Link your repo
railway link

# Deploy all services
railway up
```

Railway reads `railway.json` and deploys three services:
- **backend** → FastAPI on port 8000
- **frontend** → Next.js on port 3000
- **scraper** → Playwright worker (runs on a schedule)

#### 6. Expose the frontend publicly

In the Railway dashboard:
1. Click on the **frontend** service
2. Go to **Settings** → **Networking**
3. Click **"Generate Domain"** to get a public URL (e.g. `bgr-frontend.up.railway.app`)

Do the same for the **backend** service so the frontend can reach the API.

#### 7. Update the frontend API URL

After you have the backend's public domain, update the frontend's environment variable in the Railway dashboard:

```
NEXT_PUBLIC_API_URL=https://your-backend-domain.up.railway.app/api
```

Then redeploy the frontend.

#### 8. Verify

```bash
# Health check
curl https://your-backend-domain.up.railway.app/health

# Open your frontend
open https://your-frontend-domain.up.railway.app
```

### Redeploying after code changes

```bash
git add -A && git commit -m "your changes"
git push origin main

# Railway auto-deploys on push if GitHub integration is linked
# Otherwise, manually:
railway up
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/games/` | List all indexed games |
| `GET` | `/api/games/{id}` | Get game details + versions |
| `POST` | `/api/query/` | Ask a rule question |
| `GET` | `/api/query/session/{token}` | Get session info |
| `POST` | `/api/ocr/card` | Upload card image → rule lookup |
| `GET` | `/health` | Health check |

## Project Structure

```
board-game-rule-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + lifespan
│   │   ├── config.py            # Pydantic settings
│   │   ├── models/
│   │   │   ├── database.py      # SQLAlchemy models + pgvector
│   │   │   └── schemas.py       # Pydantic request/response
│   │   ├── routers/
│   │   │   ├── games.py         # Game CRUD
│   │   │   ├── query.py         # Question answering + sessions
│   │   │   └── ocr.py           # Camera OCR endpoint
│   │   └── services/
│   │       ├── vectorstore.py   # Embedding + similarity search
│   │       ├── cache.py         # Redis caching layer
│   │       └── inference.py     # LLM inference + 3-level system
│   ├── Dockerfile
│   └── requirements.txt
├── scraper/
│   ├── scraper/
│   │   ├── main.py              # Worker entry point (scheduled)
│   │   ├── crawler.py           # Playwright web crawler
│   │   ├── pdf_extractor.py     # PDF → chunks with images
│   │   └── ingestion.py         # Chunks → DB with embeddings
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx       # Root layout (dark mode)
│   │   │   ├── page.tsx         # Main chat UI
│   │   │   └── globals.css      # Night mode styles
│   │   └── lib/
│   │       └── api.ts           # Backend API client
│   ├── Dockerfile
│   └── package.json
├── railway.json                  # Railway multi-service orchestration
├── docker-compose.yml            # Local development
└── .env.example
```
