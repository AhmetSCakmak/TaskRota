from datetime import timedelta

from app.timeutil import freeze
from tests.conftest import NOW
from tests.test_jobs import one_time


def test_history_filters_paging_and_stats(flat):
    g, (elif_, mert, ayse, burak) = flat
    gid = g["group_id"]
    for i, (u, effort) in enumerate([(elif_, 2), (elif_, 4), (mert, 2)]):
        one_time(
            elif_,
            gid,
            title=f"Job {i}",
            assignee_id=u.id,
            effort_rating=effort,
            due_at="2026-12-16T08:00:00",
        )  # 05:00 UTC, an hour before NOW
    for u in (elif_, mert):
        for item in u.get("/me/jobs").json()["overdue_items"]:
            u.post(f"/instances/{item['instance_id']}/done")
    page = elif_.get(f"/groups/{gid}/history", params={"limit": 2}).json()
    assert len(page["items"]) == 2 and page["next_offset"] == 2
    assert len(elif_.get(f"/groups/{gid}/history", params={"only_me": True}).json()["items"]) == 2
    assert all(
        h["is_late"] and h["days_late"] == 1
        for h in elif_.get(f"/groups/{gid}/history").json()["items"]
    )
    st = elif_.get(f"/groups/{gid}/stats", params={"days": 7}).json()
    assert st["completed"] == 3 and st["completed_late"] == 3 and st["on_time_rate"] == 0
    assert st["my_share"] == 0.75 and st["fair_share"] == 0.25
    assert elif_.get(f"/groups/{gid}").json()["members"][0]["effort_share"] == 0.75


def test_reminders_once_and_opt_out(flat, client):
    from app.services import email
    from app.services.notify import send_reminders

    g, (elif_, mert, *_) = flat
    gid = g["group_id"]
    one_time(elif_, gid, assignee_id=elif_.id, due_at="2026-12-16T20:00:00")
    one_time(elif_, gid, assignee_id=mert.id, due_at="2026-12-16T20:00:00")
    mert.patch("/me", {"reminder_emails": False})
    with client.Session() as db:
        assert send_reminders(db) == 1
        assert send_reminders(db) == 0
        db.commit()
    assert [e.subject.startswith("Reminder") for e in email.outbox] == [True]
    freeze(NOW + timedelta(hours=12))
    with client.Session() as db:
        assert send_reminders(db) == 1
        db.commit()
    assert email.outbox[-1].subject.startswith("Overdue")


def test_weekly_summary_with_fake_ai_and_digest(flat, client):
    from app.services import ai, email
    from app.services.notify import make_weekly_summaries

    class Fake:
        def complete(self, system, prompt, schema):
            return schema(summary="Elif did most of the work this week.")

    g, (elif_, *_) = flat
    gid = g["group_id"]
    elif_.patch(f"/groups/{gid}", {"summary_email_enabled": True})
    ai.set_client(Fake())
    try:
        with client.Session() as db:
            assert make_weekly_summaries(db) == 1
            assert make_weekly_summaries(db) == 0  # one per group and week
            db.commit()
    finally:
        ai.set_client(None)
    s = elif_.get("/ai/summaries").json()[0]
    assert s["ai_generated"] and "Elif" in s["summary_text"]
    assert len([e for e in email.outbox if e.subject.startswith("Weekly")]) == 4
