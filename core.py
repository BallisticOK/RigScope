"""Shared dependencies: database connection, identity, ownership and audit helpers."""

import hashlib
import os
import time
from typing import Annotated

import sqlalchemy as s
from fastapi import Depends, HTTPException, Request
from pydantic import StringConstraints
from slowapi import Limiter
from slowapi.util import get_remote_address

import db
from db import audit, games, pcs, sessions, shares, users, versions

limit = Limiter(key_func=get_remote_address)
secure = os.getenv("COOKIE_SECURE", "true") == "true"
cookie = "__Host-rig" if secure else "rig"
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def connection():
    with db.engine.begin() as conn:
        yield conn


DB = Annotated[s.Connection, Depends(connection, scope="function")]


def identity(request: Request, c: DB):
    uid = c.scalar(
        s.select(sessions.c.owner)
        .join(users)
        .where(
            users.c.suspended.is_(False),
            sessions.c.digest == digest(request.cookies.get(cookie, "")),
            sessions.c.expires > time.time(),
        )
    )
    if not uid:
        raise HTTPException(401, "Sign in required")
    return uid


User = Annotated[int, Depends(identity)]


def visible_games(u):
    return s.or_(games.c.owner == u, games.c.status == "global")


def is_admin(c, u):
    return bool(c.scalar(s.select(users.c.admin).where(users.c.id == u)))


def administrator(c: DB, u: User):
    if not is_admin(c, u):
        raise HTTPException(403, "Administrator required")
    return u


Admin = Annotated[int, Depends(administrator)]


def log_action(c, u, event, target):
    c.execute(
        audit.insert().values(
            actor=u, event=event, target=target, created=int(time.time())
        )
    )


def reachable(u, edit=False):
    """PCs the account owns or that were shared with it."""
    shared = s.select(shares.c.pc).where(shares.c.member == u)
    if edit:
        shared = shared.where(shares.c.level == "edit")
    return s.or_(pcs.c.owner == u, pcs.c.id.in_(shared))


def owned(version, u, c, edit=False):
    """Specification of a reachable version. Anything else looks like it is missing."""
    row = c.execute(
        s.select(versions.c.spec, pcs.c.owner)
        .join(pcs)
        .where(versions.c.id == version, reachable(u, edit))
    ).first()
    if not row:
        raise HTTPException(404, "Build unavailable")
    # Notes stay with the owner.
    return row.spec if row.owner == u else {**row.spec, "notes": ""}


def usable_games(c, version, u):
    """Games allowed on a build. Private titles must not cross between accounts."""
    owner = c.scalar(
        s.select(pcs.c.owner).join(versions).where(versions.c.id == version)
    )
    return visible_games(u) if owner == u else games.c.status == "global"
