"""Load taxonomy CSV data into DuckDB."""

from __future__ import annotations

from pathlib import Path

import csv


def load_taxonomy_csv(con, csv_path: Path) -> int:
    """Load a category map CSV into taxonomy.category_map.

    The file may be header-only; in that case no rows are inserted.
    """

    if not csv_path.exists():
        return 0

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    if not rows:
        return 0

    con.execute("DELETE FROM taxonomy.category_map")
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
