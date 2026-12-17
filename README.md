# ☕ arXiv Morning Brew

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Last commit](https://img.shields.io/github/last-commit/brunomq/arxiv-morning-brew)](https://github.com/brunomq/arxiv-morning-brew/commits/master) [![CI](https://github.com/brunomq/arxiv-morning-brew/actions/workflows/ci.yml/badge.svg)](https://github.com/brunomq/arxiv-morning-brew/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)

**A personal research assistant that turns new arXiv papers into a daily, AI-powered reading digest.**

Choose your research interests, automatically discover new papers, and get concise summaries of their methods, findings and contributions. Run it locally with Docker, or connect your preferred LLM provider.

`Python` · `FastAPI` · `SQLAlchemy` · `Docker` · `LLMs` · `GitHub Actions`

[Demonstration](#demo-mode-try-it-without-an-api-key) · [Quick start](#quick-start) · [Architecture](#architecture) · [Engineering decisions](docs/engineering-decisions.md) · [Trade-offs](docs/trade-offs.md)

![Digest page — demo mode with seeded sample data](docs/screenshot-digest.jpg)

## Why I built this

Keeping up with several arXiv categories means scanning dozens of new abstracts
every morning. arXiv Morning Brew automates that: it pulls the recent window for
the categories I follow, deduplicates papers that appear in several of them,
and turns each abstract into a short structured summary (problem, method,
results, why it matters). It also gave me a reason to build async ingestion,
provider-independent LLM integration and reliable background processing into a
small app that is actually useful every day.

## Engineering highlights

- **Serialized, rate-limited ingestion** from the arXiv Atom API — bounded
  concurrency, delays between requests, retry with exponential backoff and
  `Retry-After` support.
- **Provider-agnostic LLM layer** — any OpenAI-compatible endpoint (OpenRouter,
  Together, LM Studio, llama.cpp) or Ollama, selected via env vars.
- **Deduplication + summary caching** — the same paper fetched under multiple
  categories is summarised once; existing summaries are reused. Reduced
  inference requests by **75% across two simulated digest runs with 50%
  category overlap** ([benchmark results](docs/benchmark-results.md)).
- **Fault isolation** — a failing paper is logged and skipped; the rest of the
  digest still completes.
- **Observable runs** — each digest records fetched/new/summarized/cached/failed
  counts and average summary latency; the usage dashboard shows them alongside
  token usage and configurable cost estimates.
- **Read-only demo mode** with seeded sample data — no API key, no network, no
  scheduler: `docker compose --profile demo up`.
- **Tested and typed** — 48 tests, 85% line coverage, `mypy` strict-ish typing
  and `ruff`, all enforced in GitHub Actions along with the image build.

## Demo mode (try it without an API key)

```sh
docker compose --profile demo up
# -> http://localhost:8000
```

Demo mode serves **16 real arXiv papers** (December 2026 snapshot across 5
categories) with pre-generated four-point summaries, interests, LLM usage
history and a completed digest run. Titles link to the actual papers, so you
can check any summary against its abstract. The seeded snapshot never expires —
demo mode ignores the 3-day freshness window. It makes no external calls,
starts no scheduler, and rejects writes (fetch and interest edits are
disabled). The usage dashboard is readable at `/admin/dashboard` without
credentials.

![Usage dashboard — demo mode](docs/screenshot-usage.jpg)

## Quick start

### Option A — Docker (recommended)

```sh
git clone https://github.com/brunomq/arxiv-morning-brew.git && cd arxiv-morning-brew
cp .env.example .env      # set ADMIN_PASSWORD, ADMIN_SESSION_SECRET and your LLM settings
mkdir -p data
docker compose --profile app up -d --build
# -> http://localhost:8000
```

The app refuses to start while `ADMIN_PASSWORD` / `ADMIN_SESSION_SECRET` are
still the defaults — generate a secret with
`python -c "import secrets; print(secrets.token_urlsafe(32))"` and put it in
`.env`. Podman works the same way; `scripts/run-podman.sh` loads `.env`, builds
and runs the container for you.

Sign in at `/admin/login` with the `ADMIN_USERNAME` / `ADMIN_PASSWORD` you set,
open `/interests`, pick categories and save — then hit **Refresh** on the digest
page (or wait for the 07:00 UTC scheduled run). Fetching and interest changes
require that admin session; without it the writes return 403 and the UI points
to the login page.

### Option B — local development

```sh
python3 -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                 # edit admin + LLM settings
uvicorn arxiv_morning_brew.main:app --reload
# -> http://localhost:8000
```

## Configuration

| Variable | Purpose | Example |
|---|---|---|
| `LLM_PROVIDER` | `openrouter`/`lmstudio` → OpenAI-compatible client; `ollama` → Ollama client | `openrouter` |
| `LLM_BASE_URL` | API base URL | `https://openrouter.ai/api/v1` |
| `LLM_MODEL` | Model id | `deepseek/deepseek-v4-flash` |
| `LLM_API_KEY` | API key (required for hosted providers) | `sk-or-v1-...` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Admin panel login; the app refuses to boot with the default password | set your own |
| `ADMIN_SESSION_SECRET` | Session signing secret | long random string |
| `LLM_INPUT_COST_PER_1M` / `LLM_OUTPUT_COST_PER_1M` | USD per 1M tokens for cost estimates (0 for free/local) | `3` / `15` |
| `COOKIE_HTTPS_ONLY` | Send the session cookie over HTTPS only (set `true` behind TLS) | `false` |
| `DEMO_MODE` | Read-only seeded demo; no scheduler, no network calls | `0` |
| `DATABASE_URL` | SQLAlchemy URL (default SQLite file) | `sqlite+aiosqlite:///data/arxiv_morning_brew.db` |

**Hosted API (recommended):** any OpenAI-compatible provider works — only the
three `LLM_*` values change, no GPU or model download needed.

**Local LLM server (optional):** run llama.cpp `llama-server`, LM Studio, vLLM
or Ollama and point `LLM_BASE_URL` at it. Inside a container on Docker Desktop
use `http://host.docker.internal:1234/v1` (or the bridge gateway on Linux);
running directly on the host, use `http://localhost:1234/v1`.

## Architecture

![Scheduled or manual ingestion reads arXiv, calls an LLM and writes papers, summaries, usage and digest run stats to SQLite for FastAPI.](docs/architecture/digest.svg)

Module map: `db/` async SQLAlchemy models (users, interests, papers, summaries,
llm_request_logs, digest_runs; `demo.py` seeds demo data) · `services/` arXiv
client, paper store, summarizer, pricing · `providers/` OpenAI-compatible +
Ollama abstraction · `jobs/` APScheduler + digest orchestration · `api/` pages,
RSS feed and admin routers.

## Tests and quality

```sh
pip install -e ".[dev]"
pytest -q                                          # 48 tests
pytest --cov=arxiv_morning_brew --cov-report=term  # ~85% line coverage
ruff check src tests
mypy
python scripts/benchmark.py                        # caching benchmark (75% fewer calls over 2 runs)
```

Tests are hermetic (temporary/in-memory SQLite, mocked arXiv/LLM HTTP,
`TestClient` routes). CI runs ruff, mypy, pytest with an 80% coverage floor and
a Docker build on every push.

## Documentation

- [Engineering decisions](docs/engineering-decisions.md) — why async/single
  process, provider abstraction, caching, demo mode, security defaults.
- [Trade-offs and limitations](docs/trade-offs.md) — single-user scope, SQLite,
  in-process scheduler, best-effort summaries.
- [Benchmark results](docs/benchmark-results.md) — cache/dedupe call savings.
- [Legacy Windows + WSL + Podman notes](docs/legacy-wsl.md) — only for the
  original dev machine setup.

## Roadmap

- PostgreSQL backend (swap `DATABASE_URL`)
- Multi-user accounts with real auth (today: one implicit user + admin login)
- Embedding-based ranking within categories
- Cost budgets and alerting

---

*This repository is a sanitized public copy of a personal project; host-specific
paths, domains and identifiers were replaced with placeholders. No credentials
are stored in the repository — configuration is environment-driven
(`.env`, see `.env.example`).*