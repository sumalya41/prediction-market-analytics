"""Export wallet-level datasets from Dune, Scan APIs, and Polymarket Data API."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingest.base import write_parquet_records
from ingest.onchain import collect_wallet_onchain_snapshots
from ingest.polymarket import collect_wallet_data_api_snapshots
from ingest.settings import get_secret, set_runtime_setting

DEFAULT_OUTPUT_DIR = Path("data/outputs/parquet")


def _export_dataset(output_dir: Path, dataset_name: str, records: list[dict[str, object]]) -> Path | None:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = output_dir / f"{dataset_name}_{timestamp}.parquet"
    created = write_parquet_records(path, records)
    if not created:
        return None
    return path


def _count_rows(path: Path) -> int:
    escaped = str(path).replace("'", "''")
    with duckdb.connect(":memory:") as con:
        return int(con.execute(f"SELECT count(*) FROM read_parquet('{escaped}')").fetchone()[0])


def _print_prereq_hints(wallet: str | None) -> None:
    if not wallet:
        print("Wallet not provided. Set --wallet or POLYMARKET_WALLET/ONCHAIN_WALLET_ADDRESS.")
    if not get_secret("DUNE_API_KEY") or not get_secret("DUNE_QUERY_ID"):
        print("Dune not fully configured. Set DUNE_API_KEY and DUNE_QUERY_ID for dune_query_results.")
    missing_scan = [
        name
        for name in ("POLYGONSCAN_API_KEY", "BSCSCAN_API_KEY", "BASESCAN_API_KEY")
        if not get_secret(name)
    ]
    if missing_scan:
        print(f"Scanner keys missing: {', '.join(missing_scan)}")


def export_wallet_datasets(
    wallet: str | None,
    limit: int | None,
    output_dir: Path,
) -> dict[str, int]:
    if wallet:
        set_runtime_setting("POLYMARKET_WALLET", wallet)
        set_runtime_setting("ONCHAIN_WALLET_ADDRESS", wallet)

    _print_prereq_hints(wallet)

    datasets: dict[str, list[dict[str, object]]] = {}
    datasets.update(collect_wallet_data_api_snapshots(wallet=wallet, limit=limit))
    datasets.update(collect_wallet_onchain_snapshots(limit=limit))

    counts: dict[str, int] = {}
    for dataset_name, records in datasets.items():
        path = _export_dataset(output_dir, dataset_name, records)
        if path is None:
            counts[dataset_name] = 0
            print(f"{dataset_name}: no rows exported")
            continue

        row_count = _count_rows(path)
        counts[dataset_name] = row_count
        print(f"{dataset_name}: exported {row_count} rows to {path}")

    total = sum(counts.values())
    print(f"Total wallet-level rows exported: {total}")
    return counts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export wallet-level datasets (Dune/Scan/Polymarket Data API) to parquet"
    )
    parser.add_argument("--wallet", default=None, help="Wallet address for wallet-level endpoints")
    parser.add_argument("--limit", type=int, default=None, help="Max rows per endpoint")
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Output folder for wallet dataset parquet files",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    export_wallet_datasets(
        wallet=args.wallet,
        limit=args.limit,
        output_dir=Path(args.output_dir),
    )


if __name__ == "__main__":
    main()
