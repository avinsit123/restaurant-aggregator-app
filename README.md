# Restaurant Finder

An agentic restaurant search API that uses Claude Haiku + Google Places to find and rank restaurants matching a user's natural-language query.

## Quick start

```bash
# Install dependencies
uv sync

# Run the server (requires .env.local with API keys and DATABASE_URL)
uv run uvicorn app.main:app --port 8000 --reload
```

The app starts at `http://localhost:8000`. API docs at `/docs`.

## Extracting agent transcripts

The extraction script pulls every agent conversation thread from the Neon Postgres checkpointer and writes human-readable transcripts to disk.

```bash
uv run python scripts/extract_transcripts.py
```

Each thread lands in its own folder under `transcripts/`:

```
transcripts/<thread_id>/
├── transcript.md   # human-readable markdown (queries, searches, picks)
└── data.json       # full structured dump (messages, FinalAnswer, Restaurant artifacts)
```

### What you get

- **`transcript.md`** — the user query, every search round with parameters and results, all model picks with matched claims, caveats, and reasons, plus the `FinalAnswer`.
- **`data.json`** — complete message history, deserialized `FinalAnswer`, all `Restaurant` candidates from tool artifacts, checkpoint timestamps.

### Requirements

- The same environment variables the app uses (`DATABASE_URL` in `.env.local`).
- A venv with all dependencies (`uv sync`).

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | Model calls via OpenRouter |
| `GOOGLE_PLACES_API_KEY` | Yes | Places Text Search and Geocoding |
| `DATABASE_URL` | Yes | Neon Postgres (checkpointer) |
| `MODEL` | No | Defaults to `anthropic/claude-sonnet-5.5` |
| `MAX_MODEL_CALLS` | No | Defaults to 20 |
| `MAX_SEARCH_CALLS` | No | Defaults to 4 |
| `MAX_BROWSE_CALLS` | No | Defaults to 15 |
| `HTTP_TIMEOUT_SECONDS` | No | Defaults to 15 |

Set these in `.env.local` (read automatically by pydantic-settings).
