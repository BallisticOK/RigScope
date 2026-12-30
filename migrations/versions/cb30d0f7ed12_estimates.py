"""Private AI estimates separate from the manual journal."""

import sqlalchemy as sa
from alembic import op

revision = "cb30d0f7ed12"
down_revision = "8134cda22a01"


def upgrade():
    op.create_table(
        "estimates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "version",
            sa.Integer(),
            sa.ForeignKey("versions.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "game", sa.Integer(), sa.ForeignKey("games.id"), nullable=False, index=True
        ),
        sa.Column("preset", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("updated", sa.BigInteger(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("prediction", sa.JSON(), nullable=False),
        sa.UniqueConstraint("version", "game", "preset"),
    )
    op.create_index("ix_estimates_queue", "estimates", ["state", "updated"])


def downgrade():
    op.drop_table("estimates")
