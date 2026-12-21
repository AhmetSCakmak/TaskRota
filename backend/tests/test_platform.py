from app.config import get_settings


def test_scheduler_endpoint_needs_token(client, monkeypatch):
    from app.services import scheduler

    monkeypatch.setattr(scheduler, "SessionLocal", client.Session)
    url = "/api/internal/scheduler/run"
    assert client.post(url).status_code == 404  # off without a configured token
    monkeypatch.setattr(get_settings(), "scheduler_token", "s3cret-token")
    assert client.post(url, headers={"X-Scheduler-Token": "wrong"}).status_code == 404
    r = client.post(url, headers={"X-Scheduler-Token": "s3cret-token"})
    assert r.status_code == 200 and set(r.json()) == {
        "instances",
        "expired_requests",
        "reminders",
        "summaries",
    }


def test_force_https_redirects_plain_http(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    monkeypatch.setattr(get_settings(), "force_https", True)
    monkeypatch.setattr(get_settings(), "scheduler_enabled", False)
    c = TestClient(create_app(), base_url="https://testserver")
    r = c.get("/api/health", headers={"X-Forwarded-Proto": "http"}, follow_redirects=False)
    assert r.status_code == 308 and r.headers["location"].startswith("https://")
    ok = c.get("/api/health", headers={"X-Forwarded-Proto": "https"})
    assert ok.status_code == 200 and "max-age" in ok.headers["strict-transport-security"]
