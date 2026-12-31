import asyncio
import secrets
from types import SimpleNamespace

import httpx
import pytest
import sqlalchemy as s

import db
import evidence
import fetch
import importer
import predictions
import research

PAGE = """<html><head><title>Sample Game tested</title>
<script type="application/ld+json">{"datePublished": "2026-10-01"}</script></head><body>
<p>We test Sample Game on a Ryzen 7 7800X3D with 32GB DDR5-6000. All results are native
1440p Ultra. Ray tracing and frame generation are off.</p>
<table><tr><th>GPU</th><th>Avg FPS</th><th>1% low</th></tr>
<tr><td>GeForce RTX 4070</td><td>91</td><td>74</td></tr>
<tr><td>GeForce RTX 4070 Ti</td><td>112.5</td><td>90</td></tr></table>
<script>ignore("RTX 9999 500 FPS")</script></body></html>"""
ITEM = {
    "quote": "| GeForce RTX 4070 | 91 | 74",
    "fps": 91,
    "low1": 74,
    "low01": None,
    "cpu": "AMD Ryzen 7 7800X3D",
    "gpu": "NVIDIA GeForce RTX 4070",
    "memory": "32GB DDR5-6000",
    "resolution": "2560x1440",
    "preset": "Ultra",
    "native": True,
    "version": None,
    "driver": None,
    "scene": "Built-in run",
}
URL = "https://reviews.example/sample"


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.1.2.3",
        "172.18.0.2",
        "192.168.0.1",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "fd00::1",
        "fe80::1",
        "::ffff:10.0.0.1",
        "64:ff9b::a00:1",
        "2002:a00:1::",
    ],
)
def test_private_addresses_are_blocked(address):
    assert not fetch.public(address)


def test_fetch_checks_every_hop(monkeypatch):
    names = {
        "good.example": ["93.184.216.34"],
        "mixed.example": ["93.184.216.34", "10.0.0.5"],
        "db": ["172.18.0.2"],
    }
    seen = []

    async def lookup(host, port):
        if host not in names:
            raise OSError
        return names[host]

    async def body():
        for _ in range(50):
            yield b"x" * 100

    def respond(request):
        seen.append((request.url.host, request.headers["host"]))
        path = request.url.path
        if path == "/jump":
            return httpx.Response(302, headers={"location": "http://db/secret"})
        if path == "/loop":
            return httpx.Response(302, headers={"location": "/loop"})
        if path == "/file":
            return httpx.Response(200, headers={"content-type": "application/zip"})
        return httpx.Response(
            200, headers={"content-type": "text/html"}, content=body()
        )

    original = httpx.AsyncClient

    def client(**options):
        return original(transport=httpx.MockTransport(respond), **options)

    monkeypatch.setattr(fetch, "lookup", lookup)
    monkeypatch.setattr(fetch.httpx, "AsyncClient", client)

    def get(url, **options):
        return asyncio.run(fetch.get(url, **options))

    assert len(get("https://good.example/")[1]) == 5000
    # The connection goes to the checked address while keeping the original name.
    assert seen == [("93.184.216.34", "good.example")]
    for url in (
        "https://mixed.example/",
        "http://db/",
        "https://good.example/jump",
        "https://good.example/loop",
        "https://good.example/file",
        "https://good.example:8443/",
        "https://me:secret@good.example/",
        "ftp://good.example/",
        "file:///etc/passwd",
        "https://missing.example/",
    ):
        with pytest.raises(fetch.Blocked):
            get(url)
    with pytest.raises(fetch.Blocked):
        get("https://good.example/", limit=100)
    assert not any(host == "172.18.0.2" for host, _ in seen)


def check(**changes):
    reader = fetch.read(PAGE)
    return research.check(
        {**ITEM, **changes},
        reader.text,
        "Sample Game",
        URL,
        research.published(reader),
        [],
    )


def test_supported_result_is_kept():
    details, score, reasons = check()
    assert details["fps"] == 91 and details["low1"] == 74
    assert details["published"] == "2026-10-01"
    assert "9999" not in fetch.read(PAGE).text
    assert 60 <= score < 100 and any("RAM" in r for r in reasons)
    ti = check(gpu="RTX 4070 Ti", quote="GeForce RTX 4070 Ti | 112.5 | 90", fps=112.5)
    assert ti[0]["fps"] == 112.5 and ti[0]["low1"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"quote": "GeForce RTX 4070 | 95 | 74", "fps": 95},
        {"fps": 9},
        {"fps": 74.5},
        {"gpu": "RTX 4070 Ti"},
        {"gpu": "RTX 4080"},
        {"cpu": "Ryzen 7 7800X"},
        {"cpu": "Core i9-14900K"},
        {"resolution": "3840x2160"},
        {"resolution": "any"},
        {"quote": None},
    ],
)
def test_unsupported_results_are_dropped(change):
    assert check(**change) is None


def test_unstated_conditions_lower_the_score():
    full = check()[1]
    assert check(native=None)[1] == full - 20
    assert check(preset="Epic")[0]["preset"] is None


def test_steam_import(monkeypatch):
    async def page(url, **options):
        assert url.startswith("https://store.steampowered.com/api/appdetails?appids=7&")
        data = {
            "name": "Sample &amp; Co",
            "developers": ["Dev"],
            "publishers": ["Pub"],
            "short_description": "<b>Fun</b><script>bad()</script>",
            "header_image": "https://evil.example/a.jpg",
            "release_date": {"date": "9 Dec, 2020"},
            "pc_requirements": {"minimum": "<ul><li>GPU: GTX 1060</li></ul>"},
            "platforms": {"windows": True, "linux": False},
        }
        return url, research.json.dumps({"7": {"success": True, "data": data}}), ""

    monkeypatch.setattr(fetch, "page", page)
    found = asyncio.run(importer.preview("https://store.steampowered.com/app/7/x/"))
    assert found["title"] == "Sample & Co" and found["released"] == "2020-12-09"
    assert found["description"] == "Fun" and found["image"] == ""
    assert found["platforms"] == "Windows" and found["store_id"] == "steam:7"
    assert set(found["missing"]) == {"genre", "image"}


@pytest.fixture
def admin(client):
    def post(path, **body):
        return client.post("/api/" + path, json=body)

    password = secrets.token_hex()
    assert post("auth/register", username="curator", password=password).is_success
    with db.engine.begin() as c:
        c.execute(db.users.update().values(admin=True))
    game = post("admin/games/save", title="Sample Game").json()["game"]
    return SimpleNamespace(client=client, post=post, game=game)


def offline(monkeypatch, reply=(ITEM,), page=PAGE):
    async def get(url, **options):
        if isinstance(page, Exception):
            raise page
        return url, page, "text/html"

    async def chat(system, user, model=None, seconds=45):
        assert "untrusted" in system
        return list(reply)

    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", secrets.token_hex())
    monkeypatch.setattr(fetch, "page", get)
    monkeypatch.setattr(predictions, "chat", chat)


def test_page_to_reviewed_benchmark(admin, monkeypatch):
    invented = {**ITEM, "quote": "GeForce RTX 4070 | 300 | 250", "fps": 300}
    offline(monkeypatch, [ITEM, ITEM, invented])
    path = "admin/research/runs"
    first = admin.post(path, game=admin.game, url=URL).json()
    assert first["queued"]
    assert not admin.post(path, game=admin.game, url=URL).json()["queued"]
    assert asyncio.run(research.work())
    assert not asyncio.run(research.work())
    view = admin.client.get("/api/admin/research").json()
    assert view["runs"][0]["progress"] == "1 new results kept from 3 proposed"
    (finding,) = view["findings"]

    def feed(gpu, cpu="Ryzen 7 7800X3D"):
        version = admin.post(
            "pcs",
            name="PC",
            status="Current",
            cpu=cpu,
            gpu=gpu,
            memory="32GB DDR5-6000",
            storage="SSD",
            motherboard="board",
            resolution="2560x1440",
        ).json()["version"]
        return admin.client.get(f"/api/estimates/{version}").json()

    # A finding is invisible to forecasts until someone approves it.
    assert not feed("RTX 4070")["matches"]
    body = {**finding["details"], "game": admin.game, "native": "confirmed"}
    approve = f"admin/findings/{finding['id']}/approve"
    assert admin.post(approve, **{**body, "low1": 200}).status_code == 422
    assert admin.post(approve, **body).is_success
    assert admin.post(approve, **body).status_code == 409
    match = feed("RTX 4070")["matches"][0]
    assert match["low1"] == 74 and match["trust"] == "Verified"
    near = feed("RTX 4070", "Core i5-12400F")
    assert not near["matches"]
    assert near["comparable"][0]["differences"] == ["CPU: AMD Ryzen 7 7800X3D"]
    assert not feed("RTX 3060", "Core i5-12400F")["comparable"]
    # The same result copied to another site is not a second source.
    admin.post(path, game=admin.game, url="https://copy.example/")
    assert asyncio.run(research.work())
    assert not admin.client.get("/api/admin/research").json()["findings"]


def test_recheck_and_retry(admin, monkeypatch):
    offline(monkeypatch)
    admin.post("admin/research/runs", game=admin.game, url=URL)
    asyncio.run(research.work())
    finding = admin.client.get("/api/admin/research").json()["findings"][0]
    body = {**finding["details"], "game": admin.game, "native": "confirmed"}
    assert admin.post(f"admin/findings/{finding['id']}/approve", **body).is_success

    def run():
        with db.engine.begin() as c:
            return c.execute(db.runs.select().order_by(db.runs.c.id.desc())).first()

    def queue():
        with db.engine.begin() as c:
            research.enqueue(c, admin.game, "recheck", URL, benchmark=1)

    queue()
    offline(monkeypatch, page=PAGE.replace("91", "85"))
    asyncio.run(research.work())
    assert "not found" in run().progress
    assert admin.client.get("/api/dashboard").json()["benchmarks"][0]["trust"] == (
        "Questionable"
    )
    assert admin.post("admin/benchmarks/1/trust", trust="Verified").is_success
    queue()
    offline(monkeypatch, page=httpx.ConnectError("down"))
    for attempt in (1, 2, 3):
        assert asyncio.run(research.work())
        assert run().state == ("failed" if attempt == 3 else "queued")
        assert not asyncio.run(research.work())
        with db.engine.begin() as c:
            c.execute(db.runs.update().values(due=0))
    assert admin.post(f"admin/research/runs/{run().id}/cancel").status_code == 409
    assert admin.post(f"admin/research/runs/{run().id}/retry").is_success
    assert admin.post(f"admin/research/runs/{run().id}/cancel").is_success
    assert not asyncio.run(research.work())


def test_schedule_and_search(admin, monkeypatch):
    offline(monkeypatch)
    options = {**research.DEFAULTS, "pages": 2, "exclude": ["bad.example"]}
    path = "admin/research/settings"
    assert research.schedule() == 0
    assert admin.post(path, **{**options, "days": 0}).status_code == 422
    assert admin.post(path, **{**options, "enabled": True}).is_success
    # Without a search provider there is nothing to look for.
    assert research.schedule() == 0
    monkeypatch.setenv("SEARCH_PROVIDER", "searxng")
    monkeypatch.setenv("SEARCH_URL", "http://search:8080")
    with db.engine.begin() as c:
        c.execute(db.settings.delete().where(db.settings.c.name == "scheduled"))
    assert research.schedule() == 1
    assert research.schedule() == 0

    async def search(query):
        assert "Sample Game" in query
        return [f"https://{h}.example/a" for h in ("bad", "one", "two", "three")]

    monkeypatch.setattr(research, "search", search)
    asyncio.run(research.work())
    with db.engine.begin() as c:
        pages = c.scalars(
            s.select(db.runs.c.target).where(db.runs.c.kind == "page")
        ).all()
    assert pages == ["https://one.example/a", "https://two.example/a"]


def test_automatic_approval_needs_a_complete_result(admin, monkeypatch):
    complete = {**ITEM, "version": "1.2"}
    offline(monkeypatch, [complete, {**complete, "fps": 112.5, "native": None}])
    options = {**research.DEFAULTS, "auto": True}
    assert admin.post("admin/research/settings", **options).is_success
    admin.post("admin/research/runs", game=admin.game, url=URL)
    asyncio.run(research.work())
    published = admin.client.get("/api/dashboard").json()["benchmarks"]
    assert len(published) == (check(version="1.2")[1] >= research.AUTO_SCORE)


def test_edit_merge_and_permissions(admin):
    client, post = admin.client, admin.post
    edit = f"admin/games/save?gid={admin.game}"
    body = {"title": "Sample Game", "developer": "By hand"}
    assert post(edit, **body).is_success
    assert post("admin/games/save", title="sample  game").status_code == 409
    assert post(edit, **body, image="https://evil.example/x.png").status_code == 422
    with db.engine.begin() as c:
        row = c.execute(db.games.select()).one()
        moved = evidence.update_details(
            c, row, {"developer": "Store", "genre": "RPG"}, "store"
        )
    # A refresh fills gaps and leaves corrections alone.
    assert moved == {"genre": [None, "RPG"]}
    other = post("admin/games/save", title="Duplicate").json()["game"]
    version = post(
        "pcs",
        name="PC",
        status="Current",
        cpu="i7-6700",
        gpu="RTX 2060",
        memory="16GB",
        storage="SSD",
        motherboard="board",
        resolution="1080p",
    ).json()["version"]
    result = {"version": version, "fps": 50, "preset": "Low", "source": "me"}
    assert post("results", **result, game=other, kind="Estimate").is_success
    assert post(f"admin/games/{other}/merge", into=other).status_code == 404
    assert post(f"admin/games/{other}/merge", into=admin.game).is_success
    data = client.get("/api/dashboard").json()
    assert [r["game"] for r in data["results"]] == [admin.game]
    assert client.get("/api/admin/system").json()["schema"]
    assert post("research", game=admin.game, version=version).status_code == 503

    assert post(
        "auth/register", username="member", password=secrets.token_hex()
    ).is_success
    for path in ("admin/research", "admin/system"):
        assert client.get("/api/" + path).status_code == 403
    for path, content in {
        edit: body,
        "admin/games/preview": {"url": "https://example.com"},
        f"admin/games/{admin.game}/merge": {"into": 1},
        "admin/research/runs": {"game": admin.game, "url": URL},
        "admin/research/settings": research.DEFAULTS,
        "admin/research/runs/1/cancel": {},
        "admin/findings/1/reject": {},
        "admin/benchmarks/1/trust": {"trust": "Verified"},
    }.items():
        assert post(path, **content).status_code == 403, path
    assert post("research", game=admin.game, version=version).status_code == 404
    assert client.get("/api/research").json()["runs"] == []
