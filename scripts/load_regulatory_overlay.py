from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from quality.validate_regulatory_overlay import validate_regulatory_overlay
from transform.init_db import connect, init_db

DEFAULT_CSV_PATH = Path("data/meta/regulatory_overlay.csv")


def load_regulatory_overlay(csv_path: str | Path = DEFAULT_CSV_PATH, db_path: Path | None = None) -> dict[str, int]:
    resolved_db_path = init_db(db_path)
    rows = validate_regulatory_overlay(csv_path)

    with connect(resolved_db_path) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS meta")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS meta.regulatory_overlay (
                country_code VARCHAR,
                country_name VARCHAR,
                platform VARCHAR,
                access_status VARCHAR,
                restriction_basis VARCHAR,
                verification_status VARCHAR,
                confidence VARCHAR,
                source_url VARCHAR,
                source_type VARCHAR,
                evidence_text VARCHAR,
                verified_at TIMESTAMP,
                verified_by VARCHAR,
                notes VARCHAR,
                loaded_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )
        con.execute("DELETE FROM meta.regulatory_overlay")

        for row in rows:
            con.execute(
                """
                INSERT INTO meta.regulatory_overlay (
                    country_code, country_name, platform, access_status, restriction_basis,
                    verification_status, confidence, source_url, source_type, evidence_text,
                    verified_at, verified_by, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row.get("country_code", ""),
                    row.get("country_name", ""),
                    row.get("platform", "").strip().lower(),
                    row.get("access_status", ""),
                    row.get("restriction_basis", ""),
                    row.get("verification_status", ""),
                    row.get("confidence", ""),
                    row.get("source_url", ""),
                    row.get("source_type", ""),
                    row.get("evidence_text", ""),
                    row.get("verified_at") or None,
                    row.get("verified_by", ""),
                    row.get("notes", ""),
                ),
            )

    with connect(resolved_db_path) as con:
        row_count = con.execute("SELECT count(*) FROM meta.regulatory_overlay").fetchone()[0]

    return {"meta.regulatory_overlay": int(row_count)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Load the regulatory overlay CSV into DuckDB")
    parser.add_argument(
        "--csv-path",
        default=str(DEFAULT_CSV_PATH),
        help="Path to the regulatory overlay CSV",
    )
    parser.add_argument(
        "--db-path",
        default=None,
        help="Optional explicit DuckDB path. Uses the project default when omitted.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    counts = load_regulatory_overlay(csv_path=Path(args.csv_path), db_path=Path(args.db_path) if args.db_path else None)
    for table_name, row_count in counts.items():
        print(f"Loaded {row_count} rows -> {table_name}")


if __name__ == "__main__":
    main()
