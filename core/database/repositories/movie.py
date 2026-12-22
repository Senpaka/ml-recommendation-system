from typing import TypedDict

from sqlalchemy import Select, and_, func, select
from sqlalchemy.orm import Session, aliased

from core.database.models.movie_links import MovieLinks
from core.database.models.movie_metadata import MovieMetadata, TrailerLinks
from core.database.models.movie_translations import MovieTranslation
from core.database.models.movies import Genre, Movie
from core.database.models.rating import Rating


class MovieMetadataType(TypedDict):
    release_year: int | None
    genres: list[str]
    average_rating: float | None
    ratings_count: int
    title: str
    original_title: str | None
    poster_path: str | None


class MovieInfo(MovieMetadataType):
    movie_id: int
    rating_dist: list[int]
    overview: str | None
    tagline: str | None
    backdrop_path: str | None
    runtime: int | None
    tmdb_id: int | None
    imdb_id: str | None
    tmdb_vote_average: float | None
    tmdb_vote_count: int | None
    trailer_key: str | None


class MovieRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_movie_info(
        self, movie_id: int, language: str = "en-US"
    ) -> MovieInfo | None:

        dist = (
            select(Rating.rating, func.count(Rating.rating))
            .where(Rating.movie_id == movie_id)
            .group_by(Rating.rating)
        )

        rating_dist = [0] * 5

        for rating, count in self.session.execute(dist):
            rating_dist[rating - 1] = count

        stmt = self._build_movie_query(
            movie_ids={movie_id},
            language=language,
            detailed=True,
        )

        rows = self.session.execute(stmt).mappings().all()

        if not rows:
            return None

        movie = rows[0]

        genres = [row["genre"] for row in rows if row["genre"] is not None]

        return MovieInfo(
            movie_id=movie_id,
            rating_dist=rating_dist,
            title=movie["title"],
            original_title=movie["original_title"],
            release_year=movie["release_year"],
            genres=genres,
            average_rating=(
                float(movie["average_rating"])
                if movie["average_rating"] is not None
                else None
            ),
            ratings_count=movie["ratings_count"] or 0,
            poster_path=movie["poster_path"],
            overview=movie["overview"],
            tagline=movie["tagline"],
            backdrop_path=movie["backdrop_path"],
            runtime=movie["runtime"],
            tmdb_id=movie["tmdb_id"],
            imdb_id=movie["imdb_id"],
            tmdb_vote_average=movie["tmdb_vote_average"],
            tmdb_vote_count=movie["tmdb_vote_count"],
            trailer_key=movie["trailer_key"],
        )

    def get_movie_ids(self) -> list[int]:
        stmt = select(Movie.id).order_by(Movie.id)

        return list(self.session.scalars(stmt))

    def get_watched_movies_by_user(self, user_id: int) -> list[tuple[int, str, int]]:
        """
        Получение просмотренных фильмов для указанного пользователя.

        Args:
            user_id (int): Идентификатор пользователя
        Returns:
            До 20 последних оценок в виде кортежей (movie_id, title, rating).
        """
        stmt = (
            select(Movie.id, Movie.title, Rating.rating)
            .select_from(Rating)
            .join(Movie, Rating.movie_id == Movie.id)
            .where(Rating.user_id == user_id)
            .order_by(Rating.rated_at.desc(), Rating.id.desc())
            .limit(20)
        )

        return [
            (movie_id, title, rating)
            for movie_id, title, rating in self.session.execute(stmt)
        ]

    def get_movie_metadata(
        self, movie_ids: set[int], language: str = "en-US"
    ) -> dict[int, MovieMetadataType]:
        """Загружаем данные сразу для всей выдачи, включая пакетные запросы."""
        if not movie_ids:
            return {}

        stmt = self._build_movie_query(
            movie_ids=movie_ids,
            language=language,
        )

        rows = self.session.execute(stmt).mappings()

        result: dict[int, MovieMetadataType] = {}
        for row in rows:
            if row["movie_id"] not in result:
                result[row["movie_id"]] = MovieMetadataType(
                    release_year=row["release_year"],
                    genres=[],
                    average_rating=float(row["average_rating"])
                    if row["average_rating"] is not None
                    else None,
                    ratings_count=row["ratings_count"] or 0,
                    title=row["title"],
                    poster_path=row["poster_path"],
                    original_title=row["original_title"],
                )
            if row["genre"] is not None:
                result[row["movie_id"]]["genres"].append(row["genre"])
        return result

    def get_movie_titles(self, movie_ids: list[int]) -> dict[int, str]:
        """
        Получение названий фильмов по их идентификаторам.

        Args:
            movie_ids (list[int]): Список идентификаторов фильмов

        Returns:
            dict[int, str]: Словарь названий фильмов по их ID
        """
        if not movie_ids:
            return {}

        stmt = select(Movie.id, Movie.title).where(Movie.id.in_(movie_ids))

        return {movie_id: title for movie_id, title in self.session.execute(stmt).all()}

    def _build_movie_query(
        self,
        movie_ids: set[int],
        language: str,
        *,
        detailed: bool = False,
    ) -> Select[*tuple[object, ...]]:

        stats = (
            select(
                Rating.movie_id,
                func.avg(Rating.rating).label("average"),
                func.count().label("total"),
            )
            .where(Rating.movie_id.in_(movie_ids))
            .group_by(Rating.movie_id)
            .subquery()
        )

        localized = aliased(MovieTranslation)
        english = aliased(MovieTranslation)

        stmt = (
            select(
                Movie.id.label("movie_id"),
                Movie.release_year,
                Genre.name.label("genre"),
                stats.c.average.label("average_rating"),
                stats.c.total.label("ratings_count"),
                func.coalesce(
                    func.nullif(func.trim(localized.title), ""),
                    func.nullif(func.trim(english.title), ""),
                    Movie.title,
                ).label("title"),
                func.coalesce(
                    func.nullif(func.trim(localized.poster_path), ""),
                    func.nullif(func.trim(english.poster_path), ""),
                ).label("poster_path"),
                MovieMetadata.original_title,
            )
            .outerjoin(Movie.genres)
            .outerjoin(stats, stats.c.movie_id == Movie.id)
            .outerjoin(MovieLinks, MovieLinks.movie_id == Movie.id)
            .outerjoin(MovieMetadata, MovieMetadata.tmdb_id == MovieLinks.tmdb_id)
            .outerjoin(
                localized,
                and_(
                    localized.tmdb_id == MovieMetadata.tmdb_id,
                    localized.language == language,
                ),
            )
            .outerjoin(
                english,
                and_(
                    english.tmdb_id == MovieLinks.tmdb_id,
                    english.language == "en-US",
                ),
            )
            .where(Movie.id.in_(movie_ids))
            .order_by(Movie.id, Genre.name)
        )

        if detailed:
            lang = language.split("-")[0]

            trailer = (
                select(TrailerLinks.key)
                .where(
                    TrailerLinks.tmdb_id == MovieMetadata.tmdb_id,
                    TrailerLinks.site == "YouTube",
                    TrailerLinks.type == "Trailer",
                    TrailerLinks.iso_639_1.in_([lang, "en"]),
                )
                .order_by(
                    (TrailerLinks.iso_639_1 == lang).desc(),
                    TrailerLinks.official.desc(),
                    TrailerLinks.published_at.desc(),
                    TrailerLinks.id.desc(),
                )
                .limit(1)
                .scalar_subquery()
            )

            stmt = stmt.add_columns(
                MovieLinks.tmdb_id,
                MovieLinks.imdb_id,
                MovieMetadata.runtime,
                MovieMetadata.backdrop_path,
                MovieMetadata.vote_average.label("tmdb_vote_average"),
                MovieMetadata.vote_count.label("tmdb_vote_count"),
                func.coalesce(
                    func.nullif(func.trim(localized.overview), ""),
                    func.nullif(func.trim(english.overview), ""),
                ).label("overview"),
                func.coalesce(
                    func.nullif(func.trim(localized.tagline), ""),
                    func.nullif(func.trim(english.tagline), ""),
                ).label("tagline"),
                trailer.label("trailer_key"),
            )

        return stmt
