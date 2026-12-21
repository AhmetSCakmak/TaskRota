"""Deleting an account.

Removes the user and their personal data. Groups where they were the only member are deleted
(FR-55). In other groups they leave like any member (FR-07, FR-18): their future turns go to
others, and their past turns stay in the history as "Former member". An owner of a group with
other members must first transfer ownership.
"""

from sqlalchemy.orm import Session

from app import repositories as repo
from app.models import User
from app.services import rotation
from app.timeutil import utcnow


class OwnsSharedGroup(Exception):
    pass


def owned_shared_groups(user: User) -> list[str]:
    """Names of the groups the user owns that have other members."""
    return [
        m.group.name for m in user.memberships if m.role == "owner" and len(m.group.memberships) > 1
    ]


def delete_account(db: Session, user: User) -> None:
    if owned_shared_groups(user):
        raise OwnsSharedGroup
    now = utcnow()
    # Requests addressed to them personally can no longer be answered.
    for r in repo.requests_to(db, user.user_id):
        r.status = "cancelled"
        r.resolved_at = now
    for m in list(user.memberships):
        group = m.group
        if len(group.memberships) == 1:
            db.delete(group)
        else:
            rotation.remove_member_from_group(db, group, user.user_id)
    db.flush()
    db.expire(user, ["memberships"])  # already removed above; do not delete them twice
    db.delete(user)
    db.flush()
