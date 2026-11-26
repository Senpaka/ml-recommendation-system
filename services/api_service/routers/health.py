import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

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
def health_db(session: Session = Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    """
    Check database connection
    """

    try:
        session.execute(text("SELECT 1"))
        return {
            "status": "ok",
        }
    
    except Exception as e:
        logger.exception("Database connection failed")
        return HTTPException(
            status_code=503,
            detail="Failed connection to database"
        )
