import datetime
import logging

from sqlalchemy import select

from arxiv_morning_brew.db.engine import AsyncSessionLocal
from arxiv_morning_brew.db.models import Interest
from arxiv_morning_brew.services.arxiv import fetch_categories
from arxiv_morning_brew.services.papers import store_paper
from arxiv_morning_brew.services.summaries import summarize_paper

logger = logging.getLogger(__name__)

_digest_running = False


async def run_digest() -> dict:
    global _digest_running
    if _digest_running:
        return {"status": "busy", "categories": 0}
    _digest_running = True
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Interest.arxiv_category).distinct())
            categories = [r[0] for r in result.all()]
            if not categories:
                return {"status": "ok", "categories": 0}

            fetched = await fetch_categories(categories, max_results=20)
            cutoff = datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=3)

            for category, papers in fetched.items():
                for paper in papers:
                    if paper.published_date.replace(tzinfo=None) < cutoff.replace(tzinfo=None):
                        continue
                    try:
                        stored = await store_paper(session, paper)
                        if not await stored.awaitable_attrs.summary:
                            await summarize_paper(session, stored)
                    except Exception:
                        logger.exception("Failed to process paper %s", paper.arxiv_id)
                        continue
            return {"status": "ok", "categories": len(categories)}
    finally:
        _digest_running = False
