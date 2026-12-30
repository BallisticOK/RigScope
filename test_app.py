import secrets

import pytest
import sqlalchemy as s
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

import db
import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    engine = s.create_engine("sqlite:///" + str(tmp_path / "test.db"))
    for module in (main, db):
        monkeypatch.setattr(module, "engine", engine)
    monkeypatch.setenv("REGISTRATION", "open")
    command.upgrade(Config("alembic.ini"), "head")
    main.limit.reset()
    with TestClient(
        main.app, base_url="https://testserver", headers={"x-rigscope": "1"}
    ) as client:
        yield client
    engine.dispose()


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
    assert post("admin/import", batch).json()["added"] == 57
    assert post("admin/import", batch).json()["skipped"] == 57
    assert post(
        "auth/register", {"username": "third", "password": secrets.token_hex()}
    ).is_success
    assert len(load()["games"]) == 59 and not load()["results"]
    result["version"] = post("pcs", build).json()["version"]
    assert post("results", {**result, "game": second}).status_code == 404
    assert post("results", result).is_success
    assert post("auth/login", alice).is_success
    assert len(load()["results"]) == 1
    assert len(load()["games"]) == 60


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
            cpu="i7",
            gpu="RTX",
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
    reply = {"0": {"low": 30, "high": 50, "limit": "GPU"}, "1": None}

    expected_preset = "High"

    async def simulate(self, url, **opts):
        assert url == "https://example.invalid/v1/chat/completions"
        sent = json.loads(opts["json"]["messages"][1]["content"])
        assert sent == {
            "hardware": {
                "cpu": "i7",
                "gpu": "RTX",
                "memory": "16GB",
                "resolution": "1080p",
            },
            "preset": expected_preset,
            "games": {"0": "Game A", "1": "Game B"},
        }
        return predictions.httpx.Response(
            200,
            request=predictions.httpx.Request("POST", url),
            json={"choices": [{"message": {"content": json.dumps(reply)}}]},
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
    reply["0"]["high"] = 3
    assert asyncio.run(predictions.process_batch())
    assert all(
        r["state"] == "failed"
        for r in client.get(path).json()["items"]
        if r["preset"] == "Ultra"
    )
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
