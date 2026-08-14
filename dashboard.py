from __future__ import annotations

from datetime import UTC, datetime
import math
from pathlib import Path
import re
from types import SimpleNamespace

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_OUTPUT_ROOT = PROJECT_ROOT / "data" / "outputs" / "parquet"
SOCIAL_OUTPUT_ROOT = PROJECT_ROOT / "data" / "outputs" / "csv"
MARTS_ROOT = PROJECT_ROOT / "data" / "marts"
LAST_FETCH_STATUS: dict[str, str] = {}
DUNE_QUERY_NAMES = {
    "Polymarket weekly volume": "DUNE_QUERY_POLYMARKET_WEEKLY_VOLUME",
    "Polymarket top markets": "DUNE_QUERY_POLYMARKET_TOP_MARKETS",
    "Polymarket wallet concentration": "DUNE_QUERY_POLYMARKET_WALLET_CONCENTRATION",
    "Polymarket active wallets": "DUNE_QUERY_POLYMARKET_WEEKLY_ACTIVE_WALLETS",
    "Polymarket new wallets": "DUNE_QUERY_POLYMARKET_NEW_WALLETS",
    "Polymarket category split": "DUNE_QUERY_POLYMARKET_CATEGORY_SPLIT",
    "Kalshi weekly volume": "DUNE_QUERY_KALSHI_WEEKLY_VOLUME",
    "Kalshi category split": "DUNE_QUERY_KALSHI_CATEGORY_SPLIT",
}

CATEGORY_KEYWORDS = {
    "Sports": ("sport", "nba", "nfl", "mlb", "nhl", "soccer", "football", "tennis", "fifa"),
    "Politics": ("president", "election", "senate", "congress", "government", "minister", "politic"),
    "Crypto": ("bitcoin", "btc", "ethereum", "eth", "crypto", "solana", "token", "coin"),
    "Health": ("health", "disease", "fda", "medicine", "covid", "vaccine"),
    "Education": ("school", "college", "university", "education", "exam"),
    "Economics": ("fed", "inflation", "interest rate", "gdp", "recession", "economy", "jobs"),
    "Entertainment": ("movie", "music", "oscar", "grammy", "actor", "celebrity"),
    "Climate and Weather": ("weather", "hurricane", "temperature", "climate", "rainfall"),
}

INTERESTED_RESTRICTED_COUNTRY_FOCUS = [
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

COUNTRY_TO_REGION = {
    "United States": "North America",
    "Canada": "North America",
    "Mexico": "North America",
    "United Kingdom": "Europe",
    "Germany": "Europe",
    "France": "Europe",
    "Turkey": "Europe",
    "Australia": "Oceania",
    "India": "Asia",
    "Philippines": "Asia",
    "Vietnam": "Asia",
    "Indonesia": "Asia",
    "South Korea": "Asia",
    "Japan": "Asia",
    "United Arab Emirates": "Middle East",
    "Pakistan": "Asia",
    "Nigeria": "Africa",
    "South Africa": "Africa",
    "Brazil": "Latin America",
    "Argentina": "Latin America",
}


def _infer_category(event) -> str:
    text = " ".join(value for value in (event.market_title, event.description, event.tags) if isinstance(value, str)).lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(keyword)}\b", text) for keyword in keywords):
            return category
    return "Unknown"


def _fetch_live_events() -> dict[str, list]:
    from ingest.kalshi import fetch_events as fetch_kalshi_events
    from ingest.polymarket import fetch_events as fetch_polymarket_events
    import requests

    events = {}
    for platform, fetcher in (("polymarket", fetch_polymarket_events), ("kalshi", fetch_kalshi_events)):
        try:
            events[platform] = fetcher()
            LAST_FETCH_STATUS[platform] = f"ok: {len(events[platform])} events"
        except requests.RequestException:
            events[platform] = []
            LAST_FETCH_STATUS[platform] = "request failed or timed out"
        except Exception as exc:
            events[platform] = []
            LAST_FETCH_STATUS[platform] = f"adapter error: {type(exc).__name__}: {exc}"
    return events


def _events_to_dataframe(events_by_platform: dict[str, list]) -> pd.DataFrame:
    rows = []
    for platform, events in events_by_platform.items():
        for event in events:
            rows.append(
                {
                    "date": str(event.event_ts)[:10],
                    "platform": getattr(event, "platform", platform),
                    "country_code": "GLOBAL",
                    "region": "Global",
                    "category": _infer_category(event),
                    "market_id": event.market_id,
                    "market_title": event.market_title,
                    "description": event.description,
                    "tags": event.tags,
                    "event_ts": event.event_ts,
                    "market_volume_usd": float(event.amount_usd or 0.0),
                    "data_source": "live_api",
                    "data_status": "observed",
                    "evidence_level": "observed",
                    "confidence_score": 0.85,
                }
            )
    dataframe = pd.DataFrame(rows)
    if dataframe.empty:
        return dataframe
    log_volume = (dataframe["market_volume_usd"].clip(lower=0) + 1).apply(math.log10)
    maximum = float(log_volume.max())
    dataframe["demand_score"] = log_volume / maximum if maximum else 0.0
    return dataframe


def _load_country_dataframe() -> pd.DataFrame:
    dataframe = _events_to_dataframe(_fetch_live_events())
    if not dataframe.empty:
        DATA_OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
        dataframe.to_parquet(DATA_OUTPUT_ROOT / "live_market_events.parquet", index=False)
        return dataframe

    cached_path = DATA_OUTPUT_ROOT / "live_market_events.parquet"
    if cached_path.exists():
        cached = pd.read_parquet(cached_path)
        if not cached.empty and set(cached.get("data_source", [])) == {"live_api"}:
            LAST_FETCH_STATUS["snapshot"] = f"using cached snapshot: {len(cached)} rows"
            return cached

    exported = sorted(DATA_OUTPUT_ROOT.glob("*_raw_events_*.parquet"), key=lambda path: path.stat().st_mtime, reverse=True)
    if exported:
        rows = []
        for path in exported:
            platform = "polymarket" if path.name.startswith("polymarket_") else "kalshi" if path.name.startswith("kalshi_") else ""
            if not platform:
                continue
            raw = pd.read_parquet(path)
            for record in raw.to_dict("records"):
                rows.append(
                    SimpleNamespace(
                        event_ts=record.get("event_ts", ""),
                        market_id=record.get("market_id", ""),
                        market_title=record.get("market_title", ""),
                        description=record.get("description", ""),
                        tags=record.get("tags", ""),
                        amount_usd=record.get("amount_usd", 0),
                        platform=platform,
                    )
                )
        if rows:
            LAST_FETCH_STATUS["snapshot"] = f"using exported API snapshot: {len(rows)} rows"
            return _events_to_dataframe({"exported": rows})
    return dataframe


@st.cache_data(ttl=300, show_spinner=False)
def _load_dune_queries() -> dict[str, pd.DataFrame]:
    from dune_client.client import DuneClient
    from ingest.onchain import _parse_query_id
    from ingest.settings import get_secret

    key = get_secret("DUNE_API_KEY")
    if not key:
        return {}
    client = DuneClient(key)
    results: dict[str, pd.DataFrame] = {}
    for label, env_name in DUNE_QUERY_NAMES.items():
        raw_query_id = get_secret(env_name)
        if not raw_query_id:
            continue
        query_id = _parse_query_id(raw_query_id)
        if query_id is None:
            continue
        try:
            rows = client.get_latest_result(query_id, batch_size=200).get_rows()
            results[label] = pd.DataFrame(rows)
        except Exception as exc:
            LAST_FETCH_STATUS[f"dune:{label}"] = f"error: {type(exc).__name__}: {exc}"
    return results


def _render_dune_section(dune_queries: dict[str, pd.DataFrame]) -> None:
    if not dune_queries:
        st.warning("No configured Dune query returned data.")
        return

    st.subheader("Dune Analytics")
    st.caption("Aggregate analytics from the configured Dune queries. These are separate from direct market-event API data.")
    tabs = st.tabs(list(dune_queries))
    for tab, (label, dataframe) in zip(tabs, dune_queries.items()):
        with tab:
            if dataframe.empty:
                st.info("This query returned zero rows.")
            else:
                st.metric("Rows", len(dataframe))
                st.dataframe(dataframe, hide_index=True, use_container_width=True)


def _load_underserved_regions_phase4() -> pd.DataFrame:
    parquet_path = MARTS_ROOT / "underserved_regions_phase4.parquet"
    if parquet_path.exists():
        return pd.read_parquet(parquet_path)

    csv_path = SOCIAL_OUTPUT_ROOT / "phase4_social_signal_summary.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)

    return pd.DataFrame()


def _load_country_platform_demand_estimates() -> pd.DataFrame:
    parquet_path = MARTS_ROOT / "country_platform_demand_estimates_phase4.parquet"
    if parquet_path.exists():
        return pd.read_parquet(parquet_path)

    csv_path = SOCIAL_OUTPUT_ROOT / "country_platform_demand_estimates_phase4.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)

    return pd.DataFrame()


def _add_region_from_country(df: pd.DataFrame, country_col: str = "country") -> pd.DataFrame:
    out = df.copy()
    out["region"] = out[country_col].map(COUNTRY_TO_REGION).fillna("Other")
    return out


def _render_underserved_regions_section() -> None:
    st.subheader("Underserved Regions Signals (Phase 4)")
    st.caption("Restricted-but-interested indicators from Google Trends, Reddit, and LunarCrush baseline momentum.")
    phase4 = _load_underserved_regions_phase4()

    if phase4.empty:
        st.info("No Phase 4 social signal dataset found yet.")
        st.code("python scripts/collect_social_signals.py", language="powershell")
        return

    for required in ["trends_interest", "reddit_mentions", "restricted_interest_score", "restricted_interest_flag"]:
        if required not in phase4.columns:
            st.warning("Phase 4 dataset is present but has an unexpected schema. Re-run the collector script to refresh outputs.")
            return

    display_df = phase4.copy()
    display_df["trends_interest"] = pd.to_numeric(display_df["trends_interest"], errors="coerce").fillna(0.0)
    display_df["reddit_mentions"] = pd.to_numeric(display_df["reddit_mentions"], errors="coerce").fillna(0).astype(int)
    display_df["restricted_interest_score"] = pd.to_numeric(display_df["restricted_interest_score"], errors="coerce").fillna(0.0)
    if display_df["restricted_interest_flag"].dtype == object:
        display_df["restricted_interest_flag"] = display_df["restricted_interest_flag"].astype(str).str.lower().isin(["true", "1", "yes"])

    display_df = display_df.sort_values(
        ["restricted_interest_score", "trends_interest", "reddit_mentions"],
        ascending=[False, False, False],
    )

    flagged = display_df[display_df["restricted_interest_flag"]]
    metrics = st.columns(4)
    metrics[0].metric("Country-platform pairs", len(display_df))
    metrics[1].metric("High-confidence pairs", len(flagged))
    metrics[2].metric("Countries covered", int(display_df.get("country", pd.Series(dtype=str)).nunique()))
    metrics[3].metric("Platforms covered", int(display_df.get("platform", pd.Series(dtype=str)).nunique()))

    st.caption(
        "Scoring method: restricted_interest_score = 0.7 x normalized(trends_interest) + 0.3 x normalized(reddit_mentions). "
        "High-confidence flag requires both trends_interest > 0 and reddit_mentions > 0. "
        "Ranking sorts by restricted_interest_score, then trends_interest, then reddit_mentions (all descending)."
    )

    st.subheader("Interested but Restricted")
    focus_df = display_df[display_df["country"].isin(INTERESTED_RESTRICTED_COUNTRY_FOCUS)].copy()
    focus_df = focus_df[focus_df["trends_interest"] > 0]
    if focus_df.empty:
        st.info("No focus-country rows with positive restricted-interest query intensity were found in this snapshot.")
    else:
        focus_view = focus_df[[
            col
            for col in [
                "country",
                "platform",
                "trends_interest",
                "reddit_mentions",
                "restricted_interest_score",
                "restricted_interest_flag",
            ]
            if col in focus_df.columns
        ]].head(25)
        st.dataframe(focus_view, hide_index=True, use_container_width=True)

    st.subheader("High-potential expansion markets (PyTrends)")
    st.caption(
        "Method: use restricted-access query intensity from Google Trends only. "
        "For each country in COUNTRY_FOCUS, pick the platform with the highest trends_interest. "
        "Compute expansion_potential_score = 100 x normalized(trends_interest) across the focus-country snapshot, "
        "then rank descending by that score. Confidence: medium (geo-inference from search proxy)."
    )
    if focus_df.empty:
        st.info("No pytrends rows with positive interest found for focus countries in this snapshot.")
    else:
        expansion = focus_df.copy()
        max_interest = float(expansion["trends_interest"].max())
        expansion["expansion_potential_score"] = (
            (expansion["trends_interest"] / max_interest) * 100 if max_interest > 0 else 0.0
        )
        expansion = expansion.sort_values(["country", "trends_interest"], ascending=[True, False])
        expansion = expansion.drop_duplicates(subset=["country"], keep="first")
        expansion = expansion.sort_values("expansion_potential_score", ascending=False)
        expansion["confidence"] = "medium"
        expansion["evidence"] = "pytrends_restricted_queries"
        expansion_view = expansion[[
            col
            for col in [
                "country",
                "platform",
                "trends_interest",
                "expansion_potential_score",
                "confidence",
                "evidence",
            ]
            if col in expansion.columns
        ]].head(20)
        st.dataframe(expansion_view, hide_index=True, use_container_width=True)

    show_cols = [
        col
        for col in [
            "country",
            "platform",
            "trends_interest",
            "reddit_mentions",
            "restricted_interest_score",
            "restricted_interest_flag",
            "lunar_interactions_24h",
        ]
        if col in display_df.columns
    ]
    top = display_df.head(30)
    st.dataframe(top[show_cols], hide_index=True, use_container_width=True)

    st.subheader("Country-wise demand estimates per platform")
    st.caption(
        "Method: country_platform_demand_estimate = 0.55 x normalized(trends_interest) + "
        "0.25 x normalized(restricted_interest_score) + 0.10 x normalized(reddit_mentions) + "
        "0.10 x normalized(lunar_interactions_24h). "
        "Scope: COUNTRY_FOCUS only, rows require trends_interest > 0. "
        "Confidence: medium by default, medium-high for restricted_interest_score >= 0.6, medium-low when reddit_mentions = 0."
    )
    demand_df = _load_country_platform_demand_estimates()
    if demand_df.empty:
        st.info("No country-platform demand estimate dataset found yet.")
        st.code("python scripts/collect_social_signals.py", language="powershell")
        return

    expected_cols = [
        "country",
        "platform",
        "country_platform_demand_estimate",
        "platform_rank_within_country",
        "country_rank_within_platform",
        "confidence",
    ]
    missing_cols = [col for col in expected_cols if col not in demand_df.columns]
    if missing_cols:
        st.warning("Demand estimate dataset schema is missing expected fields. Re-run collect_social_signals.py to refresh outputs.")
        return

    demand_df["country_platform_demand_estimate"] = pd.to_numeric(
        demand_df["country_platform_demand_estimate"], errors="coerce"
    ).fillna(0.0)
    demand_df["platform_rank_within_country"] = pd.to_numeric(
        demand_df["platform_rank_within_country"], errors="coerce"
    ).fillna(9999).astype(int)
    demand_df["country_rank_within_platform"] = pd.to_numeric(
        demand_df["country_rank_within_platform"], errors="coerce"
    ).fillna(9999).astype(int)

    view = demand_df.sort_values(
        ["country_platform_demand_estimate", "platform_rank_within_country"],
        ascending=[False, True],
    )
    cols = [
        col
        for col in [
            "country",
            "platform",
            "country_platform_demand_estimate",
            "platform_rank_within_country",
            "country_rank_within_platform",
            "confidence",
            "trends_interest",
            "restricted_interest_score",
            "reddit_mentions",
        ]
        if col in view.columns
    ]
    st.dataframe(view[cols].head(40), hide_index=True, use_container_width=True)

    regional = _add_region_from_country(view)
    regional = regional[regional["region"] != "Other"].copy()
    if regional.empty:
        st.info("Regional analytics require country rows that map to known regions.")
        return

    st.subheader("Geographic heatmaps of trading/participation")
    st.caption(
        "Heatmaps below use demand-estimate proxies (not direct executed-trade geography): "
        "country_platform_demand_estimate as trading potential and trends_interest as participation intent."
    )

    trading_heatmap = (
        regional.pivot_table(
            index="region",
            columns="platform",
            values="country_platform_demand_estimate",
            aggfunc="mean",
            fill_value=0.0,
        )
        .sort_index()
    )
    participation_heatmap = (
        regional.pivot_table(
            index="region",
            columns="platform",
            values="trends_interest",
            aggfunc="mean",
            fill_value=0.0,
        )
        .sort_index()
    )

    heatmap_cols = st.columns(2)
    with heatmap_cols[0]:
        st.markdown("**Trading potential heatmap (proxy)**")
        st.dataframe(trading_heatmap.reset_index(), hide_index=True, use_container_width=True)
    with heatmap_cols[1]:
        st.markdown("**Participation intent heatmap (Trends proxy)**")
        st.dataframe(participation_heatmap.reset_index(), hide_index=True, use_container_width=True)

    st.subheader("Regional platform-adoption comparison (Kalshi vs Polymarket)")
    kp = regional[regional["platform"].isin(["Kalshi", "Polymarket"])].copy()
    if kp.empty:
        st.info("No Kalshi/Polymarket rows available for regional adoption comparison in this snapshot.")
    else:
        adoption = (
            kp.pivot_table(
                index="region",
                columns="platform",
                values="country_platform_demand_estimate",
                aggfunc="mean",
                fill_value=0.0,
            )
            .reset_index()
        )
        if "Kalshi" not in adoption.columns:
            adoption["Kalshi"] = 0.0
        if "Polymarket" not in adoption.columns:
            adoption["Polymarket"] = 0.0
        adoption["adoption_gap_kalshi_minus_polymarket"] = (adoption["Kalshi"] - adoption["Polymarket"]).round(4)
        adoption["leader"] = adoption["adoption_gap_kalshi_minus_polymarket"].apply(
            lambda v: "Kalshi" if v > 0 else ("Polymarket" if v < 0 else "Tie")
        )
        st.dataframe(
            adoption.sort_values("adoption_gap_kalshi_minus_polymarket", ascending=False),
            hide_index=True,
            use_container_width=True,
        )

    st.subheader("Market concentration & liquidity analysis by geography")
    concentration_rows: list[dict[str, object]] = []
    for (platform, region), part in regional.groupby(["platform", "region"], as_index=False):
        total = float(part["country_platform_demand_estimate"].sum())
        if total <= 0:
            hhi = 0.0
            top_country_share = 0.0
        else:
            shares = part["country_platform_demand_estimate"] / total
            hhi = float((shares**2).sum())
            top_country_share = float(shares.max())
        concentration_rows.append(
            {
                "platform": platform,
                "region": region,
                "countries": int(part["country"].nunique()),
                "total_demand_estimate": round(total, 4),
                "concentration_hhi": round(hhi, 4),
                "top_country_share": round(top_country_share, 4),
                "liquidity_proxy_mean": round(float(part["country_platform_demand_estimate"].mean()), 4),
                "liquidity_proxy_median": round(float(part["country_platform_demand_estimate"].median()), 4),
            }
        )

    concentration_df = pd.DataFrame(concentration_rows)
    if concentration_df.empty:
        st.info("Not enough geographic rows to compute concentration and liquidity metrics.")
    else:
        st.caption(
            "Interpretation: higher concentration_hhi and top_country_share imply demand concentrated in fewer countries. "
            "Liquidity metrics here are proxy measures derived from country_platform_demand_estimate."
        )
        st.dataframe(
            concentration_df.sort_values(["platform", "concentration_hhi"], ascending=[True, False]),
            hide_index=True,
            use_container_width=True,
        )


def main() -> None:
    st.set_page_config(page_title="Live Prediction Markets", layout="wide")
    st.title("Live Prediction Market Monitor")
    st.caption("Observed market data from the public Polymarket and Kalshi APIs. Geographic demand is not inferred from these feeds.")

    with st.sidebar:
        st.header("Live data")
        refresh = st.button("Refresh API data", type="primary")
        if refresh:
            st.cache_data.clear()
        st.header("Filters")

    dune_queries = _load_dune_queries()
    country_df = _load_country_dataframe()
    if country_df.empty:
        st.error("No market rows are available yet.")
        st.write("The dataframe is empty because both API adapters returned zero usable events and no previous live/exported snapshot exists.")
        st.json(LAST_FETCH_STATUS)
        if not dune_queries:
            st.info("Dune also returned no rows. Check DUNE_API_KEY and DUNE_QUERY_ID.")
            st.code("python scripts/ingest_api_stagewise.py --stage all --replace-platform --export-parquet", language="powershell")
            st.info("Run the ingestion command after allowing outbound HTTPS access, then reload this page.")
            st.stop()

        weekly_df = dune_queries.get("Polymarket weekly volume", pd.DataFrame())
        st.success(f"Dune is returning {sum(len(frame) for frame in dune_queries.values())} rows across {len(dune_queries)} configured queries.")
        if not weekly_df.empty and "polymarket_volume_usd" in weekly_df.columns:
            latest = weekly_df.iloc[0]
            dune_cols = st.columns(3)
            dune_cols[0].metric("Latest Dune week", str(latest.get("week", ""))[:10])
            dune_cols[1].metric("Weekly volume", f"${float(latest.get('polymarket_volume_usd', 0)):,.0f}")
            dune_cols[2].metric("Unique takers", int(latest.get("unique_takers", 0)))
        _render_dune_section(dune_queries)
        _render_underserved_regions_section()
        st.info("Dune provides aggregate analytics for the configured query, not individual live market event rows. The market-event panels will populate when direct API access is restored.")
        st.stop()

    platform_options = sorted(country_df["platform"].dropna().unique().tolist())
    category_options = sorted(country_df["category"].dropna().unique().tolist())
    country_options = sorted(country_df["country_code"].dropna().unique().tolist())
    with st.sidebar:
        selected_platforms = st.multiselect("Platform", platform_options, default=platform_options)
        selected_categories = st.multiselect("Category", category_options, default=category_options)
        selected_countries = st.multiselect("Geography", country_options, default=country_options)

    filtered = country_df.copy()
    if selected_platforms:
        filtered = filtered[filtered["platform"].isin(selected_platforms)]
    if selected_categories:
        filtered = filtered[filtered["category"].isin(selected_categories)]
    if selected_countries:
        filtered = filtered[filtered["country_code"].isin(selected_countries)]
    if filtered.empty:
        st.warning("No rows match the selected filters.")
        st.stop()

    country_summary = filtered.groupby("country_code", as_index=False).agg(
        demand_score=("demand_score", "sum"), market_volume_usd=("market_volume_usd", "sum"), markets=("market_id", "nunique")
    ).sort_values("demand_score", ascending=False)
    platform_summary = filtered.groupby("platform", as_index=False).agg(
        demand_score=("demand_score", "sum"), market_volume_usd=("market_volume_usd", "sum"), markets=("market_id", "nunique")
    ).sort_values("demand_score", ascending=False)
    category_summary = filtered.groupby("category", as_index=False).agg(
        demand_score=("demand_score", "sum"), market_volume_usd=("market_volume_usd", "sum"), markets=("market_id", "nunique")
    ).sort_values("demand_score", ascending=False)
    market_summary = filtered.sort_values(["demand_score", "market_volume_usd"], ascending=False).head(20)

    metric_cols = st.columns(5)
    metric_cols[0].metric("Live markets", filtered["market_id"].nunique())
    metric_cols[1].metric("Platforms", filtered["platform"].nunique())
    metric_cols[2].metric("Categories", filtered["category"].nunique())
    metric_cols[3].metric("Reported volume", f"${filtered['market_volume_usd'].sum():,.0f}")
    metric_cols[4].metric("API refresh", datetime.now(UTC).strftime("%H:%M:%S UTC"))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Geography coverage")
        st.dataframe(country_summary, hide_index=True, use_container_width=True)
    with col2:
        st.subheader("Platform mix")
        st.dataframe(platform_summary, hide_index=True, use_container_width=True)
    with col3:
        st.subheader("Category demand")
        st.dataframe(category_summary, hide_index=True, use_container_width=True)

    st.subheader("Highest-volume live markets")
    st.dataframe(
        market_summary[["platform", "category", "market_title", "market_volume_usd", "event_ts", "data_status"]],
        hide_index=True,
        use_container_width=True,
    )
    st.info("The public event feeds do not expose participant country or region. Geography is therefore shown as GLOBAL rather than estimated from synthetic data.")
    st.caption("Snapshot saved to data/outputs/parquet/live_market_events.parquet. Volumes are observed API fields; demand score is a derived ranking, not a forecast.")
    _render_dune_section(dune_queries)
    _render_underserved_regions_section()


if __name__ == "__main__":
    main()
