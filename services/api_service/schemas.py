from typing import Literal

from pydantic import BaseModel, Field

Language = Literal["ru-RU", "en-US"]


class MovieResponse(BaseModel):
    movie_id: int
    title: str
    release_year: int | None
    genres: list[str]
    average_rating: float | None
    ratings_count: int
    original_title: str | None
    poster_path: str | None


class RecommendationItem(MovieResponse):
    score: float


class RecommendationResponse(BaseModel):
    recommendations: list[RecommendationItem]


class UserRequest(BaseModel):
    user_id: int = Field(gt=0, description="User ID")
    gender: Literal["M", "F"] | None = None
    age_group: int | None = None


class WatchedMoviesResponse(MovieResponse):
    rating: int | None = None


class MovieInfoResponse(MovieResponse):
    rating_dist: list[int] = Field(
        min_length=5,
        max_length=5,
    )
    overview: str | None
    tagline: str | None
    backdrop_path: str | None
    runtime: int | None
    tmdb_id: int | None
    imdb_id: str | None
    tmdb_vote_average: float | None
    tmdb_vote_count: int | None
    trailer_key: str | None


class SimilarMovieResponse(MovieResponse):
    position: int
    similarity: float
