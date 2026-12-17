import datetime
import logging
import time

from sqlalchemy import select

from arxiv_morning_brew.db.engine import AsyncSessionLocal
from arxiv_morning_brew.db.models import DigestRun, Interest, Paper
from arxiv_morning_brew.services.arxiv import fetch_categories
from arxiv_morning_brew.services.papers import store_paper
from arxiv_morning_brew.services.summaries import summarize_paper

logger = logging.getLogger(__name__)

_digest_running = False


async def run_digest() -> dict:
    """Fetch, dedupe and summarize the configured categories.

    Returns a stats dict and records a ``DigestRun`` row so the admin page can
    show when the last digest ran and what it did.
    """
    global _digest_running
    if _digest_running:
        return {"status": "busy", "categories": 0}
    _digest_running = True
    started = datetime.datetime.now(datetime.UTC)
    n_categories = 0
    counters = {
        "papers_fetched": 0,
        "papers_new": 0,
        "summaries_generated": 0,
        "summaries_cached": 0,
        "failures": 0,
        "llm_ms_total": 0,
    }
    status = "error"
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Interest.arxiv_category).distinct())
            categories = [r[0] for r in result.all()]
            n_categories = len(categories)
            if categories:
                fetched = await fetch_categories(categories, max_results=20)
                cutoff = datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=3)
                cutoff_naive = cutoff.replace(tzinfo=None)
                seen: set[str] = set()

                for papers in fetched.values():
                    for paper in papers:
                        # Same paper can appear under several categories.
                        if paper.arxiv_id in seen:
                            continue
                        seen.add(paper.arxiv_id)

                        published = paper.published_date
                        if published.tzinfo is not None:
                            published = published.astimezone(datetime.UTC).replace(tzinfo=None)
                        if published < cutoff_naive:
                            continue

                        counters["papers_fetched"] += 1
                        try:
                            existing_id = await session.scalar(
                                select(Paper.id).where(Paper.arxiv_id == paper.arxiv_id)
                            )
                            stored = await store_paper(session, paper)
                            if existing_id is None:
                                counters["papers_new"] += 1
                            if await stored.awaitable_attrs.summary:
                                counters["summaries_cached"] += 1
                            else:
                                t0 = time.perf_counter()
                                await summarize_paper(session, stored)
                                counters["llm_ms_total"] += int((time.perf_counter() - t0) * 1000)
                                counters["summaries_generated"] += 1
                        except Exception:
                            counters["failures"] += 1
                            logger.exception("Failed to process paper %s", paper.arxiv_id)
                            continue

            status = "ok"
            session.add(
                DigestRun(
                    started_at=started,
                    finished_at=datetime.datetime.now(datetime.UTC),
                    status=status,
                    categories=n_categories,
                    **counters,
                )
            )
            await session.commit()
            return {"status": status, "categories": n_categories, **counters}
    except Exception:
        logger.exception("Digest run failed")
        try:
            async with AsyncSessionLocal() as session:
                session.add(
                    DigestRun(
                        started_at=started,
                        finished_at=datetime.datetime.now(datetime.UTC),
                        status="error",
                        categories=n_categories,
                        **counters,
                    )
                )
                await session.commit()
        except Exception:
            logger.exception("Could not record the failed digest run")
        return {"status": "error", "categories": n_categories, **counters}
    finally:
        _digest_running = False
