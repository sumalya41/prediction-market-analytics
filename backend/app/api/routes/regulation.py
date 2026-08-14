from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/regulation")
def get_regulation(
    platform: str | None = None,
    country: str | None = None,
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    filters = {"platform": platform, "country_code": country}
    df = repository.get_regulatory_overlay(filters)
    if limit:
        df = df.iloc[offset: offset + limit].copy()
    return {
        "data": to_records(df),
        "meta": {
            "mode": "synthetic",
            "evidence_level": "synthetic",
            "count": len(df),
            "limit": limit,
            "offset": offset,
            "synthetic_disclaimer": "SYNTHETIC REGULATORY DATA: These classifications are synthetic placeholders for pipeline validation and are not legal conclusions.",
        },
    }
