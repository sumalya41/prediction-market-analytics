from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/geography/countries")
def get_country_demand(
    platform: str | None = None,
    category: str | None = None,
    region: str | None = None,
    country: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    sort_by: str | None = Query(default="demand_score"),
    sort_order: str = Query(default="desc"),
) -> dict[str, object]:
    filters = {"platform": platform, "category": category, "region": region, "country_code": country}
    df = repository.get_country_demand(filters=filters, limit=limit, offset=offset, sort_by=sort_by, sort_order=sort_order)
    return {"data": to_records(df), "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": len(df), "limit": limit, "offset": offset}}


@router.get("/geography/regions")
def get_regional_demand() -> dict[str, object]:
    df = repository.get_regional_demand()
    return {"data": to_records(df), "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": len(df)}}
