"""Shared ingestion primitives and helpers for prediction-market APIs."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import requests


@dataclass(frozen=True)
class RawEvent:
    event_id: str
    platform: str
    chain: str
    market_id: str
    market_title: str
    description: str
    tags: str
    event_ts: str
    amount_usd: float
    source_id: str
    raw_json: str


def get_env_int(name: str, default: int) -> int:
    """Read an integer from environment or return the provided default."""

    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


def to_float(value: Any, default: float = 0.0) -> float:
    """Best-effort conversion to float for partially structured API payloads."""

    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_timestamp(value: Any) -> str:
    """Return ISO timestamp string in UTC suitable for raw.events.event_ts."""

    if isinstance(value, str) and value.strip():
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(raw)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=UTC)
            return parsed.astimezone(UTC).isoformat()
        except ValueError:
            pass
    return datetime.now(UTC).isoformat()


def normalize_tags(raw_tags: Any) -> str:
    """Normalize list/dict/string API tag structures into pipe-delimited tags."""

    tags: list[str] = []
    if isinstance(raw_tags, list):
        for item in raw_tags:
            if isinstance(item, str) and item.strip():
                tags.append(item.strip())
            elif isinstance(item, dict):
                name = item.get("name") or item.get("label") or item.get("slug")
                if isinstance(name, str) and name.strip():
                    tags.append(name.strip())
    elif isinstance(raw_tags, dict):
        name = raw_tags.get("name") or raw_tags.get("label") or raw_tags.get("slug")
        if isinstance(name, str) and name.strip():
            tags.append(name.strip())
    elif isinstance(raw_tags, str) and raw_tags.strip():
        tags.extend(part.strip() for part in raw_tags.split("|") if part.strip())

    deduped: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        lowered = tag.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        deduped.append(tag)
    return "|".join(deduped)


def stable_event_id(platform: str, market_id: str, event_ts: str) -> str:
    """Build a deterministic event identifier across ingestion runs."""

    return f"{platform}:{market_id}:{event_ts}"


def compact_json(payload: Any) -> str:
    """Serialize payload for storage in raw.events.raw_json."""

    return json.dumps(payload, ensure_ascii=True, separators=(",", ":"), default=str)


def fetch_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    session: requests.Session | None = None,
) -> Any:
    """Fetch JSON payload from an HTTP endpoint with a bounded timeout."""

    requester = session or requests
    response = requester.get(url, params=params, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.json()

def fetch_graphql(
    url: str,
    query: str,
    *,
    variables: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    session: requests.Session | None = None,
) -> Any:
    """Fetch data from a GraphQL endpoint (The Graph subgraphs). Raises
    requests.RequestException on both HTTP errors and GraphQL-level errors,
    so callers can use the same try/except requests.RequestException pattern
    already used for fetch_json across ingest/polymarket.py."""

    requester = session or requests
    response = requester.post(
        url,
        json={"query": query, "variables": variables or {}},
        headers=headers,
        timeout=timeout,
    )
    response.raise_for_status()
    body = response.json()
    if "errors" in body:
        raise requests.RequestException(f"GraphQL errors from {url}: {body['errors']}")
    return body.get("data")


def fetch_graph_platform_data(
    gateway_url: str,
    query: str,
    *,
    variables: dict[str, Any] | None = None,
    timeout: int = 20,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Fetch and normalize GraphQL response payloads from a subgraph gateway."""

    data = fetch_graphql(
        gateway_url,
        query,
        variables=variables,
        headers={"Content-Type": "application/json"},
        timeout=timeout,
        session=session,
    )
    return data if isinstance(data, dict) else {}


def flatten_record(record: dict[str, Any]) -> dict[str, str]:
    """Flatten nested payload values into scalar strings for table export."""

    flattened: dict[str, str] = {}
    for key, value in record.items():
        if isinstance(value, (dict, list)):
            flattened[key] = compact_json(value)
        elif value is None:
            flattened[key] = ""
        else:
            flattened[key] = str(value)
    return flattened


def write_parquet_records(file_path: Path, records: list[dict[str, Any]]) -> bool:
    """Write records to Parquet using DuckDB for maximum compatibility.

    Returns True when a file was created and False when there was no data.
    """

    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not records:
        return False

    normalized = [flatten_record(row) for row in records]
    dataframe = pd.DataFrame(normalized)
    with duckdb.connect(":memory:") as con:
        con.register("records_df", dataframe)
        output_path = str(file_path).replace("'", "''")
        con.execute(f"COPY records_df TO '{output_path}' (FORMAT PARQUET)")
    return True


def raw_events_to_records(events: list[RawEvent]) -> list[dict[str, Any]]:
    """Convert RawEvent rows into a record shape suitable for table exports."""

    return [
        {
            "event_id": event.event_id,
            "platform": event.platform,
            "chain": event.chain,
            "market_id": event.market_id,
            "market_title": event.market_title,
            "description": event.description,
            "tags": event.tags,
            "event_ts": event.event_ts,
            "amount_usd": event.amount_usd,
            "source_id": event.source_id,
            "raw_json": event.raw_json,
        }
        for event in events
    ]

