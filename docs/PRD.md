# arxiv-morning-brew — Product Requirements Document

> **Note (public copy):** this PRD records the original MVP, which was built
> around Podman on Windows. The shipped README is the current truth: hosted
> LLM API (OpenAI-compatible) is the recommended mode and the container runs
> on **any OS via Docker** (Podman works too). Windows/WSL specifics below are
> historical context, not requirements.

> A cozy daily digest for academic researchers. Users pick arXiv categories of interest and each morning see the newest papers, summarized into bite-sized bullet points.

---

## 1. Vision

Make it effortless for researchers to stay on top of their field. Instead of manually browsing arXiv, they log in each morning to a curated list of the latest papers with clear, readable summaries.

## 2. Goals

- **MVP Goal**: A single-user (no auth) web app where the user selects arXiv categories, clicks "fetch", and sees the last 3 days of papers summarized into bullet points.
- **Future Goal**: Multi-user app with research groups, paper sharing, comments, email digests, and cost tracking for the admin.

## 3. Target Users

- Academic researchers who want a daily arXiv digest.
- Admin (the project owner) who wants to monitor LLM usage and costs.

## 4. Functional Requirements

### MVP (Must-Have)

| ID | Requirement | Priority |
|----|-------------|----------|
| F1 | User can select one or more arXiv categories from a predefined list. | P0 |
| F2 | App fetches papers from selected categories submitted in the last 3 days. | P0 |
| F3 | App respects arXiv rate limits (~1 req / 3 sec) using a queue. | P0 |
| F4 | App generates a bullet-point summary for each paper using an LLM. | P0 |
| F5 | User sees a list of the latest papers with title, authors, published date, and summary. | P0 |
| F6 | Admin can log in to a separate admin panel. | P0 |
| F7 | Admin panel shows LLM request logs: provider, model, tokens, estimated cost, timestamp. | P0 |
| F8 | App runs in a container on any OS (Docker; Podman-compatible). | P0 |

### Future (Nice-to-Have)

| ID | Requirement | Priority |
|----|-------------|----------|
| F9 | Multi-user registration and login via email/password. | P1 |
| F10 | Research groups: users create/join groups and share papers. | P1 |
| F11 | Comments on shared papers inside groups. | P1 |
| F12 | Daily email digest of new papers. | P1 |
| F13 | PDF full-text summarization (not just abstract). | P2 |
| F14 | Author following. | P2 |
| F15 | Citation counts via Semantic Scholar. | P2 |
| F16 | Export to Zotero / Mendeley. | P2 |
| F17 | Dark mode and a polished React/Vue frontend. | P2 |

## 5. Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NF1 | Provider-agnostic LLM abstraction: initially Ollama (local), future OpenRouter. |
| NF2 | SQLite database for MVP, with schema ready for PostgreSQL migration. |
| NF3 | Minimal Jinja2 frontend for MVP; replaceable by a modern SPA later. |
| NF4 | Daily fetch must be automatic (scheduler) and idempotent. |
| NF5 | LLM requests must be logged for cost monitoring. |
| NF6 | Code must be testable with pytest. |
| NF7 | Container setup for one-command local run (Docker Compose; Podman works too). |

## 6. Tech Stack

| Layer | Choice |
|-------|--------|
| Language | Python 3.11+ |
| Web Framework | FastAPI |
| Frontend | Jinja2 server-rendered templates |
| Database | SQLite (SQLAlchemy + aiosqlite) |
| HTTP Client | httpx (async) |
| Scheduler | APScheduler |
| LLM | LMStudio (OpenAI-compatible local) via provider-agnostic client; Ollama/OpenRouter pluggable |
| Admin Auth | Simple seeded admin user with env-based credentials |
| Container | Docker on any OS (Podman-compatible) |
| Testing | pytest, pytest-asyncio, httpx |

## 7. Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│           Container (Docker or Podman, any OS)            │
│  ┌───────────────────────────────────────────────────────┐  │
│  │            arxiv-morning-brew container               │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  │  │
│  │  │  FastAPI App │  │  APScheduler │  │   SQLite   │  │  │
│  │  │  (Web UI)    │  │  (Daily job) │  │   /data    │  │  │
│  │  └──────┬───────┘  └──────┬───────┘  └────────────┘  │  │
│  │         │                 │                         │  │
│  │         └─────────┬───────┘                         │  │
│  │                   │                                 │  │
│  │         ┌─────────▼─────────┐                       │  │
│  │         │  arXiv API Queue  │                       │  │
│  │         │  (rate-limited)   │                       │  │
│  │         └─────────┬─────────┘                       │  │
│  └───────────────────┬─────────────────────────────────┘  │
│                      │                                     │
│         ┌────────────┼────────────┐                        │
│         ▼            ▼            ▼                        │
│   export.arxiv.org   Ollama (local)    OpenRouter (future)│
└─────────────────────────────────────────────────────────────┘
```

## 8. Data Model

### MVP Entities

```
User
  - id (PK)
  - email
  - is_admin
  - created_at

Interest
  - id (PK)
  - user_id (FK)
  - arxiv_category (e.g., "quant-ph", "cs.AI")
  - keywords (optional free text, nullable)
  - created_at

Paper
  - id (PK)
  - arxiv_id (unique, e.g., "2501.12345")
  - title
  - authors (JSON list)
  - abstract
  - pdf_url
  - published_date
  - categories (JSON list)
  - fetched_at

Summary
  - id (PK)
  - paper_id (FK)
  - content (markdown/text)
  - provider (e.g., "ollama")
  - model (e.g., "llama3.2:3b")
  - created_at

LlmRequestLog
  - id (PK)
  - provider
  - model
  - endpoint
  - prompt_tokens
  - completion_tokens
  - total_tokens
  - estimated_cost_usd
  - raw_request (truncated/sanitized)
  - raw_response (truncated)
  - created_at
```

### Future Entities

```
ResearchGroup
  - id, name, created_at

UserGroup
  - user_id, group_id, role

GroupPaper
  - id, group_id, paper_id, suggested_by_user_id, note, created_at

Comment
  - id, group_paper_id, user_id, content, created_at

Digest
  - id, user_id, date, sent_at
```

## 9. API Design (High-Level)

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | Home page with latest papers for the default user. |
| GET | `/interests` | Page to select arXiv categories. |
| POST | `/interests` | Save selected categories. |
| POST | `/fetch` | Trigger manual fetch (respects queue). |
| GET | `/admin/login` | Admin login form. |
| POST | `/admin/login` | Admin login action. |
| GET | `/admin/dashboard` | LLM usage stats and logs. |
| GET | `/admin/logout` | Clear admin session. |
| GET | `/health` | Health check for the running container. |

## 10. User Flow

1. User opens app at `http://localhost:8000/`.
2. Sees latest papers already fetched by the daily job (or a "no papers yet" state).
3. Clicks "My Interests" and selects categories like `quant-ph`, `cs.AI`.
4. Clicks "Save Interests".
5. Clicks "Fetch Now" or waits for the daily scheduler.
6. App queues arXiv requests, fetches papers, generates summaries, stores them.
7. Home page refreshes with new papers and bullet-point summaries.

## 11. Admin Panel

- Separate login at `/admin/login`.
- Dashboard shows:
  - Total LLM requests today / this week / all time.
  - Estimated cost summary.
  - Per-model token usage.
  - Table of recent LLM requests with timestamp, provider, model, tokens, cost.

## 12. LLM Provider Strategy

### Interface

```python
class LLMProvider(Protocol):
    async def summarize(self, text: str) -> LLMResponse: ...
```

### llama.cpp server (default for local development)

- Run any OpenAI-compatible server (`llama-server`, LM Studio, vLLM) on the host.
- Endpoint when running the app locally: `http://localhost:1234/v1`.
- Endpoint from inside the container: `http://host.containers.internal:1234/v1`
  (Podman) or `http://host.docker.internal:1234/v1` (Docker Desktop) — see the
  README's container → host networking notes.
- Cost: tracked as `$0.0000`.

### Ollama (alternative local)

- Endpoint: `http://host.containers.internal:11434` (Podman) or
  `http://host.docker.internal:11434` (Docker Desktop) when running in a container.
- Model: configurable, e.g. `llama3.2:3b`.
- Cost: tracked as `$0.0000`.

### OpenRouter (future)

- Endpoint: `https://openrouter.ai/api/v1/chat/completions`.
- Model: configurable via env var.
- Cost: parsed from response if available, otherwise estimated from token counts.

## 13. arXiv Fetching Strategy

- Build query per selected category: `cat:quant-ph`.
- Add date filter using arXiv's `submittedDate` range.
- Sort by `submittedDate` descending.
- Fetch with `max_results=50` per category, then filter to last 3 days locally (arXiv date filtering in query is not exact).
- Use an async queue + semaphore to enforce ~1 request per 3 seconds.
- Store unique papers by `arxiv_id`; skip duplicates.

## 14. Summary Prompt

Default system prompt:

> Summarize the following academic paper abstract into 3-5 concise bullet points. Focus on: (1) the problem being addressed, (2) the method or approach, (3) the key results or contribution, and (4) why it matters. Use clear, accessible language.

## 15. Deployment

- Run with **Docker** on any OS (`docker compose up -d --build`); Podman works
  as a drop-in (`podman compose up` or `./scripts/run-podman.sh` on Linux/macOS,
  `scripts/run-podman.ps1` on Windows + WSL — see the README appendix).
- Persist SQLite in `./data` mounted to `/data`.
- Expose port `8000`.
- Admin credentials seeded via environment variables.
- For a local LLM, run the server on the host and point `LLM_BASE_URL` at it
  (see the README's container → host networking notes).

## 16. Assumptions & Open Questions

- MVP ships without end-user auth; the default user is implicit.
- Admin credentials are provided via env vars on first run.
- A local LLM server (if used) must be reachable from the container — see the
  README's container → host networking notes.
- Cost estimation for OpenRouter will be approximate until actual pricing is integrated.

## 17. Success Criteria

- A user can select categories, fetch papers, and see summaries within 2 minutes.
- The daily scheduler fetches new papers automatically without duplicates.
- The admin panel accurately reflects LLM usage.
- The app runs with `docker compose up -d --build` on any OS (or the equivalent Podman commands).
