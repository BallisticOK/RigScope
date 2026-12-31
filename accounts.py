"""Removing PCs and whole accounts.

Published games, approved results and the audit log belong to everyone, so they stay.
They point at an empty account row that nobody can sign in to.
"""

import sqlalchemy as s

import notices as news
import predictions
import research
from core import log_action
from db import (
    benchmarks,
    devices,
    estimates,
    findings,
    games,
    notices,
    owned,
    pcs,
    results,
    runs,
    sessions,
    shares,
    steam_logins,
    users,
    versions,
)

# Not allowed in a username, so nobody can hold or claim a removed account's name.
GONE = "deleted#"


def remove_pcs(c, u, ids):
    """Delete PCs with their versions, results, estimates, access and pairing."""
    if not ids:
        return
    who = c.scalar(s.select(users.c.display).where(users.c.id == u))
    for pc in ids:
        spec = c.scalar(
            s.select(versions.c.spec)
            .where(versions.c.pc == pc)
            .order_by(versions.c.id.desc())
            .limit(1)
        )
        members = c.scalars(s.select(shares.c.member).where(shares.c.pc == pc)).all()
        if spec:
            text = f"{who} deleted the shared PC {spec['name']}"
            news.tell(c, members, "sharing", f"share:{pc}", text)
    builds = s.select(versions.c.id).where(versions.c.pc.in_(ids))
    c.execute(results.delete().where(results.c.version.in_(builds)))
    c.execute(estimates.delete().where(estimates.c.version.in_(builds)))
    for table in (shares, devices, versions):
        c.execute(table.delete().where(table.c.pc.in_(ids)))
    c.execute(pcs.delete().where(pcs.c.id.in_(ids)))


def erase(c, u):
    """Remove everything personal. The caller has checked identity and permission."""
    remove_pcs(c, u, c.scalars(s.select(pcs.c.id).where(pcs.c.owner == u)).all())
    c.execute(
        findings.delete().where(
            findings.c.submitter == u, findings.c.state != "approved"
        )
    )
    c.execute(runs.update().where(runs.c.requester == u).values(requester=None))
    private = s.select(games.c.id).where(
        games.c.owner == u,
        games.c.status != "global",
        *(
            games.c.id.not_in(s.select(t.c.game))
            for t in (results, estimates, runs, findings, benchmarks)
        ),
    )
    c.execute(games.delete().where(games.c.id.in_(private)))
    for table, column in (
        (notices, notices.c.owner),
        (owned, owned.c.owner),
        (shares, shares.c.member),
        (steam_logins, steam_logins.c.owner),
        (sessions, sessions.c.owner),
    ):
        c.execute(table.delete().where(column == u))
    # Nobody is left to answer for automatic approval.
    if predictions.setting(c, "auto_owner") == u:
        research.store(c, "auto_owner", None)
    log_action(c, u, "account.delete", u)
    c.execute(
        users.update()
        .where(users.c.id == u)
        .values(
            username=f"{GONE}{u}",
            display="Deleted account",
            password="",
            admin=False,
            suspended=True,
            mfa=None,
            recovery_digest=None,
            recovery_until=None,
            steam_id=None,
            steam_name=None,
            steam_synced=None,
            prefs={},
        )
    )
