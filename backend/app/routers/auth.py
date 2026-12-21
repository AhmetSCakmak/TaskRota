from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import repositories as repo
from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    CodeRequestIn,
    DeleteAccountIn,
    LoginIn,
    PasswordChange,
    ProfileUpdate,
    RegisterIn,
    ResetConfirmIn,
    ResetRequestIn,
    TokenOut,
    UserOut,
)
from app.security import create_access_token, hash_password, verify_password
from app.services import codes
from app.services.accounts import delete_account, owned_shared_groups
from app.services.email import EmailError

router = APIRouter(tags=["accounts"])

BAD_LOGIN = "Incorrect e-mail or password"


def _find_by_email(db: Session, email: str) -> User | None:
    return repo.user_by_email(db, email)


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    """FR-01."""
    if _find_by_email(db, body.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "This e-mail address is already registered")
    user = User(
        email=body.email.lower(),
        password_hash=hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
    )
    db.add(user)
    db.commit()
    return user


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    """FR-02: the same message for an unknown e-mail and a wrong password."""
    user = _find_by_email(db, body.email)
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, BAD_LOGIN)
    return TokenOut(access_token=create_access_token(user.user_id, user.token_version))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(
    body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-04."""
    data = body.model_dump(exclude_unset=True)
    if "email" in data and data["email"].lower() != user.email:
        other = _find_by_email(db, data["email"])
        if other is not None and other.user_id != user.user_id:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "This e-mail address is already registered"
            )
        data["email"] = data["email"].lower()
    for k, v in data.items():
        if v is not None:
            setattr(user, k, v.strip() if isinstance(v, str) and k != "email" else v)
    db.commit()
    return user


BAD_CODE = "The code is wrong or has expired. Ask for a new one."
TOO_SOON = "A code was sent less than a minute ago. Check your inbox and spam folder."
RESET_SENT = "If an account exists for this address, we have sent it a code."


def _send(db: Session, user: User, purpose: str) -> None:
    try:
        codes.send_code(db, user, purpose)
    except codes.TooSoon as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TOO_SOON) from e
    except EmailError as e:
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The e-mail could not be sent") from e
    db.commit()


def _require_code(db: Session, user: User, purpose: str, code: str) -> None:
    ok = codes.check_code(db, user, purpose, code)
    db.commit()  # keep the try count even when the code is wrong
    if not ok:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, BAD_CODE)


def _set_password(user: User, password: str) -> None:
    user.password_hash = hash_password(password)
    user.token_version += 1  # logs out every session that has an older token


@router.post("/me/codes", status_code=202)
def send_my_code(
    body: CodeRequestIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """E-mails a code that confirms a password change or the deletion of the account."""
    _send(db, user, body.purpose)
    return {"detail": f"We have sent a code to {user.email}."}


@router.post("/me/password", response_model=TokenOut)
def change_password(
    body: PasswordChange, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-04, with an e-mailed code. Returns a new token: all other sessions are logged out."""
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The current password is wrong")
    _require_code(db, user, "change_password", body.code)
    _set_password(user, body.new_password)
    db.commit()
    return TokenOut(access_token=create_access_token(user.user_id, user.token_version))


@router.post("/me/delete", status_code=204)
def delete_me(
    body: DeleteAccountIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Deletes the account after the password and an e-mailed code are confirmed."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The password is wrong")
    # Checked before the code is used up, so the user can fix it and try again.
    shared = owned_shared_groups(user)
    if shared:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "You own a group with other members: "
            + ", ".join(shared)
            + ". Make another member the owner first.",
        )
    _require_code(db, user, "delete_account", body.code)
    delete_account(db, user)
    db.commit()


@router.post("/auth/password-reset", status_code=202)
def request_reset(body: ResetRequestIn, db: Session = Depends(get_db)):
    """Forgot password: e-mails a code. The answer is the same whether or not the address is
    registered, so nobody can find out who has an account."""
    user = _find_by_email(db, body.email)
    if user is not None:
        try:
            codes.send_code(db, user, "reset_password")
            db.commit()
        except (codes.TooSoon, EmailError):
            db.rollback()
    return {"detail": RESET_SENT}


@router.post("/auth/password-reset/confirm", status_code=204)
def confirm_reset(body: ResetConfirmIn, db: Session = Depends(get_db)):
    user = _find_by_email(db, body.email)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, BAD_CODE)
    _require_code(db, user, "reset_password", body.code)
    _set_password(user, body.new_password)
    db.commit()
