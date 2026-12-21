from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.models import Group, Membership, User
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    decoded = decode_access_token(creds.credentials)
    user = db.get(User, decoded[0]) if decoded is not None else None
    # A token from before the last password change no longer works.
    if user is None or decoded[1] != user.token_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    return user


def get_membership(db: Session, group_id: int, user_id: int) -> Membership | None:
    return repo.membership(db, group_id, user_id)


def require_member(db: Session, group_id: int, user: User) -> Membership:
    """FR-30: a non-member gets 404, so group ids cannot be probed."""
    m = get_membership(db, group_id, user.user_id)
    if m is None or db.get(Group, group_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group not found")
    return m


def require_owner(db: Session, group_id: int, user: User) -> Membership:
    m = require_member(db, group_id, user)
    if m.role != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the group owner can do this")
    return m
