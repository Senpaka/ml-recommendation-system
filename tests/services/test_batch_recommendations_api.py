from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from core.database.base import Base
from core.database.models import Movie, Recommendation, User
from services.api_service.dependencies import get_db
from services.api_service.routers.recommendations import router


def test_batch_recommendations_limits_each_user_and_preserves_order(
    tmp_path: Path,
) -> None:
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
            for user_id in (1, 2)
        )
        session.add_all(
            Movie(id=movie_id, title=f"Movie {movie_id}") for movie_id in (10, 20, 30)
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

    def get_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = get_test_db

    with TestClient(app) as client:
        response = client.get("/recommendations/batch?user_ids=1&user_ids=2&k=2")

    assert response.status_code == 200, response.text
    assert {
        user_id: [item["movie_id"] for item in recommendations]
        for user_id, recommendations in response.json().items()
    } == {"1": [30, 10], "2": [20, 30]}
