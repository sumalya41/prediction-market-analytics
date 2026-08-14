from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd


def winsorize_series(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    if series.empty:
        return series
    q = series.quantile([lower, upper])
    lo = q.iloc[0]
    hi = q.iloc[1]
    if pd.isna(lo) or pd.isna(hi):
        return series
    return series.clip(lower=float(lo), upper=float(hi))


def normalize_minmax(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    min_v = series.min()
    max_v = series.max()
    if pd.isna(min_v) or pd.isna(max_v) or max_v == min_v:
        return pd.Series(0.5, index=series.index)
    return ((series - min_v) / (max_v - min_v)).clip(0.0, 1.0)


def normalize_robust_percentile(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    return series.rank(pct=True, method="average").clip(0.0, 1.0)


def normalize_zscore(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    mean = series.mean()
    std = series.std()
    if pd.isna(mean) or pd.isna(std) or std == 0:
        return pd.Series(0.5, index=series.index)
    z = (series - mean) / std
    zmin = z.min()
    zmax = z.max()
    if pd.isna(zmin) or pd.isna(zmax) or zmax == zmin:
        return pd.Series(0.5, index=series.index)
    return ((z - zmin) / (zmax - zmin)).clip(0.0, 1.0)


def normalize_series(series: pd.Series, method: str = "minmax", winsorize: bool = False, lower_quantile: float = 0.01, upper_quantile: float = 0.99) -> pd.Series:
    s = series.astype(float)
    if winsorize:
        s = winsorize_series(s, lower_quantile, upper_quantile)
    if method == "minmax":
        return normalize_minmax(s)
    if method == "robust_percentile":
        return normalize_robust_percentile(s)
    if method == "zscore":
        return normalize_zscore(s)
    raise ValueError(f"Unknown normalization method: {method}")


def renormalize_missing_components(score: float, weights: Sequence[float], available: Sequence[bool]) -> float:
    available_weights = [w for w, is_avail in zip(weights, available) if is_avail]
    if not available_weights:
        return 0.0
    return float(score * sum(available_weights) / sum(available_weights))
