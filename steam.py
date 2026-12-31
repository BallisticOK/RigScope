"""Sign in with Steam, and the games and playtime of linked accounts.

Steam's OpenID page asks for the password, so RigScope only learns a verified Steam ID.
Every answer is confirmed with Steam directly and belongs to one browser and one attempt.
"""

import logging
import os
import re
import secrets
import time
from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import urlencode, urlsplit

import httpx
import sqlalchemy as s
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, SecretStr

import db
import evidence
import factors
import notices
import research
from core import (
    DB,
    Admin,
    User,
    cookie,
    digest,
    limit,
    log_action,
    secure,
)
from db import apps, games, owned, sessions, steam_logins, users

logger = logging.getLogger(__name__)
router = APIRouter()
LOGIN = "https://steamcommunity.com/openid/login"
LIBRARY = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
PERSON = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
NS = "http://specs.openid.net/auth/2.0"
CHOOSE = NS + "/identifier_select"
SIGNED = {
    "op_endpoint",
    "claimed_id",
    "identity",
    "return_to",
    "response_nonce",
    "assoc_handle",
}
MINUTES = 10
DAY = 86400
MOST = 30_000
ticket = "__Host-steam" if secure else "steam"


def origin():
    """The configured public address. The request's own Host is never trusted."""
    url = urlsplit(os.getenv("PUBLIC_URL", "").strip().rstrip("/"))
    if url.scheme not in ("http", "https") or not url.netloc or url.path or url.query:
        return None
    return f"{url.scheme}://{url.netloc}"


def has_key():
    return bool(os.getenv("STEAM_API_KEY"))


@router.get("/api/steam/options")
def options():
    return {"signIn": bool(origin()), "games": has_key()}


def begin(response, c, owner=None, session=None):
    """Remember one attempt and return Steam's address for it."""
    home = origin()
    if not home:
        raise HTTPException(503, "Steam sign-in is not configured on this server")
    state = secrets.token_urlsafe(32)
    now = int(time.time())
    c.execute(steam_logins.delete().where(steam_logins.c.expires <= now))
    c.execute(
        steam_logins.insert().values(
            digest=digest(state),
            kind="link" if owner else "login",
            owner=owner,
            session=session,
            expires=now + MINUTES * 60,
        )
    )
    # Lax, because Steam sends the browser back from another site.
    response.set_cookie(
        ticket,
        state,
        secure=secure,
        httponly=True,
        samesite="lax",
        max_age=MINUTES * 60,
    )
    query = {
        "openid.ns": NS,
        "openid.mode": "checkid_setup",
        "openid.identity": CHOOSE,
        "openid.claimed_id": CHOOSE,
        "openid.return_to": f"{home}/api/steam/return?state={state}",
        "openid.realm": home,
    }
    return {"url": LOGIN + "?" + urlencode(query)}


@router.post("/api/steam/login")
@limit.limit("10/minute")
def start_login(request: Request, response: Response, c: DB):
    return begin(response, c)


class Proof(BaseModel):
    current: SecretStr = Field(min_length=12, max_length=128)
    factor: SecretStr = Field(default=SecretStr(""), max_length=80)


@router.post("/api/steam/link")
@limit.limit("5/minute")
def start_link(request: Request, response: Response, c: DB, u: User, data: Proof):
    """Linking adds a way to sign in, so it needs the password like other changes."""
    import main

    account = main.verify_current(c, u, data, request)
    factors.check(c, account, data.factor)
    if account.steam_id:
        raise HTTPException(409, "Steam is already connected")
    return begin(response, c, u, digest(request.cookies[cookie]))


def confirm(answer, expected):
    """The Steam ID in an answer that Steam itself confirms, or None."""
    names = [k for k, _ in answer]
    params = dict(answer)
    if len(names) != len(params):
        return None
    claimed = params.get("openid.claimed_id", "")
    found = re.fullmatch(r"https?://steamcommunity\.com/openid/id/(\d{17})", claimed)
    signed = set(params.get("openid.signed", "").split(","))
    if (
        not found
        or params.get("openid.ns") != NS
        or params.get("openid.mode") != "id_res"
        or params.get("openid.op_endpoint") != LOGIN
        or params.get("openid.identity") != claimed
        or params.get("openid.return_to") != expected
        or not signed >= SIGNED
    ):
        return None
    try:
        issued = datetime.strptime(
            params["openid.response_nonce"][:20], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=UTC)
    except (KeyError, ValueError):
        return None
    if abs(time.time() - issued.timestamp()) > MINUTES * 60:
        return None
    body = {k: v for k, v in params.items() if k.startswith("openid.")}
    body["openid.mode"] = "check_authentication"
    with httpx.Client(timeout=15, follow_redirects=False, trust_env=False) as client:
        reply = client.post(LOGIN, data=body)
    if reply.status_code != 200 or "is_valid:true" not in reply.text.split("\n"):
        return None
    return found[1]


def back(result):
    response = RedirectResponse("/?steam=" + result, 303)
    if result not in ("factor", "new"):
        response.delete_cookie(ticket, secure=secure, httponly=True)
    return response


@router.get("/api/steam/return")
@limit.limit("20/minute")
def finish(request: Request, state: str = ""):
    # The connection is only held in short steps, not while waiting for Steam.
    kept = request.cookies.get(ticket, "")
    if not origin() or not kept or not secrets.compare_digest(kept, state):
        return back("expired")
    with db.engine.begin() as c:
        row = c.execute(
            steam_logins.select().where(
                steam_logins.c.digest == digest(state),
                steam_logins.c.expires > time.time(),
                steam_logins.c.kind.in_(["login", "link"]),
            )
        ).first()
        # Deleting first makes every attempt single use, also for parallel requests.
        if (
            not row
            or not c.execute(
                steam_logins.delete().where(steam_logins.c.id == row.id)
            ).rowcount
        ):
            return back("expired")
    answer = [(k, v) for k, v in request.query_params.multi_items() if k != "state"]
    try:
        steam = confirm(answer, f"{origin()}/api/steam/return?state={state}")
    except httpx.HTTPError:
        steam = None
    if not steam:
        return back("failed")
    if row.kind == "link":
        result = link(row, steam)
        if result == "connected":
            refresh_quietly(row.owner)
        return back(result)
    return enter(request, state, row, steam)


def link(row, steam):
    with db.engine.begin() as c:
        # The account must still be signed in with the session that asked.
        alive = c.scalar(
            s.select(sessions.c.id)
            .join(users)
            .where(
                sessions.c.owner == row.owner,
                sessions.c.digest == row.session,
                sessions.c.expires > time.time(),
                users.c.suspended.is_(False),
            )
        )
        if not alive:
            return "expired"
        try:
            with c.begin_nested():
                done = c.execute(
                    users.update()
                    .where(users.c.id == row.owner, users.c.steam_id.is_(None))
                    .values(steam_id=steam)
                )
        except s.exc.IntegrityError:
            return "taken"
        return "connected" if done.rowcount else "failed"


def enter(request, state, row, steam):
    import main

    with db.engine.begin() as c:
        account = c.execute(users.select().where(users.c.steam_id == steam)).first()
        if account and account.suspended:
            return back("suspended")
        if not account and os.getenv("REGISTRATION", "closed") != "open":
            return back("closed")
        if not account or account.mfa:
            # The same browser finishes with a code, or confirms a new account.
            kind = "factor" if account else "new"
            c.execute(
                steam_logins.insert().values(
                    digest=digest(state), kind=kind, steam=steam, expires=row.expires
                )
            )
            return back(kind)
        response = back("welcome")
        main.issue_session(request, response, c, account.id)
    refresh_quietly(account.id)
    return response


def waiting(request, c, kind):
    row = c.execute(
        steam_logins.select()
        .where(
            steam_logins.c.digest == digest(request.cookies.get(ticket, "")),
            steam_logins.c.kind == kind,
            steam_logins.c.expires > time.time(),
        )
        .with_for_update()
    ).first()
    if not row:
        raise HTTPException(403, "This took too long. Sign in with Steam again.")
    return row


def complete(request, response, c, row, uid):
    import main

    c.execute(steam_logins.delete().where(steam_logins.c.id == row.id))
    response.delete_cookie(ticket, secure=secure, httponly=True)
    return main.issue_session(request, response, c, uid)


class Factor(BaseModel):
    factor: SecretStr = Field(min_length=1, max_length=80)


@router.post("/api/steam/factor")
@limit.limit("5/minute")
def finish_factor(request: Request, response: Response, c: DB, data: Factor):
    row = waiting(request, c, "factor")
    account = c.execute(
        users.select()
        .where(users.c.steam_id == row.steam, users.c.suspended.is_(False))
        .with_for_update()
    ).first()
    if not account:
        raise HTTPException(403, "Account unavailable")
    factors.check(c, account, data.factor)
    return complete(request, response, c, row, account.id)


@router.post("/api/steam/create")
@limit.limit("5/minute")
def create(request: Request, response: Response, c: DB):
    """A new account without a password. Its owner can set one later."""
    row = waiting(request, c, "new")
    if os.getenv("REGISTRATION", "closed") != "open":
        raise HTTPException(403, "Registration closed")
    try:
        with c.begin_nested():
            uid = c.execute(
                users.insert().values(
                    username="steam_" + secrets.token_hex(5),
                    password="",
                    display="Steam player",
                    steam_id=row.steam,
                )
            ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(409, "Sign in with Steam again") from None
    return complete(request, response, c, row, uid)


def ask(url, **params):
    with httpx.Client(timeout=30, follow_redirects=False, trust_env=False) as client:
        # A header keeps the key out of addresses, and so out of logs.
        reply = client.get(
            url, params=params, headers={"x-webapi-key": os.environ["STEAM_API_KEY"]}
        )
    reply.raise_for_status()
    return reply.json()["response"]


def tidy(entry):
    """One owned game, or None when Steam's entry is not usable."""
    try:
        name = " ".join(str(entry["name"]).split())[:160]
        app = int(entry["appid"])
        return name and {
            "app": app,
            "name": name,
            "minutes": max(0, int(entry.get("playtime_forever", 0))),
            "recent": max(0, int(entry.get("playtime_2weeks", 0))),
            "played": max(0, int(entry.get("rtime_last_played", 0))),
        }
    except (KeyError, TypeError, ValueError):
        return None


def fetch_library(uid):
    """Replace the stored library with Steam's. Keeps the old one on any problem."""
    with db.engine.begin() as c:
        steam = c.scalar(s.select(users.c.steam_id).where(users.c.id == uid))
    if not steam:
        raise HTTPException(409, "Connect Steam first")
    if not has_key():
        raise HTTPException(503, "Game import is not configured on this server")
    try:
        reply = ask(
            LIBRARY,
            steamid=steam,
            include_appinfo="true",
            include_played_free_games="true",
        )
        people = ask(PERSON, steamids=steam).get("players") or [{}]
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
        logger.warning("Steam library failed: %s", type(error).__name__)
        raise HTTPException(502, "Steam did not answer. Try again later.") from None
    if "games" not in reply and reply.get("game_count") != 0:
        raise HTTPException(
            422,
            "Steam is hiding your games. In Steam, open Profile, Edit Profile, "
            "Privacy Settings and set Game details to Public, then refresh.",
        )
    found = {}
    for entry in (reply.get("games") or [])[:MOST]:
        if game := tidy(entry):
            found[game["app"]] = game
    persona = " ".join(str(people[0].get("personaname") or "").split())[:80]
    with db.engine.begin() as c:
        # Refreshes of one account wait for each other, and stop if Steam was removed.
        account = c.execute(
            users.select()
            .where(users.c.id == uid, users.c.steam_id == steam)
            .with_for_update()
        ).first()
        if not account:
            raise HTTPException(409, "Connect Steam first")
        newest = s.select(s.func.max(apps.c.id))
        before = c.scalar(newest)
        add_apps(c, found.values())
        if c.scalar(newest) != before:
            notices.waiting(c, "apps")
        c.execute(owned.delete().where(owned.c.owner == uid))
        rows = [
            {"owner": uid, **{k: v for k, v in g.items() if k != "name"}}
            for g in found.values()
        ]
        if rows:
            c.execute(owned.insert(), rows)
        values = {"steam_name": persona, "steam_synced": int(time.time())}
        if persona and account.display == "Steam player":
            values["display"] = persona
        c.execute(users.update().where(users.c.id == uid).values(**values))
    return len(rows)


def add_apps(c, found):
    """New titles start in the review queue. Two accounts may add one together."""
    if c.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    # A fixed order keeps parallel imports from deadlocking.
    rows = [
        {"app": g["app"], "name": g["name"], "state": "pending"}
        for g in sorted(found, key=lambda g: g["app"])
    ]
    if rows:
        c.execute(insert(apps).on_conflict_do_nothing(index_elements=["app"]), rows)


def refresh_quietly(uid):
    """Signing in must work even when the library cannot be read."""
    try:
        fetch_library(uid)
    except HTTPException as error:
        logger.info("Library not refreshed: %s", error.status_code)


@router.post("/api/steam/refresh")
@limit.limit("6/minute")
def refresh(request: Request, u: User):
    return {"games": fetch_library(u)}


def published(app_column):
    """Joins an app to its game in the global library."""
    return (games.c.store_id == s.literal("steam:") + s.cast(app_column, s.String)) & (
        games.c.status == "global"
    )


@router.get("/api/steam")
def mine(c: DB, u: User):
    account = c.execute(users.select().where(users.c.id == u)).one()
    rows = c.execute(
        s.select(owned, apps.c.name, apps.c.state, games.c.id.label("game"))
        .join(apps, apps.c.app == owned.c.app)
        .outerjoin(games, published(owned.c.app))
        .where(owned.c.owner == u)
        .order_by(owned.c.minutes.desc(), apps.c.name)
    ).all()

    def stats(r):
        return {"minutes": r.minutes, "recent": r.recent, "played": r.played}

    others = [r for r in rows if not r.game]
    synced = account.steam_synced or 0
    return {
        "signIn": bool(origin()),
        "games": has_key(),
        "linked": bool(account.steam_id),
        "name": account.steam_name,
        "synced": synced or None,
        "stale": bool(account.steam_id) and has_key() and time.time() - synced > DAY,
        "total": len(rows),
        "minutes": sum(r.minutes for r in rows),
        "recent": sum(r.recent for r in rows),
        "owned": {r.game: stats(r) for r in rows if r.game},
        "waiting": sum(r.state == "pending" for r in others),
        "others": [
            {"app": r.app, "title": r.name, "state": r.state, **stats(r)}
            for r in others[:100]
        ],
    }


@router.post("/api/steam/disconnect")
@limit.limit("5/minute")
def disconnect(request: Request, c: DB, u: User):
    account = c.execute(users.select().where(users.c.id == u).with_for_update()).one()
    if not account.password:
        raise HTTPException(409, "Set a password first, or you could not sign in again")
    c.execute(owned.delete().where(owned.c.owner == u))
    c.execute(
        users.update()
        .where(users.c.id == u)
        .values(steam_id=None, steam_name=None, steam_synced=None)
    )
    return {"ok": True}


SIZE = 50


@router.get("/api/admin/steam")
def queue(
    c: DB,
    u: Admin,
    q: str = "",
    state: Literal["pending", "declined"] = "pending",
    page: int = 1,
):
    """Titles members own that are not global yet. Shows how many, never who."""
    people = s.func.count(owned.c.id).label("owners")
    query = (
        s.select(apps.c.app, apps.c.name.label("title"), people)
        .join(owned, owned.c.app == apps.c.app)
        .outerjoin(games, published(apps.c.app))
        .where(apps.c.state == state, games.c.id.is_(None))
        .group_by(apps.c.app, apps.c.name)
        .order_by(people.desc(), apps.c.name, apps.c.app)
    )
    if q.strip():
        query = query.where(apps.c.name.icontains(q.strip()[:80], autoescape=True))
    total = c.scalar(s.select(s.func.count()).select_from(query.subquery()))
    rows = c.execute(query.limit(SIZE).offset((max(page, 1) - 1) * SIZE)).mappings()
    return {"items": [dict(r) for r in rows], "total": total, "size": SIZE}


class Choice(BaseModel):
    apps: Annotated[list[int], Field(min_length=1, max_length=100)]


@router.post("/api/admin/steam/{action}")
def review(action: Literal["approve", "decline"], data: Choice, c: DB, u: Admin):
    import main

    rows = c.execute(
        apps.select()
        .where(apps.c.app.in_(data.apps), apps.c.state != "approved")
        .order_by(apps.c.app)
        .with_for_update()
    ).all()
    done = skipped = 0
    added = []
    for row in rows:
        if action == "approve":
            gid = publish(c, u, row, main.key(row.name))
            if not gid:
                skipped += 1
                continue
            url = f"https://store.steampowered.com/app/{row.app}/"
            research.enqueue(c, gid, "metadata", url, delay=done * 2)
            log_action(c, u, "game.steam", gid)
            added.append(row)
        c.execute(
            apps.update()
            .where(apps.c.id == row.id)
            .values(state="approved" if action == "approve" else "declined")
        )
        done += 1
    tell_owners(c, added)
    return {"done": done, "skipped": skipped}


def tell_owners(c, added):
    """One notice per account for a whole review, however many titles it covered."""
    names = {row.app: row.name for row in added}
    mine = {}
    for row in c.execute(
        s.select(owned.c.owner, owned.c.app)
        .where(owned.c.app.in_(names))
        .order_by(owned.c.minutes.desc())
    ):
        mine.setdefault(row.owner, []).append(row.app)
    for owner, found in mine.items():
        text = f"{names[found[0]]} from your Steam library is now in the games list"
        if len(found) > 1:
            more = notices.count(len(found) - 1, "more Steam game")
            text = f"{names[found[0]]} and {more} of yours are now in the games list"
        notices.tell(c, [owner], "library", f"steam:{min(found)}", text, "library")


def publish(c, u, row, key):
    """Add the title to the global library, or link the same title already there."""
    store = f"steam:{row.app}"
    url = f"https://store.steampowered.com/app/{row.app}/"
    same = c.execute(
        games.select().where(
            games.c.status == "global",
            (games.c.store_id == store) | (games.c.global_key == key),
        )
    ).first()
    if same and same.store_id not in (None, store):
        return None
    if same:
        if not same.store_id:
            c.execute(
                games.update().where(games.c.id == same.id).values(store_id=store)
            )
            evidence.log_change(
                c, "game", same.id, {"store_id": [None, store]}, "steam review"
            )
        return same.id
    try:
        with c.begin_nested():
            return c.execute(
                games.insert().values(
                    owner=u,
                    title=row.name,
                    url=url,
                    category="",
                    status="global",
                    global_key=key,
                    store_id=store,
                    details={},
                )
            ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        return None
