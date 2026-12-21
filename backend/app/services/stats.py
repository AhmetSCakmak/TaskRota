"""Effort shares and statistics (FR-20, FR-25, FR-29, FR-40).

Effort share = a member's completed effort points / all completed effort points in the group
for the period. The swap preview (FR-29) instead uses every instance assigned in the month, done
or not, because it shows the effect of a change in who does the work.
"""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from datetime import time as dtime

from sqlalchemy.orm import Session

from app import repositories as repo
from app.models import Group, HistoryEntry
from app.timeutil import add_months, local_to_utc, local_today, month_start


def local_range_utc(group: Group, start: date, end_inclusive: date) -> tuple[datetime, datetime]:
    return (
        local_to_utc(start, dtime(0, 0), group.time_zone),
        local_to_utc(end_inclusive + timedelta(days=1), dtime(0, 0), group.time_zone),
    )


def current_month(group: Group) -> tuple[date, date]:
    first = month_start(local_today(group.time_zone))
    return first, add_months(first, 1) - timedelta(days=1)


def _history(db: Session, group: Group, start: datetime, end: datetime) -> list[HistoryEntry]:
    return repo.history_between(db, group.group_id, start, end)


def effort_shares(db: Session, group: Group, start: date, end: date) -> dict[int, float]:
    s, e = local_range_utc(group, start, end)
    points: Counter[int] = Counter()
    for h in _history(db, group, s, e):
        if h.outcome == "completed" and h.member_id is not None:
            points[h.member_id] += h.effort_rating
    total = sum(points.values())
    members = [m.user_id for m in group.memberships]
    return {u: (points[u] / total if total else 0.0) for u in members}


def assigned_shares(
    db: Session, group: Group, start: date, end: date, moves: dict[int, int] | None = None
) -> dict[int, float]:
    """Share of effort points of all instances due in the period, by assignee.

    ``moves`` maps instance_id -> new assignee, to preview a swap.
    """
    moves = moves or {}
    s, e = local_range_utc(group, start, end)
    rows = repo.instances(db, [group.group_id], s, e)
    points: Counter[int] = Counter()
    for inst in rows:
        who = moves.get(inst.instance_id, inst.assignee_id)
        if who is not None:
            points[who] += inst.effort_rating
    total = sum(points.values())
    return {m.user_id: (points[m.user_id] / total if total else 0.0) for m in group.memberships}


def group_stats(db: Session, group: Group, viewer_id: int, start: date, end: date) -> dict:
    s, e = local_range_utc(group, start, end)
    due_rows = repo.instances(db, [group.group_id], s, e)
    history = _history(db, group, s, e)
    completed = [h for h in history if h.outcome == "completed"]
    skips = sum(1 for h in history if h.outcome == "skipped")
    swaps = repo.accepted_swaps(db, group.group_id, s, e)
    late = sum(1 for h in completed if h.is_late)
    points: Counter[int] = Counter()
    counts: Counter[int] = Counter()
    cats: Counter[str] = Counter()
    for h in completed:
        if h.member_id is None:
            continue
        points[h.member_id] += h.effort_rating
        counts[h.member_id] += 1
        if h.member_id == viewer_id:
            cat = h.instance.job.category
            cats[cat.name if cat else "Uncategorised"] += 1
    total = sum(points.values())
    members = []
    for m in group.memberships:
        members.append(
            {
                "user_id": m.user_id,
                "name": m.user.full_name,
                "effort_points": points[m.user_id],
                "completed": counts[m.user_id],
                "share": points[m.user_id] / total if total else 0.0,
            }
        )
    n = len(group.memberships) or 1
    return {
        "period_start": start,
        "period_end": end,
        "due": len(due_rows),
        "completed": len(completed),
        "on_time_rate": (len(completed) - late) / len(completed) if completed else None,
        "completed_late": late,
        "swaps": len(swaps),
        "skips": skips,
        "my_share": points[viewer_id] / total if total else 0.0,
        "fair_share": 1 / n,
        "members": members,
        "my_categories": dict(cats),
    }


def weekly_metrics(db: Session, group: Group, week_start: date) -> dict:
    """FR-40: per member assigned, completed, skipped, swapped, points, share vs fair share."""
    s, e = local_range_utc(group, week_start, week_start + timedelta(days=6))
    insts = repo.instances(db, [group.group_id], s, e)
    history = _history(db, group, s, e)
    per: dict[int, dict] = defaultdict(
        lambda: {"assigned": 0, "completed": 0, "skipped": 0, "swapped": 0, "points": 0}
    )
    for inst in insts:
        if inst.assignee_id is not None:
            per[inst.assignee_id]["assigned"] += 1
    for h in history:
        if h.member_id is None:
            continue
        if h.outcome == "completed":
            per[h.member_id]["completed"] += 1
            per[h.member_id]["points"] += h.effort_rating
            if h.swapped_from_id is not None:
                per[h.swapped_from_id]["swapped"] += 1
        else:
            per[h.member_id]["skipped"] += 1
    total = sum(v["points"] for v in per.values())
    n = len(group.memberships) or 1
    members = []
    for m in group.memberships:
        v = per[m.user_id]
        members.append(
            {
                "user_id": m.user_id,
                "name": m.user.first_name,
                **v,
                "share": round(v["points"] / total, 3) if total else 0.0,
            }
        )
    return {"week_start": week_start.isoformat(), "fair_share": round(1 / n, 3), "members": members}
