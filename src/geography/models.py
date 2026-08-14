from __future__ import annotations

from typing import Iterable

import pandas as pd

from src.common import InvalidCategoryError, InvalidCountryError, InvalidPlatformError, SyntheticDataLeakError

PLATFORMS = ["polymarket", "kalshi", "predictfun", "limitless"]

CATEGORIES = [
    "Sports",
    "Crypto",
    "Exotics",
    "Climate and Weather",
    "Mentions",
    "Entertainment",
    "Politics",
    "Financials",
    "Elections",
    "Commodities",
    "Economics",
    "Companies",
    "Science and Technology",
    "Health",
    "World",
    "Transportation",
    "Social",
    "Unknown",
    "Education",
]

COUNTRY_CODES = {
    "US", "CA", "GB", "DE", "FR", "IN", "JP", "KR", "AU", "BR",
    "MX", "AR", "SG", "AE", "ZA", "ES", "IT", "NL", "BE", "CH",
    "SE", "NO", "DK", "IE", "PT", "AT", "PL", "TR", "RU", "CN",
    "HK", "TW", "TH", "ID", "MY", "PH", "VN", "NZ", "EG", "NG",
    "KE", "IL", "SA", "QA", "CL", "CO", "PE", "VE", "EC", "UY",
}

REGION_MAP = {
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

REGULATORY_STATUSES = ["allowed", "restricted", "blocked", "unclear", "unknown"]
EVIDENCE_LEVELS = ["synthetic", "observed", "derived", "estimated"]
DATA_STATUSES = ["synthetic", "observed", "derived", "estimated", "mixed"]


def validate_platform(platform: str) -> None:
    if platform not in PLATFORMS:
        raise InvalidPlatformError(f"Invalid platform: {platform}")


def validate_country(country_code: str) -> None:
    if country_code not in COUNTRY_CODES:
        raise InvalidCountryError(f"Invalid country code: {country_code}")


def validate_category(category: str) -> None:
    if category not in CATEGORIES:
        raise InvalidCategoryError(f"Invalid category: {category}")


def add_region(df: pd.DataFrame, country_col: str = "country_code") -> pd.DataFrame:
    out = df.copy()
    if country_col not in out.columns:
        out["region"] = "Other"
        return out
    out["region"] = out[country_col].map(REGION_MAP).fillna("Other")
    return out


def assert_no_synthetic_observed(df: pd.DataFrame) -> None:
    if {"evidence_level", "data_status"}.issubset(df.columns):
        bad = df[(df["evidence_level"] == "synthetic") & (df["data_status"] == "observed")]
        if not bad.empty:
            raise SyntheticDataLeakError("Synthetic evidence cannot be marked as observed data_status.")


def canonical_country_codes() -> Iterable[str]:
    return sorted(COUNTRY_CODES)
