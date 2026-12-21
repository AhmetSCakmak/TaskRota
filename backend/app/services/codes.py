"""E-mail confirmation codes for sensitive account actions.

A 6-digit code is valid for 15 minutes and for one use. Five wrong tries end it. Asking for a
new code cancels the old one, and a new code can be asked for at most once a minute.
"""

import hashlib
import hmac
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from app import repositories as repo
from app.config import get_settings
from app.models import EmailCode, User
from app.services.email import send_email
from app.timeutil import utcnow

VALID_MINUTES = 15
MAX_ATTEMPTS = 5
RESEND_SECONDS = 60

ACTIONS = {
    "change_password": "change your password",
    "reset_password": "reset your password",
    "delete_account": "delete your account",
}


class TooSoon(Exception):
    pass


def _hash(user_id: int, purpose: str, code: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def send_code(db: Session, user: User, purpose: str) -> None:
    """Creates a code and e-mails it. Raises TooSoon or EmailError."""
    now = utcnow()
    last = repo.latest_code(db, user.user_id, purpose)
    if last is not None and (now - last.created_at).total_seconds() < RESEND_SECONDS:
        raise TooSoon
    for old in repo.unused_codes(db, user.user_id, purpose):
        old.used_at = now  # only the newest code works
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        EmailCode(
            user_id=user.user_id,
            purpose=purpose,
            code_hash=_hash(user.user_id, purpose, code),
            created_at=now,
            expires_at=now + timedelta(minutes=VALID_MINUTES),
        )
    )
    db.flush()
    send_email(
        user.email,
        f"Your TaskRota code: {code}",
        f"Hello {user.first_name},\n\n"
        f"Your code to {ACTIONS[purpose]} is:\n\n    {code}\n\n"
        f"It is valid for {VALID_MINUTES} minutes and can be used once.\n"
        "If you did not ask for it, ignore this e-mail; nothing changes without the code.\n",
    )


def check_code(db: Session, user: User, purpose: str, code: str) -> bool:
    """True and uses the code up if it is right. Every wrong try counts."""
    rec = repo.latest_code(db, user.user_id, purpose)
    now = utcnow()
    if rec is None or rec.used_at is not None or rec.expires_at < now:
        return False
    if rec.attempts >= MAX_ATTEMPTS:
        return False
    rec.attempts += 1
    ok = hmac.compare_digest(rec.code_hash, _hash(user.user_id, purpose, code.strip()))
    if ok:
        rec.used_at = now
    return ok
