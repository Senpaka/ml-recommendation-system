import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User
from core.database.queries import get_recommendations_for_users
from services.api_service.dependencies import get_db
from services.api_service.schemas import RecommendationItem

logger = logging.getLogger(__name__)

MAX_USER_ID = 2**63 - 1
UserId = Annotated[int, Field(ge=1, le=MAX_USER_ID)]

router = APIRouter(
    prefix="/recommendations",
    tags=["recommendations"],
)


@router.get("/batch")
def get_batch_recommendations(
    user_ids: Annotated[list[UserId], Query(min_length=1, max_length=32)],
    session: Annotated[Session, Depends(get_db)],
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> dict[int, list[RecommendationItem]]:

    existing_ids = list(session.scalars(select(User.id).where(User.id.in_(user_ids))))

    if not existing_ids:
        logger.warning("No existing user IDs provided for recommendations")
        raise HTTPException(status_code=404, detail="No requested users found")

    missing_ids = set(user_ids) - set(existing_ids)

    if missing_ids:
        logger.warning("Some user IDs do not exist: %s", sorted(missing_ids))

    recommendations = get_recommendations_for_users(
        session=session, user_ids=existing_ids, k=k
    )

    result = {}

    for user_id in existing_ids:
        items = recommendations.get(user_id, [])

        result[user_id] = [
            RecommendationItem(movie_id=movie_id, score=score, title=title)
            for movie_id, score, title in items
        ]

    return result


@router.get("/{user_id}", response_model=list[RecommendationItem])
def get_recommendations(
    user_id: Annotated[int, Path(ge=1, le=MAX_USER_ID)],
    session: Annotated[Session, Depends(get_db)],
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[RecommendationItem]:

    existing_id = session.scalar(select(User.id).where(User.id == user_id))

    if existing_id is None:
        logger.warning("User ID %s does not exist", user_id)
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    recommendations = get_recommendations_for_users(
        session=session, user_ids=[user_id], k=k
    )[user_id]

    result = []

    for movie_id, score, title in recommendations:
        result.append(
            RecommendationItem(
                movie_id=movie_id,
                score=score,
                title=title,
            )
        )

    return result
