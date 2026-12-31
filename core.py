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
from db import audit, games, pcs, sessions, users, versions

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


def owned(version, u, c):
    spec = c.scalar(
        s.select(versions.c.spec)
        .join(pcs)
        .where(versions.c.id == version, pcs.c.owner == u)
    )
    if not spec:
        raise HTTPException(404, "Build unavailable")
    return spec
