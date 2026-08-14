"""Polymarket API ingestion adapter."""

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

PLATFORM = "polymarket"
SOURCE_ID = "SRC-0012"
CHAIN = "polygon"
DEFAULT_API_URL = "https://gamma-api.polymarket.com/events"
DEFAULT_GAMMA_BASE = "https://gamma-api.polymarket.com"
DEFAULT_CLOB_BASE = "https://clob.polymarket.com"
DEFAULT_DATA_API_BASE = "https://data-api.polymarket.com"
DEFAULT_RELAYER_BASE = "https://relayer-v2.polymarket.com"
DEFAULT_LEADERBOARD_BASE = "https://lb-api.polymarket.com/leaderboard"
DEFAULT_LIMIT = 200


def get_relayer_base_url() -> str:
    """Return the configured Polymarket relayer base URL."""

    base = get_setting("POLYMARKET_RELAYER_BASE_URL", DEFAULT_RELAYER_BASE)
    return base or DEFAULT_RELAYER_BASE


def fetch_relayer_status(session: requests.Session | None = None) -> dict[str, Any]:
    """Check the Polymarket relayer health endpoint for service availability."""

    relayer_base = get_relayer_base_url()
    payload = fetch_json(
        f"{relayer_base}/health",
        timeout=get_env_int("POLYMARKET_TIMEOUT_SECONDS", 20),
        session=session,
    )
    if isinstance(payload, dict):
        return payload
    return {}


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
        for key in ("data", "results", "events", "markets", "trades", "holders", "activity"):
            maybe = payload.get(key)
            if isinstance(maybe, list):
                return [item for item in maybe if isinstance(item, dict)]
        return [payload]
    return []


def fetch_events(limit: int | None = None, session: requests.Session | None = None) -> list[RawEvent]:
    """Fetch markets from Polymarket Gamma API and map them to RawEvent rows."""

    api_url = get_setting("POLYMARKET_API_URL", DEFAULT_API_URL)
    resolved_limit = limit or get_env_int("POLYMARKET_LIMIT", DEFAULT_LIMIT)

    payload = fetch_json(
        api_url,
        params={"limit": resolved_limit, "closed": "false"},
        timeout=get_env_int("POLYMARKET_TIMEOUT_SECONDS", 20),
        session=session,
    )
    events = _coerce_events(payload)

    mapped: list[RawEvent] = []
    for event in events:
        market_id = str(event.get("id") or event.get("slug") or event.get("ticker") or "")
        if not market_id:
            continue

        event_ts = parse_timestamp(event.get("endDate") or event.get("startDate") or event.get("createdAt"))
        title = str(event.get("title") or event.get("question") or event.get("name") or "")
        description = str(event.get("description") or "")
        tags = normalize_tags(event.get("tags") or event.get("category"))
        amount_usd = to_float(
            event.get("volume")
            or event.get("volumeNum")
            or event.get("liquidity")
            or event.get("liquidityNum")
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
                raw_json=compact_json(event),
            )
        )
    return mapped


def collect_api_snapshots(
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect Polymarket REST snapshots across core API surfaces."""

    resolved_limit = limit or get_env_int("POLYMARKET_LIMIT", DEFAULT_LIMIT)
    timeout = get_env_int("POLYMARKET_TIMEOUT_SECONDS", 20)

    gamma_base = get_setting("POLYMARKET_GAMMA_BASE_URL", DEFAULT_GAMMA_BASE)
    clob_base = get_setting("POLYMARKET_CLOB_BASE_URL", DEFAULT_CLOB_BASE)
    data_api_base = get_setting("POLYMARKET_DATA_API_BASE_URL", DEFAULT_DATA_API_BASE)
    relayer_base = get_setting("POLYMARKET_RELAYER_BASE_URL", DEFAULT_RELAYER_BASE)
    leaderboard_base = get_setting("POLYMARKET_LEADERBOARD_BASE_URL", DEFAULT_LEADERBOARD_BASE)

    snapshots: dict[str, list[dict[str, Any]]] = {}

    try:
        gamma_payload = fetch_json(
            f"{gamma_base}/events",
            params={"limit": resolved_limit, "closed": "false"},
            timeout=timeout,
            session=session,
        )
        snapshots["polymarket_gamma_events"] = _payload_to_records(gamma_payload, key_hint="events")
    except requests.RequestException:
        snapshots["polymarket_gamma_events"] = []

    try:
        # CLOB prices-history generally requires market inputs; this captures any default/public response.
        clob_payload = fetch_json(
            f"{clob_base}/prices-history",
            params={"limit": resolved_limit},
            timeout=timeout,
            session=session,
        )
        snapshots["polymarket_clob_prices_history"] = _payload_to_records(clob_payload)
    except requests.RequestException:
        snapshots["polymarket_clob_prices_history"] = []

    try:
        relayer_payload = fetch_json(
            f"{relayer_base}/health",
            timeout=timeout,
            session=session,
        )
        snapshots["polymarket_relayer_status"] = _payload_to_records(relayer_payload)
    except requests.RequestException:
        snapshots["polymarket_relayer_status"] = []

    wallet = get_setting("POLYMARKET_WALLET")
    if wallet:
        for endpoint, dataset_name in (
            ("trades", "polymarket_data_trades"),
            ("positions", "polymarket_data_positions"),
            ("holders", "polymarket_data_holders"),
            ("activity", "polymarket_data_activity"),
        ):
            try:
                data_payload = fetch_json(
                    f"{data_api_base}/{endpoint}",
                    params={"address": wallet, "limit": resolved_limit},
                    timeout=timeout,
                    session=session,
                )
                snapshots[dataset_name] = _payload_to_records(data_payload, key_hint=endpoint)
            except requests.RequestException:
                snapshots[dataset_name] = []
    else:
        snapshots["polymarket_data_trades"] = []
        snapshots["polymarket_data_positions"] = []
        snapshots["polymarket_data_holders"] = []
        snapshots["polymarket_data_activity"] = []

    timeframe = get_setting("POLYMARKET_LEADERBOARD_TIMEFRAME", "7d")
    try:
        leaderboard_payload = fetch_json(
            leaderboard_base,
            params={"window": timeframe},
            timeout=timeout,
            session=session,
        )
        snapshots["polymarket_leaderboard"] = _payload_to_records(leaderboard_payload)
    except requests.RequestException:
        snapshots["polymarket_leaderboard"] = []

    return snapshots


def collect_wallet_data_api_snapshots(
    wallet: str | None = None,
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect wallet-level snapshots from Polymarket Data API only."""

    resolved_limit = limit or get_env_int("POLYMARKET_LIMIT", DEFAULT_LIMIT)
    timeout = get_env_int("POLYMARKET_TIMEOUT_SECONDS", 20)
    data_api_base = get_setting("POLYMARKET_DATA_API_BASE_URL", DEFAULT_DATA_API_BASE)
    resolved_wallet = wallet or get_setting("POLYMARKET_WALLET")

    datasets = {
        "polymarket_data_trades": "trades",
        "polymarket_data_positions": "positions",
        "polymarket_data_holders": "holders",
        "polymarket_data_activity": "activity",
    }
    snapshots: dict[str, list[dict[str, Any]]] = {name: [] for name in datasets}

    if not resolved_wallet:
        return snapshots

    for dataset_name, endpoint in datasets.items():
        try:
            payload = fetch_json(
                f"{data_api_base}/{endpoint}",
                params={"address": resolved_wallet, "limit": resolved_limit},
                timeout=timeout,
                session=session,
            )
            snapshots[dataset_name] = _payload_to_records(payload, key_hint=endpoint)
        except requests.RequestException:
            snapshots[dataset_name] = []
    return snapshots

