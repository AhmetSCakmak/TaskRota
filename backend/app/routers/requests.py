"""Swap and skip requests (FR-26 to FR-29)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.deps import get_current_user, get_membership, require_member
from app.models import HistoryEntry, JobInstance, Request, User
from app.schemas import RequestCreate, RequestOut, RequestRespond
from app.services.rotation import build_state, period_end_utc
from app.services.stats import assigned_shares, current_month
from app.services.views import brief, instance_out
from app.timeutil import utcnow

router = APIRouter(prefix="/requests", tags=["requests"])


def expire_stale(db: Session) -> int:
    """FR-28: a pending request expires when its instance is done or its period ends."""
    now = utcnow()
    n = 0
    for r in repo.pending_requests(db):
        if r.instance.status == "done" or period_end_utc(r.instance) <= now:
            r.status = "expired"
            r.resolved_at = now
            n += 1
    return n


def _out(db: Session, r: Request, viewer: User) -> RequestOut:
    group = r.instance.job.group
    m = get_membership(db, group.group_id, viewer.user_id)
    share_now = share_after = None
    if r.status == "pending" and r.type == "swap" and r.requester_id != viewer.user_id:
        start, end = current_month(group)
        moves = {r.instance_id: viewer.user_id}
        if r.return_instance_id:
            moves[r.return_instance_id] = r.requester_id
        share_now = round(assigned_shares(db, group, start, end).get(viewer.user_id, 0.0), 3)
        share_after = round(
            assigned_shares(db, group, start, end, moves).get(viewer.user_id, 0.0), 3
        )
    return RequestOut(
        request_id=r.request_id,
        type=r.type,
        status=r.status,
        group_id=group.group_id,
        group_name=group.name,
        instance=instance_out(r.instance, viewer, m),
        return_instance=instance_out(r.return_instance, viewer, m) if r.return_instance else None,
        requester=brief(r.requester),
        target=brief(r.target),
        sent_to_everyone=r.sent_to_everyone,
        message=r.message,
        created_at=r.created_at,
        resolved_at=r.resolved_at,
        share_now=share_now,
        share_after=share_after,
    )


def _open_instance(db: Session, instance_id: int, group_id: int) -> JobInstance:
    inst = db.get(JobInstance, instance_id)
    if inst is None or inst.job.group_id != group_id or inst.status == "done":
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a job that is not done")
    return inst


def _is_recipient(db: Session, r: Request, user: User) -> bool:
    if r.type == "skip":
        m = get_membership(db, r.instance.job.group_id, user.user_id)
        return m is not None and m.role == "owner"
    if r.sent_to_everyone:
        return user.user_id != r.requester_id and (
            get_membership(db, r.instance.job.group_id, user.user_id) is not None
        )
    return r.target_id == user.user_id


def _apply_skip(db: Session, r: Request, approver: User) -> None:
    """FR-27: the turn goes to the next participant by the rotation rule, excluding the
    requester; the turn holder stays, and the requester gets a "skipped" history entry."""
    inst = r.instance
    nxt = build_state(inst.job).choose(exclude={r.requester_id})
    if nxt is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "No one else is in the rotation")
    now = utcnow()
    db.add(
        HistoryEntry(
            instance_id=inst.instance_id,
            member_id=r.requester_id,
            outcome="skipped",
            recorded_at=now,
            effort_rating=inst.effort_rating,
        )
    )
    inst.assignee_id = nxt
    inst.reassigned = True
    r.target_id = approver.user_id
    r.status = "accepted"
    r.resolved_at = now


@router.post("", response_model=RequestOut, status_code=201)
def create_request(
    body: RequestCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    inst = db.get(JobInstance, body.instance_id)
    if inst is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    group_id = inst.job.group_id
    me = require_member(db, group_id, user)
    if inst.assignee_id != user.user_id or inst.status == "done":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only ask about your own open job")
    pending = repo.pending_request_for(db, inst.instance_id)
    if pending is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This job already has a pending request")
    r = Request(
        instance_id=inst.instance_id,
        requester_id=user.user_id,
        type=body.type,
        message=body.message,
        created_at=utcnow(),
    )
    if body.type == "skip":
        if inst.job.job_type != "recurring":
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Only recurring jobs")
    else:
        if body.target_id is None:
            r.sent_to_everyone = True
            if body.return_instance_id is not None:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT,
                    "A request to everyone cannot name a job in return",
                )
        else:
            if (
                body.target_id == user.user_id
                or get_membership(db, group_id, body.target_id) is None
            ):
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose another member")
            r.target_id = body.target_id
            if body.return_instance_id is not None:
                ret = _open_instance(db, body.return_instance_id, group_id)
                if ret.assignee_id != body.target_id:
                    raise HTTPException(
                        status.HTTP_422_UNPROCESSABLE_CONTENT,
                        "The job in return must be one of the target's jobs",
                    )
                r.return_instance_id = ret.instance_id
    db.add(r)
    db.flush()
    if r.type == "skip" and me.role == "owner":
        # Only the owner approves skips, so their own would wait forever: approve it at once.
        if period_end_utc(inst) <= utcnow():
            raise HTTPException(status.HTTP_409_CONFLICT, "This turn's period has already ended")
        _apply_skip(db, r, user)
    db.commit()
    db.refresh(r)
    return _out(db, r, user)


@router.get("", response_model=dict[str, list[RequestOut]])
def list_requests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-29: waiting for me, sent by me, and past requests."""
    expire_stale(db)
    db.commit()
    gids = [m.group_id for m in user.memberships]
    rows = repo.requests_newest_first(db)
    incoming, sent, past = [], [], []
    for r in rows:
        if r.instance.job.group_id not in gids:
            continue
        mine = r.requester_id == user.user_id
        to_me = _is_recipient(db, r, user)
        if not (mine or to_me or r.target_id == user.user_id):
            continue
        if r.status == "pending":
            (sent if mine else incoming).append(_out(db, r, user))
        else:
            past.append(_out(db, r, user))
    return {"incoming": incoming, "sent": sent, "past": past[:50]}


@router.get("/count")
def pending_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The badge on "Swap requests" in the navigation."""
    gids = {m.group_id for m in user.memberships}
    rows = repo.pending_requests(db)
    n = sum(
        1
        for r in rows
        if r.instance.job.group_id in gids
        and r.requester_id != user.user_id
        and _is_recipient(db, r, user)
    )
    return {"pending": n}


def _get_pending(db: Session, request_id: int, user: User) -> Request:
    r = db.get(Request, request_id)
    if r is None or get_membership(db, r.instance.job.group_id, user.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    expire_stale(db)
    if r.status != "pending":
        db.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, f"This request is already {r.status}")
    return r


@router.post("/{request_id}/accept", response_model=RequestOut)
def accept(
    request_id: int,
    body: RequestRespond | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = _get_pending(db, request_id, user)
    if not _is_recipient(db, r, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This request is not for you")
    inst = r.instance
    now = utcnow()
    if r.type == "swap":
        ret = r.return_instance
        if ret is None and body is not None and body.return_instance_id is not None:
            ret = _open_instance(db, body.return_instance_id, inst.job.group_id)
            if ret.assignee_id != user.user_id:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose one of your own jobs to give"
                )
            r.return_instance_id = ret.instance_id
        if ret is not None and (ret.status == "done" or ret.assignee_id != user.user_id):
            raise HTTPException(status.HTTP_409_CONFLICT, "The job in return is no longer yours")
        inst.swapped_from_id = r.requester_id
        inst.assignee_id = user.user_id
        inst.reassigned = True
        if ret is not None:
            ret.swapped_from_id = user.user_id
            ret.assignee_id = r.requester_id
            ret.reassigned = True
        r.target_id = user.user_id
    else:
        _apply_skip(db, r, user)
    r.status = "accepted"
    r.resolved_at = now
    db.commit()
    db.refresh(r)
    return _out(db, r, user)


@router.post("/{request_id}/reject", response_model=RequestOut)
def reject(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _get_pending(db, request_id, user)
    if not _is_recipient(db, r, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This request is not for you")
    if r.sent_to_everyone:
        # One member saying no does not end a request sent to everyone.
        raise HTTPException(status.HTTP_409_CONFLICT, "Requests to everyone can only be accepted")
    r.status = "rejected"
    r.resolved_at = utcnow()
    db.commit()
    return _out(db, r, user)


@router.post("/{request_id}/cancel", response_model=RequestOut)
def cancel(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _get_pending(db, request_id, user)
    if r.requester_id != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the requester can cancel")
    r.status = "cancelled"
    r.resolved_at = utcnow()
    db.commit()
    return _out(db, r, user)
