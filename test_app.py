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
