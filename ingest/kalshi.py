"""Kalshi API ingestion adapter."""

from __future__ import annotations
from typing import Any

import requests

from ingest.base import (
    RawEvent,
    compact_json,
    fetch_json,
    get_env_int,
    normalize_tags,
    parse_timestamp,
    stable_event_id,
    to_float,
)
from ingest.settings import get_setting

PLATFORM = "kalshi"
SOURCE_ID = "SRC-0010"
CHAIN = "offchain"
DEFAULT_API_BASE = "https://api.elections.kalshi.com/trade-api/v2"
DEFAULT_API_URL = f"{DEFAULT_API_BASE}/events"
DEFAULT_LIMIT = 200


def _coerce_events(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        events = payload.get("events") or payload.get("data") or payload.get("results")
        if isinstance(events, list):
            return [item for item in events if isinstance(item, dict)]
    return []


def _payload_to_records(payload: Any, key_hint: str | None = None) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        if key_hint and isinstance(payload.get(key_hint), list):
            return [item for item in payload[key_hint] if isinstance(item, dict)]
        for key in ("events", "markets", "series", "trades", "candles", "data", "results"):
            maybe = payload.get(key)
            if isinstance(maybe, list):
                return [item for item in maybe if isinstance(item, dict)]
        return [payload]
    return []


def fetch_events(limit: int | None = None, session: requests.Session | None = None) -> list[RawEvent]:
    """Fetch events from Kalshi API and map them to RawEvent rows."""

    api_url = get_setting("KALSHI_API_URL", DEFAULT_API_URL)
    resolved_limit = limit or get_env_int("KALSHI_LIMIT", DEFAULT_LIMIT)

    payload = fetch_json(
        api_url,
        params={"limit": resolved_limit, "status": "open"},
        timeout=get_env_int("KALSHI_TIMEOUT_SECONDS", 20),
        session=session,
    )
    events = _coerce_events(payload)

    mapped: list[RawEvent] = []
    for event in events:
        market_id = str(event.get("event_ticker") or event.get("ticker") or event.get("id") or "")
        if not market_id:
            continue

        event_ts = parse_timestamp(event.get("close_time") or event.get("open_time") or event.get("created_time"))
        title = str(event.get("title") or event.get("subtitle") or event.get("name") or "")
        description = str(event.get("description") or event.get("series_ticker") or "")
        tags = normalize_tags(event.get("tags") or event.get("category") or event.get("event_type"))
        amount_usd = to_float(event.get("volume") or event.get("open_interest") or event.get("liquidity"))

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
                raw_json=compact_json(event),
            )
        )
    return mapped


def collect_api_snapshots(
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect Kalshi REST snapshots for events, markets, and related datasets."""

    resolved_limit = limit or get_env_int("KALSHI_LIMIT", DEFAULT_LIMIT)
    timeout = get_env_int("KALSHI_TIMEOUT_SECONDS", 20)
    api_base = get_setting("KALSHI_API_BASE_URL", DEFAULT_API_BASE)

    snapshots: dict[str, list[dict[str, Any]]] = {}
    endpoints = {
        "kalshi_events": "events",
        "kalshi_markets": "markets",
        "kalshi_series": "series",
        "kalshi_trades": "trades",
    }

    for dataset_name, endpoint in endpoints.items():
        try:
            payload = fetch_json(
                f"{api_base}/{endpoint}",
                params={"limit": resolved_limit},
                timeout=timeout,
                session=session,
            )
            snapshots[dataset_name] = _payload_to_records(payload, key_hint=endpoint)
        except requests.RequestException:
            snapshots[dataset_name] = []

    return snapshots
