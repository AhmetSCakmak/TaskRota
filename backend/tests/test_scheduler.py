from datetime import timedelta

from app.services import scheduler
from app.timeutil import freeze
from tests.conftest import NOW
from tests.test_jobs import weekly


def test_run_once_catches_up_after_downtime(flat, client, monkeypatch):
    monkeypatch.setattr(scheduler, "SessionLocal", client.Session)
    g, users = flat
    weekly(users[0], g["group_id"])
    freeze(NOW + timedelta(weeks=3))  # the worker slept for three weeks
    first = scheduler.run_once()
    assert first["instances"] == 3
    assert scheduler.run_once()["instances"] == 0
    assert "error" not in first.values()
