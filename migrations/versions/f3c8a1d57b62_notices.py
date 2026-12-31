"""Notifications and personal preferences."""

import sqlalchemy as sa
from alembic import op

revision = "f3c8a1d57b62"
down_revision = "e7a2b94c1d30"


def upgrade():
    op.add_column(
        "users", sa.Column("prefs", sa.JSON(), nullable=False, server_default="{}")
    )
    op.create_table(
        "notices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("mark", sa.String(), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("page", sa.String(), nullable=False),
        sa.Column("created", sa.BigInteger(), nullable=False),
        sa.Column("seen", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("owner", "key"),
    )
    op.create_index("ix_notices_owner", "notices", ["owner"])


def downgrade():
    op.drop_table("notices")
    op.drop_column("users", "prefs")
