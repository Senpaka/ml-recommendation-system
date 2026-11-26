"""Parse and transactionally import the original MovieLens 1M .dat files."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

GENRES = frozenset(
    {
        "Action",
        "Adventure",
        "Animation",
        "Children's",
        "Comedy",
        "Crime",
        "Documentary",
        "Drama",
        "Fantasy",
        "Film-Noir",
        "Horror",
        "Musical",
        "Mystery",
        "Romance",
        "Sci-Fi",
        "Thriller",
        "War",
        "Western",
    }
)
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _integer(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("expected an unsigned decimal integer")
    return int(value)


def _lines(path: Path, fields: int, encoding: str) -> Iterator[tuple[int, list[str]]]:
    with path.open(encoding=encoding) as handle:
        for number, line in enumerate(handle, 1):
            values = line.rstrip("\r\n").split("::")
            if len(values) != fields:
                raise ValueError(f"{path.name}:{number}: expected {fields} fields")
            yield number, values


@dataclass(frozen=True, slots=True)
class MovieRecord:
    source_id: int
    title: str
    release_year: int
    genres: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class UserRecord:
    source_id: int
    gender: str
    age_group: int
    occupation: int
    zip_code: str


@dataclass(frozen=True, slots=True)
class RatingRecord:
    user_id: int
    movie_id: int
    rating: int
    timestamp: int


@dataclass(frozen=True, slots=True)
class Dataset:
    movies: tuple[MovieRecord, ...]
    users: tuple[UserRecord, ...]
    ratings: tuple[RatingRecord, ...]

    def counts(self) -> dict[str, int]:
        return {
            "movies": len(self.movies),
            "users": len(self.users),
            "ratings": len(self.ratings),
            "genres": len({g for m in self.movies for g in m.genres}),
            "movie_genres": sum(len(m.genres) for m in self.movies),
        }


def parse_dataset(directory: str | Path) -> Dataset:
    directory = Path(directory)
    movies = []
    users = []
    ratings = []
    movie_ids: set[int] = set()
    user_ids: set[int] = set()
    pairs: set[tuple[int, int]] = set()
    for number, fields in _lines(directory / "movies.dat", 3, "latin-1"):
        try:
            source_id = _integer(fields[0])
            title = fields[1]
            year = re.search(r"\((\d{4})\)$", title)
            genres = tuple(fields[2].split("|"))
            if not (0 < source_id < 2**63) or source_id in movie_ids:
                raise ValueError("invalid or duplicate ID")
            if not year or not 1 <= len(title) <= 255:
                raise ValueError("invalid title/year")
            if len(set(genres)) != len(genres) or not set(genres) <= GENRES:
                raise ValueError("invalid or duplicate genres")
            movies.append(MovieRecord(source_id, title, int(year[1]), genres))
            movie_ids.add(source_id)
        except ValueError as exc:
            raise ValueError(f"movies.dat:{number}: {exc}") from None
    if not movies:
        raise ValueError("movies.dat: empty dataset")
    for number, fields in _lines(directory / "users.dat", 5, "latin-1"):
        try:
            source_id = _integer(fields[0])
            age, occupation = _integer(fields[2]), _integer(fields[3])
            if not (0 < source_id < 2**63) or source_id in user_ids:
                raise ValueError("invalid or duplicate ID")
            if fields[1] not in {"M", "F"} or age not in {1, 18, 25, 35, 45, 50, 56}:
                raise ValueError("invalid gender/age")
            if occupation not in range(21) or not 1 <= len(fields[4]) <= 20:
                raise ValueError("invalid occupation/zip code")
            users.append(UserRecord(source_id, fields[1], age, occupation, fields[4]))
            user_ids.add(source_id)
        except ValueError as exc:
            raise ValueError(f"users.dat:{number}: {exc}") from None
    for number, fields in _lines(directory / "ratings.dat", 4, "ascii"):
        try:
            user, movie, rating, timestamp = map(_integer, fields)
            if user not in user_ids or movie not in movie_ids:
                raise ValueError("unknown user/movie")
            if not 1 <= rating <= 5 or not 0 <= timestamp <= 253402300799:
                raise ValueError("rating/timestamp out of range")
            if (user, movie) in pairs:
                raise ValueError("duplicate user/movie pair")
            pairs.add((user, movie))
            ratings.append(RatingRecord(user, movie, rating, timestamp))
        except ValueError as exc:
            raise ValueError(f"ratings.dat:{number}: {exc}") from None
    for filename, records in [
        ("movies.dat", movies),
        ("users.dat", users),
        ("ratings.dat", ratings),
    ]:
        if not records:
            raise ValueError(f"{filename}: empty dataset")
    return Dataset(tuple(movies), tuple(users), tuple(ratings))


def disabled_password_hash() -> str:
    """Unusable login marker plus hash of a discarded 256-bit random secret.

    Not a password hashing scheme for real accounts. Authentication must reject
    inactive users and these markers, never treat them as user passwords.
    """
    import hashlib
    import secrets

    return "!disabled$sha256$" + hashlib.sha256(secrets.token_bytes(32)).hexdigest()


def argument_parser():
    import argparse

    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=root / "datasets")
    parser.add_argument("--env-file", type=Path, default=root / ".env")
    parser.add_argument("--expected-db", default="web_app_db")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Write in one transaction")
    mode.add_argument("--verify", action="store_true", help="Read-only full comparison")
    return parser


def connect_database(env_file, expected_db):
    import psycopg
    from dotenv import dotenv_values

    env = dotenv_values(env_file)
    connection = psycopg.connect(
        host="localhost",
        port=5432,
        dbname=env["WEB_APP_DB_NAME"],
        user=env["WEB_APP_USER"],
        password=env["WEB_APP_PASSWORD"],
        connect_timeout=5,
        application_name="movielens_import",
    )
    actual = connection.execute("SELECT current_database()").fetchone()[0]
    connection.rollback()
    if actual != expected_db:
        connection.close()
        raise ValueError("Database does not match --expected-db")
    return connection


def _digest(rows):
    import hashlib
    import json

    digest = hashlib.sha256()
    count = 0
    for row in rows:
        digest.update(
            json.dumps(tuple(row), ensure_ascii=True, separators=(",", ":")).encode(
                "ascii"
            )
            + b"\n"
        )
        count += 1
    return count, digest.hexdigest()


def verify_database(connection, data):
    """Compare every source field after mapping DB IDs back to dataset IDs."""
    checks = [
        (
            "movies",
            sorted((m.source_id, m.title, m.release_year) for m in data.movies),
            (
                "SELECT movielens_id,title,release_year FROM public.movies "
                "WHERE movielens_id IS NOT NULL ORDER BY movielens_id"
            ),
        ),
        (
            "users",
            sorted(
                (
                    u.source_id,
                    u.gender,
                    u.age_group,
                    u.occupation,
                    u.zip_code,
                    f"movielens-{u.source_id}@example.invalid",
                    False,
                )
                for u in data.users
            ),
            (
                "SELECT source_user_id,gender,age_group,occupation,zip_code,email,is_active "
                "FROM public.users WHERE source='movielens' ORDER BY source_user_id"
            ),
        ),
        (
            "movie_genres",
            sorted((m.source_id, g) for m in data.movies for g in m.genres),
            (
                "SELECT m.movielens_id,g.name FROM public.movie_genres mg "
                "JOIN public.movies m ON m.id=mg.movie_id JOIN public.genres g ON g.id=mg.genre_id "
                'WHERE m.movielens_id IS NOT NULL ORDER BY m.movielens_id,g.name COLLATE "C"'
            ),
        ),
    ]
    result = {}
    for name, expected, query in checks:
        actual = _digest(connection.execute(query))
        if actual != _digest(expected):
            raise ValueError(f"Stored {name} do not exactly match source; no overwrite")
        result[name] = actual[0]
    expected_ratings = sorted(
        (r.user_id, r.movie_id, r.rating, r.timestamp) for r in data.ratings
    )
    with connection.cursor(name="verify_ratings") as cursor:
        cursor.execute(
            "SELECT u.source_user_id,m.movielens_id,r.rating,"
            "extract(epoch from r.rated_at)::bigint FROM public.ratings r "
            "JOIN public.users u ON u.id=r.user_id "
            "JOIN public.movies m ON m.id=r.movie_id "
            "WHERE u.source='movielens' ORDER BY u.source_user_id,m.movielens_id"
        )
        actual = _digest(cursor)
    if actual != _digest(expected_ratings):
        raise ValueError("Stored ratings do not exactly match source; no overwrite")
    result["ratings"] = actual[0]
    invalid = connection.execute(
        "SELECT count(*) FROM public.users WHERE source='movielens' AND "
        "(is_active OR password_hash !~ %s)",
        (r"^!disabled\$sha256\$[0-9a-f]{64}$",),
    ).fetchone()[0]
    if invalid:
        raise ValueError("Imported users are not safely disabled")
    result["genres"] = len({g for m in data.movies for g in m.genres})
    return result


def import_dataset(connection, data):
    """Insert only missing records. Conflicts with changed data abort the transaction."""
    from psycopg import sql

    inserted = {}
    with connection.transaction():
        connection.execute("SET LOCAL search_path TO public, pg_temp")
        connection.execute("SET LOCAL lock_timeout TO '10s'")
        connection.execute("SELECT pg_advisory_xact_lock(785120091)")
        connection.execute(
            "CREATE TEMP TABLE ml_movies (source_id bigint,title text,year smallint) "
            "ON COMMIT DROP"
        )
        connection.execute(
            "CREATE TEMP TABLE ml_users (source_id bigint,gender text,age integer,"
            "occupation integer,zip text,email text,password_hash text,created_at timestamp) "
            "ON COMMIT DROP"
        )
        connection.execute(
            "CREATE TEMP TABLE ml_genres (source_id bigint,name text) ON COMMIT DROP"
        )
        connection.execute(
            "CREATE TEMP TABLE ml_ratings (user_id bigint,movie_id bigint,"
            "rating smallint,rated_at timestamptz) ON COMMIT DROP"
        )
        now = datetime.now(UTC).replace(tzinfo=None)
        sources = [
            (
                "ml_movies",
                ((m.source_id, m.title, m.release_year) for m in data.movies),
            ),
            (
                "ml_users",
                (
                    (
                        u.source_id,
                        u.gender,
                        u.age_group,
                        u.occupation,
                        u.zip_code,
                        f"movielens-{u.source_id}@example.invalid",
                        disabled_password_hash(),
                        now,
                    )
                    for u in data.users
                ),
            ),
            ("ml_genres", ((m.source_id, g) for m in data.movies for g in m.genres)),
            (
                "ml_ratings",
                (
                    (
                        r.user_id,
                        r.movie_id,
                        r.rating,
                        EPOCH + timedelta(seconds=r.timestamp),
                    )
                    for r in data.ratings
                ),
            ),
        ]
        with connection.cursor() as cursor:
            for table, rows in sources:
                with cursor.copy(
                    sql.SQL("COPY {} FROM STDIN").format(sql.Identifier(table))
                ) as copy:
                    for row in rows:
                        copy.write_row(row)
        statements = {
            "movies": "INSERT INTO public.movies(movielens_id,title,release_year) "
            "SELECT source_id,title,year FROM ml_movies "
            "WHERE NOT EXISTS(SELECT 1 FROM public.movies m WHERE m.movielens_id=source_id) "
            "ON CONFLICT (movielens_id) DO NOTHING",
            "genres": "INSERT INTO public.genres(name) SELECT DISTINCT name FROM ml_genres s "
            "WHERE NOT EXISTS(SELECT 1 FROM public.genres g WHERE g.name=s.name) "
            "ON CONFLICT (name) DO NOTHING",
            "users": "INSERT INTO public.users(source,source_user_id,is_active,gender,age_group,"
            "occupation,zip_code,email,password_hash,created_at) "
            "SELECT 'movielens',source_id,false,gender,age,occupation,zip,email,password_hash,"
            "created_at FROM ml_users s WHERE NOT EXISTS(SELECT 1 FROM public.users u "
            "WHERE u.source='movielens' AND u.source_user_id=s.source_id) "
            "ON CONFLICT (source,source_user_id) DO NOTHING",
            "movie_genres": "INSERT INTO public.movie_genres(movie_id,genre_id) "
            "SELECT m.id,g.id FROM ml_genres s "
            "JOIN public.movies m ON m.movielens_id=s.source_id "
            "JOIN public.genres g ON g.name=s.name ON CONFLICT DO NOTHING",
            "ratings": "INSERT INTO public.ratings(user_id,movie_id,rating,rated_at) "
            "SELECT u.id,m.id,s.rating,s.rated_at FROM ml_ratings s "
            "JOIN public.users u ON u.source='movielens' AND u.source_user_id=s.user_id "
            "JOIN public.movies m ON m.movielens_id=s.movie_id "
            "WHERE NOT EXISTS(SELECT 1 FROM public.ratings r "
            "WHERE r.user_id=u.id AND r.movie_id=m.id) "
            "ON CONFLICT (user_id,movie_id) DO NOTHING",
        }
        for table, query in statements.items():
            inserted[table] = connection.execute(query).rowcount
        verify_database(connection, data)
    return inserted


def main():
    import json

    args = argument_parser().parse_args()
    data = parse_dataset(args.dataset_dir)
    print("SOURCE", json.dumps(data.counts()), flush=True)
    if not args.apply and not args.verify:
        print("Validation only: no database connection or writes.")
        return
    try:
        with connect_database(args.env_file, args.expected_db) as connection:
            if args.apply:
                print(
                    "INSERTED", json.dumps(import_dataset(connection, data)), flush=True
                )
            connection.execute("SET TRANSACTION READ ONLY")
            print("VERIFIED", json.dumps(verify_database(connection, data)), flush=True)
            connection.rollback()
    except Exception as exc:  # noqa: BLE001 -- CLI boundary must redact DB errors.
        # SQL errors can include credentials/row data; never print their parameters.
        print(
            f"Import/verification failed: {type(exc).__name__}. "
            "Uncommitted writes were rolled back; inspect without exposing secrets."
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
