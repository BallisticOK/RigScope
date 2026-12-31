import secrets

import pytest
import sqlalchemy as s

import db
import main


def test_history_and_isolation(client):
    def post(path, **data):
        return client.post("/api/" + path, json=data)

    def load():
        return client.get("/api/dashboard").json()

    a = {"username": "alice", "password": secrets.token_hex()}
    assert client.get("/api/dashboard").status_code == 401
    assert post("auth/register", **a).is_success
    build = {
        "name": "Main",
        "status": "Current",
        "cpu": "a",
        "gpu": "b",
        "memory": "c",
        "storage": "d",
        "motherboard": "e",
        "resolution": "f",
    }
    first = post("pcs", **build).json()
    build["gpu"] = "upgrade"
    path = f"pcs?pc={first['pc']}"
    assert post(path, **build).is_success
    assert [v["spec"]["gpu"] for v in load()["versions"]] == ["upgrade", "b"]
    result = {
        "version": first["version"],
        "game": post("games", title="Rust").json(),
        "fps": 50,
        "preset": "Low",
        "source": "test",
        "kind": "Estimate",
    }
    assert post("results", **result).is_success
    assert post("logout").is_success
    assert client.get("/api/dashboard").status_code == 401
    assert post(
        "auth/register", username="bob", password=secrets.token_hex()
    ).is_success
    assert all(load()[key] == [] for key in ["versions", "games", "results"])
    assert post(path, **build).status_code == 404
    assert post("results", **result).status_code == 404
    other = post("pcs", **build).json()
    assert post("results", **{**result, "version": other["version"]}).status_code == 404
    assert (
        post(
            "results", **{**result, "game": post("games", title="Rust").json()}
        ).status_code
        == 404
    )
    assert post("auth/login", **a).is_success
    assert load()["results"][0]["kind"] == "Estimate"


def test_limits(client):
    assert client.post("/api/logout", headers={"x-rigscope": ""}).status_code == 403
    for i in range(9):
        response = client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "short-but-long-enough"},
        )
        assert "short" not in response.text
    assert response.status_code == 429


def test_publication_and_private_results(client):
    import json
    from pathlib import Path

    def post(path, body=None):
        return client.post("/api/" + path, json=body or {})

    def load():
        return client.get("/api/dashboard").json()

    alice = {"username": "alice", "password": secrets.token_hex()}
    assert post("auth/register", alice).is_success
    game = post("games", {"title": "Sample", "status": "global"}).json()
    second = post("games", {"title": "Hidden"}).json()
    assert load()["games"][0]["status"] == "pending"
    assert (
        post("games", {"title": "Invalid", "url": "javascript:alert(1)"}).status_code
        == 422
    )
    approve = f"admin/games/{game}/approve"
    assert post(approve).status_code == 403
    assert post("admin/games", {"title": "Bad"}).status_code == 403
    batch = json.loads(Path("catalog.json").read_text(encoding="utf8"))
    assert post("admin/import", batch).status_code == 403
    build = dict.fromkeys(
        ["name", "cpu", "gpu", "memory", "motherboard", "resolution", "storage"], "a"
    )
    build["status"] = "Current"
    result = {
        "version": post("pcs", build).json()["version"],
        "game": game,
        "fps": 50,
        "preset": "Low",
        "source": "private",
        "kind": "Estimate",
    }
    assert post("results", result).is_success
    assert post(
        "auth/register", {"username": "reviewer", "password": secrets.token_hex()}
    ).is_success
    assert not load()["games"] and not load()["pending"]
    with db.engine.begin() as c:
        c.execute(
            db.users.update()
            .where(db.users.c.username == "reviewer")
            .values(admin=True)
        )
    assert len(load()["pending"]) == 2
    assert post(approve).is_success
    assert post(f"admin/games/{second}/decline").is_success
    assert not load()["results"] and not load()["pending"]
    assert post("admin/games", {"title": " sample "}).status_code == 409
    assert post("admin/games", {"title": "New"}).is_success
    assert post("admin/import", batch).json()["added"] == len(batch)
    assert post("admin/import", batch).json()["skipped"] == len(batch)
    assert post(
        "auth/register", {"username": "third", "password": secrets.token_hex()}
    ).is_success
    assert len(load()["games"]) == len(batch) + 2 and not load()["results"]
    result["version"] = post("pcs", build).json()["version"]
    assert post("results", {**result, "game": second}).status_code == 404
    assert post("results", result).is_success
    assert post("auth/login", alice).is_success
    assert len(load()["results"]) == 1
    assert len(load()["games"]) == len(batch) + 3


def test_estimate_queue(client, monkeypatch):
    import asyncio
    import json

    import predictions

    def post(path, **body):
        return client.post("/api/" + path, json=body)

    def register(name):
        assert post(
            "auth/register", username=name, password=secrets.token_hex()
        ).is_success
        return post(
            "pcs",
            name="private name",
            notes="private notes",
            cpu="Intel Core i7-6700",
            gpu="NVIDIA GeForce RTX 2060 6GB",
            resolution="1080p",
            storage="disk",
            memory="16GB",
            motherboard="board",
            status="Current",
        ).json()["version"]

    version = register("owner")
    game = post("games", title="Game A").json()
    post("games", title="Game B")
    assert post("estimates", version=version).status_code == 503
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", secrets.token_hex())
    assert post("estimates", version=version).json() == {"queued": 2}
    assert post("estimates", version=version).json() == {"queued": 0}
    reply = {"0": {"cpu": [60, 80], "gpu": [30, 50]}, "1": None}

    expected_preset = "High"
    asked = []

    async def simulate(self, url, **opts):
        assert url == "https://example.invalid/v1/chat/completions"
        sent = json.loads(opts["json"]["messages"][1]["content"])
        titles = sent.pop("games")
        asked.append(titles)
        assert sent == {
            "hardware": {
                "cpu": "Intel Core i7-6700",
                "gpu": "NVIDIA GeForce RTX 2060 6GB",
                "memory": "16GB",
                "resolution": "1080p",
            },
            "preset": expected_preset,
        }
        answers = {k: reply[k] for k in titles}
        return predictions.httpx.Response(
            200,
            request=predictions.httpx.Request("POST", url),
            json={"choices": [{"message": {"content": json.dumps(answers)}}]},
        )

    monkeypatch.setattr(predictions.httpx.AsyncClient, "post", simulate)
    assert asyncio.run(predictions.process_batch())
    path = f"/api/estimates/{version}"
    rows = client.get(path).json()["items"]
    assert {r["state"] for r in rows} == {"ready", "unknown"}
    assert not client.get("/api/dashboard").json()["results"]
    assert post("estimates", version=version, game=game).json() == {"queued": 0}
    assert post("estimates", version=version, preset="Ultra").is_success
    expected_preset = "Ultra"
    reply["0"]["gpu"][1] = 3
    assert asyncio.run(predictions.process_batch())
    assert all(
        r["state"] == "failed"
        for r in client.get(path).json()["items"]
        if r["preset"] == "Ultra" and r["game"] == game
    )
    # Only the game with the bad answer is asked again.
    both = {"0": "Game A", "1": "Game B"}
    assert asked == [both, both, {"0": "Game A"}]
    other = register("neighbour")
    assert client.get(path).status_code == 404
    assert post("estimates", version=version).status_code == 404
    assert post("estimates", version=other, game=game).status_code == 404


def test_account_controls(client):
    def post(path, **body):
        return client.post("/api/" + path, json=body)

    def login(password):
        return post("auth/login", username="owner", password=password)

    def token():
        return client.cookies.get(main.cookie)

    def use(value):
        client.cookies.clear()
        client.cookies.set(main.cookie, value, domain="testserver.local", path="/")

    def dashboard():
        return client.get("/api/dashboard")

    first, second, third = (secrets.token_urlsafe(24) for _ in range(3))
    assert post("auth/register", username="owner", password=first).is_success
    original = token()
    sid = dashboard().json()["sessions"][0]["id"]
    assert post(f"sessions/{sid}/revoke").status_code == 404
    client.cookies.clear()
    assert post("auth/register", username="bob", password=first).is_success
    assert post(f"sessions/{sid}/revoke").status_code == 404
    assert login(first).is_success
    current = token()
    items = dashboard().json()["sessions"]
    assert len(items) == 2 and sum(i["current"] for i in items) == 1
    assert all(set(i) == {"id", "device", "expires", "current"} for i in items)
    assert post(f"sessions/{sid}/revoke").is_success
    use(original)
    assert dashboard().status_code == 401
    use(current)
    assert post("account/password", current=third, password=second).status_code == 403
    assert post("account/password", current=first, password=first).status_code == 422
    assert post("account/recovery", current=third).status_code == 403
    old_code = post("account/recovery", current=first).json()["code"]
    assert old_code not in dashboard().text
    client.cookies.clear()
    assert login(first).is_success
    other = token()
    assert post("account/password", current=first, password=second).is_success
    assert token() != other
    assert len(dashboard().json()["sessions"]) == 1
    assert not dashboard().json()["recoveryUntil"]
    for stale in (current, other):
        use(stale)
        assert dashboard().status_code == 401
    client.cookies.clear()
    assert login(first).status_code == 401
    assert login(second).is_success

    def reset(code, password):
        return post("account/reset", code=code, username="owner", password=password)

    assert reset(old_code, third).status_code == 403
    new_code = post("account/recovery", current=second).json()["code"]
    with db.engine.begin() as c:
        assert c.scalar(
            s.select(db.users.c.recovery_digest).where(db.users.c.username == "owner")
        ) == main.digest(new_code)
    stale = token()
    client.cookies.clear()
    assert reset(new_code, third).is_success
    assert dashboard().is_success
    assert reset(new_code, first).status_code == 403
    use(stale)
    assert dashboard().status_code == 401
    client.cookies.clear()
    assert login(third).is_success
    expired = post("account/recovery", current=third).json()["code"]
    with db.engine.begin() as c:
        c.execute(db.users.update().values(recovery_until=1))
    assert reset(expired, first).status_code == 403


def test_authenticator(client, monkeypatch):
    import pyotp
    from cryptography.fernet import Fernet

    import factors

    monkeypatch.setenv("MFA_KEY", Fernet.generate_key().decode())
    password = secrets.token_hex()
    credentials = {"username": "owner", "password": password}

    def post(path, **body):
        return client.post("/api/" + path, json=body)

    def login(code=""):
        return post("auth/login", **credentials, factor=code)

    def dashboard():
        return client.get("/api/dashboard")

    assert post("auth/register", **credentials).is_success
    recovery = post("account/recovery", current=password).json()["code"]
    start = post("account/mfa/start", current=password).json()
    otp = pyotp.TOTP(start["secret"])
    assert start["qr"].startswith("data:image/png;base64,")
    initial = client.cookies.get(main.cookie)
    client.cookies.clear()
    assert post("auth/register", username="another", password=password).is_success

    def confirm(ticket, code):
        return post("account/mfa/confirm", ticket=ticket, factor=code)

    assert confirm(start["ticket"], otp.now()).status_code == 403
    assert not dashboard().json()["mfa"]
    client.cookies.clear()
    client.cookies.set(main.cookie, initial, domain="testserver.local", path="/")
    expired = (
        factors.cipher()
        .encrypt_at_time(factors.cipher().decrypt(start["ticket"]), 1)
        .decode()
    )
    assert confirm(expired, otp.now()).status_code == 403
    assert confirm(start["ticket"], "invalid").status_code == 403
    assert not dashboard().json()["mfa"]
    code = otp.now()
    backups = confirm(start["ticket"], code).json()["backups"]
    assert len(set(backups)) == 8
    assert dashboard().json()["mfa"]
    assert (
        backups[0] not in dashboard().text and start["secret"] not in dashboard().text
    )
    with db.engine.begin() as c:
        stored = c.scalar(
            s.select(db.users.c.mfa).where(db.users.c.username == "owner")
        )
        assert (
            start["secret"] not in stored
            and backups[0] not in factors.cipher().decrypt(stored).decode()
        )
    assert post("account/recovery", current=password).status_code == 403
    assert (
        post(
            "account/password", current=password, password=secrets.token_hex()
        ).status_code
        == 403
    )
    client.cookies.clear()
    assert (
        post(
            "account/reset",
            code=recovery,
            username="owner",
            password=secrets.token_hex(),
        ).status_code
        == 403
    )
    assert login().status_code == 403
    assert login(code).status_code == 403
    assert dashboard().status_code == 401
    assert login(backups[0]).is_success
    assert login(backups[0]).status_code == 403
    rotated = post("account/mfa/replace", current=password, factor=backups[1]).json()[
        "backups"
    ]
    assert login(backups[2]).status_code == 403
    assert post("account/mfa/disable", current=password, factor=rotated[0]).is_success
    assert not dashboard().json()["mfa"]
    assert login().is_success


def test_benchmark_evidence(client, monkeypatch):
    import asyncio

    import predictions

    def post(path, **body):
        return client.post("/api/" + path, json=body)

    def add(**changes):
        v = post("pcs", **{**build, **changes}).json()["version"]
        return v

    def feed(v):
        return client.get(f"/api/estimates/{v}").json()

    assert post(
        "auth/register", username="curator", password=secrets.token_hex()
    ).is_success
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    game = post("admin/games", title="Game").json()
    build = {
        "cpu": "Intel Core i7-6700",
        "gpu": "NVIDIA GeForce RTX 2060 6GB",
        "memory": "16GB DDR4",
        "resolution": "1920x1080",
        "name": "PC",
        "status": "Current",
        "motherboard": "board",
        "storage": "SSD",
    }
    ref = {
        "cpu": "i7-6700",
        "gpu": "RTX 2060 6 GB",
        "memory": "16 GB DDR4",
        "resolution": "1080p",
        "preset": "High",
        "game": game,
        "source": "https://example.org/test",
        "method": "Synthetic fixture",
        "published": "2024-01-01",
        "fps": 55,
        "native": "confirmed",
    }
    path = "admin/benchmarks"
    assert post(path, **ref).is_success
    assert post(path, **ref).status_code == 409
    assert post(path, **{**ref, "native": "no"}).status_code == 422
    assert post(path, **{**ref, "source": "http://example.org"}).status_code == 422
    v = add()
    assert len(feed(v)["matches"]) == 1
    for change in (
        {"cpu": "i7-6700K"},
        {"gpu": "RTX 2060 SUPER 8GB"},
        {"gpu": "RTX 2060 Laptop 6GB"},
        {"memory": "32 GB DDR4"},
        {"resolution": "1440p"},
    ):
        assert not feed(add(**change))["matches"]
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", secrets.token_hex())
    assert post("estimates", version=add(cpu="i7")).status_code == 422
    assert post("estimates", version=v).json() == {"queued": 0}
    assert post("estimates", version=v, preset="Low").json() == {"queued": 1}
    assert post(path + "/1/withdraw").is_success
    assert not feed(v)["matches"]
    assert post("estimates", version=v).json() == {"queued": 1}

    async def predict(spec, titles, preset, model):
        return {"0": predictions.Prediction(cpu=cpu, gpu=gpu).combine()}

    monkeypatch.setattr(predictions, "predict", predict)
    cpu, gpu = [70, 90], [35, 50]
    for _ in range(2):
        assert asyncio.run(predictions.process_batch())
    with db.engine.begin() as c:
        c.execute(
            db.estimates.update()
            .where(db.estimates.c.version == v, db.estimates.c.preset == "High")
            .values(prediction={"low": 10, "high": 20, "limit": "GPU"})
        )
    assert post("estimates", version=v).json() == {"queued": 1}
    assert asyncio.run(predictions.process_batch())
    assert (
        next(r for r in feed(v)["items"] if r["preset"] == "High")["previous"][
            "prediction"
        ]["low"]
        == 10
    )
    newer = add(gpu="RTX 4080 16GB")
    cpu, gpu = [40, 50], [120, 160]
    assert post("estimates", version=newer).is_success
    assert asyncio.run(predictions.process_batch())
    result = feed(newer)["items"][0]["prediction"]
    assert [result["low"], result["high"], result["limit"]] == [70, 90, "CPU"]
    assert result["reused"] == ["cpu"]
    assert post(
        "auth/register", username="member", password=secrets.token_hex()
    ).is_success
    assert post(path, **ref).status_code == 403
    assert post(path + "/1/withdraw").status_code == 403
    assert not client.get("/api/dashboard").json()["benchmarks"]
    separate = add(gpu="RTX 4080 16GB")
    assert post("estimates", version=separate).is_success
    assert asyncio.run(predictions.process_batch())
    assert feed(separate)["items"][0]["prediction"]["cpu"] == cpu


def test_intersecting_limits():
    from predictions import Prediction

    result = Prediction(cpu=[40, 80], gpu=[50, 70]).combine()
    assert [result["low"], result["high"], result["limit"]] == [40, 70, "Mixed"]
    with pytest.raises(ValueError):
        Prediction(cpu=[100, 80], gpu=[50, 70]).combine()


def test_admin_access_audit(client):
    def post(path, **body):
        return client.post("/api/" + path, json=body)

    def dash():
        return client.get("/api/dashboard").json()

    owner = {"username": "owner", "password": secrets.token_hex()}
    member = {"username": "other", "password": secrets.token_hex()}
    assert post("auth/register", **owner).is_success
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    client.cookies.clear()
    assert post("auth/register", **member).is_success
    member_token = client.cookies.get(main.cookie)
    recovery = post("account/recovery", current=member["password"]).json()["code"]
    assert dash()["members"] == dash()["audit"] == []
    assert post("admin/users/1/suspend", current=member["password"]).status_code == 403
    client.cookies.clear()
    assert post("auth/login", **owner).is_success
    assert post("admin/users/1/demote", current=owner["password"]).status_code == 409
    assert post("admin/users/2/promote", current=member["password"]).status_code == 403
    for action in ("promote", "demote", "suspend"):
        assert post("admin/users/2/" + action, current=owner["password"]).is_success
    assert [r["event"] for r in dash()["audit"]] == [
        "user.suspend",
        "user.demote",
        "user.promote",
    ]
    assert all(
        set(m) == {"id", "username", "self", "suspended", "admin"}
        for m in dash()["members"]
    )
    client.cookies.clear()
    client.cookies.set(main.cookie, member_token, domain="testserver.local", path="/")
    assert client.get("/api/dashboard").status_code == 401
    assert post("auth/login", **member).status_code == 403
    assert (
        post(
            "account/reset",
            username="other",
            code=recovery,
            password=secrets.token_hex(),
        ).status_code
        == 403
    )
    client.cookies.clear()
    assert post("auth/login", **owner).is_success
    main.limit.reset()
    assert post("admin/users/2/restore", current=owner["password"]).is_success
    assert post("auth/login", **member).is_success
    assert dash()["audit"] == [] and not dash()["admin"]


def test_community_estimates_api(client, monkeypatch):
    def post(path, **body):
        return client.post("/api/" + path, json=body)

    assert client.get("/api/method").status_code == 401
    assert post(
        "auth/register", username="owner", password=secrets.token_hex()
    ).is_success
    version = post(
        "pcs",
        name="PC",
        status="Current",
        cpu="Intel Core i7-6700",
        gpu="NVIDIA GeForce RTX 2060 6GB",
        memory="16GB",
        storage="SSD",
        motherboard="board",
        resolution="1920x1080",
    ).json()["version"]
    known = post("games", title="Grand Theft Auto V (Legacy)").json()
    post("games", title="Something New")
    rows = client.get(f"/api/estimates/{version}").json()["community"]
    assert {r["game"] for r in rows} == {known} and len(rows) == 4
    assert client.get("/api/method").json()["validation"]["held_out_pairs"]
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", secrets.token_hex())
    # The library request skips covered games. Choosing one still asks the provider.
    assert post("estimates", version=version).json() == {"queued": 1}
    assert post("estimates", version=version, game=known).json() == {"queued": 1}


def test_console_games_are_not_estimated(client, monkeypatch):
    import predictions
    from test_data import BUILD, account

    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", secrets.token_hex())
    post = account(client, "owner")
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    version = post("pcs", BUILD).json()["version"]
    console = {"title": "Console Game", "platforms": "PS5, Xbox Series X|S"}
    game = post("admin/games/save", console).json()["game"]
    post("admin/games/save", {"title": "PC Game", "platforms": "Windows"})
    ask = {"version": version, "game": game}
    assert post("estimates", ask).status_code == 422
    assert post("estimates", {"version": version}).json() == {"queued": 1}
    saved = {**console, "platforms": "PC, PS5"}
    assert post(f"admin/games/save?gid={game}", saved).is_success
    assert post("estimates", ask).json() == {"queued": 1}
    assert predictions.on_pc({}) and predictions.on_pc(None)
