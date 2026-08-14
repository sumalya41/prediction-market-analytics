from __future__ import annotations

from typing import Any

import pandas as pd


def normalize_record(row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, value in row.items():
        if isinstance(value, pd.Timestamp):
            normalized[key] = value.isoformat()
        elif isinstance(value, (pd.Series, list, tuple)):
            normalized[key] = list(value)
        else:
            normalized[key] = value
    return normalized


def to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    return [normalize_record(row) for row in df.to_dict(orient="records")]
