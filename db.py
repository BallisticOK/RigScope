import os

import sqlalchemy as s

engine = s.create_engine(
    os.getenv("DATABASE_URL", "sqlite:///rigscope.db"), pool_pre_ping=True
)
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
)
sessions = table(
    "sessions",
    ref("owner", "users"),
    field("digest", unique=True),
    field("expires", s.BigInteger),
    field("device", server_default="Browser"),
)
pcs = table("pcs", ref("owner", "users"))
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
)

audit = table(
    "audit",
    ref("actor", "users"),
    field("event"),
    field("target", s.Integer),
    field("created", s.BigInteger),
)
