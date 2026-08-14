"""Build a combined on-chain participation table from parquet exports."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import connect, init_db

DEFAULT_OUTPUT_GLOB = "data/outputs/parquet/*.parquet"
DEFAULT_TABLE = "marts.onchain_participation"

WALLET_CANDIDATES = [
    "wallet",
    "address",
    "holder",
    "owner",
    "user",
    "maker",
    "taker",
    "from",
    "to",
]

VOLUME_CANDIDATES = [
    "amount_usd",
    "volume_usd",
    "volume",
    "notional",
    "size",
    "value",
    "open_interest",
]

CHAIN_CANDIDATES = ["chain", "network"]
SOURCE_CANDIDATES = ["source", "source_id", "platform"]
TX_CANDIDATES = ["tx_hash", "transaction_hash", "hash"]
TS_CANDIDATES = ["event_ts", "timestamp", "time", "created_at", "updated_at"]


def _sql_literal(text: str) -> str:
    return text.replace("'", "''")


def _existing_columns(con, parquet_glob: str) -> set[str]:
    rows = con.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{_sql_literal(parquet_glob)}', union_by_name=true, filename=true)"
    ).fetchall()
    return {row[0] for row in rows}


def _coalesce_expr(columns: set[str], candidates: list[str], cast_to_varchar: bool = True) -> str:
    present = [name for name in candidates if name in columns]
    if not present:
        return "NULL"

    if cast_to_varchar:
        parts = [f"NULLIF(CAST({name} AS VARCHAR), '')" for name in present]
    else:
        parts = [f"TRY_CAST({name} AS DOUBLE)" for name in present]
    return f"COALESCE({', '.join(parts)})"


def _chain_expr(columns: set[str]) -> str:
    base_expr = _coalesce_expr(columns, CHAIN_CANDIDATES, cast_to_varchar=True)
    return f"""
    CASE
        WHEN {base_expr} IS NOT NULL THEN lower({base_expr})
        WHEN source_dataset LIKE 'polygonscan_%' OR source_dataset LIKE 'polymarket_%' OR source_dataset LIKE 'polygon_%' THEN 'polygon'
        WHEN source_dataset LIKE 'bscscan_%' OR source_dataset LIKE 'bnb_%' THEN 'bnb'
        WHEN source_dataset LIKE 'basescan_%' OR source_dataset LIKE 'base_%' OR source_dataset LIKE 'limitless_%' THEN 'base'
        WHEN source_dataset LIKE 'kalshi_%' THEN 'offchain'
        ELSE 'unknown'
    END
    """.strip()


def build_onchain_participation_table(
    parquet_glob: str = DEFAULT_OUTPUT_GLOB,
    table_name: str = DEFAULT_TABLE,
    db_path: Path | None = None,
) -> tuple[int, int]:
    """Build a unified participation table from all matching parquet files.

    Returns a tuple of (total_rows, wallet_rows).
    """

    resolved_db_path = init_db(db_path)
    with connect(resolved_db_path) as con:
        columns = _existing_columns(con, parquet_glob)

        wallet_expr = _coalesce_expr(columns, WALLET_CANDIDATES, cast_to_varchar=True)
        source_expr = _coalesce_expr(columns, SOURCE_CANDIDATES, cast_to_varchar=True)
        tx_expr = _coalesce_expr(columns, TX_CANDIDATES, cast_to_varchar=True)
        ts_expr = _coalesce_expr(columns, TS_CANDIDATES, cast_to_varchar=True)
        volume_expr = _coalesce_expr(columns, VOLUME_CANDIDATES, cast_to_varchar=False)
        chain_expr = _chain_expr(columns)

        table_sql = f"""
        CREATE OR REPLACE TABLE {table_name} AS
        WITH base AS (
            SELECT
                regexp_replace(
                    regexp_extract(filename, '([^\\\\/]+)$', 1),
                    '_[0-9]{{8}}T[0-9]{{6}}Z\\.parquet$',
                    ''
                ) AS source_dataset,
                *
            FROM read_parquet('{_sql_literal(parquet_glob)}', union_by_name=true, filename=true)
        )
        SELECT
            source_dataset,
            COALESCE({source_expr}, source_dataset) AS source,
            {chain_expr} AS chain,
            {wallet_expr} AS wallet,
            {tx_expr} AS tx_hash,
            {ts_expr} AS event_ts,
            {volume_expr} AS volume,
            current_timestamp AS reported_at
        FROM base
        """
        con.execute(table_sql)

        totals = con.execute(
            f"""
            SELECT
                count(*) AS total_rows,
                count(*) FILTER (
                    WHERE wallet IS NOT NULL AND trim(CAST(wallet AS VARCHAR)) <> ''
                ) AS wallet_rows
            FROM {table_name}
            """
        ).fetchone()
        return int(totals[0]), int(totals[1])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build combined on-chain participation table from parquet outputs"
    )
    parser.add_argument(
        "--parquet-glob",
        default=DEFAULT_OUTPUT_GLOB,
        help="Glob for parquet input files (default: data/outputs/parquet/*.parquet)",
    )
    parser.add_argument(
        "--table-name",
        default=DEFAULT_TABLE,
        help="Target DuckDB table name (default: marts.onchain_participation)",
    )
    parser.add_argument(
        "--db-path",
        default=None,
        help="Optional explicit DuckDB path. Uses DUCKDB_PATH/default when omitted.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    db_path = Path(args.db_path) if args.db_path else None
    total_rows, wallet_rows = build_onchain_participation_table(
        parquet_glob=args.parquet_glob,
        table_name=args.table_name,
        db_path=db_path,
    )

    print(f"Built {args.table_name}")
    print(f"Rows: {total_rows}")
    print(f"Rows with wallet: {wallet_rows}")


if __name__ == "__main__":
    main()
