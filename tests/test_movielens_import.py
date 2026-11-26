"""Offline tests: never connect to a database or load application settings."""

import importlib
from pathlib import Path

import pytest
from sqlalchemy import UniqueConstraint


@pytest.fixture
def dataset_dir(tmp_path):
    (tmp_path / "movies.dat").write_text(
        "7::Amélie (2001)::Comedy|Romance\n9::Other (1999)::Drama\n",
        encoding="latin-1",
    )
    (tmp_path / "users.dat").write_text("2::F::25::4::00123\n", encoding="latin-1")
    (tmp_path / "ratings.dat").write_text("2::7::5::978300760\n", encoding="ascii")
    return tmp_path


def importer():
    assert (Path(__file__).parents[1] / "scripts/import_movielens.py").exists()
    return importlib.import_module("scripts.import_movielens")


def test_parse_preserves_source_fields(dataset_dir):
    data = importer().parse_dataset(dataset_dir)
    assert data.movies[0].source_id == 7
    assert data.movies[0].title == "Amélie (2001)"
    assert data.movies[0].release_year == 2001
    assert data.movies[0].genres == ("Comedy", "Romance")
    assert data.users[0].source_id == 2
    assert data.users[0].zip_code == "00123"
    assert data.users[0].occupation == 4
    assert data.ratings[0].user_id == 2
    assert data.ratings[0].movie_id == 7
    assert data.ratings[0].rating == 5
    assert data.ratings[0].timestamp == 978300760
    assert data.counts() == {
        "movies": 2,
        "users": 1,
        "ratings": 1,
        "genres": 3,
        "movie_genres": 3,
    }


from sqlalchemy.orm import configure_mappers

from core.database.models import Movie, User


@pytest.mark.parametrize(
    ("filename", "text"),
    [
        ("movies.dat", "7::A (2001)::Comedy\n7::B (2000)::Drama\n"),
        ("movies.dat", "0::A (2001)::Comedy\n"),
        ("movies.dat", "7::A (2001)::Unknown\n"),
        ("movies.dat", "7::A (2001)::Comedy|Comedy\n"),
        ("movies.dat", "7::A (2001)::\n"),
        ("movies.dat", "7::A 2001x::Comedy\n"),
        ("movies.dat", "7::" + "A" * 256 + " (2001)::Comedy\n"),
        ("movies.dat", ""),
        ("users.dat", "2::F::25::4::00123\n2::M::25::4::00123\n"),
        ("users.dat", "-2::F::25::4::00123\n"),
        ("users.dat", "2::X::25::4::00123\n"),
        ("users.dat", "2::F::26::4::00123\n"),
        ("users.dat", "2::F::25::21::00123\n"),
        ("users.dat", "2::F::25::4::\n"),
        ("users.dat", "2::F::25::4::00123::extra\n"),
        ("ratings.dat", "2::7::0::978300760\n"),
        ("ratings.dat", "2::7::6::978300760\n"),
        ("ratings.dat", "2::8::5::978300760\n"),
        ("ratings.dat", "3::7::5::978300760\n"),
        ("ratings.dat", "2::7::5::978300760\n2::7::4::978300761\n"),
        ("ratings.dat", "2::7::5::-1\n"),
        ("ratings.dat", "2::7::5::253402300800\n"),
        ("ratings.dat", "2::7::5::oops\n"),
        ("ratings.dat", "\n"),
    ],
)
def test_rejects_invalid_dataset(dataset_dir, filename, text):
    (dataset_dir / filename).write_text(text, encoding="latin-1")
    with pytest.raises(ValueError, match=filename):
        importer().parse_dataset(dataset_dir)


def test_disabled_credentials_are_unique():
    module = importer()
    first = module.disabled_password_hash()
    second = module.disabled_password_hash()
    assert first != second
    assert first.startswith("!disabled$sha256$")
    assert len(first.rsplit("$", 1)[1]) == 64


def test_cli_defaults_to_no_write():
    options = importer().argument_parser().parse_args([])
    assert not options.apply
    assert not options.verify


def test_import_identity_schema():
    configure_mappers()
    users = User.__table__
    movies = Movie.__table__
    assert "source" in users.c
    assert users.c.source.server_default.arg.text == "'app'"
    assert users.c.is_active.server_default.arg.text == "true"
    assert not users.c.source.nullable
    assert not users.c.is_active.nullable
    assert users.c.source_user_id.nullable
    assert users.c.occupation.nullable
    assert users.c.zip_code.nullable
    assert users.c.created_at.default is None
    assert users.c.created_at.server_default is None
    assert not users.c.created_at.type.timezone
    assert any(
        isinstance(c, UniqueConstraint)
        and tuple(c.columns.keys()) == ("source", "source_user_id")
        for c in users.constraints
    )
    assert movies.c.movielens_id.nullable
    assert any(
        isinstance(c, UniqueConstraint) and tuple(c.columns.keys()) == ("movielens_id",)
        for c in movies.constraints
    )
