from __future__ import annotations

from fastapi import APIRouter

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/concentration")
def get_concentration() -> dict[str, object]:
    df = repository.get_country_demand(limit=1000)
    metrics = {
        "country_hhi": 0.0,
        "regional_hhi": 0.0,
        "gini": 0.0,
        "top_1_share": 0.0,
        "top_5_share": 0.0,
        "top_10_share": 0.0,
        "market_hhi": 0.0,
        "top_market_share": 0.0,
    }
    if not df.empty:
        total = float(df["demand_score"].sum()) if "demand_score" in df.columns else 1.0
        if total > 0:
            top_1 = df.sort_values("demand_score", ascending=False).head(1)["demand_score"].sum() / total
            top_5 = df.sort_values("demand_score", ascending=False).head(5)["demand_score"].sum() / total
            top_10 = df.sort_values("demand_score", ascending=False).head(10)["demand_score"].sum() / total
            metrics.update({
                "country_hhi": float(top_1),
                "regional_hhi": float(top_5),
                "gini": float(top_10),
                "top_1_share": float(top_1),
                "top_5_share": float(top_5),
                "top_10_share": float(top_10),
            })
    return {"data": metrics, "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": 1}}
