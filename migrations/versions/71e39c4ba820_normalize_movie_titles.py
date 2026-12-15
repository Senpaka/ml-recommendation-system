"""Normalize MovieLens titles on existing rows and subsequent imports."""

from alembic import op

revision = "71e39c4ba820"
down_revision = "26e6f881860b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        r"""
        CREATE FUNCTION normalize_movie_title(raw_title text, movie_year integer)
        RETURNS text LANGUAGE sql IMMUTABLE AS $$
            SELECT regexp_replace(
                CASE
                    WHEN movie_year BETWEEN 1000 AND 9999
                         AND right(raw_title, 6) = '(' || movie_year || ')'
                         AND btrim(left(raw_title, -6)) <> ''
                    THEN rtrim(left(raw_title, -6))
                    ELSE raw_title
                END,
                '^(.+), (The|An|A)([[:space:]]+[(].*)?$',
                '\2 \1\3'
            )
        $$
        """
    )
    # Article placement and the exact whitespace cannot be inferred on downgrade.
    op.execute("LOCK TABLE movies IN SHARE ROW EXCLUSIVE MODE")
    op.execute(
        """
        CREATE TABLE movie_title_backup_71e39c4ba820 AS
        SELECT id, title, release_year,
               normalize_movie_title(title, release_year) AS cleaned
        FROM movies
        WHERE title <> normalize_movie_title(title, release_year)
        """
    )
    op.execute(
        """
        UPDATE movies AS m SET title = b.cleaned
        FROM movie_title_backup_71e39c4ba820 AS b
        WHERE m.id = b.id
        """
    )
    op.execute(
        """
        CREATE FUNCTION normalize_imported_movie_title()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            NEW.title := normalize_movie_title(NEW.title, NEW.release_year);
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER normalize_movie_title_on_insert
        BEFORE INSERT ON movies FOR EACH ROW
        EXECUTE FUNCTION normalize_imported_movie_title()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER normalize_movie_title_on_insert ON movies")
    op.execute("DROP FUNCTION normalize_imported_movie_title()")
    op.execute("DROP FUNCTION normalize_movie_title(text, integer)")
    # Preserve edits made after the migration.
    op.execute(
        """
        UPDATE movies AS m SET title = b.title
        FROM movie_title_backup_71e39c4ba820 AS b
        WHERE m.id = b.id AND m.title = b.cleaned
          AND m.release_year IS NOT DISTINCT FROM b.release_year
        """
    )
    op.execute("DROP TABLE movie_title_backup_71e39c4ba820")
