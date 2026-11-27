"""Remove the external IDs used by the one-time MovieLens import.

Revision ID: 8ac3b406a8de
Revises: f17b209a01c2
"""

from alembic import op

revision = "8ac3b406a8de"
down_revision = "f17b209a01c2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("uq_users_source_user_id", "users", type_="unique")
    op.drop_column("users", "source_user_id")
    op.drop_constraint("uq_movies_movielens_id", "movies", type_="unique")
    op.drop_column("movies", "movielens_id")


def downgrade() -> None:
    raise RuntimeError("Restore a backup to recover the removed MovieLens IDs.")
