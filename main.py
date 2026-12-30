import hashlib
import os
import secrets
import time
from typing import Annotated, Literal

import sqlalchemy as s
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr, StringConstraints
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from db import engine, games, hardware, pcs, results, sessions, users, versions

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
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
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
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
        s.select(sessions.c.owner).where(
            sessions.c.digest == digest(request.cookies.get(cookie, "")),
            sessions.c.expires > time.time(),
        )
    )
    if not uid:
        raise HTTPException(401, "Sign in required")
    return uid


User = Annotated[int, Depends(identity)]


class Credentials(BaseModel):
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
        account = c.execute(users.select().where(users.c.username == name)).first()
        try:
            hasher.verify(account.password if account else dummy, password)
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid credentials")
        uid = account.id
    token = secrets.token_urlsafe(32)
    c.execute(
        sessions.delete().where(
            (sessions.c.expires <= time.time())
            | (sessions.c.digest == digest(request.cookies.get(cookie, "")))
        )
    )
    c.execute(
        sessions.insert().values(
            owner=uid, digest=digest(token), expires=int(time.time()) + 86400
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


@app.post("/api/games")
def add_game(data: Game, c: DB, u: User):
    try:
        return c.execute(
            games.insert().values(owner=u, title=data.title)
        ).inserted_primary_key[0]
    except s.exc.IntegrityError:
        raise HTTPException(409, "Game already saved")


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
        s.select(games.c.id).where(games.c.id == data.game, games.c.owner == u)
    ):
        raise HTTPException(404)
    return c.execute(results.insert().values(**data.model_dump())).inserted_primary_key[
        0
    ]


@app.get("/api/dashboard")
def dashboard(c: DB, u: User):
    def rows(query):
        return [dict(row) for row in c.execute(query).mappings()]

    return {
        "display": c.scalar(s.select(users.c.display).where(users.c.id == u)),
        "versions": rows(
            versions.select()
            .join(pcs)
            .where(pcs.c.owner == u)
            .order_by(versions.c.id.desc())
        ),
        "games": rows(games.select().where(games.c.owner == u).order_by(games.c.title)),
        "results": rows(
            results.select()
            .join(games)
            .where(games.c.owner == u)
            .order_by(results.c.id.desc())
        ),
        "hardware": rows(hardware.select()),
    }


@app.get("/api/health")
def health(c: DB):
    c.execute(s.select(users.c.id).limit(1))
    return {"ok": True}


if os.path.isdir("web/dist"):
    app.mount("/", StaticFiles(directory="web/dist", html=True))
