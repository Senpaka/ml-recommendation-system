import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User
from core.database.repositories.movie import MovieRepository
from services.api_service.dependencies import get_db
from services.api_service.schemas import Language, WatchedMoviesResponse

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
    language: Language = "ru-RU",
) -> list[WatchedMoviesResponse]:

    existing_id = session.scalar(select(User.id).where(User.id == user_id))

    if not existing_id:
        logger.warning("User ID %s does not exist", user_id)
        raise HTTPException(status_code=404, detail="User not found")

    repository = MovieRepository(session=session)

    rows = repository.get_watched_movies_by_user(user_id)
    metadata = repository.get_movie_metadata({row[0] for row in rows}, language)

    return [
        WatchedMoviesResponse(movie_id=movie_id, rating=rating, **metadata[movie_id])
        for movie_id, _, rating in rows
        if movie_id in metadata
    ]
