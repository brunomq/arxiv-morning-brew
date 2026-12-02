# arxiv-morning-brew — Review Findings

Review performed after Phases 1-7 were implemented. **All issues were fixed on 2026-08-10** (commit `77c3b32`) — see status column per issue.

## Current State Snapshot

| Check | Result |
|---|---|
| `pytest tests/ -q` | **33 passed** (was 18 — added web + parsing + retry tests) |
| `ruff check src/ tests/` | **All checks passed!** |
| Container E2E | ✅ real arXiv + real LLM + real summaries + real admin dashboard |
| Git tree | clean |

---

## 🔴 Critical (fix first) — ✅ ALL FIXED

### 1. `Containerfile` still uses the broken relative SQLite URL — ✅ FIXED
- **Files:** `Containerfile:13` vs `Dockerfile:13`
- **Problem:** `Dockerfile` was fixed to `sqlite+aiosqlite:////data/arxiv_morning_brew.db` (4 slashes = absolute), but `Containerfile` still has `:///data/...` (3 slashes = relative → resolves to `/app/data/...`, which does not exist). Anyone building with `podman build -f Containerfile ...` will get a startup crash.
- **Fix:** Sync `Containerfile` with `Dockerfile` (same 4-slash URL and ideally identical contents).

### 2. Static files and templates use relative paths — ✅ FIXED
- **Files:** `src/arxiv_morning_brew/main.py:25`, `main.py:26`
- **Problem:** `StaticFiles(directory="src/arxiv_morning_brew/static")` and `Jinja2Templates(directory="src/arxiv_morning_brew/templates")` are relative to the current working directory. Running uvicorn from anywhere other than the project root (or `/app` in the container) breaks both. The container only works because `WORKDIR /app` makes the relative path valid.
- **Fix:** `SRC_DIR = pathlib.Path(__file__).resolve().parent`; verified by booting from `/tmp`.

### 3. Session middleware is registered inside `api/admin.py` — ✅ FIXED
- **Files:** `src/arxiv_morning_brew/api/admin.py:15`, `src/arxiv_morning_brew/main.py:32`
- **Problem:** `admin.py` imports `app` from `main.py` and calls `app.add_middleware(...)` at module import time. This is a circular-import hack and means middleware state depends on import ordering. It also makes testing with a fresh `FastAPI()` instance impossible without re-importing.
- **Fix:** Moved to `main.py` after `app = FastAPI(...)`; `admin.py` only defines the router.

---

## 🟠 Important — ✅ ALL FIXED

### 4. `parse_atom` crashes on author entries without `<name>` — ✅ FIXED
- **File:** `src/arxiv_morning_brew/services/arxiv.py:42`
- **Problem:** `[a.find("a:name", NS).text.strip() for a in ...]` raises `AttributeError` if an author element lacks `<name>`.
- **Fix:** Guarded; authors without a non-empty `<name>` are skipped. Test: `test_parse_atom_author_without_name_skipped`.

### 5. `parse_atom` can insert `None` categories — ✅ FIXED
- **File:** `src/arxiv_morning_brew/services/arxiv.py:56`
- **Problem:** `[c.get("term") for c in entry.findall("a:category", NS)]` will include `None` if a `<category>` tag is missing the `term` attribute.
- **Fix:** Filtered. Test: `test_parse_atom_category_without_term_filtered`.

### 6. No integration tests for the web routes — ✅ FIXED
- **Files:** `tests/` — missing `test_web.py` or similar
- **Problem:** The FastAPI routers (`/health`, `/`, `/interests`, `/admin/login`, `/admin/dashboard`, `/fetch`) are not exercised with `TestClient`. The only runtime checks are manual curl.
- **Fix:** Added `tests/test_web.py` (11 tests) with a hermetic temp-file DB via dependency_overrides + engine patching.

### 7. `POST /fetch` swallows the busy status — ✅ FIXED
- **File:** `src/arxiv_morning_brew/api/pages.py:14-19`
- **Problem:** `run_digest()` can return `{"status": "busy", ...}`, but `fetch_now` ignores it and always redirects to `/`. A user mashing "Fetch Now" gets no feedback.
- **Fix:** Redirects to `/?message=busy` and the home template renders a notice.

### 8. No logging configuration — ✅ FIXED
- **Files:** whole app
- **Problem:** Modules use `logging.getLogger(__name__)` but no handler/level is configured, so `logger.exception(...)` and `logger.warning(...)` messages are silently swallowed except when an exception propagates.
- **Fix:** `logging.basicConfig(INFO, ...)` in the lifespan; verified in boot log.

### 9. Default admin/session secrets are hardcoded fallbacks — ✅ FIXED
- **File:** `src/arxiv_morning_brew/config.py:9-10`
- **Problem:** `admin_password: str = "changeme"` and `admin_session_secret: str = "change-me-in-production"` make it easy to run insecurely in production.
- **Fix:** Startup warning when defaults detected; `ADMIN_SESSION_SECRET` documented in `.env.example`.

### 10. `OpenAICompatibleProvider` ignores the model returned by the API — ✅ FIXED
- **File:** `src/arxiv_morning_brew/providers/openai_compatible.py:49`
- **Problem:** `LLMResponse.model = self.model` instead of `data.get("model", self.model)`. The actual served model may differ from the requested alias.
- **Fix:** Uses `data.get("model", self.model)`; same fix applied to `OllamaProvider`.

---

## 🟡 Minor — ✅ ALL FIXED

### 11. No retry/backoff for arXiv transient failures — ✅ FIXED
- **File:** `src/arxiv_morning_brew/services/arxiv.py:80-81`
- **Problem:** A 429/503 from arXiv simply raises and the category is skipped. A small retry with exponential backoff would make the digest more robust.
- **Fix:** Added `search_category_with_retry` (2 retries, `2**attempt` backoff, 429/500/502/503). Tests: `test_search_category_retry_then_success`, `test_search_category_no_retry_on_400`.

### 12. `AsyncSessionLocal` engine lacks pool settings — ✅ N/A (accepted)
- **File:** `src/arxiv_morning_brew/db/engine.py:6`
- **Problem:** Acceptable for SQLite, but no explicit pool settings. Documented as future PostgreSQL migration item; not urgent.
- **Fix:** Out of scope for MVP.

### 13. `.env.example` uses container-oriented LLM URL for "local dev" — ✅ FIXED
- **File:** `.env.example:5`
- **Problem:** The comment says "safe local-dev defaults" but `LLM_BASE_URL=http://host.containers.internal:1234/v1` only works inside a container. README already tells users to change it, but the example file is slightly misleading.
- **Fix:** Defaults to `http://localhost:1234/v1` with a comment noting the container value; added `ADMIN_SESSION_SECRET`.

### 14. Test fixtures duplicate FakeSession/FakeResult/FakeAttrs patterns — ⏸️ DEFERRED
- **File:** `tests/test_digest.py`
- **Problem:** `FakeResult`, `FakeSession`, and the awaitable-attrs shim are hand-rolled inline. Minor DRY concern.
- **Fix:** Extract shared fake fixtures if more digest tests are added.

### 15. `run-podman.sh` assumes native `podman` is the WSL podman — ✅ FIXED
- **File:** `scripts/run-podman.sh`
- **Problem:** On native Linux/WSL (not git-bash on Windows), the script calls plain `podman`, which will use the local daemon, not `podman-machine-default`. Acceptable for a Windows-focused project, but document the limitation.
- **Fix:** Added a header note about the Windows/WSL scope.

