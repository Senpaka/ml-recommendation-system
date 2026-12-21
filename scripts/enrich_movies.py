import argparse
from itertools import batched
from typing import Any

from requests.exceptions import HTTPError
from sqlalchemy import create_engine, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from core.database.models.movie_metadata import MovieMetadata, TrailerLinks
from core.database.models.movie_translations import MovieTranslation
from core.database.queries import get_loaded_metadata, get_tmdb_ids
from core.settings import get_settings
from services.metadata_service.schemas import MovieDetailsResult
from services.metadata_service.tmdb_client import TMDBClient

SUPPORTED_LANGUAGES = {"en-US", "ru-RU"}


def prepare_metadata_row(details: MovieDetailsResult) -> dict[str, Any]:
    data = details.model_dump(
        include={
            "backdrop_path",
            "original_title",
            "popularity",
            "release_date",
            "runtime",
            "status",
            "vote_average",
            "vote_count",
        }
    )

    data["tmdb_id"] = details.id

    return data


def prepare_trailer_rows(details: MovieDetailsResult) -> list[dict[str, Any]]:
    if details.videos is None:
        return []

    result = []

    for video in details.videos.results:
        trailer_data = video.model_dump(
            include={
                "iso_639_1",
                "name",
                "key",
                "site",
                "size",
                "type",
                "official",
                "published_at",
            }
        )
        trailer_data["tmdb_id"] = details.id

        result.append(trailer_data)

    return result


def prepare_translations_rows(details: MovieDetailsResult) -> list[dict[str, Any]]:
    result = [
        {
            "tmdb_id": details.id,
            "language": "en-US",
            "title": details.title or details.original_title,
            "overview": details.overview,
            "tagline": details.tagline or None,
            "poster_path": details.poster_path,
        }
    ]

    if details.translations is None:
        return result

    for translation in details.translations.translations:
        language = f"{translation.iso_639_1}-{translation.iso_3166_1}"

        if language not in SUPPORTED_LANGUAGES or language == "en-US":
            continue

        data = translation.data.model_dump(
            include={
                "title",
                "overview",
                "tagline",
            }
        )

        data["tmdb_id"] = details.id
        data["language"] = language
        data["poster_path"] = None
        data["title"] = (
            translation.data.title
            or details.original_title
            or details.title
        )

        result.append(data)

    return result


def upsert_metadata(session: Session, metadata_rows: list[dict[str, Any]]) -> None:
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

    session.execute(stmt)


def upsert_trailers(session: Session, trailers_rows: list[dict[str, Any]]) -> None:
    if not trailer_rows:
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

    session.execute(stmt)


def upsert_translations(session: Session, languages_rows: list[dict[str, Any]]) -> None:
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

    session.execute(stmt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Enrich movie metadata from TMDB")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--limit", type=int)
    scope.add_argument("--all", action="store_true")

    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()

    if args.batch_size <= 0:
        parser.error("--batch-size must be positive")

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")

    engine = create_engine(get_settings().database_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine)

    loaded_movies = []

    with SessionLocal.begin() as session:
        if not args.update:
            loaded_movies = get_loaded_metadata(session=session)

        tmdb_ids = get_tmdb_ids(session=session, loaded=loaded_movies)

    if args.limit:
        tmdb_ids = tmdb_ids[: args.limit]

    with TMDBClient() as client:
        for i, batch in enumerate(
            batched(tmdb_ids, args.batch_size, strict=False), start=1
        ):
            metadata_rows = []
            trailer_rows = []
            translation_rows = []

            for tmdb_id in batch:
                try:
                    details = client.get_movie_details(tmdb_id=tmdb_id)
                except HTTPError as exc:
                    if exc.response is not None and exc.response.status_code == 404:
                        print(f"Movie {tmdb_id} not found")
                        continue
                    raise

                metadata_rows.append(prepare_metadata_row(details=details))
                trailer_rows.extend(prepare_trailer_rows(details=details))
                translation_rows.extend(prepare_translations_rows(details=details))

            with SessionLocal.begin() as session:
                upsert_metadata(session=session, metadata_rows=metadata_rows)
                upsert_translations(session=session, languages_rows=translation_rows)
                upsert_trailers(session=session, trailers_rows=trailer_rows)

            print(
                f"[batch #{i}] готов: movies={len(metadata_rows)} trailers={len(trailer_rows)}"
            )
