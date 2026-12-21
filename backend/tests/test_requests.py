from datetime import timedelta

from app.timeutil import freeze
from tests.conftest import NOW
from tests.test_jobs import one_time, weekly


def setup_weekly(flat):
    g, users = flat
    weekly(users[0], g["group_id"])
    cal = users[0].get(f"/groups/{g['group_id']}/instances").json()
    return g, users, cal  # assignees: Elif, Mert, Ayse, Burak, Elif


def test_swap_to_one_member_with_return_job(flat):
    g, (elif_, mert, ayse, burak), cal = setup_weekly(flat)
    mine, theirs = cal[0], cal[1]
    r = elif_.post(
        "/requests",
        {
            "instance_id": mine["instance_id"],
            "type": "swap",
            "target_id": mert.id,
            "return_instance_id": theirs["instance_id"],
            "message": "Exam on Thursday",
        },
    )
    assert r.status_code == 201
    assert (
        elif_.post(
            "/requests", {"instance_id": mine["instance_id"], "type": "swap", "target_id": ayse.id}
        ).status_code
        == 409
    )
    assert mert.get("/requests/count").json() == {"pending": 1}
    incoming = mert.get("/requests").json()["incoming"][0]
    assert incoming["share_now"] is not None and incoming["share_after"] is not None
    assert ayse.post(f"/requests/{r.json()['request_id']}/accept").status_code == 403
    acc = mert.post(f"/requests/{r.json()['request_id']}/accept")
    assert acc.status_code == 200 and acc.json()["status"] == "accepted"
    cal2 = elif_.get(f"/groups/{g['group_id']}/instances").json()
    assert cal2[0]["assignee"]["first_name"] == "Mert"
    assert cal2[0]["turn_holder"]["first_name"] == "Elif"  # turn holder unchanged (FR-17)
    assert cal2[1]["assignee"]["first_name"] == "Elif"
    # Mert completes it: history shows "swapped from Elif"
    mert.post(f"/instances/{cal2[0]['instance_id']}/done")
    h = elif_.get(f"/groups/{g['group_id']}/history").json()["items"][0]
    assert h["member"]["first_name"] == "Mert" and h["swapped_from"]["first_name"] == "Elif"


def test_swap_to_everyone_first_accept_wins_and_reject_cancel(flat):
    g, (elif_, mert, ayse, burak), cal = setup_weekly(flat)
    r = elif_.post("/requests", {"instance_id": cal[0]["instance_id"], "type": "swap"}).json()
    assert r["sent_to_everyone"]
    assert ayse.post(f"/requests/{r['request_id']}/accept").status_code == 200
    assert burak.post(f"/requests/{r['request_id']}/accept").status_code == 409
    r2 = mert.post(
        "/requests", {"instance_id": cal[1]["instance_id"], "type": "swap", "target_id": burak.id}
    ).json()
    assert burak.post(f"/requests/{r2['request_id']}/reject").json()["status"] == "rejected"
    r3 = mert.post(
        "/requests", {"instance_id": cal[1]["instance_id"], "type": "swap", "target_id": burak.id}
    ).json()
    assert burak.post(f"/requests/{r3['request_id']}/cancel").status_code == 403
    assert mert.post(f"/requests/{r3['request_id']}/cancel").json()["status"] == "cancelled"
    assert mert.get("/requests").json()["past"]


def test_skip_needs_owner_and_goes_to_next_by_rule(flat):
    g, (elif_, mert, ayse, burak), cal = setup_weekly(flat)
    r = mert.post(
        "/requests", {"instance_id": cal[1]["instance_id"], "type": "skip", "message": "Away"}
    ).json()
    assert ayse.post(f"/requests/{r['request_id']}/accept").status_code == 403
    assert elif_.post(f"/requests/{r['request_id']}/accept").status_code == 200
    cal2 = elif_.get(f"/groups/{g['group_id']}/instances").json()
    # Everyone has a turn in the horizon; the oldest most-recent turn excluding Mert is Ayse's.
    assert cal2[1]["assignee"]["first_name"] == "Ayse"
    assert cal2[1]["turn_holder"]["first_name"] == "Mert"
    h = elif_.get(f"/groups/{g['group_id']}/history").json()["items"]
    assert h[0]["outcome"] == "skipped" and h[0]["member"]["first_name"] == "Mert"


def test_skip_only_for_recurring_and_requests_expire(flat):
    g, (elif_, mert, *_), cal = setup_weekly(flat)
    one_time(elif_, g["group_id"], assignee_id=elif_.id)
    ot = [
        i
        for i in elif_.get(f"/groups/{g['group_id']}/instances").json()
        if i["job_type"] == "one-time"
    ][0]
    assert (
        elif_.post("/requests", {"instance_id": ot["instance_id"], "type": "skip"}).status_code
        == 422
    )
    r = elif_.post(
        "/requests", {"instance_id": cal[0]["instance_id"], "type": "swap", "target_id": mert.id}
    ).json()
    freeze(NOW + timedelta(days=8, hours=12))  # past the end of the first period
    assert mert.post(f"/requests/{r['request_id']}/accept").status_code == 409
    assert elif_.get("/requests").json()["past"][0]["status"] == "expired"


def test_request_expires_when_instance_done(flat):
    g, (elif_, mert, *_), cal = setup_weekly(flat)
    r = elif_.post(
        "/requests", {"instance_id": cal[0]["instance_id"], "type": "swap", "target_id": mert.id}
    ).json()
    elif_.post(f"/instances/{cal[0]['instance_id']}/done")
    assert mert.post(f"/requests/{r['request_id']}/accept").status_code == 409


def test_owner_skip_is_approved_at_once(flat):
    g, (elif_, mert, *_), cal = setup_weekly(flat)
    r = elif_.post("/requests", {"instance_id": cal[0]["instance_id"], "type": "skip"})
    assert r.status_code == 201 and r.json()["status"] == "accepted"
    now = elif_.get(f"/groups/{g['group_id']}/instances").json()[0]
    assert now["assignee"]["first_name"] != "Elif"
    assert now["turn_holder"]["first_name"] == "Elif"  # the rotation order stays the same
    h = elif_.get(f"/groups/{g['group_id']}/history").json()["items"]
    assert [(x["outcome"], x["member"]["first_name"]) for x in h] == [("skipped", "Elif")]
    # A member's skip still waits for the owner.
    m = mert.post("/requests", {"instance_id": cal[1]["instance_id"], "type": "skip"})
    assert m.json()["status"] == "pending"


def test_owner_skip_fails_cleanly_when_alone_in_rotation(flat):
    g, (elif_, *_) = flat
    weekly(elif_, g["group_id"], participant_ids=[elif_.id])
    inst = elif_.get(f"/groups/{g['group_id']}/instances").json()[0]
    r = elif_.post("/requests", {"instance_id": inst["instance_id"], "type": "skip"})
    assert r.status_code == 409
    lists = elif_.get("/requests").json()
    assert lists == {"incoming": [], "sent": [], "past": []}  # nothing half-saved


def test_owner_cannot_skip_after_the_period_ended(flat):
    g, (elif_, *_), cal = setup_weekly(flat)
    freeze(NOW + timedelta(days=9))
    r = elif_.post("/requests", {"instance_id": cal[0]["instance_id"], "type": "skip"})
    assert r.status_code == 409
