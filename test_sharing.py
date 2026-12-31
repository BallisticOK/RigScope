import db
from test_data import BUILD, account


def switch(client, cookies):
    client.cookies.clear()
    for name, value in cookies.items():
        client.cookies.set(name, value, domain="testserver.local", path="/")


def test_shared_access(client, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test")

    def dash():
        return client.get("/api/dashboard").json()

    post = account(client, "member")
    member = dict(client.cookies)
    account(client, "stranger")
    stranger = dict(client.cookies)
    account(client, "owner")
    owner = dict(client.cookies)
    with db.engine.begin() as c:
        c.execute(
            db.users.update().where(db.users.c.username == "owner").values(admin=True)
        )
    saved = post("pcs", {**BUILD, "notes": "private note"}).json()
    pc, version = saved["pc"], saved["version"]
    shared_game = post("admin/games", {"title": "Rust"}).json()
    secret_game = post("games", {"title": "Secret prototype"}).json()

    def result(game):
        row = {"version": version, "game": game, "fps": 60, "preset": "Low"}
        return post("results", {**row, "source": "me", "kind": "Estimate"}).status_code

    assert result(shared_game) == result(secret_game) == 200
    estimates = f"/api/estimates/{version}"
    compare = f"/api/compare?version={version}"

    def readable():
        return {client.get(p).status_code for p in (estimates, compare)}

    switch(client, member)
    assert readable() == {404} and not dash()["versions"]
    assert client.get(f"/api/pcs/{pc}/shares").status_code == 404
    assert post(f"pcs/{pc}/shares", {"username": "member"}).status_code == 404

    switch(client, owner)
    for name in ("owner", "nobody"):
        assert post(f"pcs/{pc}/shares", {"username": name}).status_code == 422
    assert post(f"pcs/{pc}/shares", {"username": "Member"}).is_success

    switch(client, member)
    assert readable() == {200}
    page = client.get("/api/dashboard").text
    assert "private note" not in page and "Secret prototype" not in page
    (seen,) = dash()["versions"]
    assert seen["shared"]["owner"] == "owner" and seen["shared"]["level"] == "view"
    assert [r["game"] for r in dash()["results"]] == [shared_game]
    # Viewing grants no way to change anything.
    ask = {"version": version, "game": shared_game}
    assert result(shared_game) == 404
    assert post("estimates", ask).status_code == 404
    assert post(f"pcs?pc={pc}", BUILD).status_code == 404
    assert client.get("/api/export.json").json()["pcs"] == []

    switch(client, owner)
    level = {"username": "member", "level": "edit"}
    assert post(f"pcs/{pc}/shares", level).is_success
    (row,) = client.get(f"/api/pcs/{pc}/shares").json()

    switch(client, member)
    own_game = post("games", {"title": "Mine"}).json()
    assert result(shared_game) == 200
    assert result(own_game) == result(secret_game) == 404
    assert post("estimates", ask).json() == {"queued": 1}
    assert post("estimates", {**ask, "game": own_game}).status_code == 404
    assert post(f"pcs?pc={pc}", BUILD).status_code == 404

    switch(client, stranger)
    assert readable() == {404}
    assert post(f"shares/{row['id']}/remove", {}).status_code == 404

    switch(client, owner)
    assert len(dash()["results"]) == 3
    assert "shared" not in dash()["versions"][0]
    assert post(f"shares/{row['id']}/remove", {}).is_success
    switch(client, member)
    assert readable() == {404} and not dash()["versions"] and not dash()["results"]
    assert result(shared_game) == 404


def test_shared_estimates_use_the_owners_quota(client, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test")
    post = account(client, "member")
    member = dict(client.cookies)
    account(client, "owner")
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    saved = post("pcs", BUILD).json()
    games = [{"title": f"Game {i}"} for i in range(130)]
    assert post("admin/import", games).is_success
    share = {"username": "member", "level": "edit"}
    assert post(f"pcs/{saved['pc']}/shares", share).is_success
    switch(client, member)
    ask = {"version": saved["version"]}
    assert post("estimates", ask).json() == {"queued": 130}
    assert post("estimates", {**ask, "preset": "Low"}).status_code == 429
