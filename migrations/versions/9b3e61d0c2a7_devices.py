"""Companion app devices."""

import sqlalchemy as sa
from alembic import op

revision = "9b3e61d0c2a7"
down_revision = "7ad20c94e6b1"


def upgrade():
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "owner", sa.Integer(), sa.ForeignKey("users.id"), index=True, nullable=False
        ),
        sa.Column("pc", sa.Integer(), sa.ForeignKey("pcs.id"), index=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("code", sa.String(), unique=True),
        sa.Column("expires", sa.BigInteger(), nullable=False),
        sa.Column("digest", sa.String(), unique=True),
        sa.Column("agent", sa.String(), nullable=False, server_default=""),
        sa.Column("created", sa.BigInteger(), nullable=False),
        sa.Column("seen", sa.BigInteger()),
        sa.Column("hardware", sa.JSON()),
        sa.Column("pending", sa.JSON()),
    )


def downgrade():
    op.drop_table("devices")
