"""Member submissions in the review queue."""

import sqlalchemy as sa
from alembic import op

revision = "c41d7e8f5a06"
down_revision = "9b3e61d0c2a7"


def upgrade():
    with op.batch_alter_table("findings") as batch:
        batch.alter_column("run", existing_type=sa.Integer(), nullable=True)
        batch.add_column(sa.Column("submitter", sa.Integer()))
        batch.create_foreign_key(
            "fk_findings_submitter", "users", ["submitter"], ["id"]
        )
        batch.create_index("ix_findings_submitter", ["submitter"])


def downgrade():
    raise RuntimeError("Restore a pre-upgrade backup to preserve submissions")
