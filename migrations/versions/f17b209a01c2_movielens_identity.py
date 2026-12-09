"""Add source identifiers and disabled dataset accounts.

Revision ID: f17b209a01c2
Revises: d44e5289d3f8
"""

import sqlalchemy as sa
from alembic import op

revision = "f17b209a01c2"
down_revision = "d44e5289d3f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("movies", sa.Column("movielens_id", sa.BigInteger(), nullable=True))
    op.create_unique_constraint("uq_movies_movielens_id", "movies", ["movielens_id"])
    op.add_column(
        "users",
        sa.Column(
            "source", sa.String(32), nullable=False, server_default=sa.text("'app'")
        ),
    )
    op.add_column("users", sa.Column("source_user_id", sa.BigInteger(), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
    )
    op.add_column("users", sa.Column("occupation", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("zip_code", sa.String(20), nullable=True))
    op.create_unique_constraint(
        "uq_users_source_user_id", "users", ["source", "source_user_id"]
    )


def downgrade() -> None:
    # Reverting with imported users would erase their provenance and login guard.
    count = (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT count(*) FROM users WHERE source <> 'app' OR is_active = false"
            )
        )
        .scalar_one()
    )
    if count:
        raise RuntimeError(
            "Cannot remove provenance while imported/inactive users exist"
        )
    op.drop_constraint("uq_users_source_user_id", "users", type_="unique")
    for column in ["zip_code", "occupation", "is_active", "source_user_id", "source"]:
        op.drop_column("users", column)
    op.drop_constraint("uq_movies_movielens_id", "movies", type_="unique")
    op.drop_column("movies", "movielens_id")
