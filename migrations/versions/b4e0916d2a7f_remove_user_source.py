"""Remove the import source label after the one-time MovieLens load.

Revision ID: b4e0916d2a7f
Revises: 8ac3b406a8de
"""

from alembic import op

revision = "b4e0916d2a7f"
down_revision = "8ac3b406a8de"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("users", "source")


def downgrade() -> None:
    raise RuntimeError("Restore a backup to recover the removed user source labels.")
