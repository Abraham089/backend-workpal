import os

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from backend_workpal.database.database import engine

router = APIRouter(include_in_schema=False)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": os.getenv("APP_VERSION", "local")}


@router.get("/ready")
def ready(response: Response) -> dict[str, str]:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "sin base de datos"}
    return {"status": "ok"}