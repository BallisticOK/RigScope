import hashlib
import json
import os
import re
import secrets
import time
from datetime import UTC, date, datetime
from typing import Annotated, Literal

import sqlalchemy as s
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    SecretStr,
    StringConstraints,
    field_validator,
)
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

import community
import factors
import predictions
from db import (
    audit,
    benchmarks,
    engine,
    estimates,
    games,
    hardware,
    pcs,
    results,
    sessions,
    users,
    versions,
)

app = FastAPI(
    lifespan=predictions.lifespan, docs_url=None, redoc_url=None, openapi_url=None
)
limit = Limiter(key_func=get_remote_address)
app.state.limiter = limit
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex())
secure = os.getenv("COOKIE_SECURE", "true") == "true"
cookie = "__Host-rig" if secure else "rig"
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


@app.middleware("http")
async def headers(request: Request, call_next):
    if request.method == "POST" and request.headers.get("x-rigscope") != "1":
        return JSONResponse({"detail": "Missing request header"}, 403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


from fastapi.exceptions import RequestValidationError


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {
            "detail": "Check "
            + ", ".join(str(e["loc"][-1]) for e in exc.errors() if e["loc"])
        },
        422,
    )


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def connection():
    with engine.begin() as conn:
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


class FactorInput(BaseModel):
    factor: SecretStr = Field(default=SecretStr(""), max_length=80)


class Credentials(FactorInput):
    username: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,32}$")
    password: SecretStr = Field(min_length=12, max_length=128)


@app.post("/api/auth/{action}")
@limit.limit("8/minute")
def authenticate(
    request: Request,
    response: Response,
    action: Literal["register", "login"],
    data: Credentials,
    c: DB,
):
    name = data.username.lower()
    password = data.password.get_secret_value()
    if action == "register":
        if os.getenv("REGISTRATION", "closed") != "open":
            raise HTTPException(403, "Registration closed")
        try:
            uid = c.execute(
                users.insert().values(
                    username=name, password=hasher.hash(password), display=data.username
                )
            ).inserted_primary_key[0]
        except s.exc.IntegrityError:
            raise HTTPException(409, "Username unavailable")
    else:
        account = c.execute(
            users.select().where(users.c.username == name).with_for_update()
        ).first()
        try:
            hasher.verify(account.password if account else dummy, password)
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid credentials")
        if account.suspended:
            raise HTTPException(403, "Account suspended")
        factors.check(c, account, data.factor)
        uid = account.id
    return issue_session(request, response, c, uid)


def browser_label(request):
    agent = request.headers.get("user-agent", "")
    for marker, name in [
        ("Edg/", "Edge"),
        ("Firefox/", "Firefox"),
        ("Chrome/", "Chrome"),
        ("Safari/", "Safari"),
    ]:
        if marker in agent:
            return name
    return "Browser"


def issue_session(request, response, c, uid):
    token = secrets.token_urlsafe(32)
    c.execute(
        sessions.delete().where(
            (sessions.c.expires <= time.time())
            | (sessions.c.digest == digest(request.cookies.get(cookie, "")))
        )
    )
    c.execute(
        sessions.insert().values(
            owner=uid,
            device=browser_label(request),
            digest=digest(token),
            expires=int(time.time()) + 86400,
        )
    )
    response.set_cookie(
        cookie, token, secure=secure, httponly=True, samesite="strict", max_age=86400
    )
    return {"ok": True}


@app.post("/api/logout")
def logout(
    request: Request, response: Response, c: DB, u: User, everywhere: bool = False
):
    q = sessions.delete().where(sessions.c.owner == u)
    if not everywhere:
        q = q.where(sessions.c.digest == digest(request.cookies.get(cookie, "")))
    c.execute(q)
    response.delete_cookie(cookie, secure=secure, httponly=True)


class CurrentPassword(FactorInput):
    current: SecretStr = Field(min_length=12, max_length=128)


class PasswordChange(CurrentPassword):
    password: SecretStr = Field(min_length=12, max_length=128)


class Recovery(Credentials):
    code: SecretStr = Field(min_length=1, max_length=128)


def verify_current(c, uid, data, request):
    row = c.execute(users.select().where(users.c.id == uid).with_for_update()).one()
    if identity(request, c) != uid:
        raise HTTPException(401, "Sign in again")
    try:
        hasher.verify(row.password, data.current.get_secret_value())
    except VerifyMismatchError:
        raise HTTPException(403, "Current password is incorrect")
    return row


class ConfirmFactor(FactorInput):
    ticket: SecretStr = Field(min_length=1, max_length=1024)


def rotate_sessions(request, response, c, u):
    c.execute(sessions.delete().where(sessions.c.owner == u))
    issue_session(request, response, c, u)


@app.post("/api/account/mfa/start")
@limit.limit("5/minute")
def start_mfa(request: Request, c: DB, u: User, data: CurrentPassword):
    account = verify_current(c, u, data, request)
    return factors.setup(account, digest(request.cookies[cookie]))


@app.post("/api/account/mfa/confirm")
@limit.limit("5/minute")
def confirm_mfa(
    request: Request, response: Response, c: DB, u: User, data: ConfirmFactor
):
    account = c.execute(users.select().where(users.c.id == u).with_for_update()).one()
    identity(request, c)
    codes = factors.confirm(
        c,
        account,
        digest(request.cookies[cookie]),
        data.ticket.get_secret_value(),
        data.factor.get_secret_value().strip(),
    )
    rotate_sessions(request, response, c, u)
    return codes


@app.post("/api/account/mfa/{operation}")
@limit.limit("5/minute")
def manage_mfa(
    request: Request,
    response: Response,
    c: DB,
    u: User,
    data: CurrentPassword,
    operation: Literal["replace", "disable"],
):
    account = verify_current(c, u, data, request)
    result = factors.check(c, account, data.factor, operation)
    rotate_sessions(request, response, c, u)
    return result or {"ok": True}


@app.post("/api/account/recovery")
@limit.limit("5/minute")
def make_code(request: Request, c: DB, u: User, data: CurrentPassword):
    account = verify_current(c, u, data, request)
    factors.check(c, account, data.factor)
    token = secrets.token_urlsafe(32)
    c.execute(
        users.update()
        .where(users.c.id == u)
        .values(
            recovery_digest=digest(token), recovery_until=int(time.time()) + 90 * 86400
        )
    )
    return {"code": token}


def replace_password(request, response, c, account, password):
    new = password.get_secret_value()
    try:
        hasher.verify(account.password, new)
    except VerifyMismatchError:
        pass
    else:
        raise HTTPException(422, "Choose a different password")
    updated = c.execute(
        users.update()
        .where(
            users.c.id == account.id,
            users.c.password == account.password,
            users.c.recovery_digest == account.recovery_digest,
        )
        .values(password=hasher.hash(new), recovery_digest=None, recovery_until=None)
    )
    if updated.rowcount != 1:
        raise HTTPException(409, "Account changed. Try again.")
    c.execute(sessions.delete().where(sessions.c.owner == account.id))
    return issue_session(request, response, c, account.id)


@app.post("/api/account/password")
@limit.limit("5/minute")
def change_password(
    request: Request, response: Response, c: DB, u: User, data: PasswordChange
):
    account = verify_current(c, u, data, request)
    factors.check(c, account, data.factor)
    return replace_password(request, response, c, account, data.password)


@app.post("/api/account/reset")
@limit.limit("5/minute")
def reset_password(request: Request, response: Response, c: DB, data: Recovery):
    account = c.execute(
        users.select()
        .where(
            users.c.username == data.username.lower(),
            users.c.suspended.is_(False),
            users.c.recovery_digest == digest(data.code.get_secret_value().strip()),
            users.c.recovery_until > time.time(),
        )
        .with_for_update()
    ).first()
    if not account:
        raise HTTPException(403, "Invalid or expired recovery code")
    factors.check(c, account, data.factor)
    return replace_password(request, response, c, account, data.password)


@app.post("/api/sessions/{sid}/revoke")
def revoke_session(sid: int, c: DB, u: User, request: Request):
    result = c.execute(
        sessions.delete().where(
            sessions.c.owner == u,
            sessions.c.id == sid,
            sessions.c.digest != digest(request.cookies.get(cookie, "")),
        )
    )
    if not result.rowcount:
        raise HTTPException(404, "Other session unavailable")
    return {"ok": True}


class Profile(BaseModel):
    display: Text


@app.post("/api/profile")
def profile(data: Profile, c: DB, u: User):
    c.execute(users.update().where(users.c.id == u).values(display=data.display))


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


@app.post("/api/pcs")
def save(data: Build, c: DB, u: User, pc: int | None = None):
    if pc is None:
        pc = c.execute(pcs.insert().values(owner=u)).inserted_primary_key[0]
    elif not c.scalar(s.select(pcs.c.id).where(pcs.c.owner == u, pcs.c.id == pc)):
        raise HTTPException(404)
    version = c.execute(
        versions.insert().values(pc=pc, spec=data.model_dump())
    ).inserted_primary_key[0]
    return {"pc": pc, "version": version}


class Game(BaseModel):
    title: Text
    url: str = Field(default="", max_length=2048)
    category: str = Field(default="", max_length=100)

    @field_validator("url")
    @classmethod
    def safe_url(cls, value):
        if not value:
            return ""
        url = HttpUrl(value)
        if url.scheme != "https" or url.username or url.password:
            raise ValueError("Use HTTPS without credentials")
        return str(url)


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


@app.post("/api/admin/users/{target}/{action}")
@limit.limit("5/minute")
def manage_user(
    request: Request,
    target: int,
    action: Literal["promote", "demote", "suspend", "restore"],
    data: CurrentPassword,
    c: DB,
    u: Admin,
):
    if target == u:
        raise HTTPException(409, "You cannot modify your own access")
    locked = c.execute(
        users.select()
        .where(users.c.id.in_([u, target]))
        .order_by(users.c.id)
        .with_for_update()
    ).all()
    if len(locked) != 2:
        raise HTTPException(404, "Account unavailable")
    actor = verify_current(c, u, data, request)
    if not actor.admin or actor.suspended:
        raise HTTPException(403, "Administrator required")
    factors.check(c, actor, data.factor)
    member = next(r for r in locked if r.id == target)
    if action in ("suspend", "restore"):
        if member.suspended == (action == "suspend"):
            raise HTTPException(409, "Account status already changed")
        change = {"suspended": action == "suspend"}
    else:
        if member.admin == (action == "promote") or member.suspended:
            raise HTTPException(409, "Refresh the account list before changing access")
        change = {"admin": action == "promote"}
    c.execute(users.update().where(users.c.id == target).values(**change))
    c.execute(sessions.delete().where(sessions.c.owner == target))
    log_action(c, u, "user." + action, target)
    return {"ok": True}


def key(title):
    return " ".join(title.casefold().split())


def create_game(c, u, data, publish=False):
    k = key(data.title)
    if c.scalar(s.select(games.c.id).where(games.c.global_key == k)):
        raise HTTPException(409, "Already in the global library")
    try:
        return c.execute(
            games.insert().values(
                owner=u,
                **data.model_dump(),
                status="global" if publish else "pending",
                global_key=k if publish else None,
            )
        ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(409, "Game already saved")


@app.post("/api/games")
def add_game(data: Game, c: DB, u: User):
    return create_game(c, u, data)


@app.post("/api/admin/games")
def publish_game(data: Game, c: DB, u: Admin):
    gid = create_game(c, u, data, True)
    log_action(c, u, "game.publish", gid)
    return gid


@app.post("/api/admin/import")
def import_games(
    data: Annotated[list[Game], Field(min_length=1, max_length=200)], c: DB, u: Admin
):
    existing = set(
        c.scalars(s.select(games.c.global_key).where(games.c.global_key.is_not(None)))
    )
    added = 0
    for item in data:
        k = key(item.title)
        if k not in existing:
            gid = create_game(c, u, item, True)
            log_action(c, u, "game.import", gid)
            existing.add(k)
            added += 1
    return {"added": added, "skipped": len(data) - added}


@app.post("/api/admin/games/{gid}/{action}")
def review(gid: int, action: Literal["approve", "decline"], c: DB, u: Admin):
    pending = (games.c.id == gid) & (games.c.status == "pending")
    title = c.scalar(s.select(games.c.title).where(pending))
    if not title:
        raise HTTPException(404, "No pending submission")
    approve = action == "approve"
    try:
        changed = c.execute(
            games.update()
            .where(pending)
            .values(
                status="global" if approve else "private",
                global_key=key(title) if approve else None,
            )
        )
    except s.exc.IntegrityError:
        raise HTTPException(409, "Already published. Keep this copy private.")
    if not changed.rowcount:
        raise HTTPException(409, "Already reviewed")
    log_action(c, u, "game." + action, gid)
    return {"ok": True}


class Result(BaseModel):
    version: int
    game: int
    fps: float = Field(gt=0, le=10000)
    preset: Text
    source: Text
    kind: Literal["Estimate", "Reported measurement"]


@app.post("/api/results")
def record(data: Result, c: DB, u: User):
    if not c.scalar(
        s.select(versions.c.id)
        .join(pcs)
        .where(versions.c.id == data.version, pcs.c.owner == u)
    ) or not c.scalar(
        s.select(games.c.id).where(games.c.id == data.game, visible_games(u))
    ):
        raise HTTPException(404)
    return c.execute(results.insert().values(**data.model_dump())).inserted_primary_key[
        0
    ]


@app.get("/api/dashboard")
def dashboard(c: DB, u: User, request: Request):
    def rows(query):
        return [dict(row) for row in c.execute(query).mappings()]

    game_fields = s.select(
        games.c.id, games.c.title, games.c.status, games.c.url, games.c.category
    )
    admin = is_admin(c, u)
    return {
        "admin": admin,
        "members": rows(
            s.select(
                users.c.id,
                users.c.username,
                users.c.admin,
                users.c.suspended,
                (users.c.id == u).label("self"),
            ).order_by(users.c.username)
        )
        if admin
        else [],
        "audit": rows(
            s.select(
                audit.c.id,
                users.c.username,
                audit.c.event,
                audit.c.target,
                audit.c.created,
            )
            .join(users)
            .order_by(audit.c.id.desc())
            .limit(100)
        )
        if admin
        else [],
        "benchmarks": rows(
            s.select(
                benchmarks.c.id,
                benchmarks.c.details,
                benchmarks.c.created,
                benchmarks.c.withdrawn,
            ).order_by(benchmarks.c.id.desc())
        )
        if admin
        else [],
        "mfa": c.scalar(s.select(users.c.mfa.is_not(None)).where(users.c.id == u)),
        "mfaAvailable": bool(os.getenv("MFA_KEY")),
        "recoveryUntil": c.scalar(
            s.select(users.c.recovery_until).where(users.c.id == u)
        ),
        "sessions": rows(
            s.select(
                sessions.c.id,
                sessions.c.device,
                sessions.c.expires,
                (sessions.c.digest == digest(request.cookies.get(cookie, ""))).label(
                    "current"
                ),
            )
            .where(sessions.c.owner == u, sessions.c.expires > time.time())
            .order_by(sessions.c.expires.desc())
        ),
        "pending": rows(
            game_fields.where(games.c.status == "pending").order_by(games.c.id)
        )
        if admin
        else [],
        "display": c.scalar(s.select(users.c.display).where(users.c.id == u)),
        "versions": rows(
            versions.select()
            .join(pcs)
            .where(pcs.c.owner == u)
            .order_by(versions.c.id.desc())
        ),
        "games": rows(game_fields.where(visible_games(u)).order_by(games.c.title)),
        "results": rows(
            results.select()
            .join(versions, results.c.version == versions.c.id)
            .join(pcs, versions.c.pc == pcs.c.id)
            .where(pcs.c.owner == u)
            .order_by(results.c.id.desc())
        ),
        "hardware": rows(hardware.select()),
    }


Preset = Literal["Low", "Medium", "High", "Ultra"]


def signature(spec):
    return digest(json.dumps(predictions.hardware_key(spec)))


def validate_spec(spec):
    for field in ("cpu", "gpu"):
        if not re.search(r"\d{3,}|\bm[1-9]\b", spec[field], re.IGNORECASE):
            raise HTTPException(
                422,
                "Edit the PC and enter the full " + field.upper() + " model number.",
            )
    if not re.search(r"\d", spec["memory"]) or not re.search(r"\d", spec["resolution"]):
        raise HTTPException(
            422, "Enter the RAM capacity and display resolution in your PC profile."
        )


class Reference(BaseModel):
    game: int
    cpu: Text
    gpu: Text
    memory: Text
    resolution: Text
    preset: Preset
    fps: float = Field(gt=0, le=2000)
    source: HttpUrl
    published: date
    method: Text
    native: Literal["confirmed"]


@app.post("/api/admin/benchmarks")
def publish_reference(data: Reference, c: DB, u: Admin):
    if not c.scalar(
        s.select(games.c.id).where(games.c.id == data.game, games.c.status == "global")
    ):
        raise HTTPException(404, "Choose a global game")
    if (
        data.published > datetime.now(UTC).date()
        or data.source.scheme != "https"
        or data.source.username
        or data.source.password
    ):
        raise HTTPException(422, "Check the source URL and publication date")
    details = data.model_dump(mode="json")
    validate_spec(details)
    sig = signature(details)
    unique = digest(
        json.dumps([data.game, sig, data.preset, str(data.source).split("#")[0]])
    )
    try:
        inserted = c.execute(
            benchmarks.insert().values(
                game=data.game,
                reviewer=u,
                signature=sig,
                details=details,
                active_key=unique,
                created=int(time.time()),
            )
        )
    except s.exc.IntegrityError:
        raise HTTPException(
            409, "This source already covers that game and configuration"
        )
    log_action(c, u, "benchmark.publish", inserted.inserted_primary_key[0])
    return {"ok": True}


@app.post("/api/admin/benchmarks/{bid}/withdraw")
def withdraw_reference(bid: int, c: DB, u: Admin):
    changed = c.execute(
        benchmarks.update()
        .where(benchmarks.c.id == bid, benchmarks.c.active_key.is_not(None))
        .values(active_key=None, withdrawn=int(time.time()), withdrawn_by=u)
    )
    if not changed.rowcount:
        raise HTTPException(404, "Active source unavailable")
    log_action(c, u, "benchmark.withdraw", bid)
    return {"ok": True}


def matches(c, spec):
    return [
        r.details
        for r in c.execute(
            s.select(benchmarks.c.details)
            .where(
                benchmarks.c.signature == signature(spec),
                benchmarks.c.active_key.is_not(None),
            )
            .order_by(benchmarks.c.created.desc())
        )
    ]


class EstimateRequest(BaseModel):
    version: int
    game: int | None = None
    preset: Preset = "High"


def owned(version, u, c):
    spec = c.scalar(
        s.select(versions.c.spec)
        .join(pcs)
        .where(versions.c.id == version, pcs.c.owner == u)
    )
    if not spec:
        raise HTTPException(404, "Build unavailable")
    return spec


@app.get("/api/estimates/{version}")
def estimates_for(version: int, c: DB, u: User):
    spec = owned(version, u, c)
    rows = c.execute(
        estimates.select().where(estimates.c.version == version)
    ).mappings()
    library = c.execute(
        s.select(games.c.id, games.c.title).where(visible_games(u))
    ).mappings()
    return {
        "enabled": predictions.enabled(),
        "items": [dict(row) for row in rows],
        "matches": matches(c, spec),
        "community": community.estimates(spec, library),
    }


@app.get("/api/method")
def method(u: User):
    return community.method()


@app.post("/api/estimates")
def estimate(data: EstimateRequest, c: DB, u: User):
    spec = owned(data.version, u, c)
    validate_spec(spec)
    if not predictions.enabled():
        raise HTTPException(503, "AI estimates are disabled")
    # Serialize quota checks per account on PostgreSQL.
    c.scalar(s.select(users.c.id).where(users.c.id == u).with_for_update())
    t = int(time.time())
    target = s.select(games.c.id).where(visible_games(u))
    if data.game is not None:
        target = target.where(games.c.id == data.game)
    ids = set(c.scalars(target))
    if not ids:
        raise HTTPException(404, "Game unavailable")
    ids.difference_update(
        r["game"] for r in matches(c, spec) if r["preset"] == data.preset
    )
    if data.game is None:
        # Library requests keep AI for games without player reports. Selecting one
        # game still asks for a second opinion.
        rows = c.execute(
            s.select(games.c.id, games.c.title).where(games.c.id.in_(ids))
        ).all()
        ids.difference_update(
            r.id for r in rows if community.estimate(spec, r.title, data.preset)
        )
    existing = c.execute(
        estimates.select().where(
            estimates.c.version == data.version,
            estimates.c.preset == data.preset,
            estimates.c.game.in_(ids),
        )
    ).all()
    retry = []
    for row in existing:
        ids.discard(row.game)
        if (row.state == "failed" and row.updated <= t - 60) or (
            row.state in ("ready", "unknown") and row.prediction.get("revision") != 2
        ):
            retry.append(row)
    count = len(ids) + len(retry)
    if count:
        recent = c.scalar(
            s.select(s.func.count())
            .select_from(estimates)
            .join(versions)
            .join(pcs)
            .where(pcs.c.owner == u, estimates.c.updated >= t - 3600)
        )
        if recent + count > 240:
            raise HTTPException(
                429, "Limit of 240 games per hour. Try a smaller selection later."
            )
        values = {
            "state": "queued",
            "updated": t,
            "model": os.getenv("LLM_MODEL") or "auto",
            "prediction": {},
        }
        for row in retry:
            changes = values.copy()
            if row.state == "ready":
                changes["previous"] = {
                    "prediction": row.prediction,
                    "updated": row.updated,
                    "model": row.model,
                }
            c.execute(
                estimates.update().where(estimates.c.id == row.id).values(**changes)
            )
        if ids:
            c.execute(
                estimates.insert(),
                [
                    dict(version=data.version, game=g, preset=data.preset, **values)
                    for g in sorted(ids)
                ],
            )
    return {"queued": count}


@app.get("/api/health")
def health(c: DB):
    c.execute(s.select(users.c.id).limit(1))
    return {"ok": True}


if os.path.isdir("web/dist"):
    app.mount("/", StaticFiles(directory="web/dist", html=True))
