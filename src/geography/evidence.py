from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from src.common import InvalidCountryError, InvalidEvidenceError, InvalidPlatformError
from src.geography.models import CATEGORIES, COUNTRY_CODES, PLATFORMS, REGULATORY_STATUSES, validate_category, validate_country, validate_platform


@dataclass
class Evidence:
    evidence_id: str
    timestamp: str
    platform: str
    country_code: str
    region: str
    category: str | None
    evidence_type: str
    metric: str
    value: float
    unit: str
    source: str
    source_id: str
    evidence_level: str
    confidence: float
    method: str
    metadata: dict[str, Any] = field(default_factory=dict)


def normalize_evidence(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw evidence rows into a canonical evidence table."""
    if raw_df.empty:
        return pd.DataFrame(columns=[
            "evidence_id", "timestamp", "platform", "country_code", "region", "category",
            "evidence_type", "metric", "value", "unit", "source", "source_id",
            "evidence_level", "confidence", "method", "metadata"
        ])

    df = raw_df.copy()
    required_cols = {
        "evidence_id", "timestamp", "platform", "country_code", "evidence_type", "metric",
        "value", "unit", "source", "source_id", "evidence_level", "confidence", "method"
    }
    missing = sorted(required_cols - set(df.columns))
    if missing:
        raise InvalidEvidenceError(f"Missing required evidence columns: {missing}")

    df["country_code"] = df["country_code"].astype(str).str.upper()
    for code in df["country_code"]:
        if code not in COUNTRY_CODES:
            raise InvalidCountryError(f"Invalid country code: {code}")
    for platform in df["platform"]:
        validate_platform(str(platform))
    if "category" in df.columns:
        for category in df["category"].dropna().astype(str):
            validate_category(category)
    if "value" in df.columns:
        if pd.to_numeric(df["value"], errors="coerce").isna().any():
            raise InvalidEvidenceError("Evidence value must be numeric")
        if (pd.to_numeric(df["value"], errors="coerce") < 0).any():
            raise InvalidEvidenceError("Evidence value cannot be negative")
    if "evidence_level" in df.columns:
        invalid = set(df["evidence_level"]) - {"synthetic", "observed", "derived", "estimated"}
        if invalid:
            raise InvalidEvidenceError(f"Invalid evidence level: {sorted(invalid)}")
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        if df["timestamp"].isna().any():
            raise InvalidEvidenceError("Evidence timestamp is required")
        df["timestamp"] = df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    if "region" not in df.columns:
        region_map = {
            "US": "North America",
            "CA": "North America",
            "MX": "Latin America",
            "BR": "Latin America",
            "AR": "Latin America",
            "GB": "Europe",
            "DE": "Europe",
            "FR": "Europe",
            "IN": "Asia-Pacific",
            "JP": "Asia-Pacific",
            "KR": "Asia-Pacific",
            "AU": "Asia-Pacific",
            "SG": "Asia-Pacific",
            "AE": "Middle East",
            "ZA": "Africa",
        }
        df["region"] = df["country_code"].map(region_map).fillna("Other")

    if "metadata" not in df.columns:
        df["metadata"] = [{} for _ in range(len(df))]
    else:
        df["metadata"] = df["metadata"].apply(lambda x: x if isinstance(x, dict) else {})

    df["evidence_level"] = df["evidence_level"].astype(str)
    df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce").fillna(0.0)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["method"] = df["method"].fillna("synthetic_fixture").astype(str)
    df = df.drop_duplicates(subset=["evidence_id"], keep="first")
    return df
