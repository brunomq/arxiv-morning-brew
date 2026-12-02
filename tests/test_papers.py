from datetime import UTC, datetime

import pytest

from arxiv_morning_brew.services.arxiv import ArxivPaper
from arxiv_morning_brew.services.papers import recent_papers, store_paper


def make_paper(arxiv_id: str, categories: list[str]) -> ArxivPaper:
    return ArxivPaper(
        arxiv_id=arxiv_id,
        title=f"Paper {arxiv_id}",
        authors=["A. Author"],
        abstract="Abstract",
        pdf_url=f"https://arxiv.org/pdf/{arxiv_id}",
        published_date=datetime.now(UTC),
        categories=categories,
    )


@pytest.mark.asyncio
async def test_store_paper_deduplicates(db_session):
    paper = make_paper("2501.00001", ["cs.AI"])
    first = await store_paper(db_session, paper)
    second = await store_paper(db_session, paper)
    assert first.id == second.id


@pytest.mark.asyncio
async def test_recent_papers_filters_by_category(db_session):
    ai_paper = await store_paper(db_session, make_paper("2501.00001", ["cs.AI"]))
    await store_paper(db_session, make_paper("2501.00002", ["quant-ph"]))
    await store_paper(db_session, make_paper("2501.00003", ["cs.AI", "cs.LG"]))

    papers = await recent_papers(db_session, days=3, limit=10, categories=["cs.AI"])
    ids = {p.arxiv_id for p in papers}
    assert ids == {"2501.00001", "2501.00003"}
    assert ai_paper.id in {p.id for p in papers}


@pytest.mark.asyncio
async def test_recent_papers_empty_categories_returns_none(db_session):
    await store_paper(db_session, make_paper("2501.00001", ["cs.AI"]))
    papers = await recent_papers(db_session, days=3, limit=10, categories=[])
    assert papers == []


@pytest.mark.asyncio
async def test_recent_papers_no_categories_returns_all(db_session):
    await store_paper(db_session, make_paper("2501.00001", ["cs.AI"]))
    await store_paper(db_session, make_paper("2501.00002", ["quant-ph"]))

    papers = await recent_papers(db_session, days=3, limit=10)
    assert {p.arxiv_id for p in papers} == {"2501.00001", "2501.00002"}
