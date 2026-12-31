import db
from test_data import BUILD, account


def test_search_filters_and_ownership(client):
    post = account(client, "admin")
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    game = post("admin/games", {"title": "Fortnite"}).json()
    admin = dict(client.cookies)
    with db.engine.begin() as c:
        c.execute(
            db.games.update().values(
                details={"platforms": "PC, PS5", "released": "25 Jul, 2017"}
            )
        )

    def find(**filters):
        r = client.get("/api/search", params=filters)
        assert r.status_code == 200, r.text
        return r.json()

    def titles(**filters):
        return [(x["kind"], x["title"]) for x in find(**filters)["items"]]

    benchmark = {
        "game": game,
        "cpu": "AMD Ryzen 5 5600X",
        "gpu": "RTX 3070 8GB",
        "memory": "32GB",
        "resolution": "2560x1440",
        "preset": "Ultra",
        "fps": 140,
        "source": "https://example.com/review",
        "published": "2024-01-01",
        "method": "Replay",
        "native": "confirmed",
    }
    assert post("admin/benchmarks", benchmark).is_success

    post = account(client, "owner")
    owner = dict(client.cookies)
    saved = post("pcs", BUILD).json()["version"]
    secret = post("games", {"title": "Secret Prototype"}).json()
    result = {"version": saved, "fps": 97, "preset": "high", "source": "MangoHud"}
    result |= {"game": secret, "kind": "Reported measurement"}
    assert post("results", result).is_success
    with db.engine.begin() as c:
        c.execute(
            db.estimates.insert().values(
                version=saved,
                game=game,
                preset="High",
                state="ready",
                updated=1,
                model="auto",
                prediction={"low": 60, "high": 80},
            )
        )

    assert find() == {"items": [], "total": 0, "pages": 0}
    assert titles(q="desk", kind="PC") == [("PC", "Desk")]
    assert titles(q="secret") == [
        ("Game", "Secret Prototype"),
        ("FPS", "Secret Prototype"),
    ]
    assert titles(platform="ps5") == [("Game", "Fortnite")]
    assert titles(since=2017, until=2017) == [("Game", "Fortnite")]
    assert not titles(since=2018)
    fps = find(kind="FPS", sort="fastest")["items"]
    assert [x["evidence"] for x in fps] == [
        "Reviewed test",
        "Logged result",
        "AI estimate",
    ]
    assert fps[0]["source"] == "https://example.com/review"
    assert [x["fps"] for x in find(kind="FPS", low=70, high=100)["items"]] == [
        [60, 80],
        [97, 97],
    ]
    for filters in (
        {"height": 1440},
        {"memory": 32},
        {"preset": "ultra"},
        {"evidence": "Reviewed test"},
        {"maker": "AMD"},
        {"gpu": "3070"},
    ):
        assert len(find(kind="FPS", **filters)["items"]) == 1, filters
    parts = find(kind="GPU", maker="NVIDIA")
    assert parts["total"] > 25 and len(parts["items"]) == 25
    second = find(kind="GPU", maker="NVIDIA", page=2)["items"]
    assert second and second[0] not in parts["items"]
    assert not titles(q="owner", kind="Member")

    account(client, "stranger")
    assert not titles(q="secret")
    assert not titles(q="desk")
    assert [x["evidence"] for x in find(kind="FPS")["items"]] == ["Reviewed test"]
    client.cookies.clear()
    assert client.get("/api/search?q=desk").status_code == 401
    client.cookies.update(admin)
    assert titles(q="owner") == [("Member", "owner")]
    assert not titles(q="secret")
    client.cookies.clear()
    client.cookies.update(owner)
    assert titles(q="fortnite", kind="Game") == [("Game", "Fortnite")]


def test_import_upgrades_store_links_once(client):
    post = account(client, "admin")
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    old = "https://store.steampowered.com/search/?term=Rust"
    new = "https://store.steampowered.com/app/252490/"
    for title in ("Rust", "Edited"):
        assert post("admin/games", {"title": title, "url": old}).is_success
    with db.engine.begin() as c:
        c.execute(
            db.games.update()
            .where(db.games.c.title == "Edited")
            .values(details={"manual": ["genre"]})
        )
    batch = [
        {"title": "Rust", "url": new},
        {"title": "Edited", "url": new},
        {"title": "Fresh", "url": "https://store.steampowered.com/app/570/"},
        {"title": "Elsewhere", "url": "https://example.com/"},
    ]
    counts = {"added": 2, "skipped": 2, "linked": 2}
    assert post("admin/import", batch).json() == counts
    games = {g["title"]: g["url"] for g in client.get("/api/dashboard").json()["games"]}
    assert (games["Rust"], games["Edited"]) == (new, old)
    with db.engine.begin() as c:
        jobs = c.execute(db.runs.select()).all()
        assert {(r.kind, r.target) for r in jobs} == {
            ("metadata", new),
            ("metadata", "https://store.steampowered.com/app/570/"),
        }
        change = c.execute(db.changes.select()).one()
        assert change.changed == {"url": [old, new]}
    # Waiting jobs are not queued twice.
    assert post("admin/import", batch).json()["linked"] == 0
