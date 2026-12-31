"""Export and import of an account's own data."""

import csv
import io
from datetime import UTC, datetime
from typing import Annotated, Literal

import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, StringConstraints, model_serializer

from core import DB, Text, User, limit
from db import apps, estimates, games, owned, pcs, results, users, versions

router = APIRouter()


Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]


class Parts(BaseModel):
    """Optional details. Anything left out was not reported."""

    form: Literal["Desktop", "Laptop", "Server", "Handheld"] | None = None
    cpu_cores: int | None = Field(default=None, ge=1, le=1024)
    cpu_threads: int | None = Field(default=None, ge=1, le=2048)
    cpu_mhz: int | None = Field(default=None, ge=100, le=20000)
    vram_gb: float | None = Field(default=None, gt=0, le=1024)
    gpu_driver: Line = ""
    other_gpus: Line = ""
    ram_gb: float | None = Field(default=None, gt=0, le=16384)
    ram_type: Line = ""
    ram_modules: int | None = Field(default=None, ge=1, le=64)
    ram_channels: int | None = Field(default=None, ge=1, le=16)
    ram_mhz: int | None = Field(default=None, ge=100, le=30000)
    ram_timings: Line = ""
    drives: str = Field(default="", max_length=400)
    os: Line = ""
    bios: Line = ""
    refresh_hz: int | None = Field(default=None, ge=1, le=1000)
    cooling: Line = ""
    psu: Line = ""
    case: Line = ""

    @model_serializer(mode="wrap")
    def compact(self, handler):
        return {k: v for k, v in handler(self).items() if v not in (None, "")}


class Build(BaseModel):
    name: Text
    status: Literal["Current", "Previous", "Planned", "Archived"]
    cpu: Text
    gpu: Text
    memory: Text
    storage: Text
    motherboard: Text
    resolution: Text
    notes: str = Field(default="", max_length=2000)
    parts: Parts = Parts()


def owned_rows(c, u, table, *extra):
    query = (
        s.select(table, games.c.title, *extra)
        .join(versions, table.c.version == versions.c.id)
        .join(pcs, versions.c.pc == pcs.c.id)
        .join(games, table.c.game == games.c.id)
        .where(pcs.c.owner == u)
        .order_by(table.c.id)
    )
    return c.execute(query).mappings()


@router.get("/api/export.json")
def export_json(c: DB, u: User, response: Response):
    builds = {}
    for row in c.execute(
        versions.select().join(pcs).where(pcs.c.owner == u).order_by(versions.c.id)
    ):
        builds.setdefault(row.pc, []).append(
            {"id": row.id, "saved": row.created, "spec": row.spec}
        )
    response.headers["Content-Disposition"] = 'attachment; filename="rigscope.json"'
    account = c.execute(
        s.select(
            users.c.username, users.c.display, users.c.steam_id, users.c.prefs
        ).where(users.c.id == u)
    ).one()
    return {
        "format": 1,
        "exported": datetime.now(UTC),
        "account": dict(account._mapping),
        "pcs": [{"versions": v} for v in builds.values()],
        "games": [
            dict(r)
            for r in c.execute(
                s.select(games.c.title, games.c.url, games.c.category).where(
                    games.c.owner == u
                )
            ).mappings()
        ],
        "steam": [
            dict(r)
            for r in c.execute(
                s.select(
                    owned.c.app,
                    apps.c.name,
                    owned.c.minutes,
                    owned.c.recent,
                    owned.c.played,
                )
                .join(apps, apps.c.app == owned.c.app)
                .where(owned.c.owner == u)
                .order_by(apps.c.name)
            ).mappings()
        ],
        "results": [
            {k: r[k] for k in ("version", "title", "fps", "preset", "source", "kind")}
            | {"created": r["created"]}
            for r in owned_rows(c, u, results)
        ],
        "estimates": [
            {k: r[k] for k in ("version", "title", "preset", "state", "prediction")}
            for r in owned_rows(c, u, estimates)
        ],
    }


def safe(value):
    """Stop spreadsheets from running text that looks like a formula."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/api/export.csv")
def export_csv(c: DB, u: User):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "date",
            "pc",
            "cpu",
            "gpu",
            "memory",
            "resolution",
            "game",
            "preset",
            "fps",
            "type",
            "source",
        ]
    )
    for r in owned_rows(c, u, results, versions.c.spec):
        spec = r["spec"]
        writer.writerow(
            [r["created"].date()]
            + [safe(spec[k]) for k in ("name", "cpu", "gpu", "memory", "resolution")]
            + [safe(r["title"]), safe(r["preset"]), r["fps"], r["kind"]]
            + [safe(r["source"])]
        )
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rigscope-results.csv"'},
    )


class Version(BaseModel):
    spec: Build


class SavedPc(BaseModel):
    versions: Annotated[list[Version], Field(min_length=1, max_length=100)]


class Import(BaseModel):
    pcs: Annotated[list[SavedPc], Field(min_length=1, max_length=50)]


@router.post("/api/import")
@limit.limit("10/hour")
def import_pcs(request: Request, data: Import, c: DB, u: User):
    if sum(len(p.versions) for p in data.pcs) > 500:
        raise HTTPException(422, "Import at most 500 versions at once")
    for saved in data.pcs:
        pc = c.execute(pcs.insert().values(owner=u)).inserted_primary_key[0]
        for version in saved.versions:
            c.execute(versions.insert().values(pc=pc, spec=version.spec.model_dump()))
    return {"added": len(data.pcs)}
