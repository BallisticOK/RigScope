import secrets

import db
import main
from test_data import BUILD, account
from test_notices import promote, texts
from test_sharing import switch


def tables_with(column, value):
    with db.engine.begin() as c:
        return {
            t.name
            for t in db.metadata.sorted_tables
            if column in t.c and c.execute(t.select().where(t.c[column] == value)).all()
        }


def test_deleting_an_account_removes_only_personal_data(client):
    post = account(client, "keeper")
    keeper = dict(client.cookies)
    kept_pc = post("pcs", BUILD).json()["pc"]
    promote("keeper")

    client.cookies.clear()
    password = secrets.token_hex()
    login = {"username": "leaver", "password": password}
    assert post("auth/register", login).is_success
    leaver = dict(client.cookies)
    promote("leaver")
    saved = post("pcs", {**BUILD, "name": "Leaving"}).json()
    public = post("admin/games", {"title": "Rust"}).json()
    private = post("games", {"title": "Diary"}).json()
    for game in (public, private):
        row = {"version": saved["version"], "game": game, "fps": 60, "preset": "Low"}
        assert post("results", {**row, "source": "me", "kind": "Estimate"}).is_success
    assert post(f"pcs/{saved['pc']}/shares", {"username": "keeper"}).is_success
    assert post("devices/pair", {"pc": saved["pc"]}).is_success

    def leave(**body):
        main.limit.reset()
        return post("account/delete", body).status_code

    assert leave(username="keeper", current=password) == 422
    assert leave(username="leaver") == 422
    assert leave(username="leaver", current=secrets.token_hex()) == 403
    assert client.get("/api/dashboard").json()["versions"]
    assert leave(username="Leaver", current=password) == 200

    switch(client, leaver)
    assert client.get("/api/dashboard").status_code == 401
    client.cookies.clear()
    main.limit.reset()
    assert post("auth/login", login).status_code == 401

    # Nothing personal is left. The published game and the audit log stay.
    with db.engine.begin() as c:
        gone = c.execute(
            db.users.select().where(db.users.c.username.startswith("deleted#"))
        ).one()
        left = c.scalars(db.s.select(db.games.c.title)).all()
        assert c.scalars(db.s.select(db.results.c.id)).all() == []
    assert gone.password == "" and gone.suspended and not gone.admin
    assert gone.display == "Deleted account" and left == ["Rust"]
    assert tables_with("owner", gone.id) == {"games"}
    assert tables_with("member", gone.id) == set()

    switch(client, keeper)
    page = client.get("/api/dashboard").json()
    assert [v["pc"] for v in page["versions"]] == [kept_pc]
    assert [m["username"] for m in page["members"]] == ["keeper"]
    assert "leaver deleted the shared PC Leaving" in texts(client)
    # The name is free again.
    client.cookies.clear()
    main.limit.reset()
    assert post("auth/register", login).is_success


def test_the_last_administrator_cannot_leave(client):
    account(client, "member")
    client.cookies.clear()
    password = secrets.token_hex()
    body = {"username": "boss", "password": password}
    assert client.post("/api/auth/register", json=body).is_success
    promote("boss")
    reply = client.post(
        "/api/account/delete", json={"username": "boss", "current": password}
    )
    assert reply.status_code == 409


def test_steam_only_account_needs_a_recent_sign_in(client):
    account(client, "steamer")
    with db.engine.begin() as c:
        c.execute(db.users.update().values(password="", steam_id="7656"))
        c.execute(db.sessions.update().values(expires=db.sessions.c.expires - 1000))
    path = "/api/account/delete"
    assert client.post(path, json={"username": "steamer"}).status_code == 403
    with db.engine.begin() as c:
        c.execute(db.sessions.update().values(expires=db.sessions.c.expires + 1000))
    assert client.post(path, json={"username": "steamer"}).is_success


def test_delete_one_pc(client):
    account(client, "stranger")
    stranger = dict(client.cookies)
    post = account(client, "owner")
    owner = dict(client.cookies)
    pc = post("pcs", BUILD).json()["pc"]
    other = post("pcs", {**BUILD, "name": "Other"}).json()["pc"]
    switch(client, stranger)
    assert post(f"pcs/{pc}/delete", {"name": "Desk"}).status_code == 404
    switch(client, owner)
    assert post(f"pcs/{pc}/delete", {"name": "Dusk"}).status_code == 422
    assert post(f"pcs/{pc}/delete", {"name": "Desk"}).is_success
    versions = client.get("/api/dashboard").json()["versions"]
    assert [v["pc"] for v in versions] == [other]
