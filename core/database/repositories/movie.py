from typing import TypedDict

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from core.database.models.movies import Genre, Movie
from core.database.models.rating import Rating


class MovieMetadataType(TypedDict):
    release_year: int | None
    genres: list[str]
    average_rating: float | None
    ratings_count: int


class MovieInfo(MovieMetadataType):
    movie_id: int
    title: str
    rating_dist: list[int]


class MovieRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_movie_info(self, movie_id: int) -> MovieInfo | None:

        dist = (
            select(Rating.rating, func.count(Rating.rating))
            .where(Rating.movie_id == movie_id)
            .group_by(Rating.rating)
        )

        stmt = (
            select(Movie).where(Movie.id == movie_id).options(joinedload(Movie.genres))
        )

        movie = self.session.scalars(stmt).unique().one_or_none()

        if movie is None:
            return None

        genres = [genre.name for genre in movie.genres]

        rating_dist = [0] * 5

        for rating, count in self.session.execute(dist):
            rating_dist[rating - 1] = count

        rating_count = sum(rating_dist)
        rating_sum = sum(
            rating * count for rating, count in enumerate(rating_dist, start=1)
        )

        rating_avg = rating_sum / rating_count if rating_count else None

        return {
            "movie_id": movie_id,
            "title": movie.title,
            "release_year": movie.release_year,
            "genres": genres,
            "average_rating": rating_avg,
            "ratings_count": rating_count,
            "rating_dist": rating_dist,
        }

    def get_movie_ids(self) -> list[int]:
        stmt = select(Movie.id).order_by(Movie.id)

        return list(self.session.scalars(stmt))

    def get_watched_movies_by_user(self, user_id: int) -> list[tuple[int, str, int]]:
        """
        Получение просмотренных фильмов для указанного пользователя.

        Args:
            user_id (int): Идентификатор пользователя
        Returns:
            До 20 последних оценок в виде кортежей (movie_id, title, rating).
        """
        stmt = (
            select(Movie.id, Movie.title, Rating.rating)
            .select_from(Rating)
            .join(Movie, Rating.movie_id == Movie.id)
            .where(Rating.user_id == user_id)
            .order_by(Rating.rated_at.desc(), Rating.id.desc())
            .limit(20)
        )

        return [
            (movie_id, title, rating)
            for movie_id, title, rating in self.session.execute(stmt)
        ]

    def get_movie_metadata(self, movie_ids: set[int]) -> dict[int, MovieMetadataType]:
        """Загружаем данные сразу для всей выдачи, включая пакетные запросы."""
        if not movie_ids:
            return {}

        stats = (
            select(
                Rating.movie_id,
                func.avg(Rating.rating).label("average"),
                func.count().label("total"),
            )
            .where(Rating.movie_id.in_(movie_ids))
            .group_by(Rating.movie_id)
            .subquery()
        )
        stmt = (
            select(
                Movie.id, Movie.release_year, Genre.name, stats.c.average, stats.c.total
            )
            .outerjoin(Movie.genres)
            .outerjoin(stats, stats.c.movie_id == Movie.id)
            .where(Movie.id.in_(movie_ids))
            .order_by(Movie.id, Genre.name)
        )
        result: dict[int, MovieMetadataType] = {}
        for movie_id, year, genre, average, total in self.session.execute(stmt):
            if movie_id not in result:
                result[movie_id] = MovieMetadataType(
                    release_year=year,
                    genres=[],
                    average_rating=float(average) if average is not None else None,
                    ratings_count=total or 0,
                )
            if genre is not None:
                result[movie_id]["genres"].append(genre)
        return result

    def get_movie_titles(self, movie_ids: list[int]) -> dict[int, str]:
        """
        Получение названий фильмов по их идентификаторам.

        Args:
            movie_ids (list[int]): Список идентификаторов фильмов

        Returns:
            dict[int, str]: Словарь названий фильмов по их ID
        """
        if not movie_ids:
            return {}

        stmt = select(Movie.id, Movie.title).where(Movie.id.in_(movie_ids))

        return {movie_id: title for movie_id, title in self.session.execute(stmt).all()}
