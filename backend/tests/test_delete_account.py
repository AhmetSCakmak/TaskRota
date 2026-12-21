from tests.test_accounts import last_code
from tests.test_jobs import one_time, weekly


def delete(u, password="password123"):
    u.post("/me/codes", {"purpose": "delete_account"})
    return u.post("/me/delete", {"password": password, "code": last_code()})


def test_member_deletes_account_history_stays_and_turns_move(flat, client):
    g, (elif_, mert, ayse, burak) = flat
    gid = g["group_id"]
    weekly(elif_, gid)
    one_time(elif_, gid, assignee_id=mert.id, due_at="2026-12-16T08:00:00")
    done = mert.get("/me/jobs").json()["overdue_items"][0]
    mert.post(f"/instances/{done['instance_id']}/done")
    mert.post("/me/codes", {"purpose": "delete_account"})
    assert mert.post("/me/delete", {"password": "wrong", "code": last_code()}).status_code == 400
    assert (
        mert.post("/me/delete", {"password": "password123", "code": last_code()}).status_code == 204
    )
    assert mert.get("/me").status_code == 401
    login = {"email": mert.user["email"], "password": "password123"}
    assert client.post("/api/auth/login", json=login).status_code == 401
    group = elif_.get(f"/groups/{gid}").json()
    assert [m["first_name"] for m in group["members"]] == ["Elif", "Ayse", "Burak"]
    cal = elif_.get(f"/groups/{gid}/instances").json()
    assert all(i["assignee"] is None or i["assignee"]["first_name"] != "Mert" for i in cal)
    h = elif_.get(f"/groups/{gid}/history").json()["items"]
    assert len(h) == 1 and h[0]["member"] is None  # shown as "Former member"


def test_owner_of_shared_group_must_transfer_first(flat):
    g, (elif_, mert, *_) = flat
    r = delete(elif_)
    assert r.status_code == 409 and "Kadıköy Flat" in r.json()["detail"]
    assert elif_.get("/me").status_code == 200
    elif_.post(f"/groups/{g['group_id']}/transfer", {"user_id": mert.id})
    # The first code was not used up, so it still works after the transfer.
    code = last_code()
    assert elif_.post("/me/delete", {"password": "password123", "code": code}).status_code == 204


def test_sole_owner_group_is_deleted_with_account(make_user):
    solo = make_user("Solo")
    g = solo.post("/groups", {"name": "Just me"}).json()
    other = make_user("Other")
    assert delete(solo).status_code == 204
    assert other.post("/groups/join", {"invite_code": g["invite_code"]}).status_code == 404


def test_pending_requests_to_deleted_user_are_cancelled(flat):
    g, (elif_, mert, *_) = flat
    weekly(elif_, g["group_id"])
    first = elif_.get(f"/groups/{g['group_id']}/instances").json()[0]
    elif_.post(
        "/requests", {"instance_id": first["instance_id"], "type": "swap", "target_id": mert.id}
    )
    assert delete(mert).status_code == 204
    past = elif_.get("/requests").json()["past"]
    assert past[0]["status"] == "cancelled"
