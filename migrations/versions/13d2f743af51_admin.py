"""Record administrative changes and account status."""

import sqlalchemy as sa
from alembic import op

revision = "13d2f743af51"
down_revision = "00ea817da523"


def upgrade():
    op.add_column(
        "users",
        sa.Column("suspended", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "audit",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "actor", sa.Integer(), sa.ForeignKey("users.id"), index=True, nullable=False
        ),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("target", sa.Integer(), nullable=False),
        sa.Column("created", sa.BigInteger(), nullable=False),
    )


def downgrade():
    raise RuntimeError("Restore a backup to retain audit and suspension records.")
