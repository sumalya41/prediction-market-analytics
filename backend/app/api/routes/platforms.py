from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/platforms")
def get_platforms(
    platform: str | None = None,
    country: str | None = None,
    region: str | None = None,
    category: str | None = None,
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    df = repository.get_country_demand(filters={"platform": platform, "country_code": country, "region": region, "category": category}, limit=limit, offset=offset)
    return {"data": to_records(df), "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": len(df), "limit": limit, "offset": offset}}
