from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.database.models.movie_similarities import MovieSimilarity
from core.database.models.movies import Movie
from core.database.models.rating import Rating
from core.database.models.recommendation import Recommendation


class RecommendationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_similar_movies(
        self, movie_id: int, k: int = 10
    ) -> list[tuple[int, int, float, str]]:
        stmt = (
            select(
                MovieSimilarity.similar_movie_id,
                MovieSimilarity.position,
                MovieSimilarity.similarity,
                Movie.title,
            )
            .select_from(Movie)
            .join(MovieSimilarity, MovieSimilarity.similar_movie_id == Movie.id)
            .where(MovieSimilarity.movie_id == movie_id)
            .order_by(MovieSimilarity.position)
            .limit(k)
        )

        return [
            (similar_movie_id, position, similarity, title)
            for similar_movie_id, position, similarity, title in self.session.execute(
                stmt
            )
        ]

    def get_recommendations_for_users(
        self, user_ids: list[int], k: int = 20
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

        for user_id, movie_id, score, title in self.session.execute(stmt):
            result[user_id].append((movie_id, score, title))

        return result
