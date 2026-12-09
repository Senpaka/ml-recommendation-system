import logging

import numpy as np
import pandas as pd
from catboost import CatBoostRanker, Pool

from src.features.features import build_features, history_aggregates
from src.retrieval import RetrievalPipeline

logger = logging.getLogger(__name__)


class RecommendationPipeline:
    def __init__(
        self,
        *,
        ranker: CatBoostRanker,
        retrieval: RetrievalPipeline,
        history: pd.DataFrame,
        users: pd.DataFrame,
        movies: pd.DataFrame,
        feature_columns: list[str],
        cat_features: list[str],
    ) -> None:
        self.ranker = ranker
        self.retrieval = retrieval
        self.history = history
        self.users = users
        self.movies = movies
        self.feature_columns = feature_columns
        self.cat_features = cat_features
        self.aggregates = history_aggregates(history)

    def recommend(
        self,
        user_id: int,
        k: int = 10,
        exclude_ids: set[int] | None = None,
    ) -> list[dict[str, int | float]]:

        watched_by_user = {user_id: exclude_ids} if exclude_ids else {}

        return self.recommend_batch(
            user_ids=[user_id],
            k=k,
            exclude_by_user=watched_by_user,
        )[user_id]

    def recommend_batch(
        self,
        user_ids: list[int],
        k: int = 10,
        exclude_by_user: dict[int, set[int]] | None = None,
    ) -> dict[int, list[dict[str, int | float]]]:

        if k <= 0:
            logger.error("Generating is dropped. k must be positive.")
            raise ValueError("k must be positive.")

        watched_by_user = exclude_by_user or {}

        user_ids = list(dict.fromkeys(user_ids))

        results: dict[int, list[dict[str, int | float]]] = {
            user_id: [] for user_id in user_ids
        }

        if not user_ids:
            logger.warning("No one users for recommend")
            return results

        logger.debug(f"Generating recommendations: user_count={len(user_ids)}, k={k}")

        retrieval = self.retrieval
        warm_user_ids: list[int] = []

        for user_id in user_ids:
            if retrieval.can_personalize(user_id):
                warm_user_ids.append(user_id)
                continue

            logger.debug(f"Using popular recommendations: user_id={user_id}")

            recommendations = retrieval.recommend_popular(
                user_id=user_id, k=k, exclude_ids=watched_by_user.get(user_id)
            )

            results[user_id] = [
                {
                    "movie_id": int(movie_id),
                    "score": float(score),
                }
                for movie_id, score in recommendations
            ]

        if not warm_user_ids:
            return results

        logger.info(
            f"Using full pipeline recommendations: user_count={len(warm_user_ids)}"
        )

        candidates = retrieval.make_candidates(
            users=warm_user_ids, exclude_by_user=watched_by_user
        )

        if candidates.empty:
            logger.warning(
                f"No recommendations candidates: user_count={len(warm_user_ids)}"
            )
            return results

        features = build_features(
            candidates=candidates,
            history=self.history,
            df_movies=self.movies,
            df_users=self.users,
            query_prefix="inference",
            aggregates=self.aggregates,
        )

        pool = Pool(
            data=features[self.feature_columns],
            cat_features=self.cat_features,
        )

        scored = features[["user_id", "movie_id"]].copy()
        scored["score"] = self.ranker.predict(pool)

        top = (
            scored.sort_values(
                ["user_id", "score", "movie_id"], ascending=[True, False, True]
            )
            .groupby("user_id", sort=False)
            .head(k)
        )

        logger.info("Recommendations is ready.")

        for user_id_value, movie_id_value, score_value in zip(
            top["user_id"].to_numpy(dtype=np.int64),
            top["movie_id"].to_numpy(dtype=np.int64),
            top["score"].to_numpy(dtype=np.float64),
            strict=True,
        ):
            results[int(user_id_value)].append(
                {
                    "movie_id": int(movie_id_value),
                    "score": float(score_value),
                }
            )

        logger.info(
            "Recommendations ready: users=%s, personalized=%s, cold=%s",
            len(user_ids),
            len(warm_user_ids),
            len(user_ids) - len(warm_user_ids),
        )

        return results
