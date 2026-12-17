import pytest
from sqlalchemy import func, select

from arxiv_morning_brew.db.demo import DEMO_CATEGORIES, DEMO_PAPERS, seed_demo_data
from arxiv_morning_brew.db.models import (
    DigestRun,
    Interest,
    LlmRequestLog,
    Paper,
    Summary,
)


@pytest.mark.asyncio
async def test_seed_demo_data_populates_and_is_idempotent(db_session):
    await seed_demo_data(db_session)

    papers = await db_session.scalar(select(func.count(Paper.id)))
    summaries = await db_session.scalar(select(func.count(Summary.id)))
    interests = await db_session.scalar(select(func.count(Interest.id)))
    logs = await db_session.scalar(select(func.count(LlmRequestLog.id)))
    runs = await db_session.scalar(select(func.count(DigestRun.id)))

    assert papers == len(DEMO_PAPERS)
    assert summaries == len(DEMO_PAPERS)
    assert interests == len(DEMO_CATEGORIES)
    assert logs == len(DEMO_PAPERS)
    assert runs == 1

    # Every seeded paper carries a non-empty pregenerated summary.
    rows = (await db_session.execute(select(Summary.content))).scalars().all()
    assert all(row.strip() for row in rows)

    # Second call must not duplicate anything.
    await seed_demo_data(db_session)
    assert await db_session.scalar(select(func.count(Paper.id))) == len(DEMO_PAPERS)
    assert await db_session.scalar(select(func.count(DigestRun.id))) == 1
