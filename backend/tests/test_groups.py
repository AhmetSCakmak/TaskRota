from app.routers.groups import new_invite_code
from app.services import email


def test_create_group_makes_owner_and_unique_codes(make_user):
    u = make_user()
    g = u.post("/groups", {"name": "Flat"}).json()
    assert g["role"] == "owner" and len(g["invite_code"]) == 8
    assert len({new_invite_code() for _ in range(1000)}) == 1000


def test_join_invalid_and_repeat(flat, make_user):
    g, (elif_, mert, *_) = flat
    assert mert.post("/groups/join", {"invite_code": "ZZZZZZZZ"}).status_code == 404
    assert mert.post("/groups/join", {"invite_code": g["invite_code"]}).status_code == 409
    assert len(elif_.get(f"/groups/{g['group_id']}").json()["members"]) == 4


def test_non_member_gets_404_and_member_gets_403_on_owner_actions(flat, make_user):
    g, (elif_, mert, *_) = flat
    gid = g["group_id"]
    outsider = make_user("Deniz")
    assert outsider.get(f"/groups/{gid}").status_code == 404
    assert outsider.get(f"/groups/{gid}/jobs").status_code == 404
    assert mert.patch(f"/groups/{gid}", {"name": "x"}).status_code == 403
    assert mert.delete(f"/groups/{gid}").status_code == 403
    assert mert.post(f"/groups/{gid}/invite-code").status_code == 403


def test_leave_rules(flat, make_user):
    g, (elif_, mert, *_) = flat
    gid = g["group_id"]
    assert elif_.post(f"/groups/{gid}/leave").status_code == 409  # must transfer first
    assert mert.post(f"/groups/{gid}/leave").status_code == 204
    assert mert.get(f"/groups/{gid}").status_code == 404
    solo = make_user("Solo")
    sg = solo.post("/groups", {"name": "Solo"}).json()
    r = solo.post(f"/groups/{sg['group_id']}/leave")
    assert r.status_code == 409 and "Delete" in r.json()["detail"]


def test_remove_transfer_regenerate_delete(flat):
    g, (elif_, mert, ayse, burak) = flat
    gid = g["group_id"]
    assert elif_.delete(f"/groups/{gid}/members/{burak.id}").status_code == 204
    assert burak.get(f"/groups/{gid}").status_code == 404
    new = elif_.post(f"/groups/{gid}/invite-code").json()["invite_code"]
    assert new != g["invite_code"]
    assert burak.post("/groups/join", {"invite_code": g["invite_code"]}).status_code == 404
    assert elif_.post(f"/groups/{gid}/transfer", {"user_id": mert.id}).json()["role"] == "member"
    assert elif_.delete(f"/groups/{gid}").status_code == 403
    assert mert.delete(f"/groups/{gid}").status_code == 204
    assert elif_.get(f"/groups/{gid}").status_code == 404


def test_email_invitation_single_use(flat, make_user):
    g, (elif_, *_) = flat
    gid = g["group_id"]
    deniz = make_user("Deniz")
    r = elif_.post(f"/groups/{gid}/invitations", {"email": deniz.user["email"]})
    assert r.status_code == 201
    token = email.outbox[-1].body.split("/invite/")[1].split()[0]
    assert len(elif_.get(f"/groups/{gid}/invitations").json()) == 1
    assert deniz.post("/groups/invitations/accept", {"token": token}).status_code == 200
    assert elif_.get(f"/groups/{gid}/invitations").json() == []
    other = make_user("Other")
    assert other.post("/groups/invitations/accept", {"token": token}).status_code == 404
