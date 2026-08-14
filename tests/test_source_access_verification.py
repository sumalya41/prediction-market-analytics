from __future__ import annotations

from pathlib import Path

from transform.init_db import connect, init_db


def test_load_source_access_verification_csv(tmp_path: Path) -> None:
    db_path = tmp_path / "source_access.duckdb"
    init_db(db_path)

    from scripts.load_source_access_verification_to_duckdb import (
        load_source_access_verification_to_duckdb,
    )

    csv_path = Path("docs/source_access_verification.csv")
    counts = load_source_access_verification_to_duckdb(csv_path=csv_path, db_path=db_path)

    assert counts["meta.source_access_verification"] > 0

    with connect(db_path) as con:
        row = con.execute(
            "SELECT source_id, access_status, verification_status FROM meta.source_access_verification LIMIT 1"
        ).fetchone()

    assert row is not None
    assert row[0] == "SRC-0001"
    assert row[1] in {"available", "close_only", "restricted", "blocked", "unknown"}
    assert row[2] in {"verified", "needs_verification", "disputed", "deprecated"}
