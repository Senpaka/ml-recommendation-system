import logging
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User
from core.database.queries import get_movie_titles, get_users_movies_from_ratings
from services.api_service.dependencies import get_db
from services.api_service.schemas import RecommendationItem
from services.recommendations_service.recommendation import RecommendationService

logger = logging.getLogger(__name__)

MAX_USER_ID = 2**63 - 1
UserId = Annotated[int, Field(ge=1, le=MAX_USER_ID)]

router = APIRouter(
    prefix="/recommendations",
    tags=["recommendations"],
)


@router.get("/batch")
def get_batch_recommendations(
    request: Request,
    user_ids: Annotated[list[UserId], Query(min_length=1, max_length=32)],
    session: Annotated[Session, Depends(get_db)],
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> dict[int, list[dict[str, int | float]]]:

    with session.begin():
        existing_ids = list(
            session.scalars(select(User.id).where(User.id.in_(user_ids)))
        )

        if not existing_ids:
            logger.warning("No existing user IDs provided for recommendations")
            raise HTTPException(status_code=404, detail="No requested users found")

        missing_ids = set(user_ids) - set(existing_ids)

        if missing_ids:
            logger.warning("Some user IDs do not exist: %s", sorted(missing_ids))

        watched_by_user = get_users_movies_from_ratings(session, existing_ids)

    service: RecommendationService = request.app.state.recommendation_service

    return service.recommend_batch(
        user_ids=existing_ids, k=k, exclude_by_user=watched_by_user
    )


@router.get("/{user_id}", response_model=list[RecommendationItem])
def get_recommendations(
    request: Request,
    user_id: Annotated[int, Path(ge=1, le=MAX_USER_ID)],
    session: Annotated[Session, Depends(get_db)],
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> List[RecommendationItem]:

    with session.begin():
        existing_id = session.scalar(select(User.id).where(User.id == user_id))

        if existing_id is None:
            logger.warning("User ID %s does not exist", user_id)
            raise HTTPException(status_code=404, detail=f"User {user_id} not found")

        watched_ids = get_users_movies_from_ratings(session, [user_id]).get(
            user_id, set()
        )

    service: RecommendationService = request.app.state.recommendation_service

    recommendations = service.recommend(user_id=user_id, k=k, exclude_ids=watched_ids)

    movie_ids = [int(item["movie_id"]) for item in recommendations]

    with session.begin():
        titles = get_movie_titles(session, movie_ids)

    result = []

    for item in recommendations:
        movie_id = int(item["movie_id"])
        result.append(
            RecommendationItem(
                movie_id=movie_id,
                score=float(item["score"]),
                title=titles.get(movie_id),
            )
        )

    return result
