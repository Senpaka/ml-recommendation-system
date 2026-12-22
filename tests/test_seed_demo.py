from collections.abc import Iterator

import pytest
from sqlalchemy import Integer, MetaData, create_engine, event, func, select
from sqlalchemy.orm import Session

from core.database import Base
from core.database.models import (
    Genre,
    Movie,
    MovieSimilarity,
    Rating,
    Recommendation,
    User,
)
from core.database.repositories.movie import MovieRepository
from core.database.repositories.recommendation import RecommendationRepository
from scripts.seed_demo import VERSION, seed_demo


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    # SQLite only generates IDs for columns declared exactly INTEGER PRIMARY KEY.
    schema = MetaData()
    for table in Base.metadata.sorted_tables:
        copy = table.to_metadata(schema)
        if "id" in copy.c:
            copy.c.id.type = Integer()
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        schema.create_all(connection)
        connection.commit()
        with Session(connection) as session:
            yield session
    engine.dispose()


def test_demo_catalog_and_profiles(session: Session) -> None:
    with session.begin():
        ids = seed_demo(session)
    assert len(set(ids)) == 50
    assert (
        session.scalar(select(func.count()).select_from(User).where(User.is_active))
        == 0
    )
    assert session.scalar(select(func.count()).select_from(Rating)) == 500
    for model in (Recommendation, MovieSimilarity):
        assert set(session.scalars(select(model.model_version).distinct())) == {VERSION}
    movies = MovieRepository(session)
    rankings = RecommendationRepository(session)
    movie_ids = movies.get_movie_ids()
    assert len(movie_ids) == 50
    picks = rankings.get_recommendations_for_users(ids, k=10)
    assert len({tuple(row[0] for row in rows) for rows in picks.values()}) == 50
    for user_id in ids:
        history = movies.get_watched_movies_by_user(user_id)
        recommendations = picks[user_id]
        assert len(history) == len(recommendations) == 10
        assert {row[0] for row in history}.isdisjoint(row[0] for row in recommendations)

    for movie_id in movie_ids:
        ru = movies.get_movie_info(movie_id, "ru-RU")
        en = movies.get_movie_info(movie_id, "en-US")
        assert ru and en and ru["title"] != en["title"]
        assert ru["overview"] and en["overview"] and ru["overview"] != en["overview"]
        assert ru["poster_path"] and ru["trailer_key"] and ru["genres"]
        assert sum(ru["rating_dist"]) == ru["ratings_count"] == 10
        neighbors = rankings.get_similar_movies(movie_id, k=10)
        assert len(neighbors) == 8
        assert all(other != movie_id for other, *_ in neighbors)
        assert [row[1] for row in neighbors] == list(range(1, 9))


def test_repeat_and_nonempty_database(session: Session) -> None:
    with session.begin():
        ids = seed_demo(session)
    with session.begin():
        assert seed_demo(session) == []
    assert sorted(session.scalars(select(User.id))) == sorted(ids)
    assert session.scalar(select(func.count()).select_from(Recommendation)) == 500


def test_skip_partial_database(session: Session) -> None:
    session.add(Genre(name="Existing"))
    session.commit()
    assert seed_demo(session) == []
    assert session.scalars(select(Genre.name)).all() == ["Existing"]
    assert session.scalar(select(Movie.id)) is None


def test_transaction_rolls_back_on_failure(session: Session) -> None:
    @event.listens_for(session, "before_flush")
    def fail_on_neighbors(*_args: object) -> None:
        if any(isinstance(row, MovieSimilarity) for row in session.new):
            raise RuntimeError("simulated failure")

    with pytest.raises(RuntimeError, match="simulated failure"), session.begin():
        seed_demo(session)
    for table in Base.metadata.sorted_tables:
        assert session.scalar(select(func.count()).select_from(table)) == 0
