import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.engine import get_db
from arxiv_morning_brew.db.models import Interest, Paper, Summary
from arxiv_morning_brew.main import templates
from arxiv_morning_brew.services.papers import recent_papers

router = APIRouter()


@router.post("/fetch")
async def fetch_now(db: AsyncSession = Depends(get_db)) -> Response:
    if settings.demo_mode:
        return RedirectResponse(url="/?message=demo-readonly", status_code=303)
    from arxiv_morning_brew.jobs.digest import run_digest

    result = await run_digest()
    if result.get("status") == "busy":
        return RedirectResponse(url="/?message=busy", status_code=303)
    if result.get("status") == "error":
        return RedirectResponse(url="/?message=error", status_code=303)
    return RedirectResponse(url="/", status_code=303)


@router.get("/")
async def home(request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    # Only show papers whose categories match the currently selected interests.
    interest_result = await db.execute(
        select(Interest.arxiv_category).where(Interest.user_id == DEFAULT_USER_ID)
    )
    selected = [row[0] for row in interest_result.all()]
    papers = await recent_papers(db, days=3, limit=20, categories=selected)
    last_sync = await db.scalar(select(func.max(Paper.fetched_at)))
    summary_count = await db.scalar(select(func.count(Summary.id)))
    stats = {
        "papers": len(papers),
        "categories": len(selected),
        "summaries": summary_count or 0,
    }
    chips = sorted({cat for p in papers for cat in (p.categories or [])})
    message = request.query_params.get("message")
    now = datetime.datetime.now(datetime.UTC)
    greeting = "morning" if now.hour < 12 else ("afternoon" if now.hour < 18 else "evening")
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "papers": papers,
            "message": message,
            "page": "home",
            "stats": stats,
            "chips": chips,
            "last_sync": last_sync,
            "greeting": greeting,
            "today_label": now.strftime("%A, %d %B"),
        },
    )


@router.get("/feed.xml")
async def feed(db: AsyncSession = Depends(get_db)) -> Response:
    """RSS 2.0 of the same digest shown on the home page (last 3 days)."""
    interest_result = await db.execute(
        select(Interest.arxiv_category).where(Interest.user_id == DEFAULT_USER_ID)
    )
    selected = [row[0] for row in interest_result.all()]
    papers = await recent_papers(db, days=3, limit=20, categories=selected)
    items = []
    for paper in papers:
        description = paper.summary.content if paper.summary else paper.abstract
        authors = ", ".join(a.get("name", "") for a in (paper.authors or []))
        items.append(
            f"<item><title>{escape(paper.title)}</title>"
            f"<link>{escape(paper.pdf_url)}</link>"
            f'<guid isPermaLink="false">{escape(paper.arxiv_id)}</guid>'
            + (f"<author>{escape(authors)}</author>" if authors else "")
            + f"<pubDate>{format_datetime(paper.published_date)}</pubDate>"
            f"<description>{escape(description)}</description></item>"
        )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        "<title>arxiv-morning-brew — daily digest</title>"
        "<link>/</link>"
        "<description>Newest arXiv papers with LLM summaries.</description>"
        + "".join(items)
        + "</channel></rss>"
    )
    return Response(content=body, media_type="application/rss+xml")


ARXIV_CATEGORIES = [
    ("cs.AI", "Artificial Intelligence"),
    ("cs.CL", "Computation and Language"),
    ("cs.CV", "Computer Vision"),
    ("cs.LG", "Machine Learning"),
    ("quant-ph", "Quantum Physics"),
    ("astro-ph", "Astrophysics"),
    ("cond-mat.mes-hall", "Mesoscale and Nanoscale Physics"),
    ("hep-th", "High Energy Physics - Theory"),
    ("math.OC", "Optimization and Control"),
    ("stat.ML", "Machine Learning (Statistics)"),
]

DEFAULT_USER_ID = 1


@router.get("/interests")
async def interests_page(request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    result = await db.execute(select(Interest).where(Interest.user_id == DEFAULT_USER_ID))
    selected = {i.arxiv_category for i in result.scalars().all()}
    return templates.TemplateResponse(
        request,
        "interests.html",
        {"categories": ARXIV_CATEGORIES, "selected": selected, "page": "interests"},
    )


@router.post("/interests")
async def save_interests(
    categories: list[str] = Form(default_factory=list), db: AsyncSession = Depends(get_db)
) -> Response:
    if settings.demo_mode:
        return RedirectResponse(url="/interests", status_code=303)
    await db.execute(delete(Interest).where(Interest.user_id == DEFAULT_USER_ID))
    for cat in categories:
        db.add(Interest(user_id=DEFAULT_USER_ID, arxiv_category=cat))
    await db.commit()
    return RedirectResponse(url="/", status_code=303)
