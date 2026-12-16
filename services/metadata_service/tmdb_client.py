from types import TracebackType
from typing import Any, Self

import requests

from core.settings import settings
from services.metadata_service.schemas import MovieDetailsResult, MovieSearchResult


class TMDBClient:
    def __init__(self) -> None:
        token = settings.tmdb_access_token

        if not token or not token.strip():
            raise ValueError("TMDB access token is not configured")

        self.token = token
        self.api = "https://api.themoviedb.org/3"
        self.session = requests.Session()

        self.session.headers["Authorization"] = f"Bearer {self.token}"
        self.session.headers["accept"] = "application/json"

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.session.close()

    def search_movie(self, title: str, release_year: int) -> MovieSearchResult:

        params = {
            "query": title,
            "language": "en-US",
            "page": "1",
            "year": release_year,
        }

        path = f"{self.api}/search/movie"

        return MovieSearchResult.model_validate(self._get(path=path, params=params))

    def get_movie_details(self, tmdb_id: int) -> MovieDetailsResult:

        params = {
            "append_to_response": "videos",
            "language": "en-US",
        }

        path = f"{self.api}/movie/{tmdb_id}"

        return MovieDetailsResult.model_validate(self._get(path=path, params=params))

    def _get(self, path: str, params: dict[str, Any], timeout: int = 10) -> Any:
        response = self.session.get(
            path,
            params=params,
            timeout=timeout,
        )

        response.raise_for_status()

        result = response.json()

        return result


if __name__ == "__main__":
    with TMDBClient() as client:
        movies = client.search_movie("Rings", 1978)

        if not movies.results:
            print("TMDB не нашел фильмов по запросу")
        else:
            print(movies)

            movie_id = movies.results[0].id
            details = client.get_movie_details(movie_id)

            print(details)
