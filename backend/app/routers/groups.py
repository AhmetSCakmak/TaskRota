import hashlib
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import repositories as repo
from app.config import get_settings
from app.db import get_db
from app.deps import get_current_user, get_membership, require_member, require_owner
from app.models import Group, Invitation, Membership, User
from app.schemas import (
    AcceptInviteIn,
    GroupCreate,
    GroupOut,
    GroupSummaryOut,
    GroupUpdate,
    InvitationOut,
    InviteIn,
    JoinIn,
    MemberOut,
    TransferIn,
)
from app.services import rotation
from app.services.email import EmailError, send_email
from app.services.stats import current_month, effort_shares
from app.timeutil import utcnow

router = APIRouter(prefix="/groups", tags=["groups"])

# No 0/O/1/I, so codes are easy to read aloud.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_invite_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))


def _unique_code(db: Session) -> str:
    while True:
        code = new_invite_code()
        if repo.group_by_invite_code(db, code) is None:
            return code


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _group_out(db: Session, group: Group, me: Membership) -> GroupOut:
    start, end = current_month(group)
    shares = effort_shares(db, group, start, end)
    members = [
        MemberOut(
            user_id=m.user_id,
            first_name=m.user.first_name,
            last_name=m.user.last_name,
            role=m.role,
            joined_at=m.joined_at,
            effort_share=round(shares.get(m.user_id, 0.0), 3),
        )
        for m in group.memberships
    ]
    recurring = sum(1 for j in group.jobs if j.deleted_at is None and j.job_type == "recurring")
    open_jobs = repo.open_instance_count(db, group.group_id)
    return GroupOut(
        group_id=group.group_id,
        name=group.name,
        invite_code=group.invite_code,
        time_zone=group.time_zone,
        ai_enabled=group.ai_enabled,
        summary_email_enabled=group.summary_email_enabled,
        role=me.role,
        members=members,
        recurring_job_count=recurring,
        open_job_count=open_jobs or 0,
    )


def _add_member(db: Session, group: Group, user: User) -> None:
    if get_membership(db, group.group_id, user.user_id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You are already a member of this group")
    db.add(Membership(group_id=group.group_id, user_id=user.user_id, role="member"))
    try:
        db.flush()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "You are already a member of this group"
        ) from e
    db.refresh(group)
    rotation.add_member_to_rotations(db, group, user.user_id)
    # A pending invitation to this address is used up when the person joins (FR-52).
    for inv in group.invitations:
        if inv.status == "pending" and inv.email.lower() == user.email.lower():
            inv.status = "used"


@router.post("", response_model=GroupOut, status_code=201)
def create_group(
    body: GroupCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-05."""
    group = Group(
        name=body.name.strip(), invite_code=_unique_code(db), time_zone=get_settings().time_zone
    )
    db.add(group)
    db.flush()
    me = Membership(group_id=group.group_id, user_id=user.user_id, role="owner")
    db.add(me)
    db.commit()
    db.refresh(group)
    return _group_out(db, group, me)


@router.get("", response_model=list[GroupSummaryOut])
def my_groups(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-09, FR-56."""
    out = []
    for m in sorted(user.memberships, key=lambda m: m.joined_at):
        g = m.group
        has_jobs = any(j.deleted_at is None for j in g.jobs)
        out.append(
            GroupSummaryOut(
                group_id=g.group_id,
                name=g.name,
                role=m.role,
                member_count=len(g.memberships),
                is_new=not has_jobs and len(g.memberships) == 1,
            )
        )
    return out


@router.post("/join", response_model=GroupOut)
def join_group(body: JoinIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-06."""
    code = body.invite_code.strip().upper()
    group = repo.group_by_invite_code(db, code)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This invite code is not valid")
    _add_member(db, group, user)
    db.commit()
    return _group_out(db, group, get_membership(db, group.group_id, user.user_id))


@router.post("/invitations/accept", response_model=GroupOut)
def accept_invitation(
    body: AcceptInviteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-52: a single-use link that expires after 7 days."""
    inv = repo.invitation_by_token_hash(db, _hash_token(body.token))
    if inv is None or inv.status != "pending":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This invitation is not valid")
    if inv.expires_at < utcnow():
        inv.status = "expired"
        db.commit()
        raise HTTPException(status.HTTP_410_GONE, "This invitation has expired")
    group = inv.group
    _add_member(db, group, user)
    inv.status = "used"
    db.commit()
    return _group_out(db, group, get_membership(db, group.group_id, user.user_id))


@router.get("/{group_id}", response_model=GroupOut)
def get_group(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    me = require_member(db, group_id, user)
    return _group_out(db, db.get(Group, group_id), me)


@router.patch("/{group_id}", response_model=GroupOut)
def update_group(
    group_id: int,
    body: GroupUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-54: owner only."""
    me = require_owner(db, group_id, user)
    group = db.get(Group, group_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(group, k, v.strip() if isinstance(v, str) else v)
    db.commit()
    return _group_out(db, group, me)


@router.delete("/{group_id}", status_code=204)
def delete_group(
    group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-55."""
    require_owner(db, group_id, user)
    db.delete(db.get(Group, group_id))
    db.commit()


@router.post("/{group_id}/invite-code", response_model=GroupOut)
def regenerate_code(
    group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-53."""
    me = require_owner(db, group_id, user)
    group = db.get(Group, group_id)
    group.invite_code = _unique_code(db)
    db.commit()
    return _group_out(db, group, me)


@router.post("/{group_id}/leave", status_code=204)
def leave_group(
    group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-07."""
    me = require_member(db, group_id, user)
    group = db.get(Group, group_id)
    if me.role == "owner":
        if len(group.memberships) == 1:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "You are the only member. Delete the group instead of leaving it.",
            )
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Transfer ownership to another member before leaving."
        )
    rotation.remove_member_from_group(db, group, user.user_id)
    db.commit()


@router.delete("/{group_id}/members/{user_id}", status_code=204)
def remove_member(
    group_id: int,
    user_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-08."""
    require_owner(db, group_id, user)
    if user_id == user.user_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Use 'Leave group' to leave")
    if get_membership(db, group_id, user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    rotation.remove_member_from_group(db, db.get(Group, group_id), user_id)
    db.commit()


@router.post("/{group_id}/transfer", response_model=GroupOut)
def transfer_ownership(
    group_id: int,
    body: TransferIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    me = require_owner(db, group_id, user)
    other = get_membership(db, group_id, body.user_id)
    if other is None or other.user_id == user.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    other.role = "owner"
    me.role = "member"
    db.commit()
    return _group_out(db, db.get(Group, group_id), me)


# ---------- invitations by e-mail (FR-52) ----------


@router.get("/{group_id}/invitations", response_model=list[InvitationOut])
def list_invitations(
    group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    require_member(db, group_id, user)
    now = utcnow()
    rows = repo.pending_invitations(db, group_id)
    for inv in rows:
        if inv.expires_at < now:
            inv.status = "expired"
    db.commit()
    return [i for i in rows if i.status == "pending"]


@router.post("/{group_id}/invitations", response_model=InvitationOut, status_code=201)
def invite(
    group_id: int,
    body: InviteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_member(db, group_id, user)
    group = db.get(Group, group_id)
    email = body.email.lower()
    if any(m.user.email == email for m in group.memberships):
        raise HTTPException(status.HTTP_409_CONFLICT, "This person is already a member")
    token = secrets.token_urlsafe(32)
    s = get_settings()
    inv = Invitation(
        group_id=group_id,
        invited_by=user.user_id,
        email=email,
        token_hash=_hash_token(token),
        expires_at=utcnow() + timedelta(days=s.invitation_days),
    )
    db.add(inv)
    db.flush()
    link = f"{s.frontend_url}/invite/{token}"
    try:
        send_email(
            email,
            f"{user.first_name} invited you to {group.name} on TaskRota",
            f'{user.full_name} invited you to join the group "{group.name}" on TaskRota.\n\n'
            f"Open this link to join (valid for {s.invitation_days} days):\n{link}\n",
        )
    except EmailError as e:
        db.rollback()
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "The invitation e-mail could not be sent"
        ) from e
    db.commit()
    return inv


@router.delete("/{group_id}/invitations/{invitation_id}", status_code=204)
def cancel_invitation(
    group_id: int,
    invitation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    me = require_member(db, group_id, user)
    inv = db.get(Invitation, invitation_id)
    if inv is None or inv.group_id != group_id or inv.status != "pending":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation not found")
    if me.role != "owner" and inv.invited_by != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the inviter or the owner can cancel")
    inv.status = "cancelled"
    db.commit()
