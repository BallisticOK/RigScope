"""Measured results from members. They wait for review before helping anyone else."""

import time
from datetime import UTC, datetime
from typing import Annotated, Literal

import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

import community
import evidence
import notices
from core import DB, Text, User, limit
from db import findings, games, pcs, results, versions

router = APIRouter()
Fps = Annotated[float, Field(gt=0, le=2000)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]


class Submission(BaseModel):
    version: int
    game: int
    preset: evidence.Preset
    fps: Fps
    low1: Fps | None = None
    low01: Fps | None = None
    seconds: int = Field(ge=30, le=7200)
    tool: Text
    scene: Text
    game_version: Short = ""
    native: Literal["confirmed"]
    genuine: Literal["confirmed"]


def assess(c, game, title, spec, d, seconds):
    """Score completeness and point out anything a reviewer should question."""
    warnings = []
    other = evidence.conflict(c, game, d)
    if other:
        warnings.append(f"Reviewed result for this hardware is {other:g} FPS")
    guess = community.estimate(spec, title, d["preset"])
    if guess and not guess["low"] / 1.5 <= d["fps"] <= guess["high"] * 1.5:
        warnings.append(
            f"Far from player reports of {guess['low']}–{guess['high']} FPS"
        )
    if d["low1"] and d["low1"] < d["fps"] / 5:
        warnings.append("1% low is unusually far below the average")
    checks = [
        (d["low1"] is not None, 10, "1% low measured"),
        (seconds >= 60, 10, "At least a minute long"),
        (bool(d["version"]), 10, "Game version stated"),
        (bool(d["driver"]), 10, "GPU driver known"),
    ]
    score = 80 - sum(cost for ok, cost, _ in checks if not ok)
    reasons = [("✓ " if ok else "– ") + label for ok, _, label in checks]
    return (min(score, 30) if warnings else score), [
        *("⚠ " + w for w in warnings),
        *reasons,
    ]


@router.post("/api/submissions")
@limit.limit("20/hour")
def submit(request: Request, data: Submission, c: DB, u: User):
    # Only the owner can vouch for a PC, so shared access is not enough.
    spec = c.scalar(
        s.select(versions.c.spec)
        .join(pcs)
        .where(versions.c.id == data.version, pcs.c.owner == u)
    )
    title = c.scalar(
        s.select(games.c.title).where(
            games.c.id == data.game, games.c.status == "global"
        )
    )
    if not spec or not title:
        raise HTTPException(404, "Choose your own PC and a game from the library")
    evidence.validate_spec(spec)
    evidence.ordered(data)
    details = {k: spec[k] for k in ("cpu", "gpu", "memory", "resolution")}
    details |= {
        "preset": data.preset,
        "native": True,
        "fps": data.fps,
        "low1": data.low1,
        "low01": data.low01,
        "version": data.game_version,
        "driver": spec.get("parts", {}).get("gpu_driver", ""),
        "method": f"{data.scene} · {data.seconds}s · {data.tool}"[:160],
        "source": None,
        "published": datetime.now(UTC).date().isoformat(),
    }
    score, reasons = assess(c, data.game, title, spec, details, data.seconds)
    try:
        with c.begin_nested():
            fid = c.execute(
                findings.insert().values(
                    submitter=u,
                    game=data.game,
                    state="pending",
                    fingerprint=evidence.fingerprint(data.game, details),
                    details=details,
                    score=score,
                    reasons=reasons,
                    created=int(time.time()),
                )
            ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(409, "This exact result was already submitted") from None
    c.execute(
        results.insert().values(
            version=data.version,
            game=data.game,
            fps=data.fps,
            preset=data.preset,
            source=details["method"],
            kind="Reported measurement",
        )
    )
    notices.waiting(c, "findings")
    return {"id": fid}


@router.get("/api/submissions")
def mine(c: DB, u: User):
    query = (
        s.select(
            findings.c.id, findings.c.state, findings.c.created, findings.c.details
        )
        .add_columns(games.c.title)
        .join(games)
        .where(findings.c.submitter == u)
        .order_by(findings.c.id.desc())
        .limit(50)
    )
    return [
        {
            "id": r.id,
            "state": r.state,
            "created": r.created,
            "title": r.title,
            "fps": r.details["fps"],
            "preset": r.details["preset"],
        }
        for r in c.execute(query)
    ]
