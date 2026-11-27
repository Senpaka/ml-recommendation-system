import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from services.api_service.dependencies import get_db

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/health",
    tags=["health"],
)


@router.get("/")
def health() -> dict[str, str]:
    return {
        "status": "ok",
    }


@router.get("/ready")
def health_db(session: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database connection failed")
        raise HTTPException(
            status_code=503, detail="Failed connection to database"
        ) from exc
    return {"status": "ok"}
