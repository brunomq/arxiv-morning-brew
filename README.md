# arxiv-morning-brew ☕📄

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Last commit](https://img.shields.io/github/last-commit/brunomq/arxiv-morning-brew)](https://github.com/brunomq/arxiv-morning-brew/commits/master) [![CI](https://github.com/brunomq/arxiv-morning-brew/actions/workflows/ci.yml/badge.svg)](https://github.com/brunomq/arxiv-morning-brew/actions/workflows/ci.yml)

A daily arXiv digest with LLM-generated bullet summaries, grouped by your interest
categories. FastAPI + SQLAlchemy + APScheduler + a provider-agnostic LLM client.

> **Recommended setup:** any hosted OpenAI-compatible API (OpenRouter and friends) —
> no GPU, no local model, works the same on Linux, macOS, and Windows.

> **Sanitization note:** public copy. Machine-specific paths, domains, and host
> details were replaced with placeholders (or removed). No credentials are in this
> repository; configuration is env-driven (`.env`, see `.env.example`).

Scope, limits and trade-offs: [`docs/trade-offs.md`](docs/trade-offs.md).

## Features

- 📥 **arXiv integration** — fetches recent papers (3-day window) per interest
  category, respecting arXiv's rate limits with a serialized, delayed fetch queue
- ✍️ **LLM summaries** — 3–5 concise bullet points per abstract
  (problem → method → results → why it matters)
- 🔌 **Provider-agnostic LLM** — any OpenAI-compatible endpoint (OpenRouter, LM Studio,
  llama.cpp server) or Ollama; swap via env vars
- 🗓️ **Daily digest** — APScheduler job at 07:00 UTC; plus a manual "Fetch Now" button
- 🖥️ **Minimal web UI** — home (papers + summaries), interests (arXiv category
  checkboxes), admin login + usage dashboard
- 📊 **LLM cost tracking** — every request logged (tokens + estimated cost) on the
  admin dashboard
- 🐳 **Docker / Podman ready** — one Dockerfile, one compose file, no host-specific
  scripts required for normal use

## Architecture

```mermaid
flowchart LR
    CRON["APScheduler<br/>07:00 UTC"] --> FETCH
    BTN["Fetch Now button"] --> FETCH
    FETCH["arxiv client<br/>serialized, rate-limited queue"] -->|"Atom API"| ARX["arXiv.org"]
    FETCH --> STORE["paper store<br/>dedupe by arxiv_id"]
    STORE --> DB[("SQLite / aiosqlite")]
    STORE --> SUM["summary service"]
    SUM --> LLM["LLM provider<br/>OpenAI-compatible or Ollama"]
    LLM --> LOG["llm_request_logs<br/>tokens + cost"]
    LOG --> DB
    SUM --> DB
    DB --> WEB["FastAPI · Jinja2<br/>home · interests · admin"]
    WEB --> USER["Browser"]
```

Module map: `db/` async SQLAlchemy models (users, interests, papers, summaries,
llm_request_logs) · `services/` arXiv client, paper store, summarizer ·
`providers/` OpenAI-compatible + Ollama abstraction · `jobs/` APScheduler +
daily digest · `api/` pages + admin routers. Swap `DATABASE_URL` for PostgreSQL later.

## Quick start — Docker (any OS)

Prerequisites: Docker (or Podman with the Docker CLI) and an LLM API key.

```sh
git clone <this-repo> arxiv-morning-brew && cd arxiv-morning-brew
cp .env.example .env      # edit: LLM_API_KEY (+ admin password / session secret)
mkdir -p data

docker compose up -d --build
# -> http://localhost:8000
```

Podman users: `./scripts/run-podman.sh` (Linux/macOS) or `.\scripts\run-podman.ps1`
(Windows + WSL) builds and launches the container for you — both load `.env`
themselves, so keep that file as the single source of configuration.

Or without compose:

```sh
docker build -t arxiv-morning-brew .
docker run -d --name arxiv-morning-brew -p 8000:8000 \
  -v "$(pwd)/data:/data" \
  --env-file .env \
  -e DATABASE_URL=sqlite+aiosqlite:////data/arxiv_morning_brew.db \
  arxiv-morning-brew
```

Same commands with `podman` instead of `docker` work on Linux/macOS. The `data/`
volume keeps the SQLite database across container restarts.

## Configuration — `.env`

Copy `.env.example` → `.env`, then point it at your LLM provider:

| Var | Purpose | Example (hosted API — recommended) |
|-----|---------|------------------------------------|
| `LLM_PROVIDER` | `openrouter` or `lmstudio` → OpenAI-compatible client; `ollama` → Ollama client | `openrouter` |
| `LLM_BASE_URL` | API base URL | `https://openrouter.ai/api/v1` |
| `LLM_MODEL` | Model id | `deepseek/deepseek-v4-flash` (or any model on your provider) |
| `LLM_API_KEY` | API key — **required for hosted providers** | `sk-or-v1-...` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Admin panel login | change from the defaults! |
| `ADMIN_SESSION_SECRET` | Session signing secret | random string |
| `DATABASE_URL` | SQLAlchemy URL (default `sqlite+aiosqlite:///data/arxiv_morning_brew.db`) | keep the default |

### Option A — hosted API (recommended)

```env
LLM_PROVIDER=openrouter
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=deepseek/deepseek-v4-flash
LLM_API_KEY=your-api-key-here
```

Any OpenAI-compatible provider works (OpenRouter, Together, Groq, a self-hosted
gateway, …) — only `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` change. This is the
recommended mode: no GPU, no model downloads, identical behaviour on every OS, and
the container needs plain internet access.

### Option B — local LLM server (optional)

Run any OpenAI-compatible server (llama.cpp `llama-server`, LM Studio, vLLM) or
Ollama, then:

```env
# llama.cpp / LM Studio on the HOST:
LLM_PROVIDER=lmstudio
LLM_BASE_URL=http://host.docker.internal:1234/v1
LLM_MODEL=<your-model-id>

# Ollama:
# LLM_PROVIDER=ollama
# LLM_BASE_URL=http://host.docker.internal:11434
# LLM_MODEL=llama3.2:3b
```

Container → host networking notes:

- **Docker Desktop** (macOS/Windows): `host.docker.internal` works out of the box.
- **Linux Docker/Podman**: use your bridge gateway (`172.17.0.1` by default) or run
  the container with `--network host`.
- Running the app **directly on the host** (local dev): use `http://localhost:1234/v1`.

## Quick start — local dev (no container, any OS)

Prerequisites: Python ≥ 3.11 and a reachable LLM endpoint.

```sh
python3 -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                 # edit LLM_API_KEY and admin creds
uvicorn arxiv_morning_brew.main:app --reload
# -> http://localhost:8000
```

Open `/interests`, pick categories, save — then hit **Fetch Now** (or wait for the
07:00 UTC digest).

## Admin panel

- Login: `/admin/login` — default `admin` / `changeme` (**override before exposing**)
- Dashboard: `/admin/dashboard` — total LLM requests, tokens, estimated cost, logs

## Tests

```sh
pytest tests/ -q
```

40 tests cover: arXiv Atom parsing (incl. malformed/empty feeds), rate-limit
serialization, error isolation, paper deduplication, both LLM providers (incl. HTTP
error paths), summary caching + request logging, the digest job
(busy-guard + isolation), and the web routes (home, interests, fetch, admin and
the RSS feed at `/feed.xml`).

## Helper scripts

- `scripts/run-podman.sh` — Linux/macOS launcher: loads `.env`, builds the image,
  runs the container on `http://localhost:8000`. The recommended path if you
  prefer Podman over Docker.
- `scripts/run-podman.ps1` — Windows + WSL launcher (see appendix below).

## Appendix — Windows + WSL + Podman (legacy setup, not needed normally)

The original development machine used rootless Podman inside a WSL machine, which
needs a couple of workarounds that plain Docker (or Podman on Linux/macOS) does not:

- `scripts/run-podman.ps1` (PowerShell) remaps `host.containers.internal` to the WSL
  gateway (on that setup the default resolves to a link-local address that refuses
  connections) and publishes the app on the VM IP instead of `localhost`.
- `scripts/fix-localhost.bat` (run once, as Administrator) adds a Windows
  portproxy so `http://localhost:8000` forwards to the WSL VM IP.

Documented for reference; on Linux/macOS (or Docker Desktop on Windows) you do not
need them.

## Roadmap

- PostgreSQL backend (swap `DATABASE_URL`)
- Real user auth (currently admin-only via env creds)
- Grouped-by-category home page layout
- OpenRouter cost estimation per model