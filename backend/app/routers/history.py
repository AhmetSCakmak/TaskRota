"""History and statistics (FR-23 to FR-25)."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.deps import get_current_user, require_member
from app.models import Group, User
from app.schemas import HistoryOut, HistoryPage, StatsOut
from app.services.stats import group_stats, local_range_utc
from app.services.views import brief
from app.timeutil import local_today

router = APIRouter(prefix="/groups/{group_id}", tags=["history"])


def _range(group: Group, days: int | None, start: date | None, end: date | None):
    if start and end:
        if end < start or (end - start).days > 366:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Invalid date range")
        return start, end
    today = local_today(group.time_zone)
    return today - timedelta(days=(days or 30) - 1), today


@router.get("/history", response_model=HistoryPage)
def history(
    group_id: int,
    days: int | None = Query(default=30, ge=1, le=366),
    start: date | None = Query(default=None, alias="from"),
    end: date | None = Query(default=None, alias="to"),
    only_me: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_member(db, group_id, user)
    group = db.get(Group, group_id)
    s, e = local_range_utc(group, *_range(group, days, start, end))
    rows = repo.history_page(
        db,
        group_id,
        s,
        e,
        member_id=user.user_id if only_me else None,
        offset=offset,
        limit=limit + 1,
    )
    items = [
        HistoryOut(
            history_id=h.history_id,
            instance_id=h.instance_id,
            title=h.instance.job.title,
            category=h.instance.job.category.name if h.instance.job.category else None,
            member=brief(h.member),
            swapped_from=brief(h.swapped_from),
            outcome=h.outcome,
            recorded_at=h.recorded_at,
            effort_rating=h.effort_rating,
            is_late=h.is_late,
            days_late=h.days_late,
        )
        for h in rows[:limit]
    ]
    return HistoryPage(items=items, next_offset=offset + limit if len(rows) > limit else None)


@router.get("/stats", response_model=StatsOut)
def stats(
    group_id: int,
    days: int | None = Query(default=30, ge=1, le=366),
    start: date | None = Query(default=None, alias="from"),
    end: date | None = Query(default=None, alias="to"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_member(db, group_id, user)
    group = db.get(Group, group_id)
    a, b = _range(group, days, start, end)
    return group_stats(db, group, user.user_id, a, b)
