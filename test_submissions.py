import db
import research
from test_data import BUILD, account
from test_sharing import switch


def test_member_result_needs_review(client):
    post = account(client, "admin")
    admin = dict(client.cookies)
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    game = post("admin/games", {"title": "Fortnite"}).json()
    account(client, "member")
    member = dict(client.cookies)
    build = {**BUILD, "memory": "16GB", "parts": {"gpu_driver": "621.47"}}
    saved = post("pcs", build).json()
    body = {
        "version": saved["version"],
        "game": game,
        "preset": "High",
        "fps": 110,
        "low1": 80,
        "seconds": 90,
        "tool": "CapFrameX",
        "scene": "Replay",
        "game_version": "33.0",
        "native": "confirmed",
        "genuine": "confirmed",
    }

    def matches(version):
        return client.get(f"/api/estimates/{version}").json()["matches"]

    assert post("submissions", {**body, "low1": 200}).status_code == 422
    assert post("submissions", {**body, "genuine": ""}).status_code == 422
    assert post("submissions", {**body, "seconds": 5}).status_code == 422
    private = post("games", {"title": "Secret"}).json()
    assert post("submissions", {**body, "game": private}).status_code == 404
    assert post("submissions", body).is_success
    assert post("submissions", body).status_code == 409
    assert post("submissions", {**body, "fps": 1900}).is_success
    assert not matches(saved["version"])
    # The journal keeps it straight away.
    assert len(client.get("/api/dashboard").json()["results"]) == 2
    assert post("admin/findings/1/approve", {}).status_code in (403, 422)

    switch(client, admin)
    assert post("submissions", body).status_code == 404
    good, odd = client.get("/api/admin/research").json()["findings"]
    assert good["score"] == 80 and odd["score"] <= 30
    assert "Far from player reports" in odd["reasons"][0]
    approve = {**good["details"], "game": game, "native": "confirmed"}
    path = f"admin/findings/{good['id']}/approve"
    assert post(path, approve).is_success
    assert post(f"admin/findings/{odd['id']}/reject", {}).is_success
    # Results typed in by an administrator still need a public source.
    assert post("admin/benchmarks", approve).status_code == 422
    other = post("pcs", build).json()["version"]
    (match,) = matches(other)
    assert match["fps"] == 110 and match["member"] and match["source"] is None
    assert "member" not in str({**match, "member": 0}).replace("'member'", "")
    # There is no page to recheck.
    with db.engine.begin() as c:
        c.execute(db.benchmarks.update().values(created=0))
        research.store(c, "research", {**research.DEFAULTS, "enabled": True})
    assert research.schedule() == 0

    switch(client, member)
    states = [(x["fps"], x["state"]) for x in client.get("/api/submissions").json()]
    assert states == [(1900, "rejected"), (110, "approved")]
