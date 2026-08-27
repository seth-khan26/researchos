# ResearchOS

**Senior-Level Multi-Agent Research Assistant**

ResearchOS takes a complex research question, decomposes it into research dimensions, investigates them in parallel using specialized AI agents, verifies evidence across sources, and produces a fully cited research report — all while you watch it happen in real time.

---

## Features

### Multi-Agent Pipeline

| Agent | Role |
|---|---|
| **Research Planner** | Understands the question, identifies research dimensions, creates a structured plan |
| **Search Strategist** | Converts each dimension into high-quality targeted search queries |
| **Web Researcher** | Executes searches concurrently, fetches and deduplicates web pages |
| **Evidence Extractor** | Converts raw web pages into structured claims + evidence snippets |
| **Fact Checker** | Independently verifies top claims, detects contradictions, assigns verdicts |
| **Synthesizer** | Writes a professional markdown report from verified evidence with inline citations |
| **Citation Checker** | Audits citation integrity — ensures no fabricated references |

### Research Quality Scoring

Every completed research session gets a quality score calculated from real system metrics (not LLM-generated):

- **Source Quality** — number and diversity of sources found
- **Evidence Coverage** — evidence items extracted relative to research scope
- **Claim Verification** — ratio of confirmed/qualified claims to total verified
- **Citation Coverage** — fraction of factual claims with citations (from Citation Checker)

### Live Research Workspace

- Real-time agent activity feed via **Server-Sent Events (SSE)**
- Live progress bar with phase tracking (planning → research → fact-check → synthesis)
- Expandable agent cards showing queries used, sources found, execution time
- Verified claims panel with confidence scores and contradiction notes
- Evidence explorer with clickable excerpts

### Three-Panel UI

```
┌──────────────────┬──────────────────────────────────┬────────────────────┐
│  Research List   │      Research Workspace           │  Evidence Panel    │
│                  │                                   │                    │
│  + New Research  │  Question                         │  Sources           │
│                  │  Progress bar                     │  Claims            │
│  Recent:         │  Agent Activity                   │  Evidence snippets │
│  · Kafka vs ...  │  Verified Claims                  │                    │
│  · SaaS Auth     │  ──────────────────────────────   │                    │
│  · Vector DBs    │  [Workspace] [Final Report]       │                    │
└──────────────────┴──────────────────────────────────┴────────────────────┘
```

### Research Depths

| Depth | Dimensions | Est. Time |
|---|---|---|
| Quick | 2–3 | ~2 min |
| Standard | 4–5 | ~5 min |
| Deep | 6–8 | ~12 min |

### Output Formats

- **Research Report** — full multi-section report
- **Executive Summary** — concise 1–2 page summary with key findings
- **Technical Comparison** — comparison table + analysis
- **Recommendation** — decision-focused output with clear action items

---

## Architecture

```
Frontend (Next.js)
       │
       ▼  REST + SSE
FastAPI Backend
       │
       ├──▶ PostgreSQL  (persistent: projects, sources, evidence, claims, reports)
       ├──▶ Redis        (job queue, rate limiting, SSE pub/sub for live events)
       │
       └──▶ Research Worker (async, background task)
               │
               ▼
         Research Planner
               │
       ┌───────┼───────┐
       ▼       ▼       ▼
  Researcher Researcher Researcher   (concurrent, semaphore-limited)
       │
       ▼
  Evidence Extractor
       │
       ▼
  Fact Checker
       │
       ▼
  Synthesizer
       │
       ▼
  Citation Checker
       │
       ▼
  Final Report  ──▶  PostgreSQL
```

### Key Design Decisions

- **Evidence is first-class data** — claims, excerpts, confidence scores, source metadata are all persisted in PostgreSQL, not passed as raw text between agents
- **Asynchronous by design** — research runs in FastAPI background tasks; API never blocks
- **Structured agent outputs** — all agents return Pydantic-validated JSON, never arbitrary strings
- **Concurrent research** — dimensions researched in parallel with configurable semaphore limits
- **Traceable reports** — every claim in the final report is backed by a citation to a real source
- **Failure isolation** — a single failed source or agent run does not abort the research session

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 16 |
| Cache / Queue | Redis 7 |
| Real-time | Server-Sent Events (SSE) via Redis pub/sub |
| LLM | OpenAI-compatible endpoint (HuggingFace router, Llama 3.3-70B) |
| Web Search | Tavily API (with DuckDuckGo fallback — no key required) |
| HTTP / Parsing | httpx, BeautifulSoup4, lxml |
| Retry / Resilience | tenacity (exponential backoff, 3 retries) |

---

## Setup

### Prerequisites

- Docker + Docker Compose
- Python 3.11+
- Node.js 20+

### 1. Clone / navigate to the project

```bash
cd "Seth Khan/research"
```

### 2. Configure environment

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and set your credentials:

```env
# Required — HuggingFace or any OpenAI-compatible endpoint
LLM_API_KEY=hf_your_key_here
LLM_BASE_URL=https://router.huggingface.co/v1
LLM_MODEL=meta-llama/Llama-3.3-70B-Instruct

# Optional — for better search results (falls back to DuckDuckGo if not set)
TAVILY_API_KEY=tvly_your_key_here
```

### 3. Start infrastructure

```bash
docker compose up -d
```

This starts PostgreSQL (port 5432) and Redis (port 6379).

### 4. Start the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

- API: http://localhost:8001
- Docs: http://localhost:8001/docs

### 5. Start the frontend

```bash
cd frontend
npm install
npm run dev                      # runs on port 3001
```

- App: http://localhost:3001

### One-command startup

```bash
chmod +x start.sh && ./start.sh
```

---

## API Reference

### Research

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/research` | List all research projects |
| `POST` | `/api/research` | Create and start a new research |
| `GET` | `/api/research/{id}` | Get full research detail (tasks, agents, evidence, claims, report) |
| `DELETE` | `/api/research/{id}` | Delete a research project |

### Sources & Evidence

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/research/{id}/sources` | Get all sources for a research |
| `GET` | `/api/research/{id}/evidence` | Get all evidence items |
| `GET` | `/api/research/{id}/report` | Get the final report |

### Streaming

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/research/{id}/stream` | SSE stream of live research events |

#### SSE Event Types

```
research.started          research.completed        research.failed
planner.started           planner.completed
strategist.started        researcher.started        researcher.completed
extractor.started         extractor.completed
source.discovered         evidence.extracted
fact_check.started        fact_check.completed
synthesis.started         synthesis.completed
report.completed
progress.updated          heartbeat
```

### Create Research — Request Body

```json
{
  "question": "Compare Kafka, Pulsar, and Redpanda for a high-throughput SaaS platform",
  "context": "We need to process 1M events/sec with exactly-once semantics",
  "depth": "standard",
  "output_format": "technical_comparison",
  "sources": ["web", "academic", "documentation"]
}
```

---

## Database Schema

```
research_projects   — id, title, question, context, status, depth, progress
research_tasks      — id, research_id, dimension, description, status, order
agent_runs          — id, research_id, agent_type, status, tokens, error, metadata
sources             — id, research_id, url, title, domain, source_type, relevance_score
evidence            — id, source_id, research_id, claim, excerpt, confidence
claims              — id, research_id, claim, verdict, confidence, contradiction
reports             — id, research_id, content, quality_score, source_quality, ...
report_citations    — id, report_id, source_id, citation_number, citation_text
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `LLM_BASE_URL` | HuggingFace router | OpenAI-compatible LLM endpoint |
| `LLM_MODEL` | Llama-3.3-70B-Instruct | Model name |
| `LLM_API_KEY` | — | API key for LLM endpoint |
| `TAVILY_API_KEY` | — | Tavily search key (optional) |
| `DATABASE_URL` | localhost:5432/researchos | PostgreSQL connection |
| `REDIS_URL` | localhost:6379/0 | Redis connection |
| `CORS_ORIGINS` | http://localhost:3001 | Allowed frontend origins |
| `MAX_CONCURRENT_RESEARCHERS` | 5 | Max parallel research dimensions |
| `MAX_SOURCES_PER_TASK` | 8 | Max sources fetched per dimension |

---

## Project Structure

```
research/
├── docker-compose.yml          # PostgreSQL + Redis
├── start.sh                    # One-command startup
├── backend/
│   ├── main.py                 # FastAPI entrypoint
│   ├── requirements.txt
│   ├── .env
│   └── app/
│       ├── agents/             # 7 specialized agents
│       │   ├── base.py         # LLM client, retry logic
│       │   ├── planner.py
│       │   ├── strategist.py
│       │   ├── researcher.py
│       │   ├── extractor.py
│       │   ├── fact_checker.py
│       │   ├── synthesizer.py
│       │   └── citation_checker.py
│       ├── orchestration/
│       │   ├── executor.py     # Main agent pipeline orchestrator
│       │   └── state.py        # Shared research state
│       ├── api/
│       │   ├── research.py
│       │   ├── sources.py
│       │   ├── reports.py
│       │   └── stream.py       # SSE endpoint
│       ├── tools/
│       │   ├── web_search.py   # Tavily / DuckDuckGo
│       │   └── webpage_reader.py
│       ├── models/             # SQLAlchemy ORM models
│       ├── schemas/            # Pydantic schemas
│       └── core/               # Config, DB, Redis
└── frontend/
    ├── app/
    │   ├── page.tsx            # Home — research list
    │   ├── research/
    │   │   ├── new/page.tsx    # Research creation form
    │   │   └── [id]/page.tsx   # Live research workspace
    │   └── globals.css
    ├── next.config.ts          # API proxy to backend
    └── package.json
```
