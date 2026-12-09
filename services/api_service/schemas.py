from typing import Literal

from pydantic import BaseModel, Field


class RecommendationItem(BaseModel):
    movie_id: int
    score: float
    title: str | None = None


class RecommendationResponse(BaseModel):
    recommendations: list[RecommendationItem]


class UserRequest(BaseModel):
    user_id: int = Field(gt=0, description="User ID")
    gender: Literal["M", "F"] | None = None
    age_group: int | None = None


class WatchedMoviesResponse(BaseModel):
    movie_id: int
    title: str
    rating: int | None = None
