from fastapi import APIRouter
from fastapi.responses import FileResponse

from core.paths import PROJECT_ROOT

router = APIRouter(
    tags=["root"],
)


@router.get("/")
def root() -> dict[str, str]:
    return {
        "describe": "API for recommendations system",
        "version": "0.0.1b",
        "docs": "/docs",
    }


@router.get("/frontend", include_in_schema=False)
def frontend() -> FileResponse:
    return FileResponse(PROJECT_ROOT / "frontend" / "legacy.html")
