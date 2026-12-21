import time as _time

import pytest

from app.services import ai


class Fake:
    def __init__(self, answer=None, error=None, delay=0):
        self.answer, self.error, self.delay, self.calls = answer, error, delay, 0

    def complete(self, system, prompt, schema):
        self.calls += 1
        if self.delay:
            _time.sleep(self.delay)
        if self.error:
            raise self.error
        return schema(**self.answer)


GOOD = {
    "title": "Take out the bins",
    "description": None,
    "job_type": "recurring",
    "frequency": "weekly",
    "due_date": "2026-12-17",
    "due_time": "20:00",
    "category": "waste",
    "effort_rating": 2,
    "uses_all_members": True,
}


@pytest.fixture
def fake():
    f = Fake(GOOD)
    ai.set_client(f)
    yield f
    ai.set_client(None)


def test_quick_add_returns_draft_and_saves_nothing(flat, fake):
    g, (elif_, *_) = flat
    r = elif_.post(
        "/ai/quick-add", {"group_id": g["group_id"], "text": "bins every Thursday at 8pm"}
    ).json()
    assert r["ok"] and r["draft"]["category"] == "Waste" and r["draft"]["frequency"] == "weekly"
    assert elif_.get(f"/groups/{g['group_id']}/jobs").json() == []


@pytest.mark.parametrize(
    "answer,error",
    [
        ({**GOOD, "effort_rating": 9}, None),
        ({**GOOD, "due_date": "next thursday"}, None),
        ({**GOOD, "frequency": None}, None),
        (None, ai.AIUnavailable("timeout")),
        (None, RuntimeError("boom")),
    ],
)
def test_quick_add_falls_back_to_form(flat, answer, error):
    g, (elif_, *_) = flat
    ai.set_client(Fake(answer, error))
    try:
        r = elif_.post("/ai/quick-add", {"group_id": g["group_id"], "text": "do the bins"}).json()
    finally:
        ai.set_client(None)
    assert r["ok"] is False and r["fallback_description"] == "do the bins"


def test_ai_off_for_group_never_calls_provider(flat, fake):
    g, (elif_, *_) = flat
    elif_.patch(f"/groups/{g['group_id']}", {"ai_enabled": False})
    r = elif_.post("/ai/quick-add", {"group_id": g["group_id"], "text": "do the bins"}).json()
    s = elif_.post("/ai/suggest", {"group_id": g["group_id"], "title": "Bins"}).json()
    assert r["ok"] is False and s == {"category": None, "effort_rating": 2, "from_ai": False}
    assert fake.calls == 0


def test_suggest(flat):
    g, (elif_, *_) = flat
    ai.set_client(Fake({"category": "Kitchen", "effort_rating": 3}))
    try:
        s = elif_.post("/ai/suggest", {"group_id": g["group_id"], "title": "Clean oven"}).json()
    finally:
        ai.set_client(None)
    assert s == {"category": "Kitchen", "effort_rating": 3, "from_ai": True}


def test_gemini_client_parses_and_rejects(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    gem = ai.GeminiClient()
    seen = {}

    def fake(model, contents, config):
        seen.update(model=model, schema=config.response_schema, system=config.system_instruction)
        return SimpleNamespace(parsed=ai._SuggestWire(category="Kitchen", effort_rating=3))

    monkeypatch.setattr(gem.client.models, "generate_content", fake)
    out = gem.complete("sys", "Clean oven", ai._SuggestWire)
    assert out.effort_rating == 3 and seen["schema"] is ai._SuggestWire
    assert seen["model"] == "gemini-3.5-flash-lite"

    monkeypatch.setattr(
        gem.client.models, "generate_content", lambda **kw: SimpleNamespace(parsed=None)
    )
    with pytest.raises(ai.AIUnavailable):
        gem.complete("sys", "x", ai._SuggestWire)


def test_quick_add_rate_limit_returns_429(flat, fake, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "ai_user_per_minute", 2)
    g, (elif_, mert, *_) = flat
    body = {"group_id": g["group_id"], "text": "do the bins"}
    assert elif_.post("/ai/quick-add", body).status_code == 200
    assert elif_.post("/ai/quick-add", body).status_code == 200
    assert elif_.post("/ai/quick-add", body).status_code == 429
    assert mert.post("/ai/quick-add", body).status_code == 200  # per user


def test_daily_budget_falls_back(flat, fake, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "ai_daily_budget", 1)
    g, (elif_, mert, *_) = flat
    body = {"group_id": g["group_id"], "text": "do the bins"}
    assert elif_.post("/ai/quick-add", body).json()["ok"] is True
    assert mert.post("/ai/quick-add", body).json()["ok"] is False
    assert fake.calls == 1


@pytest.fixture
def gemini_server(monkeypatch):
    """A local stand-in for Google that gets the SDK's real HTTP requests. Set ``statuses`` to
    the answers it should give; after that it answers 200."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from types import SimpleNamespace

    from app.config import get_settings

    state = SimpleNamespace(statuses=[], deadlines=[])

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state.deadlines.append(int(self.headers["X-Server-Timeout"]))
            self.rfile.read(int(self.headers["Content-Length"]))
            code = state.statuses.pop(0) if state.statuses else 200
            text = json.dumps({"category": "Kitchen", "effort_rating": 3})
            body = {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}]}
            if code != 200:
                body = {"error": {"code": code, "message": "high demand", "status": "X"}}
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(get_settings(), "gemini_api_key", "test-key")
    state.limit = lambda s: monkeypatch.setattr(get_settings(), "ai_timeout_seconds", s)
    state.ask = lambda: ai.GeminiClient().complete("sys", "Clean oven", ai._SuggestWire)
    yield state
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("limit,sent", [(5, 10), (15, 15)])
def test_gemini_deadline_is_one_google_accepts(gemini_server, limit, sent):
    """Google answers 400 to a deadline under 10 s; a mocked client did not show that."""
    gemini_server.limit(limit)
    assert gemini_server.ask().effort_rating == 3
    assert gemini_server.deadlines == [sent]


def test_gemini_retries_when_overloaded(gemini_server):
    gemini_server.limit(10)
    gemini_server.statuses = [503, 503]
    assert gemini_server.ask().category == "Kitchen"
    assert len(gemini_server.deadlines) == 3


def test_gemini_stops_retrying_at_the_time_limit(gemini_server):
    gemini_server.limit(2)
    gemini_server.statuses = [503] * 50
    start = _time.monotonic()
    with pytest.raises(ai.AIUnavailable, match="503"):
        gemini_server.ask()
    assert _time.monotonic() - start < 2.5


def test_gemini_does_not_retry_other_errors(gemini_server):
    gemini_server.statuses = [429]
    with pytest.raises(ai.AIUnavailable, match="429"):
        gemini_server.ask()
    assert len(gemini_server.deadlines) == 1
