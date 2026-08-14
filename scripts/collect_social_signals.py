"""Collect Phase 4 social/community signals for underserved-region analysis.

This script runs three free-tier sources and writes reusable outputs:
- LunarCrush topic-level momentum (global baseline)
- Google Trends country-level restricted-access search interest
- Reddit geo/VPN chatter by country mentions

Primary outputs:
- data/outputs/csv/phase4_social_signal_summary.csv
- data/outputs/csv/phase4_social_signal_summary.md
- data/marts/underserved_regions_phase4.parquet
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics.underserved_regions import run_phase4_social_collection


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect social/community underserved-region signals")
    parser.add_argument(
        "--output-dir",
        default="data/outputs/csv",
        help="Directory for CSV/markdown outputs (default: data/outputs/csv)",
    )
    parser.add_argument(
        "--marts-dir",
        default="data/marts",
        help="Directory for parquet marts output (default: data/marts)",
    )
    parser.add_argument(
        "--trends-timeframe",
        default="today 3-m",
        help="Google Trends timeframe (default: today 3-m)",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    outputs = run_phase4_social_collection(
        output_dir=Path(args.output_dir),
        marts_dir=Path(args.marts_dir),
        trends_timeframe=args.trends_timeframe,
    )

    print(f"Saved: {outputs.lunar_csv}")
    print(f"Saved: {outputs.trends_country_csv}")
    print(f"Saved: {outputs.trends_summary_csv}")
    print(f"Saved: {outputs.reddit_csv}")
    print(f"Saved: {outputs.phase4_summary_csv}")
    print(f"Saved: {outputs.phase4_summary_md}")
    print(f"Saved: {outputs.underserved_mart_parquet}")
    print(f"Saved: {outputs.country_platform_demand_csv}")
    print(f"Saved: {outputs.country_platform_demand_parquet}")


if __name__ == "__main__":
    main()
