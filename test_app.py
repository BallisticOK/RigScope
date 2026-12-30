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
