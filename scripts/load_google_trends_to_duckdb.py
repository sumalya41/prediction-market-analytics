"""Load Google Trends CSV outputs into DuckDB tables."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import connect, init_db

DEFAULT_INPUT_DIR = Path("data/outputs/csv")


def _sql_literal(text: str) -> str:
    return text.replace("'", "''")


def _load_table_from_glob(con, table_name: str, glob_pattern: str) -> int:
    count = con.execute(f"SELECT count(*) FROM read_csv_auto('{_sql_literal(glob_pattern)}')").fetchone()[0]
    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT *
        FROM read_csv_auto('{_sql_literal(glob_pattern)}')
        """
    )
    return int(count)


def load_google_trends_to_duckdb(input_dir: Path = DEFAULT_INPUT_DIR, db_path: Path | None = None) -> dict[str, int]:
    resolved_db_path = init_db(db_path)

    country_glob = str(input_dir / "trends_interest_by_country_*.csv")
    normalized_glob = str(input_dir / "trends_interest_by_country_normalized_*.csv")
    timeseries_glob = str(input_dir / "trends_interest_timeseries_*.csv")

    with connect(resolved_db_path) as con:
        country_rows = _load_table_from_glob(con, "raw.trends_interest_by_country", country_glob)
        normalized_rows = _load_table_from_glob(
            con,
            "raw.trends_interest_by_country_normalized",
            normalized_glob,
        )
        timeseries_rows = _load_table_from_glob(con, "raw.trends_interest_timeseries", timeseries_glob)

    return {
        "raw.trends_interest_by_country": country_rows,
        "raw.trends_interest_by_country_normalized": normalized_rows,
        "raw.trends_interest_timeseries": timeseries_rows,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Load Google Trends CSV outputs into DuckDB")
    parser.add_argument(
        "--input-dir",
        default=str(DEFAULT_INPUT_DIR),
        help="Folder containing trends CSV outputs (default: data/outputs/csv)",
    )
    parser.add_argument(
        "--db-path",
        default=None,
        help="Optional explicit DuckDB path. Uses DUCKDB_PATH/default when omitted.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    input_dir = Path(args.input_dir)
    db_path = Path(args.db_path) if args.db_path else None

    counts = load_google_trends_to_duckdb(input_dir=input_dir, db_path=db_path)
    for table_name, row_count in counts.items():
        print(f"Loaded {row_count} rows -> {table_name}")


if __name__ == "__main__":
    main()
