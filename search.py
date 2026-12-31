"""Search across everything the account may see: games, parts, PCs and FPS records."""

import re
from datetime import UTC
from typing import Annotated, Literal

import sqlalchemy as s
from fastapi import APIRouter, Query, Request

import community
from core import DB, User, is_admin, limit, reachable, visible_games
from db import benchmarks, estimates, games, pcs, results, users, versions

router = APIRouter()
SIZE = 25
KINDS = ("Game", "PC", "FPS", "CPU", "GPU", "Member")
MAKERS = {
    "Intel": r"\bintel\b|\bcore (?:i\d|ultra)|\barc\b",
    "AMD": r"\bamd\b|\bryzen\b|\bradeon\b|\brx ?\d",
    "NVIDIA": r"\bnvidia\b|\bgeforce\b|\b[rg]tx ?\d",
}
HEIGHTS = {"4k": 2160, "uhd": 2160, "qhd": 1440, "wqhd": 1440, "full hd": 1080}
Term = Annotated[str, Query(max_length=80)]
Speed = Annotated[float | None, Query(ge=0, le=2000)]
Year = Annotated[int | None, Query(ge=1970, le=2100)]


def words(text):
    return " ".join(re.findall(r"\w+", str(text or "").casefold()))


def contains(text, typed):
    text = words(text)
    return all(w in text for w in words(typed).split())


def height(resolution):
    text = resolution.casefold()
    if found := re.search(r"\d{3,5}\s*[x×]\s*(\d{3,4})|(\d{3,4})p", text):
        return int(found[1] or found[2])
    return next((v for k, v in HEIGHTS.items() if k in text), None)


def parts(spec):
    """Filterable attributes of a hardware configuration."""
    ram = re.search(r"(\d+)\s*GB", spec["memory"], re.IGNORECASE)
    return {
        "cpu": spec["cpu"],
        "gpu": spec["gpu"],
        "memory": int(ram[1]) if ram else None,
        "height": height(spec["resolution"]),
    }


def stamp(value):
    """Seconds since 1970 for the integer and datetime columns alike."""
    if hasattr(value, "timestamp"):
        value = (value if value.tzinfo else value.replace(tzinfo=UTC)).timestamp()
    return int(value or 0)


def setup(spec):
    return " · ".join(
        spec[k] for k in ("cpu", "gpu", "memory", "resolution") if spec[k]
    )


def list_games(c, u):
    for g in c.execute(games.select().where(visible_games(u))):
        d = g.details or {}
        year = re.search(r"\b(?:19|20)\d\d\b", d.get("released") or "")
        about = [d.get(k) for k in ("genre", "developer", "publisher")]
        yield {
            "kind": "Game",
            "title": g.title,
            "note": " · ".join(x for x in (g.category, *about[:2]) if x),
            "text": " ".join(x for x in (g.title, g.category, *about) if x),
            "id": g.id,
            "platform": d.get("platforms") or None,
            "year": int(year[0]) if year else None,
        }


def list_builds(c, u):
    """Newest version of each reachable PC, and FPS records on any version."""
    query = (
        s.select(versions, pcs.c.owner, users.c.username)
        .join(pcs, versions.c.pc == pcs.c.id)
        .join(users, pcs.c.owner == users.c.id)
        .where(reachable(u))
        .order_by(versions.c.id.desc())
    )
    builds, latest = {}, {}
    for v in c.execute(query):
        builds[v.id] = v.spec
        if v.pc in latest:
            continue
        latest[v.pc] = v.id
        yield {
            "kind": "PC",
            "title": v.spec["name"],
            "note": setup(v.spec)
            + ("" if v.owner == u else f" · shared by {v.username}"),
            "id": v.id,
            "created": stamp(v.created),
            **parts(v.spec),
        }
    records = s.select(results, games.c.title).join(games)
    for r in c.execute(records.where(results.c.version.in_(builds), visible_games(u))):
        spec = builds[r.version]
        yield {
            "kind": "FPS",
            "title": r.title,
            "note": f"{spec['name']} · {setup(spec)}",
            "text": f"{r.title} {spec['name']} {setup(spec)}",
            "id": r.version,
            "fps": [r.fps, r.fps],
            "preset": r.preset,
            "evidence": "Logged result",
            "created": stamp(r.created),
            **parts(spec),
        }
    guesses = s.select(estimates, games.c.title).join(games)
    for r in c.execute(
        guesses.where(
            estimates.c.version.in_(latest.values()),
            estimates.c.state == "ready",
            visible_games(u),
        )
    ):
        spec = builds[r.version]
        yield {
            "kind": "FPS",
            "title": r.title,
            "note": f"{spec['name']} · {setup(spec)}",
            "text": f"{r.title} {spec['name']} {setup(spec)}",
            "id": r.version,
            "fps": [r.prediction["low"], r.prediction["high"]],
            "preset": r.preset,
            "evidence": "AI estimate",
            "created": stamp(r.updated),
            **parts(spec),
        }


def list_reviewed(c, u):
    query = s.select(benchmarks, games.c.title).join(games)
    for r in c.execute(
        query.where(benchmarks.c.active_key.is_not(None), visible_games(u))
    ):
        d = r.details
        sound = r.trust == "Verified"
        yield {
            "kind": "FPS",
            "title": r.title,
            "note": setup(d),
            "text": f"{r.title} {setup(d)}",
            "source": d.get("source"),
            "fps": [d["fps"], d["fps"]],
            "preset": d["preset"],
            "evidence": "Reviewed test" if sound else "Needs rechecking",
            "created": stamp(r.created),
            **parts(d),
        }


def list_parts():
    for kind in ("cpu", "gpu"):
        for name in community.hardware()[kind]:
            yield {"kind": kind.upper(), "title": name, "note": "", kind: name}


def list_members(c):
    for m in c.execute(s.select(users.c.id, users.c.username, users.c.suspended)):
        yield {
            "kind": "Member",
            "title": m.username,
            "note": "Suspended" if m.suspended else "",
            "id": m.id,
        }


@router.get("/api/search")
@limit.limit("120/minute")
def everything(
    request: Request,
    c: DB,
    u: User,
    q: Term = "",
    kind: Literal[KINDS] | None = None,
    maker: Literal[tuple(MAKERS)] | None = None,
    cpu: Term = "",
    gpu: Term = "",
    memory: Annotated[int | None, Query(ge=1, le=4096)] = None,
    height: Annotated[int | None, Query(ge=1, le=9999)] = None,
    preset: Term = "",
    platform: Term = "",
    evidence: Term = "",
    low: Speed = None,
    high: Speed = None,
    since: Year = None,
    until: Year = None,
    sort: Literal["relevance", "name", "fastest", "slowest", "newest"] = "relevance",
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
):
    """A filter also hides every kind of item that has no such attribute."""
    items = [*list_games(c, u), *list_builds(c, u), *list_reviewed(c, u), *list_parts()]
    if is_admin(c, u):
        items += list_members(c)
    tests = [
        (q, lambda x: contains(x.get("text") or x["title"] + " " + x["note"], q)),
        (kind, lambda x: x["kind"] == kind),
        (
            maker,
            lambda x: re.search(
                MAKERS[maker], f"{x.get('cpu')} {x.get('gpu')}", re.IGNORECASE
            ),
        ),
        (cpu, lambda x: x.get("cpu") and contains(x["cpu"], cpu)),
        (gpu, lambda x: x.get("gpu") and contains(x["gpu"], gpu)),
        (memory, lambda x: (x.get("memory") or 0) >= memory),
        (height, lambda x: x.get("height") == height),
        (preset, lambda x: words(x.get("preset")) == words(preset)),
        (platform, lambda x: x.get("platform") and contains(x["platform"], platform)),
        (evidence, lambda x: x.get("evidence") == evidence),
        # A range counts when any part of it falls inside the limits.
        (low is not None, lambda x: "fps" in x and x["fps"][1] >= low),
        (high is not None, lambda x: "fps" in x and x["fps"][0] <= high),
        (since, lambda x: (x.get("year") or 0) >= since),
        (until, lambda x: x.get("year") and x["year"] <= until),
    ]
    active = [test for wanted, test in tests if wanted]
    if not active:
        return {"items": [], "total": 0, "pages": 0}
    found = [x for x in items if all(test(x) for test in active)]
    typed = words(q)

    def middle(x):
        return sum(x["fps"]) / 2 if "fps" in x else None

    keys = {
        "relevance": lambda x: (
            words(x["title"]) != typed,
            not words(x["title"]).startswith(typed),
            KINDS.index(x["kind"]),
            x["title"].casefold(),
        ),
        "name": lambda x: x["title"].casefold(),
        "fastest": lambda x: (middle(x) is None, -(middle(x) or 0)),
        "slowest": lambda x: (middle(x) is None, middle(x) or 0),
        "newest": lambda x: -x.get("created", 0),
    }
    found.sort(key=keys[sort])
    shown = ("kind", "title", "note", "id", "source", "fps", "preset", "evidence")
    return {
        "items": [
            {k: x[k] for k in shown if x.get(k) is not None}
            for x in found[(page - 1) * SIZE : page * SIZE]
        ],
        "total": len(found),
        "pages": -(-len(found) // SIZE),
    }
