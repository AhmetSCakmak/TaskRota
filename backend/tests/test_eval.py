"""The evaluation set itself is checked here; the real run needs an API key (see CI)."""

import json
from datetime import date, time

from app.schemas import AIDraft
from eval.run_eval import CASES, run, score_case


def test_cases_file_is_valid_and_large_enough():
    data = json.loads(CASES.read_text(encoding="utf-8"))
    assert len(data["cases"]) >= 50  # NFR-13
    allowed = {
        "job_type",
        "frequency",
        "due_date",
        "due_time",
        "category",
        "effort_range",
        "uses_all_members",
    }
    for c in data["cases"]:
        assert c["text"].strip() and set(c["expected"]) <= allowed


def test_scoring_counts_fields():
    draft = AIDraft(
        title="Bins",
        job_type="recurring",
        frequency="weekly",
        due_date=date(2026, 12, 21),
        due_time=time(20, 0),
        category="Waste",
        effort_rating=2,
    )
    exp = {
        "job_type": "recurring",
        "frequency": "weekly",
        "due_date": "2026-12-21",
        "due_time": "19:00",
        "effort_range": [1, 2],
    }
    assert score_case(exp, draft) == (4, 5, ["due_time"])
    assert score_case(exp, None) == (0, 5, list(exp))


def test_perfect_fake_model_scores_100_percent():
    """Feeds each case's own expected answer back, so the harness reaches 100 %."""
    from app.services import ai

    data = json.loads(CASES.read_text(encoding="utf-8"))
    answers = iter(data["cases"])

    class Perfect:
        def complete(self, system, prompt, schema):
            e = next(answers)["expected"]
            return schema(
                title="x",
                description=None,
                job_type=e["job_type"],
                frequency=e.get("frequency"),
                due_date=e.get("due_date", "2026-12-20"),
                due_time=e.get("due_time", "20:00"),
                category=e.get("category"),
                effort_rating=e.get("effort_range", [2, 2])[0],
                uses_all_members=e.get("uses_all_members", True),
            )

    ai.set_client(Perfect())
    try:
        assert run(verbose=False) == 1.0
    finally:
        ai.set_client(None)
