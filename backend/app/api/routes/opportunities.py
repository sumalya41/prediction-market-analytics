from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/opportunities")
def get_opportunities(
    platform: str | None = None,
    region: str | None = None,
    country: str | None = None,
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    filters = {"platform": platform, "region": region, "country_code": country}
    df = repository.get_expansion_opportunities(filters=filters, limit=limit, offset=offset)
    return {"data": to_records(df), "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": len(df), "limit": limit, "offset": offset}}
