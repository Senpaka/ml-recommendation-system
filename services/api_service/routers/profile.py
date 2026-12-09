import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User
from core.database.queries import get_watched_movies_by_user
from services.api_service.dependencies import get_db
from services.api_service.schemas import WatchedMoviesResponse

logger = logging.getLogger(__name__)

MAX_USER_ID = 2**63 - 1
UserId = Annotated[int, Field(ge=1, le=MAX_USER_ID)]

router = APIRouter(
    prefix="/profile",
    tags=["profile"],
)


@router.get("/{user_id}/history", response_model=list[WatchedMoviesResponse])
def get_watched_movies(
    user_id: UserId,
    session: Annotated[Session, Depends(get_db)],
) -> list[WatchedMoviesResponse]:
    with session.begin():
        existing_id = session.scalar(select(User.id).where(User.id == user_id))

        if not existing_id:
            logger.warning("User ID %s does not exist", user_id)
            raise HTTPException(status_code=404, detail="User not found")

        rows = get_watched_movies_by_user(session, user_id)

    return [
        WatchedMoviesResponse(movie_id=movie_id, title=title, rating=rating)
        for movie_id, title, rating in rows
    ]
