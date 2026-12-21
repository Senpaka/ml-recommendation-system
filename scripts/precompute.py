import argparse
from itertools import batched

from sqlalchemy import delete, select

from core.database.models.recommendation import Recommendation
from core.database.models.users import User
from core.database.repositories.ratings import RatingsRepository
from core.database.repositories.user import UserRepository
from core.database.session import LocalSession
from core.paths import ARTIFACTS_DIR
from services.recommendations_service.recommendation import RecommendationService

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train recommendation model")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user-id", type=int)
    scope.add_argument("--all", action="store_true")

    parser.add_argument("--k", type=int, default=20)
    parser.add_argument("--model-version", type=str, required=True)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    if args.batch_size <= 0 or args.k <= 0:
        parser.error("error")

    artifacts_path = ARTIFACTS_DIR / args.model_version

    recommendation_service = RecommendationService.from_artifacts(artifacts_path)

    if args.all:
        with LocalSession.begin() as session:
            user_repository = UserRepository(session=session)
            user_ids = user_repository.get_users_ids()

        for i, batches in enumerate(
            batched(user_ids, args.batch_size, strict=False), start=1
        ):
            with LocalSession.begin() as session:
                ratings_repository = RatingsRepository(session=session)
                watched_by_user = ratings_repository.get_users_movies_from_ratings(
                    user_ids=list(batches)
                )

            batch_recommendations = recommendation_service.recommend_batch(
                list(batches), k=args.k, exclude_by_user=watched_by_user
            )

            with LocalSession.begin() as session:
                session.execute(
                    delete(Recommendation).where(Recommendation.user_id.in_(batches))
                )

                for user_id in batches:
                    for position, item in enumerate(
                        batch_recommendations[user_id], start=1
                    ):
                        session.add(
                            Recommendation(
                                user_id=user_id,
                                movie_id=int(item["movie_id"]),
                                position=position,
                                score=float(item["score"]),
                                model_version=args.model_version,
                            )
                        )
            print(f"[batch #{i}] готов: {len(batches)} размер пакета")
    else:
        user_id = args.user_id

        with LocalSession.begin() as session:
            existing_id = session.scalar(select(User.id).where(User.id == user_id))

            if existing_id is None:
                raise parser.error("user doesnt exist")

            ratings_repository = RatingsRepository(session=session)

            watched_ids = ratings_repository.get_users_movies_from_ratings(
                [user_id]
            ).get(user_id, set())

        recommendations = recommendation_service.recommend(
            user_id=user_id, k=args.k, exclude_ids=watched_ids
        )

        movie_ids = [int(item["movie_id"]) for item in recommendations]

        with LocalSession.begin() as session:
            session.execute(
                delete(Recommendation).where(Recommendation.user_id == user_id)
            )

            for position, item in enumerate(recommendations, start=1):
                session.add(
                    Recommendation(
                        user_id=user_id,
                        movie_id=int(item["movie_id"]),
                        position=position,
                        score=float(item["score"]),
                        model_version=args.model_version,
                    )
                )
