from __future__ import annotations

import pandas as pd

from scripts.collect_google_trends import daily_interest_timeseries
from scripts.collect_google_trends import interest_by_country
from scripts.collect_google_trends import normalize_country_interest


class FakeTrendReq:
    def __init__(self, hl: str, tz: int) -> None:
        self.keyword = ""

    def build_payload(self, keywords: list[str], timeframe: str, geo: str) -> None:
        self.keyword = keywords[0]

    def interest_by_region(self, resolution: str, inc_low_vol: bool, inc_geo_code: bool) -> pd.DataFrame:
        return pd.DataFrame(
            {
                self.keyword: [40, 60],
                "geoCode": ["US", "CA"],
            },
            index=pd.Index(["United States", "Canada"], name="geoName"),
        )

    def interest_over_time(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                self.keyword: [10, 15],
                "isPartial": [False, False],
            },
            index=pd.date_range("2026-01-01", periods=2, freq="D", name="date"),
        )


def test_interest_by_country_and_normalization() -> None:
    keywords = ["Polymarket", "prediction markets"]
    country_df = interest_by_country(
        keywords=keywords,
        timeframe="today 12-m",
        sleep_seconds=0,
        trend_request_cls=FakeTrendReq,
    )

    assert set(country_df["keyword"].unique()) == set(keywords)
    assert "geoName" in country_df.columns
    assert "geoCode" in country_df.columns
    assert "interest" in country_df.columns

    normalized = normalize_country_interest(country_df, baseline_keyword="prediction markets")
    assert "relative_to_baseline_index" in normalized.columns
    assert normalized["relative_to_baseline_index"].notna().all()


def test_daily_interest_timeseries() -> None:
    ts_df = daily_interest_timeseries(
        keywords=["Kalshi", "prediction markets"],
        timeframe="today 5-y",
        sleep_seconds=0,
        trend_request_cls=FakeTrendReq,
    )

    assert set(ts_df["keyword"].unique()) == {"Kalshi", "prediction markets"}
    assert "date" in ts_df.columns
    assert "interest" in ts_df.columns
    assert "isPartial" in ts_df.columns
