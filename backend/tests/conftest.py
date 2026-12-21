import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["EMAIL_BACKEND"] = "console"
os.environ["AI_PROVIDER"] = "none"

from datetime import datetime  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import db as dbmod  # noqa: E402
from app.db import Base, make_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services import email  # noqa: E402
from app.timeutil import freeze  # noqa: E402

# Wednesday 16 December 2026, 09:00 in Istanbul (UTC+3)
NOW = datetime(2026, 12, 16, 6, 0)


@pytest.fixture
def engine():
    from sqlalchemy import create_engine, event

    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(eng, "connect")
    def _fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def client(engine, monkeypatch):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(dbmod, "engine", engine)
    monkeypatch.setattr(dbmod, "SessionLocal", Session)
    import app.main as main

    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(main, "SessionLocal", Session)
    freeze(NOW)
    email.outbox.clear()
    from app.services.ratelimit import limiter

    limiter.reset()
    app = create_app()
    with TestClient(app) as c:
        c.Session = Session
        yield c
    freeze(None)


_ = make_engine  # keep import used


class Api:
    """Small helper so tests read like the use cases."""

    def __init__(self, client, token, user):
        self.c = client
        self.h = {"Authorization": f"Bearer {token}"}
        self.user = user
        self.id = user["user_id"]

    def get(self, url, **kw):
        return self.c.get(f"/api{url}", headers=self.h, **kw)

    def post(self, url, json=None, **kw):
        return self.c.post(f"/api{url}", json=json, headers=self.h, **kw)

    def patch(self, url, json=None):
        return self.c.patch(f"/api{url}", json=json, headers=self.h)

    def delete(self, url):
        return self.c.delete(f"/api{url}", headers=self.h)


@pytest.fixture
def make_user(client):
    counter = {"n": 0}

    def _make(first="Elif", password="password123"):
        counter["n"] += 1
        email_addr = f"{first.lower()}{counter['n']}@example.com"
        r = client.post(
            "/api/auth/register",
            json={
                "first_name": first,
                "last_name": "Test",
                "email": email_addr,
                "password": password,
            },
        )
        assert r.status_code == 201, r.text
        tok = client.post("/api/auth/login", json={"email": email_addr, "password": password})
        return Api(client, tok.json()["access_token"], r.json())

    return _make


@pytest.fixture
def flat(make_user):
    """Kadıköy Flat: Elif (owner), Mert, Ayşe, Burak, in that join order."""
    elif_ = make_user("Elif")
    g = elif_.post("/groups", {"name": "Kadıköy Flat"}).json()
    others = []
    for name in ("Mert", "Ayse", "Burak"):
        u = make_user(name)
        assert u.post("/groups/join", {"invite_code": g["invite_code"]}).status_code == 200
        others.append(u)
    return g, [elif_, *others]
