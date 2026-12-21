from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.rating import Rating


class RatingsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_users_movies_from_ratings(self, user_ids: list[int]) -> dict[int, set[int]]:
        """
        Получение просмотренных фильмов для указанных пользователей.

        Args:
            user_ids (list[int]): Список идентификаторов пользователей

        Returns:
            dict[int, set[int]]: Словарь просмотренных фильмов по ID пользователей из БД
        """
        if not user_ids:
            return {}

        stmt = select(Rating.user_id, Rating.movie_id).where(
            Rating.user_id.in_(user_ids)
        )

        result = self.session.execute(stmt).all()

        watched_by_user: dict[int, set[int]] = {}
        for user_id, movie_id in result:
            watched_by_user.setdefault(user_id, set()).add(movie_id)

        return watched_by_user
