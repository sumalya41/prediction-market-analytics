"""Polymarket ingestion stub.

Intended future source: Dune decoded Polygon tables and/or Polymarket API where
permitted after source citation and ToS review.
"""

from __future__ import annotations

from ingest.base import RawEvent

PLATFORM = "polymarket"
SOURCE_ID = "SRC-0001"


def fetch_events() -> list[RawEvent]:
    raise NotImplementedError(
        "TODO: implement after source citation, ToS review, and API/RPC/Dune access are confirmed."
    )

