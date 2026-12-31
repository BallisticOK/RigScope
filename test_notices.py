import asyncio
import time

import db
import notices
import predictions
import research
from test_data import BUILD, account
from test_sharing import switch


def listed(client):
    return client.get("/api/notices").json()


def texts(client):
    return [n["text"] for n in listed(client)["items"]]


def promote(name):
    with db.engine.begin() as c:
        c.execute(
            db.users.update().where(db.users.c.username == name).values(admin=True)
        )


def test_notices_reach_the_right_people_once(client):
    post = account(client, "member")
    member = dict(client.cookies)
    account(client, "boss")
    boss = dict(client.cookies)
    promote("boss")
    pc = post("pcs", BUILD).json()["pc"]

    switch(client, member)
    game = post("games", {"title": "Rust"}).json()
    assert not texts(client) and "review" not in listed(client)["kinds"]

    switch(client, boss)
    assert texts(client) == ["1 submitted game is waiting for your review"]
    assert post(f"admin/games/{game}/approve", {}).is_success
    share = {"username": "member"}
    for _ in range(2):
        assert post(f"pcs/{pc}/shares", share).is_success

    switch(client, member)
    assert sorted(texts(client)) == [
        "Rust is now in the global games list",
        "boss lets you view Desk",
    ]
    assert listed(client)["unread"] == 2
    newest = max(n["created"] for n in listed(client)["items"])
    assert post("notices/read", {"until": newest - 100}).is_success
    assert listed(client)["unread"] == 2
    assert post("notices/read", {"until": newest}).is_success
    assert listed(client)["unread"] == 0

    # The same access again is not news. Different access is.
    switch(client, boss)
    assert post(f"pcs/{pc}/shares", share).is_success
    switch(client, member)
    assert listed(client)["unread"] == 0
    switch(client, boss)
    assert post(f"pcs/{pc}/shares", {**share, "level": "edit"}).is_success
    switch(client, member)
    assert listed(client)["unread"] == 1
    assert "boss lets you add results to Desk" in texts(client)

    # Muted kinds are never stored, and the other account is not affected.
    assert post("notices/preferences", {"muted": ["nonsense"]}).status_code == 422
    assert post("notices/preferences", {"muted": ["announcements"]}).is_success
    assert post("admin/announcements", {"text": "Restart"}).status_code == 403
    switch(client, boss)
    assert post("admin/announcements", {"text": "Restart at 8"}).is_success
    assert "Restart at 8" in texts(client)
    switch(client, member)
    assert "Restart at 8" not in texts(client)
    assert listed(client)["muted"] == ["announcements"]


def test_a_new_arrival_is_news_after_the_queue_was_empty(client):
    post = account(client, "boss")
    promote("boss")
    for title in ("Rust", "DayZ"):
        game = post("games", {"title": title}).json()
        assert listed(client)["unread"] == 1
        post("notices/read", {"until": int(time.time())})
        post(f"admin/games/{game}/decline", {})
        post("notices/read", {"until": int(time.time())})


def test_finished_estimates_and_reviewed_results(client):
    post = account(client, "boss")
    promote("boss")
    version = post("pcs", BUILD).json()["version"]
    ids = [post("admin/games", {"title": t}).json() for t in ("Rust", "DayZ")]
    row = {"version": version, "preset": "High", "state": "queued", "updated": 1}
    with db.engine.begin() as c:
        for game in ids:
            values = {**row, "game": game, "model": "auto", "prediction": {}}
            c.execute(db.estimates.insert().values(**values))
        jobs = c.execute(db.estimates.select().order_by(db.estimates.c.id)).all()
    value = {"cpu": [80, 90], "gpu": [50, 60], "low": 50, "high": 60}
    predictions.save_batch(jobs[:1], {"0": value}, {})
    assert not texts(client)
    predictions.save_batch(jobs[1:], {"0": None}, {})
    assert texts(client) == ["Desk at High: 1 FPS estimate ready, 1 game without one"]

    result = {k: BUILD[k] for k in ("cpu", "gpu", "memory", "resolution")}
    result |= {
        "game": ids[0],
        "preset": "High",
        "fps": 71,
        "source": "https://example.com/review",
        "published": "2024-01-01",
        "native": "confirmed",
        "method": "Built-in benchmark",
    }
    reply = post("admin/benchmarks", result)
    assert reply.is_success, reply.text
    assert texts(client)[0].startswith("New reviewed result for Desk: Rust averages 71")


def test_failed_search_tells_who_asked(client, monkeypatch):
    post = account(client, "boss")
    promote("boss")
    game = post("admin/games", {"title": "Rust"}).json()
    monkeypatch.setattr(research, "search_enabled", lambda: False)
    with db.engine.begin() as c:
        c.execute(db.runs.delete())
        research.enqueue(c, game, "search", "Rust FPS", 1)
        research.enqueue(c, game, "page", "https://example.com/a", 1)
    while asyncio.run(research.work()):
        pass
    assert texts(client) == [
        "Research for Rust failed: No search provider is configured"
    ]


def test_favourites_stay_private_and_reachable(client):
    post = account(client, "other")
    secret = post("games", {"title": "Secret"}).json()
    post = account(client, "owner")
    pc = post("pcs", BUILD).json()["pc"]
    game = post("games", {"title": "Rust"}).json()

    def star(kind, target, on=True):
        return post("favourites", {"kind": kind, "id": target, "on": on})

    assert star("games", secret).status_code == 404
    assert star("games", game).json() == {"games": [game], "pcs": []}
    assert star("pcs", pc).is_success
    assert post("notices/preferences", {"muted": ["devices"]}).is_success
    saved = client.get("/api/dashboard").json()["favourites"]
    assert saved == {"games": [game], "pcs": [pc]}
    assert star("games", game, False).json() == {"games": [], "pcs": [pc]}


def test_every_kind_has_a_name():
    assert set(notices.KINDS) == set(notices.Kind.__args__)
