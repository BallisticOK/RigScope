"""Reviewed benchmarks: publication, matching, comparison and change history."""

import json
import re
import time
from datetime import UTC, date, datetime
from typing import Literal

import sqlalchemy as s
from fastapi import HTTPException
from pydantic import BaseModel, Field, HttpUrl

import notices
import predictions
from core import Text, digest, log_action
from db import benchmarks, changes, findings, games

Preset = Literal["Low", "Medium", "High", "Ultra"]


class Reference(BaseModel):
    game: int
    cpu: Text
    gpu: Text
    memory: Text
    resolution: Text
    preset: Preset
    fps: float = Field(gt=0, le=2000)
    low1: float | None = Field(default=None, gt=0, le=2000)
    low01: float | None = Field(default=None, gt=0, le=2000)
    source: HttpUrl | None = None
    published: date
    method: Text
    version: str = Field(default="", max_length=80)
    driver: str = Field(default="", max_length=80)
    native: Literal["confirmed"]


def words(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def signature(spec):
    return digest(json.dumps(predictions.hardware_key(spec)))


def fingerprint(game, d):
    cpu, gpu, _, resolution = predictions.hardware_key({**d, "memory": ""})
    parts = [game, cpu, gpu, resolution, d["preset"], d["native"], d["fps"], d["low1"]]
    return digest(json.dumps(parts))


def validate_spec(spec):
    for name in ("cpu", "gpu"):
        if not re.search(r"\d{3,}|\bm[1-9]\b", spec[name], re.IGNORECASE):
            raise HTTPException(
                422, f"Edit the PC and enter the full {name.upper()} model number."
            )
    if not re.search(r"\d", spec["memory"]) or not re.search(r"\d", spec["resolution"]):
        raise HTTPException(
            422, "Enter the RAM capacity and display resolution in your PC profile."
        )


def log_change(c, entity, target, changed, source):
    c.execute(
        changes.insert().values(
            entity=entity,
            target=target,
            changed=changed,
            source=source,
            created=int(time.time()),
        )
    )


def ordered(data):
    lows = [x for x in (data.fps, data.low1, data.low01) if x is not None]
    if lows != sorted(lows, reverse=True):
        raise HTTPException(422, "Lows cannot be higher than the average")


def publish(c, u, data, submitter=None):
    """A result needs a public source unless a member submitted it for review."""
    if not c.scalar(
        s.select(games.c.id).where(games.c.id == data.game, games.c.status == "global")
    ):
        raise HTTPException(404, "Choose a global game")
    if submitter:
        data.source = None
    if data.published > datetime.now(UTC).date() or (
        not submitter
        and (
            not data.source
            or data.source.scheme != "https"
            or data.source.username
            or data.source.password
        )
    ):
        raise HTTPException(422, "Check the source URL and publication date")
    ordered(data)
    details = data.model_dump(mode="json")
    if submitter:
        details["member"] = True
    validate_spec(details)
    sig = signature(details)
    # One active result per member and configuration, so nobody can outvote others.
    origin = f"member:{submitter}" if submitter else str(data.source).split("#")[0]
    unique = digest(json.dumps([data.game, sig, data.preset, origin]))
    try:
        with c.begin_nested():
            bid = c.execute(
                benchmarks.insert().values(
                    game=data.game,
                    reviewer=u,
                    signature=sig,
                    details=details,
                    active_key=unique,
                    created=int(time.time()),
                )
            ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(
            409, "This source already covers that game and configuration"
        ) from None
    log_action(c, u, "benchmark.publish", bid)
    notices.benchmark_published(c, bid, data.game, details, signature, submitter)
    return bid


def settle(c, u, fid, state):
    changed = c.execute(
        findings.update()
        .where(findings.c.id == fid, findings.c.state == "pending")
        .values(state=state, reviewer=u, reviewed=int(time.time()))
    )
    if not changed.rowcount:
        raise HTTPException(409, "Already reviewed")
    row = c.execute(
        s.select(findings.c.submitter, findings.c.details, games.c.title)
        .join(games)
        .where(findings.c.id == fid)
    ).one()
    if row.submitter:
        text = f"Your {row.title} result of {row.details['fps']:g} FPS was {state}"
        notices.tell(c, [row.submitter], "library", f"finding:{fid}", text)


def approve_automatically(c, fid, game, details):
    """Publish a complete native result under the administrator who enabled this."""
    owner = predictions.setting(c, "auto_owner")
    if not owner or details["native"] is not True:
        return
    try:
        data = Reference.model_validate(
            {**details, "game": game, "native": "confirmed"}
        )
        publish(c, owner, data)
    except (ValueError, HTTPException):
        return
    settle(c, owner, fid, "approved")


def conflict(c, game, d):
    """A reviewed average for the same CPU, GPU and settings that differs by 25%."""
    key = predictions.hardware_key({**d, "memory": ""})
    for row in c.execute(
        s.select(benchmarks.c.details).where(
            benchmarks.c.game == game, benchmarks.c.active_key.is_not(None)
        )
    ).scalars():
        other = predictions.hardware_key({**row, "memory": ""})
        if (
            other == key
            and row["preset"] == d["preset"]
            and abs(row["fps"] - d["fps"]) > 0.25 * row["fps"]
        ):
            return row["fps"]
    return None


def matches(c, spec):
    rows = c.execute(
        s.select(benchmarks.c.details, benchmarks.c.trust)
        .where(
            benchmarks.c.signature == signature(spec),
            benchmarks.c.active_key.is_not(None),
        )
        .order_by(benchmarks.c.created.desc())
    )
    return [{**r.details, "trust": r.trust} for r in rows]


def comparable(c, spec, allowed, most=60):
    """Reviewed results at this resolution sharing the CPU or GPU, with differences."""
    mine = predictions.hardware_key(spec)
    found = []
    for row in c.execute(
        s.select(benchmarks)
        .where(
            benchmarks.c.active_key.is_not(None),
            benchmarks.c.game.in_(allowed),
            benchmarks.c.signature != signature(spec),
        )
        .order_by(benchmarks.c.id.desc())
    ):
        d = row.details
        theirs = predictions.hardware_key(d)
        if theirs[3] != mine[3] or not (theirs[0] == mine[0] or theirs[1] == mine[1]):
            continue
        labels = zip(("cpu", "gpu", "memory"), theirs, mine, strict=False)
        differs = [f"{k.upper()}: {d[k]}" for k, a, b in labels if a != b]
        found.append({**d, "trust": row.trust, "differences": differs})
        if len(found) == most:
            break
    return found


KEPT = [
    "developer",
    "publisher",
    "released",
    "description",
    "image",
    "genre",
    "platforms",
    "requirements",
    "store",
]


def update_details(c, row, found, source, manual=False):
    """Apply metadata, keep hand-corrected fields and record every replaced value."""
    old = dict(row.details or {})
    locked = set(old.get("manual", []))
    new, moved = dict(old), {}
    for k in KEPT:
        value = found.get(k)
        if value is None or (not manual and (k in locked or not value)):
            continue
        if value != old.get(k, {} if k == "requirements" else ""):
            moved[k] = [old.get(k), value]
            new[k] = value
            if manual:
                locked.add(k)
    if locked:
        new["manual"] = sorted(locked)
    values = {"details": new}
    if found.get("store_id") and not row.store_id:
        values["store_id"] = found["store_id"]
    c.execute(games.update().where(games.c.id == row.id).values(**values))
    if moved:
        log_change(c, "game", row.id, moved, source)
    return moved
