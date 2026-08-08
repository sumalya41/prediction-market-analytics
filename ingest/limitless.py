"""Limitless ingestion stub.

Intended future source: Base subgraph and/or Base RPC after source citation and
ToS review.
"""

from __future__ import annotations

from ingest.base import RawEvent

PLATFORM = "limitless"
SOURCE_ID = "SRC-0002"


def fetch_events() -> list[RawEvent]:
    raise NotImplementedError(
        "TODO: implement after source citation, ToS review, and API/RPC/Dune access are confirmed."
    )

