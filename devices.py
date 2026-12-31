"""Pairing and hardware reports from the Windows companion app.

A signed-in user creates a short-lived code. The app trades it once for its own
credential, which can only report hardware for that one PC. Later changes wait until
the owner says whether they are an upgrade or a different PC.
"""

import secrets
import time
from typing import Annotated, Literal

import sqlalchemy as s
from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

import notices
from core import DB, Text, User, digest, limit, log_action
from db import devices, pcs, users, versions
from portability import Build, Parts

router = APIRouter()
MINUTES = 15
MOST = 20
# Drivers, Windows builds and display modes change often and are not upgrades.
WATCHED = ("cpu", "gpu", "memory", "storage", "motherboard")


class Hardware(BaseModel):
    cpu: Text
    gpu: Text
    memory: Text
    storage: Text
    motherboard: Text
    resolution: Text
    parts: Parts = Parts()


Agent = Annotated[str, StringConstraints(pattern=r"^\d{1,3}\.\d{1,3}\.\d{1,3}$")]


class Pair(BaseModel):
    pc: int | None = None
    name: Text = "Main PC"


class Enroll(BaseModel):
    code: str = Field(min_length=20, max_length=64)
    agent: Agent
    hardware: Hardware


class Sync(BaseModel):
    agent: Agent
    hardware: Hardware


def latest(c, pc):
    return c.scalar(
        s.select(versions.c.spec)
        .where(versions.c.pc == pc)
        .order_by(versions.c.id.desc())
        .limit(1)
    )


def store(c, owner, pc, name, hardware):
    """Save detected hardware as a new version, keeping details typed by hand."""
    old = latest(c, pc) if pc else None
    base = old or {"name": name, "status": "Current", "notes": ""}
    parts = {**base.get("parts", {}), **hardware["parts"]}
    # A sensor that reports nothing now must not leave the previous part's value.
    for k in ("vram_gb", "gpu_driver", "other_gpus", "ram_type", "ram_mhz"):
        if k not in hardware["parts"]:
            parts.pop(k, None)
    if old and old["memory"] != hardware["memory"]:
        for k in ("ram_timings", "ram_channels"):
            parts.pop(k, None)
    spec = Build.model_validate({**base, **hardware, "parts": parts}).model_dump()
    if spec == old:
        return pc
    if not pc:
        pc = c.execute(pcs.insert().values(owner=owner)).inserted_primary_key[0]
    c.execute(versions.insert().values(pc=pc, spec=spec))
    return pc


@router.post("/api/devices/pair")
@limit.limit("10/minute")
def pair(request: Request, data: Pair, c: DB, u: User):
    # Serialize per account so the device limit holds.
    c.scalar(s.select(users.c.id).where(users.c.id == u).with_for_update())
    name, t = data.name, int(time.time())
    if data.pc is not None:
        if not c.scalar(
            s.select(pcs.c.id).where(pcs.c.id == data.pc, pcs.c.owner == u)
        ):
            raise HTTPException(404, "PC unavailable")
        name = latest(c, data.pc)["name"]
    # Only one unused code exists at a time.
    c.execute(devices.delete().where(devices.c.owner == u, devices.c.digest.is_(None)))
    count = s.select(s.func.count()).select_from(devices).where(devices.c.owner == u)
    if c.scalar(count) >= MOST:
        raise HTTPException(409, "Remove a device before connecting another")
    code = secrets.token_urlsafe(18)
    did = c.execute(
        devices.insert().values(
            owner=u,
            pc=data.pc,
            name=name,
            code=digest(code),
            created=t,
            expires=t + MINUTES * 60,
        )
    ).inserted_primary_key[0]
    log_action(c, u, "device.pair", did)
    return {"code": code, "minutes": MINUTES}


@router.post("/api/agent/enroll")
@limit.limit("10/minute")
def enroll(request: Request, data: Enroll, c: DB):
    t, token = int(time.time()), secrets.token_urlsafe(32)
    row = c.execute(
        s.select(devices)
        .join(users)
        .where(
            devices.c.code == digest(data.code),
            devices.c.expires > t,
            users.c.suspended.is_(False),
        )
    ).first()
    if not row:
        raise HTTPException(
            403, "This link has expired or was already used. Create a new one."
        )
    hardware = data.hardware.model_dump()
    used = c.execute(
        devices.update()
        .where(devices.c.id == row.id, devices.c.code == row.code)
        .values(
            code=None,
            digest=digest(token),
            agent=data.agent,
            seen=t,
            hardware=hardware,
        )
    )
    if not used.rowcount:
        raise HTTPException(409, "This link was just used")
    pc = store(c, row.owner, row.pc, row.name, hardware)
    c.execute(devices.update().where(devices.c.id == row.id).values(pc=pc))
    log_action(c, row.owner, "device.enroll", row.id)
    return {"token": token, "pc": latest(c, pc)["name"]}


@router.post("/api/agent/sync")
@limit.limit("30/minute")
def sync(
    request: Request, data: Sync, c: DB, authorization: Annotated[str, Header()] = ""
):
    row = c.execute(
        s.select(devices)
        .join(users)
        .where(
            devices.c.digest == digest(authorization.removeprefix("Bearer ")),
            users.c.suspended.is_(False),
        )
    ).first()
    if not row:
        raise HTTPException(
            401, "This PC was removed from RigScope. Disconnect, then connect it again."
        )
    hardware = data.hardware.model_dump()
    changed = [k for k in WATCHED if hardware[k] != row.hardware[k]]
    c.execute(
        devices.update()
        .where(devices.c.id == row.id)
        .values(
            seen=int(time.time()),
            agent=data.agent,
            pending=hardware if changed else s.null(),
        )
    )
    if changed:
        parts = ", ".join(
            f"{k.upper() if len(k) == 3 else k} from {row.hardware[k]} to {hardware[k]}"
            for k in changed
        )
        text = f"{latest(c, row.pc)['name']} has new hardware to confirm: {parts}"
        notices.tell(c, [row.owner], "devices", f"device:{row.id}", text, "profile")
    return {"changed": changed}


@router.get("/api/devices")
def list_devices(c: DB, u: User):
    found = []
    for r in c.execute(
        devices.select()
        .where(devices.c.owner == u, devices.c.digest.is_not(None))
        .order_by(devices.c.id)
    ):
        moved = {
            k: [r.hardware[k], r.pending[k]]
            for k in WATCHED
            if r.pending and r.pending[k] != r.hardware[k]
        }
        found.append(
            {
                "id": r.id,
                "pc": r.pc,
                "name": latest(c, r.pc)["name"],
                "agent": r.agent,
                "created": r.created,
                "seen": r.seen,
                "changes": moved,
            }
        )
    return found


@router.post("/api/devices/{did}/{action}")
def act(
    did: int,
    action: Literal["upgrade", "replace", "dismiss", "remove"],
    c: DB,
    u: User,
):
    row = c.execute(
        devices.select()
        .where(devices.c.id == did, devices.c.owner == u, devices.c.digest.is_not(None))
        .with_for_update()
    ).first()
    if not row:
        raise HTTPException(404, "Device unavailable")
    if action == "remove":
        c.execute(devices.delete().where(devices.c.id == did))
        log_action(c, u, "device.remove", did)
        return {"ok": True}
    if not row.pending:
        raise HTTPException(409, "There is no change to confirm")
    pc = row.pc
    if action == "upgrade":
        store(c, u, pc, "", row.pending)
    elif action == "replace":
        name = (latest(c, pc)["name"][:150] + " (new)").strip()
        pc = store(c, u, None, name, row.pending)
    c.execute(
        devices.update()
        .where(devices.c.id == did)
        .values(hardware=row.pending, pending=s.null(), pc=pc)
    )
    log_action(c, u, "device." + action, did)
    return {"ok": True}
