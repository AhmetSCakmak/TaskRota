from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app.timeutil import freeze
from tests.conftest import NOW


def one_time(api, gid, **kw):
    body = {"title": "Buy light bulbs", "job_type": "one-time", "due_at": "2026-12-18T18:00:00"}
    body.update(kw)
    return api.post(f"/groups/{gid}/jobs", body)


def weekly(api, gid, **kw):
    body = {
        "title": "Take out bins",
        "job_type": "recurring",
        "frequency": "weekly",
        "start_date": "2026-12-17",
        "due_time": "20:00",
        "effort_rating": 2,
        "category": "Waste",
    }
    body.update(kw)
    return api.post(f"/groups/{gid}/jobs", body)


def test_create_validation(flat):
    g, (elif_, *_) = flat
    gid = g["group_id"]
    assert (
        elif_.post(f"/groups/{gid}/jobs", {"job_type": "one-time", "title": "x"}).status_code == 422
    )
    assert one_time(elif_, gid, title="  ").status_code == 422
    assert one_time(elif_, gid, effort_rating=6).status_code == 422
    assert one_time(elif_, gid, category="Nope").status_code == 422
    r = one_time(elif_, gid)
    assert r.status_code == 201 and r.json()["effort_rating"] == 2


def test_open_job_claim_once(flat):
    g, (elif_, mert, ayse, _) = flat
    gid = g["group_id"]
    one_time(elif_, gid)
    open_ = mert.get(f"/groups/{gid}/open-jobs").json()
    assert len(open_) == 1 and open_[0]["status"] == "unassigned"
    assert elif_.get("/me/jobs").json()["open_jobs"] == 1
    iid = open_[0]["instance_id"]
    with ThreadPoolExecutor(2) as ex:
        codes = sorted(
            ex.map(lambda u: u.post(f"/instances/{iid}/claim").status_code, [mert, ayse])
        )
    assert codes == [200, 409]


def test_done_only_by_assignee_and_history_and_undo(flat):
    g, (elif_, mert, *_) = flat
    gid = g["group_id"]
    one_time(elif_, gid, assignee_id=mert.id)
    iid = mert.get("/me/jobs").json()["later_items"][0]["instance_id"]
    assert elif_.post(f"/instances/{iid}/done").status_code == 403
    r = mert.post(f"/instances/{iid}/done")
    assert r.status_code == 200 and r.json()["status"] == "done"
    assert mert.get("/me/jobs").json()["done_this_month"] == 1
    assert mert.post(f"/instances/{iid}/undo").json()["status"] == "assigned"


def test_overdue_is_derived_one_minute_after_due(flat):
    g, (elif_, *_) = flat
    gid = g["group_id"]
    one_time(elif_, gid, assignee_id=elif_.id, due_at="2026-12-16T10:00:00")  # 07:00 UTC
    assert elif_.get("/me/jobs").json()["overdue"] == 0
    freeze(NOW + timedelta(hours=1, minutes=1))
    mj = elif_.get("/me/jobs").json()
    assert mj["overdue"] == 1 and mj["overdue_items"][0]["days_late"] == 1


def test_weekly_rotation_follows_join_order(flat):
    g, users = flat
    gid = g["group_id"]
    assert weekly(users[0], gid).status_code == 201
    cal = users[0].get(f"/groups/{gid}/instances").json()
    # 17 Dec + 5 weeks horizon from 16 Dec -> 17, 24, 31 Dec, 7, 14 Jan
    assert [i["due_local"][:10] for i in cal] == [
        "2026-12-17",
        "2026-12-24",
        "2026-12-31",
        "2027-01-07",
        "2027-01-14",
    ]
    names = [i["assignee"]["first_name"] for i in cal]
    assert names == ["Elif", "Mert", "Ayse", "Burak", "Elif"]
    assert cal[0]["next_member"]["first_name"] == "Mert"
    assert cal[0]["due_at"].startswith("2026-12-17T17:00")  # 20:00 Istanbul = 17:00 UTC


def test_generation_is_idempotent(flat, client):
    from app.services.rotation import generate_all

    g, users = flat
    weekly(users[0], g["group_id"])
    with client.Session() as db:
        assert generate_all(db) == 0
        db.commit()
    freeze(NOW + timedelta(weeks=1))
    with client.Session() as db:
        assert generate_all(db) == 1
        assert generate_all(db) == 0
        db.commit()


def test_new_member_joins_rotation_and_future_is_replanned(flat, make_user):
    g, users = flat
    gid = g["group_id"]
    weekly(users[0], gid)
    deniz = make_user("Deniz")
    deniz.post("/groups/join", {"invite_code": g["invite_code"]})
    names = [i["assignee"]["first_name"] for i in users[0].get(f"/groups/{gid}/instances").json()]
    # No turn is in the past yet, so everything is re-planned in join order with Deniz last.
    assert names == ["Elif", "Mert", "Ayse", "Burak", "Deniz"]


def test_leaving_member_turns_are_reassigned(flat):
    g, (elif_, mert, ayse, burak) = flat
    gid = g["group_id"]
    weekly(elif_, gid)
    mert.post(f"/groups/{gid}/leave")
    cal = elif_.get(f"/groups/{gid}/instances").json()
    names = [i["assignee"]["first_name"] for i in cal]
    assert "Mert" not in names and len(names) == 5


def test_edit_recurring_changes_future_only_and_delete_keeps_history(flat):
    g, (elif_, mert, *_) = flat
    gid = g["group_id"]
    job = weekly(elif_, gid).json()
    first = elif_.get(f"/groups/{gid}/instances").json()[0]
    freeze(NOW + timedelta(days=1, hours=12))  # 17 Dec 21:00 Istanbul, after first due
    elif_.post(f"/instances/{first['instance_id']}/done")
    assert mert.patch(f"/jobs/{job['job_id']}", {"effort_rating": 4}).status_code == 403
    elif_.patch(f"/jobs/{job['job_id']}", {"effort_rating": 4})
    cal = elif_.get(f"/groups/{gid}/instances").json()
    assert cal[0]["effort_rating"] == 2 and cal[1]["effort_rating"] == 4
    assert elif_.delete(f"/jobs/{job['job_id']}").status_code == 204
    cal = elif_.get(f"/groups/{gid}/instances").json()
    assert len(cal) == 1 and cal[0]["status"] == "done"


def test_monthly_and_daily_periods(flat):
    g, (elif_, *_) = flat
    gid = g["group_id"]
    weekly(elif_, gid, title="Pay rent", frequency="monthly", start_date="2026-01-31")
    weekly(elif_, gid, title="Dishes", frequency="daily", start_date="2026-12-16")
    cal = elif_.get(f"/groups/{gid}/instances").json()
    rent = [i["due_local"][:10] for i in cal if i["title"] == "Pay rent"]
    assert rent == ["2026-12-31"]  # periods ending before creation are not created
    dishes = [i for i in cal if i["title"] == "Dishes"]
    assert len(dishes) == 36  # 16 Dec .. 20 Jan inclusive


def test_job_done_today_stays_in_today_list(flat):
    g, (elif_, *_) = flat
    one_time(elif_, g["group_id"], assignee_id=elif_.id, due_at="2026-12-16T18:00:00")
    iid = elif_.get("/me/jobs").json()["today_items"][0]["instance_id"]
    elif_.post(f"/instances/{iid}/done")
    today = elif_.get("/me/jobs").json()["today_items"]
    assert today[0]["status"] == "done"
