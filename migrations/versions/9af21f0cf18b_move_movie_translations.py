"""Move existing en-US movie details into movie_translations."""

import sqlalchemy as sa
from alembic import op

revision = "9af21f0cf18b"
down_revision = "5d9e92a53ae7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("LOCK TABLE movie_metadata IN SHARE ROW EXCLUSIVE MODE")
    op.create_table(
        "movie_translations",
        sa.Column(
            "tmdb_id",
            sa.BigInteger(),
            sa.ForeignKey("movie_metadata.tmdb_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("language", sa.String(), primary_key=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("overview", sa.Text()),
        sa.Column("poster_path", sa.String()),
        sa.Column("tagline", sa.Text()),
    )
    op.execute(
        """
        INSERT INTO movie_translations (tmdb_id, language, title, overview, poster_path)
        SELECT tmdb_id, 'en-US', title, overview, poster_path FROM movie_metadata
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM movie_metadata m
                LEFT JOIN movie_translations t
                  ON t.tmdb_id = m.tmdb_id AND t.language = 'en-US'
                WHERE t.tmdb_id IS NULL
                   OR (m.title, m.overview, m.poster_path)
                      IS DISTINCT FROM (t.title, t.overview, t.poster_path)
            ) THEN
                RAISE EXCEPTION 'Incomplete movie translation backfill';
            END IF;
        END $$;
        """
    )
    for column in ("title", "overview", "poster_path"):
        op.drop_column("movie_metadata", column)


def downgrade() -> None:
    # The old schema cannot store additional locales or taglines.
    op.execute(
        "LOCK TABLE movie_metadata, movie_translations IN SHARE ROW EXCLUSIVE MODE"
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM movie_translations
                WHERE language <> 'en-US' OR tagline IS NOT NULL
            ) THEN
                RAISE EXCEPTION 'Downgrade would discard translations or taglines';
            END IF;
        END $$;
        """
    )
    op.add_column("movie_metadata", sa.Column("title", sa.String()))
    op.add_column("movie_metadata", sa.Column("overview", sa.Text()))
    op.add_column("movie_metadata", sa.Column("poster_path", sa.String()))
    op.execute(
        """
        UPDATE movie_metadata m
        SET title = t.title, overview = t.overview, poster_path = t.poster_path
        FROM movie_translations t
        WHERE m.tmdb_id = t.tmdb_id AND t.language = 'en-US'
        """
    )
    op.alter_column("movie_metadata", "title", nullable=False)
    op.drop_table("movie_translations")
