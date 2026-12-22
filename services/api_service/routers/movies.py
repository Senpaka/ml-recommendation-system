import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.movies import Movie
from core.database.repositories.movie import MovieRepository
from core.database.repositories.recommendation import RecommendationRepository
from services.api_service.dependencies import get_db
from services.api_service.schemas import (
    Language,
    MovieInfoResponse,
    SimilarMovieResponse,
)

logger = logging.getLogger(__name__)

MAX_MOVIE_ID = 2**63 - 1
MovieID = Annotated[
    int,
    Path(ge=1, le=MAX_MOVIE_ID),
]

router = APIRouter(
    prefix="/movies",
    tags=["movies"],
)


@router.get("/{movie_id}", response_model=MovieInfoResponse)
def get_info(
    movie_id: MovieID,
    session: Annotated[Session, Depends(get_db)],
    language: Language = "ru-RU",
) -> MovieInfoResponse:

    repository = MovieRepository(session=session)
    info = repository.get_movie_info(movie_id=movie_id, language=language)

    if info is None:
        logger.warning("Movie ID %s does not exist", movie_id)
        raise HTTPException(status_code=404, detail="Movies not found")

    return MovieInfoResponse(**info)


@router.get("/{movie_id}/similar", response_model=list[SimilarMovieResponse])
def get_similar(
    movie_id: MovieID,
    session: Annotated[Session, Depends(get_db)],
    language: Language = "ru-RU",
    k: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[SimilarMovieResponse]:

    existing_id = session.scalar(select(Movie.id).where(Movie.id == movie_id))

    if existing_id is None:
        logger.warning("Movie ID %s does not exist", movie_id)
        raise HTTPException(status_code=404, detail=f"Movie {movie_id} not found")

    recommendation_repository = RecommendationRepository(session=session)
    movie_repository = MovieRepository(session=session)

    similar_movies = recommendation_repository.get_similar_movies(
        movie_id=movie_id,
        k=k,
    )

    metadata = movie_repository.get_movie_metadata(
        movie_ids={item[0] for item in similar_movies}, language=language
    )

    return [
        SimilarMovieResponse(
            movie_id=sim_movie_id,
            similarity=similarity,
            position=position,
            **metadata[sim_movie_id],
        )
        for sim_movie_id, position, similarity, _ in similar_movies
    ]
