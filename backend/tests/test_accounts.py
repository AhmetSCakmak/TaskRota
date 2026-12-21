from sqlalchemy import select

from app.models import User


def test_register_stores_bcrypt_hash_and_rejects_duplicate(client):
    body = {
        "first_name": "Elif",
        "last_name": "Kaya",
        "email": "Elif@Example.com",
        "password": "password123",
    }
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 201
    assert "password" not in r.json() and "password_hash" not in r.json()
    with client.Session() as db:
        u = db.scalar(select(User))
        assert u.password_hash.startswith("$2") and "password123" not in u.password_hash
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_login_same_message_for_wrong_password_and_unknown_email(client, make_user):
    u = make_user()
    a = client.post("/api/auth/login", json={"email": u.user["email"], "password": "nope12345"})
    b = client.post("/api/auth/login", json={"email": "x@example.com", "password": "nope12345"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_protected_endpoint_rejects_missing_and_forged_tokens(client):
    assert client.get("/api/me").status_code == 401
    bad = {"Authorization": "Bearer not.a.token"}
    assert client.get("/api/me", headers=bad).status_code == 401


def last_code():
    from app.services import email

    return email.outbox[-1].subject.rsplit(" ", 1)[1]


def test_profile_update(make_user):
    u = make_user()
    r = u.patch("/me", {"first_name": "Eli", "reminder_emails": False})
    assert r.json()["first_name"] == "Eli" and r.json()["reminder_emails"] is False


def test_password_change_needs_current_password_and_emailed_code(client, make_user):
    from datetime import timedelta

    from app.timeutil import freeze
    from tests.conftest import NOW

    u = make_user()
    body = {"current_password": "password123", "new_password": "newpass123", "code": "000000"}
    assert u.post("/me/password", body).status_code == 400  # no code sent yet
    assert u.post("/me/codes", {"purpose": "change_password"}).status_code == 202
    code = last_code()
    assert len(code) == 6 and code.isdigit()
    assert u.post("/me/codes", {"purpose": "change_password"}).status_code == 429  # < 1 min
    wrong = {**body, "current_password": "nope", "code": code}
    assert u.post("/me/password", wrong).status_code == 400
    r = u.post("/me/password", {**body, "code": code})
    assert r.status_code == 200 and r.json()["access_token"]
    # The old token is logged out everywhere; the new one works; the code is used up.
    assert u.get("/me").status_code == 401
    u.h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert u.get("/me").status_code == 200
    assert (
        u.post("/me/password", {**body, "current_password": "newpass123", "code": code}).status_code
        == 400
    )
    login = {"email": u.user["email"], "password": "newpass123"}
    assert client.post("/api/auth/login", json=login).status_code == 200
    # Codes expire after 15 minutes.
    freeze(NOW + timedelta(minutes=2))
    u.post("/me/codes", {"purpose": "change_password"})
    late = last_code()
    freeze(NOW + timedelta(minutes=20))
    assert (
        u.post(
            "/me/password",
            {"current_password": "newpass123", "new_password": "x" * 9, "code": late},
        ).status_code
        == 400
    )


def test_five_wrong_codes_end_the_code(make_user):
    u = make_user()
    u.post("/me/codes", {"purpose": "change_password"})
    code = last_code()
    wrong = "111111" if code != "111111" else "222222"
    body = {"current_password": "password123", "new_password": "newpass123"}
    for _ in range(5):
        assert u.post("/me/password", {**body, "code": wrong}).status_code == 400
    assert u.post("/me/password", {**body, "code": code}).status_code == 400


def test_codes_are_per_purpose(make_user):
    u = make_user()
    u.post("/me/codes", {"purpose": "delete_account"})
    code = last_code()
    r = u.post(
        "/me/password",
        {"current_password": "password123", "new_password": "newpass123", "code": code},
    )
    assert r.status_code == 400


def test_password_reset_by_email(client, make_user):
    from app.services import email

    u = make_user()
    unknown = client.post("/api/auth/password-reset", json={"email": "nobody@example.com"})
    known = client.post("/api/auth/password-reset", json={"email": u.user["email"]})
    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()  # does not reveal who has an account
    assert email.outbox[-1].to == u.user["email"]
    code = last_code()
    bad = {
        "email": u.user["email"],
        "code": "999999" if code != "999999" else "888888",
        "new_password": "resetpass1",
    }
    assert client.post("/api/auth/password-reset/confirm", json=bad).status_code == 400
    ok = {**bad, "code": code}
    assert client.post("/api/auth/password-reset/confirm", json=ok).status_code == 204
    assert u.get("/me").status_code == 401  # old sessions logged out
    assert (
        client.post(
            "/api/auth/login", json={"email": u.user["email"], "password": "resetpass1"}
        ).status_code
        == 200
    )
    assert client.post("/api/auth/password-reset/confirm", json=ok).status_code == 400  # once
    nobody = {**ok, "email": "nobody@example.com"}
    assert client.post("/api/auth/password-reset/confirm", json=nobody).status_code == 400
