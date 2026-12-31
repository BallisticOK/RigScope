"""Shared PC access."""

import sqlalchemy as sa
from alembic import op

revision = "7ad20c94e6b1"
down_revision = "5c1f0a7be934"


def upgrade():
    op.create_table(
        "shares",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "pc", sa.Integer(), sa.ForeignKey("pcs.id"), index=True, nullable=False
        ),
        sa.Column(
            "member",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            index=True,
            nullable=False,
        ),
        sa.Column("level", sa.String(), nullable=False),
        sa.Column("created", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("pc", "member"),
    )


def downgrade():
    op.drop_table("shares")
