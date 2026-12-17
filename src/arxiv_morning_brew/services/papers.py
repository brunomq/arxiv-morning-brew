from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from arxiv_morning_brew.db.models import Paper
from arxiv_morning_brew.services.arxiv import ArxivPaper


async def store_paper(session: AsyncSession, paper: ArxivPaper) -> Paper:
    result = await session.execute(select(Paper).where(Paper.arxiv_id == paper.arxiv_id))
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    db_paper = Paper(
        arxiv_id=paper.arxiv_id,
        title=paper.title,
        authors=[{"name": a} for a in paper.authors],
        abstract=paper.abstract,
        pdf_url=paper.pdf_url,
        published_date=paper.published_date,
        categories=paper.categories,
    )
    session.add(db_paper)
    await session.commit()
    await session.refresh(db_paper)
    return db_paper


async def recent_papers(
    session: AsyncSession,
    days: int | None = 3,
    limit: int = 50,
    categories: list[str] | None = None,
) -> list[Paper]:
    """Return the newest papers within the window, optionally filtered to
    papers whose categories intersect ``categories``.

    - ``days=None``        -> no freshness cutoff (demo mode: seeded papers never expire)
    - ``categories=None``  -> all papers (legacy behavior)
    - ``categories=[]``    -> no papers (no interests selected)
    - ``categories=[...]`` -> only papers matching at least one category
    """
    from datetime import UTC, datetime, timedelta

    if categories == []:
        return []

    stmt = select(Paper).options(selectinload(Paper.summary))
    if days is not None:
        cutoff = datetime.now(UTC) - timedelta(days=days)
        stmt = stmt.where(Paper.published_date >= cutoff)
    result = await session.execute(stmt.order_by(Paper.published_date.desc()))
    papers = result.scalars().all()

    if categories is not None:
        wanted = set(categories)
        papers = [p for p in papers if set(p.categories or []) & wanted]

    return list(papers[:limit])
