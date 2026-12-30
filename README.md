# Restaurant Finder

**Live app:** https://findmybite.dev/

An agentic restaurant search app that handles nuanced, multi-constraint dining queries (dietary needs, neighborhood, budget, vibe, hours).

[Architecture](#architecture) · [Performance & Cost](#performance--cost) · [Run Locally](#run-locally) · [Environment Variables](#environment-variables)

---

## Architecture

### System Overview

```mermaid
flowchart LR
    UI["React + Leaflet UI"] --> CF["Cloudflare (DNS, TLS, WAF & Worker Proxy)"]
    CF --> API["FastAPI (Cloud Run)"]
    API <--> PG["Neon Postgres (LangGraph Checkpointer)"]
    API --> OR["OpenRouter (Claude Haiku 5.5)"]
    API --> GP["Google Places, Geocoding & Photos"]
    API --> WEB["Restaurant Websites (SSRF-safe fetch)"]
    API -.-> AX["Arize AX (OTel Traces)"]
```

### Inside the Agent

![Inside the Restaurant Finder Agent](docs/agent-architecture.jpg)

---

## Performance & Cost

Measured from **99 completed traces** on `anthropic/claude-haiku-5.5` (78 initial searches, 21 multi-turn refinements) via Arize AX:

| Metric | All Queries (`n=99`) | Initial Search (`n=78`) | Refinement (`n=21`) |
| :--- | :---: | :---: | :---: |
| **Agent Latency (p50)** | 16.9 s | 18.3 s | 14.4 s |
| **Agent Latency (p95)** | 48.1 s | 48.3 s | 28.6 s |
| **Agent Latency (p99)** | 60.9 s | 62.0 s | 30.3 s |
| **Avg LLM Cost (OpenRouter)** | `$0.0034` | `$0.0032` | `$0.0040` |
| **Prompt Cache Read Rate** | 61.3% | 53.4% | 75.8% |
| **Avg LLM Calls / Query** | 2.8 | 2.9 | 2.4 |
| **Avg Google Places Calls** | 1.39 | 1.59 | 0.67 |
| **Avg Website Browses** | 1.18 | 0.78 | 2.67 |

**Notes:**
- **Latency** is end-to-end LangGraph execution time (all LLM turns + Google Places + website browsing). Parallel Google Photo lookups run right after and add ~1–2 s (capped at a 3 s timeout). Responses are returned as synchronous JSON rather than streamed, so end-to-end latency is reported instead of TTFT/TPOT.
- **LLM cost** is exact billed OpenRouter usage (`p50: $0.0025`, `p95: $0.0080`). Sticky OpenRouter sessions drive a **75.8%** prompt-cache read rate on refinements, and **67%** of refinements (14/21) re-rank existing candidates without calling Google Places again.

---

## Run Locally

### Prerequisites

- Python 3.11+ and [`uv`](https://docs.astral.sh/uv/)
- Node.js 22+ (to run or build the frontend)
- API keys / connection strings: [OpenRouter](https://openrouter.ai/), [Google Places & Geocoding API](https://developers.google.com/maps/documentation/places/web-service/overview), and a [Neon Postgres](https://neon.tech/) database

### 1. Configure environment variables

```bash
cp .env.example .env.local
```

Fill in `OPENROUTER_API_KEY`, `GOOGLE_PLACES_API_KEY`, and `DATABASE_URL` in `.env.local` (loaded automatically by `pydantic-settings`).

### 2. Start the backend

```bash
uv sync
uv run uvicorn app.main:app --port 8080 --reload
```

- API runs at `http://localhost:8080`
- Interactive OpenAPI docs at `http://localhost:8080/docs`
- Health check at `http://localhost:8080/health`

### 3. Run the frontend

**Development mode** (hot reload, proxies `/searches` and `/health` to `localhost:8080`):

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

**Production build** (outputs to `static/`, served directly by FastAPI at `http://localhost:8080`):

```bash
npm --prefix frontend run build
```

### 4. Run tests

```bash
# Backend
uv run pytest

# Frontend (typecheck + lint + Vitest)
npm --prefix frontend run check
```

---

## Environment Variables

Set these in `.env.local` for local development or as runtime env vars in production:

| Variable | Required | Default | Purpose |
| :--- | :---: | :--- | :--- |
| `OPENROUTER_API_KEY` | Yes | — | LLM calls via OpenRouter |
| `GOOGLE_PLACES_API_KEY` | Yes | — | Google Places Text Search, Photos, and Geocoding |
| `DATABASE_URL` | Yes | — | Neon pooled Postgres connection string (LangGraph checkpointer) |
| `MODEL` | No | `anthropic/claude-haiku-5.5` | OpenRouter model ID |
| `MAX_MODEL_CALLS` | No | `20` | Per-run LLM call guardrail |
| `MAX_SEARCH_CALLS` | No | `4` | Per-run `search_google_places` call guardrail |
| `MAX_BROWSE_CALLS` | No | `15` | Per-run `browse_website` call guardrail |
| `HTTP_TIMEOUT_SECONDS` | No | `15` | Outbound HTTP timeout for Google and website fetches |
| `VISITOR_DAILY_SEARCHES` | No | `10` | Searches and refinements per IP address per day |
| `SITE_DAILY_SEARCHES` | No | `100` | Searches and refinements per day for the whole site |
| `SITE_MONTHLY_SEARCHES` | No | `1000` | Searches and refinements per month for the whole site |
| `RATE_LIMIT_STORAGE_URL` | No | `memory://` | Where the limits are counted. Memory resets on restart and is per instance; a Redis URL (`rediss://...`) is shared and kept |
| `ARIZE_SPACE_ID` | No | — | Arize AX space ID (tracing stays off unless both Arize vars are set) |
| `ARIZE_API_KEY` | No | — | Arize AX API key for OpenTelemetry trace export |
