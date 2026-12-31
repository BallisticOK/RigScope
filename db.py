import os

import sqlalchemy as s

engine = s.create_engine(
    os.getenv("DATABASE_URL", "sqlite:///rigscope.db"), pool_pre_ping=True
)


def share_sqlite(target):
    """Make local transactions wait for each other instead of failing as locked.

    A transaction that starts by reading cannot wait for the write lock later.
    """

    @s.event.listens_for(target, "connect")
    def connect(raw, record):
        raw.isolation_level = None
        raw.execute("PRAGMA busy_timeout = 15000")

    @s.event.listens_for(target, "begin")
    def begin(c):
        c.exec_driver_sql("BEGIN IMMEDIATE")


if engine.dialect.name == "sqlite":
    share_sqlite(engine)
metadata = s.MetaData()


def table(name, *fields):
    return s.Table(name, metadata, s.Column("id", s.Integer, primary_key=True), *fields)


def field(name, t=s.String, **kw):
    return s.Column(name, t, nullable=False, **kw)


def ref(name, target):
    return field(name, s.ForeignKey(target + ".id"), index=True)


users = table(
    "users",
    field("suspended", s.Boolean, server_default=s.false()),
    field("admin", s.Boolean, server_default=s.false()),
    field("username", unique=True),
    field("password"),
    field("display"),
    s.Column("mfa", s.String),
    s.Column("recovery_digest", s.String),
    s.Column("recovery_until", s.BigInteger),
    # An empty password means the account only signs in with Steam.
    s.Column("steam_id", s.String),
    s.Column("steam_name", s.String),
    s.Column("steam_synced", s.BigInteger),
    # Muted notices and favourites. notices.change() is the only writer.
    field("prefs", s.JSON, server_default="{}"),
    s.Index("uq_users_steam_id", "steam_id", unique=True),
)
sessions = table(
    "sessions",
    ref("owner", "users"),
    field("digest", unique=True),
    field("expires", s.BigInteger),
    field("device", server_default="Browser"),
)
# One browser's attempt to sign in or connect. Removed once used.
steam_logins = table(
    "steam_logins",
    field("digest", unique=True),
    field("kind"),
    s.Column("owner", s.ForeignKey("users.id")),
    s.Column("session", s.String),
    s.Column("steam", s.String),
    field("expires", s.BigInteger),
)
# Titles found in members' Steam libraries, and what the admins decided.
apps = table(
    "apps",
    field("app", s.BigInteger, unique=True),
    field("name"),
    field("state", index=True),
)
owned = table(
    "owned",
    ref("owner", "users"),
    field("app", s.BigInteger, index=True),
    field("minutes", s.BigInteger),
    field("recent", s.BigInteger),
    field("played", s.BigInteger),
    s.UniqueConstraint("owner", "app"),
)
notices = table(
    "notices",
    ref("owner", "users"),
    field("kind"),
    field("key"),
    field("mark"),
    field("text"),
    field("page"),
    field("created", s.BigInteger),
    field("seen", s.Boolean, server_default=s.false()),
    s.UniqueConstraint("owner", "key"),
)
pcs = table("pcs", ref("owner", "users"))
shares = table(
    "shares",
    ref("pc", "pcs"),
    ref("member", "users"),
    field("level"),
    field("created", s.BigInteger),
    s.UniqueConstraint("pc", "member"),
)
versions = table(
    "versions",
    ref("pc", "pcs"),
    field("spec", s.JSON),
    field("created", s.DateTime(timezone=True), server_default=s.func.now()),
)
games = table(
    "games",
    ref("owner", "users"),
    field("title"),
    field("url", server_default=""),
    field("category", server_default=""),
    field("status", server_default="private"),
    s.Column("global_key", s.String),
    s.Column("store_id", s.String),
    field("details", s.JSON, server_default="{}"),
    s.Index("uq_games_global_key", "global_key", unique=True),
    s.UniqueConstraint("owner", "title"),
)
results = table(
    "results",
    ref("version", "versions"),
    ref("game", "games"),
    field("fps", s.Float),
    field("preset"),
    field("source"),
    field("kind"),
    field("created", s.DateTime(timezone=True), server_default=s.func.now()),
)
hardware = table("hardware", field("category"), field("model", unique=True))

estimates = table(
    "estimates",
    ref("version", "versions"),
    ref("game", "games"),
    field("preset"),
    field("state"),
    field("updated", s.BigInteger),
    field("model"),
    field("prediction", s.JSON),
    s.Column("previous", s.JSON),
    s.UniqueConstraint("version", "game", "preset"),
    s.Index("ix_estimates_queue", "state", "updated"),
)

benchmarks = table(
    "benchmarks",
    ref("game", "games"),
    ref("reviewer", "users"),
    field("signature", index=True),
    field("details", s.JSON),
    field("created", s.BigInteger),
    s.Column("active_key", s.String, unique=True),
    s.Column("withdrawn", s.BigInteger),
    s.Column("withdrawn_by", s.ForeignKey("users.id")),
    field("trust", server_default="Verified"),
    s.Column("checked", s.BigInteger),
)

audit = table(
    "audit",
    ref("actor", "users"),
    field("event"),
    field("target", s.Integer),
    field("created", s.BigInteger),
)

# Background research. A run fetches pages. A finding is one candidate measurement that
# stays out of forecasts until it is approved into benchmarks.
runs = table(
    "runs",
    ref("game", "games"),
    s.Column("requester", s.ForeignKey("users.id"), index=True),
    field("kind"),
    field("target"),
    field("state"),
    field("attempts", s.Integer, server_default="0"),
    field("due", s.BigInteger),
    field("created", s.BigInteger),
    field("updated", s.BigInteger),
    field("progress", server_default=""),
    s.Column("benchmark", s.ForeignKey("benchmarks.id")),
    s.Index("ix_runs_queue", "state", "due"),
)
findings = table(
    "findings",
    # Exactly one of these says where a finding came from.
    s.Column("run", s.ForeignKey("runs.id"), index=True),
    s.Column(
        "submitter",
        s.ForeignKey("users.id", name="fk_findings_submitter"),
        index=True,
    ),
    ref("game", "games"),
    field("state", index=True),
    field("fingerprint", unique=True),
    field("details", s.JSON),
    field("score", s.Integer),
    field("reasons", s.JSON),
    field("created", s.BigInteger),
    s.Column("reviewer", s.ForeignKey("users.id")),
    s.Column("reviewed", s.BigInteger),
)
changes = table(
    "changes",
    field("entity"),
    field("target", s.Integer),
    field("changed", s.JSON),
    field("source"),
    field("created", s.BigInteger),
    s.Index("ix_changes_target", "entity", "target"),
)
settings = table("settings", field("name", unique=True), field("value", s.JSON))

# A PC running the companion app. The code pairs once, then only the token digest is kept.
devices = table(
    "devices",
    ref("owner", "users"),
    s.Column("pc", s.ForeignKey("pcs.id"), index=True),
    field("name"),
    s.Column("code", s.String, unique=True),
    field("expires", s.BigInteger),
    s.Column("digest", s.String, unique=True),
    field("agent", server_default=""),
    field("created", s.BigInteger),
    s.Column("seen", s.BigInteger),
    s.Column("hardware", s.JSON),
    s.Column("pending", s.JSON),
)
