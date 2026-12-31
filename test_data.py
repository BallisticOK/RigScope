import secrets

import main

BUILD = {
    "name": "Desk",
    "status": "Current",
    "cpu": "Intel Core i7-6700",
    "gpu": "RTX 2060 6GB",
    "memory": "16GB",
    "storage": "SSD",
    "motherboard": "board",
    "resolution": "1920x1080",
}


def account(client, name):
    client.cookies.clear()
    main.limit.reset()

    def post(path, body):
        return client.post("/api/" + path, json=body)

    data = {"username": name, "password": secrets.token_hex()}
    assert post("auth/register", data).is_success
    return post


def test_compare_uses_the_best_evidence(client):
    post = account(client, "owner")
    saved = post("pcs", BUILD).json()
    newer = post(f"pcs?pc={saved['pc']}", {**BUILD, "gpu": "RTX 2080 Ti"}).json()
    game = post("games", {"title": "Fortnite"}).json()
    versions = [saved["version"], newer["version"]]
    path = "/api/compare?version={}&version={}".format(*versions)
    data = client.get(path).json()
    assert [b["gpu"]["score"] > 100 for b in data["builds"]] == [False, True]
    assert {c["kind"] for c in data["cells"]} == {"Player reports"}
    assert {c["resolution"] for c in data["cells"]} == {
        "1280x720",
        "1920x1080",
        "2560x1440",
    }
    result = {"game": game, "fps": 97, "preset": "high", "source": "MangoHud"}
    result |= {"version": versions[0], "kind": "Reported measurement"}
    assert post("results", result).is_success
    # Personal estimates never count as measurements.
    assert post("results", {**result, "fps": 500, "kind": "Estimate"}).is_success
    mine = [c for c in client.get(path).json()["cells"] if c["fps"] in (97, 500)]
    assert [(c["kind"], c["fps"], c["preset"]) for c in mine] == [
        ("Your measurement", 97, "High")
    ]
    same = f"/api/compare?version={versions[0]}&version={versions[0]}"
    assert client.get(same).status_code == 422
    assert client.get("/api/compare").status_code == 422
    account(client, "stranger")
    assert client.get(path).status_code == 404


def test_export_and_import(client):
    post = account(client, "owner")
    version = post("pcs", {**BUILD, "name": "=1+1", "notes": "mine"}).json()["version"]
    game = post("games", {"title": "Rust"}).json()
    row = {"version": version, "game": game, "fps": 60, "preset": "Low"}
    row |= {"source": "@cmd", "kind": "Estimate"}
    assert post("results", row).is_success
    exported = client.get("/api/export.json").json()
    assert exported["results"][0]["title"] == "Rust"
    assert "password" not in str(exported) and "digest" not in str(exported)
    sheet = client.get("/api/export.csv").text
    assert "'=1+1" in sheet and "'@cmd" in sheet
    post = account(client, "other")
    assert client.get("/api/export.json").json()["pcs"] == []
    assert "Rust" not in client.get("/api/export.csv").text
    assert post("import", {"pcs": exported["pcs"]}).json() == {"added": 1}
    assert post("import", {"pcs": [{"versions": []}]}).status_code == 422
    (copy,) = client.get("/api/dashboard").json()["versions"]
    assert copy["spec"]["notes"] == "mine" and copy["id"] != version


def test_hardware_search_and_headers(client):
    assert client.get("/api/hardware?kind=gpu&q=2060").status_code == 401
    account(client, "owner")
    found = client.get("/api/hardware?kind=gpu&q=rtx 2060").json()
    assert found[0]["model"] == "NVIDIA GeForce RTX 2060"
    assert found[0]["specs"]["vram_mb"] == 6000
    assert client.get("/api/hardware?kind=disk&q=a").status_code == 422
    headers = client.get("/api/health").headers
    assert "max-age" in headers["strict-transport-security"]
    assert headers["x-frame-options"] == "DENY"
    big = client.post("/api/import", content=b"x" * 1_000_001)
    assert big.status_code == 413


def test_local_transactions_wait_for_each_other(tmp_path):
    import threading

    import sqlalchemy as sa

    import db

    engine = sa.create_engine(f"sqlite:///{tmp_path / 'busy.db'}")
    db.share_sqlite(engine)
    with engine.begin() as c:
        c.exec_driver_sql("create table t (n integer)")
        c.exec_driver_sql("insert into t values (0)")
    failures = []

    def add():
        try:
            for _ in range(10):
                with engine.begin() as c:
                    n = c.exec_driver_sql("select n from t").scalar()
                    c.exec_driver_sql("update t set n = ?", (n + 1,))
        except sa.exc.OperationalError as e:
            failures.append(e)

    threads = [threading.Thread(target=add) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    with engine.begin() as c:
        assert not failures
        assert c.exec_driver_sql("select n from t").scalar() == 60
    engine.dispose()
