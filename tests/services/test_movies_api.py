from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from core.database.base import Base
from core.database.models import (
    Genre,
    Movie,
    MovieLinks,
    MovieMetadata,
    MovieSimilarity,
    MovieTranslation,
    Rating,
    Recommendation,
    TrailerLinks,
    User,
)
from services.api_service.dependencies import get_db
from services.api_service.routers.movies import router as movies_router
from services.api_service.routers.profile import router as profile_router
from services.api_service.routers.recommendations import router


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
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

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(engine: Engine) -> Iterator[TestClient]:
    def get_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.include_router(profile_router)
    app.include_router(movies_router)
    app.dependency_overrides[get_db] = get_test_db

    with TestClient(app) as client:
        yield client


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
            "original_title": None,
            "poster_path": None,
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


@pytest.fixture
def localized_client(client: TestClient, engine: Engine) -> TestClient:
    with Session(engine) as session, session.begin():
        session.add_all(
            [
                MovieLinks(movie_id=20, tmdb_id=720, imdb_id="tt0012345"),
                MovieMetadata(
                    tmdb_id=720,
                    original_title="Original",
                    runtime=112,
                    backdrop_path="/background.jpg",
                    popularity=12,
                    status="Released",
                    vote_average=8.1,
                    vote_count=500,
                ),
                MovieTranslation(
                    tmdb_id=720,
                    language="ru-RU",
                    title="Фильм",
                    poster_path="  ",
                    overview="",
                    tagline="Слоган",
                ),
                MovieTranslation(
                    tmdb_id=720,
                    language="en-US",
                    title="Film",
                    poster_path="/poster.jpg",
                    overview="Description",
                    tagline="Tagline",
                ),
                MovieSimilarity(
                    id=1,
                    movie_id=10,
                    similar_movie_id=20,
                    position=1,
                    similarity=0.8,
                    model_version="test",
                ),
            ]
        )
    return client


@pytest.mark.parametrize(
    ("language", "title", "tagline"),
    [
        (None, "Фильм", "Слоган"),
        ("ru-RU", "Фильм", "Слоган"),
        ("en-US", "Film", "Tagline"),
    ],
)
def test_localization_across_movie_routes(
    localized_client: TestClient, language: str | None, title: str, tagline: str
) -> None:
    params = {"language": language} if language else {}
    client = localized_client
    details = client.get("/movies/20", params=params).json()
    similar = client.get("/movies/10/similar", params=params).json()
    history = client.get("/profile/1/history", params=params).json()
    single = client.get("/recommendations/2", params=params).json()
    batch = client.get(
        "/recommendations/batch", params={**params, "user_ids": 2}
    ).json()

    assert [item["movie_id"] for item in single] == [20, 30, 10]
    assert batch["2"] == single
    assert [item["movie_id"] for item in history] == [10, 20]
    assert len(similar) == 1
    for item in (details, similar[0], history[1], single[0]):
        assert item["movie_id"] == 20
        assert item["title"] == title
        assert item["original_title"] == "Original"
        assert item["poster_path"] == "/poster.jpg"
        assert item["genres"] == ["Action", "Drama"]
        assert item["average_rating"] == 3.5
        assert item["ratings_count"] == 2
    assert details["rating_dist"] == [0, 0, 1, 1, 0]
    assert details["overview"] == "Description"
    assert details["tagline"] == tagline
    assert details["backdrop_path"] == "/background.jpg"
    assert details["runtime"] == 112
    assert details["tmdb_id"] == 720
    assert details["imdb_id"] == "tt0012345"
    assert details["tmdb_vote_average"] == 8.1
    assert details["tmdb_vote_count"] == 500
    assert details["trailer_key"] is None


@pytest.mark.parametrize(
    "path",
    [
        "/movies/20",
        "/movies/10/similar",
        "/profile/1/history",
        "/recommendations/2",
        "/recommendations/batch?user_ids=2",
    ],
)
def test_unsupported_language(client: TestClient, path: str) -> None:
    separator = "&" if "?" in path else "?"
    response = client.get(f"{path}{separator}language=fr-FR")
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "language"]


def test_movie_without_metadata_and_unknown_movie(client: TestClient) -> None:
    response = client.get("/movies/30")
    assert response.status_code == 200
    movie = response.json()
    assert movie["title"] == "Movie 30"
    assert movie["genres"] == []
    assert movie["rating_dist"] == [0] * 5
    assert movie["ratings_count"] == 0
    for field in (
        "average_rating",
        "tmdb_id",
        "imdb_id",
        "original_title",
        "poster_path",
        "overview",
        "tagline",
        "trailer_key",
    ):
        assert movie[field] is None
    assert client.get("/movies/999").status_code == 404


def test_missing_translation_and_shared_tmdb_id(
    localized_client: TestClient, engine: Engine
) -> None:
    with Session(engine) as session, session.begin():
        session.delete(session.get_one(MovieTranslation, (720, "ru-RU")))
        session.add(MovieLinks(movie_id=10, tmdb_id=720, imdb_id="tt0012345"))
    history = localized_client.get("/profile/1/history").json()
    assert [(item["movie_id"], item["title"], item["rating"]) for item in history] == [
        (10, "Film", 4),
        (20, "Film", 3),
    ]


def video(
    video_id: int,
    language: str,
    *,
    site: str = "YouTube",
    kind: str = "Trailer",
    official: bool = True,
    day: int = 1,
) -> TrailerLinks:
    return TrailerLinks(
        id=video_id,
        tmdb_id=720,
        site=site,
        key=f"video-{video_id}",
        name="Video",
        type=kind,
        size=720,
        iso_639_1=language,
        official=official,
        published_at=datetime(2026, 1, day),
    )


def test_trailer_priority(localized_client: TestClient, engine: Engine) -> None:
    with Session(engine) as session, session.begin():
        session.add_all(
            [
                video(1, "ru", official=False),
                video(2, "en", day=2),
                video(3, "en", day=2),
                video(4, "en", day=1),
                video(5, "en", official=False, day=3),
            ]
        )
    movie = localized_client.get("/movies/20").json()
    assert movie["trailer_key"] == "video-1"
    assert movie["genres"] == ["Action", "Drama"]
    assert (
        localized_client.get("/movies/20?language=en-US").json()["trailer_key"]
        == "video-3"
    )
    assert localized_client.get("/movies/10").json()["trailer_key"] is None


@pytest.mark.parametrize("english_available", [True, False])
def test_trailer_fallback_excludes_unsuitable_videos(
    localized_client: TestClient, engine: Engine, english_available: bool
) -> None:
    with Session(engine) as session, session.begin():
        session.add_all(
            [
                video(1, "ru", site="Vimeo"),
                video(2, "ru", kind="Teaser"),
                video(3, "fr", day=2),
            ]
        )
        if english_available:
            session.add(video(4, "en"))
    expected = "video-4" if english_available else None
    assert localized_client.get("/movies/20").json()["trailer_key"] == expected


def test_batch_query_count_is_independent_of_size(
    localized_client: TestClient, engine: Engine
) -> None:
    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def record_query(
        connection: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        statements.append(statement)

    small = localized_client.get("/recommendations/batch?user_ids=2&k=1")
    assert len(small.json()["2"]) == 1
    count = len(statements)
    statements.clear()
    large = localized_client.get("/recommendations/batch?user_ids=1&user_ids=2&k=3")
    assert len(large.json()["2"]) == 3
    assert 0 < len(statements) == count
