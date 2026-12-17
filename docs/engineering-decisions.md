# Engineering decisions

Short notes on the choices behind the code and what they trade away. Limits
are documented in more detail in [trade-offs.md](trade-offs.md).

## Async, single process

FastAPI, SQLAlchemy 2.x in async mode, aiosqlite. One process runs the web app
and the in-process APScheduler job. That is enough for a single-user digest and
keeps the deployment to one container with one mounted volume. Multiple replicas
are out of scope until the database moves off SQLite (the models are already
portable; `DATABASE_URL` switch is the only change).

## Provider abstraction

Everything LLM-related goes through `providers/base.py::LLMProvider` (`summarize`
returns content + token usage + the served model name). `OpenAICompatibleProvider`
covers hosted APIs (OpenRouter etc.), LM Studio and llama.cpp; `OllamaProvider`
speaks Ollama's own API. Adding a provider means one class and one branch in
`get_provider()`, nothing else in the app changes. Provider errors surface to
the digest loop, which isolates the failure to that paper.

## Ingestion and rate limiting

The arXiv Atom API asks clients to be gentle: requests are serialised behind a
semaphore and delayed between categories (`fetch_categories`, default 3.5 s),
with retries and exponential backoff on 429/500/502/503, honouring `Retry-After`
when present. A broad category can therefore take a while; that is a deliberate
trade for not getting blocked.

## Deduplication and summary caching

Papers are keyed by `arxiv_id`; the same paper fetched under two categories is
processed once per run, and an existing `Summary` row means the LLM is not
called again. `scripts/benchmark.py` exercises the real pipeline against an
in-memory database with a counting fake provider: with 50% category overlap it
avoids 50% of LLM calls on a cold run and 100% on a warm run — 75% across both
simulated runs (see [benchmark-results.md](benchmark-results.md)).

## Fault isolation

Each paper is processed inside a try/except. A failing store or LLM call
increments the run's `failures` counter, logs the exception and continues with
the next paper, so one bad abstract cannot lose the whole digest.

## Digest run observability

Every `run_digest()` writes a `DigestRun` row: timestamps, status, categories,
papers fetched / new, summaries generated / cached, failures, and total time
spent in summarisation (for an average latency). The usage dashboard reads the
latest row plus lifetime totals — enough to tell "when did it last run, did it
work, what did it do" without adding a metrics stack to a single-user app.

## Cost estimates

Each LLM request is logged with prompt/completion/total tokens. Cost is computed
from optional per-million-token rates (`LLM_INPUT_COST_PER_1M` /
`LLM_OUTPUT_COST_PER_1M`); they default to 0, which is correct for local models
and gives $0.00 on a hosted endpoint until you set your provider's rates.

## Demo mode

`DEMO_MODE=1` swaps the app into a read-only showcase: startup seeds 16 real
arXiv papers (December 2026 snapshot) with pre-generated four-point summaries,
interests, usage logs and a digest run. The seed is a fixed snapshot, so demo
mode ignores the 3-day freshness window and the papers never expire. The
scheduler stays off, `POST /fetch` and `POST /interests` are rejected, and the
usage dashboard is readable without logging in. Nothing in demo mode makes an
external call or writes outside its own database. It exists so a reviewer can
`docker compose --profile demo up` and see a populated product in seconds.

## Security defaults

- The app refuses to start with the default `ADMIN_PASSWORD` / `ADMIN_SESSION_SECRET`
  unless `DEMO_MODE=1`; the error message says how to generate values.
- Admin credentials are compared in constant time (`secrets.compare_digest`).
- Fetching and interest edits require the admin session (403 without it); demo
  mode is the only unauthenticated path and it rejects writes.
- Session cookie: `SameSite=Lax`, plus `Secure` when `COOKIE_HTTPS_ONLY=true`.
- `/health` returns liveness and database connectivity only — no config values.

## Testing and CI

- Tests are hermetic: temporary SQLite files or in-memory engines, mocked arXiv
  and LLM HTTP calls, `TestClient` for the routes (including demo-mode guards
  and the RSS feed).
- `pytest --cov` enforces an 80% floor in CI; current line coverage is 85% (48 tests).
- CI also runs `ruff check`, `mypy` (strict-ish: typed defs required, no implicit
  optional) and a Docker image build.
