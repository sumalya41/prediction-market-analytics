"""Predict.fun API ingestion adapter."""

from __future__ import annotations
from typing import Any

import requests

from ingest.base import (
    RawEvent,
    compact_json,
    fetch_graph_platform_data,
    fetch_json,
    get_env_int,
    normalize_tags,
    parse_timestamp,
    stable_event_id,
    to_float,
)
from ingest.settings import get_graph_gateway_url, get_platform_graph_config, get_setting

PLATFORM = "predict_fun"
SOURCE_ID = "SRC-0011"
CHAIN = "bnb"
DEFAULT_API_URL = "https://api.predict.fun/markets"
DEFAULT_LIMIT = 200


def _coerce_markets(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("markets", "events", "data", "results"):
            maybe = payload.get(key)
            if isinstance(maybe, list):
                return [item for item in maybe if isinstance(item, dict)]
    return []


def fetch_events(limit: int | None = None, session: requests.Session | None = None) -> list[RawEvent]:
    """Fetch markets from Predict.fun API and map them to RawEvent rows.

    The Graph gateway is checked first when the shared config is present so the
    platform API credentials live in one central env sheet. REST remains as a
    fallback for environments that only expose the public API URL.
    """

    api_url = get_setting("PREDICT_FUN_API_URL", DEFAULT_API_URL)
    resolved_limit = limit or get_env_int("PREDICT_FUN_LIMIT", DEFAULT_LIMIT)

    graph_config = get_platform_graph_config("predictfun")
    graph_url = graph_config.get("gateway_url")
    if graph_url:
        query = """
        query($first: Int!) {
          markets(first: $first) {
            id
            title
            question
            description
            tags
            categories
            category
            volume
            volumeUsd
            liquidity
            totalVolume
            endTime
            resolveTime
            createdAt
            updatedAt
          }
        }
        """
        try:
            payload = fetch_graph_platform_data(
                graph_url,
                query,
                variables={"first": resolved_limit},
                timeout=get_env_int("PREDICT_FUN_TIMEOUT_SECONDS", 20),
                session=session,
            )
            markets = _coerce_markets(payload)
            if markets:
                return _map_events(markets)
        except requests.RequestException:
            pass

    payload = fetch_json(
        api_url,
        params={"limit": resolved_limit},
        timeout=get_env_int("PREDICT_FUN_TIMEOUT_SECONDS", 20),
        session=session,
    )
    markets = _coerce_markets(payload)
    return _map_events(markets)


def _map_events(markets: list[dict[str, object]]) -> list[RawEvent]:
    mapped: list[RawEvent] = []
    for market in markets:
        market_id = str(
            market.get("id")
            or market.get("marketId")
            or market.get("slug")
            or market.get("address")
            or ""
        )
        if not market_id:
            continue

        event_ts = parse_timestamp(
            market.get("endTime")
            or market.get("resolveTime")
            or market.get("createdAt")
            or market.get("updatedAt")
        )
        title = str(market.get("title") or market.get("question") or market.get("name") or "")
        description = str(market.get("description") or "")
        tags = normalize_tags(
            market.get("tags") or market.get("categories") or market.get("category")
        )
        amount_usd = to_float(
            market.get("volume")
            or market.get("volumeUsd")
            or market.get("liquidity")
            or market.get("totalVolume")
        )

        mapped.append(
            RawEvent(
                event_id=stable_event_id(PLATFORM, market_id, event_ts),
                platform=PLATFORM,
                chain=CHAIN,
                market_id=market_id,
                market_title=title,
                description=description,
                tags=tags,
                event_ts=event_ts,
                amount_usd=amount_usd,
                source_id=SOURCE_ID,
                raw_json=compact_json(market),
            )
        )
    return mapped

