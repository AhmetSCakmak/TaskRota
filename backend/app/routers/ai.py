"""AI quick-add, suggestions and the weekly summary (FR-36 to FR-43)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.deps import get_current_user, require_member
from app.models import Group, User
from app.schemas import QuickAddIn, QuickAddOut, SuggestIn, SuggestOut, WeeklySummaryOut
from app.services import ai
from app.services.ratelimit import limiter
from app.timeutil import local_today

router = APIRouter(prefix="/ai", tags=["ai"])

FALLBACK_MSG = "AI could not create a draft. Fill in the form; your text is in the description."
OFF_MSG = "AI suggestions are turned off for this group. Fill in the form."
LIMIT_MSG = "You have used AI quick-add a lot recently. Fill in the form, or try again later."


def _check_limit(user: User) -> None:
    """NFR-14: 429; the frontend then shows the normal form."""
    if not limiter.user_allowed(user.user_id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, LIMIT_MSG)


@router.post("/quick-add", response_model=QuickAddOut)
def quick_add(
    body: QuickAddIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Returns a draft only; nothing is saved until the user confirms the form (FR-37)."""
    require_member(db, body.group_id, user)
    group = db.get(Group, body.group_id)
    if not group.ai_enabled:  # FR-43: nothing of this group is sent to the provider
        return QuickAddOut(ok=False, fallback_description=body.text, message=OFF_MSG)
    _check_limit(user)
    try:
        draft = ai.draft_job(body.text, local_today(group.time_zone))
    except ai.AIUnavailable:
        return QuickAddOut(ok=False, fallback_description=body.text, message=FALLBACK_MSG)
    return QuickAddOut(ok=True, draft=draft)


@router.post("/suggest", response_model=SuggestOut)
def suggest(body: SuggestIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, body.group_id, user)
    group = db.get(Group, body.group_id)
    if group.ai_enabled and limiter.user_allowed(user.user_id):
        try:
            cat, effort = ai.suggest(body.title, body.description)
            return SuggestOut(category=cat, effort_rating=effort, from_ai=True)
        except ai.AIUnavailable:
            pass
    return SuggestOut(category=None, effort_rating=2, from_ai=False)


@router.get("/summaries", response_model=list[WeeklySummaryOut])
def summaries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-41: the latest weekly summary of each of the user's groups."""
    out = []
    for m in user.memberships:
        s = repo.latest_summary(db, m.group_id)
        if s is not None:
            out.append(
                WeeklySummaryOut(
                    group_id=m.group_id,
                    group_name=m.group.name,
                    week_start=s.week_start,
                    summary_text=s.summary_text,
                    ai_generated=s.summary_text is not None,
                    metrics=s.metrics,
                )
            )
    return out
