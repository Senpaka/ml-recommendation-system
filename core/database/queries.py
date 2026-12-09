from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.movies import Movie
from core.database.models.rating import Rating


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


def get_watched_movies_by_user(session: Session, user_id: int) -> list[tuple[int, str, int]]:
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
        (movie_id, title, rating)
        for movie_id, title, rating in session.execute(stmt)
    ]