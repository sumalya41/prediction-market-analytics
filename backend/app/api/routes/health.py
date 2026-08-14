from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.app.config import DATA_MODE

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "mode": DATA_MODE,
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
