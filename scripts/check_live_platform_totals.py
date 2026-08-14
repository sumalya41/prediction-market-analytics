from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ingest.limitless import fetch_events as fetch_limitless_events
from ingest.predictfun import fetch_events as fetch_predict_fun_events


def _format_usd(value: float) -> str:
    return f"${value:,.2f}"


def _summarize_platform(name: str, fetcher, limit: int) -> tuple[int, float]:
    events = fetcher(limit=limit)
    total_usd = sum(event.amount_usd for event in events)

    print(f"{name}: {_format_usd(total_usd)}")
    print(f"  markets fetched: {len(events)}")
    print(f"  limit requested: {limit}")
    if len(events) >= limit:
        print("  warning: fetched rows reached the requested limit; total may be truncated")

    return len(events), total_usd


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify live Predict.fun and Limitless totals without modifying the main pipeline."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum number of markets to request from each API (default: 5000).",
    )
    args = parser.parse_args()

    _summarize_platform("Predict.fun", fetch_predict_fun_events, args.limit)
    _summarize_platform("Limitless", fetch_limitless_events, args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())