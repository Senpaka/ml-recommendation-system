from typing import TypedDict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.database.models.movies import Genre, Movie
from core.database.models.rating import Rating
from core.database.models.recommendation import Recommendation
from core.database.models.users import User


def get_users_movies_from_ratings(
    session: Session, user_ids: list[int]
) -> dict[int, set[int]]:
    """
    Получение просмотренных фильмов для указанных пользователей.

    Args:
        session (Session): Сессия SQLAlchemy
        user_ids (list[int]): Список идентификаторов пользователей

    Returns:
        dict[int, set[int]]: Словарь просмотренных фильмов по ID пользователей из БД
    """
    if not user_ids:
        return {}

    stmt = select(Rating.user_id, Rating.movie_id).where(Rating.user_id.in_(user_ids))

    result = session.execute(stmt).all()

    watched_by_user: dict[int, set[int]] = {}
    for user_id, movie_id in result:
        watched_by_user.setdefault(user_id, set()).add(movie_id)

    return watched_by_user


def get_movie_titles(session: Session, movie_ids: list[int]) -> dict[int, str]:
    """
    Получение названий фильмов по их идентификаторам.

    Args:
        session (Session): Сессия SQLAlchemy
        movie_ids (list[int]): Список идентификаторов фильмов

    Returns:
        dict[int, str]: Словарь названий фильмов по их ID
    """
    if not movie_ids:
        return {}

    stmt = select(Movie.id, Movie.title).where(Movie.id.in_(movie_ids))

    return {movie_id: title for movie_id, title in session.execute(stmt).all()}


class MovieMetadata(TypedDict):
    release_year: int | None
    genres: list[str]
    average_rating: float | None
    ratings_count: int


def get_movie_metadata(
    session: Session, movie_ids: set[int]
) -> dict[int, MovieMetadata]:
    """Загружаем данные сразу для всей выдачи, включая пакетные запросы."""
    if not movie_ids:
        return {}

    # Считаем оценки до присоединения жанров, иначе каждый жанр умножит число строк.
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
        select(Movie.id, Movie.release_year, Genre.name, stats.c.average, stats.c.total)
        .outerjoin(Movie.genres)
        .outerjoin(stats, stats.c.movie_id == Movie.id)
        .where(Movie.id.in_(movie_ids))
        .order_by(Movie.id, Genre.name)
    )
    result: dict[int, MovieMetadata] = {}
    for movie_id, year, genre, average, total in session.execute(stmt):
        if movie_id not in result:
            result[movie_id] = MovieMetadata(
                release_year=year,
                genres=[],
                average_rating=float(average) if average is not None else None,
                ratings_count=total or 0,
            )
        if genre is not None:
            result[movie_id]["genres"].append(genre)
    return result


def get_watched_movies_by_user(
    session: Session, user_id: int
) -> list[tuple[int, str, int]]:
    """
    Получение просмотренных фильмов для указанного пользователя.

    Args:
        session (Session): Сессия SQLAlchemy
        user_id (int): Идентификатор пользователя
    Returns:
        set[tuple[int, str, int]]: Множество просмотренных фильмов в виде кортежей (movie_id, title, rating)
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
        (movie_id, title, rating) for movie_id, title, rating in session.execute(stmt)
    ]


def get_recommendations_for_users(
    session: Session, user_ids: list[int], k: int = 20
) -> dict[int, list[tuple[int, float, str]]]:

    already_rated = (
        select(Rating.id)
        .where(
            Rating.user_id == Recommendation.user_id,
            Rating.movie_id == Recommendation.movie_id,
        )
        .exists()
    )

    ranked = (
        select(
            Recommendation.user_id,
            Recommendation.movie_id,
            Recommendation.score,
            Movie.title,
            func.row_number()
            .over(
                partition_by=Recommendation.user_id,
                order_by=(Recommendation.position, Recommendation.id),
            )
            .label("rank"),
        )
        .select_from(Recommendation)
        .join(Movie, Recommendation.movie_id == Movie.id)
        .where(Recommendation.user_id.in_(user_ids), ~already_rated)
        .subquery()
    )

    stmt = (
        select(ranked.c.user_id, ranked.c.movie_id, ranked.c.score, ranked.c.title)
        .where(ranked.c.rank <= k)
        .order_by(ranked.c.user_id, ranked.c.rank)
    )

    result: dict[int, list[tuple[int, float, str]]] = {
        user_id: [] for user_id in user_ids
    }

    for user_id, movie_id, score, title in session.execute(stmt):
        result[user_id].append((movie_id, score, title))

    return result


def get_users_ids(session: Session) -> list[int]:
    stmt = select(User.id).distinct().order_by(User.id)

    return list(session.scalars(stmt))
