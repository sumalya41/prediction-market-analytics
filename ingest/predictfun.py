"""Predict.fun ingestion stub.

Intended future source: BNB Chain subgraph and/or BNB RPC after source citation
and ToS review.
"""

from __future__ import annotations

from ingest.base import RawEvent

PLATFORM = "predict_fun"
SOURCE_ID = "SRC-0003"


def fetch_events() -> list[RawEvent]:
    raise NotImplementedError(
        "TODO: implement after source citation, ToS review, and API/RPC/Dune access are confirmed."
    )

