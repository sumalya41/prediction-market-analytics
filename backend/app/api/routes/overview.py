from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/overview")
def get_overview() -> dict[str, object]:
    country = repository.get_country_demand(limit=1000)
    region = repository.get_regional_demand()
    opportunities = repository.get_expansion_opportunities(limit=10)
    meta = repository.get_metadata()
    data = {
        "total_estimated_volume": float(country["demand_score"].sum()) if not country.empty else 0.0,
        "total_estimated_participants": float(country["confidence_score"].sum()) if not country.empty else 0.0,
        "country_count": int(country["country_code"].nunique()) if not country.empty else 0,
        "platform_count": int(country["platform"].nunique()) if not country.empty else 0,
        "category_count": int(country["category"].nunique()) if not country.empty else 0,
        "region_count": int(country["region"].nunique()) if not country.empty else 0,
        "top_countries": to_records(country.groupby("country_code", as_index=False).agg(demand_score=("demand_score", "sum")).sort_values("demand_score", ascending=False).head(10)),
        "top_platforms": to_records(country.groupby("platform", as_index=False).agg(demand_score=("demand_score", "sum")).sort_values("demand_score", ascending=False).head(10)),
        "top_categories": to_records(country.groupby("category", as_index=False).agg(demand_score=("demand_score", "sum")).sort_values("demand_score", ascending=False).head(10)),
        "geographic_concentration": {"top_1_share": 1.0 if not country.empty else 0.0},
        "top_expansion_markets": to_records(opportunities.head(10)),
        "regulatory_summary": {"allowed": 0, "restricted": 0, "blocked": 0, "unclear": 0, "unknown": 0},
        "confidence_summary": {"high": 0, "medium": 0, "low": 0},
    }
    return {
        "data": data,
        "meta": {
            "mode": meta["mode"],
            "evidence_level": meta["evidence_level"],
            "run_id": meta["run_id"],
            "method_versions": meta["method_versions"],
            "generated_at": meta["generated_at"],
            "count": 1,
            "limit": 1,
            "offset": 0,
        },
    }
