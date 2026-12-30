"""Admin-reviewed benchmark sources and withdrawal history."""

import sqlalchemy as sa
from alembic import op

revision = "00ea817da523"
down_revision = "8bd8e4e05136"


def upgrade():
    op.add_column("estimates", sa.Column("previous", sa.JSON()))
    op.create_table(
        "benchmarks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "game", sa.Integer(), sa.ForeignKey("games.id"), index=True, nullable=False
        ),
        sa.Column(
            "reviewer",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            index=True,
            nullable=False,
        ),
        sa.Column("signature", sa.String(), index=True, nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created", sa.BigInteger(), nullable=False),
        sa.Column("active_key", sa.String(), unique=True),
        sa.Column("withdrawn", sa.BigInteger()),
        sa.Column("withdrawn_by", sa.Integer(), sa.ForeignKey("users.id")),
    )


def downgrade():
    raise RuntimeError("Restore a pre-upgrade backup to preserve review history")
