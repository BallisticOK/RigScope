"""Account recovery and coarse session labels."""

import sqlalchemy as sa
from alembic import op

revision = "2ae395172bd1"
down_revision = "cb30d0f7ed12"


def upgrade():
    op.add_column("users", sa.Column("recovery_digest", sa.String()))
    op.add_column("users", sa.Column("recovery_until", sa.BigInteger()))
    op.add_column(
        "sessions",
        sa.Column("device", sa.String(), nullable=False, server_default="Browser"),
    )


def downgrade():
    op.drop_column("sessions", "device")
    op.drop_column("users", "recovery_until")
    op.drop_column("users", "recovery_digest")
