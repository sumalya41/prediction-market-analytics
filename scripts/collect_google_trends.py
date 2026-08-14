"""Collect Google Trends demand proxies for prediction-market platforms."""

from __future__ import annotations

import argparse
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

PLATFORMS = ["Polymarket", "Kalshi", "predict.fun", "Limitless Exchange"]
BASELINE_KEYWORD = "prediction markets"
DEFAULT_COUNTRY_TIMEFRAME = "today 12-m"
DEFAULT_TIMESERIES_TIMEFRAME = "today 5-y"
DEFAULT_OUTPUT_DIR = Path("data/outputs/csv")


def _get_trend_request_cls():
    try:
        from pytrends.request import TrendReq
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "pytrends is required. Install with: pip install pytrends"
        ) from exc
    return TrendReq


def _collect_keywords(
    platforms: list[str],
    baseline_keyword: str,
) -> list[str]:
    keywords = [*platforms, baseline_keyword]
    return list(dict.fromkeys(keywords))


def interest_by_country(
    keywords: list[str],
    timeframe: str = DEFAULT_COUNTRY_TIMEFRAME,
    sleep_seconds: float = 2.0,
    trend_request_cls=None,
) -> pd.DataFrame:
    trend_cls = trend_request_cls or _get_trend_request_cls()
    pytrends = trend_cls(hl="en-US", tz=0)
    frames: list[pd.DataFrame] = []

    for keyword in keywords:
        pytrends.build_payload([keyword], timeframe=timeframe, geo="")
        frame = pytrends.interest_by_region(
            resolution="COUNTRY",
            inc_low_vol=True,
            inc_geo_code=True,
        )
        if keyword not in frame.columns:
            raise ValueError(f"Keyword '{keyword}' not found in Trends response")

        frame = frame.rename(columns={keyword: "interest"}).reset_index()
        frame["keyword"] = keyword
        frames.append(frame)

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    if not frames:
        return pd.DataFrame(columns=["geoName", "geoCode", "interest", "keyword"])

    return pd.concat(frames, ignore_index=True)


def daily_interest_timeseries(
    keywords: list[str],
    timeframe: str = DEFAULT_TIMESERIES_TIMEFRAME,
    sleep_seconds: float = 2.0,
    trend_request_cls=None,
) -> pd.DataFrame:
    """Collect global daily interest over time for event-study overlays."""
    trend_cls = trend_request_cls or _get_trend_request_cls()
    pytrends = trend_cls(hl="en-US", tz=0)
    frames: list[pd.DataFrame] = []

    for keyword in keywords:
        pytrends.build_payload([keyword], timeframe=timeframe, geo="")
        frame = pytrends.interest_over_time().reset_index()
        if keyword not in frame.columns:
            raise ValueError(f"Keyword '{keyword}' not found in Trends response")

        frame = frame.rename(columns={keyword: "interest"})
        frame["keyword"] = keyword
        frames.append(frame)

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    if not frames:
        return pd.DataFrame(columns=["date", "interest", "isPartial", "keyword"])

    return pd.concat(frames, ignore_index=True)


def normalize_country_interest(
    country_df: pd.DataFrame,
    baseline_keyword: str = BASELINE_KEYWORD,
) -> pd.DataFrame:
    baseline = country_df[country_df["keyword"] == baseline_keyword].copy()
    if baseline.empty:
        raise ValueError(f"Baseline keyword '{baseline_keyword}' not present in country dataframe")

    baseline = baseline[["geoName", "geoCode", "interest"]].rename(
        columns={"interest": "baseline_interest"}
    )

    platforms = country_df[country_df["keyword"] != baseline_keyword].copy()
    merged = platforms.merge(baseline, on=["geoName", "geoCode"], how="left")
    merged["relative_to_baseline_index"] = (
        (merged["interest"] / merged["baseline_interest"] * 100)
        .where(merged["baseline_interest"] > 0)
        .round(2)
    )
    return merged


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect Google Trends datasets")
    parser.add_argument(
        "--platform",
        dest="platforms",
        action="append",
        default=None,
        help="Platform keyword to collect. Can be provided multiple times.",
    )
    parser.add_argument(
        "--baseline",
        default=BASELINE_KEYWORD,
        help="Baseline keyword used to normalize country-level demand.",
    )
    parser.add_argument(
        "--country-timeframe",
        default=DEFAULT_COUNTRY_TIMEFRAME,
        help="Google Trends timeframe for country snapshot (default: today 12-m).",
    )
    parser.add_argument(
        "--timeseries-timeframe",
        default=DEFAULT_TIMESERIES_TIMEFRAME,
        help="Google Trends timeframe for over-time series (default: today 5-y).",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=2.0,
        help="Delay between requests to reduce rate-limit risk.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="CSV output folder (default: data/outputs/csv).",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    selected_platforms = args.platforms or PLATFORMS
    keywords = _collect_keywords(selected_platforms, args.baseline)

    country_df = interest_by_country(
        keywords=keywords,
        timeframe=args.country_timeframe,
        sleep_seconds=args.sleep_seconds,
    )
    normalized_country_df = normalize_country_interest(country_df, baseline_keyword=args.baseline)
    timeseries_df = daily_interest_timeseries(
        keywords=keywords,
        timeframe=args.timeseries_timeframe,
        sleep_seconds=args.sleep_seconds,
    )

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    country_file = output_dir / f"trends_interest_by_country_{timestamp}.csv"
    normalized_file = output_dir / f"trends_interest_by_country_normalized_{timestamp}.csv"
    timeseries_file = output_dir / f"trends_interest_timeseries_{timestamp}.csv"

    country_df.to_csv(country_file, index=False)
    normalized_country_df.to_csv(normalized_file, index=False)
    timeseries_df.to_csv(timeseries_file, index=False)

    print(f"Saved {len(country_df)} rows -> {country_file}")
    print(f"Saved {len(normalized_country_df)} rows -> {normalized_file}")
    print(f"Saved {len(timeseries_df)} rows -> {timeseries_file}")


if __name__ == "__main__":
    main()
