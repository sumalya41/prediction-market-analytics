"""Stagewise API ingestion runner for prediction-market platforms."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import sys
from collections.abc import Callable
from pathlib import Path

import duckdb
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingest.base import RawEvent, raw_events_to_records, write_parquet_records
from ingest.kalshi import collect_api_snapshots as collect_kalshi_snapshots
from ingest.kalshi import fetch_events as fetch_kalshi_events
from ingest.limitless import fetch_events as fetch_limitless_events
from ingest.onchain import collect_onchain_snapshots
from ingest.polymarket import collect_api_snapshots as collect_polymarket_snapshots
from ingest.polymarket import fetch_events as fetch_polymarket_events
# Temporarily disabled until Predict.fun has a valid live subgraph allocation.
# from ingest.predictfun import fetch_events as fetch_predict_fun_events
from transform.init_db import connect, init_db
from transform.kalshi_taxonomy import sync_kalshi_universe_and_classification

Fetcher = Callable[[int | None], list[RawEvent]]
SnapshotCollector = Callable[[int | None], dict[str, list[dict[str, object]]]]
DEFAULT_OUTPUT_DIR = Path("data/outputs/parquet")


def _platform_fetchers() -> dict[str, Fetcher]:
    return {
        "polymarket": fetch_polymarket_events,
        "kalshi": fetch_kalshi_events,
        # Predict.fun is intentionally disabled while its live subgraph contract is invalid.
        "limitless": fetch_limitless_events,
    }


def _snapshot_collectors() -> dict[str, SnapshotCollector]:
    return {
        "polymarket": collect_polymarket_snapshots,
        "kalshi": collect_kalshi_snapshots,
    }


def _export_dataset(output_dir: Path, dataset_name: str, records: list[dict[str, object]]) -> Path | None:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    file_path = output_dir / f"{dataset_name}_{timestamp}.parquet"
    created = write_parquet_records(file_path, records)
    if not created:
        return None
    return file_path


def _write_export_summary(output_dir: Path, exports: list[tuple[str, int]]) -> Path:
    """Create a lightweight markdown report with a Mermaid chart for exported datasets."""

    report_path = output_dir / "export_summary.md"
    if not exports:
        lines = [
            "# Export Summary",
            "",
            "Total rows exported: 0",
            "",
            "## Dataset Row Counts",
            "",
            "| Dataset | Rows |",
            "|---|---:|",
            "| no_data | 0 |",
            "",
            "## Chart",
            "",
            "```mermaid",
            "pie showData",
            "    title Exported Rows by Dataset",
            '    "no_data" : 1',
            "```",
            "",
            "No datasets were exported because upstream APIs returned no rows or were unavailable.",
        ]
        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return report_path

    total_rows = sum(row_count for _, row_count in exports)
    lines = ["# Export Summary", "", f"Total rows exported: {total_rows}", "", "## Dataset Row Counts", ""]
    lines.append("| Dataset | Rows |")
    lines.append("|---|---:|")
    for dataset_name, row_count in exports:
        lines.append(f"| {dataset_name} | {row_count} |")

    lines.extend(["", "## Chart", "", "```mermaid", "pie showData", "    title Exported Rows by Dataset"])
    positive_rows = [(dataset_name, row_count) for dataset_name, row_count in exports if row_count > 0]
    if positive_rows:
        for dataset_name, row_count in positive_rows:
            lines.append(f'    "{dataset_name}" : {row_count}')
    else:
        lines.append('    "no_data" : 1')
    lines.append("```")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def _count_rows_in_parquet(file_path: Path) -> int:
    with duckdb.connect(":memory:") as con:
        query = f"SELECT count(*) FROM read_parquet('{str(file_path).replace("'", "''")}')"
        return int(con.execute(query).fetchone()[0])


def _insert_raw_events(con, rows: list[RawEvent]) -> None:
    if not rows:
        return

    con.executemany(
        """
        INSERT INTO raw.events (
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            tags,
            event_ts,
            amount_usd,
            source_id,
            raw_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                row.event_id,
                row.platform,
                row.chain,
                row.market_id,
                row.market_title,
                row.description,
                row.tags,
                row.event_ts,
                row.amount_usd,
                row.source_id,
                row.raw_json,
            )
            for row in rows
        ],
    )


def ingest_stagewise(
    stage: str,
    limit: int | None,
    replace_platform: bool,
    export_parquet: bool,
    output_dir: Path,
    include_onchain: bool,
) -> dict[str, int]:
    fetchers = _platform_fetchers()
    collectors = _snapshot_collectors()
    selected = list(fetchers) if stage == "all" else [stage]

    db_path = init_db()
    counts: dict[str, int] = {}
    exported_counts: list[tuple[str, int]] = []
    with connect(db_path) as con:
        for platform in selected:
            fetch = fetchers[platform]
            try:
                events = fetch(limit)
            except requests.RequestException as exc:
                print(f"{platform}: fetch failed ({exc}); continuing with 0 events")
                events = []
            if replace_platform:
                con.execute("DELETE FROM raw.events WHERE platform = ?", [platform])
            _insert_raw_events(con, events)
            counts[platform] = len(events)

            if platform == "kalshi":
                universe_count, classification_count = sync_kalshi_universe_and_classification(
                    con,
                    events,
                    replace_platform=replace_platform,
                )
                print(f"kalshi: synced {universe_count} universe rows and {classification_count} classifications")

            if export_parquet:
                raw_path = _export_dataset(
                    output_dir=output_dir,
                    dataset_name=f"{platform}_raw_events",
                    records=raw_events_to_records(events),
                )
                if raw_path is not None:
                    print(f"{platform}: exported {raw_path}")
                    exported_counts.append((f"{platform}_raw_events", _count_rows_in_parquet(raw_path)))
                else:
                    print(f"{platform}: no rows to export for raw events")
                    exported_counts.append((f"{platform}_raw_events", 0))

                collector = collectors.get(platform)
                if collector:
                    snapshots = collector(limit)
                    for dataset_name, records in snapshots.items():
                        snapshot_path = _export_dataset(
                            output_dir=output_dir,
                            dataset_name=dataset_name,
                            records=records,
                        )
                        if snapshot_path is not None:
                            print(f"{platform}: exported {snapshot_path}")
                            exported_counts.append((dataset_name, _count_rows_in_parquet(snapshot_path)))
                        else:
                            print(f"{platform}: no rows to export for {dataset_name}")
                            exported_counts.append((dataset_name, 0))

        if export_parquet and include_onchain:
            onchain_snapshots = collect_onchain_snapshots(limit=limit)
            for dataset_name, records in onchain_snapshots.items():
                onchain_path = _export_dataset(output_dir, dataset_name, records)
                if onchain_path is not None:
                    print(f"onchain: exported {onchain_path}")
                    exported_counts.append((dataset_name, _count_rows_in_parquet(onchain_path)))
                else:
                    print(f"onchain: no rows to export for {dataset_name}")
                    exported_counts.append((dataset_name, 0))

    if export_parquet:
        summary_path = _write_export_summary(output_dir, exported_counts)
        print(f"export summary: {summary_path}")

    return counts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stagewise API ingestion for prediction markets")
    parser.add_argument(
        "--stage",
        choices=["polymarket", "kalshi", "limitless", "all"],
        default="polymarket",
        help="Select ingestion stage. Predict.fun is temporarily disabled until its live subgraph is valid.",
    )
    parser.add_argument("--limit", type=int, default=None, help="Max events per source call")
    parser.add_argument(
        "--replace-platform",
        action="store_true",
        help="Delete existing raw.events rows for the selected platform(s) before insert",
    )
    parser.add_argument(
        "--export-parquet",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Export fetched datasets to Parquet files in a separate outputs folder (default: enabled)",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Parquet output folder (default: data/outputs/parquet)",
    )
    parser.add_argument(
        "--include-onchain",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Collect Dune/scanner/RPC on-chain snapshots and export to parquet (default: enabled)",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()

    print(f"Running stage: {args.stage}")
    counts = ingest_stagewise(
        stage=args.stage,
        limit=args.limit,
        replace_platform=args.replace_platform,
        export_parquet=args.export_parquet,
        output_dir=Path(args.output_dir),
        include_onchain=args.include_onchain,
    )
    for platform, count in counts.items():
        print(f"{platform}: inserted {count} events")


if __name__ == "__main__":
    main()
