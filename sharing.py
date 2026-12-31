"""Shared PC access. View is read-only. Edit can also log results and ask for estimates.

Only the owner can change hardware, manage access or read notes.
"""

import time
from typing import Literal

import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

import notices
from core import DB, User, limit, log_action
from db import pcs, shares, users, versions

router = APIRouter()


class Share(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,32}$")
    level: Literal["view", "edit"] = "view"


def mine(c, pc, u):
    if not c.scalar(s.select(pcs.c.id).where(pcs.c.id == pc, pcs.c.owner == u)):
        raise HTTPException(404, "PC unavailable")


def person(c, u):
    return c.scalar(s.select(users.c.username).where(users.c.id == u))


def build(c, pc):
    spec = c.scalar(
        s.select(versions.c.spec)
        .where(versions.c.pc == pc)
        .order_by(versions.c.id.desc())
        .limit(1)
    )
    return spec["name"]


@router.get("/api/pcs/{pc}/shares")
def list_shares(pc: int, c: DB, u: User):
    mine(c, pc, u)
    query = (
        s.select(shares.c.id, users.c.username, shares.c.level, shares.c.created)
        .join(users, shares.c.member == users.c.id)
        .where(shares.c.pc == pc)
        .order_by(users.c.username)
    )
    return [dict(r) for r in c.execute(query).mappings()]


@router.post("/api/pcs/{pc}/shares")
@limit.limit("20/hour")
def share(request: Request, pc: int, data: Share, c: DB, u: User):
    mine(c, pc, u)
    member = c.scalar(
        s.select(users.c.id).where(
            users.c.username == data.username.lower(), users.c.suspended.is_(False)
        )
    )
    if not member or member == u:
        raise HTTPException(422, "Enter the username of another account")
    changed = c.execute(
        shares.update()
        .where(shares.c.pc == pc, shares.c.member == member)
        .values(level=data.level)
    )
    if not changed.rowcount:
        try:
            with c.begin_nested():
                c.execute(
                    shares.insert().values(
                        pc=pc, member=member, level=data.level, created=int(time.time())
                    )
                )
        except s.exc.IntegrityError:
            raise HTTPException(409, "Access just changed. Try again.") from None
    log_action(c, u, "pc.share." + data.level, pc)
    can = "add results to" if data.level == "edit" else "view"
    text = f"{person(c, u)} lets you {can} {build(c, pc)}"
    notices.tell(c, [member], "sharing", f"share:{pc}", text)
    return {"ok": True}


@router.post("/api/shares/{sid}/remove")
def remove(sid: int, c: DB, u: User):
    """The owner can revoke access and the member can leave."""
    row = c.execute(
        s.select(shares.c.pc, shares.c.member, pcs.c.owner)
        .join(pcs)
        .where(shares.c.id == sid)
    ).first()
    if not row or u not in (row.member, row.owner):
        raise HTTPException(404, "Share unavailable")
    c.execute(shares.delete().where(shares.c.id == sid))
    log_action(c, u, "pc.unshare", row.pc)
    if u == row.owner:
        text = f"{person(c, u)} stopped sharing {build(c, row.pc)} with you"
        notices.tell(c, [row.member], "sharing", f"share:{row.pc}", text)
    else:
        text = f"{person(c, u)} left your shared PC {build(c, row.pc)}"
        key = f"left:{row.pc}:{row.member}"
        notices.tell(c, [row.owner], "sharing", key, text, mark=sid)
    return {"ok": True}
