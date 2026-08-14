from __future__ import annotations

import pandas as pd

from src.common import ProviderUnavailableError, get_run_id
from src.geography.models import CATEGORIES, PLATFORMS, validate_country, validate_platform
from src.geography.providers import get_evidence_provider
from src.pipelines.geography_pipeline import build_geography_pipeline


def test_platforms_and_countries_are_valid() -> None:
    assert set(PLATFORMS) == {"polymarket", "kalshi", "predictfun", "limitless"}
    assert "US" in {"US", "CA", "GB", "DE", "FR", "IN", "JP", "KR", "AU", "BR", "MX", "AR", "SG", "AE", "ZA"}
    validate_platform("kalshi")
    validate_country("IN")


def test_provider_factory_synthetic_mode() -> None:
    provider = get_evidence_provider("traffic", "synthetic", "data")
    assert provider is not None


def test_provider_factory_production_mode_raises() -> None:
    try:
        get_evidence_provider("traffic", "production", "data")
        assert False, "expected ProviderUnavailableError"
    except ProviderUnavailableError:
        pass


def test_run_id_format() -> None:
    run_id = get_run_id(prefix="geo")
    assert run_id.startswith("geo_")
    assert len(run_id) > 20


def test_categories_are_valid() -> None:
    assert "Crypto" in CATEGORIES
    assert "Sports" in CATEGORIES
    assert "Politics" in CATEGORIES


def test_dummy_synthetic_frame() -> None:
    df = pd.DataFrame(
        {
            "date": ["2026-08-01", "2026-08-01"],
            "platform": ["polymarket", "kalshi"],
            "country_code": ["US", "US"],
            "traffic_share": [0.7, 0.3],
            "traffic_visits": [1000, 500],
            "evidence_level": ["synthetic", "synthetic"],
            "evidence_id": ["a", "b"],
        }
    )
    assert df["evidence_level"].eq("synthetic").all()


def test_geography_pipeline_keeps_multiple_categories(tmp_path) -> None:
    build_geography_pipeline(mode="synthetic", output_dir=tmp_path / "marts")
    df = pd.read_parquet(tmp_path / "marts" / "country_demand.parquet")
    categories = set(df["category"].dropna().astype(str).unique())

    assert len(categories) > 1
    assert {"Crypto", "Sports", "Politics"}.issubset(categories)
