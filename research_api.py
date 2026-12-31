"""Research, evidence review and game metadata endpoints."""

import os
import time
from typing import Annotated, Literal

import httpx
import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl, StringConstraints

import evidence
import fetch
import importer
import predictions
import research
from core import DB, Admin, Text, User, limit, log_action, owned
from db import (
    benchmarks,
    changes,
    estimates,
    findings,
    games,
    results,
    runs,
    users,
)

router = APIRouter()
Domain = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, pattern=r"^[a-z0-9.-]+\.[a-z]{2,}$"
    ),
]


class Options(BaseModel):
    enabled: bool
    days: int = Field(ge=1, le=90)
    pages: int = Field(ge=1, le=20)
    daily: int = Field(ge=1, le=500)
    concurrent: int = Field(ge=1, le=4)
    prefer: list[Domain] = Field(max_length=100)
    exclude: list[Domain] = Field(max_length=100)
    auto: bool


def rows(c, query):
    return [dict(r) for r in c.execute(query).mappings()]


@router.get("/api/admin/research")
def overview(c: DB, u: Admin):
    beat = research.load(c, "heartbeat") or 0
    count = s.select(s.func.count())
    return {
        "options": research.load(c),
        "status": {
            "worker": time.time() - beat < 180,
            "heartbeat": beat,
            "scheduled": research.load(c, "scheduled"),
            "reader": predictions.enabled(),
            "search": research.search_enabled(),
            "queued": c.scalar(count.where(runs.c.state == "queued")),
            "estimates": c.scalar(count.where(estimates.c.state == "queued")),
        },
        "runs": rows(
            c,
            s.select(runs, games.c.title)
            .join(games, runs.c.game == games.c.id)
            .order_by(runs.c.id.desc())
            .limit(60),
        ),
        "findings": rows(
            c,
            findings.select()
            .where(findings.c.state == "pending")
            .order_by(findings.c.score.desc(), findings.c.id)
            .limit(100),
        ),
        "changes": rows(c, changes.select().order_by(changes.c.id.desc()).limit(40)),
    }


@router.post("/api/admin/research/settings")
def configure(data: Options, c: DB, u: Admin):
    research.store(c, "research", data.model_dump())
    if data.auto:
        research.store(c, "auto_owner", u)
    log_action(c, u, "research.settings", 0)
    return {"ok": True}


class Page(BaseModel):
    game: int
    url: HttpUrl


@router.post("/api/admin/research/runs")
def queue_page(data: Page, c: DB, u: Admin):
    if data.url.username or data.url.password:
        raise HTTPException(422, "Remove credentials from the address")
    if not c.scalar(
        s.select(games.c.id).where(games.c.id == data.game, games.c.status == "global")
    ):
        raise HTTPException(404, "Choose a global game")
    if not predictions.enabled():
        raise HTTPException(503, "Reading pages needs a configured AI provider")
    rid, new = research.enqueue(c, data.game, "page", str(data.url), u)
    if new:
        log_action(c, u, "research.queue", rid)
    return {"run": rid, "queued": new}


@router.post("/api/admin/research/runs/{rid}/{action}")
def control(rid: int, action: Literal["cancel", "retry"], c: DB, u: Admin):
    allowed = ["queued", "running"] if action == "cancel" else ["failed", "cancelled"]
    t = int(time.time())
    values = (
        {"state": "cancelled", "progress": "Cancelled"}
        if action == "cancel"
        else {"state": "queued", "attempts": 0, "due": t, "progress": ""}
    )
    changed = c.execute(
        runs.update()
        .where(runs.c.id == rid, runs.c.state.in_(allowed))
        .values(updated=t, **values)
    )
    if not changed.rowcount:
        raise HTTPException(409, "This job has already moved on")
    log_action(c, u, "research." + action, rid)
    return {"ok": True}


@router.post("/api/admin/findings/{fid}/approve")
def approve(fid: int, data: evidence.Reference, c: DB, u: Admin):
    row = c.execute(findings.select().where(findings.c.id == fid)).first()
    if not row or row.game != data.game:
        raise HTTPException(404, "Finding unavailable")
    evidence.settle(c, u, fid, "approved")
    evidence.publish(c, u, data, row.submitter)
    return {"ok": True}


@router.post("/api/admin/findings/{fid}/reject")
def reject(fid: int, c: DB, u: Admin):
    evidence.settle(c, u, fid, "rejected")
    log_action(c, u, "finding.reject", fid)
    return {"ok": True}


class Trust(BaseModel):
    trust: Literal["Verified", "Questionable"]


@router.post("/api/admin/benchmarks/{bid}/trust")
def set_trust(bid: int, data: Trust, c: DB, u: Admin):
    old = c.scalar(
        s.select(benchmarks.c.trust).where(
            benchmarks.c.id == bid, benchmarks.c.active_key.is_not(None)
        )
    )
    if not old:
        raise HTTPException(404, "Active source unavailable")
    c.execute(benchmarks.update().where(benchmarks.c.id == bid).values(**vars(data)))
    evidence.log_change(c, "benchmark", bid, {"trust": [old, data.trust]}, "admin")
    log_action(c, u, "benchmark.trust", bid)
    return {"ok": True}


class Ask(BaseModel):
    game: int
    version: int


@router.post("/api/research")
@limit.limit("10/hour")
def ask(request: Request, data: Ask, c: DB, u: User):
    spec = owned(data.version, u, c, edit=True)
    evidence.validate_spec(spec)
    title = c.scalar(
        s.select(games.c.title).where(
            games.c.id == data.game, games.c.status == "global"
        )
    )
    if not title:
        raise HTTPException(404, "Research covers games in the global library")
    if not (research.search_enabled() and predictions.enabled()):
        raise HTTPException(503, "Benchmark search is not configured on this server")
    query = f"{title} {spec['gpu']} {spec['cpu']} {spec['resolution']} benchmark FPS"
    rid, new = research.enqueue(c, data.game, "search", query, u)
    return {"run": rid, "queued": new}


@router.get("/api/research")
def mine(c: DB, u: User):
    visible = (
        s.select(
            runs.c.id, runs.c.state, runs.c.progress, runs.c.updated, games.c.title
        )
        .join(games, runs.c.game == games.c.id)
        .where(runs.c.requester == u)
        .order_by(runs.c.id.desc())
        .limit(20)
    )
    return {
        "available": research.search_enabled() and predictions.enabled(),
        "runs": rows(c, visible),
    }


class Address(BaseModel):
    url: HttpUrl


@router.post("/api/admin/games/preview")
@limit.limit("20/minute")
async def preview(request: Request, data: Address, u: Admin):
    try:
        return await importer.preview(str(data.url))
    except fetch.Blocked as e:
        raise HTTPException(422, str(e)) from None
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError):
        raise HTTPException(
            502, "The page could not be read. Enter the details by hand."
        ) from None


Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class Details(BaseModel):
    title: Text
    url: str = Field(default="", max_length=2048, pattern=r"^(https://[^\s@]+)?$")
    category: Short = ""
    store: Short = ""
    store_id: str | None = Field(default=None, pattern=r"^[a-z]+:[\w-]{1,80}$")
    developer: Short = ""
    publisher: Short = ""
    released: str = Field(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    description: str = Field(default="", max_length=1000)
    image: str = Field(default="", max_length=1000)
    genre: Short = ""
    platforms: Short = ""
    requirements: dict[
        Literal["minimum", "recommended"], Annotated[str, Field(max_length=1500)]
    ] = {}


def global_key(title):
    return " ".join(title.casefold().split())


@router.post("/api/admin/games/save")
def save_game(data: Details, c: DB, u: Admin, gid: int | None = None):
    """Create a published game from reviewed details, or correct an existing one."""
    if data.image and not data.image.startswith(
        tuple(f"https://{h}/" for h in importer.IMAGES)
    ):
        raise HTTPException(422, "Artwork must come from a supported store")
    main = {"title": data.title, "url": data.url, "category": data.category}
    main["global_key"] = global_key(data.title)
    row = None
    if gid is not None:
        row = c.execute(
            games.select().where(games.c.id == gid, games.c.status == "global")
        ).first()
        if not row:
            raise HTTPException(404, "Choose a global game")
    try:
        with c.begin_nested():
            if row:
                c.execute(games.update().where(games.c.id == gid).values(**main))
            else:
                if data.store_id and c.scalar(
                    s.select(games.c.id).where(
                        games.c.store_id == data.store_id, games.c.status == "global"
                    )
                ):
                    raise HTTPException(409, "This store entry is already published")
                gid = c.execute(
                    games.insert().values(owner=u, status="global", details={}, **main)
                ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(409, "Another game already uses that title") from None
    fresh = c.execute(games.select().where(games.c.id == gid)).one()
    evidence.update_details(
        c, fresh, data.model_dump(), data.url or "admin", manual=bool(row)
    )
    if row and row.title != data.title:
        evidence.log_change(c, "game", gid, {"title": [row.title, data.title]}, "admin")
    log_action(c, u, "game.edit" if row else "game.publish", gid)
    return {"game": gid}


class Merge(BaseModel):
    into: int


@router.post("/api/admin/games/{gid}/merge")
def merge(gid: int, data: Merge, c: DB, u: Admin):
    """Move everything attached to a duplicate, then remove the duplicate."""
    pair = c.execute(
        games.select()
        .where(games.c.id.in_([gid, data.into]), games.c.status == "global")
        .with_for_update()
    ).all()
    if gid == data.into or len(pair) != 2:
        raise HTTPException(404, "Choose two different global games")
    for t in (results, benchmarks, runs, findings):
        c.execute(t.update().where(t.c.game == gid).values(game=data.into))
    # Benchmark details carry the game ID that the browser groups by.
    for row in c.execute(benchmarks.select().where(benchmarks.c.game == data.into)):
        if row.details["game"] != data.into:
            c.execute(
                benchmarks.update()
                .where(benchmarks.c.id == row.id)
                .values(details={**row.details, "game": data.into})
            )
    kept = {
        (r.version, r.preset)
        for r in c.execute(estimates.select().where(estimates.c.game == data.into))
    }
    for row in c.execute(estimates.select().where(estimates.c.game == gid)).all():
        where = estimates.c.id == row.id
        if (row.version, row.preset) in kept:
            c.execute(estimates.delete().where(where))
        else:
            c.execute(estimates.update().where(where).values(game=data.into))
    c.execute(games.delete().where(games.c.id == gid))
    names = {r.id: r.title for r in pair}
    evidence.log_change(
        c, "game", data.into, {"merged": [names[gid], names[data.into]]}, "admin"
    )
    log_action(c, u, "game.merge", data.into)
    return {"ok": True}


@router.get("/api/admin/system")
def system(c: DB, u: Admin):
    size = None
    if c.dialect.name == "postgresql":
        size = c.scalar(s.text("select pg_database_size(current_database())"))
    beat = research.load(c, "heartbeat") or 0
    return {
        "database": c.dialect.name,
        "bytes": size,
        "schema": c.scalar(s.text("select version_num from alembic_version")),
        "worker": time.time() - beat < 180,
        "users": c.scalar(s.select(s.func.count()).select_from(users)),
        "registration": os.getenv("REGISTRATION", "closed"),
        "ai": predictions.enabled(),
        "search": research.search_enabled(),
        "failed": c.scalar(s.select(s.func.count()).where(runs.c.state == "failed")),
    }
