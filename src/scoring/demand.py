from __future__ import annotations

import pandas as pd

from src.geography.models import add_region


def compute_activity_score(df: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    out = df.copy()
    out["activity_score"] = (
        out.get("traffic_component", 0.0) * weights.get("traffic", 0.0)
        + out.get("wallet_component", 0.0) * weights.get("wallet", 0.0)
        + out.get("participant_component", 0.0) * weights.get("participant", 0.0)
    )
    out["activity_score"] = out["activity_score"].clip(0.0, 1.0)
    return out


def compute_interest_score(df: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    out = df.copy()
    out["interest_score"] = (
        out.get("search_interest", 0.0) * weights.get("search", 0.0)
        + out.get("social_interest", 0.0) * weights.get("social", 0.0)
        + out.get("traffic_interest", 0.0) * weights.get("traffic", 0.0)
    )
    out["interest_score"] = out["interest_score"].clip(0.0, 1.0)
    return out


def compute_participation_score(df: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    out = df.copy()
    out["participation_score"] = (
        out.get("active_wallet_share", 0.0) * weights.get("active_wallet", 0.0)
        + out.get("participant_share", 0.0) * weights.get("participant", 0.0)
    )
    out["participation_score"] = out["participation_score"].clip(0.0, 1.0)
    return out


def compute_demand_score(df: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    out = df.copy()
    out["demand_score"] = (
        out["activity_score"] * weights.get("activity", 0.45)
        + out["interest_score"] * weights.get("interest", 0.35)
        + out["participation_score"] * weights.get("participation", 0.20)
    )
    out["demand_score"] = out["demand_score"].clip(0.0, 1.0)
    return out
