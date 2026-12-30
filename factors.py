"""Optional authenticator enrollment and one-time verification."""

import hashlib
import json
import os
import secrets
import time

import pyotp
import segno
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from db import users


def cipher():
    try:
        return Fernet(os.environ["MFA_KEY"])
    except (KeyError, ValueError):
        raise HTTPException(
            503, "Authenticator configuration unavailable. Contact the server operator."
        )


def seal(value):
    return cipher().encrypt(json.dumps(value).encode()).decode()


def setup(account, session):
    if account.mfa:
        raise HTTPException(409, "Two-factor authentication is already enabled")
    secret = pyotp.random_base32()
    ticket = seal({"uid": account.id, "session": session, "secret": secret})
    uri = pyotp.TOTP(secret).provisioning_uri(
        name=account.username, issuer_name="RigScope"
    )
    return {
        "ticket": ticket,
        "secret": secret,
        "qr": segno.make_qr(uri).png_data_uri(scale=5),
    }


def verify_step(secret, code, previous):
    totp = pyotp.TOTP(secret)
    now = int(time.time()) // totp.interval
    for step in (now, now - 1, now + 1):
        if step > previous and totp.verify(code, for_time=step * totp.interval):
            return step
    raise HTTPException(
        403, "Invalid or already used code. Try the next authenticator code."
    )


def hashed(value):
    return hashlib.sha256(value.encode()).hexdigest()


def save(c, account, state):
    changed = c.execute(
        users.update()
        .where(users.c.id == account.id, users.c.mfa == account.mfa)
        .values(mfa=seal(state) if state else None)
    )
    if changed.rowcount != 1:
        raise HTTPException(409, "Authentication settings changed. Try again.")


def confirm(c, account, session, ticket, code):
    try:
        pending = json.loads(cipher().decrypt(ticket, ttl=600))
    except InvalidToken:
        raise HTTPException(403, "Setup expired. Start again.")
    if account.mfa or pending["uid"] != account.id or pending.get("session") != session:
        raise HTTPException(403, "Start setup again in this session")
    step = verify_step(pending["secret"], code, -1)
    state = {"uid": account.id, "secret": pending["secret"], "step": step}
    return replace_codes(c, account, state)


def replace_codes(c, account, state):
    codes = [secrets.token_hex(12) for _ in range(8)]
    state["backups"] = [hashed(code) for code in codes]
    save(c, account, state)
    return {"backups": codes}


def check(c, account, factor, action="verify"):
    if not account.mfa:
        if action != "verify":
            raise HTTPException(409, "Authenticator is not enabled")
        return None
    code = factor.get_secret_value().strip().replace(" ", "")
    if not code:
        raise HTTPException(403, "Enter an authenticator or backup code")
    try:
        state = json.loads(cipher().decrypt(account.mfa))
    except InvalidToken:
        raise HTTPException(
            503, "Cannot read authenticator settings. Contact the server operator."
        )
    if state.get("uid") != account.id or "backups" not in state:
        raise HTTPException(403, "Invalid authenticator settings")
    key = hashed(code.lower())
    if key in state["backups"]:
        state["backups"].remove(key)
    else:
        state["step"] = verify_step(state["secret"], code, state["step"])
    if action == "replace":
        return replace_codes(c, account, state)
    save(c, account, None if action == "disable" else state)
    return None
