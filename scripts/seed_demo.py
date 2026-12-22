"""Populate an empty, migrated database with a standalone UI demo."""

import argparse
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, TypeAdapter
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from core.database import Base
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

VERSION = "demo-fixture-v1"
START = datetime(2026, 1, 1)
RATINGS = (5, 4, 5, 3, 4, 3, 4, 2, 4, 5)
CATALOG = Path(__file__).with_name("demo_movies.json")


class Trailer(BaseModel):
    name: str
    key: str
    official: bool
    published_at: datetime
    size: int


class Film(BaseModel):
    tmdb_id: int
    imdb_id: str
    title: str
    ru: str
    original_title: str
    genres: list[str]
    release_date: date
    runtime: int
    status: str
    popularity: float
    vote_count: int
    vote_average: float
    backdrop_path: str
    poster_path: str
    overview_ru: str
    overview_en: str
    trailer: Trailer


# Each theme has ten titles. The two halves rotate between history and picks.
Theme = Annotated[list[Film], Field(min_length=10, max_length=10)]


def load_catalog(session: Session) -> list[list[Movie]]:
    catalog = TypeAdapter(dict[str, Theme]).validate_json(CATALOG.read_bytes())
    genres: dict[str, Genre] = {}
    groups: list[list[Movie]] = []
    for films in catalog.values():
        group = []
        for film in films:
            for name in film.genres:
                if name not in genres:
                    genres[name] = Genre(name=name)
            movie = Movie(
                title=film.title,
                release_year=film.release_date.year,
                genres=[genres[name] for name in film.genres],
            )
            group.append(movie)
            session.add(movie)
            session.add(
                MovieMetadata(
                    tmdb_id=film.tmdb_id,
                    original_title=film.original_title,
                    runtime=film.runtime,
                    release_date=film.release_date,
                    status=film.status,
                    popularity=film.popularity,
                    vote_average=film.vote_average,
                    vote_count=film.vote_count,
                    backdrop_path=film.backdrop_path,
                )
            )
        groups.append(group)

    # Let the database allocate local identities before creating dependent rows.
    session.flush()
    for films, group in zip(catalog.values(), groups, strict=True):
        for film, movie in zip(films, group, strict=True):
            session.add(
                MovieLinks(
                    movie_id=movie.id, tmdb_id=film.tmdb_id, imdb_id=film.imdb_id
                )
            )
            session.add(
                TrailerLinks(
                    tmdb_id=film.tmdb_id,
                    site="YouTube",
                    type="Trailer",
                    iso_639_1="en",
                    **film.trailer.model_dump(),
                )
            )
            for language, title, overview in (
                ("ru-RU", film.ru, film.overview_ru),
                ("en-US", film.title, film.overview_en),
            ):
                session.add(
                    MovieTranslation(
                        tmdb_id=film.tmdb_id,
                        language=language,
                        title=title,
                        overview=overview,
                        poster_path=film.poster_path,
                    )
                )
    return groups


def add_profiles(session: Session, groups: list[list[Movie]]) -> list[int]:
    profiles = []
    for index, group in enumerate(groups):
        secondary = groups[(index + 1) % len(groups)]
        for offset in range(10):
            # One profile likes two themes. Rotate both lists for varied histories.
            primary = group[offset:] + group[:offset]
            other = secondary[offset:] + secondary[:offset]
            history = primary[:5] + other[:5]
            picks = primary[5:] + other[5:]
            user = User(
                email=f"demo-{index}-{offset}@example.invalid",
                password_hash="disabled",
                is_active=False,
                created_at=START,
            )
            session.add(user)
            session.flush()
            profiles.append(user.id)
            for day, movie in enumerate(history):
                session.add(
                    Rating(
                        user_id=user.id,
                        movie_id=movie.id,
                        rating=RATINGS[(day + 2 * offset + index) % len(RATINGS)],
                        rated_at=START.replace(tzinfo=UTC) + timedelta(days=day),
                    )
                )
            for position, movie in enumerate(picks, start=1):
                session.add(
                    Recommendation(
                        user_id=user.id,
                        movie_id=movie.id,
                        position=position,
                        score=1 / position,
                        model_version=VERSION,
                    )
                )
    return profiles


def add_neighbors(session: Session, group: list[Movie]) -> None:
    # Within a theme the four titles on either side share demo viewers.
    for index, movie in enumerate(group):
        for position, shift in enumerate((1, -1, 2, -2, 3, -3, 4, -4), start=1):
            neighbor = group[(index + shift) % len(group)]
            session.add(
                MovieSimilarity(
                    movie_id=movie.id,
                    similar_movie_id=neighbor.id,
                    position=position,
                    similarity=(5 - abs(shift)) / 5,
                    model_version=VERSION,
                )
            )


def seed_demo(session: Session) -> list[int]:
    """Return generated profile IDs, or skip a non-empty database unchanged."""
    if session.get_bind().dialect.name == "postgresql":
        # Serialize concurrent seeds and block writes during the empty-table check.
        tables = ", ".join(sorted(Base.metadata.tables))
        session.execute(text(f"LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE NOWAIT"))
    for table in Base.metadata.sorted_tables:
        if session.scalar(select(select(1).select_from(table).exists())):
            return []
    groups = load_catalog(session)
    profiles = add_profiles(session, groups)
    for group in groups:
        add_neighbors(session, group)
    session.flush()
    return profiles


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()

    from core.database.session import LocalSession

    with LocalSession.begin() as session:
        ids = seed_demo(session)
    if ids:
        print(f"Demo loaded. Profile IDs: {', '.join(map(str, ids))}")
    else:
        print("Skipped: database is not empty. No changes made.")
