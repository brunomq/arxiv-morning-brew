# Trade-offs and limitations

Scope, hard limits and the simplifications I made on purpose.

## One user, one admin password

The app assumes a single user. Interests are global, there is no signup and no
per-user data isolation, and the home page can be read without logging in. Admin
access is one username and password plus a signed session cookie; fetching
papers and changing interests require that session (they return 403 without
it). Read-only demo mode bypasses the login but rejects writes, and its fixed
seeded snapshot ignores the 3-day window so the demo never runs empty.

The defaults in `config.py` are `admin` / `changeme` and a placeholder session
secret. Both must be overridden through env before anyone else can reach the
app, and `ADMIN_SESSION_SECRET` should be a long random string. Rotating it logs
out every admin session.

## SQLite and one process

SQLite through aiosqlite is right for one process and a personal paper list, and
wrong for concurrent writers or several replicas. Swapping `DATABASE_URL` for
PostgreSQL is the documented path and the async SQLAlchemy models already
support it.

APScheduler runs inside the app process. A second replica would run the digest
twice; the job has a busy guard, but the deployment should stay at one replica
either way.

The UI shows a recent window (3 days, capped) and does not browse old papers.
Everything stays in the database, I just never wrote the history page.

## Fetching and summaries

The digest looks at a 3-day window, so it is neither a backfill tool nor an
archive crawler. arXiv asks for rate limiting and fetches are serialized with a
delay, which means a broad category can take a while.

A failed paper is logged and skipped, not retried with backoff. The next
scheduled run or a manual fetch will see it again if it is still inside the
window.

Summaries come from an LLM and can be wrong. The raw abstract is always on the
page for that reason. Cost in the admin dashboard is an estimate from tokens
times the prices in config, not a bill. Interests are category filters: there
are no embeddings, no keyword scoring, nothing that ranks papers by relevance.

## Security and testing

All configuration, including the LLM API key, comes from `.env`. The app does
not encrypt it at rest or rotate anything. There is no TLS or reverse proxy
setup in the repo; put it behind a proxy or keep it on localhost.

The test suite mocks arXiv and the LLM providers and uses an in-memory database,
so it is fast and deterministic, but no test talks to the real arXiv API or a
live provider. Provider API drift would show up only when the app runs.

If a summary fails, the paper stays visible with its abstract and no summary. I
prefer a partial digest to a missing paper.
