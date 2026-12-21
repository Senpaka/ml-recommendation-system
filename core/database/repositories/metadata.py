from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core.database.models.movie_links import MovieLinks
from core.database.models.movie_metadata import MovieMetadata, TrailerLinks
from core.database.models.movie_translations import MovieTranslation


class MetadataRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_tmdb_ids(self, loaded: list[int]) -> list[int]:
        stmt = select(MovieLinks.tmdb_id).distinct().order_by(MovieLinks.tmdb_id)

        if loaded:
            stmt = stmt.where(MovieLinks.tmdb_id.notin_(loaded))

        return list(self.session.scalars(stmt))

    def get_loaded_metadata(self) -> list[int]:
        stmt = select(MovieMetadata.tmdb_id)

        return list(self.session.scalars(stmt))

    def upsert_metadata(self, metadata_rows: list[dict[str, Any]]) -> None:
        if not metadata_rows:
            return

        stmt = insert(MovieMetadata).values(metadata_rows)

        stmt = stmt.on_conflict_do_update(
            index_elements=[MovieMetadata.tmdb_id],
            set_={
                "backdrop_path": func.coalesce(
                    stmt.excluded.backdrop_path,
                    MovieMetadata.backdrop_path,
                ),
                "original_title": func.coalesce(
                    stmt.excluded.original_title,
                    MovieMetadata.original_title,
                ),
                "popularity": func.coalesce(
                    stmt.excluded.popularity,
                    MovieMetadata.popularity,
                ),
                "release_date": func.coalesce(
                    stmt.excluded.release_date,
                    MovieMetadata.release_date,
                ),
                "runtime": func.coalesce(
                    stmt.excluded.runtime,
                    MovieMetadata.runtime,
                ),
                "status": func.coalesce(
                    stmt.excluded.status,
                    MovieMetadata.status,
                ),
                "vote_average": func.coalesce(
                    stmt.excluded.vote_average,
                    MovieMetadata.vote_average,
                ),
                "vote_count": func.coalesce(
                    stmt.excluded.vote_count,
                    MovieMetadata.vote_count,
                ),
                "updated_at": func.now(),
            },
        )

        self.session.execute(stmt)

    def upsert_trailers(self, trailers_rows: list[dict[str, Any]]) -> None:
        if not trailers_rows:
            return

        stmt = insert(TrailerLinks).values(trailers_rows)

        stmt = stmt.on_conflict_do_update(
            index_elements=[TrailerLinks.tmdb_id, TrailerLinks.site, TrailerLinks.key],
            set_={
                "iso_639_1": func.coalesce(
                    stmt.excluded.iso_639_1,
                    TrailerLinks.iso_639_1,
                ),
                "name": func.coalesce(
                    stmt.excluded.name,
                    TrailerLinks.name,
                ),
                "key": func.coalesce(
                    stmt.excluded.key,
                    TrailerLinks.key,
                ),
                "site": func.coalesce(
                    stmt.excluded.site,
                    TrailerLinks.site,
                ),
                "size": func.coalesce(
                    stmt.excluded.size,
                    TrailerLinks.size,
                ),
                "type": func.coalesce(
                    stmt.excluded.type,
                    TrailerLinks.type,
                ),
                "official": func.coalesce(
                    stmt.excluded.official,
                    TrailerLinks.official,
                ),
                "published_at": func.coalesce(
                    stmt.excluded.published_at,
                    TrailerLinks.published_at,
                ),
            },
        )

        self.session.execute(stmt)

    def upsert_translations(self, languages_rows: list[dict[str, Any]]) -> None:
        if not languages_rows:
            return

        stmt = insert(MovieTranslation).values(languages_rows)

        stmt = stmt.on_conflict_do_update(
            index_elements=[MovieTranslation.tmdb_id, MovieTranslation.language],
            set_={
                "title": func.coalesce(
                    stmt.excluded.title,
                    MovieTranslation.title,
                ),
                "overview": func.coalesce(
                    stmt.excluded.overview,
                    MovieTranslation.overview,
                ),
                "tagline": func.coalesce(
                    stmt.excluded.tagline,
                    MovieTranslation.tagline,
                ),
                "poster_path": func.coalesce(
                    stmt.excluded.poster_path,
                    MovieTranslation.poster_path,
                ),
            },
        )

        self.session.execute(stmt)
