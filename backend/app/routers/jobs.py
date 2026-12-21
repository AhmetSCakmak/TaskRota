from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.deps import get_current_user, get_membership, require_member
from app.models import Category, Group, HistoryEntry, Job, JobInstance, RotationEntry, User
from app.schemas import InstanceOut, JobCreate, JobOut, JobUpdate, MyJobsOut
from app.services import rotation
from app.services.views import brief, instance_out, is_overdue
from app.timeutil import (
    days_late,
    local_to_utc,
    local_today,
    month_start,
    utc_to_local,
    utcnow,
    week_start,
)

router = APIRouter(tags=["jobs"])

UNDO_HOURS = 24  # how long "Mark as done" can be undone (assumption; not yet in the spec)


# ---------- helpers ----------


def _category(db: Session, name: str | None) -> Category | None:
    if not name:
        return None
    cat = repo.category_by_name(db, name)
    if cat is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown category '{name}'")
    return cat


def _job_out(job: Job) -> JobOut:
    return JobOut(
        job_id=job.job_id,
        group_id=job.group_id,
        title=job.title,
        description=job.description,
        category=job.category.name if job.category else None,
        effort_rating=job.effort_rating,
        job_type=job.job_type,
        frequency=job.frequency,
        start_date=job.start_date,
        due_time=job.due_time,
        uses_all_members=job.uses_all_members,
        created_by=job.created_by,
        participants=[brief(e.user) for e in job.rotation],
    )


def _get_job(db: Session, job_id: int, user: User) -> tuple[Job, object]:
    job = db.get(Job, job_id)
    if job is None or job.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    m = require_member(db, job.group_id, user)
    return job, m


def _require_editor(job: Job, membership, user: User) -> None:
    """FR-11/FR-12: the creator or the group owner."""
    if membership.role != "owner" and job.created_by != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the creator or the owner can do this")


def _get_instance(db: Session, instance_id: int, user: User) -> tuple[JobInstance, object]:
    inst = db.get(JobInstance, instance_id)
    if inst is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    m = require_member(db, inst.job.group_id, user)
    return inst, m


def _check_members(db: Session, group_id: int, user_ids: list[int]) -> None:
    for uid in user_ids:
        if get_membership(db, group_id, uid) is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Not a member of this group")


def expire_requests_for(db: Session, inst: JobInstance) -> None:
    """FR-28: pending requests expire when their instance is done."""
    now = utcnow()
    for r in repo.pending_requests_touching(db, inst.instance_id):
        r.status = "expired"
        r.resolved_at = now


# ---------- categories ----------


@router.get("/categories", response_model=list[str])
def categories(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [c.name for c in repo.all_categories(db)]


# ---------- jobs ----------


@router.post("/groups/{group_id}/jobs", response_model=JobOut, status_code=201)
def create_job(
    group_id: int,
    body: JobCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-10, FR-13, FR-15."""
    require_member(db, group_id, user)
    group = db.get(Group, group_id)
    job = Job(
        group_id=group_id,
        created_by=user.user_id,
        category=_category(db, body.category),
        title=body.title,
        description=body.description,
        effort_rating=body.effort_rating,
        job_type=body.job_type,
        created_at=utcnow(),
    )
    if body.job_type == "one-time":
        if body.assignee_id is not None:
            _check_members(db, group_id, [body.assignee_id])
        job.uses_all_members = False
        db.add(job)
        db.flush()
        db.add(
            JobInstance(
                job=job,
                due_at=local_to_utc(body.due_at.date(), body.due_at.time(), group.time_zone),
                effort_rating=job.effort_rating,
                assignee_id=body.assignee_id,
                status="assigned" if body.assignee_id else "unassigned",
            )
        )
    else:
        all_ids = [m.user_id for m in group.memberships]
        ids = body.participant_ids if body.participant_ids is not None else all_ids
        ids = list(dict.fromkeys(ids))
        _check_members(db, group_id, ids)
        job.frequency = body.frequency
        job.start_date = body.start_date
        job.due_time = body.due_time.replace(second=0, microsecond=0)
        job.uses_all_members = set(ids) == set(all_ids)
        db.add(job)
        db.flush()
        # Join order follows the order given, so the first listed participant goes first.
        base = utcnow()
        for i, uid in enumerate(ids):
            db.add(RotationEntry(job=job, user_id=uid, joined_at=base + timedelta(microseconds=i)))
        db.flush()
        db.refresh(job)
        rotation.generate_for_job(db, job)
    db.commit()
    db.refresh(job)
    return _job_out(job)


@router.get("/groups/{group_id}/jobs", response_model=list[JobOut])
def list_jobs(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, group_id, user)
    return [_job_out(j) for j in repo.active_jobs(db, group_id)]


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job, _ = _get_job(db, job_id, user)
    return _job_out(job)


@router.patch("/jobs/{job_id}", response_model=JobOut)
def update_job(
    job_id: int,
    body: JobUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-11: recurring changes apply to future, not-done instances only."""
    job, m = _get_job(db, job_id, user)
    _require_editor(job, m, user)
    data = body.model_dump(exclude_unset=True)
    if "title" in data and data["title"] is not None:
        job.title = data["title"].strip()
    if "description" in data:
        job.description = data["description"]
    if body.clear_category:
        job.category = None
    elif data.get("category"):
        job.category = _category(db, data["category"])
    now = utcnow()
    open_insts = [
        i
        for i in job.instances
        if i.status != "done" and (i.due_at >= now or job.job_type == "one-time")
    ]
    if body.effort_rating is not None:
        job.effort_rating = body.effort_rating
        for i in open_insts:
            i.effort_rating = body.effort_rating
    if job.job_type == "one-time":
        inst = job.instances[0] if job.instances else None
        if inst is not None and inst.status != "done":
            if body.due_at is not None:
                inst.due_at = local_to_utc(
                    body.due_at.date(), body.due_at.time(), job.group.time_zone
                )
            if body.unassign:
                inst.assignee_id = None
                inst.status = "unassigned"
            elif body.assignee_id is not None:
                _check_members(db, job.group_id, [body.assignee_id])
                inst.assignee_id = body.assignee_id
                inst.status = "assigned"
    else:
        if body.due_time is not None:
            job.due_time = body.due_time.replace(second=0, microsecond=0)
            for i in open_insts:
                i.due_at = rotation.instance_due_at(job, i.period_start)
        if body.participant_ids is not None:
            ids = list(dict.fromkeys(body.participant_ids))
            if not ids:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "At least one participant"
                )
            _check_members(db, job.group_id, ids)
            keep = [e for e in job.rotation if e.user_id in ids]
            have = {e.user_id for e in keep}
            job.rotation[:] = keep
            for uid in ids:
                if uid not in have:
                    job.rotation.append(RotationEntry(user_id=uid, joined_at=utcnow()))
            all_ids = {mm.user_id for mm in job.group.memberships}
            job.uses_all_members = set(ids) == all_ids
            db.flush()
            rotation.replan_future(db, job)
    db.commit()
    db.refresh(job)
    return _job_out(job)


@router.delete("/jobs/{job_id}", status_code=204)
def delete_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-12: not-done instances go, completed ones stay in the history."""
    job, m = _get_job(db, job_id, user)
    _require_editor(job, m, user)
    job.deleted_at = utcnow()
    for inst in list(job.instances):
        if inst.status != "done":
            db.delete(inst)
    job.rotation.clear()
    db.commit()


# ---------- instances ----------


def _parse_range(group: Group | None, tz: str, start: date | None, end: date | None):
    from datetime import time as t

    s = local_to_utc(start, t(0), tz) if start else None
    e = local_to_utc(end + timedelta(days=1), t(0), tz) if end else None
    return s, e


@router.get("/groups/{group_id}/instances", response_model=list[InstanceOut])
def group_instances(
    group_id: int,
    start: date | None = Query(default=None, alias="from"),
    end: date | None = Query(default=None, alias="to"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-20, FR-58: the group calendar."""
    m = require_member(db, group_id, user)
    group = db.get(Group, group_id)
    s, e = _parse_range(group, group.time_zone, start, end)
    rows = repo.instances(db, [group_id], s, e)
    return [instance_out(i, user, m) for i in rows]


@router.get("/groups/{group_id}/open-jobs", response_model=list[InstanceOut])
def open_jobs(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-14."""
    m = require_member(db, group_id, user)
    rows = repo.instances(db, [group_id], open_only=True)
    return [instance_out(i, user, m) for i in rows]


@router.get("/instances/{instance_id}", response_model=InstanceOut)
def get_instance(
    instance_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    inst, m = _get_instance(db, instance_id, user)
    return instance_out(inst, user, m)


@router.post("/instances/{instance_id}/claim", response_model=InstanceOut)
def claim(instance_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-14: a single conditional UPDATE, so of two simultaneous claims only one wins."""
    inst, m = _get_instance(db, instance_id, user)
    result = db.execute(
        update(JobInstance)
        .where(JobInstance.instance_id == instance_id, JobInstance.status == "unassigned")
        .values(assignee_id=user.user_id, status="assigned")
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This job has already been claimed")
    db.commit()
    db.refresh(inst)
    return instance_out(inst, user, m)


@router.post("/instances/{instance_id}/done", response_model=InstanceOut)
def mark_done(
    instance_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-21, FR-23."""
    inst, m = _get_instance(db, instance_id, user)
    if inst.assignee_id != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the assignee can mark this job done")
    if inst.status == "done":
        raise HTTPException(status.HTTP_409_CONFLICT, "This job is already done")
    now = utcnow()
    late = days_late(inst.due_at, now)
    inst.status = "done"
    inst.done_at = now
    db.add(
        HistoryEntry(
            instance=inst,
            member_id=user.user_id,
            swapped_from_id=inst.swapped_from_id,
            outcome="completed",
            recorded_at=now,
            effort_rating=inst.effort_rating,
            days_late=late,
            is_late=late > 0,
        )
    )
    expire_requests_for(db, inst)
    db.commit()
    db.refresh(inst)
    return instance_out(inst, user, m)


@router.post("/instances/{instance_id}/undo", response_model=InstanceOut)
def undo_done(
    instance_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """UC-12 A2: undoing a completion removes its history entry."""
    inst, m = _get_instance(db, instance_id, user)
    if inst.status != "done" or inst.assignee_id != user.user_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "This job cannot be undone")
    if inst.done_at and utcnow() - inst.done_at > timedelta(hours=UNDO_HOURS):
        raise HTTPException(status.HTTP_409_CONFLICT, "It is too late to undo this")
    for h in list(inst.history):
        if h.outcome == "completed":
            db.delete(h)
    inst.status = "assigned"
    inst.done_at = None
    db.commit()
    db.refresh(inst)
    return instance_out(inst, user, m)


# ---------- My jobs and My calendar ----------


@router.get("/me/jobs", response_model=MyJobsOut)
def my_jobs(
    group_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-19."""
    memberships = {m.group_id: m for m in user.memberships}
    gids = [group_id] if group_id in memberships else list(memberships)
    if group_id is not None and group_id not in memberships:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group not found")
    if not gids:
        return MyJobsOut(
            due_today=0,
            due_this_week=0,
            overdue=0,
            done_this_month=0,
            open_jobs=0,
            overdue_items=[],
            today_items=[],
            later_items=[],
        )
    rows = repo.instances(db, gids, assignee_id=user.user_id)
    overdue, today, later = [], [], []
    due_today = due_week = done_month = 0
    for inst in rows:
        tz = inst.job.group.time_zone
        local_due = utc_to_local(inst.due_at, tz).date()
        t = local_today(tz)
        wk_end = week_start(t) + timedelta(days=6)
        if inst.status == "done":
            done_day = utc_to_local(inst.done_at, tz).date() if inst.done_at else None
            if done_day and done_day >= month_start(t):
                done_month += 1
            # Jobs done today stay in "Today" so they can be undone (UI-02).
            if done_day == t and (local_due == t or local_due < t):
                today.append(instance_out(inst, user, memberships[inst.job.group_id]))
            continue
        out = instance_out(inst, user, memberships[inst.job.group_id])
        if is_overdue(inst):
            overdue.append(out)
        elif local_due == t:
            today.append(out)
            due_today += 1
            due_week += 1
        elif local_due <= wk_end:
            later.append(out)
            due_week += 1
    open_count = len(repo.instances(db, gids, open_only=True))
    return MyJobsOut(
        due_today=due_today,
        due_this_week=due_week,
        overdue=len(overdue),
        done_this_month=done_month,
        open_jobs=open_count,
        overdue_items=overdue,
        today_items=today,
        later_items=later,
    )


@router.get("/me/calendar", response_model=list[InstanceOut])
def my_calendar(
    start: date = Query(alias="from"),
    end: date = Query(alias="to"),
    include_others: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-57: the user's turns across all groups (optionally everyone's)."""
    memberships = {m.group_id: m for m in user.memberships}
    if not memberships or end < start or (end - start).days > 62:
        if end < start or (end - start).days > 62:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Range must be 1-62 days")
        return []
    tz = next(iter(memberships.values())).group.time_zone
    s, e = _parse_range(None, tz, start, end)
    rows = repo.instances(
        db, list(memberships), s, e, assignee_id=None if include_others else user.user_id
    )
    return [instance_out(i, user, memberships[i.job.group_id]) for i in rows]
