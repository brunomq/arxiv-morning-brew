import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.engine import get_db
from arxiv_morning_brew.db.models import DigestRun, LlmRequestLog, Paper, Summary
from arxiv_morning_brew.main import templates

router = APIRouter(prefix="/admin")


def verify_admin(username: str, password: str) -> bool:
    user_ok = secrets.compare_digest(
        username.encode("utf-8"), settings.admin_username.encode("utf-8")
    )
    pass_ok = secrets.compare_digest(
        password.encode("utf-8"), settings.admin_password.encode("utf-8")
    )
    return user_ok and pass_ok


async def _window_stats(db: AsyncSession, start: datetime | None = None) -> dict:
    """Aggregate LLM usage, optionally restricted to rows at/after ``start``."""
    filters = [LlmRequestLog.created_at >= start] if start else []
    requests = (await db.scalar(select(func.count(LlmRequestLog.id)).where(*filters))) or 0
    tokens = (await db.scalar(select(func.sum(LlmRequestLog.total_tokens)).where(*filters))) or 0
    cost = (
        await db.scalar(select(func.sum(LlmRequestLog.estimated_cost_usd)).where(*filters))
    ) or 0.0
    return {"requests": requests, "tokens": tokens, "cost": cost}


async def _model_stats(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(
            LlmRequestLog.model,
            func.count(LlmRequestLog.id),
            func.sum(LlmRequestLog.total_tokens),
        )
        .group_by(LlmRequestLog.model)
        .order_by(func.sum(LlmRequestLog.total_tokens).desc())
    )
    return [
        {"model": model, "requests": requests, "tokens": tokens or 0}
        for model, requests, tokens in result.all()
    ]


async def _daily_usage(db: AsyncSession, today_start: datetime) -> list[dict[str, Any]]:
    """Token totals per day for the last 7 days (oldest first), zero-filled."""
    start = today_start - timedelta(days=6)
    day_expr = func.date(LlmRequestLog.created_at)
    result = await db.execute(
        select(day_expr, func.count(LlmRequestLog.id), func.sum(LlmRequestLog.total_tokens))
        .where(LlmRequestLog.created_at >= start)
        .group_by(day_expr)
    )
    by_day: dict[str, tuple[int, int]] = {}
    for day, requests, tokens in result.all():
        by_day[str(day)[:10]] = (int(requests or 0), int(tokens or 0))
    days: list[dict[str, Any]] = []
    for offset in range(6, -1, -1):
        d = (today_start - timedelta(days=offset)).date()
        requests, tokens = by_day.get(d.isoformat(), (0, 0))
        days.append(
            {
                "label": d.strftime("%a"),
                "date": d.isoformat(),
                "requests": requests,
                "tokens": tokens,
            }
        )
    max_tokens = max((day["tokens"] for day in days), default=0) or 1
    for day in days:
        day["pct"] = round(day["tokens"] / max_tokens * 100, 1)
    return days


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> Response:
    if settings.demo_mode:
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    return templates.TemplateResponse(request, "admin/login.html", {"page": "admin"})


@router.post("/login")
async def login(
    request: Request, response: Response, username: str = Form(...), password: str = Form(...)
) -> Response:
    if verify_admin(username, password):
        request.session["admin"] = True
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    return templates.TemplateResponse(
        request,
        "admin/login.html",
        {"error": "Invalid credentials", "page": "admin"},
        status_code=401,
    )


@router.get("/logout")
async def logout(request: Request) -> Response:
    request.session.pop("admin", None)
    return RedirectResponse(url="/admin/login", status_code=303)


def require_admin(request: Request) -> None:
    # Demo mode is intentionally read-only and open so visitors can see the
    # usage dashboard without credentials.
    if settings.demo_mode:
        return
    if not request.session.get("admin"):
        raise HTTPException(status_code=403, detail="Admin required")


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin),
) -> Response:
    now = datetime.now(UTC)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=today_start.weekday())

    all_time = await _window_stats(db)
    today = await _window_stats(db, start=today_start)
    week = await _window_stats(db, start=week_start)

    total_requests = all_time["requests"]
    total_tokens = all_time["tokens"]
    total_cost = all_time["cost"]
    avg_tokens = (total_tokens / total_requests) if total_requests else 0

    models = await _model_stats(db)
    for m in models:
        m["pct"] = (m["tokens"] / total_tokens * 100) if total_tokens else 0.0

    result = await db.execute(
        select(LlmRequestLog).order_by(LlmRequestLog.created_at.desc()).limit(50)
    )
    logs = result.scalars().all()

    daily = await _daily_usage(db, today_start)
    last_run = await db.scalar(select(DigestRun).order_by(DigestRun.started_at.desc()).limit(1))
    runs_total = (await db.scalar(select(func.count(DigestRun.id)))) or 0
    papers_total = (await db.scalar(select(func.count(Paper.id)))) or 0
    summaries_total = (await db.scalar(select(func.count(Summary.id)))) or 0

    return templates.TemplateResponse(
        request,
        "admin/dashboard.html",
        {
            "total_requests": total_requests,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "avg_tokens": avg_tokens,
            "today": today,
            "week": week,
            "models": models,
            "daily": daily,
            "logs": logs,
            "last_run": last_run,
            "runs_total": runs_total,
            "papers_total": papers_total,
            "summaries_total": summaries_total,
            "page": "admin",
            "admin_auth": True,
        },
    )
