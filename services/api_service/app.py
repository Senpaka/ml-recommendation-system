import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from core.logging_config import setup_logging
from core.settings import get_settings
from services.api_service.routers.health import router as health_router
from services.api_service.routers.movies import router as movies_router
from services.api_service.routers.profile import router as profile_router
from services.api_service.routers.recommendations import (
    router as recommendations_router,
)
from services.api_service.routers.root import router as root_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    setup_logging()

    engine = create_engine(get_settings().database_url, pool_pre_ping=True)

    try:
        app.state.session_factory = sessionmaker(bind=engine)
        yield
    finally:
        engine.dispose()
        logger.info("Application is shutting down")


app = FastAPI(
    version="0.0.1b",
    title="Recommendation system",
    description="API for recommendation system",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(root_router)
app.include_router(recommendations_router)
app.include_router(profile_router)
app.include_router(movies_router)
