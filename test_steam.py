import secrets
import time
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import httpx
import pyotp
import pytest

import db
import main
import steam
from test_data import account

HOME = "https://testserver"
ME, OTHER = "76561190000000001", "76561190000000002"
GAMES = [
    {"appid": 252490, "name": "Rust", "playtime_forever": 6000, "playtime_2weeks": 90},
    {"appid": 570, "name": "Dota 2", "playtime_forever": 30, "rtime_last_played": 9},
    {"appid": 999, "name": "  "},
    {"name": "No number"},
]


@pytest.fixture
def valve(client, monkeypatch):
    """Stands in for Steam's servers."""
    monkeypatch.setenv("PUBLIC_URL", HOME)
    monkeypatch.setenv("STEAM_API_KEY", "test-key")
    state = {"valid": True, "library": {"game_count": 2, "games": GAMES}, "checks": []}

    def post(self, url, data):
        assert url == steam.LOGIN
        assert data["openid.mode"] == "check_authentication"
        state["checks"].append(data)
        text = f"ns:{steam.NS}\nis_valid:{str(state['valid']).lower()}\n"
        return httpx.Response(200, text=text)

    def get(self, url, params, headers):
        assert headers == {"x-webapi-key": "test-key"} and "key" not in params
        players = {"players": [{"personaname": "Gordon"}]}
        body = state["library"] if url == steam.LIBRARY else players
        request = httpx.Request("GET", url)
        return httpx.Response(200, json={"response": body}, request=request)

    # The test client is an httpx client too, so only replace what steam.py opens.
    class Fake:
        def __init__(self, **options):
            assert options["follow_redirects"] is False

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    Fake.post, Fake.get = post, get
    monkeypatch.setattr(steam.httpx, "Client", Fake)
    return state


def visit(client, url, who=ME, **changes):
    """Come back from Steam's page and report where the site sends the browser."""
    sent = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert url.startswith(steam.LOGIN) and sent["openid.realm"] == HOME
    identity = f"https://steamcommunity.com/openid/id/{who}"
    answer = {
        "openid.ns": steam.NS,
        "openid.mode": "id_res",
        "openid.op_endpoint": steam.LOGIN,
        "openid.claimed_id": identity,
        "openid.identity": identity,
        "openid.return_to": sent["openid.return_to"],
        "openid.response_nonce": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") + "x",
        "openid.assoc_handle": "1",
        "openid.signed": ",".join(sorted(steam.SIGNED)),
        "openid.sig": "x",
        "state": sent["openid.return_to"].split("state=")[1],
    }
    r = client.get("/api/steam/return", params=answer | changes, follow_redirects=False)
    assert r.status_code == 303
    return r.headers["location"].removeprefix("/?steam=")


def login(client):
    main.limit.reset()
    return client.post("/api/steam/login", json={}).json()["url"]


def test_connect_import_and_review(client, valve):
    account(client, "admin")
    admin = dict(client.cookies)
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    password = secrets.token_hex()
    client.cookies.clear()

    def post(path, **body):
        main.limit.reset()
        return client.post("/api/" + path, json=body)

    def me():
        return client.get("/api/steam").json()

    assert post("auth/register", username="member", password=password).is_success
    assert post("steam/link", current=secrets.token_hex()).status_code == 403
    url = post("steam/link", current=password).json()["url"]
    assert visit(client, url) == "connected"
    mine = me()
    assert (mine["name"], mine["total"], mine["waiting"]) == ("Gordon", 2, 2)
    assert mine["minutes"] == 6030 and not mine["owned"] and not mine["stale"]
    assert [x["title"] for x in mine["others"]] == ["Rust", "Dota 2"]
    assert len(client.get("/api/export.json").json()["steam"]) == 2
    assert client.get("/api/admin/steam").status_code == 403
    member = dict(client.cookies)

    client.cookies.clear()
    client.cookies.update(admin)
    assert not me()["total"]
    queue = client.get("/api/admin/steam").json()
    assert queue["items"] == [
        {"app": 570, "title": "Dota 2", "owners": 1},
        {"app": 252490, "title": "Rust", "owners": 1},
    ]
    assert client.get("/api/admin/steam?q=rus").json()["total"] == 1
    # A title that is already global is linked instead of published twice.
    old = post("admin/games", title="Rust").json()
    done = {"done": 1, "skipped": 0}
    assert post("admin/steam/approve", apps=[252490]).json() == done
    assert post("admin/steam/decline", apps=[570]).json() == done
    assert client.get("/api/admin/steam").json()["total"] == 0
    assert client.get("/api/admin/steam?state=declined").json()["total"] == 1
    assert post("admin/steam/approve", apps=[570]).json() == done
    games = client.get("/api/dashboard").json()["games"]
    assert {(g["title"], g["store_id"]) for g in games} == {
        ("Rust", "steam:252490"),
        ("Dota 2", "steam:570"),
    }
    with db.engine.begin() as c:
        assert {r.kind for r in c.execute(db.runs.select())} == {"metadata"}

    client.cookies.clear()
    client.cookies.update(member)
    owned = me()["owned"]
    assert owned[str(old)] == {"minutes": 6000, "recent": 90, "played": 0}
    assert len(owned) == 2 and not me()["others"]
    # A hidden library explains itself and keeps what was imported before.
    valve["library"] = {}
    assert "Game details" in post("steam/refresh").json()["detail"]
    assert me()["total"] == 2
    assert post("steam/disconnect").is_success
    assert not me()["linked"] and not me()["total"]


def test_steam_only_account(client, valve):
    url = login(client)
    assert client.get("/api/dashboard").status_code == 401
    assert visit(client, url) == "new"
    assert client.get("/api/dashboard").status_code == 401
    assert client.post("/api/steam/create", json={}).is_success
    assert client.post("/api/steam/create", json={}).status_code == 403
    data = client.get("/api/dashboard").json()
    assert data["password"] is False
    assert client.get("/api/steam").json()["stale"]
    assert client.post("/api/steam/refresh", json={}).json() == {"games": 2}
    assert client.get("/api/dashboard").json()["display"] == "Gordon"
    # Nobody can use the empty password, and Steam cannot be removed without one.
    new = secrets.token_hex()
    sign_in = {"username": data["username"], "password": new}
    assert client.post("/api/steam/disconnect", json={}).status_code == 409
    assert client.post("/api/auth/login", json=sign_in).status_code == 401
    with db.engine.begin() as c:
        kept = c.scalar(db.sessions.select().with_only_columns(db.sessions.c.expires))
        c.execute(db.sessions.update().values(expires=kept - 3600))
    first = "/api/account/password/first"
    assert client.post(first, json={"password": new}).status_code == 403
    client.cookies.clear()
    assert visit(client, login(client)) == "welcome"
    assert client.post(first, json={"password": new}).is_success
    assert client.post(first, json={"password": new}).status_code == 409
    assert client.post("/api/auth/login", json=sign_in).is_success


def test_forged_and_reused_answers(client, valve):
    for changes in (
        {"openid.claimed_id": "https://evil.example/openid/id/" + ME},
        {"openid.identity": "https://steamcommunity.com/openid/id/" + OTHER},
        {"openid.op_endpoint": "https://evil.example/"},
        {"openid.return_to": "https://evil.example/"},
        {"openid.signed": "claimed_id"},
        {"openid.mode": "cancel"},
        {"openid.response_nonce": "2020-01-01T00:00:00Zx"},
        {"openid.sig": ["a", "b"]},
    ):
        assert visit(client, login(client), **changes) == "failed", changes
    assert not valve["checks"]
    valve["valid"] = False
    assert visit(client, login(client)) == "failed"
    assert valve["checks"]
    valve["valid"] = True
    url = login(client)
    assert visit(client, url, state="other") == "expired"
    url = login(client)
    kept = dict(client.cookies)
    assert visit(client, url) == "new"
    client.cookies.update(kept)
    assert visit(client, url) == "expired"
    # Another browser cannot finish somebody else's attempt.
    url = login(client)
    client.cookies.clear()
    assert visit(client, url) == "expired"
    with db.engine.begin() as c:
        assert not c.execute(db.users.select()).all()


def test_linking_rules_and_second_factor(client, valve, monkeypatch):
    from cryptography.fernet import Fernet

    monkeypatch.setenv("MFA_KEY", Fernet.generate_key().decode())

    def post(path, **body):
        main.limit.reset()
        return client.post("/api/" + path, json=body)

    password = secrets.token_hex()
    post("auth/register", username="first", password=password)
    url = post("steam/link", current=password).json()["url"]
    owner = dict(client.cookies)
    # Signing out cancels a link that was still under way.
    post("logout")
    client.cookies.update(owner)
    assert visit(client, url) == "expired"
    client.cookies.clear()
    post("auth/login", username="first", password=password)
    url = post("steam/link", current=password).json()["url"]
    assert visit(client, url) == "connected"
    setup = post("account/mfa/start", current=password).json()
    code = pyotp.TOTP(setup["secret"]).now()
    codes = post("account/mfa/confirm", ticket=setup["ticket"], factor=code).json()

    client.cookies.clear()
    post("auth/register", username="second", password=password)
    url = post("steam/link", current=password).json()["url"]
    assert visit(client, url) == "taken"

    client.cookies.clear()
    assert visit(client, login(client)) == "factor"
    assert client.get("/api/dashboard").status_code == 401
    assert post("steam/create").status_code == 403
    assert post("steam/factor", factor="000000").status_code == 403
    assert post("steam/factor", factor=codes["backups"][0]).is_success
    assert client.get("/api/dashboard").json()["username"] == "first"

    client.cookies.clear()
    with db.engine.begin() as c:
        c.execute(db.users.update().values(suspended=True))
    assert visit(client, login(client)) == "suspended"
    monkeypatch.setenv("REGISTRATION", "closed")
    assert visit(client, login(client), who=OTHER) == "closed"
    monkeypatch.delenv("PUBLIC_URL")
    assert post("steam/login").status_code == 503
    assert client.get("/api/steam/options").json() == {"signIn": False, "games": True}
    with db.engine.begin() as c:
        rows = c.execute(db.steam_logins.select()).all()
        assert all(r.expires <= time.time() + 600 for r in rows)
