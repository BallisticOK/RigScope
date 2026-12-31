"""Steam sign-in and owned games."""

import sqlalchemy as sa
from alembic import op

revision = "e7a2b94c1d30"
down_revision = "c41d7e8f5a06"


def upgrade():
    op.add_column("users", sa.Column("steam_id", sa.String()))
    op.add_column("users", sa.Column("steam_name", sa.String()))
    op.add_column("users", sa.Column("steam_synced", sa.BigInteger()))
    op.create_index("uq_users_steam_id", "users", ["steam_id"], unique=True)
    op.create_table(
        "steam_logins",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("digest", sa.String(), nullable=False, unique=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("owner", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("session", sa.String()),
        sa.Column("steam", sa.String()),
        sa.Column("expires", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "apps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("app", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
    )
    op.create_index("ix_apps_state", "apps", ["state"])
    op.create_table(
        "owned",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("app", sa.BigInteger(), nullable=False),
        sa.Column("minutes", sa.BigInteger(), nullable=False),
        sa.Column("recent", sa.BigInteger(), nullable=False),
        sa.Column("played", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("owner", "app"),
    )
    op.create_index("ix_owned_owner", "owned", ["owner"])
    op.create_index("ix_owned_app", "owned", ["app"])


def downgrade():
    raise RuntimeError("Restore a pre-upgrade backup to preserve Steam accounts")
