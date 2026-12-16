import numpy as np
import pandas as pd
import pytest

from src.data.preprocessing import build_retrieval_data
from src.models.similary import SimilarityRecommender


def test_similarity_finds_co_rated_unseen_movie():
    history = pd.DataFrame(
        {
            "user_id": [20, 100, 100, 7],
            "movie_id": [500, 500, 900, 300],
            "rating": [5, 5, 5, 5],
            "timestamp": [1, 1, 2, 1],
        }
    )

    data = build_retrieval_data(history=history)
    history["user_idx"] = history.user_id.map(data.user_to_idx)

    model = SimilarityRecommender(k_neighbors=2).fit(data=data, history=history)
    results = model.recommend(data.user_to_idx[20], k=10)

    assert len(results) == 1
    assert results[0][0] == 900
    assert results[0][1] == pytest.approx(1 / np.sqrt(2))

    for idx, (neighbors, _) in model.neighbors.items():
        assert idx not in neighbors


def test_recent_seeds_and_users_without_positive_ratings():
    history = pd.DataFrame(
        {
            "user_id": [20, 20, 20, 100],
            "movie_id": [500, 900, 300, 500],
            "rating": [5, 4, 2, 1],
            "timestamp": [30, 10, 40, 20],
        }
    )

    data = build_retrieval_data(history=history)
    history["user_idx"] = history.user_id.map(data.user_to_idx)

    model = SimilarityRecommender(max_sim_seeds=1).fit(data, history)

    assert model.liked_recent[data.user_to_idx[20]] == [500]
    assert model.recommend(data.user_to_idx[100], k=10) == []


@pytest.mark.parametrize("k", [0, -1])
def test_invalid_k_is_rejected(k):
    with pytest.raises(ValueError):
        SimilarityRecommender().recommend(0, k=k)


@pytest.fixture(scope="module")
def item_model() -> SimilarityRecommender:
    # 500 и 300 понравились обоим зрителям, 900 — одному, 700 — третьему.
    history = pd.DataFrame(
        {
            "user_id": [10, 10, 10, 20, 20, 30],
            "movie_id": [500, 900, 300, 500, 300, 700],
            "rating": [5, 5, 5, 5, 5, 5],
            "timestamp": [1, 2, 3, 4, 5, 6],
        }
    )
    data = build_retrieval_data(history)
    history["user_idx"] = history.user_id.map(data.user_to_idx)
    return SimilarityRecommender(k_neighbors=3).fit(data, history)


def test_similar_movies_returns_ranked_movie_ids_and_scores(item_model):
    # Индекс 0 валиден. При большом k не добавляем сам фильм и нулевые сходства.
    assert item_model.data.movie_to_idx[500] == 0
    results = item_model.similar_movies(500, k=10)

    assert [movie_id for movie_id, _ in results] == [300, 900]
    assert [score for _, score in results] == pytest.approx([1.0, 1 / np.sqrt(2)])
    for movie_id, score in results:
        assert type(movie_id) is int
        assert type(score) is float


def test_similar_movies_limits_result_to_best_neighbor(item_model):
    assert item_model.similar_movies(300, k=1) == [(500, pytest.approx(1.0))]


def test_similar_movies_without_shared_viewers(item_model):
    assert item_model.similar_movies(700) == []


def test_similar_movies_unknown_movie(item_model):
    assert item_model.similar_movies(999) == []


@pytest.mark.parametrize("k", [0, -1])
def test_similar_movies_rejects_non_positive_k(item_model, k):
    with pytest.raises(ValueError):
        item_model.similar_movies(500, k=k)
