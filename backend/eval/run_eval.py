"""AI quick-add evaluation (NFR-13): field-level accuracy on a fixed set of descriptions.

Run with a real provider (uses AI_PROVIDER, AI_MODEL and the API key from the environment):

    .venv/bin/python -m eval.run_eval            # all cases
    .venv/bin/python -m eval.run_eval --limit 5  # a quick check

Exits with code 1 when accuracy is below the target (85 %), so CI fails.
A case where no draft comes back counts every expected field as wrong.
"""

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

from app.services import ai

CASES = Path(__file__).with_name("quick_add_cases.json")
TARGET = 0.85


def score_case(expected: dict, draft: ai.AIDraft | None) -> tuple[int, int, list[str]]:
    """Returns (correct fields, checked fields, names of wrong fields)."""
    wrong: list[str] = []
    checked = 0
    for field, want in expected.items():
        checked += 1
        if draft is None:
            wrong.append(field)
            continue
        if field == "effort_range":
            lo, hi = want
            ok = lo <= draft.effort_rating <= hi
        elif field == "due_date":
            ok = draft.due_date is not None and draft.due_date.isoformat() == want
        elif field == "due_time":
            ok = draft.due_time is not None and draft.due_time.strftime("%H:%M") == want
        else:
            ok = getattr(draft, field) == want
        if not ok:
            wrong.append(field)
    return checked - len(wrong), checked, wrong


def run(limit: int | None = None, pause: float = 0.0, verbose: bool = True) -> float:
    data = json.loads(CASES.read_text(encoding="utf-8"))
    today = date.fromisoformat(data["today"])
    cases = data["cases"][:limit] if limit else data["cases"]
    correct = total = unanswered = answered_total = 0
    for i, case in enumerate(cases, 1):
        try:
            draft = ai.draft_job(case["text"], today)
            note = ""
        except ai.AIUnavailable as e:
            draft, note = None, f" (no draft: {e})"
            unanswered += 1
        ok, n, wrong = score_case(case["expected"], draft)
        correct += ok
        total += n
        answered_total += n if draft is not None else 0
        if verbose:
            mark = "ok  " if not wrong else "MISS"
            print(f"{mark} {i:2d}. {case['text'][:60]:60s} {', '.join(wrong)}{note}")
        if pause and i < len(cases):
            time.sleep(pause)  # stay under the free tier's requests-per-minute limit
    accuracy = correct / total if total else 0.0
    if verbose:
        print(f"\nField-level accuracy: {accuracy:.1%} ({correct}/{total}), target {TARGET:.0%}")
        if unanswered:
            only = correct / answered_total if answered_total else 0.0
            print(f"No answer for {unanswered} of {len(cases)} cases (counted as wrong above).")
            print(f"Accuracy of the answered cases alone: {only:.1%}")
    return accuracy


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int)
    p.add_argument("--pause", type=float, default=4.5, help="seconds between calls")
    args = p.parse_args()
    if ai.get_client() is None:
        sys.exit("AI_PROVIDER is 'none'; set a provider and its API key.")
    sys.exit(0 if run(args.limit, args.pause) >= TARGET else 1)


if __name__ == "__main__":
    main()
