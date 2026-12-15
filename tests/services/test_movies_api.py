from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from core.database.base import Base
from core.database.models import Genre, Movie, Recommendation, User
from core.database.models.rating import Rating
from services.api_service.dependencies import get_db
from services.api_service.routers.profile import router as profile_router
from services.api_service.routers.recommendations import router


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    database_url = URL.create("sqlite", database=str(tmp_path / "recommendations.db"))
    engine = create_engine(database_url, poolclass=NullPool)
    Base.metadata.create_all(engine)

    with Session(engine) as session, session.begin():
        session.add_all(
            User(
                id=user_id,
                email=f"user{user_id}@example.test",
                password_hash="unused",
                created_at=datetime(2026, 1, 1),
            )
            for user_id in (1, 2, 3, 4)
        )
        session.add_all(
            [
                Movie(id=10, title="Movie 10"),
                Movie(
                    id=20,
                    title="Movie 20",
                    release_year=1999,
                    genres=[Genre(id=1, name="Drama"), Genre(id=2, name="Action")],
                ),
                Movie(id=30, title="Movie 30"),
            ]
        )
        session.flush()

        for user_id, ranked_movie_ids in ((1, (30, 10, 20)), (2, (20, 30, 10))):
            for position in (3, 1, 2):
                session.add(
                    Recommendation(
                        id=user_id * 10 + (4 - position),
                        user_id=user_id,
                        movie_id=ranked_movie_ids[position - 1],
                        position=position,
                        score=float(position),
                        model_version="test",
                    )
                )

        session.add_all(
            Rating(
                id=i,
                user_id=1,
                movie_id=movie_id,
                rating=i + 2,
                rated_at=datetime(2026, 1, i),
            )
            for i, movie_id in enumerate((20, 10), start=1)
        )
        session.add(Rating(id=3, user_id=4, movie_id=20, rating=4))

    def get_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.include_router(profile_router)
    app.dependency_overrides[get_db] = get_test_db

    with TestClient(app) as client:
        yield client
    engine.dispose()


def test_batch_recommendations_limits_each_user_and_preserves_order(
    client: TestClient,
) -> None:
    response = client.get("/recommendations/batch?user_ids=1&user_ids=2&k=2")

    assert response.status_code == 200, response.text
    assert {
        user_id: [item["movie_id"] for item in recommendations]
        for user_id, recommendations in response.json().items()
    } == {"1": [30], "2": [20, 30]}


def test_recommendations_exclude_rated_movies(client: TestClient) -> None:
    response = client.get("/recommendations/1?k=10")
    assert response.status_code == 200
    assert response.json() == [
        {
            "movie_id": 30,
            "title": "Movie 30",
            "score": 1.0,
            "release_year": None,
            "genres": [],
            "average_rating": None,
            "ratings_count": 0,
        }
    ]


def test_recommendations_preserve_rank_and_limit(client: TestClient) -> None:
    response = client.get("/recommendations/2?k=2")
    assert [item["movie_id"] for item in response.json()] == [20, 30]


def test_history_is_newest_first(client: TestClient) -> None:
    response = client.get("/profile/1/history")
    assert response.status_code == 200
    assert [(item["movie_id"], item["rating"]) for item in response.json()] == [
        (10, 4),
        (20, 3),
    ]


def test_genres_do_not_multiply_ratings(client: TestClient) -> None:
    history = client.get("/profile/1/history").json()[1]
    assert history["rating"] == 3
    single = client.get("/recommendations/2").json()[0]
    batch = client.get("/recommendations/batch?user_ids=1&user_ids=2").json()["2"][0]
    assert single == batch
    for item in (history, single):
        assert item["movie_id"] == 20
        assert item["title"] == "Movie 20"
        assert item["release_year"] == 1999
        assert item["genres"] == ["Action", "Drama"]
        assert item["average_rating"] == 3.5
        assert item["ratings_count"] == 2


@pytest.mark.parametrize("path", ["/recommendations/{}", "/profile/{}/history"])
def test_empty_profile_and_invalid_ids(client: TestClient, path: str) -> None:
    assert client.get(path.format(3)).json() == []
    assert client.get(path.format(999)).status_code == 404
    assert client.get(path.format(0)).status_code == 422
