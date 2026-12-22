import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User
from core.database.repositories.movie import MovieRepository
from core.database.repositories.recommendation import RecommendationRepository
from services.api_service.dependencies import get_db
from services.api_service.schemas import Language, RecommendationItem

logger = logging.getLogger(__name__)

MAX_USER_ID = 2**63 - 1
UserId = Annotated[int, Field(ge=1, le=MAX_USER_ID)]

router = APIRouter(
    prefix="/recommendations",
    tags=["recommendations"],
)


def _load_recommendations(
    recommendation_repository: RecommendationRepository,
    movie_repository: MovieRepository,
    user_ids: list[int],
    language: str,
    k: int,
) -> dict[int, list[RecommendationItem]]:

    rows = recommendation_repository.get_recommendations_for_users(user_ids, k)
    metadata = movie_repository.get_movie_metadata(
        {movie_id for items in rows.values() for movie_id, _, _ in items},
        language,
    )
    return {
        user_id: [
            RecommendationItem(movie_id=movie_id, score=score, **metadata[movie_id])
            for movie_id, score, _ in items
            if movie_id in metadata
        ]
        for user_id, items in rows.items()
    }


@router.get("/batch")
def get_batch_recommendations(
    user_ids: Annotated[list[UserId], Query(min_length=1, max_length=32)],
    session: Annotated[Session, Depends(get_db)],
    language: Language = "ru-RU",
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> dict[int, list[RecommendationItem]]:

    existing_ids = list(session.scalars(select(User.id).where(User.id.in_(user_ids))))

    if not existing_ids:
        logger.warning("No existing user IDs provided for recommendations")
        raise HTTPException(status_code=404, detail="No requested users found")

    missing_ids = set(user_ids) - set(existing_ids)

    if missing_ids:
        logger.warning("Some user IDs do not exist: %s", sorted(missing_ids))

    recommendation_repository = RecommendationRepository(session=session)
    movie_repository = MovieRepository(session=session)

    return _load_recommendations(
        recommendation_repository, movie_repository, existing_ids, language, k
    )


@router.get("/{user_id}", response_model=list[RecommendationItem])
def get_recommendations(
    user_id: Annotated[int, Path(ge=1, le=MAX_USER_ID)],
    session: Annotated[Session, Depends(get_db)],
    language: Language = "ru-RU",
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[RecommendationItem]:

    existing_id = session.scalar(select(User.id).where(User.id == user_id))

    if existing_id is None:
        logger.warning("User ID %s does not exist", user_id)
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    return _load_recommendations(
        RecommendationRepository(session),
        MovieRepository(session),
        [user_id],
        language,
        k,
    )[user_id]
