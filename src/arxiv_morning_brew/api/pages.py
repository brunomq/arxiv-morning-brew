from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.db.engine import get_db
from arxiv_morning_brew.db.models import Interest
from arxiv_morning_brew.main import templates
from arxiv_morning_brew.services.papers import recent_papers

router = APIRouter()


@router.post("/fetch")
async def fetch_now(db: AsyncSession = Depends(get_db)):
    from arxiv_morning_brew.jobs.digest import run_digest

    result = await run_digest()
    if result.get("status") == "busy":
        return RedirectResponse(url="/?message=busy", status_code=303)
    return RedirectResponse(url="/", status_code=303)


@router.get("/")
async def home(request: Request, db: AsyncSession = Depends(get_db)):
    # Only show papers whose categories match the currently selected interests.
    interest_result = await db.execute(
        select(Interest.arxiv_category).where(Interest.user_id == DEFAULT_USER_ID)
    )
    selected = [row[0] for row in interest_result.all()]
    papers = await recent_papers(db, days=3, limit=20, categories=selected)
    message = request.query_params.get("message")
    return templates.TemplateResponse(
        request, "index.html", {"papers": papers, "message": message, "page": "home"}
    )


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
async def interests_page(request: Request, db: AsyncSession = Depends(get_db)):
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
):
    await db.execute(delete(Interest).where(Interest.user_id == DEFAULT_USER_ID))
    for cat in categories:
        db.add(Interest(user_id=DEFAULT_USER_ID, arxiv_category=cat))
    await db.commit()
    return RedirectResponse(url="/", status_code=303)
