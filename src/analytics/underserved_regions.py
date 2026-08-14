from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import re
import time
from pathlib import Path

import pandas as pd
import requests

from ingest.settings import get_secret, get_setting

DEFAULT_OUTPUT_DIR = Path("data/outputs/csv")
DEFAULT_MARTS_DIR = Path("data/marts")
METHOD_VERSION = "phase4_social_signals_v1"
EVIDENCE_LEVEL = "mixed"

SIGNAL_TERMS = [
    "vpn",
    "blocked",
    "not available",
    "outside us",
    "geo-restrict",
    "geoblock",
    "access from",
    "banned in",
    "can i use",
    "is available in",
]

PLATFORMS = {
    "Polymarket": {
        "lunarcrush_topic": "polymarket",
        "subreddits": ["Polymarket", "PredictionMarkets", "CryptoCurrency"],
        "trends_queries": [
            "Polymarket VPN",
            "Polymarket USA",
            "access Polymarket from",
            "Polymarket blocked",
        ],
    },
    "Kalshi": {
        "lunarcrush_topic": "kalshi",
        "subreddits": ["kalshi", "PredictionMarkets"],
        "trends_queries": [
            "Kalshi outside US",
            "Kalshi international",
            "Kalshi VPN",
            "is Kalshi available in",
        ],
    },
    "Predict.fun": {
        "lunarcrush_topic": "predict.fun",
        "subreddits": ["PredictionMarkets", "blast"],
        "trends_queries": [
            "Predict.fun VPN",
            "Predict.fun access",
            "Predict.fun blocked",
        ],
    },
    "Limitless": {
        "lunarcrush_topic": "limitless exchange",
        "subreddits": ["PredictionMarkets", "based"],
        "trends_queries": [
            "Limitless exchange VPN",
            "Limitless prediction market access",
            "Limitless exchange blocked",
        ],
    },
}

COUNTRY_FOCUS = [
    "United States",
    "United Kingdom",
    "Canada",
    "Australia",
    "India",
    "Nigeria",
    "Philippines",
    "Vietnam",
    "Indonesia",
    "Brazil",
    "Turkey",
    "South Korea",
    "Japan",
    "Germany",
    "France",
    "United Arab Emirates",
    "Pakistan",
    "South Africa",
    "Mexico",
    "Argentina",
]

LUNARCRUSH_BASE_URL = "https://lunarcrush.com/api4/public/topic/{topic}/v1"


@dataclass(frozen=True)
class SocialSignalOutputs:
    lunar_csv: Path
    trends_country_csv: Path
    trends_summary_csv: Path
    reddit_csv: Path
    phase4_summary_csv: Path
    phase4_summary_md: Path
    underserved_mart_parquet: Path
    country_platform_demand_csv: Path
    country_platform_demand_parquet: Path


def _normalize_series(series: pd.Series) -> pd.Series:
    as_float = pd.to_numeric(series, errors="coerce").fillna(0.0)
    maximum = float(as_float.max())
    if maximum <= 0:
        return as_float * 0.0
    return as_float / maximum


def _build_country_pattern() -> re.Pattern[str]:
    return re.compile(r"\\b(" + "|".join(re.escape(country) for country in COUNTRY_FOCUS) + r")\\b", re.IGNORECASE)


def collect_lunarcrush_baseline(*, sleep_seconds: float = 1.2) -> pd.DataFrame:
    api_key = get_secret("LUNARCRUSH_API_KEY")
    if not api_key:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for platform, cfg in PLATFORMS.items():
        topic = str(cfg["lunarcrush_topic"])
        url = LUNARCRUSH_BASE_URL.format(topic=topic)
        headers = {"Authorization": f"Bearer {api_key}"}

        try:
            response = requests.get(url, headers=headers, timeout=20)
            if response.status_code == 404:
                rows.append({"platform": platform, "topic": topic, "error": "topic_not_found"})
            elif response.status_code == 429:
                rows.append({"platform": platform, "topic": topic, "error": "rate_limited"})
            else:
                response.raise_for_status()
                data = response.json().get("data", {})
                sentiment = data.get("sentiment")
                if isinstance(data.get("types_sentiment"), dict):
                    sentiment = data["types_sentiment"].get("average", sentiment)
                rows.append(
                    {
                        "platform": platform,
                        "topic": topic,
                        "interactions_24h": data.get("interactions_24h"),
                        "num_posts_24h": data.get("num_contributors") or data.get("num_posts"),
                        "social_dominance": data.get("social_dominance"),
                        "sentiment": sentiment,
                        "trend": data.get("trend"),
                        "error": "",
                    }
                )
        except requests.RequestException as exc:
            rows.append({"platform": platform, "topic": topic, "error": str(exc)})

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return pd.DataFrame(rows)


def collect_google_trends_geo(*, timeframe: str = "today 3-m", sleep_seconds: float = 3.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    from pytrends.request import TrendReq

    pytrends = TrendReq(hl="en-US", tz=0)
    all_rows: list[pd.DataFrame] = []

    for platform, cfg in PLATFORMS.items():
        for query in cfg["trends_queries"]:
            try:
                pytrends.build_payload([query], timeframe=timeframe, geo="")
                frame = pytrends.interest_by_region(resolution="COUNTRY", inc_low_vol=True)
                frame = frame.reset_index()
                country_col = "geoName" if "geoName" in frame.columns else frame.columns[0]
                value_col = query if query in frame.columns else frame.columns[-1]
                normalized = frame.rename(columns={country_col: "country", value_col: "interest"})
                normalized["query"] = query
                normalized["platform"] = platform
                all_rows.append(normalized[["country", "query", "interest", "platform"]])
            except Exception:
                continue
            if sleep_seconds > 0:
                time.sleep(sleep_seconds)

    if not all_rows:
        empty_long = pd.DataFrame(columns=["country", "query", "interest", "platform"])
        empty_summary = pd.DataFrame(columns=["country", *PLATFORMS.keys()])
        return empty_long, empty_summary

    long_df = pd.concat(all_rows, ignore_index=True)
    long_df = long_df[pd.to_numeric(long_df["interest"], errors="coerce").fillna(0) > 0]

    summary = (
        long_df.groupby(["platform", "country"], as_index=False)["interest"]
        .mean()
        .pivot(index="country", columns="platform", values="interest")
        .fillna(0)
        .sort_index()
        .reset_index()
    )
    return long_df, summary


def collect_reddit_geo_chatter(*, sleep_seconds: float = 1.0) -> pd.DataFrame:
    client_id = get_secret("REDDIT_CLIENT_ID")
    client_secret = get_secret("REDDIT_CLIENT_SECRET")
    user_agent = get_setting("REDDIT_USER_AGENT", "prediction-market-analytics/0.1 by u/local")

    if not client_id or not client_secret:
        return pd.DataFrame()

    import praw

    reddit = praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)
    country_pattern = _build_country_pattern()
    rows: list[dict[str, object]] = []

    for platform, cfg in PLATFORMS.items():
        for subreddit_name in cfg["subreddits"]:
            try:
                submissions = reddit.subreddit(str(subreddit_name)).search(platform, limit=100, sort="relevance")
            except Exception:
                continue

            for post in submissions:
                text = f"{post.title} {post.selftext or ''}".lower()
                matched_terms = [term for term in SIGNAL_TERMS if term in text]
                matched_countries = sorted({match for match in country_pattern.findall(text)})
                if not matched_terms and not matched_countries:
                    continue
                rows.append(
                    {
                        "platform": platform,
                        "subreddit": subreddit_name,
                        "title": post.title,
                        "url": f"https://reddit.com{post.permalink}",
                        "score": post.score,
                        "num_comments": post.num_comments,
                        "created_utc": post.created_utc,
                        "matched_signal_terms": ", ".join(matched_terms),
                        "matched_countries": ", ".join(matched_countries),
                    }
                )

            if sleep_seconds > 0:
                time.sleep(sleep_seconds)

    return pd.DataFrame(rows)


def build_phase4_summary(
    trends_summary: pd.DataFrame,
    reddit_df: pd.DataFrame,
    lunar_df: pd.DataFrame,
) -> pd.DataFrame:
    if trends_summary.empty:
        columns = [
            "country",
            "platform",
            "trends_interest",
            "reddit_mentions",
            "restricted_interest_score",
            "restricted_interest_flag",
            "lunar_interactions_24h",
            "lunar_num_posts_24h",
            "method_version",
            "evidence_level",
            "data_status",
            "calculation_timestamp",
        ]
        return pd.DataFrame(columns=columns)

    trends_long = trends_summary.melt(id_vars="country", var_name="platform", value_name="trends_interest")
    trends_long["trends_interest"] = pd.to_numeric(trends_long["trends_interest"], errors="coerce").fillna(0.0)

    reddit_mentions = pd.DataFrame(columns=["country", "platform", "reddit_mentions"])
    if not reddit_df.empty and "matched_countries" in reddit_df.columns:
        exploded = reddit_df[["platform", "matched_countries"]].copy()
        exploded = exploded[exploded["matched_countries"].astype(str).str.strip() != ""]
        if not exploded.empty:
            exploded["country"] = exploded["matched_countries"].str.split(",")
            exploded = exploded.explode("country")
            exploded["country"] = exploded["country"].astype(str).str.strip()
            exploded = exploded[exploded["country"] != ""]
            reddit_mentions = (
                exploded.groupby(["country", "platform"], as_index=False)
                .size()
                .rename(columns={"size": "reddit_mentions"})
            )

    combined = trends_long.merge(reddit_mentions, on=["country", "platform"], how="left")
    combined["reddit_mentions"] = pd.to_numeric(combined["reddit_mentions"], errors="coerce").fillna(0).astype(int)

    combined["trends_norm"] = _normalize_series(combined["trends_interest"])
    combined["reddit_norm"] = _normalize_series(combined["reddit_mentions"])
    combined["restricted_interest_score"] = (0.7 * combined["trends_norm"] + 0.3 * combined["reddit_norm"]).round(4)
    combined["restricted_interest_flag"] = (combined["trends_interest"] > 0) & (combined["reddit_mentions"] > 0)

    lunar_subset = pd.DataFrame(columns=["platform", "lunar_interactions_24h", "lunar_num_posts_24h"])
    if not lunar_df.empty:
        subset = lunar_df[[col for col in ["platform", "interactions_24h", "num_posts_24h"] if col in lunar_df.columns]].copy()
        if not subset.empty:
            lunar_subset = subset.rename(
                columns={
                    "interactions_24h": "lunar_interactions_24h",
                    "num_posts_24h": "lunar_num_posts_24h",
                }
            )

    combined = combined.merge(lunar_subset, on="platform", how="left")
    combined["method_version"] = METHOD_VERSION
    combined["evidence_level"] = EVIDENCE_LEVEL
    combined["data_status"] = "derived"
    combined["calculation_timestamp"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    combined = combined.drop(columns=["trends_norm", "reddit_norm"]).sort_values(
        ["restricted_interest_score", "trends_interest"], ascending=False
    )
    return combined


def build_country_platform_demand_estimates(phase4_df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "country",
        "platform",
        "trends_interest",
        "reddit_mentions",
        "restricted_interest_score",
        "lunar_interactions_24h",
        "country_platform_demand_estimate",
        "platform_rank_within_country",
        "country_rank_within_platform",
        "confidence",
        "method_version",
        "evidence_level",
        "data_status",
        "calculation_timestamp",
    ]
    if phase4_df.empty:
        return pd.DataFrame(columns=columns)

    demand = phase4_df.copy()
    for metric in ["trends_interest", "restricted_interest_score", "reddit_mentions", "lunar_interactions_24h"]:
        if metric not in demand.columns:
            demand[metric] = 0.0

    demand["trends_interest"] = pd.to_numeric(demand["trends_interest"], errors="coerce").fillna(0.0)
    demand["restricted_interest_score"] = pd.to_numeric(demand["restricted_interest_score"], errors="coerce").fillna(0.0)
    demand["reddit_mentions"] = pd.to_numeric(demand["reddit_mentions"], errors="coerce").fillna(0.0)
    demand["lunar_interactions_24h"] = pd.to_numeric(demand["lunar_interactions_24h"], errors="coerce").fillna(0.0)

    demand = demand[demand["country"].isin(COUNTRY_FOCUS)].copy()
    demand = demand[demand["trends_interest"] > 0].copy()
    if demand.empty:
        return pd.DataFrame(columns=columns)

    demand["trends_component"] = _normalize_series(demand["trends_interest"])
    demand["restricted_component"] = _normalize_series(demand["restricted_interest_score"])
    demand["reddit_component"] = _normalize_series(demand["reddit_mentions"])
    demand["momentum_component"] = _normalize_series(demand["lunar_interactions_24h"])

    demand["country_platform_demand_estimate"] = (
        0.55 * demand["trends_component"]
        + 0.25 * demand["restricted_component"]
        + 0.10 * demand["reddit_component"]
        + 0.10 * demand["momentum_component"]
    ).round(4)

    demand["platform_rank_within_country"] = (
        demand.groupby("country")["country_platform_demand_estimate"].rank(method="first", ascending=False).astype(int)
    )
    demand["country_rank_within_platform"] = (
        demand.groupby("platform")["country_platform_demand_estimate"].rank(method="first", ascending=False).astype(int)
    )

    demand["confidence"] = "medium"
    demand.loc[demand["restricted_interest_score"] >= 0.6, "confidence"] = "medium-high"
    demand.loc[demand["reddit_mentions"] <= 0, "confidence"] = "medium-low"
    demand["method_version"] = "phase4_country_platform_demand_v1"
    demand["evidence_level"] = EVIDENCE_LEVEL
    demand["data_status"] = "derived"
    demand["calculation_timestamp"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    demand = demand.sort_values(
        ["country_platform_demand_estimate", "trends_interest", "reddit_mentions"],
        ascending=[False, False, False],
    )
    return demand[columns]


def write_phase4_report_markdown(path: Path, lunar_df: pd.DataFrame, trends_summary: pd.DataFrame, reddit_df: pd.DataFrame, combined: pd.DataFrame) -> None:
    def _table_text(df_or_series: pd.DataFrame | pd.Series, *, index: bool = False) -> str:
        try:
            if isinstance(df_or_series, pd.Series):
                return df_or_series.to_markdown()
            return df_or_series.to_markdown(index=index)
        except Exception:
            if isinstance(df_or_series, pd.Series):
                return df_or_series.to_string()
            return df_or_series.to_string(index=index)

    lines = ["# Phase 4: Social/Community Signal Summary", ""]

    lines.append("## Baseline social volume (LunarCrush)")
    if lunar_df.empty:
        lines.append("_No data - set LUNARCRUSH_API_KEY to collect this source._")
    else:
        cols = [col for col in ["platform", "topic", "interactions_24h", "num_posts_24h", "sentiment", "error"] if col in lunar_df.columns]
        lines.append(_table_text(lunar_df[cols], index=False))

    lines.append("")
    lines.append("## Restricted-access search interest by country (Google Trends)")
    if trends_summary.empty:
        lines.append("_No data - pytrends query returned zero rows._")
    else:
        top = trends_summary.set_index("country").sum(axis=1).sort_values(ascending=False).head(15)
        lines.append("Top 15 countries by combined restricted-access search interest:")
        lines.append(_table_text(top))

    lines.append("")
    lines.append("## VPN / geo-block chatter by country mention (Reddit)")
    if reddit_df.empty or "matched_countries" not in reddit_df.columns:
        lines.append("_No data - set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET to collect this source._")
    else:
        exploded = reddit_df["matched_countries"].dropna()
        exploded = exploded[exploded.astype(str).str.strip() != ""]
        if exploded.empty:
            lines.append("_Collected Reddit posts, but no country mentions matched COUNTRY_FOCUS._")
        else:
            top_mentions = exploded.str.split(",").explode().str.strip().value_counts().head(15)
            lines.append("Top 15 country mentions across matched posts:")
            lines.append(_table_text(top_mentions))

    lines.append("")
    lines.append("## High-confidence restricted-but-interested combinations")
    flagged = combined[combined["restricted_interest_flag"]].head(25)
    if flagged.empty:
        lines.append("_No country-platform combinations met the high-confidence threshold yet._")
    else:
        show_cols = [
            "country",
            "platform",
            "trends_interest",
            "reddit_mentions",
            "restricted_interest_score",
        ]
        lines.append(_table_text(flagged[show_cols], index=False))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def run_phase4_social_collection(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    marts_dir: Path = DEFAULT_MARTS_DIR,
    trends_timeframe: str = "today 3-m",
) -> SocialSignalOutputs:
    output_dir.mkdir(parents=True, exist_ok=True)
    marts_dir.mkdir(parents=True, exist_ok=True)

    lunar_df = collect_lunarcrush_baseline()
    trends_long_df, trends_summary_df = collect_google_trends_geo(timeframe=trends_timeframe)
    reddit_df = collect_reddit_geo_chatter()
    combined = build_phase4_summary(trends_summary_df, reddit_df, lunar_df)

    lunar_csv = output_dir / "lunarcrush_social_volume.csv"
    trends_country_csv = output_dir / "trends_interest_by_country.csv"
    trends_summary_csv = output_dir / "trends_restricted_interest_summary.csv"
    reddit_csv = output_dir / "reddit_geo_vpn_chatter.csv"
    phase4_summary_csv = output_dir / "phase4_social_signal_summary.csv"
    phase4_summary_md = output_dir / "phase4_social_signal_summary.md"
    underserved_mart_parquet = marts_dir / "underserved_regions_phase4.parquet"
    country_platform_demand_csv = output_dir / "country_platform_demand_estimates_phase4.csv"
    country_platform_demand_parquet = marts_dir / "country_platform_demand_estimates_phase4.parquet"
    country_platform_demand_df = build_country_platform_demand_estimates(combined)

    lunar_df.to_csv(lunar_csv, index=False)
    trends_long_df.to_csv(trends_country_csv, index=False)
    trends_summary_df.to_csv(trends_summary_csv, index=False)
    reddit_df.to_csv(reddit_csv, index=False)
    combined.to_csv(phase4_summary_csv, index=False)
    combined.to_parquet(underserved_mart_parquet, index=False)
    country_platform_demand_df.to_csv(country_platform_demand_csv, index=False)
    country_platform_demand_df.to_parquet(country_platform_demand_parquet, index=False)
    write_phase4_report_markdown(phase4_summary_md, lunar_df, trends_summary_df, reddit_df, combined)

    return SocialSignalOutputs(
        lunar_csv=lunar_csv,
        trends_country_csv=trends_country_csv,
        trends_summary_csv=trends_summary_csv,
        reddit_csv=reddit_csv,
        phase4_summary_csv=phase4_summary_csv,
        phase4_summary_md=phase4_summary_md,
        underserved_mart_parquet=underserved_mart_parquet,
        country_platform_demand_csv=country_platform_demand_csv,
        country_platform_demand_parquet=country_platform_demand_parquet,
    )
