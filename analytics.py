"""Comparison data. Each cell carries its value, range and kind of evidence."""

import math
from statistics import median
from typing import Annotated

import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Query

import community
import evidence
from core import DB, User, owned, visible_games
from db import estimates, games, results, versions

router = APIRouter()
SIZES = {"720p": "1280x720", "1080p": "1920x1080", "1440p": "2560x1440"}


def parts(spec):
    """Catalogue specifications and fitted gaming scores for recognised hardware."""
    out = {}
    for kind in ("cpu", "gpu"):
        name = community.match(kind, spec[kind])
        score = community.model()[kind].get(name)
        out[kind] = {
            "name": name,
            "specs": community.hardware()[kind].get(name, {}),
            # Relative FPS ceiling. 100 matches an i7-6700 or RTX 2060.
            "score": round(100 * math.exp(score[0] - reference(kind)))
            if score and score[1] >= 20
            else None,
        }
    return out


def reference(kind):
    name = {"cpu": "Intel Core i7-6700", "gpu": "NVIDIA GeForce RTX 2060"}[kind]
    return community.model()[kind][name][0]


def cells(c, version, spec, library):
    """Best evidence per game, preset and resolution, strongest kind last to win."""
    native = community.resolution(spec["resolution"])
    found = {}

    def put(game, preset, size, kind, typical, low=None, high=None, low1=None):
        found[game, preset, size] = {
            "version": version,
            "game": game,
            "preset": preset,
            "resolution": size,
            "kind": kind,
            "fps": typical,
            "low": low,
            "high": high,
            "low1": low1,
        }

    ids = {g["id"] for g in library}
    for row in c.execute(
        estimates.select().where(
            estimates.c.version == version, estimates.c.state == "ready"
        )
    ):
        p = row.prediction
        middle = community.tidy((p["low"] + p["high"]) / 2)
        put(row.game, row.preset, native, "AI estimate", middle, p["low"], p["high"])
    for size in {*SIZES.values(), native}:
        for e in community.estimates({**spec, "resolution": size}, library):
            put(
                e["game"],
                e["preset"],
                size,
                "Player reports",
                e["typical"],
                e["low"],
                e["high"],
            )
    reviewed = {}
    for m in evidence.matches(c, spec):
        if m["trust"] == "Verified" and m["game"] in ids:
            reviewed.setdefault((m["game"], m["preset"]), []).append(m)
    for (game, preset), tests in reviewed.items():
        lows = [t["low1"] for t in tests if t.get("low1")]
        put(
            game,
            preset,
            native,
            "Reviewed test",
            round(median(t["fps"] for t in tests), 1),
            low1=round(median(lows), 1) if lows else None,
        )
    mine = {}
    for r in c.execute(
        results.select().where(
            results.c.version == version, results.c.kind == "Reported measurement"
        )
    ):
        preset = r.preset.strip().capitalize()
        if preset in community.PRESETS:
            mine.setdefault((r.game, preset), []).append(r.fps)
    for (game, preset), values in mine.items():
        put(game, preset, native, "Your measurement", round(median(values), 1))
    # A shared build can hold results for its owner's private games.
    return [x for x in found.values() if x["game"] in ids]


@router.get("/api/compare")
def compare(
    c: DB, u: User, version: Annotated[list[int], Query(min_length=1, max_length=4)]
):
    if len(set(version)) != len(version):
        raise HTTPException(422, "Choose different builds")
    library = [
        dict(r)
        for r in c.execute(
            s.select(games.c.id, games.c.title)
            .where(visible_games(u))
            .order_by(games.c.title)
        ).mappings()
    ]
    builds, values = [], []
    for v in version:
        spec = owned(v, u, c)
        created = c.scalar(s.select(versions.c.created).where(versions.c.id == v))
        builds.append(
            {
                "version": v,
                "name": spec["name"],
                "status": spec["status"],
                "resolution": community.resolution(spec["resolution"]),
                "memory": spec["memory"],
                "created": created,
                "typed": {k: spec[k] for k in ("cpu", "gpu")},
                **parts(spec),
            }
        )
        values += cells(c, v, spec, library)
    used = {x["game"] for x in values}
    return {
        "builds": builds,
        "games": [g for g in library if g["id"] in used],
        "cells": values,
    }
