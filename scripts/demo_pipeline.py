"""Run the local sample-data pipeline end to end."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import init_db, connect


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


def normalize_events(con) -> None:
    con.execute("DELETE FROM stg.events_normalized")
    con.execute(
        """
        INSERT INTO stg.events_normalized
        SELECT
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            CASE
                WHEN tags IS NULL OR trim(tags) = '' THEN []::VARCHAR[]
                ELSE string_split(tags, '|')
            END AS tags,
            event_ts,
            amount_usd,
            source_id
        FROM raw.events
        """
    )


def load_taxonomy(con) -> int:
    con.execute("DELETE FROM taxonomy.category_map")

    if not TAXONOMY_PATH.exists():
        return 0

    with TAXONOMY_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    if rows:
        con.executemany(
            """
            INSERT INTO taxonomy.category_map (
                rule_id, platform, field, match_type, pattern,
                category, region, priority, notes, source_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["rule_id"],
                    row["platform"],
                    row["field"],
                    row["match_type"],
                    row["pattern"],
                    row["category"] or None,
                    row["region"] or None,
                    int(row["priority"]) if row["priority"] else None,
                    row["notes"],
                    row["source_id"],
                )
                for row in rows
            ],
        )

    return len(rows)


def label_events(con) -> None:
    con.execute("DELETE FROM marts.events_labeled")
    con.execute(
        """
        INSERT INTO marts.events_labeled
        SELECT
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            tags,
            event_ts,
            amount_usd,
            'other' AS category,
            'global' AS region,
            NULL AS category_rule_id,
            NULL AS region_rule_id,
            source_id
        FROM stg.events_normalized
        """
    )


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
        normalize_events(con)
        taxonomy_rows = load_taxonomy(con)
        label_events(con)
        labeled_count = con.execute("SELECT count(*) FROM marts.events_labeled").fetchone()[0]

        print(f"DuckDB path: {db_path}")
        print(f"Loaded {loaded} sample events")
        print(f"Loaded {taxonomy_rows} taxonomy rules")
        print(f"Labeled {labeled_count} events")
        print_aggregate(con)


if __name__ == "__main__":
    main()
