from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RecommendationItem(BaseModel):
    movie_id: int
    score: float


class RecommendationResponse(BaseModel):
    recommendations: list[RecommendationItem]


class UserRequest(BaseModel):
    user_id: int = Field(gt=0, description="User ID")
    gender: Literal["M", "F"] | None = None
    age_group: int | None = None
