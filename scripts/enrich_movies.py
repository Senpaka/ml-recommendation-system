import argparse
from itertools import batched
from typing import Any

from requests.exceptions import HTTPError

from core.database.repositories.metadata import MetadataRepository
from core.database.session import LocalSession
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
            translation.data.title or details.original_title or details.title
        )

        result.append(data)

    return result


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

    loaded_movies = []

    with LocalSession.begin() as session:
        repository = MetadataRepository(session=session)
        if not args.update:
            loaded_movies = repository.get_loaded_metadata()

        tmdb_ids = repository.get_tmdb_ids(loaded=loaded_movies)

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

            with LocalSession.begin() as session:
                repository = MetadataRepository(session=session)
                repository.upsert_metadata(metadata_rows=metadata_rows)
                repository.upsert_translations(languages_rows=translation_rows)
                repository.upsert_trailers(trailers_rows=trailer_rows)

            print(
                f"[batch #{i}] готов: movies={len(metadata_rows)} trailers={len(trailer_rows)}"
            )
