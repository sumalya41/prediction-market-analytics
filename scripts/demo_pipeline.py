"""Run the local sample-data pipeline end to end."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import connect, init_db
from transform.load_taxonomy import load_taxonomy_csv
from transform.normalize_events import apply_taxonomy, normalize_raw_events


SAMPLE_EVENTS_PATH = Path("data/sample/sample_events.csv")
TAXONOMY_PATH = Path("data/taxonomy/category_map.csv")


def load_sample_events(con) -> int:
    con.execute("DELETE FROM raw.events")

    with SAMPLE_EVENTS_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    if rows:
        con.executemany(
            """
            INSERT INTO raw.events (
                event_id, platform, chain, market_id, market_title,
                description, tags, event_ts, amount_usd, source_id, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["event_id"],
                    row["platform"],
                    row["chain"],
                    row["market_id"],
                    row["market_title"],
                    row["description"],
                    row["tags"],
                    row["event_ts"],
                    float(row["amount_usd"]),
                    row["source_id"],
                    row["raw_json"],
                )
                for row in rows
            ],
        )

    return len(rows)


def print_aggregate(con) -> None:
    rows = con.execute(
        """
        SELECT
            platform,
            category,
            region,
            count(*) AS event_count
        FROM marts.events_labeled
        GROUP BY platform, category, region
        ORDER BY platform, category, region
        """
    ).fetchall()

    print("Aggregate events by platform/category/region:")
    for row in rows:
        print(row)


def main() -> None:
    print("Starting demo pipeline...")
    db_path = init_db()
    with connect(db_path) as con:
        loaded = load_sample_events(con)
        normalize_raw_events(con)
        taxonomy_rows = load_taxonomy_csv(con, TAXONOMY_PATH)
        apply_taxonomy(con)
        labeled_count = con.execute("SELECT count(*) FROM marts.events_labeled").fetchone()[0]

        print(f"DuckDB path: {db_path}")
        print(f"Loaded {loaded} sample events")
        print(f"Loaded {taxonomy_rows} taxonomy rules")
        print(f"Labeled {labeled_count} events")
        print_aggregate(con)


if __name__ == "__main__":
    main()
