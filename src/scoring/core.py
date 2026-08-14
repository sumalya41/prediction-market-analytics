from __future__ import annotations

import numpy as np
import pandas as pd

from src.common import ReconciliationError


def weighted_component_score(df: pd.DataFrame, components: list[str], weights: dict[str, float], prefix: str) -> pd.DataFrame:
    out = df.copy()
    numerator = pd.Series(0.0, index=out.index)
    available_weight = pd.Series(0.0, index=out.index)
    missing_values: list[str] = []

    for component in components:
        w = float(weights.get(component, 0.0))
        s = out[component].astype(float) if component in out.columns else pd.Series(np.nan, index=out.index)
        missing_mask = s.isna()
        numerator = numerator + s.fillna(0.0) * w
        available_weight = available_weight + (~missing_mask).astype(float) * w
        missing_values.append(component if missing_mask.any() else "")

    available_weight = available_weight.replace(0.0, np.nan)
    score = numerator / available_weight
    score = score.fillna(0.0).clip(0.0, 1.0)

    out[f"{prefix}_score"] = score
    out[f"{prefix}_missing_components"] = [
        ",".join([m for m in missing_values if m]) if any(m for m in missing_values) else "" for _ in range(len(out))
    ]
    out[f"{prefix}_available_weight_sum"] = available_weight.fillna(0.0)
    out[f"{prefix}_calculation_method"] = "weighted_mean"
    return out


def hhi(values: pd.Series) -> float | None:
    values = values.dropna().astype(float)
    values = values[values >= 0]
    if values.empty:
        return None
    total = values.sum()
    if total == 0:
        return None
    shares = values / total
    return float((shares ** 2).sum())


def gini(values: pd.Series) -> float | None:
    values = values.dropna().astype(float)
    values = values[values >= 0]
    if values.empty:
        return None
    total = values.sum()
    if total == 0:
        return None
    n = len(values)
    if n == 1:
        return 0.0
    sorted_values = values.sort_values().reset_index(drop=True)
    cumulative = float((np.arange(1, n + 1) * sorted_values).sum())
    gini_value = (2.0 * cumulative - (n + 1.0) * total) / (n * total)
    return float(np.clip(gini_value, 0.0, 1.0))


def reconcile_country_volume(demand: pd.DataFrame, platform_totals: pd.DataFrame, tolerance: float = 1e-8, warning_tolerance: float = 1e-6) -> pd.DataFrame:
    keys = ["date", "platform", "category"]
    country_alloc = demand.groupby(keys, as_index=False).agg(country_allocated_volume=("estimated_volume", "sum"))
    totals = platform_totals[keys + ["volume"]].rename(columns={"volume": "platform_total_volume"})
    rec = country_alloc.merge(totals, on=keys, how="outer")
    rec["country_allocated_volume"] = rec["country_allocated_volume"].fillna(0.0)
    rec["platform_total_volume"] = rec["platform_total_volume"].fillna(0.0)
    rec["absolute_error"] = (rec["country_allocated_volume"] - rec["platform_total_volume"]).abs()
    rec["relative_error"] = rec["absolute_error"] / rec["platform_total_volume"].replace(0.0, np.nan)
    rec["relative_error"] = rec["relative_error"].fillna(0.0)

    def _status(row: pd.Series) -> str:
        if row["absolute_error"] <= tolerance:
            return "PASS"
        if row["absolute_error"] <= warning_tolerance:
            return "WARNING"
        return "FAIL"

    rec["status"] = rec.apply(_status, axis=1)
    if (rec["status"] == "FAIL").any():
        raise ReconciliationError("Reconciliation failed for at least one platform/category/date group.")
    return rec
