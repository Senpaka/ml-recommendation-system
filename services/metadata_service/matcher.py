import re
import unicodedata

from services.metadata_service.schemas import MovieSearchItem
from services.metadata_service.tmdb_client import TMDBClient


class MovieMatcher:
    TITLE_WEIGHT = 0.8
    YEAR_WEIGHT = 0.2

    @staticmethod
    def normalize_title(title: str) -> str:
        norm_title = title.replace("-", " ")
        norm_title = unicodedata.normalize("NFKD", norm_title).casefold()
        norm_title = re.sub(r"[^\w\s]", "", norm_title)

        return " ".join(norm_title.split())

    def match(
        self,
        title: str,
        release_year: int | None,
        candidates: list[MovieSearchItem],
        threshold: float = 0.9,
    ) -> MovieSearchItem | None:
        if not candidates:
            return None

        norm_title = self.normalize_title(title)

        results = []

        for movie in candidates:

            tmdb_year = None if movie.release_date is None else movie.release_date.year
            tmdb_title = self.normalize_title(movie.title)

            score = self.calculate_score(
                title=norm_title,
                release_year=release_year,
                tmdb_title=tmdb_title,
                tmdb_year=tmdb_year,
            )

            if score > threshold:
                results.append((score, movie))

        if len(results) == 0:
            return None

        sort_res = sorted(results, key=lambda x: x[0], reverse=True)

        if len(sort_res) > 1 and sort_res[0][0] == sort_res[1][0]:
            return None

        return sort_res[0][1]

    def calculate_score(
        self,
        title: str,
        release_year: int | None,
        tmdb_title: str,
        tmdb_year: int | None,
    ) -> float:
        title_coeff = 0.0
        year_coeff = 0.0

        if release_year is None and tmdb_year is None:
            year_coeff = 0.5
        elif release_year is None or tmdb_year is None:
            year_coeff = 0
        elif release_year == tmdb_year:
            year_coeff = 1

        if title == tmdb_title:
            title_coeff = 1

        return (self.TITLE_WEIGHT * title_coeff) + (self.YEAR_WEIGHT * year_coeff)


if __name__ == "__main__":
    with TMDBClient() as client:
        movies = client.search_movie("Toy ", 1995)

        matcher = MovieMatcher()

        movie = matcher.match("Toy-story", 1995, movies.results)

        print(movie)
