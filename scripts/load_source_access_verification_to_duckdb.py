"""Load the source access verification CSV into DuckDB for downstream analysis."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import connect, init_db

DEFAULT_CSV_PATH = Path("docs/source_access_verification.csv")


def _sql_literal(text: str) -> str:
    return text.replace("'", "''")


def load_source_access_verification_to_duckdb(
    csv_path: Path = DEFAULT_CSV_PATH,
    db_path: Path | None = None,
) -> dict[str, int]:
    resolved_db_path = init_db(db_path)

    with connect(resolved_db_path) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS meta")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS meta.source_access_verification (
                source_id VARCHAR,
                platform VARCHAR,
                name VARCHAR,
                access_status VARCHAR,
                restriction_basis VARCHAR,
                verification_status VARCHAR,
                confidence VARCHAR,
                source_url VARCHAR,
                source_type VARCHAR,
                evidence_text VARCHAR,
                verified_at TIMESTAMP
            )
            """
        )
        con.execute(
            """
            DELETE FROM meta.source_access_verification
            """
        )
        con.execute(
            f"""
            COPY (
                SELECT *
                FROM read_csv_auto('{_sql_literal(str(csv_path))}', header=true)
            )
            TO 'data/outputs/parquet/source_access_verification.parquet' (FORMAT PARQUET, OVERWRITE_OR_IGNORE)
            """
        )
        con.execute(
            f"""
            CREATE OR REPLACE TABLE meta.source_access_verification AS
            SELECT *
            FROM read_csv_auto('{_sql_literal(str(csv_path))}', header=true)
            """
        )

    with connect(resolved_db_path) as con:
        row_count = con.execute(
            "SELECT count(*) FROM meta.source_access_verification"
        ).fetchone()[0]

    return {"meta.source_access_verification": int(row_count)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Load the source access verification CSV into DuckDB for downstream analysis."
    )
    parser.add_argument(
        "--csv-path",
        default=str(DEFAULT_CSV_PATH),
        help="Path to the access verification CSV (default: docs/source_access_verification.csv)",
    )
    parser.add_argument(
        "--db-path",
        default=None,
        help="Optional explicit DuckDB path. Uses the default pipeline database when omitted.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    counts = load_source_access_verification_to_duckdb(
        csv_path=Path(args.csv_path),
        db_path=Path(args.db_path) if args.db_path else None,
    )
    for table_name, row_count in counts.items():
        print(f"Loaded {row_count} rows -> {table_name}")


if __name__ == "__main__":
    main()
