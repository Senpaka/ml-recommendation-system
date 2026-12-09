import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRanker, Pool
from sqlalchemy import create_engine

from core.paths import ARTIFACTS_DIR
from src.artifacts import save_artifacts
from src.config import Config
from src.data.preprocessing import preprocess_data
from src.data.temporal_split import chronological_windows
from src.data.training_db import load_training_data_from_db
from src.features.features import add_labels, build_features
from src.inference import RecommendationPipeline
from src.metrics.metrics import ndcg_at_k, recall_at_k
from src.retrieval import RetrievalPipeline


def train(
    users: pd.DataFrame,
    movies: pd.DataFrame,
    interactions: pd.DataFrame,
    *,
    artifacts_dir: str | Path = "artifacts/current",
) -> tuple[CatBoostRanker, dict[str, int | float]]:

    config = Config()

    users_df, movies_df, interactions_df = preprocess_data(
        raw_users=users,
        raw_movies=movies,
        raw_interactions=interactions,
    )

    train_history, train_target, test_target = chronological_windows(interactions_df)
    train_df = pd.concat([train_history, train_target], ignore_index=True)

    retrieval = RetrievalPipeline(
        als_params=config.als_params,
        sim_params=config.sim_params,
        pop_params=config.pop_params,
        k_als=config.k_als,
        k_sim=config.k_sim,
        k_pop=config.k_pop,
        candidate_k=config.candidate_k,
    ).fit(train_history)

    target_users = [
        int(user_id)
        for user_id in train_target["user_id"].unique()
        if retrieval.can_personalize(user_id)
    ]

    if not target_users:
        raise ValueError("No users with positive history in the ranker training window")
    
    candidates = retrieval.make_candidates(target_users)

    if candidates.empty:
        raise ValueError("No candidates in the ranker training window")
    
    train_rank_df = add_labels(
        build_features(
            candidates, train_history, users_df, movies_df, query_prefix="train"
        ),
        train_target,
    )

    if not train_rank_df.groupby("group_id").label.nunique().gt(1).any():
        raise ValueError(
            "No candidate group with different relevance labels in training window"
        )
    
    X_train = train_rank_df.drop(columns=config.COLUMNS_TO_DROP)
    feature_columns = X_train.columns.tolist()

    train_pool = Pool(
        data=X_train,
        label=train_rank_df["label"],
        group_id=train_rank_df["group_id"],
        cat_features=config.CAT_FEATURES,
    )

    model_params = {
        "loss_function": "YetiRank",
        "eval_metric": "NDCG:top=10",
        "random_seed": 42,
        "thread_count": 6,
        "verbose": 100,
        "task_type": "GPU",
        **config.catboost_params,
    }

    model = CatBoostRanker(**model_params)
    model.fit(train_pool, use_best_model=False)

    del train_pool, X_train, train_rank_df, candidates
    
    retrieval.fit(train_df)

    pipeline = RecommendationPipeline(
        ranker=model,
        retrieval=retrieval,
        history=train_df,
        users=users_df,
        movies=movies_df,
        feature_columns=feature_columns,
        cat_features=config.CAT_FEATURES,
    )
    metrics = _evaluate_ranker(pipeline, test_target, k=10)
    del pipeline

    retrieval.fit(interactions_df)

    save_artifacts(
        directory=str(artifacts_dir),
        ranker=model,
        retrieval=retrieval,
        users=users_df,
        movies=movies_df,
        history=interactions_df,
        feature_columns=feature_columns,
        config=config,
        metrics=metrics,
    )

    return model, metrics


def _evaluate_ranker(
    pipeline: RecommendationPipeline, target: pd.DataFrame, k: int = 10
) -> dict[str, int | float]:
    
    if k <= 0:
        raise ValueError("k must be positive")

    relevant = (
        target.loc[target["rating"] >= 4]
        .groupby("user_id")["movie_id"]
        .apply(set)
        .to_dict()
    )

    if not relevant:
        raise ValueError("No positive interactions in the evaluation target")

    retrieval = pipeline.retrieval

    groups: dict[str, list[tuple[float, float]]] = {
        "warm": [],
        "cold": [],
        "popular": [],
    }

    user_ids = list(map(int, target.loc[target["rating"] >= 4, "user_id"].unique()))
    batch_size = 32

    for start in range(0, len(user_ids), batch_size):
        batch = user_ids[start : start + batch_size]
        recommendations = pipeline.recommend_batch(batch, k=k)

        for user_id in batch:
            movie_ids = [int(item["movie_id"]) for item in recommendations[user_id]]

            popular = [
                movie_id for movie_id, _ in retrieval.recommend_popular(user_id, k=k)
            ]

            group = "warm" if retrieval.can_personalize(user_id) else "cold"

            for name, predicted in ((group, movie_ids), ("popular", popular)):
                groups[name].append(
                    (
                        recall_at_k(relevant[user_id], np.asarray(predicted), k),
                        ndcg_at_k(relevant[user_id], np.asarray(predicted), k),
                    )
                )

    groups[""] = groups["warm"] + groups["cold"]

    metrics: dict[str, int | float] = {}

    for name, scores in groups.items():
        prefix = f"{name}_" if name else ""
        metrics[f"{prefix}evaluated_users"] = len(scores)

        if scores:
            recall, ndcg = np.mean(scores, axis=0)
            metrics[f"{prefix}recall@{k}"] = float(recall)
            metrics[f"{prefix}ndcg@{k}"] = float(ndcg)
            
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train recommendation model")
    parser.add_argument("--artifacts-name", type=str, default="db_experiment")
    args = parser.parse_args()

    from core.settings import get_settings

    artifacts_dir = ARTIFACTS_DIR / args.artifacts_name

    engine = create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        isolation_level="REPEATABLE READ",
    )

    try:
        with engine.connect() as connection:
            users_df, movies_df, ratings_df = load_training_data_from_db(connection)
    finally:
        engine.dispose()

    model, metrics = train(
        users_df,
        movies_df,
        ratings_df,
        artifacts_dir=artifacts_dir,
    )

    print(metrics)
