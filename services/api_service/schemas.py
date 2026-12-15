from typing import Literal

from pydantic import BaseModel, Field


class MovieResponse(BaseModel):
    movie_id: int
    title: str
    release_year: int | None
    genres: list[str]
    average_rating: float | None
    ratings_count: int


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
