"""Research runs, findings, change history, settings and game details."""

import sqlalchemy as sa
from alembic import op

revision = "5c1f0a7be934"
down_revision = "13d2f743af51"


def required(name, kind=sa.String, *args, **kw):
    return sa.Column(name, kind(), *args, nullable=False, **kw)


def identifier():
    return sa.Column("id", sa.Integer(), primary_key=True)


def upgrade():
    op.add_column("games", sa.Column("store_id", sa.String()))
    op.add_column("games", required("details", sa.JSON, server_default="{}"))
    op.add_column("benchmarks", required("trust", server_default="Verified"))
    op.add_column("benchmarks", sa.Column("checked", sa.BigInteger()))
    op.create_table(
        "runs",
        identifier(),
        required("game", sa.Integer, sa.ForeignKey("games.id"), index=True),
        sa.Column("requester", sa.Integer(), sa.ForeignKey("users.id"), index=True),
        required("kind"),
        required("target"),
        required("state"),
        required("attempts", sa.Integer, server_default="0"),
        required("due", sa.BigInteger),
        required("created", sa.BigInteger),
        required("updated", sa.BigInteger),
        required("progress", server_default=""),
        sa.Column("benchmark", sa.Integer(), sa.ForeignKey("benchmarks.id")),
    )
    op.create_index("ix_runs_queue", "runs", ["state", "due"])
    op.create_table(
        "findings",
        identifier(),
        required("run", sa.Integer, sa.ForeignKey("runs.id"), index=True),
        required("game", sa.Integer, sa.ForeignKey("games.id"), index=True),
        required("state", index=True),
        required("fingerprint", unique=True),
        required("details", sa.JSON),
        required("score", sa.Integer),
        required("reasons", sa.JSON),
        required("created", sa.BigInteger),
        sa.Column("reviewer", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("reviewed", sa.BigInteger()),
    )
    op.create_table(
        "changes",
        identifier(),
        required("entity"),
        required("target", sa.Integer),
        required("changed", sa.JSON),
        required("source"),
        required("created", sa.BigInteger),
    )
    op.create_index("ix_changes_target", "changes", ["entity", "target"])
    op.create_table(
        "settings",
        identifier(),
        required("name", unique=True),
        required("value", sa.JSON),
    )


def downgrade():
    raise RuntimeError("Restore a pre-upgrade backup to preserve research history")
