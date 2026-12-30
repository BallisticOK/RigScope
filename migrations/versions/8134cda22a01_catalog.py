"""Game publication and account permissions."""

import sqlalchemy as sa
from alembic import op

revision = "8134cda22a01"
down_revision = "930a25e0d56f"


def upgrade():
    op.add_column(
        "users",
        sa.Column("admin", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    for name, default in [("url", ""), ("category", ""), ("status", "private")]:
        op.add_column(
            "games",
            sa.Column(name, sa.String(), nullable=False, server_default=default),
        )
    op.add_column("games", sa.Column("global_key", sa.String()))
    op.create_index("uq_games_global_key", "games", ["global_key"], unique=True)


def downgrade():
    raise RuntimeError(
        "Restore a pre-upgrade backup to preserve catalog and permissions"
    )
