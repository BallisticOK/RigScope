"""In-app notifications and the personal preferences stored beside them.

Every notice has a key per account. Reporting the same thing again changes nothing, and
news about the same thing replaces the old text and becomes unread again.
"""

import time
from typing import Annotated, Literal

import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from core import DB, Admin, User, limit, log_action, reachable, visible_games
from db import apps, findings, games, notices, pcs, users, versions

router = APIRouter()
Kind = Literal[
    "estimates",
    "benchmarks",
    "library",
    "research",
    "devices",
    "sharing",
    "announcements",
    "review",
]
KINDS = {
    "estimates": "FPS estimates that finished",
    "benchmarks": "New reviewed results for your hardware",
    "library": "Decisions on your games and results",
    "research": "Searches that failed",
    "devices": "Hardware changes found by the companion app",
    "sharing": "Changes to shared PCs",
    "announcements": "Maintenance and new versions",
    "review": "Items waiting for an administrator",
}
MOST = 50


def upsert(c, table):
    if c.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    return insert(table)


def tell(c, owners, kind, key, text, page="overview", mark=None):
    """Notify accounts. An unchanged mark means there is nothing new to say."""
    owners = set(owners)
    if not owners:
        return
    # A fixed order keeps parallel writers from deadlocking.
    rows = [
        {
            "owner": r.id,
            "kind": kind,
            "key": key,
            "mark": str(mark or text),
            "text": text[:400],
            "page": page,
            "created": int(time.time()),
        }
        for r in c.execute(
            s.select(users.c.id, users.c.prefs)
            .where(users.c.id.in_(owners), users.c.suspended.is_(False))
            .order_by(users.c.id)
        ).all()
        if kind not in r.prefs.get("muted", [])
    ]
    if not rows:
        return
    new = upsert(c, notices)
    c.execute(
        new.on_conflict_do_update(
            index_elements=["owner", "key"],
            set_={
                "mark": new.excluded.mark,
                "text": new.excluded.text,
                "page": new.excluded.page,
                "created": new.excluded.created,
                "seen": s.false(),
            },
            where=notices.c.mark != new.excluded.mark,
        ),
        rows,
    )


def administrators(c):
    return c.scalars(s.select(users.c.id).where(users.c.admin)).all()


def count(number, one, many=None):
    return f"{number} {one if number == 1 else many or one + 's'}"


def waiting(c, what):
    """Tell administrators about a review queue. New arrivals change the mark."""
    table, title = {
        "findings": (findings, "FPS result"),
        "games": (games, "submitted game"),
        "apps": (apps, "Steam game"),
    }[what]
    column = table.c.status if what == "games" else table.c.state
    number, newest = c.execute(
        s.select(s.func.count(), s.func.max(table.c.id)).where(column == "pending")
    ).one()
    if number:
        verb = "is" if number == 1 else "are"
        text = f"{count(number, title)} {verb} waiting for your review"
        tell(c, administrators(c), "review", "review:" + what, text, "admin", newest)


def benchmark_published(c, bid, game, details, signature, skip=None):
    """Tell people whose current PC matches a newly reviewed result."""
    title = c.scalar(s.select(games.c.title).where(games.c.id == game))
    newest = s.select(s.func.max(versions.c.id)).group_by(versions.c.pc)
    mark = signature(details)
    for row in c.execute(
        s.select(versions.c.spec, pcs.c.owner, pcs.c.id)
        .join(pcs)
        .where(versions.c.id.in_(newest))
    ).all():
        if row.owner == skip or signature(row.spec) != mark:
            continue
        text = (
            f"New reviewed result for {row.spec['name']}: {title} averages "
            f"{details['fps']:g} FPS at {details['preset']}"
        )
        tell(c, [row.owner], "benchmarks", f"benchmark:{bid}:{row.id}", text, "library")


@router.get("/api/notices")
def listing(c: DB, u: User):
    mine = notices.c.owner == u
    rows = c.execute(
        s.select(
            notices.c.id,
            notices.c.kind,
            notices.c.text,
            notices.c.page,
            notices.c.created,
            notices.c.seen,
        )
        .where(mine)
        .order_by(notices.c.created.desc(), notices.c.id.desc())
        .limit(MOST)
    ).mappings()
    account = c.execute(
        s.select(users.c.prefs, users.c.admin).where(users.c.id == u)
    ).one()
    return {
        "items": [dict(r) for r in rows],
        "unread": c.scalar(
            s.select(s.func.count(notices.c.id)).where(mine, notices.c.seen.is_(False))
        ),
        "kinds": {k: v for k, v in KINDS.items() if k != "review" or account.admin},
        "muted": account.prefs.get("muted", []),
    }


class Seen(BaseModel):
    # Newer notices that the reader has not been shown stay unread.
    until: int


@router.post("/api/notices/read")
def read(data: Seen, c: DB, u: User):
    c.execute(
        notices.update()
        .where(notices.c.owner == u, notices.c.created <= data.until)
        .values(seen=True)
    )
    return {"ok": True}


def change(c, u, edit):
    """Change stored preferences while other requests of the account wait."""
    old = c.scalar(s.select(users.c.prefs).where(users.c.id == u).with_for_update())
    new = edit(dict(old))
    c.execute(users.update().where(users.c.id == u).values(prefs=new))
    return new


class Muted(BaseModel):
    muted: list[Kind]


@router.post("/api/notices/preferences")
def mute(data: Muted, c: DB, u: User):
    muted = sorted(set(data.muted))
    change(c, u, lambda prefs: {**prefs, "muted": muted})
    return {"muted": muted}


def favourites(prefs):
    return {"games": [], "pcs": [], **prefs.get("favourites", {})}


class Favourite(BaseModel):
    kind: Literal["games", "pcs"]
    id: int
    on: bool


@router.post("/api/favourites")
def favourite(data: Favourite, c: DB, u: User):
    table, allowed = {
        "games": (games, visible_games(u)),
        "pcs": (pcs, reachable(u)),
    }[data.kind]
    known = c.scalar(s.select(table.c.id).where(table.c.id == data.id, allowed))
    if data.on and not known:
        raise HTTPException(404, "That item is unavailable")

    def edit(prefs):
        saved = favourites(prefs)
        ids = set(saved[data.kind]) - {data.id}
        if data.on:
            ids.add(data.id)
        return {**prefs, "favourites": {**saved, data.kind: sorted(ids)}}

    return favourites(change(c, u, edit))


class Announcement(BaseModel):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)
    ]


@router.post("/api/admin/announcements")
@limit.limit("10/hour")
def announce(request: Request, data: Announcement, c: DB, u: Admin):
    everyone = c.scalars(s.select(users.c.id).where(users.c.suspended.is_(False))).all()
    # The same words are a new announcement on another day.
    key = f"announcement:{time.time_ns()}"
    tell(c, everyone, "announcements", key, data.text)
    log_action(c, u, "announcement.send", u)
    return {"ok": True}
