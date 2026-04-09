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

## Local Development

### Prerequisites

- Docker & Docker Compose
- An OpenAI API key

### Quick Start

```bash
# 1. Clone and configure
cd board-game-rule-assistant
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY

# 2. Start all services
docker compose up --build

# 3. Access
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# API docs: http://localhost:8000/docs
```

### Run services individually

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Scraper (one-shot for a specific game)
cd scraper
pip install -r requirements.txt
playwright install chromium
python -m scraper.main --once "Root"
```

## Deploy to Railway

1. Push this repo to GitHub/GitLab
2. Create a new Railway project
3. Connect your repo — Railway will auto-detect `railway.json`
4. Add a shared variable `OPENAI_API_KEY` in the project settings
5. Railway will provision PostgreSQL (with pgvector) and Redis automatically
6. After deploy, run the pgvector extension init:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
   (The backend also runs this on startup via `init_db()`)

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
