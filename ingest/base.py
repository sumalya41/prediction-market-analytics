"""Shared ingestion primitives for local prediction-market stubs."""

from __future__ import annotations

from dataclasses import dataclass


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

