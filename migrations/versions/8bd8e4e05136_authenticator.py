"""Encrypted authenticator data for opted-in accounts."""

import sqlalchemy as sa
from alembic import op

revision = "8bd8e4e05136"
down_revision = "2ae395172bd1"


def upgrade():
    op.add_column("users", sa.Column("mfa", sa.String()))


def downgrade():
    raise RuntimeError("Restore a backup to avoid silently disabling enrolled factors.")
